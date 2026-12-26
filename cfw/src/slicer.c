/* The Slicer (redesign, user 2026-12-05). A sample track is One Shot (stock) or Slice. A Slice track keeps its own cut
 * list (mod_save cut[], saved with the project). On a Slice track the Start / End page is the Slicer (the Sample page stays
 * Sample / Folder); while it is up the pad grid is the slices, one pad each (4 rows of 16, the track's colour,
 * the selected one white).
 *
 *   top key           SLICES: encoder / knob 7 = the count (2 .. 64, equal cuts); Shift + click: 16 again
 *   bottom key        CUT: encoder / knob 7 = the selected slice's start (slice 1: its end), joined to its neighbour,
 *                     snapped to the nearest zero crossing; click = the slice split in two; Shift + click = that cut
 *                     removed (merged with the slice before)
 *   a pad             auditions and selects a slice, assigning it to held trigs outside previews
 *   Shift + top       ENGINE (also a One Shot track's Start / End page), latched: the encoder / knob 7 pick One Shot /
 *                     Slice until a key or Back lets go (cfw_slicer_engine; the control rules, 2026-12-07)
 *   Shift + bottom    PLACE: a layer, the pads show where the
 *                     slices land (ghost); encoder / knob 7 = On my trigs / Like the sample / One per step; click writes them
 *                     (one undo step); Back cancels. Shuffle: top rerolls; bottom + pad pins the original slice.
 *   Shift + encoder   zoom
 *   trigs held        (held before the page came up) the encoder or knob 7 gives them the next / previous slice
 * Cut edits: the trigs playing an edited slice (Start / End = its old edges) follow, one undo step per gesture; a new
 * count is a new plan (the trigs stay). Back to One Shot: every trig plays the whole sample again; the cut list stays.
 * Beat: press the active SLICES key to preview attacks. APPLY keeps only the cuts. */
#include "slice.h"
#ifdef BEAT_SLICER
#include "beat.h"
#endif
#include "dlw.h"
#include "ui.h"

extern u32 fw_step_toggle(void *sel, int track, int step);

#define SL_MAGIC 0x534c4336u /* "SLC6" */
#define ENGINE_SLICE 2       /* mod_save lpon[t] (the parked loop byte; 0 / 1 there mean One Shot) */
#define SNAP 2048            /* frames a cut looks for a zero crossing, each way */
enum { PL_TRIGS, PL_TIME, PL_STEPS, PL_SHUFFLE, PLACES };

static const u8 counts[] = {2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64};
#define COUNTS (sizeof counts / sizeof counts[0])
static const char *const way_name[PLACES] = {"On my trigs", "Like the sample", "One per step", "Shuffle"}; /* (user, 2026-12-06) */

#ifdef BEAT_SLICER
struct beat_preview {
    struct beat_scan scan;
    const s16 *left, *right; /* identity only: read from a freshly checked pool entry each tick */
    u32 frames, identity, opened;
    s16 sample;
    u8 level, done, channels, old_sel;
    u16 cuts[BEAT_SLICES];
};
_Static_assert(BEAT_SLICES <= MOD_SLICES && SP_POS_MAX == 32767, "Beat cut format");
#endif

/* Local, one gesture deep. Never persist sample, step or pattern pointers. */
struct cut_undo {
    u32 sig, time, hit[(NUM_STEPS + 31) / 32];
    u16 cuts[MOD_SLICES];
    u8 edges[NUM_STEPS][4], locks[NUM_STEPS];
    u16 cursor, view0;
    u8 zoom, cut;
    u8 live, track, group, sel;
};
_Static_assert(sizeof(struct cut_undo) <= 1024, "cut history");
_Static_assert(MOD_SLICES <= 255 && NUM_STEPS <= 255, "cut undo keys");
/* All three stock setters, checked against their booted parameter tables.
 * The two little-endian pairs may have data even without a lock. */
enum { EDGE_OFFSET = 0x12, EDGE_MASK = (1 << (SP_START - 8)) | (1 << (SP_END - 8)) };
enum { CUT_SINGLE, CUT_COUNT = MOD_SLICES };

struct slicer {
    u32 magic;
    u8 track, sel, cut, eng; /* the track shown; the selected slice; CUT picked (else SLICES); ENGINE picked */
    u8 place, up, pin_armed, play; /* PLACE open (its way + 1); pads ours (ticks left); bottom pressed in Shuffle;
                              * the slice playing + 1 (sounding()) */
    u32 edit_ms;             /* the last trig edit (undo grouping) */
    u32 pads_key;            /* what the pads show */
    u32 down[4];             /* main pads pressed here (their release is ours too) */
    u8 lv[NUM_STEPS];        /* each pad: 0 dark, 1 dim, 2 the track's colour, 3 white */
    u8 rgb[3], editing;          /* the colour cfw_slicer_rgb hands the LED hook */
#if defined(BEAT_SLICER) && ST_MAXCH > 1
    struct beat_preview beat;
#endif
    struct cut_undo undo;
    /* A PLACE preview only. One-based assignments, zero excludes this step. */
    u8 shuffle[NUM_STEPS];
    u32 seed, source_sig;
    s16 source_sample;
    u8 pin_count, blocked;
    u32 pins[2]; /* zero-based original slice identities, never mixed into one-based step assignments */
};
#if defined(BEAT_SLICER) && ST_MAXCH > 1
_Static_assert(sizeof(struct slicer) == 912, "Update the Play+ PLACE allocation probe");
#else
_Static_assert(sizeof(struct slicer) == 664, "Update the Play PLACE allocation probe");
#endif
_Static_assert(MOD_SLICES <= 64, "Shuffle pin mask");
_Static_assert(sizeof(struct sample) == 24, "shuffle_sig hashes all six populated words");

static struct slicer *state(int alloc)
{
    void **slot = cfw_pages_slicer(alloc);
    struct slicer *l = slot ? *slot : 0;
    if (l && l->magic == SL_MAGIC)
        return l;
    if (!alloc || !slot || !(l = cfw_state_make(slot, sizeof *l, SL_MAGIC))) /* (cfw_state_new: the pool arena) */
        return 0;
    l->track = 0xff;
    return l;
}

static void *ctrl_of(void *app) { return (char *)app + APP_CTRL; }
static struct mod_save *saved(u32 t) { return t < MOD_TRACKS ? cfw_mod_save_data() : 0; }

int cfw_slicer_on(u32 t)
{
    struct mod_save *ms = saved(t);
    return ms && ms->lpon[t] == ENGINE_SLICE;
}

static u32 track_len(void *app, u32 t)
{
    u32 len = 0;
    cfw_app_track(app, (int)t, &len);
    s32 n = (s32)len;
    return n < 1 ? 1 : n > NUM_STEPS ? NUM_STEPS : (u32)n;
}

static void *step(void *app, u32 t, u32 s) { return cfw_app_step(app, (int)t, (int)s); }

/* the track's trigs: steps[] in order (may be 0), how many */
static u32 trigs(void *app, u32 t, u8 *steps)
{
    u32 len = track_len(app, t), m = 0;
    for (u32 s = 0; s < len; s++)
        if (cfw_step_on(step(app, t, s))) {
            if (steps)
                steps[m] = (u8)s;
            m++;
        }
    return m;
}

/* the track's sample: the one its first trig plays. None without a trig: stock's Sample knob only changes trigs (the
 * track object's getParam answers yes but writes nothing; vdev, 2026-12-02); a new trig gets stock's current sample */
static int track_sample(void *app, u32 t, struct sample *smp, s16 *idx)
{
    s16 i = -1;
    for (u32 s = 0; i < 0 && s < NUM_STEPS; s++) {
        void *st = step(app, t, s);
        if (cfw_step_on(st))
            cfw_param(st, SP_SAMPLE, &i);
    }
    *idx = i;
    return i >= 0 && cfw_pool_sample(cfw_app_pool(app), (u32)i, smp);
}

/* ---- the cut list: c[0] = the slices n, c[1 .. n - 1] the cuts (0 .. SP_POS_MAX, rising) ---- */
static u32 lo(const u16 *c, u32 k) { return k ? c[k] : 0; }
static u32 hi(const u16 *c, u32 k) { return k + 1 < c[0] ? c[k + 1] : SP_POS_MAX; }

static void equal(u16 *c, u32 n)
{
    c[0] = (u16)n;
    for (u32 k = 1; k < n; k++)
        c[k] = (u16)((2u * k * SP_POS_MAX + n) / (2u * n));
}

/* track t's list; a track that never had one gets equal parts: an older file's Slice track (lps = its count index + 1,
 * lpe = its layout, until 2026-12-05) the ones its trigs play (as many as it had steps, On my trigs: trigs), else 16 */
static u16 *list(void *app, u32 t)
{
    struct mod_save *ms = saved(t);
    if (!ms)
        return 0;
    u16 *c = ms->cut[t];
    if (!c[0] || c[0] > MOD_SLICES) {
        u32 n = ms->lps[t] && ms->lps[t] <= COUNTS ? counts[ms->lps[t] - 1u] : 16;
        u32 m = ms->lpon[t] != ENGINE_SLICE ? 0 : ms->lpe[t] == 2 ? trigs(app, t, 0) : track_len(app, t);
        equal(c, m && n > m ? m : n);
        cfw_mod_touch();
    }
    return c;
}

