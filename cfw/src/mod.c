/* The live voice layer (every board): where each sample voice is now, Sustain / Release, the LFOs (MOD_LFOS).
 *
 * A sample track has one voice: an instrument object with an embedded sample reader (inst + INST_READER).
 * The reader's block function asks FUN_60112b74 (fw_reader_gain) once per 128 frames for a 16.16 gain, the
 * stock fade in / fade out; the cave wraps those two calls (cfw_reader_gain, hooks.c), so cfw_mod_block
 * runs in the audio interrupt once per sounding voice and block. It does two things:
 *
 *   Sustain / Release, per track. All times are parts of the played region (Start .. End), as the stock
 *   Attack and Decay are: there is no note off on a sample track. Sustain Off (0) keeps the stock Decay,
 *   a fade out at the end. Sustain 1..100 %: after the Attack the gain falls to that level over the Decay
 *   and stays there. Release: the last part of the region fades to silence.
 *
 *   The LFOs. Each has an amount per track and parameter (MOD_TARGETS). The value goes to the
 *   instrument's or mixer's live target, the object a note writes its value to and the engine reads from
 *   (RE_NOTES "Live parameter path"). A note overwrites the target, so a value other than the one the LFO
 *   wrote last is the new base. Start, End, Attack and Decay are only read at note on: those go through
 *   the note-on read (cfw_tgt_note, hooks.c, cfw_mod_note here) and move the next note.
 *
 * Settings are per project: /Projects/cfwMod.<name>, written a moment after the last change. No file = all
 * off. Heap state, allocated once per boot, its pointer on the knob pages' state (cfw_ram is full). */
#include "slice.h"
#include "jam.h"
#include "dlw.h"
#include "ui.h" /* (TRACK_PAL) */

extern void fw_tgt_set(void *target, u32 mask, s32 value);
extern const char fw_inst_vt_sample[]; /* the sample instrument's vtable */

