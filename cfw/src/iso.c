/* Isometric keyboard (user, 2026-12-01): a short View press on the step grid goes plain -> stock's small keyboard on the
 * 4 right columns -> the whole 16 x 8 grid as a keyboard like the Deluge's -> plain; a long press is stock's piano roll.
 * While the small keyboard or the isometric one is up, a View press is held back: a long hold gives stock its press (the
 * piano roll), a short one moves on. Entering the isometric keyboard hides stock's small keyboard (a View press for
 * stock), so the 4 side columns are mute / solo / variation / select again (hardware 2026-12-04). Always In Key: only
 * the track's scale (scale.c, its own or the project's; Chromatic: every note): right = its next note, up = ROW_STEP
 * scale steps (user: no Chromatic / row-step choices, Shift functions the screen doesn't show). The notes play through
 * stock's keyboard (FUN_600d2394: live play, Live Rec, sample / synth / MIDI tracks alike), shown or not.
 * LEDs (colors.c): the root in the track's colour, the scale's notes dim, others dark, a held pad white.
 * Encoder: a scale step; Shift + encoder: an octave; each with a toast (the lowest pad's note). Only on the home screen:
 * with a knob's page open it is the page's (pages.c). */
#include "jam.h"
#include "ui.h"

extern char fw_app_obj[];
extern void fw_kb_note(void *kb, s32 note, u32 vel, u32 on); /* stock keyboard: note on (vel, 1) / off (0, 0) */
extern int fw_sc_in(const u32 *sc, u32 note); /* stock: ((note - root) & 0xff) % 12 in the scale */
extern void fw_in_button(void *l, u32 a, u32 b, u32 c);
#define ISO_MAGIC 0x49534f32u /* "ISO2" */
#define SM_KB 0x14            /* the step mode: its keyboard (+4: shown on the right columns) */
#define ROW_STEP 3 /* a row up: 3 scale steps (C Major: a fourth; Chromatic: 3 semitones) */

struct iso {
    u32 magic;
    u8 on, view, inhibit, grouped; /* view: a View press held back (1), its long hold given to stock (2) */
    s32 base;      /* the lowest pad's note (In Key: a note of the scale) */
    u8 pending[8], count, down, track, route;
    u8 held[128];  /* each main pad's sounding note + 1, 0 none */
    u8 rgb[3], pad2;  /* the colour cfw_iso_rgb hands the LED hook (read at once) */
};

static struct iso *iso(int alloc)
{
    void **slot = cfw_pages_slot(PS_ISO, alloc);
    struct iso *s = slot ? *slot : 0;
    if (s && s->magic == ISO_MAGIC)
        return s;
    if (!alloc || !slot || !(s = cfw_state_make(slot, sizeof *s, ISO_MAGIC)))
        return 0;
    s->base = 36;
    return s;
}

static void *ctrl(void) { return fw_app_obj + APP_CTRL; }
static void *step_mode(void)
{
    void *sm = PTR(ctrl(), CTRL_STEP_MODE);
    return cfw_ptr_ok(sm) && PTR(ctrl(), CTRL_MODE) == sm ? sm : 0;
}
/* note n (0..127) in the scale: an octave up for stock's test (a note below the root would wrap at 256) */
static int in_sc(const u32 *sc, s32 n) { return fw_sc_in(sc, (u32)n + 12); }

/* pad (row 0 top .. 7, col 0..15) -> its note, -1 none */
static s32 note_of(const struct iso *s, u32 row, u32 col)
{
    u32 r = 7 - row, sc[2];
    cfw_scale_of(cfw_pages_track(), sc);
    s32 d = (s32)col + (s32)(r * ROW_STEP), n = s->base;
    for (s32 i = 0; n < 128; n++)
        if (in_sc(sc, n) && i++ == d)
            return n;
    return -1;
}

static void refresh(void)
{
    void *nm = step_mode();
    for (u32 k = 0; nm && k < PAD_ROWS * PAD_COLS; k++)
        VFN(nm, MODE_VT_PAD_REFRESH, void, int, int)(nm, (int)(k / PAD_COLS), (int)(k % PAD_COLS));
}

static void toast(const char *a, s32 n)
{
    char b[32], *p = cfw_put_str(b, a);
    if (n >= 0)
        cfw_note_name(p, n, 1); /* (a pad's note as its trig would hold it, every track: 60 = C4; a sample track's named
                                 * 12 higher was an octave off its Note page while it plays: probe 2026-12-12) */
    else
        *p = 0;
    cfw_toast(b);
}

/* Only defer releases that originate here, before stock queues the note.
 * The sequencer and incoming MIDI never enter this keyboard path. */
static int other_pad(struct iso *s, u32 k)
{
    if (s->grouped)
        for (u32 i = 0; i < sizeof s->held; i++)
            if (i != k && s->held[i] == s->held[k])
                return 1;
    return 0;
}

