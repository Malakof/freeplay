/* Randomize step maps (play-envyu, fw/nis.c and fw/pf.c, MIT). Only the
 * main loop builds maps. The sequencer and the pads read the published one. */
#include "slice.h"
#include "jam.h"

extern char fw_app_obj[];
extern void fw_trigger_step(void *step, void *ctx, void *event);

static u8 *step_at(u8 *pv, u32 t, u32 s)
{
    return pv + BUF_STEP0 + t * BUF_TRACK_STRIDE + s * BUF_STEP_SIZE;
}

/* Shuffle just the prefix. Also used for Thin Out, with its original draws. */
static void pick(u8 *v, u32 n, u32 take, u32 *r)
{
    for (u32 i = 0; i < take; i++) {
        *r = *r * 1664525u + 1013904223u;
        u32 j = ((*r >> 16) * n) >> 16;
        u8 tmp = v[j];
        v[j] = v[--n];
        v[n] = tmp;
    }
}

static void prepare(struct thin_plan *p, void *rnd, u32 amount)
{
    void *sel = PTR(rnd, RND_SEL);
    const u8 *pr = PTR(sel, SEL_PAIRS);
    u32 count = cfw_ptr_ok(pr) ? U32(pr, PAIRS_COUNT) : 0;
    u32 selected[NUM_TRACKS][2];
    p->pv = PTR(sel, SEL_PVIEW);
    p->seed = U32(rnd, RND_SEED);
    p->amount = U32(rnd, RND_AMOUNT);
    p->mode = cfw_ram.rnd_x;
    cfw_zero(p->map, sizeof p->map);
    if (!CFW_IS_RAM((u32)p->pv) || count > PAIRS_MAX || amount > 100)
        return;

    cfw_zero(selected, sizeof selected);
    for (u32 i = 0; i < count; i++) {
        u32 t = pr[2 * i], s = pr[2 * i + 1];
        if (t < NUM_TRACKS && s < NUM_STEPS)
            selected[t][s >> 5] |= 1u << (s & 31);
    }
    for (u32 t = 0; t < NUM_TRACKS; t++) {
        u32 *m = selected[t];
        if (!(m[0] | m[1]))
            continue;
        void *trk = VFN(p->pv, PV_VT_TRACK, void *, int)(p->pv, (int)t);
        u32 len = cfw_step_ok(trk) ? VFN(trk, TRACK_VT_LEN, u32)(trk) : 0;
        if (!len || len > NUM_STEPS)
            continue;
        u8 hits[NUM_STEPS], gaps[NUM_STEPS], *map = p->map[t];
        u32 n = 0, nh = 0, ng = 0;
        for (u32 s = 0; s < len; s++) {
            u8 *st = step_at(p->pv, t, s);
            s16 note;
            if (!(m[s >> 5] >> (s & 31) & 1) || !cfw_step_ok(st))
                continue;
            if (!cfw_step_on(st)) {
                gaps[ng++] = (u8)s;
                continue;
            }
            if ((st[STEP_MASK + 3] & (MASK_CXTL >> 24)) ||
                (t >= MOD_TRACKS && (!cfw_param(st, SP_NOTE, &note) || note < 12)))
                continue; /* automation and MIDI No Note stay put */
            n++;
            if (p->mode != RND_THIN || (s & 3) || amount >= 75)
                hits[nh++] = (u8)s;
        }
        if (!nh)
            continue;
        u32 r = p->seed ^ ((t + 1) * 2654435761u), take = (nh * amount + 50) / 100;
        if (p->mode == RND_THIN) {
            if (take >= n)
                take = n - 1;
            pick(hits, nh, take, &r);
            for (u32 i = nh - take; i < nh; i++)
                map[hits[i]] = 255;
            continue;
        }
        u32 min = p->mode == RND_SWAP ? 2 : 1;
        if (nh < min || (p->mode == RND_SCAT && !ng))
            continue;
        if (take < min)
            take = min;
        pick(hits, nh, take, &r);
        u8 *w = hits + nh - take;
        if (p->mode == RND_SWAP) {
            /* Visiting a random ordering in a single cycle has no fixed points. */
            for (u32 i = 0; i < take; i++)
                map[w[i]] = (u8)(1 + w[i + 1 < take ? i + 1 : 0]);
        } else {
            /* Start one cycle per available gap. With only one gap all
             * selected hits still move. Return the entire hidden gap payload. */
            u32 h = ng < take ? ng : take;
            pick(gaps, ng, h, &r);
            u8 *e = gaps + ng - h;
            for (u32 j = 0; j < h; j++)
                map[e[j]] = (u8)(1 + w[j]);
            for (u32 i = 0; i < take; i++)
                map[w[i]] = (u8)(1 + (i + h < take ? w[i + h] : e[i % h]));
        }
    }
}

/* A knob turn keeps the previous preview until the next is ready. */
static int current(const struct thin_plan *p, void *rnd)
{
    void *sel = PTR(rnd, RND_SEL);
    return p->amount && U32(rnd, RND_AMOUNT) && U32(rnd, RND_SEED) == p->seed &&
           cfw_ptr_ok(sel) && p->pv == PTR(sel, SEL_PVIEW) && cfw_rnd_own(rnd) && cfw_ram.rnd_x == p->mode;
}