/* trig st's Start / End (End 0 = not set: the whole sample); 0 = no trig there */
static int edges(void *st, u32 *a, u32 *b)
{
    s16 x = 0, y = SP_POS_MAX;
    if (!cfw_step_on(st))
        return 0;
    cfw_param(st, SP_START, &x);
    if (!cfw_param(st, SP_END, &y) || !y)
        y = SP_POS_MAX;
    *a = (u16)x, *b = (u16)y;
    return 1;
}

/* the slice trig st plays (its Start / End = that slice's edges): -1 none, -2 no trig */
static s32 slice_of(const u16 *c, void *st)
{
    u32 a, b;
    if (!edges(st, &a, &b))
        return -2;
    for (u32 k = 0; k < c[0]; k++)
        if (a == lo(c, k) && b == hi(c, k))
            return (s32)k;
    return -1;
}

/* For trigs with a slightly nudged Start, recover their slice by End and
 * proximity to the cut. Unassigned trigs take the selected slice. */
static s32 near_slice(const u16 *c, void *st, u32 sel)
{
    u32 a, b;
    if (edges(st, &a, &b) && a)
        for (u32 k = 0; k < c[0]; k++) {
            u32 start = lo(c, k);
            /* A whole sample and the last slice share an End. If Start was nudged,
             * prefer the selection if Start is closer to zero than to the cut. */
            if (b == hi(c, k) && (b != SP_POS_MAX || 2 * a >= start) && a + (b - start) / 2 >= start)
                return (s32)k;
        }
    return (s32)sel;
}

/* the slice track t's held trig plays (-3: none held) */
static s32 held_slice(void *app, u32 t, const u16 *c)
{
    void *h[1];
    u8 ht;
    return cfw_held_steps(app, h, &ht, 1) > 0 && ht == t ? slice_of(c, h[0]) : -3;
}

static void set_trig(void *st, u32 a, u32 b)
{
    cfw_edit_lock();
    VFN(st, STEP_VT_SET_PARAM, void, int, int)(st, SP_START, (int)a);
    VFN(st, STEP_VT_SET_PARAM, void, int, int)(st, SP_END, (int)b);
    cfw_edit_unlock();
}

/* The signature belongs to the result, including unassociated steps. An
 * intervening edit, stock Undo, track length or pattern change cancels it. */
static u32 cut_sig(void *app, u32 t, const u16 *c)
{
    void *pm = (char *)app + APP_PATMGR, *pr = PTR(pm, PM_PROJECT);
    u32 n = track_len(app, t);
    if (!cfw_ptr_ok(pr))
        return 0;
    u32 h = ui_fnv(FNV_BASIS ^ U32(pm, PM_PLAYING), (char *)pr + PROJ_NAME, PROJ_NAME_LEN);
    u32 view = U32(ctrl_of(app), CTRL_SEL + SEL_PVIEW);
    h = ui_fnv(h, &view, sizeof view);
    h = ui_fnv(h ^ n, c, sizeof(u16) * MOD_SLICES);
    for (u32 i = 0; i < n; i++) {
        const u8 *st = step(app, t, i);
        if (!st)
            return 0;
        h = ui_fnv(h, st + STEP_MASK, 4);
        if (cfw_step_on((void *)st)) {
            s16 note = 0, sample = -1;
            cfw_param((void *)st, SP_NOTE, &note);
            cfw_param((void *)st, SP_SAMPLE, &sample);
            h = ui_fnv(h, &note, sizeof note);
            h = ui_fnv(h, &sample, sizeof sample);
            h = ui_fnv(h, st + EDGE_OFFSET, 4);
        }
    }
    return h;
}

static void cut_begin(struct slicer *l, void *app, u32 t, const u16 *c, u32 group)
{
    struct cut_undo *u = &l->undo;
    if (group && u->live && u->track == t && u->group == group &&
        fw_millis - u->time <= GESTURE_MS && u->sig == cut_sig(app, t, c))
        return;
    u->live = 0;
    u->track = (u8)t;
    u->group = (u8)group;
    u->sel = l->sel;
    u->cut = l->cut;
    struct cfw_pts *pt = cfw_pts();
    u->cursor = pt->cursor;
    u->view0 = pt->view0;
    u->zoom = pt->zoom;
    cfw_zero(u->hit, sizeof u->hit);
    cfw_copy(u->cuts, c, sizeof u->cuts);
    l->editing = 0;
}

static void cut_finish(struct slicer *l, void *app, u32 t, const u16 *c)
{
    struct cut_undo *u = &l->undo;
    u->sig = cut_sig(app, t, c);
    u->time = fw_millis;
    u->live = u->sig != 0;
    cfw_mod_touch();
}

static int steps_held(void *app)
{
    void *one[1];
    if (!cfw_held_steps(app, one, 0, 1))
        return 0;
    cfw_toast("Release steps");
    return 1;
}

static void undo_cut(struct slicer *l, void *app, u32 t, u16 *c)
{
    struct cut_undo *u = &l->undo;
    if (!u->live) {
        cfw_toast("No cut undo");
        return;
    }
    if (steps_held(app))
        return;
    u->live = 0;
    if (u->track != t || !u->cuts[0] || u->cuts[0] > MOD_SLICES || u->sig != cut_sig(app, t, c)) {
        cfw_toast("Source changed");
        return;
    }
    for (u32 k = 1; k < u->cuts[0]; k++)
        if (u->cuts[k] <= lo(u->cuts, k - 1) || u->cuts[k] >= SP_POS_MAX)
            return;
    cfw_copy(c, u->cuts, sizeof u->cuts);
    int changed = 0;
    for (u32 i = 0; i < NUM_STEPS; i++) {
        if (!(u->hit[i >> 5] & (1u << (i & 31))))
            continue;
        u8 *st = step(app, t, i);
        cfw_edit_lock();
        cfw_copy(st + EDGE_OFFSET, u->edges[i], 4);
        st[STEP_MASK + 1] = (u8)((st[STEP_MASK + 1] & ~EDGE_MASK) | u->locks[i]);
        cfw_edit_unlock();
        changed = 1;
    }
    if (changed) {
        void *ctrl = ctrl_of(app);
        CFW_DIRTY(ctrl, A);
        CFW_DIRTY(ctrl, B);
    }
    struct cfw_pts *pt = cfw_pts();
    pt->cursor = u->cursor;
    pt->view0 = u->view0;
    pt->zoom = u->zoom;
    l->cut = u->cut;
    l->sel = u->sel < c[0] ? u->sel : 0;
    cfw_toast("Cuts restored");
    l->editing = 0;
    cfw_mod_touch();
}

/* one undo step per gesture, begun by the first trig it changes */
static void edit(struct slicer *l, void *app)
{
    if (!l->editing || fw_millis - l->edit_ms > GESTURE_MS)
        cfw_edit_begin(ctrl_of(app), "Slice");
    l->editing = 1;
    l->edit_ms = fw_millis;
}

/* the trigs of track t playing [a0, b0) play [a1, b1) */
static void retrig(struct slicer *l, void *app, u32 t, u32 a0, u32 b0, u32 a1, u32 b1)
{
    u32 len = track_len(app, t), a, b;
    for (u32 s = 0; s < len; s++) {
        void *st = step(app, t, s);
        if (edges(st, &a, &b) && a == a0 && b == b0) {
            struct cut_undo *u = &l->undo;
            u32 mask = 1u << (s & 31);
            if (!(u->hit[s >> 5] & mask)) {
                u->hit[s >> 5] |= mask;
                cfw_copy(u->edges[s], (u8 *)st + EDGE_OFFSET, 4);
                u->locks[s] = U8(st, STEP_MASK + 1) & EDGE_MASK;
            }
            edit(l, app);
            set_trig(st, a1, b1);
        }
    }
}

/* ---- zero crossings: frame = position x frames / 32767 (stock's Start / End, vdev) ---- */
static u32 frame_of(const struct sample *sm, u32 p) { return (u32)((float)p * (float)sm->frames / (float)SP_POS_MAX); }
static u32 pos_of(const struct sample *sm, u32 f)
{
    return (u32)((float)f * (float)SP_POS_MAX / (float)sm->frames + 0.5f);
}

/* p moved to the nearest zero crossing of the sample (its first channel) past old in the direction it moved, within
 * SNAP frames; only where the sample is in RAM (a streamed one: its first ST_RES frames); else p */
static u32 snap(const struct sample *sm, u32 p, u32 old)
{
    const s16 *x = sm->ch[0];
    u32 r = sm->frames && x ? ST_IN_RAM(x, sm->frames) : 0;
    s32 f = (s32)frame_of(sm, p), o = (s32)frame_of(sm, old), dir = p > old ? 1 : -1;
    for (s32 d = 0; d < SNAP; d++)
        for (s32 i = f - d; i <= f + d; i += 2 * d + !d) {
            if (i < 1 || (u32)i >= r || (i - o) * dir <= 0 || (x[i - 1] < 0) == (x[i] < 0))
                continue;
            u32 q = pos_of(sm, (u32)i);
            return q != old && q <= SP_POS_MAX ? q : p;
        }
    return p;
}