#define PROJ_OP 0x18 /* u32: the project's last file operation (its one setter FUN_600d9c18 and that setter's seven callers are
                      * the same on all three images): 0 Open (FUN_600cd1fc), 1 Save (FUN_600cd09c, Save As's too), 2 the
                      * workspace's load (boot, New Project), 3 .. 5 sample imports and pool edits */
#define OP_SAVE 1
#define OP_WORKSPACE 2
#define NAME_MARK 0xa5  /* our mark in the name buffer's last byte */
#define INST_VT_TARGET 0x18 /* (inst, id) -> live target */
#define MIX_VT_TARGET 0x10  /* (mixer, slot, id) -> live target */
#define TG_CUR 2            /* s16 current value */
#define TG_DIRTY 0x0e       /* u8: the instrument's update applies the target (stock's setter sets it only on a new value) */
#define TG_MIN 8
#define TG_MAX 0x0a

#define MOD_MAGIC 0x4d4f4432u /* "MOD2" */
#define SAVE_MAGIC 0x4d4f463eu     /* + the drive's TYPE per track (2026-12-12) */
#define SAVE_MAGIC_13 0x4d4f463du  /* without it (the Slicer's cut lists): read, every track the stock drive */
#define SAVE_SIZE_13 __builtin_offsetof(struct mod_save, sat)
#define SAVE_MAGIC_12 0x4d4f463cu  /* without them (MIDI FX per synth): read, the cut lists made from lps / lpe (slicer.c) */
#define SAVE_SIZE_12 __builtin_offsetof(struct mod_save, cut)
#define SAVE_MAGIC_11 0x4d4f463bu  /* without it (pattern colours, scale per track, chance combinations, 2026-12-01): read, the synths' MIDI FX off */
#define SAVE_SIZE_11 __builtin_offsetof(struct mod_save, smfx)
#define SAVE_MAGIC_10 0x4d4f463au  /* without them (MIDI FX's file): read, no colours, every track the project's scale */
#define SAVE_SIZE_10 __builtin_offsetof(struct mod_save, pcol)
#define SAVE_MAGIC_9 0x4d4f4639u   /* without it (the decimator's file): read, no MIDI FX */
#define SAVE_SIZE_9 __builtin_offsetof(struct mod_save, mfx)
#define SAVE_MAGIC_8 0x4d4f4638u   /* without them: read, no crush, no erosion */
#define SAVE_SIZE_8 __builtin_offsetof(struct mod_save, crush)
#define SAVE_MAGIC_7 0x4d4f4637u   /* without Filter TYPE: read, every track Bipolar (stock) */
#define SAVE_SIZE_7 __builtin_offsetof(struct mod_save, ftype)
#define SAVE_MAGIC_6 0x4d4f4636u   /* without LFO -> rate: read, nothing moves a rate */
#define SAVE_SIZE_6 __builtin_offsetof(struct mod_save, rmod)
#define SAVE_MAGIC_4 0x4d4f4635u   /* four LFOs, no loops (until 2026-11-21): read, loops off */
#define SAVE_SIZE_4 (52 + 4 * MOD_TRACKS * MOD_TARGETS)
_Static_assert(SAVE_MAGIC_13 - SAVE_MAGIC_4 == 8, "widen(): consecutive magics");
#define SAVE_MAGIC_2 0x4d4f4634u   /* the two-LFO file (until 2026-11-20): read and widened */
#define SAVE_SIZE_2 (36 + 2 * MOD_TRACKS * MOD_TARGETS)
/* the older files' sizes are fixed by the files on users' cards (and vdev_mod's section 4b): a field of mod_save that
 * moves must not change them */
_Static_assert(SAVE_SIZE_13 == 2368 && SAVE_SIZE_12 == 1344 && SAVE_SIZE_11 == 1332 && SAVE_SIZE_10 == 0x28c &&
                   SAVE_SIZE_9 == 0x24c && SAVE_SIZE_8 == 0x23c && SAVE_SIZE_7 == 0x22c && SAVE_SIZE_6 == 0x21c &&
                   SAVE_SIZE_4 == 500 && SAVE_SIZE_2 == 260,
               "the older settings files' sizes");
#define SAVE_MS 1500
#define BLOCK_MS 2 /* the LFOs move about once per audio block (2.9 ms) */

/* sink: 0 instrument, 1 mixer; from MT_START on (Start / End, Attack / Decay) read at note on only (cfw_mod_note), the
 * ones before live (lfo_write) */
static const struct {
    u8 sink, id;
} tgt[MOD_TARGETS] = {
    {0, 0},  /* Volume */
    {1, 1},  /* Pan */
    {0, 5},  /* Note: cents, the amount's 100 % is an octave */
    {0, 6},  /* Microtune */
    {0, 1},  /* Filter */
    {0, 2},  /* Resonance */
    {0, 4},  /* Overdrive */
    {0, 3},  /* Bit Depth */
    {1, 2},  /* Delay */
    {1, 3},  /* Reverb */
    {0, 8},  /* Sample Start */
    {0, 9},  /* Sample End */
    {0, 10}, /* Attack */
    {0, 11}, /* Decay */
};
_Static_assert(MT_START == 10 && MOD_TARGETS == 14, "tgt[]: the live targets first");
#define NOTE_RANGE 1200

#define LIVE_N 8   /* voices remembered for the playheads */
#define LIVE_MS 25 /* a voice not heard for this long has stopped (a block is 2.9 ms) */
struct cfw_mod {
    u32 magic;
    struct mod_save s;
    /* the voices, from the playing buffer (main loop) */
    void *inst[MOD_TRACKS], *mix[MOD_TRACKS];
    u8 slot[MOD_TRACKS];
    u8 cur;      /* the track of the last step pad touched */
    u8 playing;
    u8 loaded;   /* s holds this project's settings */
    u8 ondisk;   /* 0 unsaved, 1 saved or uncertain, 2 validated */
    u8 dirty;    /* 1 pending, 2..4 retries (warn on the third failure, then keep retrying) */
    u8 ws_read;  /* 0 pending, 1 consumed, 2 project chosen or 3 cache skipped pending notice */
    u8 unread;   /* rejected project file: 1..254 warning attempts, 255 done. Only update the workspace. */
    u32 dirty_ms;
    char name[PROJ_NAME_LEN];
    /* LFOs */
    u32 phase[MOD_LFOS], inc[MOD_LFOS], cyc[MOD_LFOS];
    s32 out[MOD_LFOS];
    u32 ms;
    struct mod_ui ui;
    /* every voice heard in the audio interrupt (cfw_mod_block), whichever pattern buffer it belongs to: the playheads
     * follow these (the playing buffer's voices alone missed every other run on hardware) */
    struct live_voice { void *rd; u32 ms, born, pos; } live[LIVE_N];
    /* what each target's value would be without the LFO, and what it wrote last */
    u8 active[MT_START]; /* bit = track (the live targets: mod_set, lfo_write) */
    s16 base[MT_START][MOD_TRACKS], last[MT_START][MOD_TRACKS];
    struct thin_state thin;
    struct jam jam;
    u32 crush_st[MOD_TRACKS][2][4]; /* the decimator, per channel: phase, hold step, held sample, noise (svf.c) */
    /* Track phases follow the shared rate but never the Play reset. */
    struct {
        u32 phase[MOD_TRACKS];
        u32 cycle[MOD_TRACKS];
        s16 out[MOD_TRACKS];
        u8 active, pending;
        u8 half; /* One bit per Sample track, valid from Start to the next Start. */
    } local[MOD_LFOS];
    /* A voice may disappear from the playing buffer and return later. Remember
     * only its identity and the two values. Never dereference a detached voice. */
    u32 hand_voice;
    s16 hand_base, hand_last;
};

/* These ARM tests inspect transient data by address, including the phase
 * counter at wrap. Keep a layout change from silently shortening a probe. */
_Static_assert(__builtin_offsetof(struct cfw_mod, thin) == 3088 && sizeof(struct thin_state) == 2096 &&
               __builtin_offsetof(struct cfw_mod, jam) == 5184 && sizeof(struct jam) == 4196 &&
               __builtin_offsetof(struct cfw_mod, crush_st) == 9380 &&
               __builtin_offsetof(struct cfw_mod, local) == 9636 &&
               sizeof(((struct cfw_mod *)0)->local[0]) == 84 &&
               __builtin_offsetof(struct cfw_mod, hand_voice) == 9972 && sizeof(struct cfw_mod) == 9980,
               "Update the TRG, preview allocation and Slicer overlap probes");

static inline struct cfw_mod *peek(void)
{
    void **slot = cfw_pages_mod(0);
    struct cfw_mod *m = slot ? *slot : 0;
    return m && m->magic == MOD_MAGIC ? m : 0;
}

struct jam *cfw_jam_state(void)
{
    struct cfw_mod *m = peek();
    return m ? &m->jam : 0;
}

struct thin_state *cfw_thin_state(void)
{
    struct cfw_mod *m = peek();
    return m ? &m->thin : 0;
}

struct mod_save *cfw_mod_save_data(void)
{
    struct cfw_mod *m = peek();
    return m ? &m->s : 0;
}

void cfw_mod_touch(void)
{
    struct cfw_mod *m = peek();
    if (m) {
        if (m->ui.hand)
            cfw_hand_end();
        if (!m->dirty)
            m->dirty = 1; /* more edits must not clear a persistent write failure */
        m->dirty_ms = fw_millis;
    }
}

u32 *cfw_mod_crush_state(u32 t)
{
    struct cfw_mod *m = peek();
    return m && t < MOD_TRACKS ? m->crush_st[t][0] : 0;
}

struct mod_ui *cfw_mod_ui(void)
{
    struct cfw_mod *m = peek();
    return m ? &m->ui : 0;
}

u32 cfw_mod_track(void)
{
    struct cfw_mod *m = peek();
    return m ? m->cur : 0;
}

/* ---- LFO shapes --------------------------------------------------------------------------------- */
static s32 rnd_of(u32 c)
{
    c = (c + 1) * 0x9e3779b1u;
    c ^= c >> 15;
    c *= 0x85ebca77u;
    c ^= c >> 13;
    return (s32)(c >> 16) - 32768;
}

/* one LFO's value at a phase of cycle `cyc`: -32768 .. 32767 */
s32 cfw_lfo_eval(u32 shape, u32 phase, u32 cyc)
{
    s32 p = (s32)(phase >> 16); /* 0 .. 65535 */
    switch (shape) {
    case LFO_SINE: { /* a parabola per half cycle, corrected towards the sine */
        s32 a = p < 32768 ? p : p - 32768, h = (a * (32768 - a)) >> 13; /* 0 .. 32768 */
        h = (h * (25395 + ((7373 * h) >> 15))) >> 15;
        h = h > 32767 ? 32767 : h;
        return p < 32768 ? h : -h;
    }
    case LFO_TRI:
        return p < 16384 ? p * 2 : p < 49152 ? 65535 - p * 2 : p * 2 - 131070;
    case LFO_UP:
        return p - 32768;
    case LFO_DOWN:
        return 32767 - p;
    case LFO_SQUARE:
        return p < 32768 ? 32767 : -32768;
    case LFO_RANDOM:
        return rnd_of(cyc);
    default: { /* LFO_DRIFT: smooth steps between random values */
        s32 a = rnd_of(cyc), b = rnd_of(cyc + 1), q = p >> 1;  /* q: 0 .. 32767 */
        u32 t2 = ((u32)q * (u32)q) >> 15, f = (t2 * (u32)(3 * 32768 - 2 * q)) >> 15; /* (3 - 2t) t^2 */
        return a + ((((b - a) >> 1) * (s32)f) >> 14);
    }
    }
}

/* Scope, rate routing and audio use the same zero point. Smooth periodic
 * shapes start at the base on Play. Drift keeps its original cycle seed. */
s32 cfw_lfo_sample(const struct mod_lfo *f, u32 phase, u32 cyc)
{
    u32 shape = f->shape;
    if (f->polarity != LFO_UNI)
        return cfw_lfo_eval(shape, phase, cyc);
    if (shape == LFO_SINE || shape == LFO_TRI)
        phase += 0xc0000000u;
    s32 w = cfw_lfo_eval(shape, phase, cyc);
    return w < -32768 ? 0 : w > 32767 ? 32767 : (w + 32768) >> 1;
}

s32 cfw_lfo_out(u32 l)
{
    struct cfw_mod *m = peek();
    return m && l < MOD_LFOS ? m->out[l] : 0;
}

void cfw_lfo_where(u32 l, u32 *phase, u32 *cyc)
{
    struct cfw_mod *m = peek();
    *phase = m && l < MOD_LFOS ? m->phase[l] : 0;
    *cyc = m && l < MOD_LFOS ? m->cyc[l] : 0;
}

/* A selected track can follow its own attacks without restarting another track,
 * the scope, rate modulation, or a target sampled only at note-on. */
void cfw_lfo_trigger(u32 l, u32 tracks)
{
    struct cfw_mod *m = peek();
    if (!m || l >= MOD_LFOS || !(tracks &= 255))
        return;
    cfw_edit_lock();
    cfw_extra_init(&m->s);
    u8 *mask = &m->s.spare_er[TRG_BASE + l];
    *mask = (u8)((*mask & tracks) == tracks ? *mask & ~tracks : *mask | tracks);
    m->local[l].active &= (u8)~tracks;
    m->local[l].pending &= (u8)~tracks;
    m->local[l].half &= (u8)~tracks;
    for (u32 bits = tracks; bits; bits &= bits - 1)
        m->local[l].cycle[__builtin_ctz(bits)] = 0;
    cfw_edit_unlock();
    cfw_mod_touch();
}

void cfw_half_reset(void)
{
    struct cfw_mod *m = peek();
    if (!m)
        return;
    cfw_edit_lock();
    for (u32 l = 0; l < MOD_LFOS; l++)
        m->local[l].half = 0;
    cfw_edit_unlock();
}

static void trigger_block(struct cfw_mod *m, u32 dt)
{
    for (u32 l = 0; l < MOD_LFOS; l++) {
        u32 mask = cfw_trg_mask(&m->s, l);
        m->local[l].active &= (u8)mask;
        m->local[l].half &= m->jam.trg_half ? (u8)mask : 0;
        u32 bits = (m->local[l].pending & mask) | m->local[l].active;
        for (; bits; bits &= bits - 1) {
            u32 t = (u32)__builtin_ctz(bits), bit = 1u << t;
            u32 i = 0;
            while (i < MT_START && !m->s.amt[l][t][i])
                i++;
            if (i == MT_START) {
                m->local[l].active &= (u8)~bit;
                m->local[l].cycle[t] = 0;
                continue;
            }
            u32 before = m->local[l].phase[t], phase = before + m->inc[l] * dt;
            if (m->local[l].pending & bit) {
                phase = 0;
                m->local[l].active |= (u8)bit;
                m->local[l].cycle[t]++;
            } else if (phase < before)
                m->local[l].cycle[t]++;
            m->local[l].phase[t] = phase;
            /* Drift interpolates to seed + 1. Add the entire wrapping counter so
             * the next block starts at that same seed even after 65535 cycles. */
            m->local[l].out[t] = (s16)cfw_lfo_sample(&m->s.l[l], phase,
                (l << 24) + ((t + 1u) << 20) + m->local[l].cycle[t]);
            if (m->local[l].half & bit)
                m->local[l].out[t] /= 2;
        }
        m->local[l].pending = 0;
    }
}

static void lfo_advance(struct cfw_mod *m, u32 dt)
{
    for (u32 l = 0; l < MOD_LFOS; l++) {
        u32 before = m->phase[l], step = m->inc[l];
        m->phase[l] = before + step * dt;
        if (m->phase[l] < before)
            m->cyc[l]++;
        m->out[l] = cfw_lfo_sample(&m->s.l[l], m->phase[l], m->cyc[l]);
    }
}

static int any_amt(const struct cfw_mod *m, u32 t, u32 i)
{
    /* Most targets check all four LFOs. Keep the early return for mapped ones. */
#pragma clang loop unroll(full)
    for (u32 l = 0; l < MOD_LFOS; l++)
        if (m->s.amt[l][t][i])
            return 1;
    return 0;
}

/* what the LFOs add to target i of track t, in the target's units; several may move the same parameter. Amount and
 * Depth 100 % swing the whole range each way from the base, clipped at the ends (a tester, 2026-12-17: half the range
 * left a send at 0 reaching only half way); Note's 100 % is an octave */
static s32 mod_of(const struct cfw_mod *m, u32 i, u32 t, s32 lo, s32 hi)
{
    s32 range = i == MT_NOTE ? NOTE_RANGE : hi - lo, sum = 0;
    for (u32 l = 0; l < MOD_LFOS; l++)
        if (m->s.amt[l][t][i]) {
            s32 out = i < MT_START && (m->local[l].active & (1u << t)) ? m->local[l].out[t] : m->out[l];
            sum += (out >> 1) * (s32)m->s.l[l].depth / 100 * (s32)m->s.amt[l][t][i] / 100; /* 14 bits + sign */
        }
    /* The selected source is guaranteed silent. Add it once per destination,
     * outside the four-source sum even when all other tracks are saturated. */
    u32 hand = m->ui.hand;
    if (hand && ((hand >> 8) & 7) == t) {
        u32 l = (hand >> 11) & 3;
        sum += 16384 * (s32)(u8)hand / 100 * (s32)m->s.amt[l][t][i] / 100;
    }
    return (s32)((s64)sum * range >> 14); /* (four LFOs x a 16-bit range: past 32 bits) */
}

static void *target_of(const struct cfw_mod *m, u32 i, u32 t)
{
    if (tgt[i].sink == 0)
        return m->inst[t] ? VFN(m->inst[t], INST_VT_TARGET, void *, int)(m->inst[t], tgt[i].id) : 0;
    return m->mix[t] ? VFN(m->mix[t], MIX_VT_TARGET, void *, int, int)(m->mix[t], m->slot[t], tgt[i].id) : 0;
}

int cfw_hand_waiting(void)
{
    struct cfw_mod *m = peek();
    return m && m->hand_voice;
}

/* A panel release can precede the next refresh of the playing buffer.
 * Only remember the offset here. The foreground tick can restore it once
 * the Sample voice is known to be current. Envelope targets are read-only. */
void cfw_hand_end(void)
{
    struct cfw_mod *m = peek();
    u32 hand = m ? m->ui.hand : 0;
    if (!hand)
        return;
    u32 t = (hand >> 8) & 7, bit = 1u << t;
    cfw_edit_lock();
    m->ui.hand = 0;
    if (m->s.amt[(hand >> 11) & 3][t][MT_NOTE] && (m->active[MT_NOTE] & bit)) {
        if (m->last[MT_NOTE][t] != m->base[MT_NOTE][t]) {
            m->hand_voice = (u32)m->inst[t];
            m->hand_base = m->base[MT_NOTE][t];
            m->hand_last = m->last[MT_NOTE][t];
        }
        m->active[MT_NOTE] &= (u8)~bit;
    }
    cfw_edit_unlock();
}

/* what the LFOs add to parameter i of track t right now, in its units (the home shows a track that need not be the
 * current one) */
s32 cfw_mod_live_t(u32 i, u32 t)
{
    struct cfw_mod *m = peek();
    if (!m || i >= MOD_TARGETS || t >= MOD_TRACKS || !any_amt(m, t, i))
        return 0;
    void *g = target_of(m, i, t);
    return g ? mod_of(m, i, t, AT(g, TG_MIN, s16), AT(g, TG_MAX, s16)) : 0;
}

/* step parameter p (0 .. SP_MICROTUNE) -> the live target it sets (-1: none: Sample, Start / End are read at note on;
 * Note is the pitch's base, set at each note on: cfw_mod_knob writes that, the Note target is an LFO's offset to it) */
static const s8 tg_of[SP_MICROTUNE + 1] = {MT_VOLUME, MT_PAN, MT_FILTER, MT_RESO, MT_BITS, MT_DRIVE, MT_NOTE, MT_DELAY,
                                           MT_REVERB, -1, -1, -1, MT_MICROTUNE};

/* value v for target i of track t's sounding voice, now: an LFO moving that target keeps moving around it (its new
 * base, lfo_write). The audio interrupt's LFO writes kept out by the caller (or it is the interrupt) */
static void mod_set(struct cfw_mod *m, u32 i, u32 t, s32 v)
{
    void *g = target_of(m, i, t);
    if (!g)
        return;
    if (m->active[i] >> t & 1) {
        s32 lo = AT(g, TG_MIN, s16), hi = AT(g, TG_MAX, s16);
        m->base[i][t] = (s16)v;
        v += mod_of(m, i, t, lo, hi);
        v = v < lo ? lo : v > hi ? hi : v;
        m->last[i][t] = (s16)v;
    }
    fw_tgt_set(g, 1, v);
}

/* a knob or the encoder changed step parameter p (stock's step mode, hooks.c): the sounding voices take the new value
 * at once (user, 2026-12-02: performance parameters live; envelope and sample playback at note on). The edited trigs
 * (held, or a selected track's: stock's selection then holds all its steps): per track the one its voice started from
 * if it is among them, else the last of them */
void cfw_mod_knob(void *app, u32 p)
{
    struct cfw_mod *m = peek();
    s32 i = p <= SP_MICROTUNE ? tg_of[p] : -1;
    char *sel = (char *)app + APP_CTRL + CTRL_SEL;
    const s8 *pairs = PTR(sel, SEL_PAIRS);
    u32 np = cfw_ptr_ok((void *)pairs) ? U32(pairs, PAIRS_COUNT) : 0, mask = U32(sel, SEL_TRACKS);
    if (!m || i < 0)
        return;
    cfw_edit_lock();
    for (u32 t = 0; t < MOD_TRACKS; t++) {
        void *ps = cfw_track_playing_step(app, t), *st = !np && (mask >> t & 1) ? ps : 0;
        for (u32 k = 0; k < np && k < PAIRS_MAX && st != ps; k++) {
            void *e = (u32)pairs[2 * k] == t ? cfw_app_step(app, (int)t, pairs[2 * k + 1]) : 0;
            st = (i == MT_NOTE ? cfw_step_plays(e) : cfw_step_on(e)) ? e : st; /* (a lock-only trig sets no pitch) */
        }
        s16 v;
        if (!cfw_step_on(st) || !(VFN(st, STEP_VT_GET_PARAM, u32, u32, s16 *)(st, p, &v) & 0xff))
            continue;
        if (i == MT_NOTE) { /* the voice's pitch base (stock: note x 100 - 6000 at each note on, 0x60112ca0) = the new
                             * note as it plays (through the scale); the Note target marked so the voice's update
                             * recomputes its rate from it (0x60112cd0) */
            u32 n = cfw_scale_track(t, (u32)v);
            void *g = target_of(m, MT_NOTE, t);
            if (g) {
                AT((char *)m->inst[t] + INST_PITCH, 0, s32) = (s32)(n > 119 ? 119 : n) * 100 - 6000;
                U8(g, TG_DIRTY) = 1;
            }
            continue;
        }
        mod_set(m, (u32)i, t, v);
    }
    cfw_edit_unlock();
}

/* a lock-only trig (chance.c, from the sequencer): its locked values go to track t's sounding voice as a note's would
 * (the LFOs take them as their new base); Note stays (a lock-only trig plays no note), Start / End, Attack / Decay too
 * (read at note on only) */
void cfw_mod_lock(u32 t, void *st, void *data, char *buf)
{
    if (t >= MOD_TRACKS) { /* a bank-2 track: stock's own per-parameter send (step vt+0x50) for the locked CC / macro
                            * knobs: a MIDI device gets CCs, a synth its macros, through each device's own CC table */
        static const u8 pp[8] = {8, 7, 5, 4, 2, 3, 13, 14}; /* knobs 3, 8, 11, 12, top then bottom */
        for (u32 i = 0; i < 8; i++) {
            s16 v = 0;
            if (!(VFN(st, STEP_VT_GET_PARAM, u32, u32, s16 *)(st, pp[i], &v) & 0xff))
                continue;
            /* This lock runs before the next note sets up its repeats. Ignore
             * the preceding note's filter ramp only for this controller.
             * Keep the device mapping, Chance draws and live Randomize. */
            u8 effect = pp[i] == SP_FILTER && data ? U8(data, PLAY_REPEAT_EFFECT) : 0;
            int ramp = effect == REPEAT_FILTER_A || effect == REPEAT_FILTER_B;
            if (ramp)
                U8(data, PLAY_REPEAT_EFFECT) = 0;
#ifdef SYNTH_MFX
            if (pp[i] == SP_FILTER)
                cfw_macro_filter(1);
#endif
            VFN(st, STEP_VT_APPLY, u32, u32, void *, void *)(st, pp[i], buf + BUF_CTX + t * BUF_TRACK_STRIDE, data);
#ifdef SYNTH_MFX
            if (pp[i] == SP_FILTER)
                cfw_macro_filter(0);
#endif
            if (ramp && !U8(data, PLAY_REPEAT_EFFECT))
                U8(data, PLAY_REPEAT_EFFECT) = effect;
        }
        return;
    }
    struct cfw_mod *m = peek();
    if (!m)
        return;
    for (u32 p = 0; p <= SP_MICROTUNE; p++) {
        s16 v = 0;
        if (tg_of[p] >= 0 && p != SP_NOTE && (VFN(st, STEP_VT_GET_PARAM, u32, u32, s16 *)(st, p, &v) & 0xff))
            mod_set(m, (u32)tg_of[p], t, v);
    }
}

/* the same for the current track (the knob pages) */
s32 cfw_mod_live(u32 i)
{
    struct cfw_mod *m = peek();
    return m ? cfw_mod_live_t(i, m->cur) : 0;
}

/* track t's voice: sounding (1) or not, and its note target's current value (cents; the pitch view, pages.c) */
int cfw_track_note(u32 t, s32 *cents)
{
    struct cfw_mod *m = peek();
    if (!m || t >= MOD_TRACKS || !m->inst[t])
        return 0;
    void *rd = (char *)m->inst[t] + INST_READER, *g = target_of(m, MT_NOTE, t);
    if (!g)
        return 0;
    *cents = AT(g, TG_CUR, s16);
    return U8(rd, RD_ACTIVE) != 0;
}

/* LFO target i is mapped on the current track (cfw_mod_live's yes / no: also while the LFO passes zero) */
int cfw_mod_mapped(u32 i)
{
    struct cfw_mod *m = peek();
    int b = 0;
    for (u32 l = 0; m && i < MOD_TARGETS && l < MOD_LFOS; l++)
        b |= m->s.amt[l][m->cur][i] ? 1 << l : 0; /* bit per LFO */
    return b;
}

/* the live targets: interrupt only */
static void lfo_write(struct cfw_mod *m)
{
    for (u32 i = 0; i < MT_START; i++) {
        for (u32 t = 0; t < MOD_TRACKS; t++) {
            u32 bit = 1u << t;
            u32 on = any_amt(m, t, i);
            if (!on && !(m->active[i] & bit))
                continue;
            /* The foreground may have published a returning voice before
             * it could undo the HAND offset. Do not adopt it as an LFO base. */
            if (i == MT_NOTE && m->hand_voice && m->hand_voice == (u32)m->inst[t])
                continue;
            void *g = target_of(m, i, t);
            if (!g)
                continue;
            s32 cur = AT(g, TG_CUR, s16), lo = AT(g, TG_MIN, s16), hi = AT(g, TG_MAX, s16);
            if (!(m->active[i] & bit)) { /* just mapped: what is there is the base */
                m->base[i][t] = (s16)cur;
                m->active[i] |= (u8)bit;
            } else if (cur != m->last[i][t]) { /* a note or the knob set a new value */
                m->base[i][t] = (s16)cur;
            }
            if (!on) { /* unmapped: give the value back */
                fw_tgt_set(g, 1, m->base[i][t]);
                m->active[i] &= (u8)~bit;
                continue;
            }
            s32 v = m->base[i][t] + mod_of(m, i, t, lo, hi);
            v = v < lo ? lo : v > hi ? hi : v;
            if (v != cur)
                fw_tgt_set(g, 1, v);
            m->last[i][t] = (s16)v;
        }
    }
}

/* ---- the envelope ------------------------------------------------------------------------------- */
/* the gain at t (0..1 of the region), the same in the audio path and on the screen. a, d: the stock Attack
 * and Decay as parts of the region; s: Sustain (0 = Off); r: Release. */
float cfw_env_gain(float t, float a, float d, float s, float r)
{
    float ga = a > 0.0f && t < a ? t / a : 1.0f, g;
    if (s > 0.0f) {
        float k = d > 0.0f ? (t - a) / d : 1.0f;
        k = k < 0.0f ? 0.0f : k > 1.0f ? 1.0f : k;
        g = 1.0f - (1.0f - s) * k;
    } else {
        g = d > 0.0f && 1.0f - t < d ? (1.0f - t) / d : 1.0f;
    }
    if (ga < g)
        g = ga;
    if (r > 0.0f && 1.0f - t < r)
        g *= (1.0f - t) / r;
    return g < 0.0f ? 0.0f : g;
}

/* A fully resident forward voice only. The reader can move by at most
 * ceil(128 * step) frames. Reserve three blocks at the end so the
 * level reaches zero a full block before wrap even with fractional pitch. */
static u32 loop_span(struct cfw_mod *m, u32 t, void *rd)
{
    if (!m->playing || !cfw_ram.stream || !(cfw_loop_mask(&m->s) & (1u << t)) || m->s.lpon[t] == 2 ||
        cfw_ram.view.pool_busy || (cfw_ram.view.audition & (1u << t)) ||
        U8(rd, RD_REVERSE) || !U8(rd, RD_ACTIVE))
        return 0;
    u32 irq;
    __asm__ volatile("mrs %0, ipsr" : "=r"(irq));
    u32 n = U32(rd, RD_START - 4), ch = U32(rd, RD_START - 8);
    float step = AT(rd, RD_STEP, float);
    if (!irq || !ch || ch > ST_MAXCH || n >= ST_MIN / (2 * ch) || !(step >= 0.5f && step <= 2.0f))
        return 0;
    u32 pos = U32(rd, RD_POS), a = U32(rd, RD_START), b = U32(rd, RD_END);
    u32 span = (u32)(step * AUDIO_BLOCK) + 1;
    return a <= pos && pos < b && b <= n && b - a >= 10 * span ? span : 0;
}

/* Called just before the stock render. If the level hasn't reached
 * silence, finish this note normally instead of splicing a loud seam. */
void cfw_mod_wrap(void *rd)
{
    struct cfw_mod *m = peek();
    if (!m || !cfw_loop_mask(&m->s))
        return;
    for (u32 t = 0; t < MOD_TRACKS; t++)
        if (m->inst[t] && (char *)m->inst[t] + INST_READER == rd) {
            u32 span = loop_span(m, t, rd);
            if (span && U32(rd, RD_END) - U32(rd, RD_POS) <= span && !AT(rd, RD_LEVEL, s16)) {
                U32(rd, RD_POS) = U32(rd, RD_START);
                U32(rd, RD_POS - 4) = 0;
            }
            return;
        }
}

static void loop_fade(struct cfw_mod *m, u32 t, void *rd)
{
    u32 span = loop_span(m, t, rd);
    if (!span)
        return;
    u32 pos = U32(rd, RD_POS), in = pos - U32(rd, RD_START), out = U32(rd, RD_END) - pos;
    out = out > 3 * span ? out - 3 * span : 0;
    u32 d = in < out ? in : out;
    if (d < 3 * span) {
        u32 limit = (d << 16) / (3 * span);
        if (U32(rd, RD_GAIN) > limit)
            U32(rd, RD_GAIN) = limit;
    }
}

/* per voice, per block, in the audio interrupt; after fw_reader_gain */
void cfw_mod_block(void *rd)
{
    struct cfw_mod *m = peek();
    if (!m)
        return;
    u32 now = fw_millis, dt = now - m->ms;
    if (dt >= BLOCK_MS) {
        m->ms = now;
        if (dt < 100)
            lfo_advance(m, dt);
        trigger_block(m, dt < 100 ? dt : 0);
        lfo_write(m);
    }
    u32 pos = U32(rd, RD_POS), rev = U8(rd, RD_REVERSE);
    { /* the playheads' voice table: this voice, its position, when it (re)started */
        u32 k = 0, old = 0;
        while (k < LIVE_N && m->live[k].rd != rd)
            k++;
        if (k == LIVE_N) {
            for (u32 i = 1; i < LIVE_N; i++)
                if (now - m->live[i].ms > now - m->live[old].ms)
                    old = i;
            k = old;
            m->live[k].rd = rd;
            m->live[k].born = now;
        } else if (now - m->live[k].ms > LIVE_MS || (rev ? pos > m->live[k].pos : pos < m->live[k].pos)) {
            m->live[k].born = now; /* a new note on the same voice (its position back at the start) */
        }
        m->live[k].ms = now;
        m->live[k].pos = pos;
    }
    u32 t = 0;
    while (t < MOD_TRACKS && (char *)m->inst[t] + INST_READER != (char *)rd)
        t++;
    if (t == MOD_TRACKS)
        return;
    if (!m->s.sus[t] && !m->s.rel[t]) {
        if (m->s.kbd == CFW_LOOP_TAG)
            loop_fade(m, t, rd);
        return;
    }
    s32 lo = (s32)U32(rd, RD_BLOCK0), hi = (s32)U32(rd, RD_BLOCK1); /* the played region, in blocks, first to last */
    s32 first = rev ? hi : lo, last = rev ? lo : hi, total = last - first, p = (s32)(pos >> 7) + 1 - first;
    if (total < 0)
        total = -total, p = -p;
    if (total <= 0)
        return;
    s32 ab = (s32)U32(rd, RD_ATTACK_END) - first, db = last - (s32)U32(rd, RD_DECAY_START);
    ab = ab < 0 ? -ab : ab;
    db = db < 0 ? -db : db;
    if (db <= 3) /* the stock 3 blocks against a click count as no Decay */
        db = 0;
    float ft = (float)total, tt = (float)p / ft;
    tt = tt < 0.0f ? 0.0f : tt > 1.0f ? 1.0f : tt;
    float g;
    if (m->s.sus[t]) {
        g = cfw_env_gain(tt, (float)ab / ft, (float)db / ft, (float)m->s.sus[t] / 100.0f, (float)m->s.rel[t] / 100.0f);
        float min_r = 3.0f / ft; /* no click at the end */
        if (1.0f - tt < min_r)
            g *= (1.0f - tt) / min_r;
    } else { /* the stock gain, faded */
        float r = (float)m->s.rel[t] / 100.0f;
        g = (float)U32(rd, RD_GAIN) / 65536.0f;
        if (1.0f - tt < r)
            g *= (1.0f - tt) / r;
    }
    U32(rd, RD_GAIN) = (u32)(g * 65536.0f);
    if (m->s.kbd == CFW_LOOP_TAG)
        loop_fade(m, t, rd);
}

/* a note reads Start / End / Attack / Decay (audio interrupt): the LFO's value for this note */
s32 cfw_mod_note(void *target, s32 value)
{
    struct cfw_mod *m = peek();
    if (!m)
        return value;
    for (u32 t = 0; t < MOD_TRACKS; t++) {
        u32 off = (u32)((char *)target - (char *)m->inst[t]);
        if (!m->inst[t] || off >= 0x100)
            continue;
        /* The stock note-on reads Start once per hit, even without a Start mapping.
         * Check the actual target to ignore the other three reads and rejected trigs. */
        void *start = 0;
        if (cfw_extra(&m->s)) {
            u32 routes = 0;
            for (u32 l = 0; l < MOD_LFOS; l++)
                routes |= m->s.spare_er[TRG_BASE + l];
            if (routes & (1u << t)) {
                start = target_of(m, MT_START, t);
                if (start && start == target) {
                    const struct jam *j = &m->jam;
                    u8 bit = (u8)(1u << t);
                    int half = j->source == t + 1 && j->grid_pitch == 3 && j->trg_half;
                    for (u32 l = 0; l < MOD_LFOS; l++) {
                        u8 eligible = m->s.spare_er[TRG_BASE + l] & bit;
                        m->local[l].pending |= eligible;
                        m->local[l].half = (u8)((m->local[l].half & ~bit) | (half ? eligible : 0));
                    }
                }
            }
        }
        for (u32 i = MT_START; i < MOD_TARGETS; i++) {
            if (!any_amt(m, t, i))
                continue;
            void *g = i == MT_START && start ? start : target_of(m, i, t);
            if (g != target)
                continue;
            s32 lo = AT(g, TG_MIN, s16), hi = AT(g, TG_MAX, s16), v = value + mod_of(m, i, t, lo, hi);
            return v < lo ? lo : v > hi ? hi : v;
        }
        return value;
    }
    return value;
}

/* ---- where the voices are (the moving playheads) ---------------------------------------------- */
/* the voices playing this sample now, heard in the last LIVE_MS, the newest note first (the audio interrupt writes the
 * table: copied first, then read): positions 0 .. 32768 of the sample. Returns how many (at most max). */
int cfw_voice_heads(const struct sample *smp, u32 *pos, int max)
{
    struct cfw_mod *m = peek();
    struct live_voice v[LIVE_N];
    u32 now = fw_millis;
    int n = 0;
    if (!m || !smp->frames || !smp->ch[0])
        return 0;
    for (u32 i = 0; i < LIVE_N; i++)
        v[i].rd = m->live[i].rd, v[i].ms = m->live[i].ms, v[i].born = m->live[i].born;
    float k = 32768.0f / (float)smp->frames;
    while (n < max) {
        s32 best = -1;
        for (u32 i = 0; i < LIVE_N; i++)
            if (v[i].rd && now - v[i].ms <= LIVE_MS && U8(v[i].rd, RD_ACTIVE) && PTR(v[i].rd, RD_DATA) == smp->ch[0] &&
                (best < 0 || now - v[i].born < now - v[best].born))
                best = (s32)i;
        if (best < 0)
            break;
        u32 f = U32(v[best].rd, RD_POS);
        pos[n++] = f >= smp->frames ? 32768u : (u32)((float)f * k);
        v[best].rd = 0;
    }
    return n;
}

void *cfw_mod_reader(u32 t)
{
    struct cfw_mod *m = peek();
    return m && t < MOD_TRACKS && m->inst[t] ? (char *)m->inst[t] + INST_READER : 0;
}

/* sample track t's voice, if it plays smp now: *from = a frame into its region (its low end, reverse too) in Start's
 * units (0 .. SP_POS_MAX): past the Start it began at however that was rounded to frames, inside that part when the
 * part is a frame and a half long at least; *pos = where it is (0 .. 32768). 0 = it doesn't. */
int cfw_track_voice(u32 t, const struct sample *smp, u32 *from, u32 *pos)
{
    const char *rd = cfw_mod_reader(t);
    if (!rd || !U8(rd, RD_ACTIVE) || !smp->frames || PTR(rd, RD_DATA) != (const void *)smp->ch[0])
        return 0;
    u32 f = U32(rd, RD_POS);
    float k = 1.0f / (float)smp->frames;
    *from = (u32)((float)(U32(rd, RD_START) + 1) * (float)SP_POS_MAX * k);
    *pos = f >= smp->frames ? 32768u : (u32)((float)f * 32768.0f * k);
    return 1;
}

/* the mixer's meters (pages.c): the peak of sample track t's voice over its next 256 frames, 0 .. 32767 (0 = silent) */
u32 cfw_track_peak(u32 t)
{
    void *rd = cfw_mod_reader(t);
    if (!rd || !U8(rd, RD_ACTIVE))
        return 0;
    u32 pk = 0, at = U32(rd, RD_POS);
    s8 mm[2];   /* streamed past the pool's start: the waveform part it is in */
    if (cfw_st_minmax(PTR(rd, RD_DATA), at, at + 256, mm))
        return (u32)(mm[1] > -mm[0] ? mm[1] : -mm[0]) << 8;
    for (u32 c = 0; c < ST_MAXCH; c++) { /* (the right channel: 0 = mono) */
        const s16 *d = PTR(rd, RD_DATA + 4 * c);
        if (!cfw_ptr_ok(d) || !cfw_ptr_ok(d + at) || !cfw_ptr_ok(d + at + 256))
            break;
        for (u32 i = 0; i < 256; i += 2) {
            s32 y = d[at + i];
            u32 a = (u32)(y < 0 ? -y : y);
            pk = a > pk ? a : pk;
        }
    }
    return pk;
}

/* how far sample track t's voice is through its region: 0 .. 1, or -1 when it isn't sounding */
float cfw_voice_progress(u32 t)
{
    void *rd = cfw_mod_reader(t);
    if (!rd || !U8(rd, RD_ACTIVE))
        return -1.0f;
    u32 lo = U32(rd, RD_START), hi = U32(rd, RD_END), f = U32(rd, RD_POS);
    if (hi <= lo)
        return -1.0f;
    float x = ((float)f - (float)lo) / (float)(hi - lo);
    if (U8(rd, RD_REVERSE))
        x = 1.0f - x;
    return x < 0.0f ? 0.0f : x > 1.0f ? 1.0f : x;
}

/* the moving playheads over a waveform window [v0, v0 + sp) of the sample, at x .. x + wd */
void cfw_draw_heads(const struct sample *smp, int x, int wd, int y0, int y1, u32 v0, u32 sp)
{
    u32 pos[4];
    int n = cfw_voice_heads(smp, pos, 4);
    if (!n || !sp)
        return;
    dl(DL_COLOR_RGB(UI_PLAYHEAD));
    dl(DL_LINE_WIDTH(16));
    dl(DL_BEGIN(PRIM_LINES));
    for (int i = 0; i < n; i++)
        if (pos[i] >= v0 && pos[i] < v0 + sp)
            vline((x + (int)((pos[i] - v0) * (u32)wd / sp)) * SUB + 8, y0, y1);
    dl(DL_END);
}

/* a playing slice lit, a .. z of the sample (0 .. SP_POS_MAX), over the same window (Start / End, the Slicer) */
void cfw_draw_lit(u32 a, u32 z, int x, int wd, int y0, int y1, u32 v0, u32 sp)
{
    a = a < v0 ? v0 : a;
    z = z > v0 + sp ? v0 + sp : z;
    if (a >= z)
        return;
    dl(DL_COLOR_A(60u));
    ui_rect(UI_PLAYHEAD, x + (int)((a - v0) * (u32)wd / sp) - 1, y0 - 1, x + (int)((z - v0) * (u32)wd / sp) + 1, y1 + 1, 1);
    dl(DL_COLOR_A(255u));
}

/* ---- settings: one small file per project -------------------------------------------------------- */
/* LFO l .. 3 as a new project has them (all their bytes: an old file's widening writes over moved data) */
static void lfo_defaults(struct mod_lfo *f, u32 l)
{
    static const u8 shape[MOD_LFOS] = {LFO_SINE, LFO_TRI, LFO_SQUARE, LFO_RANDOM}, rate[MOD_LFOS] = {40, 24, 32, 16};
    for (; l < MOD_LFOS; l++) {
        struct mod_lfo *x = &f[l];
        x->shape = shape[l], x->sync = 0, x->rate = rate[l], x->div = 5, x->depth = 100, x->retrig = 0;
        x->polarity = 0;
    }
}

static void defaults(struct mod_save *s)
{
    cfw_zero(s, sizeof *s);
    s->magic = SAVE_MAGIC;
    lfo_defaults(s->l, 0);
}

/* a project's settings file: "/Projects/cfwMod." + its name (31 characters at most, '/' and '\\' as '_'); Delete
 * Project removes it by the same path (delproj.c) */
char *cfw_mod_file_path(char *buf, const char *name)
{
    char *p = cfw_put_str(buf, "/Projects/cfwMod.");
    for (u32 i = 0; i < PROJ_NAME_LEN - 1 && name[i]; i++)
        *p++ = name[i] == '/' || name[i] == '\\' ? '_' : name[i];
    *p = 0;
    return buf;
}

/* a project of that name is saved on the card: /Projects/<name>/settings opens */
static __attribute__((noinline)) int project_saved(const char *name)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    char path[80], *p = cfw_put_str(path, "/Projects/");
    for (u32 i = 0; i < PROJ_NAME_LEN - 1 && name[i]; i++)
        *p++ = name[i];
    ui_put_s(p, "/settings");
    if (!cfw_fopen(f, path, FA_READ))
        return 0;
    fw_file_close(f);
    return 1;
}

