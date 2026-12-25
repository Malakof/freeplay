/* Thin Out (play-envyu, fw/nis.c M_THIN, MIT). Sample without replacement
 * in the main loop. The sequencer and the pads read only the published mask.
 * As on the other Randomize pages the seed is stock's, not a running clock. */
#include "slice.h"

extern char fw_app_obj[];

static u8 *step_at(u8 *pv, u32 t, u32 s)
{
    return pv + BUF_STEP0 + t * BUF_TRACK_STRIDE + s * BUF_STEP_SIZE;
}

static void prepare(struct thin_plan *p, void *rnd, u32 amount)
{
    void *sel = PTR(rnd, RND_SEL);
    const u8 *pr = PTR(sel, SEL_PAIRS);
    u32 count = cfw_ptr_ok(pr) ? U32(pr, PAIRS_COUNT) : 0;
    p->pv = PTR(sel, SEL_PVIEW);
    p->seed = U32(rnd, RND_SEED);
    p->amount = U32(rnd, RND_AMOUNT);
    cfw_zero(p->muted, sizeof p->muted);
    if (!CFW_IS_RAM((u32)p->pv) || count > PAIRS_MAX)
        return;

    /* Reuse the output for the selection. Duplicates count only once. */
    for (u32 i = 0; i < count; i++) {
        u32 t = pr[2 * i], s = pr[2 * i + 1];
        if (t < NUM_TRACKS && s < NUM_STEPS)
            p->muted[t][s >> 5] |= 1u << (s & 31);
    }
    for (u32 t = 0; t < NUM_TRACKS; t++) {
        u32 *m = p->muted[t], selected[2] = {m[0], m[1]};
        if (!(m[0] | m[1]))
            continue;
        m[0] = m[1] = 0;
        void *trk = VFN(p->pv, PV_VT_TRACK, void *, int)(p->pv, (int)t);
        u32 len = cfw_step_ok(trk) ? VFN(trk, TRACK_VT_LEN, u32)(trk) : 0;
        if (!len || len > NUM_STEPS)
            continue;
        u8 candidates[NUM_STEPS];
        u32 n = 0, nc = 0;
        for (u32 s = 0; s < len; s++) {
            u8 *st = step_at(p->pv, t, s);
            s16 note;
            if (!(selected[s >> 5] >> (s & 31) & 1)
                || !cfw_step_ok(st) || !cfw_step_on(st) || (st[STEP_MASK + 3] & (MASK_CXTL >> 24)))
                continue;
            if (t >= MOD_TRACKS && (!(cfw_param(st, SP_NOTE, &note) || cfw_param(trk, SP_NOTE, &note)) || note < 12))
                continue; /* MIDI No Note */
            n++;
            if ((s & 3) || amount >= 75)
                candidates[nc++] = (u8)s;
        }
        /* The prefix of a partial shuffle gives nested choices as the knob
         * turns, up to the point where quarter beats join the pool. */
        u32 r = p->seed ^ ((t + 1) * 2654435761u), take = (nc * amount + 50) / 100;
        for (u32 i = 0; i < take && i + 1 < n; i++) {
            r = r * 1664525u + 1013904223u;
            u32 j = ((r >> 16) * nc) >> 16, s = candidates[j];
            candidates[j] = candidates[--nc];
            m[s >> 5] |= 1u << (s & 31);
        }
    }
}

/* During a turn keep the last published mask until the next is ready. A
 * reset, type, seed or pattern change must still bypass it immediately. */
static int current(const struct thin_plan *p, void *rnd)
{
    void *sel = PTR(rnd, RND_SEL);
    return p->amount && U32(rnd, RND_AMOUNT) && U32(rnd, RND_SEED) == p->seed &&
           cfw_ptr_ok(sel) && p->pv == PTR(sel, SEL_PVIEW) && cfw_rnd_own(rnd) && cfw_ram.rnd_x == RND_THIN;
}

void cfw_thin_tick(struct thin_state *x, void *rnd)
{
    struct thin_plan *old = &x->plan[x->index], *next = &x->plan[x->index ^ 1];
    if (cfw_ram.rnd_x != RND_THIN && !old->amount)
        return;
    u32 a = cfw_thin_amount(rnd);
    if (!a) {
        if (old->amount) {
            old->amount = 0;
            cfw_colors_refresh_pads();
        }
        return;
    }
    if (fw_millis - x->ms < 32 && U32(rnd, RND_AMOUNT) == old->amount && current(old, rnd))
        return;
    x->ms = fw_millis;
    prepare(next, rnd, a);
    int refresh = !old->amount || old->pv != next->pv;
    for (u32 t = 0; t < NUM_TRACKS && !refresh; t++)
        refresh = old->muted[t][0] != next->muted[t][0] || old->muted[t][1] != next->muted[t][1];
    cfw_edit_lock();
    x->index ^= 1;
    cfw_edit_unlock();
    if (refresh)
        cfw_colors_refresh_pads();
}

int cfw_thin_muted(void *step)
{
    struct thin_state *x = cfw_thin_state();
    if (!x || !step)
        return 0;
    const struct thin_plan *p = &x->plan[x->index];
    if (!current(p, fw_app_obj + APP_CTRL + CTRL_RND))
        return 0;
    u32 off = (u32)step - (u32)p->pv - BUF_STEP0;
    u32 t = off / BUF_TRACK_STRIDE, s = off % BUF_TRACK_STRIDE / BUF_STEP_SIZE;
    return t < NUM_TRACKS && s < NUM_STEPS && step == step_at(p->pv, t, s) && (p->muted[t][s >> 5] >> (s & 31) & 1);
}

void cfw_thin_apply(void *rnd, void *pattern)
{
    struct thin_state *x = cfw_thin_state();
    u32 a = cfw_thin_amount(rnd);
    if (!x || !a || !cfw_ptr_ok(pattern))
        return;
    struct thin_plan *p = &x->plan[x->index ^ 1];
    prepare(p, rnd, a); /* also works on the same tick as a knob change */
    if (p->pv != pattern || U32(rnd, RND_AMOUNT) != p->amount || !current(p, rnd))
        return;
    cfw_edit_lock();
    for (u32 t = 0; t < NUM_TRACKS; t++)
        for (u32 k = 0; k < 2; k++)
            for (u32 bits = p->muted[t][k]; bits; bits &= bits - 1) {
                u8 *st = step_at(pattern, t, 32 * k + (u32)__builtin_ctz(bits));
                VFN(st, STEP_VT_SET_ON, void, u32)(st, 0);
            }
    x->plan[x->index].amount = 0;
    cfw_edit_unlock();
}
