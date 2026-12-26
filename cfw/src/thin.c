/* Randomize step maps (play-envyu, fw/nis.c and fw/pf.c, MIT). Only the
 * main loop builds maps. The sequencer and the pads read the published one. */
#include "slice.h"
#include "jam.h"
#include "ui.h"

extern char fw_app_obj[];
extern void fw_grid_visit(void *track, u32 index);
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

/* Three consecutive occurrences i,j,k of the same pitch delimit two
 * trips back to that pitch. Exchange [i,j) with [j,k) to preserve every
 * adjacent pair, including the wrap. Only unequal trips make an edit. */
static void links(struct thin_plan *p, const u8 *hits, const u8 *notes, u32 n, u32 take, u32 seed)
{
    u32 first = 0, middle = 0, end = 0, count = 0;
    for (u32 i = 0; i + 2 < n; i++) {
        u32 j = i + 1;
        while (j < n && notes[j] != notes[i])
            j++;
        u32 k = j + 1;
        while (k < n && notes[k] != notes[i])
            k++;
        if (k >= n)
            continue;
        if (k - j == j - i) {
            u32 a = i;
            while (a < j && notes[a] == notes[a + j - i])
                a++;
            if (a == j)
                continue;
        }
        p->map[3][0] = 1; /* feasible even if this prefix is too short */
        if (k > take)
            continue;
        seed = seed * 1664525u + 1013904223u;
        if (((seed >> 16) * ++count) >> 16 == 0)
            first = i, middle = j, end = k;
    }
    for (u32 i = first, q = middle; i < end; i++) {
        p->map[0][hits[i]] = notes[q++];
        if (q == end)
            q = first;
    }
}

/* Open and New can reuse both the pattern address and its selection.
 * Retire the published Links draw under settings_set's edit lock. */
void cfw_links_reset(struct thin_state *x)
{
    struct thin_plan *p = &x->plan[x->index];
    if (p->amount && p->mode > RND_SCAT && p->map[3][0] == 1) {
        if (cfw_ram.rnd_x == p->mode)
            U32(fw_app_obj + APP_CTRL + CTRL_RND, RND_AMOUNT) = 0;
        p->amount = 0;
        x->side = x->compare = x->armed_ms = 0;
    }
}

/* One selected row. Vary owns the inactive plan instead of using a second
 * allocation. Map 0 is the audition, map 1 the original eligible pitches,
 * map 2 the track, length, 8-byte selection and whether a second pitch
 * exists. A stored pitch has bit 7 set. */
