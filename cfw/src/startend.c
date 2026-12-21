/* Sample Start / End editor: the "Sample Start / Sample End" knob page as a waveform (Backstage / Reddit request).
 *
 * It is one page of the knob-page panel (pages.c PG_SE), with no panel of its own.
 *
 * What it edits (user-approved design, 2026-11-20): the held trigs; else the home track (selected, else last
 * selected). A track whose trigs play several Start / End pairs of the sample is sliced: one slice is edited at a
 * time and the trigs playing the others are left alone.
 * Controls while the view is open (one meaning each, nothing locks):
 *   encoder                               scrub the cursor freely (white line); sliced: pick the slice
 *   top / bottom key left of the screen   Start / End = the cursor (and that point lit); sliced: pick Start / End
 *   knob 7                                move the lit point
 *   Shift + encoder                       zoom (x1 .. x128) around the cursor
 * The encoder never changes Start / End by itself: the keys confirm (user, 2026-11-21).
 * Shift + top key latches ENGINE: the encoder (or knob 7) then switches One Shot / Slice until a key or Back lets go
 * (slicer.c cfw_slicer_engine).
 * Edits are one undo entry per gesture ("Start/End"), project marked changed. The picture is pages.c se_v3 (the v3
 * look, 2026-11-21); the playheads are drawn here (cfw_se_heads). */
#include "slice.h"
#include "dlw.h"
#include "ui.h"



/* the step's sample (pool index), Start and End (0..32767; not set = the whole sample) */
static void values(void *obj, void *trk, s16 *smp, s16 *a, s16 *b)
{
    *smp = -1;
    *a = 0;
    *b = SP_POS_MAX;
    if (!cfw_step_ok(obj))
        return;
    /* a trig plays its track's sample / Start / End unless it sets its own (then getParam says no): the track's */
    if (!cfw_param(obj, SP_SAMPLE, smp))
        cfw_param(trk, SP_SAMPLE, smp);
    if (!cfw_param(obj, SP_START, a))
        cfw_param(trk, SP_START, a);
    if ((!cfw_param(obj, SP_END, b) && !cfw_param(trk, SP_END, b)) || *b == 0)
        *b = SP_POS_MAX;
}

/* what the page shows, kept between updates for the render: in the knob pages' heap block (pages.c) */
#define se (*S) /* each function: S = cfw_pages_se(), once (a call per use cost ~1 KB) */

/* the trigs of track t, in step order (at most max) */
static int track_trigs(void *app, u32 t, void **out, int max)
{
    u32 len;
    void *trk = cfw_app_track(app, (int)t, &len);
    int n = 0;
    for (u32 i = 0; i < len && i < NUM_STEPS && n < max; i++) {
        void *st = VFN(trk, TRACK_VT_STEP, void *, int)(trk, (int)i);
        if (cfw_step_on(st))
            out[n++] = st;
    }
    return n;
}

/* the track's slices of sample si: each different Start / End pair of its trigs, by Start */
static u32 find_slices(void **list, int n, void *trk)
{
    struct se_state *const S = cfw_pages_se();
    u32 k = 0;
    for (int i = 0; i < n; i++) {
        s16 smp, a, b;
        values(list[i], trk, &smp, &a, &b);
        if (smp != se.si)
            continue;
        u32 j = 0;
        while (j < k && (se.sl_at[j] != (u16)a || se.sl_end[j] != (u16)b))
            j++;
        if (j < k || k == SE_SLICES)
            continue;
        j = k++; /* insert by Start */
        while (j > 0 && se.sl_at[j - 1] > (u16)a) {
            se.sl_at[j] = se.sl_at[j - 1];
            se.sl_end[j] = se.sl_end[j - 1];
            j--;
        }
        se.sl_at[j] = (u16)a;
        se.sl_end[j] = (u16)b;
    }
    return k;
}

/* Move the chosen point (Start or End) of the edited part by d: the held trigs, else every trig of the track playing
 * that part (the chosen slice when the track is sliced, so the other slices stay). One undo entry per gesture. */
