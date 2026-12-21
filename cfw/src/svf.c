/* Sample-track filter: a zero-delay-feedback state-variable filter (LP / HP / BP, 12 or 24 dB) in place of the
 * stock integer Chamberlin filter, inside the stock code's own address range (target.json "fixed" sections at the
 * stock entry points: freq set, mode set, node update; the core where the stock SVF block was). The stock
 * overdrive, param apply and node layout stay; no stock caller is redirected.
 *
 * The filter follows the topology-preserving SVF as in Mutable Instruments' stmlib (dsp/filter.h, class Svf:
 * g = tan(pi f / fs), r = 1 / Q, h = 1 / (1 + r g + g^2)), written here from the algorithm.
 * stmlib: Copyright 2012-2014 Emilie Gillet, MIT License. Permission is hereby granted, free of charge, to any
 * person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the
 * Software without restriction, including without limitation the rights to use, copy, modify, merge, publish,
 * distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is
 * furnished to do so, subject to the following conditions: The above copyright notice and this permission notice
 * shall be included in all copies or substantial portions of the Software. THE SOFTWARE IS PROVIDED "AS IS",
 * WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED.
 *
 * Node (RE_NOTES "Audio engines"; NODE_* in layout.h, SVF_* in target.h): NODE_G g (float, cfw_svf_freq), NODE_DAMP
 * damping 2^30 / Q (int, stock param apply: Q 0.7 .. 5), NODE_G_LAST / NODE_R_LAST g / r of the last block, NODE_CH
 * per channel s1, s2 of stage A and B (float), SVF_MODE: stock mode (0 off, 1 LP, 2 HP), +1 the mode
 * last rendered (bits 0-1 output 0 off, 1 LP, 2 HP, 3 BP; bit 2 24 dB), +2 set by stock's note-on (0x601101f2 Play+),
 * +3 the channels while active (input not silent, or its tail still sounding). Cutoff and resonance glide (a one-pole,
 * about 10 ms: knob turns and lock trigs without a click), a change of mode or slope crossfades over one block (outputs
 * per sample, coefficients per 16 samples); all at once on a note-on or after silence (the attack covers the jump). */
#include "slice.h"

extern void *fw_audio_receive(void *node, u32 index);
extern void *fw_audio_alloc(u32 chans);
extern void fw_audio_release(void *block);
extern void fw_audio_transmit(void *node, void *block, u32 index);
extern void fw_filter_drive(void *node, const s16 *in, s16 *out); /* stock overdrive (node +drive / +gain) */
extern const s16 fw_audio_zero[];
extern float fw_sinf(float);
extern char fw_app_obj[];

#define F(b, o) AT(b, o, float)

#define CORE __attribute__((noinline, section(".text.svf_run"))) /* the core slot (the stock SVF block's bytes) */
#define MODE __attribute__((noinline, section(".text.cfw_svf_mode"))) /* the mode set slot, cfw_svf_mode first */

/* stock mode set (node, 0 off / 1 LP / 2 HP) */
MODE void cfw_svf_mode(void *n, u32 m)
{
    U8(n, SVF_MODE) = (u8)m;
}

/* the track whose sample instrument holds node n, and FreePlay's settings (mod.c is in the ext region on Play+ / RT:
 * only once it is checked this boot, cfw_live); 0 = none */
__attribute__((noinline)) static struct mod_save *svf_ms(void *n, u32 *pt)
{
    if (!cfw_live())
        return 0;
    void **pool = (void **)(fw_app_obj + APP_ENGINE + 4), *inst = (char *)n - SVF_IN_INST;
    for (u32 t = 0; t < MOD_TRACKS; t++)
        if (pool[t] == inst) {
            *pt = t;
            return cfw_mod_save_data();
        }
    return 0;
}

/* the track's mode: stock 0 / 1 / 2, with the track's band-pass and slope from mod_save */
CORE static u32 svf_mode_of(void *n)
{
    u32 m = U8(n, SVF_MODE), t;
    struct mod_save *ms = m ? svf_ms(n, &t) : 0;
    if (ms) {
        u32 ft = ms->ftype[t];
        m = ((ft & 7) == FT_BP ? 3 : m) | (ft & FT_24 ? 4 : 0);
    }
    return m;
}