static void release_chord(struct iso *s)
{
    if (!s->count)
        return;
    void *sm = PTR(ctrl(), CTRL_STEP_MODE);
    if (cfw_ptr_ok(sm))
        while (s->count)
            fw_kb_note((char *)sm + SM_KB, s->pending[--s->count], 0, 0);
    s->count = 0;
    if (s->on)
        refresh();
}

static int latch_route(struct jam *j)
{
    void *sm = step_mode();
    return j && j->latch && sm && !U8(sm, MODE_LIVE_REC) && U8(sm, MODE_BANK) ?
           cfw_latch_route() : -1;
}

/* Foreground only. Output bypasses the keyboard observer and permanent
 * effects. Phase 1 waits up to 24 ms for the queued physical Off. */
void cfw_key_cancel(struct jam *j)
{
    if (j->key_phase == 3)
        cfw_jam_send(j->key_ch, 5, j->key_note, 0);
    j->key_phase = 0;
}

static int key_context(struct jam *j, struct iso *s, void *sm)
{
    return j && j->key_reply && !j->key_abort && !j->drop_latch && !j->latch &&
           s && s->on && !s->down && !s->count && sm && U8(sm, MODE_BANK) &&
           !U8(sm, MODE_LIVE_REC) && s->track == cfw_pages_track() && s->track >= 8 &&
           s->track < NUM_TRACKS && !(cfw_ram.view.shift & 1) && !cfw_seq_playing(fw_app_obj);
}

void cfw_iso_watch(struct jam *j)
{
    struct iso *s = iso(0);
    int reset = j->drop_latch;
    if (j->key_phase) {
        u32 elapsed = fw_millis - j->key_time;
        if (reset || !key_context(j, s, step_mode()) || elapsed >= 375 || (j->key_phase == 1 && elapsed >= 24))
            cfw_key_cancel(j);
        else if (j->key_phase == 2 && elapsed >= 250) {
            j->key_phase = 3;
            cfw_jam_send(j->key_ch, 4, j->key_note, 76);
        }
    }
    if (reset)
        j->drop_latch = 0;
    if (s && (s->count || (s->down && !s->inhibit)) && (reset || !s->on || s->track != cfw_pages_track() || latch_route(j) != s->route)) {
        s->inhibit = 1;
        release_chord(s);
    }
}

/* every held pad's note off, through the step mode's keyboard whether the step grid is up or not */
static void all_off(struct iso *s)
{
    release_chord(s);
    s->down = 0;
    void *sm = PTR(ctrl(), CTRL_STEP_MODE);
    for (u32 i = 0; i < 128; i++)
        if (s->held[i]) {
            if (cfw_ptr_ok(sm) && !other_pad(s, i))
                fw_kb_note((char *)sm + SM_KB, s->held[i] - 1, 0, 0);
            s->held[i] = 0;
        }
}

/* the LED of main pad idx (row * LED_COLS + col), 0 not ours (colors.c): the root in the track's colour, the scale's
 * notes the same dimmed, others near black, a held pad white */
const u8 *cfw_iso_rgb(u32 idx)
{
    struct iso *s = iso(0);
    u32 row = idx / LED_COLS, col = idx % LED_COLS, sc[2], k = 0;
    if (!s || !s->on || row >= PAD_ROWS || col >= PAD_COLS || !step_mode())
        return 0;
    s32 n = s->held[row * PAD_COLS + col] ? -2 : note_of(s, row, col);
    for (u32 i = 0; i < s->count; i++)
        if (n == s->pending[i]) {
            s->rgb[0] = s->rgb[1] = s->rgb[2] = 0x60;
            return s->rgb;
        }
    cfw_scale_of(cfw_pages_track(), sc);
    if (n >= 0 && n < 128)
        k = (u32)(n + 12 - (s32)sc[1]) % 12 == 0 ? 1 : in_sc(sc, n) ? 2 : 0;
    u32 c = n == -2 ? 0xffffff : ui_track_color(cfw_pages_track() & 7);
    for (u32 i = 0; i < 3; i++) {
        u32 v = c >> (16 - 8 * i) & 0xff;
        s->rgb[i] = (u8)(n == -2 || k == 1 ? v : k == 2 ? v / 8 : 3);
    }
    return s->rgb;
}

int cfw_iso_on(void) /* (the self test's clean-up) */
{
    struct iso *s = iso(0);
    return s && s->on;
}