static void move_point(void *app, void **list, int n, void *trk, s32 d)
{
    struct se_state *const S = cfw_pages_se();
    s32 old = se.which ? se.b : se.a, v = old + d;
    v = v < se.which ? se.which : v > SP_POS_MAX ? SP_POS_MAX : v; /* (End 0 reads as "not set": End stops at 1) */
    if (v == old)
        return;
    u32 now = fw_millis;
    if (now - se.edit_ms > GESTURE_MS)
        cfw_edit_begin((char *)app + APP_CTRL, "Start/End");
    se.edit_ms = now;
    cfw_edit_lock();
    for (int i = 0; i < n; i++) {
        s16 smp, a, b;
        values(list[i], trk, &smp, &a, &b);
        if (!se.held && (smp != se.si || a != se.a || b != se.b))
            continue; /* another slice (or sample) of the track */
        if (cfw_step_ok(list[i]))
            VFN(list[i], STEP_VT_SET_PARAM, void, int, int)(list[i], se.which ? SP_END : SP_START, (int)v);
    }
    cfw_edit_unlock();
    if (se.which)
        se.b = (s16)v;
    else
        se.a = (s16)v;
}

/* pages.c, every tick while the page is up: what to show, the moves to apply. Returns the picture's key (the playheads
 * are not in it: they have their own layer). entered = the page just came up. */
u32 cfw_se_update(void *app, int entered)
{
    struct se_state *const S = cfw_pages_se();
    struct cfw_pts *t = cfw_pts();
    if (!S)
        return 0;
    void *list[NUM_STEPS];
    u8 tt[NUM_STEPS];
    int n = cfw_held_steps(app, list, tt, NUM_STEPS);
    se.held = n > 0;
    if (se.held) {
        se.track = tt[0];
    } else {
        const u8 *hs = cfw_pages_home_state();
        se.track = hs ? (u8)cfw_home_track(hs) : 0;
        n = track_trigs(app, se.track, list, NUM_STEPS);
    }
    void *trk = cfw_app_track(app, (int)(se.track), 0);
    se.obj = n ? list[0] : 0;
    values(se.obj, trk, &se.si, &se.a, &se.b);
    void *pool = cfw_app_pool(app);
    se.have = t && se.obj && se.si >= 0 && pool && cfw_pool_sample(pool, (u32)se.si, &se.smp);
    se.why = se.have ? 0 : se.obj ? 2 : 1;
    u32 k = se.have && !se.held ? find_slices(list, n, trk) : 0;
    se.nsl = k >= 2 ? (u8)k : 0;
    if (se.slice >= se.nsl)
        se.slice = se.nsl ? (u8)(se.nsl - 1) : 0;
    if (se.nsl) { /* the chosen slice is the edited part */
        se.a = (s16)se.sl_at[se.slice];
        se.b = (s16)se.sl_end[se.slice];
    }
    if (!t)
        return 0;
    if (se.have && se.set && !se.nsl) { /* a left key: that point = the cursor */
        se.which = (u8)(se.set - 1);
        s32 c = se.which && !t->cursor ? 1 : (s32)t->cursor; /* End 0 reads as "not set" (the whole sample) */
        se.pend = (s16)(c - (s32)(se.which ? (u16)se.b : (u16)se.a));
    }
    se.set = 0;
    if (se.have && se.pend) {
        move_point(app, list, n, trk, se.pend); /* (pend cleared below) */
        if (se.nsl) { /* the slice keeps its place in the list (its Start may pass another one's) */
            for (u32 j = 0, k = find_slices(list, n, trk); j < k; j++) /* (k: the list as it is now; the next pass
                                                                         * sets nsl from it) */
                if (se.sl_at[j] == (u16)se.a && se.sl_end[j] == (u16)se.b)
                    se.slice = (u8)j;
        }
    }
    se.pend = 0;
    if (!se.nsl) { /* the zoomed view follows the cursor; it starts on Start, unzoomed */
        if (entered) {
            t->zoom = 0;
            t->cursor = (u16)se.a;
        }
        cfw_pts_keep_visible(t);
    }
    u32 key = (u32)se.obj ^ (u32)t->zoom << 28 ^ t->view0 * 0x85ebca77u ^ (u32)t->cursor * 0x27d4eb2fu;
    key = ui_fnv(key, &se.si, (u32)(&se.slice + 1 - (const u8 *)&se.si)); /* si, a, b, have .. slice (in that order in se_state) */
    for (u32 i = 0; i < se.nsl; i++)
        key = (key ^ se.sl_at[i] ^ (u32)se.sl_end[i] << 16) * FNV_PRIME;
    key ^= (u32)cfw_mod_live(MT_START) * 0x9e3779b1u ^ (u32)cfw_mod_live(MT_END) * 0x85ebca77u;
    return key;
}