/* settings as read from a file: in range */
static int valid(const struct mod_save *r)
{
    int ok = r->magic == SAVE_MAGIC;
    for (u32 l = 0; l < MOD_LFOS; l++)
        ok &= r->l[l].shape < LFO_SHAPES && r->l[l].rate < LFO_RATES && r->l[l].div < LFO_DIVS && r->l[l].depth <= 100 &&
              r->l[l].sync < 2 && r->l[l].retrig < 2;
    for (u32 i = 0; i < sizeof r->amt; i++) {
        s32 am = ((const s8 *)r->amt)[i];
        ok &= am >= -100 && am <= 100;
    }
    for (u32 q = 0; q < MOD_LFOS; q++)
        for (u32 l = 0; l < MOD_LFOS; l++)
            ok &= r->rmod[q][l] >= -100 && r->rmod[q][l] <= 100 && (q != l || !r->rmod[q][l]);
    for (u32 t = 0; t < MOD_TRACKS; t++) {
        const u16 *c = r->cut[t]; /* (lps / lpe: slicer.c list() bounds them) */
        ok &= r->sus[t] <= 100 && r->rel[t] <= 100 && r->lpon[t] < 3 && (r->ftype[t] & ~FT_24) <= FT_BP && /* a type, */
              r->famt[t] <= 100 && r->crush[t] <= 12 && c[0] <= MOD_SLICES && r->sat[t] <= 4;                     /* bit 0x10 24 dB */
        for (u32 k = 1; k < c[0] && k < MOD_SLICES; k++) /* the cuts rising, inside the sample (audition plays them) */
            ok &= c[k] > (k > 1 ? c[k - 1] : 0) && c[k] <= SP_POS_MAX;
    }
    for (u32 i = 0; i < sizeof r->pcol; i++)
        ok &= r->pcol[i] <= TRACK_PAL;
    for (u32 t = 0; t < 16; t++)
        ok &= r->tsc[t] <= SCALES && r->trt[t] <= 12;
    return ok;
}