/* ---- the decimator (2026-11-24, in place of the stock Bit Depth's AND mask): the Bit Depth knob (16 off .. 4) sets
 * a sample-rate reduction, Deluge-style: a phase accumulator, every new input sample held until the phase wraps
 * (no smoothing: it aliases), the rate halving every two steps (15: 1/sqrt 2 .. 4: 1/64, 689 Hz). Per track from
 * mod_save: crush = the low bits dropped from each held sample (ERODE, a random hold length, dropped 2026-12-05: user).
 * Own code. The stock setter (reader +0x6c mask) is replaced in place: the mask stays 0xffff, the bits go to the
 * reader's padding byte +0x6e (READER_BITS), next to the filter node. */
__attribute__((noinline, section(".text.cfw_crush_bits"))) void cfw_crush_bits(void *rd, s32 b)
{
    AT(rd, READER_BITS - 2, u16) = 0xffff;
    U8(rd, READER_BITS) = (u8)(b < 4 ? 4 : b > 16 ? 16 : b);
}

__attribute__((noinline)) static void svf_crush(const s16 *x, s16 *y, u32 *st, u32 cfg)
{
    u32 d = cfg & 0xff, inc = (d & 1 ? 46341u : 65536u) >> (d >> 1), ph = st[0];
    s32 h = (s16)st[2], mask = (s32)(0xffffffffu << (cfg >> 8 & 15)); /* the low bits dropped (an unsigned shift: defined) */
    for (u32 i = 0; i < AUDIO_BLOCK; i++) {
        ph += inc;
        if (ph >= 65536u) {
            ph &= 0xffffu;
            h = x[i] & mask;
        }
        y[i] = (s16)h;
    }
    st[0] = ph;
    st[2] = (u32)h;
}

/* the drive's curves, y for x >= 0 (x = the input after the drive's gain): stock's master saturation types (RE:
 * 0x60110a58 Play+) on the input raised by 3 / their own gain, so that each is 3 x at small x as the stock drive is
 * (TYPE changes the character, not the level): 0 a hard clip, 1 x - 0.149 x^3 (to its top at 1.5: stock folds back
 * past it), 2 1.5 x - 0.5 x^3, 3 2 x to 1/3 then a square knee to 2/3, 4 Overdrive+ as the stock drive has it
 * (0x60110f5c): 3 x to 1/4 then a square knee to 1/2; all flat at 1 after. The sound (svf_pre: 0..3; 4 is the stock
 * drive's own code) and the Drive page's picture (pages.c). */
float cfw_sat_y(u32 t, float x)
{
    static const float lv[5] = {3, 3, 2, 1.5f, 1};
    x *= lv[t < 5 ? t : 4];
    if (t == 1) {
        x = x < 1.5f ? x : 1.5f;
        return x - 0.149f * x * x * x;
    }
    if (t == 2)
        return x < 1 ? 1.5f * x - 0.5f * x * x * x : 1;
    if (t != 3 && t != 4)
        return x < 1 ? x : 1;
    float d = 2 - (float)t * x; /* 2 - 3 x, 2 - 4 x: the knee while it runs 1 .. 0 */
    return d <= 0 ? 1 : d >= 1 ? x * (float)(t - 1) : 1 - d * d / (float)t;
}

/* channel c of node n through the decimator and the drive, into y: y, or x when both are off (Bit Depth 16, no crush,
 * Overdrive 0). The drive's TYPE per track (mod_save sat, hardware 2026-12-12): 0 the stock drive (shown as
 * Overdrive+), 1..4 cfw_sat_y's curves 0..3 between the stock drive's gains (in: (u + 16) x 8 / 256, out: its make-up;
 * ENGINE_REPORT "Overdrive"). Per sample in float: no 128-sample scratch on the audio stack (the K66 has 8 KB). */