void cfw_thin_tick(struct thin_state *x, void *rnd)
{
    struct thin_plan *old = &x->plan[x->index], *next = &x->plan[x->index ^ 1];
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
    int refresh = !old->amount || old->pv != next->pv || old->mode != next->mode;
    for (u32 t = 0; t < NUM_TRACKS && !refresh; t++)
        for (u32 s = 0; s < NUM_STEPS && !refresh; s++)
            refresh = old->map[t][s] != next->map[t][s];
    cfw_edit_lock();
    x->index ^= 1;
    cfw_edit_unlock();
    if (refresh)
        cfw_colors_refresh_pads();
}

/* NULL means Thin Out. A foreign step (including another pattern) passes through. */
void *cfw_step_source(void *step)
{
    struct thin_state *x = cfw_thin_state();
    if (!x || !step)
        return step;
    const struct thin_plan *p = &x->plan[x->index];
    if (!current(p, fw_app_obj + APP_CTRL + CTRL_RND))
        return step;
    u32 off = (u32)step - (u32)p->pv - BUF_STEP0;
    u32 t = off / BUF_TRACK_STRIDE, s = off % BUF_TRACK_STRIDE / BUF_STEP_SIZE;
    if (t >= NUM_TRACKS || s >= NUM_STEPS || step != step_at(p->pv, t, s))
        return step;
    u32 from = p->map[t][s];
    if (p->mode == RND_THIN)
        return from == 255 ? 0 : step;
    return from && from <= NUM_STEPS ? step_at(p->pv, t, from - 1) : step;
}

int cfw_thin_muted(void *step) { return step && !cfw_step_source(step); }

/* Substitute the entire object before stock tests its on bit. This also lets
 * a moved note sound on an originally empty step. No edits in the interrupt. */
static void trigger(void *step, void *ctx, void *event, int site)
{
    void *grid_step = step;
    if (cfw_live()) {
        if (site == 2)
            cfw_auto_grid(step, ctx);
        cfw_cycle_step(step, ctx);
        step = cfw_pulse_source(step);
        if (!step)
            return;
    }
    if ((cfw_ram.rnd_x == RND_SWAP || cfw_ram.rnd_x == RND_SCAT) && cfw_live())
        step = cfw_step_source(step);
    if (cfw_live())
        cfw_jam_trigger(step, ctx, event, grid_step, site != 0);
    else
        fw_trigger_step(step, ctx, event);
}

/* The middle call also serves the keyboard and Live Rec. An event flag
 * or a pointer into the step array alone cannot distinguish these sites. */
void cfw_trigger_step(void *step, void *ctx, void *event) { trigger(step, ctx, event, 0); }
void cfw_trigger_repeat(void *step, void *ctx, void *event) { trigger(step, ctx, event, 1); }
void cfw_trigger_grid(void *step, void *ctx, void *event) { trigger(step, ctx, event, 2); }

/* Check the complete permutation before writing the first byte. */
static int valid(const u8 *map)
{
    u32 seen[2] = {0, 0};
    for (u32 s = 0; s < NUM_STEPS; s++) {
        u32 k = map[s] ? map[s] - 1u : s;
        if (k >= NUM_STEPS || (seen[k >> 5] >> (k & 31) & 1))
            return 0;
        seen[k >> 5] |= 1u << (k & 31);
    }
    return 1;
}

static void rotate(u8 *pv, u32 t, u8 *map)
{
    /* Keep each destination's vtable. One scratch step, no allocation. */
    u8 tmp[BUF_STEP_SIZE - 4];
    for (u32 s = 0; s < NUM_STEPS; s++) {
        if (!map[s])
            continue;
        u8 *dst = step_at(pv, t, s) + 4;
        cfw_copy(tmp, dst, sizeof tmp);
        for (u32 i = 0, pos = s; i < NUM_STEPS; i++) {
            u32 src = map[pos] - 1u;
            map[pos] = 0;
            if (src == s || src >= NUM_STEPS) {
                cfw_copy(dst, tmp, sizeof tmp);
                break;
            }
            u8 *next = step_at(pv, t, src) + 4;
            cfw_copy(dst, next, sizeof tmp);
            dst = next;
            pos = src;
        }
    }
}

void cfw_thin_apply(void *rnd, void *pattern)
{
    struct thin_state *x = cfw_thin_state();
    u32 a = cfw_thin_amount(rnd);
    if (!x || !a || !cfw_ptr_ok(pattern))
        return;
    struct thin_plan *p = &x->plan[x->index ^ 1];
    prepare(p, rnd, a); /* also works on the same tick as a knob change */
    if (p->mode != RND_THIN)
        for (u32 t = 0; t < NUM_TRACKS; t++)
            if (!valid(p->map[t]))
                return;
    if (p->pv != pattern || U32(rnd, RND_AMOUNT) != p->amount || !current(p, rnd))
        return;
    /* Bound audio exclusion to one row. Retire each published row together
     * with its edits so that it cannot be played through the map twice. */
    for (u32 t = 0; t < NUM_TRACKS; t++) {
        cfw_edit_lock();
        if (p->mode == RND_THIN) {
            for (u32 s = 0; s < NUM_STEPS; s++)
                if (p->map[t][s] == 255) {
                    u8 *st = step_at(pattern, t, s);
                    VFN(st, STEP_VT_SET_ON, void, u32)(st, 0);
                }
        } else {
            rotate(pattern, t, p->map[t]);
        }
        cfw_zero(x->plan[x->index].map[t], NUM_STEPS);
        if (t == NUM_TRACKS - 1)
            x->plan[x->index].amount = 0;
        cfw_edit_unlock();
    }
}