/* the cut the encoder moves: the selected slice's start, slice 1's end */
static u32 edited(const struct slicer *l, const u16 *c) { return l->sel ? l->sel : c[0] > 1; }

/* cut j to position v (between its neighbours); the trigs of the two slices it joins follow */
static void move_cut(struct slicer *l, void *app, u32 t, u16 *c, u32 j, u32 v)
{
    u32 a = lo(c, j - 1), b = hi(c, j), o = c[j];
    if (j >= c[0] || v <= a || v >= b || v == o) /* (j >= 1: edited()) */
        return;
    cut_begin(l, app, t, c, j);
    retrig(l, app, t, a, o, a, v);
    retrig(l, app, t, o, b, v, b);
    c[j] = (u16)v;
    cut_finish(l, app, t, c);
}

/* Click: the selected slice split in two (at its middle, snapped); its trigs play the first half */
static void split(struct slicer *l, void *app, u32 t, u16 *c, const struct sample *sm)
{
    u32 k = l->sel, a = lo(c, k), b = hi(c, k), m = snap(sm, (a + b) / 2, a);
    m = m > a && m < b ? m : (a + b) / 2; /* (the nearest zero crossing past the slice: its middle, as the encoder) */
    if (c[0] >= MOD_SLICES || m <= a || m >= b)
        return;
    cut_begin(l, app, t, c, CUT_SINGLE);
    retrig(l, app, t, a, b, a, m);
    for (u32 i = c[0]; i > k + 1; i--)
        c[i] = c[i - 1];
    c[k + 1] = (u16)m;
    c[0]++;
    cut_finish(l, app, t, c);
}

/* Shift + click on CUT: the edited cut removed, its two slices one (their trigs play it) */
static void merge(struct slicer *l, void *app, u32 t, u16 *c)
{
    u32 j = edited(l, c);
    if (!j)
        return;
    u32 a = lo(c, j - 1), m = c[j], b = hi(c, j);
    cut_begin(l, app, t, c, CUT_SINGLE);
    retrig(l, app, t, a, m, a, b);
    retrig(l, app, t, m, b, a, b);
    for (u32 i = j; i + 1 < c[0]; i++)
        c[i] = c[i + 1];
    c[0]--;
    l->sel = (u8)(j - 1);
    cut_finish(l, app, t, c);
}

/* the count: d steps through counts[] from n (equal cuts, the trigs stay: a new plan) */
static void count(struct slicer *l, void *app, u32 t, u16 *c, s32 d)
{
    u32 n0 = c[0];
    for (; d; d += d > 0 ? -1 : 1) {
        u32 i = d > 0 ? 0 : COUNTS - 1;
        if (d > 0)
            while (i < COUNTS - 1 && counts[i] <= c[0])
                i++;
        else
            while (i > 0 && counts[i] >= c[0])
                i--;
        if (d > 0 ? counts[i] <= c[0] : counts[i] >= c[0]) /* at the end of the range (or one slice, below 2): the
                                                            * cuts as they are (equal() would undo moved ones) */
            break;
        if (c[0] == n0)
            cut_begin(l, app, t, c, CUT_COUNT);
        equal(c, counts[i]);
    }
    if (c[0] == n0)
        return;
    if (l->sel >= c[0])
        l->sel = (u8)(c[0] - 1);
    cut_finish(l, app, t, c);
}

static int pads_down(const struct slicer *l) { return l->down[0] | l->down[1] | l->down[2] | l->down[3]; }

/* The key tail consumes the release, including if PLACE opens while bottom is still held. */
static int originals(const struct slicer *l)
{
    return l->pin_armed && (cfw_ram.view.slicer_keys & (1u << BTN_BOT));
}

static int pinned(const struct slicer *l, u32 k) { return (l->pins[k >> 5] >> (k & 31)) & 1; }

/* Also invalidate if a pool slot changes while the assignments still refer to the same index. */
static u32 shuffle_sig(void *app, u32 t, const u16 *c, const struct sample *sm)
{
    u32 sig = cut_sig(app, t, c);
    return sig ? ui_fnv(ui_fnv(sig, sm, sizeof *sm), sm->name, POOL_ENTRY_SIZE - ENT_NAME) : 0;
}

/* Shuffle reads the slice assignments once per draw of lots, never on a display tick.
 * No global RNG state, PCM or sequencer state is consumed. */
static void shuffle(struct slicer *l, void *app, u32 t, const u16 *c, s16 sample)
{
    u8 slots[NUM_STEPS], before[NUM_STEPS], next[NUM_STEPS];
    u32 n = 0, len = track_len(app, t);
    cfw_zero(next, sizeof next);
    for (u32 i = 0; i < len; i++) {
        void *st = step(app, t, i);
        s16 id = -1;
        s32 k = slice_of(c, st);
        if (k >= 0 && cfw_param(st, SP_SAMPLE, &id) && id == sample) {
            if (pinned(l, (u32)k))
                next[i] = (u8)(k + 1);
            else {
                slots[n] = (u8)i;
                before[n++] = (u8)(k + 1);
            }
        }
    }
    u32 seed = l->seed ? l->seed : fw_millis | 1u;
    for (u32 i = 0; i < n; i++) {
        seed ^= seed << 13;
        seed ^= seed >> 17;
        seed ^= seed << 5;
        u32 j = seed % (i + 1);
        next[slots[i]] = next[slots[j]];
        next[slots[j]] = before[i];
    }
    l->seed = seed;
    /* Avoid an identity even with repeated slice numbers. A second draw may
     * only have one possible outcome, e.g. two different trigs. */
    u32 changed = 0, fresh = 0;
    for (u32 i = 0; i < n; i++) {
        changed += next[slots[i]] != before[i];
        fresh += next[slots[i]] != l->shuffle[slots[i]];
    }
    if (!changed || !fresh) {
        u32 a = 0, b = 1;
        while (b < n && before[b] == before[a])
            b++;
        if (b < n) {
            /* Start again from the saved assignments. If swapping the first
             * different pair would repeat the last draw, change a third slot
             * instead. At n=2 there is only one possible exchange. */
            u32 different = 0;
            for (u32 i = 0; i < n; i++) {
                next[slots[i]] = before[i];
                u32 j = i == a ? b : i == b ? a : i;
                different |= before[j] ^ l->shuffle[slots[i]];
            }
            if (!different && n >= 3) {
                u32 k = b == 1 ? 2 : 1;
                if (before[k] == before[a])
                    a = k;
                else
                    b = k;
            }
            next[slots[a]] = before[b];
            next[slots[b]] = before[a];
            changed = 1;
        }
    }
    /* With pins, an impossible draw still shows the originals so a pad can unpin.
     * With no pins retain J25's empty plan and "Need two slices". */
    l->blocked = !changed;
    if (!changed && !l->pin_count)
        cfw_zero(next, sizeof next);
    cfw_copy(l->shuffle, next, sizeof next);
}

static int current_plan(struct slicer *l, void *app, u32 t, const u16 *c, s16 sample, const struct sample *sm)
{
    if (sm && l->source_sig && l->source_sample == sample && l->source_sig == shuffle_sig(app, t, c, sm))
        return 1;
    l->place = 0;
    cfw_toast("Source changed");
    return 0;
}

static void apply_shuffle(struct slicer *l, void *app, u32 t, const u16 *c)
{
    u32 len = track_len(app, t), edited = 0;
    for (u32 i = 0; i < len; i++) {
        if (!l->shuffle[i] || l->shuffle[i] > c[0])
            continue;
        u32 k = l->shuffle[i] - 1u;
        void *st = step(app, t, i);
        if (k == (u32)slice_of(c, st))
            continue;
        if (!edited) {
            cfw_edit_begin(ctrl_of(app), "Shuffle");
            edited = 1;
        }
        set_trig(st, lo(c, k), hi(c, k));
    }
    if (!edited) {
        cfw_toast("Need two slices");
        return;
    }
    l->editing = l->undo.live = l->place = 0;
    cfw_refresh_pads(ctrl_of(app));
}

/* ---- PLACE: where the slices land. steps[i] gets slice i mod n; returns how many steps ---- */
static u32 plan(void *app, u32 t, const u16 *c, u32 way, u8 *steps)
{
    u32 len = track_len(app, t), m = 0;
    if (way == PL_TRIGS)
        return trigs(app, t, steps);
    s32 prev = -1;
    for (u32 k = 0; k < c[0]; k++) {
        s32 s = way == PL_STEPS ? (s32)k : (s32)((lo(c, k) * 2u * len + SP_POS_MAX) / (2u * SP_POS_MAX));
        if (s <= prev)
            s = prev + 1;
        if (s >= (s32)len)
            break;
        steps[m++] = (u8)s;
        prev = s;
    }
    return m;
}