__attribute__((noinline)) static const s16 *svf_pre(void *n, u32 c, const s16 *x, s16 *y)
{
    u32 b = U8((char *)n - SVF_IN_INST + INST_READER, READER_BITS), t = 0, *st;
    struct mod_save *ms = svf_ms(n, &t);
    u32 cfg = ms ? (b >= 4 && b < 16 ? 16 - b : 0) | (u32)ms->crush[t] << 8 : 0, ty = ms ? ms->sat[t] : 0;
    if (cfg && (st = cfw_mod_crush_state(t)))
        svf_crush(x, y, st + 4 * (c & 1), cfg), x = y;
    s32 d = (s32)U32(n, SVF_DRIVE);
    if (!d)
        return x;
    if (!ty || ty > 4) {
        fw_filter_drive(n, x, y);
        return y;
    }
    float gi = (float)d / (256 * 32768.0f), go = (float)(s32)U32(n, SVF_DRIVE + 4) * (32767.0f / 256);
    for (u32 i = 0; i < AUDIO_BLOCK; i++) {
        float a = (float)x[i] * gi, v = cfw_sat_y(ty - 1, a < 0 ? -a : a) * go;
        y[i] = (s16)(a < 0 ? -v : v);
    }
    return y;
}

#define R_OF(n) ((float)(s32)U32(n, NODE_DAMP) * (1.f / 1073741824.f)) /* r = 1 / Q from the stock damping */
static void svf_coef(const float *c, float p[2][6], u32 pm, u32 m, u32 st);
#define SVF_GLIDE 0.25f /* the glide's step per block: 1 - e^(-2.9 ms / 10 ms) */

/* one channel, from mode pm to mode m, g / r from c[0] / c[1] to c[2] / c[3] (cfw_svf_update). Mode: bits
 * 0-1 off / LP / HP / BP, bit 2 24 dB. Per stage y = x + k (a x + b lp + c r bp - x), hp = x - r bp - lp; 24 dB = a
 * Butterworth pair (stage A Q 0.541, stage B 1.307 x the resonance), stage B faded in by k. Outputs ramp per sample,
 * coefficients per 16 samples. s = {s1, s2} of stage A, then B. */
CORE static void svf_run(const float *c, float *s, const s16 *x, s16 *y, u32 pm, u32 m)
{
    const float q = 1.f / AUDIO_BLOCK;
    float p[2][6];
    for (u32 st = 0;; st++) {
        svf_coef(c, p, pm, m, st);
        float a = p[0][2], b = p[0][3], w = p[0][4], k = p[0][5], s1 = s[0], s2 = s[1];
        float da = (p[1][2] - a) * q, db = (p[1][3] - b) * q, dw = (p[1][4] - w) * q, dk = (p[1][5] - k) * q;
        for (u32 j = 0; j < AUDIO_BLOCK; j += 16) {
            float t = (float)(j + 8) * q, g = p[0][0] + (p[1][0] - p[0][0]) * t,
                  r = p[0][1] + (p[1][1] - p[0][1]) * t, rg = r + g, h = 1.f / (1.f + g * rg);
            for (u32 i = j; i < j + 16; i++) {
                float in = x[i], hp = (in - rg * s1 - s2) * h, bp = g * hp + s1, lp = g * bp + s2;
                s1 = g * hp + bp;
                s2 = g * bp + lp;
                y[i] = (s16)__builtin_arm_ssat((s32)(in + k * (a * in + b * lp + w * r * bp - in)), 16);
                a += da;
                b += db;
                w += dw;
                k += dk;
            }
        }
        if (s1 * 0.f != 0.f || s2 * 0.f != 0.f) /* not finite (state the stock filter left in the node): restart */
            s1 = s2 = 0.f;
        s[0] = s1;
        s[1] = s2;
        if (st || !((pm | m) & 4))
            break;
        s += 2;
        x = y;
    }
    if (!((pm | m) & 4)) { /* 12 dB: stage B at rest on stage A's output (24 dB switched on starts smooth; LP: its level) */
        s[2] = 0.f;
        s[3] = (m & 3) == 1 ? (float)y[AUDIO_BLOCK - 1] : 0.f;
    }
}

/* stock freq set (node, index 0..477): the stock table was 20 Hz x 2^(index / 50); g = tan(pi f / 44100) */
void cfw_svf_freq(void *n, s32 i)
{
    i = i < 0 ? 0 : i > 477 ? 477 : i;
    float f = (float)((u32)i % 50) * 0.02f,
          w = 0.0014247586f * (float)(1u << (u32)i / 50) * (1.f + f * (0.6565f + 0.344f * f));
    F(n, NODE_G) = fw_sinf(w) / fw_sinf(1.5707964f - w);
}

