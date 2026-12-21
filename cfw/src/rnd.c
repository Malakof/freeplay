/* Randomize: FreePlay's own types after stock's (batch 38; RE_NOTES "Randomize engine"). The stock type table can't
 * grow, so the type index runs on past stock's last (9 sample / 3 synth): there stock's own index stays at its last
 * and cfw_ram.rnd_x says which of ours. Stock's type step, value text and apply are reached by BL hooks; the stock
 * call site keeps doing the undo ("Randomize") and the pad refresh around apply. Each type walks the selection like
 * stock (trigged steps, per track in step order) and moves by the amount (0..1, reset to 0 after, like stock). */
#include "slice.h"

extern void fw_rnd_step(void *rnd, int d);
extern void fw_rnd_text(void *rnd, void *w);
extern void fw_rnd_apply(void *rnd, void *pattern);
extern void fw_rnd_reroll(void *rnd);
extern u32 fw_rnd_samples[], fw_rnd_synths[]; /* stock type records: 0x64 B, +0 name */

#define RND_SEL 0x04    /* the selection (layout.h SEL_*) */
#define RND_TYPE 0x0c
#define RND_AMOUNT 0x30 /* float 0..1 */
enum { T_WALK, T_OCT, T_MIRROR, T_HUMAN, T_ACCENT, T_RATCHET, T_CHANCE, T_ACTION, T_START, T_N };
static const char names[] = "Melodic Walk\0Octave Jump\0Mirror\0Humanize\0Accent\0Ratchet\0Chance Dice\0Action Dice\0"
                            "Start Scatter";

static int bank(void *rnd) { return U8(PTR(rnd, RND_SEL), SEL_SYNTH_BANK) != 0; }
static int smax(void *rnd) { return bank(rnd) ? 3 : 9; }
static int count(void *rnd) { return bank(rnd) ? T_START : T_N; } /* Start Scatter: sample tracks only */
/* ours, 1-based; 0 = a stock type */
static int ours(void *rnd)
{
    struct cfw_state *r = &cfw_ram;
    return r->rnd_x && r->rnd_bank == bank(rnd) + 1 && (int)U32(rnd, RND_TYPE) == smax(rnd) && r->rnd_x <= count(rnd)
               ? r->rnd_x : 0;
}

void cfw_rnd_step(void *rnd, int d)
{
    int m = smax(rnd), x = ours(rnd), cur = x ? m + x : (int)U32(rnd, RND_TYPE), nw = cur + d;
    nw = nw < 0 ? 0 : nw > m + count(rnd) ? m + count(rnd) : nw;
    cfw_ram.rnd_x = (u8)(nw > m ? nw - m : 0);
    cfw_ram.rnd_bank = (u8)(bank(rnd) + 1);
    nw = nw > m ? m : nw;
    if (nw != (int)U32(rnd, RND_TYPE))
        fw_rnd_step(rnd, nw - (int)U32(rnd, RND_TYPE));
    else if (d)
        fw_rnd_reroll(rnd);
}

/* stock's text with our name in its record for the call (stock copies the name out) */
void cfw_rnd_text(void *rnd, void *w)
{
    int x = ours(rnd);
    u32 *rec = (bank(rnd) ? fw_rnd_synths : fw_rnd_samples) + smax(rnd) * 25, keep = rec[0];
    if (x)
        rec[0] = (u32)cfw_nth(names, (u32)x - 1);
    fw_rnd_text(rnd, w);
    rec[0] = keep;
}

static u32 rnd_u(u32 n) /* 0..n-1 */
{
    u32 *seed = &cfw_ram.rnd_seed;
    *seed = *seed * 1664525u + 1013904223u;
    return n ? (u32)(((u64)(*seed >> 8) * n) >> 24) : 0;
}

struct ctx {
    void *st;
    s16 lo, hi;
};
static int get(void *trk, void *st, int id, s16 *v) /* the trig's, else its track's */
{
    return cfw_param(st, (u32)id, v) || cfw_param(trk, (u32)id, v);
}
static int set(void *st, int id, int v) /* the value set: v in the parameter's range */
{
    s16 lo = 0, hi = 0;
    VFN(st, STEP_VT_RANGE, void, int, s16 *, s16 *)(st, id, &lo, &hi);
    VFN(st, STEP_VT_SET_PARAM, void, int, int)(st, id, v = v < lo ? lo : v > hi ? hi : v);
    return v;
}
static int hi_of(void *st, int id)
{
    s16 lo = 0, hi = 0;
    VFN(st, STEP_VT_RANGE, void, int, s16 *, s16 *)(st, id, &lo, &hi);
    return hi;
}