#define VARY_CHOICES (2 + NUM_STEPS / 8)
static void vary(struct thin_plan *p, const u8 *pairs, u32 count, u32 amount, int midi)
{
    if (!count || pairs[0] >= NUM_TRACKS || (pairs[0] >= MOD_TRACKS) != midi)
        return;
    u32 t = pairs[0];
    u8 *out = p->map[0], *src = p->map[1], *row = p->map[2];
    for (u32 i = 0; i < count; i++) {
        u32 s = pairs[2 * i + 1];
        if (pairs[2 * i] != t || s >= NUM_STEPS)
            return;
        row[2 + s / 8] |= 1u << (s & 7);
    }
    void *trk = VFN(p->pv, PV_VT_TRACK, void *, int)(p->pv, (int)t);
    u32 len = cfw_step_ok(trk) ? VFN(trk, TRACK_VT_LEN, u32)(trk) : 0;
    if (!len || len > NUM_STEPS)
        return;
    row[0] = t + 1;
    row[1] = len;
    int linked = cfw_vary_links(cfw_thin_state());
    if (linked)
        p->map[3][0] = 2;
    u8 hits[NUM_STEPS], pitches[NUM_STEPS];
    u32 n = 0;
    for (u32 s = 0; s < len; s++) {
        u8 *st = step_at(p->pv, t, s);
        s16 note, chord;
        if (!(row[2 + s / 8] >> (s & 7) & 1) || !cfw_step_ok(st) || st[STEP_MASK + 3] & (MASK_CXTL >> 24)) {
            if (linked)
                return;
            continue;
        }
        if (!cfw_step_on(st))
            continue;
        if (!cfw_param(st, SP_NOTE, &note) || (u32)note > 127 ||
            (t >= MOD_TRACKS && (note < 12 || !cfw_param(st, SP_CHORD, &chord) || chord))) {
            if (linked)
                return;
            continue;
        }
        hits[n] = (u8)s;
        pitches[n++] = src[s] = 128 + note;
        if (src[s] != pitches[0])
            row[VARY_CHOICES] = 1;
    }
    u32 seed = p->seed ^ ((t + 1) * 2654435761u);
    u32 take = (n * amount + 50) / 100;
    if (linked)
        return links(p, hits, pitches, n, take, seed);
    pick(hits, n, take, &seed);
    /* One draw per destination, independent of how many other sites are
     * used. Repeated pitches get one entry for each original occurrence. */
    for (u32 i = n - take; i < n; i++) {
        /* Domain separate pitch and site draws, including the first
         * step of track zero. A shared draw forces that pitch to repeat. */
        u32 s = hits[i], r = p->seed ^ ((t * NUM_STEPS + s + 257) * 2654435761u);
        r = (r ^ (r >> 16)) * 0x7feb352du;
        r = (r ^ (r >> 15)) * 0x846ca68bu;
        out[s] = pitches[((r >> 16) * n) >> 16];
    }
}

static int same_source(const struct thin_plan *a, const struct thin_plan *b)
{
    if (a->pv != b->pv)
        return 0;
    for (u32 i = 0; i < NUM_STEPS; i++)
        if (a->map[1][i] != b->map[1][i] || a->map[2][i] != b->map[2][i])
            return 0;
    return 1;
}