/* the node's update (vtable slot 0) */
MODE void cfw_svf_update(void *n)
{
    void *in = fw_audio_receive(n, 0), *out;
    if (!in)
        return;
#ifdef CFW_GUARD
    if (!cfw_guard_ok()) { /* the appended block is missing (svf_pre / svf_ms are in it): the block passes unfiltered */
        fw_audio_transmit(n, in, 0);
        fw_audio_release(in);
        return;
    }
#endif
    u32 ch = U32(in, 4), was = U8(n, SVF_MODE + 3);
    if (ch)
        U8(n, SVF_MODE + 3) = (u8)ch;
    if (!U8(n, SVF_MODE + 3) || !(out = fw_audio_alloc(ch ? ch : U8(n, SVF_MODE + 3)))) { /* (a stereo tail stays stereo) */
        fw_audio_release(in);
        return;
    }
    /* after silence or at a note-on: the mode, cutoff and resonance at once (nothing sounding, or the attack covers it) */
    u32 m = svf_mode_of(n), on = !was || U8(n, SVF_MODE + 2), pm = on ? m : U8(n, SVF_MODE + 1);
    float gr[4] = {F(n, NODE_G_LAST), F(n, NODE_R_LAST), F(n, NODE_G), R_OF(n)}, k = SVF_GLIDE; /* g, r: start, end */
    if (on || !pm) /* (from off: the state is at rest on the signal) */
        gr[0] = gr[2], gr[1] = gr[3], k = 1.f;
    gr[2] = gr[0] + (gr[2] - gr[0]) * k;
    gr[3] = gr[1] + (gr[3] - gr[1]) * k;
    U8(n, SVF_MODE + 2) = 0;
    u32 loud = 0; /* any channel still sounding: its output or its state (24 dB: the resonant second stage's too) */
    for (u32 c = 0; c < U32(out, 4); c++) {
        const s16 *x = ch ? (const s16 *)((char *)in + 8) + c * AUDIO_BLOCK : fw_audio_zero;
        float *s = (float *)((char *)n + NODE_CH) + 4 * (c < SVF_CHANS ? c : SVF_CHANS - 1);
        s16 *y = (s16 *)((char *)out + 8) + c * AUDIO_BLOCK;
        x = svf_pre(n, c, x, y); /* the decimator and the drive */
        if (m | pm)
            svf_run(gr, s, x, y, pm, m);
        else { /* off: copy, and keep the state at rest on the signal (an LP / HP switched on starts smooth) */
            for (u32 i = 0; i < AUDIO_BLOCK / 2; i++)
                ((u32 *)y)[i] = ((const u32 *)x)[i];
            s[0] = s[2] = 0.f;
            s[1] = s[3] = y[AUDIO_BLOCK - 1];
        }
        loud |= (u32)(y[AUDIO_BLOCK - 1] + 1) > 2u || s[0] * s[0] + s[1] * s[1] >= 2.f ||
                ((m | pm) & 4 && s[2] * s[2] + s[3] * s[3] >= 2.f);
    }
    U8(n, SVF_MODE + 1) = (u8)m;
    F(n, NODE_G_LAST) = gr[2];
    F(n, NODE_R_LAST) = gr[3];
    if (!ch && !loud) /* the sample over and every channel quiet: idle (a ringing tail plays out first) */
        U8(n, SVF_MODE + 3) = 0;
    fw_audio_release(in);
    fw_audio_transmit(n, out, 0);
    fw_audio_release(out);
}

/* stage st's coefficients and weights at the block's start (p[0], mode pm, c[0] / c[1]) and end (p[1], m, c[2] / c[3]);
 * weights per output (off, LP, HP, BP) as bytes: a 1 0 1 0, b 0 1 -1 0, c 0 0 -1 1 */
__attribute__((noinline)) static void svf_coef(const float *c, float p[2][6], u32 pm, u32 m, u32 st)
{
    for (u32 e = 0; e < 2; e++) {
        u32 mm = e ? m : pm, o = 8 * (mm & 3);
        float r = c[2 * e + 1], *q = p[e];
        q[0] = c[2 * e];
        q[1] = st ? 0.5411961f * r : mm & 4 ? 1.847759f : r;
        q[2] = (float)(s8)(0x00010001u >> o);
        q[3] = (float)(s8)(0x00FF0100u >> o);
        q[4] = (float)(s8)(0x01FF0000u >> o);
        q[5] = (float)(st ? mm >> 2 & 1 : 1u);
    }
}
