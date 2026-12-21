/* Master reverb: the stock core's own bytes (target.json "fixed" .text.cfw_reverb at the stock entry), same call and
 * the same engine fields; stock's node, init, clear, buffers, param apply and presets stay (RE_NOTES "Stock reverb").
 *
 * Stock already runs Mutable Instruments' Elements reverb (elements/dsp/fx/reverb.h: Griesinger's topology from the
 * Dattorro paper, 4 input allpasses, then a loop of 2 x (2 allpasses + delay)) with Polyend's pre-delay and input
 * low-pass. This is that algorithm again, written from Elements' code, with the port's defects fixed: the wet outputs
 * saturate instead of wrapping past full scale, the AP1 smear is modulated by LFO_1 again, the LFOs advance every
 * 32 samples (stock: twice per 32), and the decay stops at 0.98 (as Elements / Rings use it) so a full Size holds
 * for about a minute instead of building into the lines' clip.
 * Elements' reverb (elements/dsp/fx/reverb.h), Copyright 2014 Emilie Gillet; MIT License, in full (also
 * cfw/licenses/Elements-LICENSE.txt, shipped with the images):
 *   Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
 *   documentation files (the "Software"), to deal in the Software without restriction, including without limitation
 *   the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to
 *   permit persons to whom the Software is furnished to do so, subject to the following conditions:
 *   The above copyright notice and this permission notice shall be included in all copies or substantial portions of
 *   the Software.
 *   THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
 *   THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
 *   AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
 *   CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
 *   IN THE SOFTWARE.
 *
 * Lines (samples; s16 = x / 32768, saturated): ring 1 ap1 0 (150), ap2 151 (214), ap3 366 (319), ap4 686 (527),
 * dap1a 1214 (2182), dap1b 3397 (2690), del1 6088 (4501), pre-delay 10590 (5000); ring 2 dap2a 0 (2525), dap2b 2526
 * (2197), del2 4724 (6312). Both rings move with one write pointer (stock keeps two, always equal). */
#include "cfw.h"

#define RV_MASK 0x3fff
#define RV_PRE 10590
#define RV_DEL1 6088
#define RV_DEL2 4724
/* the fixes; cfw/tests/rv_core.py builds stock's behaviour with RV_TIME_MAX 2, RV_LFO_MASK 30, RV_SMEAR 0, RV_OUT_WRAP */
#ifndef RV_TIME_MAX
#define RV_TIME_MAX 0.98f
#endif
#ifndef RV_LFO_MASK
#define RV_LFO_MASK 31
#endif
#ifndef RV_SMEAR
#define RV_SMEAR 80.0f
#endif
#ifdef RV_OUT_WRAP
#define RV_OUT(x) ((s16)(x))
#else
#define RV_OUT(x) ((s16)__builtin_arm_ssat((x), 16))
#endif

struct rv_lfo {
    float y1, y0, k, amp; /* stmlib CosineOscillator: value = y1 + 0.5 */
};
struct rv { /* stock's engine (effect +0xc8) */
    s32 wp, wp2;
    s16 *b1, *b2;
    struct rv_lfo l1, l2;
    float gain, time, diff, klp, lpi, lp1, lp2;
    s32 pre; /* pre-delay in samples, -1 = the line's tail */
    float meter; /* mean |(int)wet| (L + R) of the block, as stock */
};
_Static_assert(__builtin_offsetof(struct rv, gain) == 0x30 && __builtin_offsetof(struct rv, meter) == 0x50, "stock engine");

#define RV __attribute__((section(".text.cfw_reverb")))