/* Click in PLACE: the slices on the steps, one undo step (Like the sample / One per step: the track's trigs are the plan's) */
static void place(struct slicer *l, void *app, u32 t, const u16 *c, s16 sample)
{
    void *ctrl = ctrl_of(app);
    u8 steps[NUM_STEPS];
    u32 way = l->place - 1u, m = plan(app, t, c, way, steps), len = track_len(app, t), want[2] = {0, 0};
    if (!m) {
        cfw_toast("No trigs");
        return;
    }
    l->undo.live = 0;
    cfw_edit_begin(ctrl, "Place");
    if (way != PL_TRIGS) { /* the trigs, as the pads do it */
        for (u32 k = 0; k < m; k++)
            want[steps[k] >> 5] |= 1u << (steps[k] & 31);
        for (u32 s = 0; s < len; s++)
            if ((u32)cfw_step_on(step(app, t, s)) != ((want[s >> 5] >> (s & 31)) & 1u))
                fw_step_toggle((char *)ctrl + CTRL_SEL, (int)t, (int)s);
    }
    for (u32 k = 0; k < m; k++) {
        void *st = step(app, t, steps[k]);
        u32 j = k % c[0];
        cfw_edit_lock(); /* (the sample with its Start / End: no voice starts between them) */
        VFN(st, STEP_VT_SET_PARAM, void, int, int)(st, SP_SAMPLE, sample);
        set_trig(st, lo(c, j), hi(c, j));
        cfw_edit_unlock();
    }
    l->place = 0;
    l->editing = 0;
    cfw_refresh_pads(ctrl);
}

/* Only the fixed-size part of a stock note-on. The instrument's full note-on looks up its last Sample target
 * (not necessarily the first trig's sample) and can grow its vector of channel pointers. */
struct reader_sample {
    const s16 *ch[ST_MAXCH];
    u32 channels, frames;
};
_Static_assert(RD_DATA + sizeof(struct reader_sample) == RD_START, "stock reader descriptor");
extern void fw_reader_sample(void *rd, const struct reader_sample *sample);
extern void fw_pitch_rate(void *pitch, float rate);
extern void fw_pitch_note(void *pitch, u32 note);
extern void fw_pitch_apply(void *pitch);
#define PITCH_READER 12
#define PITCH_RATE 16

static int audible(const struct sample *sm)
{
    return sm->channels && sm->channels <= ST_MAXCH && sm->ch[0] &&
           (sm->channels == 1 || (sm->ch[1] && sm->ch[1] != sm->ch[0])) &&
           sm->rate >= 8000 && sm->rate <= 192000;
}

/* A cold voice starts at the sample's native pitch (C4). Keep the last note and level on a warm voice.
 * An active voice playing a different sample is left alone. All checks on the live reader share the edit lock
 * with publication, so a sequencer note cannot change the binding between the check and the pad. */
static void audition(u32 t, const u16 *c, u32 k, const struct sample *sm)
{
    char *rd = cfw_mod_reader(t);
    /* The pool can advertise a whole file when only its prefix is resident. A missing stream entry
     * is not proof of residency, including on a previously bound voice. */
    if (!rd || !audible(sm))
        return;
    if (!cfw_beat_resident(sm)) {
        cfw_toast("Short samples only");
        return;
    }
    u32 a = frame_of(sm, lo(c, k)), b = frame_of(sm, hi(c, k));
    if (a >= b || b > sm->frames)
        return;
    char *pitch = rd + (INST_PITCH - INST_READER);
    struct reader_sample sample = {{sm->ch[0]}, sm->channels, sm->frames};
#if ST_MAXCH > 1
    if (sm->channels == 2)
        sample.ch[1] = sm->ch[1];
#endif
    cfw_edit_lock();
    if (cfw_ram.view.pool_busy || PTR(pitch, PITCH_READER) != rd)
        goto done;
    if (PTR(rd, RD_DATA) != (const void *)sample.ch[0] ||
#if ST_MAXCH > 1
        PTR(rd, RD_DATA + 4) != (const void *)sample.ch[1] ||
#endif
        U32(rd, RD_START - 8) != sm->channels || U32(rd, RD_START - 4) != sm->frames ||
        AT(pitch, PITCH_RATE, float) != sm->rate) {
        if (U8(rd, RD_ACTIVE))
            goto done;
        fw_reader_sample(rd, &sample);
        fw_pitch_rate(pitch, sm->rate);
        fw_pitch_note(pitch, 60);
        fw_pitch_apply(pitch);
    }
    /* The renderer advances by a whole frame count and 16 fractional bits. Even a warm reader must
     * make progress. This also rejects NaNs and infinities (192 kHz up five octaves is below 140). */
    float step = AT(rd, RD_STEP, float);
    if (!(step >= 1.0f / 65536 && step < 256))
        goto done;
    U32(rd, RD_START) = a, U32(rd, RD_END) = b, U32(rd, RD_POS) = a;
    U32(rd, RD_POS - 4) = 0; /* fractional position */
    U32(rd, RD_BLOCK0) = a >> 7, U32(rd, RD_BLOCK1) = b >> 7;
    U32(rd, RD_ATTACK_END) = (a >> 7) + 1, U32(rd, RD_DECAY_START) = b >> 7 ? (b >> 7) - 1 : 0; /* (no
        * attack / decay: stock's one block against a click; a slice ending in block 0 must not wrap to 0xffffffff) */
    U8(rd, RD_REVERSE) = 0;
    cfw_ram.view.audition |= (u8)(1u << t);
    __asm__ volatile("dmb" ::: "memory"); /* Clang can move the ACTIVE store ahead of the envelope fields. */
    U8(rd, RD_ACTIVE) = 1;
done:
    cfw_edit_unlock();
}

#ifdef BEAT_SLICER
static struct beat_preview *beat_space(struct slicer *l)
{
#ifdef ST_BEAT_BYTES
    _Static_assert(sizeof(struct beat_preview) <= ST_BEAT_BYTES, "mono Beat storage");
    (void)l;
    return cfw_st_beat();
#else
    return &l->beat;
#endif
}

static struct beat_preview *active_beat(struct slicer *l)
{
    struct beat_preview *b = beat_space(l);
    return b && b->level ? b : 0;
}
#define BEATING(l) (active_beat(l) != 0)
#define EMPTY_PREVIEW(n) ((n) == 0) /* saved lists always have at least one slice */

static u32 beat_identity(const struct sample *sm)
{
    return ui_fnv(ui_fnv(FNV_BASIS ^ cfw_ram.pool_generation, &sm->rate, sizeof sm->rate), sm->name, POOL_ENTRY_SIZE - ENT_NAME);
}

static void beat_open(struct slicer *l, const struct sample *sm, s16 sample)
{
    struct beat_preview *b = beat_space(l);
    if (!b)
        return;
    if (!audible(sm)) {
        cfw_toast("Check sample rate or channels");
        return;
    }
    cfw_zero(b, sizeof *b);
    b->opened = fw_millis;
    b->level = 8;
    b->sample = sample;
    b->left = sm->ch[0];
    b->right = sm->ch[1];
    b->frames = sm->frames;
    b->identity = beat_identity(sm);
    b->channels = (u8)sm->channels;
    b->old_sel = l->sel;
    l->sel = l->play = 0;
}

/* Do not let a quick double-tap overwrite manual cuts. Reveal APPLY when it becomes usable. */
static int beat_ready(const struct beat_preview *b) { return b->cuts[0] && (u32)(fw_millis - b->opened) >= 500; }

static void beat_cancel(struct slicer *l)
{
    struct beat_preview *b = active_beat(l);
    if (b) {
        l->sel = b->old_sel;
        b->level = l->play = 0;
    }
}

/* Return the list to show and audition. Only the main-loop key pass advances the scan.
 * A streamed entry advertises its full file length even when only the prefix is resident. */
static u16 *beat_list(struct slicer *l, u32 t, u16 *saved_cuts, const struct sample *sm, s16 sample, int tick)
{
    struct beat_preview *b = active_beat(l);
    if (b) {
        if (!sm || cfw_ram.view.pool_busy || !audible(sm) || l->track != t || sample != b->sample || sm->frames != b->frames ||
            sm->channels != b->channels || beat_identity(sm) != b->identity ||
            sm->ch[0] != b->left || sm->ch[1] != b->right) {
            beat_cancel(l);
        } else if (!cfw_beat_resident(sm)) {
            b->done = 2;
            b->cuts[0] = 0;
        } else if (tick && !b->done && beat_scan_tick(&b->scan, sm->ch[0], sm->ch[1], b->frames, (u32)sm->rate)) {
            b->done = 1;
            beat_pick(&b->scan, b->level, b->cuts);
        }
    }
    return b && b->level ? b->cuts : saved_cuts;
}
#else
#define BEATING(l) 0
#define EMPTY_PREVIEW(n) 0
#define beat_list(l, t, c, sm, sample, tick) (c)
#endif

/* the view follows track t: another track's starts unzoomed on slice 1, SLICES; the selection stays in the list
 * (a list loaded or reset since) */
static void follow(struct slicer *l, struct cfw_pts *pt, u32 t, const u16 *c)
{
    if (l->track != t) {
        l->editing = l->undo.live = 0;
        l->track = (u8)t;
        l->sel = l->cut = l->place = 0;
        pt->zoom = 0;
        pt->view0 = 0;
    }
    if (!EMPTY_PREVIEW(c[0]) && l->sel >= c[0])
        l->sel = (u8)(c[0] - 1);
}