/* The open project's copy in /workspace (stock keeps the open project there, Save / Reset writes it, a restart
 * reopens it): the project's name, then the settings. Written with every change, saved project or not, so the LFOs
 * come back after a restart as the rest of the open project does (user, 2026-11-20: only a full project save kept
 * them). Read once per boot, for the project the workspace reopens. */
#define WS_PATH "/workspace/cfwMod"
#define WS_BOOT_MS 30000
struct ws_file {
    char name[PROJ_NAME_LEN];
    struct mod_save s;
};

/* an older file (n bytes read): what it lacks is zero (loops off, nothing moves a rate, Filter TYPE Bipolar, no crush,
 * no MIDI FX, no pattern colours, no cut lists: slicer.c makes them from lps / lpe); the size as read, or the full size
 * when widened */
static int widen(struct mod_save *r, int n)
{
    static const u16 size[] = {SAVE_SIZE_4, SAVE_SIZE_6, SAVE_SIZE_7, SAVE_SIZE_8, SAVE_SIZE_9, SAVE_SIZE_10, SAVE_SIZE_11,
                               SAVE_SIZE_12, SAVE_SIZE_13}; /* (their magics are consecutive) */
    if (n < 4)
        return n;
    u32 k = r->magic - SAVE_MAGIC_4;
    if (k < sizeof size / sizeof *size && n == size[k]) {
        cfw_zero((u8 *)r + size[k], sizeof *r - size[k]);
        r->magic = SAVE_MAGIC;
        return (int)sizeof *r;
    }
    return n;
}