/* the sample whose voices the playhead layer follows (0 = none) */
const struct sample *cfw_se_sample(void)
{
    struct se_state *const S = cfw_pages_se();
    return S && se.have ? &se.smp : 0;
}

/* input while the page is up (pages.c), applied by the next update. 1 = swallowed.
 *   top / bottom key left of the screen   Start / End = the cursor (sliced: pick Start / End)
 *   knob 7                                 move it (128 a detent)
 *   encoder                                sliced: pick the slice; else the cursor (Shift: zoom) */
int cfw_startend_input(u32 kind, u32 id, u32 val)
{
    struct se_state *const S = cfw_pages_se();
    struct cfw_view *v = &cfw_ram.view;
    struct cfw_pts *t = cfw_pts();
    if (!t || !S)
        return 0;
    s32 d = (s32)val;
    u32 sh = v->shift & 1;
    if (kind == IN_KEY && (id == BTN_TOP || id == BTN_BOT)) {
        if (val == IN_PRESS) {
            se.which = (u8)(id == BTN_BOT);
            se.set = (u8)(se.which + 1);
        }
        return 1; /* press, release or hold of a key we own */
    }
    if (kind == IN_KNOB && id == SE_KNOB) {
        s32 p = se.pend + d * 128; /* (a fast knob: 27 x 128 an event; several before the update: no s16 wrap) */
        se.pend = (s16)(p < -32767 ? -32767 : p > 32767 ? 32767 : p);
        return 1;
    }
    if (kind == IN_ENC) {
        if (sh && !se.nsl) { /* Shift + encoder: zoom (x1 .. x128), around the cursor (its Shift release ours) */
            cfw_pts_zoom(t, d);
        } else if (se.nsl) {
            s32 k = (s32)se.slice + (d > 0 ? 1 : -1);
            se.slice = (u8)(k < 0 ? 0 : k >= (s32)se.nsl ? se.nsl - 1 : k);
        } else {
            cfw_pts_move(t, d, cfw_pts_span(t) / 256u + 1u); /* the cursor, finer the more it is zoomed */
        }
        return 1;
    }
    return 0;
}

/* which slice a position (0..32768) is in: the last slice start at or before it, -1 before the first */
static s32 slice_at(const u16 *starts, u32 n, u32 u)
{
    s32 k = -1;
    for (u32 i = 0; i < n; i++)
        if (u >= starts[i])
            k = (s32)i;
    return k;
}

/* the playhead layer (pages.c, every frame): the voices playing the shown sample now (cfw_draw_heads), over se_v3's
 * waveform (pages.c); sliced: the playing slice lit */
void cfw_se_heads(void)
{
    struct se_state *const S = cfw_pages_se();
    struct cfw_pts *t = cfw_pts();
    u32 pos[1];
    if (!S || !se.have || !t)
        return;
    const int x0 = SE_WX0, ww = SE_WX1 - SE_WX0;
    s32 k = se.nsl && cfw_voice_heads(&se.smp, pos, 1) ? slice_at(se.sl_at, se.nsl, pos[0]) : -1; /* (the newest voice) */
    if (k >= 0) {
        u32 s0 = se.sl_at[k], s1 = se.sl_end[k] > s0 ? se.sl_end[k] : (k + 1 < (s32)se.nsl ? se.sl_at[k + 1] : SP_POS_MAX);
        cfw_draw_lit(s0, s1, x0, ww, SE_WY0, SE_WY1, 0, 32768u);
    }
    cfw_draw_heads(&se.smp, x0, ww, SE_WY0 - 2, SE_WY1 + 4, se.nsl ? 0 : t->view0, se.nsl ? 32768u : cfw_pts_span(t));
    /* (top: under the name's backing, pages.c) */
}