static void loop_mask(struct mod_save *ms, u32 mask)
{
    cfw_edit_lock();
    ms->kbd = CFW_LOOP_TAG;
    ms->kpad[0] = 0x37;
    ms->kpad[1] = (u8)mask;
    ms->kpad[2] = (u8)~mask;
    cfw_edit_unlock();
}

/* the Start / End page's Shift + top key, any track: ENGINE latched (the control rules, user 2026-12-07): the encoder
 * / knob 7 pick One Shot / Slice, Shift held or not, until a key is tapped or Back, which only let go (a One Shot
 * page's keys would set Start / End at the cursor). 1 = taken */
int cfw_slicer_engine(void *app, u32 t, u32 kind, u32 id, u32 val)
{
    struct slicer *l = state(1);
    struct mod_save *ms = saved(t);
    u32 shift = cfw_ram.view.shift & 1;
    if (!l || !ms || BEATING(l))
        return 0;
    if (kind == IN_KEY && id == BTN_TOP && shift) {
        if (val == IN_PRESS)
            l->eng = 1;
        return 1;
    }
    if (l->eng && shift && kind == IN_KEY && id == BTN_BOT && ms->lpon[t] != ENGINE_SLICE) {
        if (val == IN_PRESS) {
            u32 mask = cfw_loop_mask(ms) ^ (1u << t);
            loop_mask(ms, mask);
            cfw_mod_touch();
            cfw_toast(mask & (1u << t) ? "Loop: short forward" : "Loop Off");
        }
        return 1;
    }
    if (l->eng && !shift && kind == IN_KEY && (id == BTN_TOP || id == BTN_BOT || id == BTN_BACK)) {
        if (val == IN_PRESS)
            l->eng = 0;
        return 1;
    }
    if (!l->eng || (kind != IN_ENC && (kind != IN_KNOB || id != SE_KNOB)))
        return 0;
    u32 on = (s32)val > 0;
    if (on == (u32)cfw_slicer_on(t))
        return 1;
    void *ctrl = ctrl_of(app);
    l->undo.live = 0;
    if (on) { /* Slice: nothing in the sequence changes (the list first: an older file's slices are read as One Shot) */
        ms->lpon[t] = 0;
        list(app, t);
        u32 mask = cfw_loop_mask(ms);
        if (mask & (1u << t))
            loop_mask(ms, mask & ~(1u << t));
        ms->lpon[t] = ENGINE_SLICE;
    } else { /* One Shot: every trig the whole sample again; the list stays */
        u32 len = track_len(app, t), any = 0;
        ms->lpon[t] = 0;
        for (u32 s = 0; s < len; s++) {
            void *st = step(app, t, s);
            if (!cfw_step_on(st))
                continue;
            if (!any++)
                cfw_edit_begin(ctrl, "One Shot");
            set_trig(st, 0, SP_POS_MAX);
        }
        l->place = 0;
    }
    cfw_mod_touch();
    return 1;
}

void cfw_slicer_unlatch(void) /* (pages.c: the page changed) */
{
    struct slicer *l = state(0);
    cfw_stop_auditions(0);
    if (l) {
        l->eng = l->editing = l->undo.live = l->place = 0;
#ifdef BEAT_SLICER
        beat_cancel(l);
#endif
    }
}

/* bit 0: PLACE or Beat preview; bit 1: ENGINE latched; bit 2: pad held */
u32 cfw_slicer_state(void)
{
    struct slicer *l = state(0);
    return l ? (u32)(l->place || BEATING(l)) | (u32)l->eng << 1 |
                   (u32)(l->up && pads_down(l)) << 2 : 0;
}

/* A click can close PLACE or APPLY on press. Its release must never go to
 * the stock Menu, including when a page switch intervenes. */
int cfw_slicer_tail(u32 id, u32 val)
{
    if (id != BTN_CLICK && id != BTN_TOP && id != BTN_BOT && id != BTN_BACK)
        return 0;
    u32 bit = 1u << id;
    u32 held = cfw_ram.view.slicer_keys & bit;
    if (val == IN_PRESS || val == IN_RELEASE)
        cfw_ram.view.slicer_keys &= (u8)~bit;
    return val != IN_PRESS && held;
}

static int handle_input(void *app, u32 t, u32 kind, u32 id, u32 val);
int cfw_slicer_input(void *app, u32 t, u32 kind, u32 id, u32 val)
{
    if (kind == IN_KEY && cfw_slicer_tail(id, val))
        return 1;
    if (kind == IN_KEY && id == BTN_BACK && val != IN_PRESS)
        return 0; /* a stock press keeps its release, even if PLACE has opened */
    int taken = handle_input(app, t, kind, id, val);
    if (taken && kind == IN_KEY && val == IN_PRESS && (id == BTN_CLICK || id == BTN_TOP || id == BTN_BOT || id == BTN_BACK))
        cfw_ram.view.slicer_keys |= (u8)(1u << id);
    return taken;
}

/* the held trigs on track t (others' left alone) play slice `pick`, or (-1) the next / previous one by d's sign; 0 = none
 * held */
static int give_held(struct slicer *l, void *app, u32 t, const u16 *c, s32 pick, s32 d)
{
    void *h[NUM_STEPS];
    u8 tt[NUM_STEPS];
    int nh = cfw_held_steps(app, h, tt, NUM_STEPS), on_t = 0;
    u8 next_sel = l->sel;
    for (int i = 0; i < nh; i++) {
        if (tt[i] != t)
            continue;
        s32 old = slice_of(c, h[i]);
        s32 k = pick >= 0 ? pick : old < 0 ? near_slice(c, h[i], l->sel) : old + (d > 0 ? 1 : -1);
        k = k < 0 ? 0 : k >= (s32)c[0] ? (s32)c[0] - 1 : k;
        if (k != old) {
            edit(l, app);
            set_trig(h[i], lo(c, (u32)k), hi(c, (u32)k));
        }
        /* Every unassigned hit uses the pre-turn selection. Follow a common
         * result, but keep the selection if the held hits end on different slices. */
        next_sel = on_t && next_sel != k ? l->sel : (u8)k;
        on_t = 1;
    }
    l->sel = next_sel;
    if (on_t) /* (their release keeps them, as after a knob turn; else stock deletes them) */
        U8(PTR(ctrl_of(app), CTRL_MODE), MODE_HELD_EDITED) = 1;
    return on_t;
}