/* two project names are the same (up to and including b's terminator, at most PROJ_NAME_LEN bytes) */
static int same_name(const char *a, const char *b)
{
    for (u32 i = 0; i < PROJ_NAME_LEN; i++) {
        if (a[i] != b[i])
            return 0;
        if (!b[i])
            break;
    }
    return 1;
}

/* A new project starts a new random sequence. Save As keeps the live one. */
static void settings_set(struct cfw_mod *m, const struct mod_save *src)
{
    cfw_edit_lock();
    m->ui.hand = 0;
    m->hand_voice = 0;
    if (src)
        cfw_copy(&m->s, src, sizeof *src);
    else
        defaults(&m->s);
    cfw_zero(m->local, sizeof m->local);
    /* A set without Jam settings must sound as authored, even after an
     * active performance. Keep display preferences and release ownership.
     * Save As carries the live state and never goes through settings_set. */
    struct jam *j = &m->jam;
    cfw_links_reset(&m->thin);
    j->request = j->line = j->cycle_track = j->latch = j->pulse_on = j->avoid_ref = j->vary_links = j->variation_tap = 0;
    j->variation_keys = 0;
    j->trg_half = j->wander = 0;
    j->live_cc = j->reply = 0;
    j->reply_busy[0] = j->reply_busy[1] = 0;
    j->usb_grid = 0;
    j->usb_abort = 1;
    j->key_reply = 0;
    j->key_abort = 1;
    j->chain = j->energy = j->chain_row = 0;
    j->chain_seen = j->chain_count = j->chain_due = j->chain_seed = 0;
    j->gate_hold = j->loop_rows = j->fill = j->pulse.state = j->last_line = j->last_target = 0;
    j->drop_latch = j->cancel = j->reset_history = 1;
    j->auto_ref = j->auto_len = j->auto_warn = 0;
    cfw_zero(j->dest, sizeof j->dest);
    cfw_edit_unlock();
#ifdef PATCH_EDIT
    cfw_rand_reset();
#endif
}

