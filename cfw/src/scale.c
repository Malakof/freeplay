/* Scale per track (user, 2026-12-01). Each track follows the project's scale (Menu > Scales) or has its own (the Note
 * page: Shift + ROOT / SCALE, "Project" first; mod_save tsc / trt). With Scale Filter on (project PROJ_SCALE_FILTER) a track's notes
 * snap to its scale where stock enters them, and are forced into it as they play:
 *   - entry: stock's calls of its scale helpers (in scale, top note, the Chord display's check) pass a copy of the project's
 *     {type, root}; hooks.c's stubs put the current track's scale there first (cfw_scale_cur);
 *   - stock's Note filter (a step's vtable slot: with Scale Filter on a synth / MIDI trig's Note snapped to the scale,
 *     on entry and through the play-time getter) is redone here (cfw_scale_filter): the scale of the step's own track;
 *   - playback: the sequencer's two reads of a trig's Note (sample tracks; synth / MIDI tracks) go through
 *     cfw_scale_play: up to the next note in the scale, the scale's top note at most (stock's entry rule). Chords and
 *     repeats are built on that note by stock afterwards.
 * The Play's tracks are found from the playing buffer (track t's context at BUF_CTX + t x BUF_TRACK_STRIDE). */
#include "slice.h"
#include "ui.h"

extern char fw_app_obj[];
extern int fw_sc_in(const u32 *sc, u32 note); /* stock: the note is in the scale */
extern int fw_sc_top(const u32 *sc);          /* stock: the scale's top note */

static void *project(void) { return PTR(fw_app_obj + APP_PATMGR, PM_PROJECT); }

int cfw_scale_filter_on(void)
{
    void *pr = project();
    return !cfw_ptr_ok(pr) || U8(pr, PROJ_SCALE_FILTER);
}

/* track t's scale {type, root}; t >= NUM_TRACKS: the project's */
void cfw_scale_of(u32 t, u32 *sc)
{
    void *pr = project();
    const struct mod_save *ms = cfw_mod_save_data();
    int ok = cfw_ptr_ok(pr);
    sc[0] = ok ? U32(pr, PROJ_SCALE) : 0;
    sc[1] = ok ? U32(pr, PROJ_ROOT) : 0;
    if (ms && t < NUM_TRACKS) {
        if (ms->tsc[t] && ms->tsc[t] <= SCALES)
            sc[0] = ms->tsc[t] - 1u;
        if (ms->trt[t] && ms->trt[t] <= 12)
            sc[1] = ms->trt[t] - 1u;
    }
}

void cfw_scale_cur(u32 *sc) { cfw_scale_of(cfw_pages_track_now(), sc); }

/* the playing buffer, 0 if none (Scale Filter off: 0 too, nothing to do) */
static const char *playing(void)
{
    void *pr = project(), *seq = PTR(fw_app_obj, APP_SEQ_PTR);
    if (!cfw_ptr_ok(pr) || !U8(pr, PROJ_SCALE_FILTER) || !cfw_ptr_ok(seq) || !cfw_ptr_ok(*(void **)seq))
        return 0;
    return VFN(seq, SEQ_VT_PLAY_BUF, const char *)(seq);
}

/* v snapped to track t's scale (t >= NUM_TRACKS: the project's), stock's rule: the top note at most, else up to the next
 * note in the scale */
static u32 snap(u32 t, u32 v)
{
    u32 sc[2];
    cfw_scale_of(t, sc);
    s32 x = (s32)v, top = fw_sc_top(sc);
    if (top < x)
        return (u32)(s32)(s16)top;
    for (u32 n = 0; n < 128 && !fw_sc_in(sc, (u32)x & 0xff); n++)
        x = (s16)(x + 1);
    return (u32)x;
}

/* track t's Note v as the sequencer plays it (Scale Filter on: snapped to t's scale; a live Note turn, mod.c) */
u32 cfw_scale_track(u32 t, u32 v)
{
    return playing() ? snap(t, v) : v;
}

u32 cfw_scale_play(const char *trk, u32 v)
{
    const char *buf = playing();
    if (!buf)
        return v;
    u32 off = (u32)(trk - buf - BUF_CTX);
    return snap(off % BUF_TRACK_STRIDE ? NUM_TRACKS : off / BUF_TRACK_STRIDE, v); /* (another buffer's: the project's) */
}

u32 cfw_scale_filter(void *st, u32 i, u32 v)
{
    const char *buf = playing();
    if (i != SP_NOTE || !buf || !(VFN(st, STEP_VT_SNAPS, u32)(st) & 0xff))
        return v;
    u32 off = (u32)((const char *)st - buf), t = off / BUF_TRACK_STRIDE; /* a step of the playing buffer: its track */
    return snap(t < NUM_TRACKS ? t : cfw_pages_track(), v);
}