/* the Slicer view's input (pages.c: a Slice track's Start / End page). 1 = taken */
static int handle_input(void *app, u32 t, u32 kind, u32 id, u32 val)
{
    /* A pool progress callback can land on either edge. Pair main-pad
     * events even while the channel vector is moving, without reading it. */
    int busy = cfw_ram.view.pool_busy;
    struct slicer *l = state(!busy);
    u32 pad = id / LED_COLS * PAD_COLS + id % LED_COLS;
    int held = 0;
    if (kind == IN_PAD) {
        if (id >= PAD_ROWS * LED_COLS || id % LED_COLS >= PAD_COLS)
            return 0;
        if (!l)
            return busy;
        u32 bit = 1u << (pad & 31), *word = &l->down[pad >> 5];
        if (val != IN_PRESS) {
            u32 ours = *word & bit;
            if (val == IN_RELEASE)
                *word &= ~bit;
            return ours != 0;
        }
        held = pads_down(l);
        *word |= bit;
    }
    int place_key = kind == IN_KEY && (id == BTN_CLICK || id == BTN_TOP || id == BTN_BOT);
    int slice_event = kind == IN_PAD || place_key || kind == IN_ENC || (kind == IN_KNOB && id == SE_KNOB);
    if (busy) {
#ifdef BEAT_SLICER
        if (l)
            beat_cancel(l);
#endif
        /* No audition or apply through a moving sample entry. The key
         * tail still owns the release when the pool becomes available. */
        if (l && kind == IN_KEY && id == BTN_BOT)
            l->pin_armed = 0;
        return slice_event || (kind == IN_KEY && id == BTN_BACK && l && l->place);
    }
    struct cfw_pts *pt = cfw_pts();
    u16 *c = list(app, t);
    u32 shift = cfw_ram.view.shift & 1;
    if (!l || !pt || !c)
        return kind == IN_PAD; /* a pad press already owns its release */
#ifndef BEAT_SLICER
    follow(l, pt, t, c);
#endif
    struct sample smp;
    s16 sample;
    int have = track_sample(app, t, &smp, &sample);
#ifdef BEAT_SLICER
    u16 *saved_cuts = c;
    int preview = BEATING(l);
    c = beat_list(l, t, c, have ? &smp : 0, sample, 0);
    if (preview && !BEATING(l)) {
        /* Drop a stale Apply or edit, but keep Play and Shift paired
         * with stock even if the reload ended between input events. */
        return slice_event || (kind == IN_KEY && id == BTN_BACK);
    }
    follow(l, pt, t, c);
#endif
    s32 d = (s32)val;
    if (kind == IN_PAD) { /* a main pad: a slice (PLACE: none) */
        u32 k = pad;
        /* Once bottom is released, keep the last pin gesture guarded
         * until all its pads are up. The next bare pad is J25 again. */
        if (!held)
            l->pin_armed = (u8)originals(l);
        if (l->place == PL_SHUFFLE + 1 && k < NUM_STEPS && l->shuffle[k]) {
            if (!current_plan(l, app, t, c, sample, have ? &smp : 0))
                return 1;
            u32 index = l->shuffle[k] - 1u;
            if (originals(l)) {
                if (held || shift || steps_held(app))
                    return 1;
                index = (u32)slice_of(c, step(app, t, k));
                if (index >= c[0])
                    return 1;
                l->pin_count += pinned(l, index) ? -1 : 1;
                l->pins[index >> 5] ^= 1u << (index & 31);
                shuffle(l, app, t, c, sample);
            }
            if (index < c[0])
                audition(t, c, index, &smp);
        } else if (!l->place && k < c[0]) {
            l->sel = (u8)k;
            if (!shift && !BEATING(l) && !l->eng)
                give_held(l, app, t, c, (s32)k, 0);
            if (have)
                audition(t, c, k, &smp);
        }
        return 1;
    }
    if (kind == IN_KEY && id == BTN_BACK) { /* PLACE: Back cancels (its hold and release too) */
        if (!l->place && !BEATING(l)) {
            if (!shift)
                return 0;
            if (val == IN_PRESS)
                undo_cut(l, app, t, c);
        }
#ifdef BEAT_SLICER
        beat_cancel(l);
#endif
        l->place = 0;
        return 1;
    }
    int knob = kind == IN_KNOB && id == SE_KNOB;
    s32 step = knob ? (d > 0) - (d < 0) : d; /* (a list, PLACE / SLICES: the knob one entry a click; it sends 1, 8, 27) */
    if (kind == IN_ENC && shift) { /* zoom, around the edited cut */
        pt->cursor = (u16)(c[0] > 1 ? c[edited(l, c)] : 16384);
        cfw_pts_zoom(pt, d);
        return 1;
    }
#ifdef BEAT_SLICER
    struct beat_preview *b = active_beat(l);
    if (b) {
        if (knob) {
            if (b->done == 1)
                b->level = (u8)beat_distinct(&b->scan, b->level, step, b->cuts);
            return 1;
        }
        if (kind == IN_ENC) {
            if (b->done == 2)
                return 1;
            s32 level = (s32)b->level + step;
            b->level = (u8)(level < 1 ? 1 : level > 16 ? 16 : level);
            if (b->done == 1)
                beat_pick(&b->scan, b->level, b->cuts);
            return 1;
        }
        if (kind != IN_KEY || (id != BTN_TOP && id != BTN_BOT && id != BTN_CLICK))
            return 0;
        if (val == IN_PRESS && !shift) {
            if (id == BTN_BOT)
                beat_cancel(l);
            else if (id == BTN_TOP && beat_ready(b)) {
                u32 i = 0;
                while (i < b->cuts[0] && b->cuts[i] == saved_cuts[i])
                    i++;
                if (i == b->cuts[0]) {
                    b->level = 0;
                    l->cut = 1;
                    return 1;
                }
                cut_begin(l, app, t, saved_cuts, CUT_SINGLE);
                l->undo.sel = b->old_sel;
                cfw_copy(saved_cuts, b->cuts, b->cuts[0] * sizeof(u16));
                l->cut = 1; /* the next detent fine-tunes one cut instead of replacing the whole plan */
                b->level = 0;
                cut_finish(l, app, t, saved_cuts);
            }
        }
        return 1;
    }
#endif
    if (l->place) { /* PLACE: click commits, top redraws only in Shuffle. */
        if (!have) {
            l->place = 0;
            cfw_toast("Sample missing");
            return kind == IN_ENC || knob || place_key;
        }
        if (kind == IN_ENC || knob) {
            if (l->place == PL_SHUFFLE + 1 && originals(l))
                return 1;
            u32 old = l->place;
            s32 w = (s32)l->place - 1 + step;
            l->place = (u8)((w < 0 ? 0 : w >= PLACES ? PLACES - 1 : w) + 1);
            if (old != l->place && l->place == PL_SHUFFLE + 1) {
                l->pin_armed = l->pin_count = 0;
                l->pins[0] = l->pins[1] = 0;
                l->source_sig = shuffle_sig(app, t, c, &smp);
                l->source_sample = sample;
                shuffle(l, app, t, c, sample);
            }
            return 1;
        }
        if (!place_key)
            return 0;
        if (val == IN_PRESS) {
            if (l->place == PL_SHUFFLE + 1) {
                if (!current_plan(l, app, t, c, sample, &smp))
                    return 1;
                if (id == BTN_BOT)
                    l->pin_armed = !shift;
                else if ((cfw_ram.view.slicer_keys & (1u << BTN_BOT)) ||
                         ((l->pin_count || l->pin_armed) && pads_down(l)))
                    cfw_toast("Release pads");
                /* A pinned, saturated plan already says "Need two free". A toast
                 * here would still cover the next valid draw after unpinning. */
                else if (!(l->blocked && l->pin_count) &&
                         ((id == BTN_TOP && !l->pin_count) || !steps_held(app))) {
                    if (id == BTN_TOP)
                        shuffle(l, app, t, c, sample);
                    else
                        apply_shuffle(l, app, t, c);
                }
            } else if (id == BTN_CLICK && !steps_held(app))
                place(l, app, t, c, sample);
        }
        return 1;
    }
    if (kind == IN_ENC || knob) {
        if (give_held(l, app, t, c, -1, d))
            return 1;
        if (!l->cut) {
            count(l, app, t, c, step);
        } else if (c[0] > 1) { /* the edited cut, finer the more it is zoomed; snapped */
            u32 j = edited(l, c), o = c[j], a = lo(c, j - 1), b = hi(c, j);
            s32 v = (s32)o + d * (s32)(cfw_pts_span(pt) / 128u + 1u);
            v = v <= (s32)a ? (s32)a + 1 : v >= (s32)b ? (s32)b - 1 : v;
            u32 q = have && v != (s32)o ? snap(&smp, (u32)v, o) : (u32)v; /* (at its edge: no snap, it went back) */
            move_cut(l, app, t, c, j, q > a && q < b ? q : (u32)v);
            pt->cursor = c[j];
            cfw_pts_keep_visible(pt);
        }
        return 1;
    }
    if (kind != IN_KEY || (id != BTN_TOP && id != BTN_BOT && (id != BTN_CLICK || (!l->cut && !shift))))
        return 0; /* (SLICES: the encoder click is stock's Menu) */
    if (val != IN_PRESS)
        return 1;
    if (id == BTN_CLICK) { /* Shift: the default (SLICES 16, CUT: the cut gone); CUT: a split */
        if (steps_held(app))
            return 1;
        if (!l->cut) {
            u16 reset[16];
            equal(reset, 16);
            u32 i = 0;
            while (i < 16 && reset[i] == c[i])
                i++;
            if (i == 16)
                return 1;
            cut_begin(l, app, t, c, CUT_SINGLE);
            cfw_copy(c, reset, sizeof reset);
            l->sel = l->sel < 16 ? l->sel : 15;
            cut_finish(l, app, t, c);
        } else if (shift)
            merge(l, app, t, c);
        else if (have)
            split(l, app, t, c, &smp);
    } else if (!shift) { /* SLICES / CUT */
#ifdef BEAT_SLICER
        if (id == BTN_TOP && !l->cut && have)
            beat_open(l, &smp, sample);
#endif
        l->cut = id == BTN_BOT;
    } else if (id == BTN_BOT && have) { /* PLACE: onto the trigs if there are some, else in time */
        l->eng = 0;
        l->place = (u8)((trigs(app, t, 0) ? PL_TRIGS : PL_TIME) + 1);
    }
    return 1;
}

/* what the view shows: at[s] per step (0 empty, 0xff a trig playing no slice, k + 1 slice k: its trig's, PLACE: the
 * plan's) and the pads (l->lv: the slices, the selected white; PLACE: the plan's steps, the trigs it takes away dim).
 * Returns the slices placed (PLACE: that land) */
static u32 view(struct slicer *l, void *app, u32 t, const u16 *c, u8 *at)
{
    u8 steps[NUM_STEPS];
    u32 len = track_len(app, t), placed = 0;
    int mixing = l->place == PL_SHUFFLE + 1;
    int original = mixing && originals(l);
    u32 m = l->place && !mixing ? plan(app, t, c, l->place - 1u, steps) : 0;
    cfw_zero(l->lv, sizeof l->lv);
    cfw_zero(at, NUM_STEPS);
    for (u32 s = 0; s < len; s++) {
        s32 k = slice_of(c, step(app, t, s));
        at[s] = (u8)(k >= 0 && !l->place ? k + 1 : k == -2 ? 0 : 0xff);
        if (mixing) {
            if (l->shuffle[s] && l->shuffle[s] <= c[0]) {
                at[s] = original ? (u8)(k + 1) : l->shuffle[s];
                l->lv[s] = 2 - pinned(l, l->shuffle[s] - 1u);
                m++;
            } else if (at[s])
                l->lv[s] = 3; /* excluded, preserved */
        } else
            l->lv[s] = l->place && at[s];
        placed += k >= 0;
    }
    for (u32 k = 0; !mixing && k < m; k++)
        at[steps[k]] = (u8)(k % c[0] + 1), l->lv[steps[k]] = 2;
    for (u32 k = 0; k < c[0] && !l->place; k++)
        l->lv[k] = k == l->sel ? 3 : 2;
    return l->place ? m : placed;
}