/* load() now also checks the project after a workspace restore. Keep
 * these two large temporary buffers in consecutive, disjoint frames. */
static __attribute__((noinline)) u32 load_ws(struct cfw_mod *m, const char *name)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    struct ws_file r;
    if (!cfw_fopen(f, WS_PATH, FA_READ))
        return 0;
    int n = fw_file_read(f, &r, sizeof r) - PROJ_NAME_LEN; /* (the copies before LFO -> rate, Filter TYPE, ...) */
    u32 generation = n >= 4 ? r.s.magic : 0;
    int ok = widen(&r.s, n) == (int)sizeof r.s && valid(&r.s) && same_name(r.name, name);
    fw_file_close(f);
    if (ok)
        settings_set(m, &r.s);
    return ok ? generation : 0;
}

/* On restart, mode is the original workspace magic. Only validated layouts
 * have ordered generations. Equal generations tell us nothing about age. */
enum { OPEN_PROJECT, SAVE_PROJECT };

/* a settings file (an older one widened; the two-LFO one: LFO 3 and 4 get the defaults); anything out of range = none */
static u32 load(struct cfw_mod *m, u32 mode)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    char path[64];
    struct mod_save r; /* what the file holds, then the settings */
    int ok = 0, there = cfw_fopen(f, cfw_mod_file_path(path, m->name), FA_READ);
    if (there) {
        int n = fw_file_read(f, &r, sizeof r);
        u32 generation = n >= 4 ? r.magic : 0;
        n = widen(&r, n);
        if (n == (int)SAVE_SIZE_2 && r.magic == SAVE_MAGIC_2) { /* widen in place: sus / rel / l[0..1] stay */
            u8 *b = (u8 *)&r;
            const u32 old_amt = 36, n_amt = 2 * MOD_TRACKS * MOD_TARGETS, new_amt = (u32)((u8 *)r.amt - b);
            for (u32 i = n_amt; i-- > 0;) /* amt[0..1] up to its new place (from the end: the ranges overlap) */
                b[new_amt + i] = b[old_amt + i];
            for (u32 i = new_amt + n_amt; i < sizeof r; i++) /* amt[2..3]: nothing mapped */
                b[i] = 0;
            lfo_defaults(r.l, 2); /* LFO 3 and 4: as a new project's (the live settings untouched until it checks out) */
            r.magic = SAVE_MAGIC;
            n = (int)sizeof r;
        }
        ok = n == (int)sizeof r && valid(&r);
        fw_file_close(f);
        if (ok && mode > SAVE_PROJECT)
            for (u32 i = 0; i < sizeof r; i++)
                if (((const u8 *)&r)[i] != ((const u8 *)&m->s)[i]) {
                    if (generation > mode)
                        mode = OPEN_PROJECT;
                    else
                        ok = 0; /* keep the working edits, protect the saved project */
                    break;
                }
    }
    m->ondisk = ok ? 2 : 1;
    m->unread = (u8)(there && !ok);
    if (mode == OPEN_PROJECT)
        settings_set(m, ok ? &r : 0);
    return mode;
}