static inline __attribute__((always_inline)) float rv_rd(const s16 *b, u32 i)
{
    return (float)b[i & RV_MASK] * (1.0f / 32768.0f);
}
static inline __attribute__((always_inline)) void rv_wr(s16 *b, u32 i, float x)
{
    b[i & RV_MASK] = (s16)__builtin_arm_ssat((s32)(x * 32768.0f), 16);
}
#define FMA __builtin_elementwise_fma /* a * b + c in one rounding, as stock's vfma (M4 too, where clang would round twice) */
static inline __attribute__((always_inline)) float rv_lerp(const s16 *b, u32 i, float o) /* the line at i + o, o >= 0, linear */
{
    s32 n = (s32)o;
    float a = rv_rd(b, i + (u32)n);
    return FMA(rv_rd(b, i + (u32)n + 1) - a, o - (float)n, a);
}
static inline __attribute__((always_inline)) float rv_ap(s16 *b, u32 at, u32 len, float acc, float k) /* the line at "at": Read(tail, k), WriteAllPass(-k) */
{
    float t = rv_rd(b, at + len - 1);
    acc = FMA(t, k, acc);
    rv_wr(b, at, acc);
    return FMA(-acc, k, t);
}
static inline __attribute__((always_inline)) void rv_step(struct rv_lfo *l)
{
    float t = l->y0;
    l->y0 = FMA(l->k, t, -l->y1);
    l->y1 = t;
}

/* stock core (eng, mono in, wet L, wet R, n) */
RV void cfw_reverb(struct rv *e, const s16 *in, s16 *ol, s16 *orr, u32 n)
{
    s16 *b1 = e->b1, *b2 = e->b2;
    float kap = e->diff, klp = e->klp, krt = e->time < RV_TIME_MAX ? e->time : RV_TIME_MAX, g = e->gain * (2.0f / 32768.0f);
    float lpi = e->lpi, lp1 = e->lp1, lp2 = e->lp2;
    u32 wp = (u32)e->wp, pre = RV_PRE + (e->pre < 0 ? 4999u : (u32)e->pre), m = 0;
    for (u32 s = 0; s < n; s++) {
        wp = (wp - 1) & RV_MASK;
        if (!(wp & RV_LFO_MASK))
            rv_step(&e->l1), rv_step(&e->l2);
        /* smear AP1 inside the loop */
        rv_wr(b1, wp + 100, rv_lerp(b1, wp, FMA(RV_SMEAR, e->l1.y1 + 0.5f, 10.0f)));
        /* pre-delay, input low-pass (Polyend's), 4 diffusers */
        rv_wr(b1, wp + RV_PRE, (float)in[s] * g);
        lpi = FMA(klp, rv_rd(b1, wp + pre) - lpi, lpi);
        float acc = rv_ap(b1, wp, 150, lpi, kap);
        acc = rv_ap(b1, wp + 151, 214, acc, kap);
        acc = rv_ap(b1, wp + 366, 319, acc, kap);
        float ap = rv_ap(b1, wp + 686, 527, acc, kap);
        /* the loop: left half */
        lp1 = FMA(klp, FMA(krt, rv_lerp(b2, wp + RV_DEL2, FMA(100.0f, e->l2.y1 + 0.5f, 6211.0f)), ap) - lp1, lp1);
        acc = rv_ap(b1, wp + 1214, 2182, lp1, -kap);
        acc = rv_ap(b1, wp + 3397, 2690, acc, kap);
        rv_wr(b1, wp + RV_DEL1, acc);
        s32 wl = (s32)(acc * 65536.0f);
        /* right half */
        lp2 = FMA(klp, FMA(krt, rv_rd(b1, wp + RV_DEL1 + 4500), ap) - lp2, lp2);
        acc = rv_ap(b2, wp, 2525, lp2, kap);
        acc = rv_ap(b2, wp + 2526, 2197, acc, -kap);
        rv_wr(b2, wp + RV_DEL2, acc);
        s32 wr = (s32)(acc * 65536.0f);
        ol[s] = RV_OUT(wl);
        orr[s] = RV_OUT(wr);
        m += (u32)((wl < 0 ? -wl : wl) >> 15) + (u32)((wr < 0 ? -wr : wr) >> 15);
    }
    e->wp = e->wp2 = (s32)wp;
    e->lpi = lpi, e->lp1 = lp1, e->lp2 = lp2;
    e->meter = (float)m / (float)n; /* (n = 128) */
}