/* the slice track t's voice plays (the one its region starts in: by the start, not the position, a voice ending at its
 * slice's end is at the next one's start), held between two trigs while the sequencer runs (hardware 2026-12-14: lit
 * only while a voice sounded, it blinked off every step). l->play = it + 1; -1 none */
static s32 sounding(struct slicer *l, void *app, u32 t, const u16 *c, const struct sample *smp)
{
    u32 from, pos;
    s32 k = (s32)l->play - 1;
    if (cfw_track_voice(t, smp, &from, &pos))
        for (k = 0; k + 1 < (s32)c[0] && c[k + 1] <= from; k++)
            ;
    else if (k >= (s32)c[0] || !cfw_seq_playing(app))
        k = -1;
    l->play = (u8)(k + 1);
    return k;
}

/* every tick while a Slice track's view is up (pages.c): the pads follow it (the slice playing white: the pads'
 * playhead, user 2026-12-14). Returns the picture's key. */
u32 cfw_slicer_key(void *app, u32 t)
{
    struct slicer *l = state(1);
    struct cfw_pts *pt = cfw_pts();
    u16 *c = list(app, t);
    u8 at[NUM_STEPS];
    if (!l || !pt || !c)
        return 0;
#ifdef BEAT_SLICER
    if (cfw_ram.view.pool_busy) {
        /* Visible even on a busy entry. Forget the last visit's LEDs,
         * and pair any pad releases until the real page-exit tick. */
        if (!l->up) {
            cfw_zero(l->lv, sizeof l->lv);
            l->pads_key = 0;
        }
        l->up = 2;
        beat_cancel(l);
        return 0;
    }
#endif
#ifndef BEAT_SLICER
    follow(l, pt, t, c);
#endif
    struct sample smp;
    s16 sample;
    int have = track_sample(app, t, &smp, &sample);
#ifdef BEAT_SLICER
    c = beat_list(l, t, c, have ? &smp : 0, sample, 1);
    follow(l, pt, t, c);
#endif
    u32 m = view(l, app, t, c, at), k = ui_fnv(FNV_BASIS ^ ui_track_pal(t), l->lv, sizeof l->lv), up = l->up;
    l->up = 2;
    if (l->place || !have || EMPTY_PREVIEW(c[0]))
        l->play = 0;
    else
        sounding(l, app, t, c, &smp);
    if (!up || (k ^ l->play) != l->pads_key) { /* (the playing slice: the pads only; the picture's is the layer's) */
        l->pads_key = k ^ l->play;
        cfw_refresh_pads(ctrl_of(app));
    }
#ifdef BEAT_SLICER
    struct beat_preview *bp = active_beat(l);
    if (bp)
        k ^= 0x80000000u | (u32)bp->level << 12 | (u32)bp->done << 20 |
             (u32)beat_ready(bp) << 24 | bp->cuts[0];
#endif
    if (l->place == PL_SHUFFLE + 1)
        k ^= (u32)originals(l) << 28;
    s32 hk = held_slice(app, t, c);
    k = ui_fnv(k ^ (u32)l->cut << 8 ^ (u32)l->place << 12 ^ (u32)cfw_ram.view.shift << 16 ^ (u32)l->eng << 20 ^
                   (u32)(u16)sample << 24 ^ (u32)hk * 0x9e3779b1u ^ m * 0x85ebca77u, at, NUM_STEPS);
    return ui_fnv(k ^ (u32)pt->view0 * 257u ^ (u32)pt->zoom << 22 ^ (u32)have << 31, c, 2u * c[0]);
}

/* every tick (hooks.c): when the view goes the pads go back to stock (and PLACE closes) */
void cfw_slicer_tick(void *app)
{
    struct slicer *l = state(0);
    if (!l || !l->up || --l->up)
        return;
    cfw_stop_auditions(0);
#ifdef BEAT_SLICER
    beat_cancel(l);
#endif
    l->editing = l->undo.live = 0;
    l->place = l->play = 0; /* (ENGINE stays latched across the switch to One Shot: a key, Back or a page change lets go) */
    cfw_zero(l->down, sizeof l->down); /* (a slice pad still down when the view went: no longer ours) */
    cfw_refresh_pads(ctrl_of(app));
}

/* the LED of main pad idx (row * LED_COLS + col) while the view is up, 0 = not ours (hooks.c) */
const u8 *cfw_slicer_rgb(u32 idx)
{
    struct slicer *l = state(0);
    u32 row = idx / LED_COLS, col = idx % LED_COLS, k = row * PAD_COLS + col;
    if (!l || !l->up || row >= PAD_ROWS || col >= PAD_COLS)
        return 0;
    u32 lv = k + 1u == l->play ? 3 : k < NUM_STEPS ? l->lv[k] : 0, rgb = lv == 3 ? 0xffffffu : ui_track_color(l->track & 7);
    for (u32 i = 0; i < 3; i++) {
        u32 v = rgb >> (16 - 8 * i) & 0xff;
        l->rgb[i] = (u8)(lv >= 2 ? v : lv ? v / 8 : 0);
    }
    return l->rgb;
}

/* ---- the picture (pages.c draws it inside the knob page's panel): the track-colour waveform in the black inset with
 * the cuts and their numbers (the selected slice lit, the edited cut amber), the steps as tiles (a trig playing a
 * slice: its number; PLACE: the plan), the boxes SLICES / CUT / ENGINE / PLACE ---- */
#define IX0 (UI_LKEY_W + 4) /* inset (ui.h: the Start / End frame, One Shot's too) */
#define IX1 316
#define IY0 SE_IY0
#define IY1 SE_IY1
#define NWX0 SE_WX0 /* waveform */
#define NWX1 SE_WX1
#define NWY0 SE_WY0
#define NWY1 SE_WY1
#define SY0 SE_SY0 /* the step tiles */
#define SY1 SE_SY1

static int wx(u32 a, u32 v0, u32 sp) { return NWX0 + (int)((a - v0) * (u32)(NWX1 - NWX0) / sp); }
static int tile_x(u32 s, u32 len) { return IX0 + (int)(s * (u32)(IX1 - IX0) / len); } /* step s's tile: its left edge */
_Static_assert((IX1 - IX0) / NUM_STEPS >= 4 && SY1 - SY0 >= 6, "a tile 2 px wide at least: its corner r >= 1");

/* the frame's slice numbers (pages.c's One Shot view too) under the waveform, x[k] < 0 out of view: every st-th, st a
 * power of 2 so ~17 px apart (64: 1 5 9 ...), inside the frame, none covering the one before; slice sel's in acc */
void cfw_se_numbers(const s16 *x, u32 n, u32 sel, u32 acc)
{
    char b[4];
    int st = 1, nv = 0, lastr = -99;
    for (u32 k = 0; k < n; k++)
        nv += x[k] >= 0;
    while (st * (NWX1 - NWX0) < 17 * nv)
        st *= 2;
    for (u32 k = 0; k < n; k += (u32)st)
        if (x[k] >= 0) {
            ui_put_u(b, k + 1);
            int w = ui_text_w(UI_S, b), tx = IX1 - 2 - w; /* (a mark at the right edge: its number inside the frame) */
            if ((tx = x[k] + 2 < tx ? x[k] + 2 : tx) >= lastr + 2)
                ui_text(tx, IY1 - 13, UI_S, k == sel ? acc : UI_SUB, 0, b), lastr = tx + w;
        }
}

/* the frame's steps strip (pages.c's One Shot view too): one primitive, ui_rect's corners (a tile alone takes 6 words:
 * a 64-step track left the boxes past the display-list budget, 2026-12-14); at[s] 0 empty, 0xff a trig playing no
 * slice, else a trig (num: its slice at[s] on it where it fits) */
void cfw_se_steps(const u8 *at, u32 len, u32 acc, int num)
{
    char b[4];
    u32 lw = 0;
    dl(DL_BEGIN(PRIM_RECTS));
    for (u32 s = 0; s < len; s++) {
        int x0 = tile_x(s, len), x1 = tile_x(s + 1, len) - 2, r = x1 - x0 < 6 ? (x1 - x0) / 2 : 3;
        if ((u32)r != lw)
            dl(DL_LINE_WIDTH((u32)r * SUB)), lw = (u32)r;
        dl(DL_COLOR_RGB(at[s] == 0xff ? UI_SUB : at[s] ? acc : s % 4 == 0 ? UI_GRID : UI_CELL));
        dl(DL_VERTEX2F((x0 + r) * SUB, (SY0 + r) * SUB));
        dl(DL_VERTEX2F((x1 - r) * SUB, (SY1 - r) * SUB));
    }
    dl(DL_END);
    for (u32 s = 0; num && s < len; s++) {
        int x0 = tile_x(s, len), x1 = tile_x(s + 1, len) - 2;
        if (at[s] && at[s] != 0xff && x1 - x0 >= 14) {
            ui_put_u(b, at[s]);
            ui_text((x0 + x1) / 2, SY0 + 3, UI_S, UI_BG, OPT_CENTERX, b);
        }
    }
}