/* A named legacy workspace at / can belong to a saved project
 * even without a readable Jam cache. Never infer ownership for
 * the default unsaved "Project" or for the boot placeholder. */
static __attribute__((noinline)) u32 restore_workspace(struct cfw_mod *m, u32 restored, int ondisk)
{
    if (ondisk || !cfw_str_eq(m->name, "Project")) {
        if (ondisk || project_saved(m->name)) {
            u32 cache = restored;
            restored = load(m, cache); /* zero means Open */
            if (cache && !restored)
                m->ws_read = 2; /* an older layout may hold recent edits */
        } else {
            if (!restored)
                settings_set(m, 0);
            m->unread = 1; /* unresolved root, keep ondisk at zero until Save */
        }
    } else if (!restored)
        settings_set(m, 0);
    return restored;
}

#define FA_CREATE_NEW 0x04 /* FatFs, verified on all three profiles by vdev_j44_file.py */

/* a settings file opened to be written over in place when it is there: no truncation and new clusters, so one data
 * write and the directory entry instead of ~10 card writes (FAT, both copies, FSInfo; hardware 2026-12-12: each save
 * held the screen ~100 ms). Its size only grows (an older, shorter file grows; bytes past ours are never read: the
 * readers ask for sizeof); else made new. */
static int open_w(void *f, const char *path, int update)
{
    /* A failed read-open can mean a card error as well as a missing file.
     * FA_CREATE_NEW fails on an existing path, even after a transient fault.
     * Never fall back to CREATE_ALWAYS, which could truncate an unknown tail. */
    return (update && cfw_fopen(f, path, FA_WRITE)) || cfw_fopen(f, path, FA_WRITE | FA_CREATE_NEW);
}

/* the project's own file when it is saved on the card, and always the workspace copy */
static int save(struct cfw_mod *m) /* 0: a write failed (a card error): saved again later */
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    char path[64];
    int ok = 1;
    if (m->ondisk && !m->unread) {
        int update = m->ondisk == 2;
        if (open_w(f, cfw_mod_file_path(path, m->name), update)) {
            m->ondisk = 2; /* a short first write or a failed close can be retried in place */
            ok = fw_file_write(f, &m->s, sizeof m->s) == (int)sizeof m->s;
            ok = fw_file_close(f) && ok;
        } else if (update)
            ok = 0;
        else
            m->unread = 1; /* lock this name, warn and keep edits in the workspace */
    }
    if (!open_w(f, WS_PATH, 1))
        return 0;
    ok = fw_file_write(f, m->name, PROJ_NAME_LEN) == (int)PROJ_NAME_LEN && ok;
    ok = fw_file_write(f, &m->s, sizeof m->s) == (int)sizeof m->s && ok;
    return fw_file_close(f) && ok;
}

static const float frac8[8] = {1.0f, 1.0905f, 1.1892f, 1.2968f, 1.4142f, 1.5422f, 1.6818f, 1.8340f};
static const u16 div_beats[LFO_DIVS] = {768, 384, 192, 96, 48, 24, 16, 12, 8, 6, 4, 3}; /* in 1/24 beat (triplets exact) */

/* 2 ^ (o / 16384), o clamped to +-4 octaves; within 0.3 % (no libm here) */
static float pow2(s32 o)
{
    o = o < -65536 ? -65536 : o > 65536 ? 65536 : o;
    s32 n = (o + 65536) >> 14; /* 0 .. 8: the octave, from -4 */
    float f = (float)((o + 65536) & 16383) / 16384.0f, p = 1.0f + f * (0.6565f + 0.344f * f);
    return p * (float)(1u << n) / 16.0f;
}

float cfw_lfo_hz(u32 rate)
{
    return 0.05f * frac8[rate & 7] * (float)(1u << (rate >> 3)); /* 0.05 Hz .. 46.9 Hz */
}

/* main loop */
/* Keep the temporary pitch restore separate from the timing loop. */
static __attribute__((noinline)) void restore_hand_pitch(struct cfw_mod *m)
{
    for (u32 t = 0; t < MOD_TRACKS; t++) {
        if ((u32)m->inst[t] != m->hand_voice)
            continue;
        void *g = target_of(m, MT_NOTE, t);
        if (g && AT(g, TG_CUR, s16) == m->hand_last)
            fw_tgt_set(g, 1, m->hand_base);
        m->active[MT_NOTE] &= (u8)~(1u << t);
        m->hand_voice = 0;
        break;
    }
}