int cfw_iso_input(u32 kind, u32 id, u32 val)
{
    struct iso *s = iso(kind == IN_KEY && id == BTN_VIEW);
    void *nm = step_mode();
    if (!s)
        return 0;
    void *l = fw_app_obj + APP_LISTENER;
    if (kind == IN_KEY && id == BTN_VIEW && s->view) { /* the held-back press */
        if (val == IN_HOLD && s->view == 1) { /* long: stock's (the piano roll) */
            s->view = 2;
            all_off(s), s->on = 0;
            fw_in_button(l, BTN_VIEW, 0, 0);
            return 0; /* (this hold too) */
        }
        if (val != IN_RELEASE)
            return 1;
        if (s->view == 2) { /* its release: stock's */
            s->view = 0;
            return 0;
        }
        s->view = 0;
        if (nm) {
            all_off(s);
            s->on = !s->on;
            if (s->on) { /* the small keyboard -> isometric: stock hides its keyboard (the side columns are its own) */
                fw_in_button(l, BTN_VIEW, 0, 0);
                fw_in_button(l, BTN_VIEW, 1, 0);
            }
            refresh();
            if (s->on)
                toast("Isometric keyboard from ", note_of(s, 7, 0)); /* (the bottom-left pad: base may be off the scale) */
        }
        return 1;
    }
    if (!nm) { /* off the step grid (the piano roll, a menu ...): its notes end, off */
        all_off(s), s->on = 0;
        return 0;
    }
    int sh = cfw_ram.view.shift & 1;
    if (kind == IN_KEY && id == BTN_VIEW && val == IN_PRESS && !sh && (s->on || U8(nm, SM_KB + 4))) {
        s->view = 1; /* (the keyboard or the isometric one up: held back until short or long is known) */
        return 1;
    }
    if (!s->on)
        return 0;
    if ((s->count || s->down) && ((kind == IN_KEY && val == IN_PRESS && id != BTN_SHIFT && id != BTN_PLAY) ||
                     (kind == IN_PAD && id % LED_COLS >= PAD_COLS && val == IN_PRESS))) {
        s->inhibit = 1;
        release_chord(s);
    }
    if (kind == IN_PAD) { /* a main pad: a note */
        u32 row = id / LED_COLS, col = id % LED_COLS, k = row * PAD_COLS + col;
        if (row >= PAD_ROWS || col >= PAD_COLS)
            return 0;
        if (val == IN_PRESS && !s->held[k]) {
            s32 n = note_of(s, row, col);
            if (n >= 0 && n < 128) {
                if (!s->down) {
                    release_chord(s);
                    struct jam *j = cfw_jam_state();
                    if (j) {
                        j->key_ch = 255;
                        j->key_abort = 0;
                        if (j->key_reply) {
                            j->key_note = (u8)n;
                            j->key_time = fw_millis;
                            s->track = (u8)cfw_pages_track();
                            if (key_context(j, s, nm))
                                j->key_ch = 254;
                        }
                    }
                    int ch = latch_route(j);
                    s->inhibit = ch < 0;
                    s->grouped = ch >= 0;
                    s->track = (u8)cfw_pages_track();
                    s->route = (u8)ch;
                }
                /* A finger takes a sustained pitch back without a duplicate On. */
                u32 i = 0;
                while (i < s->count && s->pending[i] != n)
                    i++;
                s->down++;
                s->held[k] = (u8)(n + 1);
                if (i < s->count)
                    s->pending[i] = s->pending[--s->count];
                else if (!other_pad(s, k))
                    fw_kb_note((char *)nm + SM_KB, n, 100, 1);
            }
        } else if (val == IN_RELEASE && s->held[k]) {
            s->down--;
            int ch = latch_route(cfw_jam_state());
            u32 i = 0;
            while (i < s->count && s->pending[i] != s->held[k] - 1)
                i++;
            if (other_pad(s, k)) {
                /* The final finger on this pitch owns its release. */
            } else if (!s->inhibit && ch == s->route && cfw_pages_track() == s->track &&
                i == s->count && i < sizeof s->pending) {
                s->pending[s->count++] = s->held[k] - 1;
            } else {
                struct jam *j = cfw_jam_state();
                if (key_context(j, s, nm) && j->key_ch < 32) {
                    j->key_note = s->held[k] - 1;
                    j->key_time = fw_millis;
                    j->key_phase = 1;
                }
                fw_kb_note((char *)nm + SM_KB, s->held[k] - 1, 0, 0);
            }
            s->held[k] = 0;
        } else { /* a pad pressed before the isometric keyboard came up: its release is stock's (and the lock-trig
                  * hold's, pages.c), or both stay held */
            return val == IN_RELEASE ? 0 : 1;
        }
        VFN(nm, MODE_VT_PAD_REFRESH, void, int, int)(nm, (int)row, (int)col);
        return 1;
    }
    if (kind == IN_ENC) { /* the range: a scale step; Shift: an octave */
        s32 d = (s32)val, n = s->base;
        if (sh)
            n += 12 * d;
        else { /* the next / previous note of the scale */
            u32 sc[2];
            cfw_scale_of(cfw_pages_track(), sc);
            for (s32 i = 0, st = d > 0 ? 1 : -1; i < (d > 0 ? d : -d); i++)
                for (n += st; n > 0 && n < 127 && !in_sc(sc, n); n += st)
                    ;
        }
        s->base = n < 0 ? 0 : n > 100 ? 100 : n;
        refresh();
        toast("Lowest pad ", note_of(s, 7, 0));
        return 1;
    }
    return 0;
}