void cfw_rnd_apply(void *rnd, void *pattern)
{
    int x = ours(rnd);
    if (!x) {
        fw_rnd_apply(rnd, pattern);
        return;
    }
    float af = AT(rnd, RND_AMOUNT, float);
    u32 a = af <= 0 ? 0 : af >= 1 ? 100 : (u32)(af * 100 + 0.5f); /* percent */
    const s8 *pr = PTR(PTR(rnd, RND_SEL), SEL_PAIRS);
    u32 n = cfw_ptr_ok(pr) ? U32(pr, PAIRS_COUNT) : 0, sel[NUM_TRACKS][2];
    for (u32 t = 0; t < NUM_TRACKS; t++)
        sel[t][0] = sel[t][1] = 0;
    for (u32 i = 0; i < n && i < PAIRS_MAX; i++)
        if ((u32)pr[2 * i] < NUM_TRACKS && (u32)pr[2 * i + 1] < NUM_STEPS)
            sel[(u32)pr[2 * i]][(u32)pr[2 * i + 1] >> 5] |= 1u << (pr[2 * i + 1] & 31);
    cfw_ram.rnd_seed ^= fw_millis * 2654435761u;
    cfw_edit_lock();
    for (u32 t = 0; a && t < NUM_TRACKS; t++) {
        void *trk = VFN(pattern, PV_VT_TRACK, void *, int)(pattern, (int)t), *st[NUM_STEPS];
        u32 k = 0;
        if (!cfw_ptr_ok(trk))
            continue;
        for (u32 s = 0; s < NUM_STEPS; s++)
            if ((sel[t][s >> 5] >> (s & 31)) & 1) {
                void *p = VFN(trk, TRACK_VT_STEP, void *, int)(trk, (int)s);
                if (cfw_step_on(p))
                    st[k++] = p;
            }
        s16 v = 0, w = 0;
        int prev = -1;
        for (u32 i = 0; i < k; i++) {
            void *p = st[i];
            int hit = rnd_u(100) < a;
            switch (x - 1) {
            case T_WALK: /* each note a small step from the last (up to 1 + amount / 25 semitones) */
                if (get(trk, p, SP_NOTE, &v)) {
                    if (prev >= 0) {
                        int r = 1 + (int)a / 25;
                        v = (s16)set(p, SP_NOTE, prev + (int)rnd_u((u32)(2 * r + 1)) - r); /* (the walk goes on from
                                                                                          * the note set: back off the edge) */
                    }
                    prev = v;
                }
                break;
            case T_OCT: /* an octave up or down */
                if (hit && get(trk, p, SP_NOTE, &v))
                    set(p, SP_NOTE, v + (rnd_u(2) ? 12 : -12));
                break;
            case T_MIRROR: /* the notes backwards, as far in as the amount says (a <= 100: k / 2 pairs at most) */
                if (i < (k / 2 * a + 99) / 100 && get(trk, p, SP_NOTE, &v) && get(trk, st[k - 1 - i], SP_NOTE, &w))
                    set(p, SP_NOTE, w), set(st[k - 1 - i], SP_NOTE, v);
                break;
            case T_HUMAN: /* a little late (Micromove), a little softer */
                set(p, SP_MICROMOVE, (int)rnd_u((u32)(hi_of(p, SP_MICROMOVE) * (int)a / 200 + 1)));
                if (get(trk, p, SP_VOLUME, &v))
                    set(p, SP_VOLUME, v - (int)rnd_u((u32)(v * (int)a / 400 + 1)));
                break;
            case T_ACCENT: /* about one in three loud, the rest down by up to 60 % */
                if (get(trk, p, SP_VOLUME, &v))
                    set(p, SP_VOLUME, rnd_u(3) ? v - v * (int)a * 6 / 1000 : hi_of(p, SP_VOLUME));
                break;
            case T_RATCHET: /* some trigs repeat / get a chance (percent or play / skip) / get an action */
            case T_CHANCE:
            case T_ACTION: {
                static const u8 id[3] = {SP_REPEAT_TYPE, SP_CHANCE, SP_ACTION};
                int q = id[x - 1 - T_RATCHET];
                set(p, q, hit ? 1 + (int)rnd_u((u32)hi_of(p, q)) : 0);
                break;
            }
            default: /* Start Scatter: each trig plays one of 8 / 16 slices */
                if (hit) {
                    u32 sl = a > 50 ? 16 : 8, j = rnd_u(sl);
                    set(p, SP_START, (int)(j * SP_POS_MAX / sl));
                    set(p, SP_END, (int)((j + 1) * SP_POS_MAX / sl));
                }
                break;
            }
        }
    }
    cfw_edit_unlock();
    AT(rnd, RND_AMOUNT, float) = 0;
    fw_rnd_reroll(rnd);
}