void cfw_mod_tick(void *app)
{
    void **slot = cfw_pages_mod(1);
    if (!slot)
        return;
    struct cfw_mod *m = *slot;
    if (!m || m->magic != MOD_MAGIC) {
        if (!(m = cfw_state_make(slot, sizeof *m, MOD_MAGIC)))
            return;
        defaults(&m->s);
        m->ms = fw_millis;
    }
    cfw_thin_tick(&m->thin, (char *)app + APP_CTRL + CTRL_RND);
    /* Resolve project ownership before a returning voice can consume a
     * pending restore. A Save As keeps the same instruments. */
    void *proj = PTR((char *)app + APP_PATMGR, PM_PROJECT);
    int valid_project = cfw_ptr_ok(proj);
    char *name = valid_project ? (char *)proj + PROJ_NAME : 0;
    const char *path = valid_project ? (const char *)proj + PROJ_DIR : 0;
    u32 len = 0;
    while (name && len < PROJ_NAME_LEN && name[len])
        len++;
    int same = name && m->loaded && (len >= PROJ_NAME_LEN - 1 || (u8)name[PROJ_NAME_LEN - 1] == NAME_MARK) &&
               same_name(m->name, name);
    int ondisk = path && path[0] == '/' && path[1] != 0;
    /* First Save may change the directory without rewriting the name.
     * An unresolved root source can only create a new destination. */
    if (ondisk && !m->ondisk && m->unread)
        same = 0;
    int carry = !same && m->loaded && ondisk && U32(proj, PROJ_OP) == OP_SAVE;
    if (valid_project && !same && !carry) {
        m->hand_voice = 0;
        if (m->ui.hand)
            cfw_hand_end();
    }
    /* the voices */
    void *seq = PTR(app, APP_SEQ_PTR);
    int sq = cfw_ptr_ok(seq) && cfw_ptr_ok(*(void **)seq);
    char *buf = sq ? VFN(seq, SEQ_VT_PLAY_BUF, char *)(seq) : 0;
    if (!cfw_ptr_ok(buf))
        buf = 0;
    cfw_jam_main(&m->jam, app, buf);
    for (u32 t = 0; t < MOD_TRACKS; t++) {
        void **ctx = buf ? (void **)(buf + BUF_CTX + t * BUF_TRACK_STRIDE) : 0;
        void *inst = ctx ? ctx[0] : 0, *mix = ctx ? ctx[1] : 0;
        if (!cfw_ptr_ok(inst) || !cfw_ptr_ok(mix) || U32(inst, 0) != (u32)fw_inst_vt_sample)
            inst = mix = 0;
        if (m->ui.hand && ((m->ui.hand >> 8) & 7) == t && m->inst[t] != inst)
            cfw_hand_end();
        m->inst[t] = inst;
        m->mix[t] = mix;
        if (inst)
            m->slot[t] = (u8)(u32)ctx[2];
    }
    if (sq) { /* a new play from the start: phases that restart with it */
        u8 pl = VFN(seq, SEQ_VT_PLAYING, u8)(seq) & 1;
        if (pl && !m->playing)
            for (u32 l = 0; l < MOD_LFOS; l++)
                if (m->s.l[l].retrig) {
                    cfw_edit_lock();
                    m->phase[l] = 0;
                    m->cyc[l] = 0;
                    cfw_edit_unlock();
                }
#ifdef SYNTH_MFX
        if (valid_project && !same && !carry)
            cfw_macro_end(0);
        else if (!pl && m->playing)
            cfw_macro_end(1);
#endif
        if (!pl && m->playing) {
            if (m->ui.hand)
                cfw_hand_end();
            /* A ringing sample keeps its depth until its next attack. */
            cfw_jam_stop();
        }
        m->playing = pl;
    }
    /* the track of the last step pad touched */
    void *ctrl = (char *)app + APP_CTRL;
    void *pairs = PTR((char *)ctrl + CTRL_SEL, SEL_PAIRS);
    if (cfw_ptr_ok(pairs) && U32(pairs, PAIRS_COUNT)) {
        u32 t = U8(pairs, 0);
        if (t < MOD_TRACKS)
            m->cur = (u8)t;
    }
    /* the track being worked on in the LFO screens is the one the knob pages follow */
    struct mod_ui *fu = &m->ui;
    if (cfw_ram.view.wmode == WMODE_LFO && fu->focus)
        m->cur = (u8)cfw_first_track(fu->focus);
    /* rates */
    float bpm = valid_project ? AT(proj, PROJ_TEMPO, float) : 120.0f;
    if (!(bpm > 10.0f && bpm < 1000.0f))
        bpm = 120.0f;
    if (m->ui.hand & HAND_MOVE)
        cfw_wander_tick(&m->ui, &m->s, bpm, m->playing);
    for (u32 l = 0; l < MOD_LFOS; l++) {
        const struct mod_lfo *f = &m->s.l[l];
        float hz = f->sync ? bpm * 0.4f / (float)div_beats[f->div] : cfw_lfo_hz(f->rate);
        s32 oct = 0; /* the other LFOs on this one's rate: octaves in 1/16384 */
        for (u32 q = 0; q < MOD_LFOS; q++)
            if (m->s.rmod[q][l])
                oct += (m->out[q] >> 1) * (s32)m->s.l[q].depth / 100 * (s32)m->s.rmod[q][l] / 50; /* (+-2 octaves, slice.h) */
        hz *= pow2(oct);
        m->inc[l] = (u32)(hz * 4294967.0f); /* per ms */
    }
    /* nothing sounding: the interrupt doesn't run this; keep the LFOs moving for the screen (the time read under the
     * lock: the interrupt moves m->ms too) */
    cfw_edit_lock();
    if (m->hand_voice)
        restore_hand_pitch(m);
    u32 now = fw_millis, dt = now - m->ms;
    if (dt > 20) {
        m->ms = now;
        lfo_advance(m, dt < 1000 ? dt : 0);
    }
    cfw_edit_unlock();
    cfw_lfo_blink(ctrl);
    /* the LFO panel moves: the menu screen's own update doesn't run every pass */
    struct cfw_view *pv = &cfw_ram.view;
    if (pv->magic != VIEW_MAGIC || pv->wmode != WMODE_LFO)
        m->ui.opened = 0;
    if (pv->wmode == WMODE_LFO && cfw_view_alive(pv) && m->ui.scr) {
        if (!m->ui.opened) /* fallback if the UI state was reset while open */
            cfw_lfo_opened(ctrl);
        cfw_lfo_close_if_left(m->ui.scr);
        if (pv->wmode == WMODE_LFO && cfw_lfo_due())
            ui_anim(pv->disp, (u32)pv->slot); /* in step with stock's frames */
    }
    /* the project's settings (LFOs, Sustain / Release): they belong to one project.
     * Which project: its name, plus a mark of ours in the name buffer's last byte (past the end of any name shorter
     * than 31): stock writes the name with a zero-padding copy on New Project (FUN_600cca20, name "Project" again),
     * Open and Save As, so a gone mark = another project even when the name is the same. A new project (path "/")
     * starts with everything off and keeps no file until it is saved; Save As (stock's last file operation a save,
     * PROJ_OP) keeps the LFOs under the new name; Open loads that project's file (none = everything off). (User,
     * 2026-11-20: the LFOs stayed on in a new project.) */
    if (valid_project) {
        if (m->ws_read > 1) {
            /* Wait for the UI before autosaving, but never block Open or New. */
            if (!cfw_toast(m->ws_read == 2 ? "Project chosen" : "Cache skipped") && same)
                return;
            m->ws_read = 1;
        }
        if (!same) {
            cfw_slicer_unlatch(); /* includes active pad readers, even on a project-wide pool reset */
            /* A saved project without settings may still be clean after boot.
             * Only Save As needs to resolve that uncertainty before choosing
             * whether to allow an update of an existing destination. */
            if ((m->dirty && m->loaded) || (carry && m->ondisk == 1 && !m->unread))
                save(m); /* the project left behind keeps its settings */
            /* the first project seen after a boot (the boot may name a placeholder first): read the workspace copy */
            int boot = !m->ws_read && now < WS_BOOT_MS;
            int create_only = carry && (m->ondisk == 1 || m->unread);
            int blocked = create_only && m->ondisk && m->unread && same_name(m->name, name);
            for (u32 i = 0; i < PROJ_NAME_LEN; i++)
                m->name[i] = i + 1 < PROJ_NAME_LEN ? name[i] : 0;
            m->ondisk = m->dirty = m->unread = 0; /* load() sets the new project's file state */
            u32 restored = boot && !carry && name[0] ? load_ws(m, m->name) : 0;
            /* New also reports OP_WORKSPACE. Consume the boot opportunity on
             * the first named workspace, even if the settings did not load. */
            int workspace = name[0] && U32(proj, PROJ_OP) == OP_WORKSPACE;
            if (restored || workspace || (!boot && name[0]))
                m->ws_read = !m->ws_read && !boot && workspace ? 3 : 1;
            int named_root = !ondisk && workspace && !cfw_str_eq(m->name, "Project");
            if (restored || named_root) {
                restored = restore_workspace(m, restored, ondisk);
            } else if (carry) { /* Save As: the settings go with the project, written under the new name (over a file
                                 * already there: protect unrecognised settings even on a same-name save) */
                if (create_only) {
                    /* Different spellings can address the same FAT entry. From an
                     * uncertain source, only a new name can receive these settings. */
                    m->ondisk = 1;
                    m->unread = (u8)blocked;
                } else
                    load(m, SAVE_PROJECT);
                m->dirty = 1;
                m->dirty_ms = now;
            } else if (ondisk) { /* Open: its own file, none = everything off */
                load(m, OPEN_PROJECT);
            } else { /* a new project: everything off */
                settings_set(m, 0);
            }
            m->loaded = 1;
            /* A rejected working copy, or one we could not compare, must
             * retain its original generation until the next edit or save. */
            if ((!boot && name[0] && !named_root && m->ws_read != 3) || (restored && m->ondisk == 2)) {
                m->dirty = 1;
                m->dirty_ms = now;
            }
            if (len < PROJ_NAME_LEN - 1)
                name[PROJ_NAME_LEN - 1] = (char)NAME_MARK;
        } else {
            if (ondisk && !m->ondisk)
                load(m, SAVE_PROJECT);
            if (m->unread && m->unread < 255)
                m->unread = cfw_toast("Settings unsaved") ? 255 : (u8)(m->unread + 1);
            /* not while playing: a card write holds the main loop, the playheads stall (written once stopped) */
            if (m->dirty && !m->playing && now - m->dirty_ms >= SAVE_MS) {
                u8 attempt = m->dirty;
                m->dirty = 0;
                if (!save(m)) {
                    if (attempt < 3 || (attempt == 3 && cfw_toast("Save failed")))
                        attempt++;
                    m->dirty = attempt;
                    m->dirty_ms = now;
                }
            }
        }
    }
}
