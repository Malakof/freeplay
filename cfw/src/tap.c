/* Tap Tempo (Backstage "Implement Tap Tempo"), every board:
 *   on the Tempo / Track Swing knob page: Shift + the top key left of the screen, in time.
 * Two or more taps: the project tempo follows them (30..300 BPM) and a toast shows it. A pause of more than 2 s
 * starts a new series. The interval is smoothed (each new tap counts a quarter), so a few taps
 * settle it and a changed pulse is followed within a few taps.
 *
 * The project's tempo is a float at project + PROJ_TEMPO (project = pattern manager[0]); the remote
 * API's "SetParameter project tempo" writes only that field and the engine follows it. */
#include "slice.h"

#define TAP_GAP_MS 2000 /* a longer pause starts a new series (so the slowest: 30 BPM) */
#define TAP_MIN_MS 200 /* 300 BPM */

/* one tap */
static void tap(void *app)
{
    struct cfw_tap *tp = &cfw_ram.tap;
    void *ctrl = (char *)app + APP_CTRL;
    u32 now = fw_millis, iv = now - tp->last;
    tp->last = now;
    if (tp->taps == 0 || iv > TAP_GAP_MS) { /* first tap of a series */
        tp->taps = 1;
        cfw_toast("Tap again in time");
        return;
    }
    if (iv < TAP_MIN_MS)
        iv = TAP_MIN_MS;
    tp->ema = tp->taps == 1 ? iv : (tp->ema * 3 + iv + 2) / 4;
    tp->taps += tp->taps < 255; /* >= 2: the interval is known; the count lights the Tempo page's dots */
    u32 bpm10 = (600000u + tp->ema / 2) / tp->ema; /* tenths of a BPM (the interval at most TAP_GAP_MS: 30 BPM) */
    void *project = PTR((char *)app + APP_PATMGR, PM_PROJECT);
    if (!project)
        return;
    float bpm = (float)bpm10 / 10.0f;
    AT(project, PROJ_TEMPO, float) = bpm;
    /* and the running sequencer: the playing pattern buffer's tempo setter (vt+8, as the stock
     * pattern switch FUN_600db228 does), so the new tempo is heard at once, not after Stop / Play */
    void *seq = PTR(app, APP_SEQ_PTR);
    if (cfw_ptr_ok(seq) && cfw_ptr_ok(*(void **)seq)) {
        void *buf = VFN(seq, SEQ_VT_PLAY_BUF, void *)(seq);
        if (cfw_ptr_ok(buf) && cfw_ptr_ok(*(void **)buf)) {
            cfw_edit_lock();
            VFN(buf, BUF_VT_SET_TEMPO, void, float)(buf, bpm);
            cfw_edit_unlock();
        }
    }
    CFW_DIRTY(ctrl, A);
    char msg[24], *p = cfw_put_str(msg, "Tempo ");
    p = cfw_put_uint(p, bpm10 / 10);
    *p++ = '.';
    *p++ = (char)('0' + bpm10 % 10);
    *cfw_put_str(p, " BPM") = 0;
    cfw_toast(msg);
}

/* input hook (hooks.c): Shift + top-left key on the Tempo page taps; 1 = swallowed */
int cfw_tap_key(void *app, u32 id, u32 val)
{
    const char *t;
    if (id != BTN_TOP || !cfw_ram.view.shift || !(t = cfw_page_title(app)) || !cfw_str_is(t, "Tempo"))
        return 0;
    if (val == IN_PRESS)
        tap(app);
    return 1;
}