void cfw_slicer_draw(void *app, u32 t)
{
    struct slicer *l = state(1);
    struct cfw_pts *pt = cfw_pts();
    u16 *c = list(app, t);
    char b[3][24];
    u32 acc = ui_track_color(t), shift = cfw_ram.view.shift & 1;
    ui_rect(UI_PAGE, 0, UI_TOP_H, 320, UI_KEYS_Y, 0);
    if (!l || !pt || !c)
        return;
#ifdef BEAT_SLICER
    if (cfw_ram.view.pool_busy) {
        beat_cancel(l);
        return;
    }
#endif
#ifndef BEAT_SLICER
    follow(l, pt, t, c);
#endif
    struct sample smp;
    s16 sample;
    int have = track_sample(app, t, &smp, &sample);
#ifdef BEAT_SLICER
    c = beat_list(l, t, c, have ? &smp : 0, sample, 0);
    follow(l, pt, t, c);
    struct beat_preview *bp = active_beat(l);
    if (bp) {
        int ready = beat_ready(bp);
        ui_leftkeys(ready ? "APPLY" : 0, "CANCEL", ready ? 0u : 1u, acc);
    } else
#endif
    if (l->place)
        ui_leftkeys(l->place == PL_SHUFFLE + 1 ? "REROLL" : 0, "PLACE", 1, acc);
    else if (shift || l->eng) /* the Shift layer: ENGINE (latched: lit) / PLACE */
        ui_leftkeys("ENGINE", "PLACE", l->eng ? 0u : 2u, acc);
    else
        ui_leftkeys("SLICES", "CUT", l->cut, acc);
    ui_rect(UI_BG, IX0, IY0, IX1, IY1, 6);
    if (!have) {
        ui_text((IX0 + IX1) / 2, 60, UI_M, UI_TEXT, OPT_CENTERX, "No sample on this track");
        ui_text((IX0 + IX1) / 2, 86, UI_S, UI_SUB, OPT_CENTERX, "Place a trig to give it one");
        return;
    }
    u32 n = c[0], v0 = pt->view0, sp = cfw_pts_span(pt), e = edited(l, c);
    if (!EMPTY_PREVIEW(n)) { /* the selected slice behind the waveform */
        u32 a = lo(c, l->sel), z = hi(c, l->sel);
        a = a < v0 ? v0 : a;
        z = z > v0 + sp ? v0 + sp : z;
        if (a < z)
            ui_rect(UI_CELL, wx(a, v0, sp), NWY0 - 2, wx(z, v0, sp), NWY1 + 2, 0);
    }
    cfw_home_wave_cols(&smp, v0, sp, NWX0, NWY0, NWX1, NWY1, NWX0, NWX1, acc, acc);
    s16 x[MOD_SLICES]; /* the slices' starts in view (the first is no cut): the cuts, the edited one amber; the numbers */
    for (u32 k = 0; k < n; k++)
        x[k] = (s16)(lo(c, k) >= v0 && lo(c, k) < v0 + sp ? wx(lo(c, k), v0, sp) : -1);
#ifdef BEAT_SLICER
    if (n > 1)
#endif
        ui_vlines(x + 1, n - 1, UI_TEXT, 12, NWY0 - 2, NWY1 + 2, l->cut && !l->place ? e - 1u : ~0u, UI_AMBER);
    cfw_se_numbers(x, n, l->sel, acc);
    ui_fit(b[0], sizeof b[0], smp.name, UI_S, 150);
    ui_text(IX0 + 6, IY0 + 1, UI_S, UI_TEXT, 0, b[0]);
#ifdef BEAT_SLICER
    if (!pt->zoom && !l->eng && !l->place && !l->cut && !shift && beat_space(l))
        ui_text(IX1 - 6, IY0 + 1, UI_S, acc, OPT_RIGHTX, BEATING(l) ? "BEAT PREVIEW" : "Tap SLICES for Beat");
#endif
    if (pt->zoom) { /* where the view is: a thin bar top right */
        int mx0 = IX1 - 90, mx1 = IX1 - 6, my = IY0 + 7;
        ui_rect(UI_GRID, mx0, my, mx1, my + 3, 1);
        ui_rect(UI_SUB, mx0 + (int)(v0 * (u32)(mx1 - mx0) / 32768u), my,
                mx0 + (int)((v0 + sp) * (u32)(mx1 - mx0) / 32768u) + 1, my + 3, 1);
    }
    /* (the playheads: cfw_slicer_heads, on the playhead layer) the track's steps (view()), the boxes: SLICES (held
     * trigs: TRIG, their slice), CUT (where the edited cut is), ENGINE, PLACE (the slices placed; open: two wide boxes,
     * the way and how many land: user, 2026-12-06) */
    u8 at[NUM_STEPS];
    u32 m = view(l, app, t, c, at);
    cfw_se_steps(at, track_len(app, t), acc, 1);
#ifdef BEAT_SLICER
    if (bp) {
        if (bp->done == 2) {
            const char *labels[] = {"SAMPLE TOO LONG FOR BEAT"}, *values[] = {"Use a shorter sample"};
            cfw_v3_boxes(labels, values, 0, -1, acc, 1);
            return;
        }
        ui_put_u(b[0], bp->level);
        ui_put_u(b[1], bp->cuts[0]);
        const char *labels[] = {"SENSITIVITY", "SLICES"}, *units[] = {"/ 16", 0};
        const char *values[] = {b[0], !bp->done ? "Scanning" : bp->cuts[0] ? b[1] : "No hits"};
        cfw_v3_boxes(labels, values, units, V3_EDIT, acc, 2);
        return;
    }
#endif
    s32 hk = held_slice(app, t, c);
    ui_put_u(b[0], hk >= 0 ? (u32)hk + 1u : n);
    const char *cu = cfw_se_dur(b[1], n > 1 ? c[e] : 0, &smp); /* (raw ms: "10000" cut to "100." in the box) */
    ui_put_u(cfw_put_str(cfw_put_uint(b[2], m), l->place ? " of " : "/"), n); /* ("16 / 16": a font size smaller in a quarter box) */
    if (l->place) { /* (four boxes are too narrow for the way's name) */
        const char *pl[2] = {"PLACE", "LANDING"}, *pv[2] = {way_name[l->place - 1u], b[2]};
        if (l->place == PL_SHUFFLE + 1) {
            pl[1] = "TRIGS";
            if (originals(l))
                pv[0] = "Original";
            else if (l->pin_count && l->blocked)
                pv[0] = "Need two free";
            char *end = ui_put_u(b[2], m);
            if (l->pin_count)
                ui_put_u(ui_put_s(end, "  Pins "), l->pin_count);
            if (!m)
                pv[1] = "Need two slices";
        }
        cfw_v3_boxes(pl, pv, 0, 0 | V3_EDIT, acc, 2);
        return;
    }
    const char *lab[4] = {hk >= -2 ? "TRIG" : "SLICES", "CUT", "ENGINE", "PLACE"},
               *val[4] = {hk < 0 && hk >= -2 ? "-" : b[0], b[1], "Slice", b[2]};
    const char *unit[4] = {0, cu, 0, 0};
    cfw_v3_boxes(lab, val, unit, shift || l->eng ? (l->eng ? 2 : 0x7f) : (s32)l->cut, acc, 4);
}

/* the playheads, on pages.c's playhead layer (over the kept picture, in step with the display: hardware 2026-12-12,
 * redrawn whole they moved unevenly): for the layer's tick the slice playing + 1 (high half) and the track's sample's
 * first head + 1 (0 = none); draw: that slice lit and the heads */
u32 cfw_slicer_heads(void *app, u32 t, int draw)
{
    struct slicer *l = state(0);
    if (cfw_ram.view.pool_busy) {
#ifdef BEAT_SLICER
        if (l)
            beat_cancel(l);
#endif
        return 0; /* the channel vector may already be moving */
    }
    struct cfw_pts *pt = cfw_pts();
    u16 *c = list(app, t);
    struct sample smp;
    s16 sample;
    u32 pos[1];
    if (!pt || !c || !track_sample(app, t, &smp, &sample))
        return 0;
    if (l)
        c = beat_list(l, t, c, &smp, sample, 0);
    u32 p = l && l->play <= c[0] ? l->play : 0; /* (sounding(), the last tick: a track switch can be a tick ahead) */
    if (draw && p) /* the slice playing lit (as the Start / End page's) */
        cfw_draw_lit(lo(c, p - 1), hi(c, p - 1), NWX0, NWX1 - NWX0, NWY0, NWY1, pt->view0, cfw_pts_span(pt));
    if (draw)
        cfw_draw_heads(&smp, NWX0, NWX1 - NWX0, NWY0, NWY1, pt->view0, cfw_pts_span(pt));
    return p << 16 | (cfw_voice_heads(&smp, pos, 1) > 0 ? pos[0] + 1 : 0);
}