static void prepare(struct thin_plan *p, void *rnd, u32 amount, u32 seed)
{
    void *sel = PTR(rnd, RND_SEL);
    const u8 *pr = PTR(sel, SEL_PAIRS);
    u32 count = cfw_ptr_ok(pr) ? U32(pr, PAIRS_COUNT) : 0;
    u32 selected[NUM_TRACKS][2];
    p->pv = PTR(sel, SEL_PVIEW);
    p->seed = seed;
    p->amount = U32(rnd, RND_AMOUNT);
    p->mode = cfw_ram.rnd_x;
    cfw_zero(p->map, sizeof p->map);
    if (!CFW_IS_RAM((u32)p->pv) || count > PAIRS_MAX || amount > 100)
        return;

    if (p->mode > RND_SCAT)
        return vary(p, pr, count, amount, U8(sel, SEL_SYNTH_BANK) != 0);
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

int cfw_vary_live(void *rnd, void *st, s32 *value)
{
    struct thin_state *x = cfw_thin_state();
    if (!x)
        return 0;
    const struct thin_plan *p = &x->plan[x->index];
    u32 t = p->map[2][0] - 1u;
    if (t >= NUM_TRACKS || p->mode <= RND_SCAT || !current(p, rnd))
        return 0;
    u32 off = (u32)st - (u32)step_at(p->pv, t, 0);
    if (off >= NUM_STEPS * BUF_STEP_SIZE || off % BUF_STEP_SIZE)
        return 0;
    u32 s = off / BUF_STEP_SIZE;
    u8 note = p->map[0][s];
    /* Live Rec can replace a pitch between foreground ticks. Use the
     * caller's pitch rather than running another getter in the audio path. */
    if (!note || (value && (u32)*value != p->map[1][s] - 128u))
        return 0;
    if (value)
        *value = note - 128;
    return 1;
}

/* The rounded percentage can be 100 before either amount reaches the
 * stop. Require both at arm, release and every tick, including fast ones. */
static int full_amount(const struct thin_plan *p, void *rnd)
{
    return p->amount == 0x3f800000u && U32(rnd, RND_AMOUNT) == p->amount;
}

enum { BOTTOM_DOWN = 2, BOTH_DOWN, ONE_CLICK, RELEASE_TOP, RELEASE_BOTTOM };

/* 0 lets Previous observe the event. 1 still forwards it to stock.
 * Only Save during a run is taken (2). Shift goes through before Save. */
int cfw_evolve_input(struct thin_state *x, u32 kind, u32 id, u32 val)
{
    int running = x->side == VARY_RUN;
    int key = kind == IN_KEY;
    int first = key && id == BTN_BOT && val == IN_PRESS;
    u32 stage = x->compare;
    if (!first && stage < BOTTOM_DOWN && !running)
        return 0;
    x->compare = 0;
    if (cfw_vary_editor(fw_app_obj)) {
        void *rnd = fw_app_obj + APP_CTRL + CTRL_RND;
        if (running && key && id == BTN_SAVE && val == IN_PRESS) {
            x->side = x->armed_ms = 0;
            return 2;
        }
        if (running && key && id == BTN_PLAY && (val != IN_PRESS || !cfw_seq_playing(fw_app_obj)))
            return 1;
        if (first) {
            struct thin_plan *p = &x->plan[x->index];
            if (full_amount(p, rnd) && current(p, rnd)) {
                x->armed_ms = (u16)fw_millis | 1;
                x->compare = BOTTOM_DOWN;
                return 1;
            }
        } else if (stage >= BOTTOM_DOWN && x->armed_ms &&
                   (u16)((fw_millis | 1) - x->armed_ms) <= 750) {
            if (stage == BOTTOM_DOWN && key && id == BTN_TOP && val == IN_PRESS)
                x->compare = BOTH_DOWN;
            else if (stage == BOTH_DOWN && kind == IN_ENC && val == 1)
                x->compare = ONE_CLICK;
            else if (key && val == IN_RELEASE) {
                if (stage == ONE_CLICK && (id == BTN_TOP || id == BTN_BOT))
                    x->compare = id == BTN_TOP ? RELEASE_BOTTOM : RELEASE_TOP;
                else if ((stage == RELEASE_TOP && id == BTN_TOP) || (stage == RELEASE_BOTTOM && id == BTN_BOT)) {
                    x->armed_ms = 0;
                    if (running)
                        x->side = 0;
                    else if (x->side)
                        cfw_toast("Clear A/B at 0%"); /* keep the comparison and its active side */
                    else if (full_amount(&x->plan[x->index], rnd) && current(&x->plan[x->index], rnd)) {
                        x->previous = 0;
                        __asm__ volatile ("" ::: "memory");
                        x->side = VARY_RUN;
                    }
                    return 1;
                }
            }
            if (x->compare)
                return 1;
        }
    }
    /* A different control leaves the current draw fixed before stock
     * handles that action. A Type reroll can now create an A/B pair. */
    if (running)
        x->side = 0;
    x->armed_ms = 0;
    return 0;
}

static void drop(struct thin_state *x, void *rnd)
{
    x->side = x->compare = x->armed_ms = 0;
    U32(rnd, RND_AMOUNT) = 0;
    x->plan[x->index].amount = 0;
    cfw_colors_refresh_pads();
}

void cfw_vary_leave(void *rnd)
{
    struct thin_state *x = cfw_thin_state();
    if (x)
        drop(x, rnd);
    else
        U32(rnd, RND_AMOUNT) = 0;
}

void cfw_thin_tick(struct thin_state *x, void *rnd)
{
    u32 a = cfw_thin_amount(rnd);
    int page = a && cfw_ram.rnd_x > RND_SCAT && cfw_vary_page();
    if (!page || (u16)((fw_millis | 1) - x->armed_ms) > 750) {
        x->armed_ms = 0;
        if (x->compare >= BOTTOM_DOWN)
            x->compare = 0;
    }
    if (x->side == VARY_RUN) {
        int playing = cfw_seq_playing(fw_app_obj);
        if (!page || !full_amount(&x->plan[x->index], rnd) || (!playing && x->run.started)) {
            x->side = x->compare = x->armed_ms = 0;
        } else {
            if (playing)
                x->run.started = 1;
            if (x->run.late) {
                x->run.late = 0;
                cfw_toast("Vary late");
            }
            if (x->run.ready && fw_millis - x->ms < 32)
                return;
            /* Claim the inactive plan before reading the published index.
             * The sequencer can no longer swap until validation finishes. */
            x->run.ready = 0;
        }
        /* A visit could have published just before either disarm or claim. */
        __asm__ volatile ("" ::: "memory");
    }
    struct thin_plan *old = &x->plan[x->index], *next = &x->plan[x->index ^ 1];
    if (!page || !old->amount || old->mode != cfw_ram.rnd_x)
        x->side = 0;
    if (x->side == VARY_RUN && !current(old, rnd))
        x->side = x->compare = x->armed_ms = 0;
    int running = x->side == VARY_RUN;
    int swap = page && x->compare == 1 && x->side && !running && current(old, rnd) && full_amount(old, rnd);
    if (x->compare == 1)
        x->compare = 0;
    if (!a) {
        if (old->amount) {
            old->amount = 0;
            cfw_colors_refresh_pads();
        }
        return;
    }
    if (!running && !swap && fw_millis - x->ms < 32 && U32(rnd, RND_AMOUNT) == old->amount && current(old, rnd))
        return;
    x->ms = fw_millis;
    u32 seed = running ? old->seed * 1664525u + 1013904223u : swap ? x->previous : U32(rnd, RND_SEED);
    prepare(next, rnd, a, seed);
    if (next->mode > RND_SCAT) {
        const char *why = !next->map[2][0] ? "Select one track" :
            old->amount && old->mode == next->mode && !same_source(old, next) ? "Source changed" :
            next->map[3][0] == 2 ? "No linked paths" :
            !next->map[2][VARY_CHOICES] ? "Need two pitches" : 0;
        if (why) {
            drop(x, rnd);
            cfw_toast(why);
            return;
        }
    }
    if (running) {
        __asm__ volatile ("" ::: "memory");
        x->run.ready = 1;
        return;
    }
    int refresh = !old->amount || old->pv != next->pv || old->mode != next->mode;
    for (u32 t = 0; t < NUM_TRACKS && !refresh; t++)
        for (u32 s = 0; s < NUM_STEPS && !refresh; s++)
            refresh = old->map[t][s] != next->map[t][s];
    /* Both buffers are scratch on the next pass. Save only the seed of
     * the last published draw, once the new source has been validated. */
    int pair = page && old->amount && old->mode == next->mode && old->seed != next->seed;
    if (pair)
        x->previous = old->seed;
    cfw_edit_lock();
    if (swap)
        U32(rnd, RND_SEED) = next->seed;
    if (pair)
        x->side = swap ? 3 - x->side : 2;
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
    if (p->mode > RND_SCAT || !current(p, fw_app_obj + APP_CTRL + CTRL_RND))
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

/* The stock sequencer resolves the physical index here, even when a held
 * Live Rec key later suppresses the grid attack for that step. */
void cfw_cycle_visit(void *track, u32 index)
{
    if (cfw_live()) {
        cfw_cycle_step(track, index);
        if (!index && cfw_ram.rnd_x > RND_SCAT) {
            struct thin_state *x = cfw_thin_state();
            if (x && x->side == VARY_RUN) {
                struct thin_plan *p = &x->plan[x->index];
                u32 row = p->map[2][0] - 1u;
                if (row < NUM_TRACKS && track == p->pv + 0x10 + row * BUF_TRACK_STRIDE) {
                    if (x->run.turns < 4)
                        x->run.turns++;
                    else if (x->run.ready) {
                        /* This is the sequencer interrupt. Publish before
                         * stock resolves the new loop's very first note. */
                        __asm__ volatile ("" ::: "memory");
                        void *rnd = fw_app_obj + APP_CTRL + CTRL_RND;
                        if (current(p, rnd) && U32(rnd, RND_AMOUNT) == p->amount) {
                            U32(rnd, RND_SEED) = x->plan[x->index ^ 1].seed;
                            x->index ^= 1;
                            x->run.turns = 1;
                            x->run.ready = 0;
                        }
                    } else
                        x->run.late = 1;
                }
            }
        }
    }
    fw_grid_visit(track, index);
}

/* Substitute the entire object before stock tests its on bit. This also lets
 * a moved note sound on an originally empty step. No edits in the interrupt. */
static void trigger(void *step, void *ctx, void *event, int site)
{
    void *grid_step = step;
    if (cfw_live()) {
        if (site == 2)
            cfw_auto_grid(step, ctx);
        else
            cfw_cycle_step(0, 0);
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

static int apply(void *rnd, void *pattern, int checking)
{
    struct thin_state *x = cfw_thin_state();
    u32 a = cfw_thin_amount(rnd);
    if (!x || !a || !cfw_ptr_ok(pattern))
        return 0;
    if (x->side == VARY_RUN) {
        x->side = x->compare = x->armed_ms = 0;
        return 0;
    }
    struct thin_plan *p = &x->plan[x->index ^ 1];
    prepare(p, rnd, a, U32(rnd, RND_SEED)); /* also works on the same tick as a knob change */
    if (p->mode > RND_SCAT) {
        struct thin_plan *old = &x->plan[x->index];
        x->side = x->compare = x->armed_ms = 0;
        u32 t = p->map[2][0] - 1u;
        /* A nonzero knob edit can precede publication by one foreground
         * pass. Save the same plan the audio callback still sees. */
        if (t >= NUM_TRACKS || p->pv != pattern || p->map[3][0] == 2 || !current(old, rnd) || !same_source(old, p)) {
            /* A stale plan cannot remain audible. Retain the seed so the
             * player can restore the source and try the same draw again. */
            const char *why = t >= NUM_TRACKS ? "Select one track" :
                !old->amount || old->mode != p->mode ? "No preview" : "Source changed";
            drop(x, rnd);
            cfw_toast(why);
            return 0;
        }
        /* Check the audible plan, after validating the source. A small
         * dose can pick no sites and even a full draw can repeat the base.
         * Keep both knobs and the seed, without masking audio for a no-op. */
        u32 s = 0;
        while (s < NUM_STEPS && (!old->map[0][s] || old->map[0][s] == old->map[1][s]))
            s++;
        if (s == NUM_STEPS) {
            cfw_toast(checking ? "Vary no edit" : "Vary no edit - No Redo");
            return 0;
        }
        if (checking)
            return 1;
        cfw_edit_lock();
        for (; s < NUM_STEPS; s++)
            if (old->map[0][s] && old->map[0][s] != old->map[1][s]) {
                u8 *st = step_at(pattern, t, s);
                VFN(st, STEP_VT_SET_PARAM, void, int, int)(st, SP_NOTE, old->map[0][s] - 128);
            }
        old->amount = 0;
        cfw_edit_unlock();
        return 1;
    }
    if (p->mode != RND_THIN)
        for (u32 t = 0; t < NUM_TRACKS; t++)
            if (!valid(p->map[t]))
                return 0;
    if (p->pv != pattern || U32(rnd, RND_AMOUNT) != p->amount || !current(p, rnd))
        return 0;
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
    return 1;
}

/* Stock opens an Undo entry before dispatch. Check the published plan
 * on the press, then validate again at the actual write. */
int cfw_vary_refuse(void *rnd)
{
    if (!cfw_is_vary(rnd))
        return 0;
    if (!cfw_thin_amount(rnd)) {
        cfw_toast("Vary 0% - No edit");
        return 1;
    }
    return !apply(rnd, PTR(PTR(rnd, RND_SEL), SEL_PVIEW), 1);
}

int cfw_thin_apply(void *rnd, void *pattern)
{
    return apply(rnd, pattern, 0);
}
