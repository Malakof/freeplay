/* Menu > LFO and Menu > Matrix (every board): the panels of mod.c's LFOs (MOD_LFOS).
 *
 * Pick a track, then turn knobs: each LFO has its own amount per track and parameter, so LFO 1 can move track 1's Filter
 * and track 3's Pan at once, and several LFOs can move the same parameter. Rate, Shape and Depth belong to the LFO.
 *   select pads       (the rightmost pad of a row) the track being edited. Hold one and tap others: several.
 *                     Shift + pad: all of them. A row of boxes shows them, and which tracks this LFO moves
 *   Back              lets go when something is taken, else leaves
 *
 * The LFO view: a scope with the shape and a dot on the live position, under it Rate, Shape, Depth, Sync, Restart.
 *   top key           LFO 1 -> 2 -> 3 -> 4 (Shift: back); each LFO has its own colour, the Matrix's blocks too
 *   encoder           move between the cells
 *   encoder click     take the cell, turn to change, click to let go
 *   Shift + encoder   change the highlighted cell at once; taken: five times as far
 *   bottom key (Map)  tap: the Matrix. Held: touch or turn a knob to map its parameter on the tracks being edited, turn
 *                     on to set the amount, touch a mapped knob and let go to free it. With Shift: the knob's second one
 *
 * The Matrix: 5 x 3 cells laid out as the 15 knobs, one knob per cell. Every knob sets its cell's amount for the shown
 * LFO and the tracks being edited (the last knob: the LFO's Rate) and does nothing else until Back leaves the screen.
 * A parameter stays on or next to its own knob. The encoder does the same one cell at a time: turn to move, click to take
 * the cell, turn to change it (Shift: five times as far), click to let go. Shift + click: the cell back to 0.
 * Shift then top arms HAND for a zero-depth Note, Attack or Decay source. Top or Back withdraws it. Otherwise Back goes back to the LFO view when the Matrix was opened from it, else leaves.
 *
 * Play, Perform and the other pads stay stock, so it can be heard while it is set. */
#include "jam.h"
extern char fw_app_obj[];

#include "dlw.h"
#include "ui.h"

/* the (empty) submenus whose screen the panel covers */
void cfw_menu_build_lfo(void *ctx, void *menu)
{
    (void)ctx;
    (void)menu;
}

void cfw_menu_build_matrix(void *ctx, void *menu)
{
    (void)ctx;
    (void)menu;
    /* a different function from the one above, whatever the compiler would like to merge */
    __asm__ volatile("" : : : "memory");
}


extern void fw_menu_back(void *scr);

#define VIEW_LFO 0
#define VIEW_MATRIX 1
#define CELLS 6
#define SEEN_NO_LFO (1u << 15) /* mod_ui.seen: "No LFO for this knob" said in this hold (bits 0..14: parameters) */

#define C_WHITE 0xffffff
#define C_CARD 0x121212
#define C_CELL 0x1e1e1e
#define C_GRID 0x2a2a2a
/* the four LFOs' colours: far apart on the wheel (orange, cyan, magenta, lime), so a block or a badge says which */
static const u32 lfo_rgb[MOD_LFOS] = {0xff9a2e, 0x35c8ff, 0xff3dbb, 0x9cf03c};
static const u32 lfo_dark[MOD_LFOS] = {0x33200c, 0x122a36, 0x330c26, 0x1f330c};
static const char *const lfo_label[MOD_LFOS] = {"LFO 1", "LFO 2", "LFO 3", "LFO 4"};

static const char *const div_name[LFO_DIVS] = {"8 bars", "4 bars", "2 bars", "1 bar", "1/2", "1/4", "1/4 T", "1/8", "1/8 T", "1/16", "1/16 T", "1/32"};
static const char *const tgt_name[MOD_TARGETS] = {"Volume", "Pan", "Note", "Microtune", "Filter", "Resonance", "Overdrive",
                                                  "Bit Depth", "Delay", "Reverb", "Sample Start", "Sample End", "Attack", "Decay"};
static int mx_pad(struct mod_ui *u, struct mod_save *s, u32 id, u32 val); /* the pad Matrix (below) */

/* the Matrix, by knob: 0..4 top row, 5..9 middle, 10..14 bottom. MOD_TARGETS order; -1 = the LFO's Rate */
static const s8 matrix_cell[NUM_KNOBS] = {3, 2, 11, 9, 8, 1, 0, 10, 6, 7, 5, 4, 12, 13, -1};
static const char *const matrix_name[NUM_KNOBS] = {"Micro", "Note", "End", "Verb", "Delay", "Pan", "Vol", "Start", /* (Vol: "Volume" ran past its cell) */
                                               "Drive", "Bits", "Reso", "Filter", "Attack", "Decay", "Rate"};

void cfw_lfo_enter(int matrix)
{
    struct mod_ui *u = cfw_mod_ui();
    if (u) {
        cfw_hand_end();
        u->view = matrix ? VIEW_MATRIX : VIEW_LFO;
        u->grab = 0;
        u->held = 0;
        u->touch_cell = 0;
        u->mx_from = 0;
        u->mx_held = -1; /* no LFO block held */
        u->drawn_hash = 0; /* opened: draw it */
    }
}

/* PORT_PLAN rule: redraw only when the picture changes. Everything the panel draws comes from the panel state, the
 * saved LFO settings and (the LFO view) the cycle window the scope curve shows and the dot's pixel: hash those. A still
 * LFO (Depth 0, or nothing moving) costs no redraw at all, the Matrix none while nothing is changed. */

#define SC_X0 (UI_LKEY_W + 10) /* the scope's curve, 6 px inside its card (the boxes' width), as Start / End's waveform */
#define SC_X1 310
#define SC_Y0 30
#define SC_Y1 144
#define SC_W (SC_X1 - SC_X0)
#define SC_STEP 3
static u32 dot_x(u32 phase, u32 cyc) { return (u32)SC_X0 + ((cyc & 1u) << 16 | phase >> 16) * (u32)SC_W / 131072u; }
/* a scope value's y in 1/16 px (whole pixels would put kinks in a straight ramp) */
static int scope_y(int cy, int hh, int depth, s32 w) { return cy * SUB - (w >> 8) * hh * depth * SUB / 12800; }

static u32 panel_hash(const struct mod_ui *u, const struct mod_save *s)
{
    u32 h = ui_fnv(FNV_BASIS, u, __builtin_offsetof(struct mod_ui, blink)); /* view .. pads: the panel's own state (not
                                                                              * blink: that is the pad LEDs) */
    h = ui_fnv(h, &u->seen, 3 * sizeof u->seen); /* seen, pend, touched */
    h = ui_fnv(h, s->l, (u32)((const char *)(s->rmod + MOD_LFOS) - (const char *)s->l)) ^ /* l .. rmod: what it draws */
        (cfw_ram.view.shift & 1); /* (Shift: the top key's label) */
    h ^= cfw_trg_mask(s, u->lfo) << 16;
    if (u->view == VIEW_MATRIX)
        return (h ^ ((u32)u->hand << 1)) | 1; /* (no scope there) */
    u32 l = u->lfo, phase, cyc;
    cfw_lfo_where(l, &phase, &cyc);
    const struct mod_lfo *f = &s->l[l];
    u32 x = dot_x(phase, cyc);
    s32 w = cfw_lfo_sample(f, phase, cyc) >> 10; /* the dot's height, a few rows of resolution */
    u32 v[3] = {cyc & ~1u, x, (u32)w};
    return ui_fnv(h, v, sizeof v) | 1;
}

int cfw_lfo_due(void)
{
    struct mod_ui *u = cfw_mod_ui();
    struct mod_save *s = cfw_mod_save_data();
    if (!u || !s) /* the cadence: chrome.c ui_anim */
        return 0;
    u32 h = panel_hash(u, s) ^ (u32)(u8)u->mx_held << 23 ^ (u32)u->mx_sel << 15 ^ u->mx_sel_l;
    if (h == u->drawn_hash)
        return 0;
    u->drawn_hash = h;
    return 1;
}

static s32 clamp(s32 v, s32 lo, s32 hi) { return v < lo ? lo : v > hi ? hi : v; }

static void edit_cell(struct mod_lfo *f, u32 cell, s32 d)
{
    if (cell == CELLS - 1) {
        if (d)
            f->polarity = d > 0 ? LFO_UNI : 0;
        return;
    }
    /* the byte cells, then the synced Rate (div: 8 bars .. 1/32); clockwise = faster, as the free rate */
    static const u8 off[CELLS] = {__builtin_offsetof(struct mod_lfo, rate), __builtin_offsetof(struct mod_lfo, shape),
                                      __builtin_offsetof(struct mod_lfo, depth), __builtin_offsetof(struct mod_lfo, sync),
                                      __builtin_offsetof(struct mod_lfo, retrig), __builtin_offsetof(struct mod_lfo, div)};
    static const u8 top[CELLS] = {LFO_RATES - 1, LFO_SHAPES - 1, 100, 1, 1, LFO_DIVS - 1};
    if (cell < CELLS) {
        u32 k = cell == 0 && f->sync ? CELLS - 1 : cell;
        u8 *p = (u8 *)f + off[k];
        *p = (u8)clamp((s32)*p + d, 0, top[k]);
    }
}

/* the first track being edited: its values are the ones shown */
static u32 first_track(const struct mod_ui *u) { return cfw_first_track(u->focus); }

/* a parameter's amount on all tracks being edited: set to v, or (add) moved by v */
static void put_amt(const struct mod_ui *u, struct mod_save *s, u32 i, s32 v, int add)
{
    for (u32 t = 0; t < MOD_TRACKS; t++)
        if (u->focus & (1u << t)) {
            s8 *p = &s->amt[u->lfo][t][i];
            *p = (s8)clamp(add ? *p + v : v, -100, 100);
        }
    cfw_mod_touch();
}
#define set_amt(u, s, i, v) put_amt(u, s, i, v, 0)
#define add_amt(u, s, i, d) put_amt(u, s, i, d, 1)

/* a message on the stock toast */
static void say(const struct mod_ui *u, const char *a, const char *b)
{
    char msg[32];
    if (!u->scr)
        return;
    char *p = cfw_put_strn(msg, a, 31); /* (30 characters at most) */
    cfw_put_strn(p, b, (u32)(msg + 31 - p));
    cfw_menu_toast(PTR(u->scr, SCR_CTX), msg);
}

/* what a knob's page moves: its two parameters (MOD_TARGETS order), -1 none */
static s32 knob_target(u32 knob, u32 second)
{
    /* (the knobs whose page holds two targets: their Matrix cell's pair n, n ^ 1) */
    return knob < NUM_KNOBS && (0x19ca >> knob & 1) ? matrix_cell[knob] ^ (second != 0) : -1;
}

/* Map held, a knob touched (0 press / 1 release / 2 held) or turned */
static void map_knob(struct mod_ui *u, struct mod_save *s, u32 knob, int turned, s32 v)
{
    s32 i = knob_target(knob, cfw_ram.view.shift);
    u->used = 1;
    if (!turned && v == 1) { /* let go: a mapped knob only touched is freed (Shift may be up by now) */
        for (u32 k = 0; k < 2; k++) {
            s32 j = knob_target(knob, k);
            if (j >= 0 && (u->pend & (1u << j))) {
                set_amt(u, s, (u32)j, 0);
                u->pend &= (u16)~(1u << j);
                u->last = (s8)j;
                say(u, tgt_name[j], ": off");
            }
        }
        return;
    }
    if (i < 0) {
        if (!(u->seen & SEEN_NO_LFO) && (turned || v == 0))
            say(u, "No LFO for this knob", "");
        u->seen |= SEEN_NO_LFO;
        return;
    }
    u32 bit = 1u << i; /* by parameter: Shift gets to the knob's other one within the same hold */
    if (!turned && v != 0)
        return; /* still held */
    if (!(u->seen & bit)) {
        u->seen |= (u16)bit;
        u->last = (s8)i;
        if (!s->amt[u->lfo][first_track(u)][i]) {
            set_amt(u, s, (u32)i, 50);
            char l[8] = ": LFO 1";
            l[6] = (char)('1' + u->lfo);
            say(u, tgt_name[i], l);
            return;
        }
        if (!turned) {
            u->pend |= (u16)bit;
            return;
        }
    }
    if (turned) { /* the knob goes on setting the amount */
        u->pend &= (u16)~bit;
        add_amt(u, s, (u32)i, v);
    }
}

/* the Matrix owns every knob */
static void matrix_knob(struct mod_ui *u, struct mod_save *s, u32 knob, s32 d)
{
    s32 i;
    if (knob >= NUM_KNOBS)
        return;
    i = matrix_cell[knob];
    u->touch_cell = (s8)knob;
    if (i < 0) {
        edit_cell(&s->l[u->lfo], 0, d);
        cfw_mod_touch();
    } else {
        add_amt(u, s, (u32)i, d);
    }
}

/* One neutral source, one row. Other destinations can overwrite a step value
 * equal to the last output, or move a sample boundary past its opposite end. */
static int hand_ready(struct mod_ui *u, const struct mod_save *s)
{
    u32 l = u->lfo;
    if (!u->focus || (u->focus & (u->focus - 1)) || u->pads || u->grab || u->bank || u->held ||
        u->mx_held >= 0 || s->l[l].depth)
        return 0;
    u32 t = first_track(u), routes = 0;
    if (!cfw_mod_reader(t))
        return 0;
    for (u32 q = 0; q < MOD_LFOS; q++)
        if (s->rmod[l][q] || s->rmod[q][l])
            return 0;
    for (u32 i = 0; i < MOD_TARGETS; i++) {
        if (!s->amt[l][t][i])
            continue;
        if (i != MT_NOTE && i != MT_ATTACK && i != MT_DECAY)
            return 0;
        for (u32 q = 0; q < MOD_LFOS; q++)
            if (q != l && s->amt[q][t][i])
                return 0;
        routes++;
    }
    return routes != 0;
}

/* The amount belongs exclusively to HAND. With envelope-only routes the
 * engine never writes a target and never restores a clipped old value. */
static void wander_click(struct mod_ui *u, const struct mod_save *s, u32 h)
{
    const struct jam *j = cfw_jam_state();
    if (!j || !j->wander)
        return;
    if (s->amt[u->lfo][first_track(u)][MT_NOTE]) {
        say(u, "Attack / Decay only", "");
        return;
    }
    if ((h & HAND_HOME) || ((h & HAND_WANDER) && (j->wander == 1 || !(u8)h))) {
        cfw_hand_end();
        return;
    }
    if (!(u8)h || !cfw_seq_playing(fw_app_obj)) {
        say(u, "Play and raise HAND", "");
        return;
    }
    u->wander_peak = (u8)h;
    u->wander_span = 0;
    u->wander_at = (u16)(fw_millis >> 3);
    u->hand = (u16)((h & ~HAND_MOVE) | (h & HAND_WANDER ? HAND_HOME : HAND_WANDER));
}

void cfw_wander_tick(struct mod_ui *u, const struct mod_save *s, float bpm, int playing)
{
    u32 h = u->hand, mode = cfw_jam_state()->wander;
    if (!playing || mode - 1u >= 5 || !hand_ready(u, s) ||
        u->focus != (1u << ((h >> 8) & 7)) || u->lfo != ((h >> 11) & 3) ||
        s->amt[u->lfo][first_track(u)][MT_NOTE]) {
        cfw_hand_end();
        return;
    }
    /* Snapshot the tempo at each gesture. Rebase at every period so the
     * modulo clock stays continuous across both tick and millis wrap. */
    u32 elapsed = (u16)((fw_millis >> 3) - u->wander_at);
    if (!u->wander_span)
        u->wander_span = (u16)((float)(30000u << (mode > 2 ? mode - 2 : 0)) / bpm + 0.5f);
    u32 span = u->wander_span, left;
    if (h & HAND_HOME) {
        if (elapsed >= span) {
            cfw_hand_end();
            return;
        }
        left = span - elapsed;
    } else {
        u32 pos = elapsed % span;
        u->wander_at = (u16)(u->wander_at + elapsed - pos);
        left = pos * 2 > span ? pos * 2 - span : span - pos * 2;
    }
    u->hand = (u16)((h & 0xff00u) | (u->wander_peak * left + span / 2) / span);
}

int cfw_lfo_input(u32 kind, u32 id, u32 val)
{
    struct cfw_view *v = &cfw_ram.view;
    struct mod_ui *u = cfw_mod_ui();
    struct mod_save *s = cfw_mod_save_data();
    if (!u || !s || v->wmode != WMODE_LFO || !cfw_view_alive(v))
        return 0;
    u32 h = u->hand;
    if (h) {
        if (kind == IN_ENC) {
            if (!v->shift)
                u->hand = (u16)((h & (0xff00u & ~HAND_MOVE)) | (u32)clamp((s32)(u8)h + (s32)val, 0, 100));
            return 1;
        }
        if (kind == IN_KEY && (id == BTN_CLICK || id == BTN_TOP || id == BTN_BACK)) {
            if (id != BTN_CLICK && val == IN_PRESS)
                cfw_hand_end();
            else if (id == BTN_CLICK && val == IN_PRESS && !v->shift)
                wander_click(u, s, h);
            return 1;
        }
        if (kind == IN_KNOB || kind == IN_PAD || kind == IN_TOUCH)
            cfw_hand_end();
    }
    if (kind == IN_PAD && u->view == VIEW_MATRIX && id % LED_COLS < PAD_COLS)
        return mx_pad(u, s, id, val); /* the pad Matrix (the side pads stay as they are: select = the tracks edited) */
    if (kind == IN_PAD) { /* a row's select pad: the track being edited */
        if (id % LED_COLS != SELECT_COL)
            return 0;
        u32 row = id / LED_COLS, bit = row < MOD_TRACKS ? 1u << row : 0;
        if (val == IN_RELEASE) {
            u->pads &= (u8)~bit;
        } else if (val == IN_PRESS) {
            if (!bit || u->bank)
                say(u, "Sample tracks only", "");
            else if (v->shift)
                u->focus = 0xff;
            else if (u->pads) /* another select pad is held: this one as well */
                u->focus = (u8)(u->focus | u->pads | bit);
            else
                u->focus = (u8)bit;
            u->pads |= (u8)bit;
        }
        return 1;
    }
    if (u->view == VIEW_MATRIX && (kind == IN_KNOB || kind == IN_TOUCH)) {
        if (kind == IN_KNOB)
            matrix_knob(u, s, id, (s32)val);
        else if (val == IN_PRESS && id < NUM_KNOBS)
            u->touch_cell = (s8)id;
        return 1;
    }
    if (kind == IN_KNOB || kind == IN_TOUCH) { /* LFO view: knobs only while Map is held */
        u32 bit = id < 16 ? 1u << id : 0;
        if (kind == IN_TOUCH && !u->held && (u->touched & bit)) {
            if (val == IN_RELEASE) /* its touch began while Map was held */
                u->touched &= (u16)~bit;
            return 1;
        }
        if (!u->held || !bit)
            return 0;
        if (kind == IN_TOUCH)
            u->touched = val == IN_RELEASE ? (u16)(u->touched & ~bit) : (u16)(u->touched | bit);
        map_knob(u, s, id, kind == IN_KNOB, (s32)val);
        return 1;
    }
    if (kind == IN_ENC) {
        s32 d = (s32)val;
        if (u->view == VIEW_MATRIX) { /* the same cells, one at a time */
            if (u->grab)
                matrix_knob(u, s, (u32)u->touch_cell, v->shift ? d * 5 : d);
            else
                u->touch_cell = (s8)clamp((s32)u->touch_cell + d, 0, NUM_KNOBS - 1);
            return 1;
        }
        if (u->grab || v->shift) {
            edit_cell(&s->l[u->lfo], u->cell, v->shift && u->grab ? d * 5 : d);
            cfw_mod_touch();
        } else {
            u->cell = (u8)clamp((s32)u->cell + d, 0, CELLS - 1);
        }
        return 1;
    }
    if (kind != IN_KEY)
        return 0;
    if (id == BTN_BACK) { /* the submenu is empty: stock's Back has no row to act on, so it is done here */
        if (val == IN_PRESS) {
            if (u->grab)
                u->grab = 0;
            else if (u->view == VIEW_MATRIX && u->mx_from) /* the Matrix opened from the LFO view: back there */
                u->view = VIEW_LFO, u->mx_from = 0;
            else
                fw_menu_back(u->scr);
        }
        return 1;
    }
    if (u->view == VIEW_MATRIX && (id == BTN_TOP || id == BTN_BOT)) {
        if (id == BTN_TOP && val == IN_PRESS && v->shift == 1) {
            if (cfw_hand_waiting())
                say(u, "Waiting for prior voice", "");
            else if (!hand_ready(u, s))
                say(u, "HAND: check Depth and routes", "");
            else
                u->hand = (u16)HAND_TAG(u->lfo, first_track(u));
        }
        return 1;
    }
    if (id == BTN_BOT) { /* (the LFO view) tap: the Matrix. Held: the shortcut */
        if (val == IN_PRESS) {
            u->held = 1;
            u->used = 0;
            u->seen = u->pend = 0;
            u->last = -1;
        } else if (val == IN_RELEASE && u->held) { /* a press from another page cannot open Matrix */
            u->held = 0;
            if (!u->used) {
                u->view = VIEW_MATRIX;
                u->mx_from = 1;
                u->grab = 0;
            }
        }
        return 1;
    }
    if (id != BTN_TOP && id != BTN_CLICK)
        return 0;
    if (val != IN_PRESS)
        return 1;
    if (id == BTN_TOP) {
        u->lfo = (u8)((u->lfo + (v->shift ? MOD_LFOS - 1 : 1)) % MOD_LFOS);
        u->grab = 0;
    } else if (u->view == VIEW_MATRIX) {
        if (!v->shift)
            u->grab = !u->grab; /* take the cell / let go */
        else if (matrix_cell[u->touch_cell] >= 0)
            set_amt(u, s, (u32)matrix_cell[u->touch_cell], 0); /* back to 0 */
    } else if (u->cell == 4 && (v->shift & 1)) {
        cfw_lfo_trigger(u->lfo, u->focus);
        u->grab = 0;
    } else {
        u->grab = !u->grab;
    }
    return 1;
}

/* the panel came up: edit the tracks selected with the select pads, else stay where it was, else the last one touched */
void cfw_lfo_opened(void *ctrl)
{
    struct mod_ui *u = cfw_mod_ui();
    u32 mask = U32((char *)ctrl + CTRL_SEL, SEL_TRACKS) & 0xffu;
    if (!u)
        return;
    u->opened = 1;
    u->drawn_hash = 0; /* the panel came up: draw it */
    u->pads = 0;
    if (mask)
        u->focus = (u8)mask;
    else if (!u->focus)
        u->focus = (u8)(1u << cfw_mod_track());
}

/* ---- the Matrix on the pad grid (user 2026-11-20): every modulator and destination a 2x2 block in contrasting colours,
 * one empty column between modulators and destinations.
 *   cols 1-2   LFO 1..4, one block each down the rows (orange, cyan, magenta, lime)   cols 3-4  (envelopes, later)
 *   col 5      empty
 *   cols 6-15  the 14 destinations, five blocks a row, in the LFO page's order
 * Hold an LFO block + press a destination block: patch / unpatch it on the tracks being edited (50 %, the knobs set
 * the amount). Tap an LFO block: that LFO on the screen. While a block is held its routes light in its colour; else
 * each patched destination shows its first LFO's colour. */
#define MX_MOD_COL 0
#define MX_DST_COL 5
#define MX_DST_PER_ROW KNOB_COLS
#define MX_RATE_K 14 /* the last knob's block (bottom right): the LFOs' rates */
#define MX_DST 16    /* mx_cell: 16 + the destination (a target) */
#define MX_RATE 40   /* mx_cell: 40 + the LFO whose rate it is */
static const u8 mx_bright[MOD_LFOS][3] = {{0xff, 0x50, 0x00}, {0x00, 0xb0, 0xff}, {0xff, 0x00, 0x90}, {0x60, 0xff, 0x00}};
static const u8 mx_dim[MOD_LFOS][3] = {{0x30, 0x0e, 0x00}, {0x00, 0x1c, 0x30}, {0x30, 0x00, 0x1a}, {0x10, 0x30, 0x00}};
static const u8 mx_off[3] = {0, 0, 0};
/* unpatched destinations, dim, by pair (the LFO page's order is in pairs): level, pitch, filter, colour, FX, sample,
 * envelope; neighbouring blocks never share a colour */
static const u8 mx_group[7][3] = {{0x10, 0x10, 0x10}, {0x14, 0x10, 0x00}, {0x00, 0x14, 0x04}, {0x16, 0x02, 0x00},
                                  {0x02, 0x04, 0x18}, {0x0e, 0x02, 0x16}, {0x00, 0x10, 0x10}};

/* the LFO that owns a destination pad's corner: 1 top-left, 2 top-right, 3 bottom-left, 4 bottom-right */
static u32 mx_corner(u32 row, u32 col) { return (row & 1) * 2 + ((col - MX_DST_COL) & 1); }

/* a pad -> LFO block (0..3), destination (MX_DST + target) or rate corner (MX_RATE + LFO), -1 nothing */
static s32 mx_cell(u32 row, u32 col)
{
    if (row >= PAD_ROWS || col >= PAD_COLS)
        return -1;
    if (col >= MX_MOD_COL && col < MX_MOD_COL + 2)
        return (s32)(row / 2); /* LFO 1..4 */
    if (col < MX_DST_COL || col >= MX_DST_COL + 2 * MX_DST_PER_ROW)
        return -1;
    u32 k = (row / 2) * MX_DST_PER_ROW + (col - MX_DST_COL) / 2; /* laid out like the knobs (and the screen's cells) */
    if (k == MX_RATE_K) /* the Rate block: corner c = LFO c's rate */
        return MX_RATE + (s32)mx_corner(row, col);
    return k < NUM_KNOBS && matrix_cell[k] >= 0 ? MX_DST + matrix_cell[k] : -1;
}

/* the route the fader edits (mx_sel: 1 .. 14 a target on the tracks shown, 15 .. 18 an LFO's rate) */
static s8 *route(const struct mod_ui *u, struct mod_save *s, u32 t)
{
    return u->mx_sel > MOD_TARGETS ? &s->rmod[u->mx_sel_l][(u->mx_sel - MOD_TARGETS - 1) & 3]
                                   : &s->amt[u->mx_sel_l][t][u->mx_sel - 1];
}

/* the first LFO moving LFO l's rate, -1 none */
static s32 rate_src(const struct mod_save *s, u32 l)
{
    for (u32 q = 0; q < MOD_LFOS; q++)
        if (s->rmod[q][l])
            return (s32)q;
    return -1;
}

/* the amount fader, column 16 (the side pads are never touched): from the middle up = +, down = - */
#define MX_FADER_COL 15
static const s8 mx_fader[8] = {50, 36, 22, 8, -8, -22, -36, -50};

/* an LFO's level now, 0..15 (its output with its depth) */
static u32 mx_level(const struct mod_save *s, u32 l)
{
    s32 o = (cfw_lfo_out(l) >> 4) * (s32)s->l[l].depth / 100; /* -2048 .. 2047 */
    return (u32)((o + 2048) >> 8) & 15u;
}

/* the pad of target i's block in LFO l's corner */
static u32 mx_pad_of(u32 i, u32 l)
{
    u32 k = 0;
    while (k < NUM_KNOBS && matrix_cell[k] != (s8)i)
        k++; /* (i = -1: the Rate block) */
    return ((k / MX_DST_PER_ROW) * 2 + (l >> 1)) * LED_COLS + MX_DST_COL + (k % MX_DST_PER_ROW) * 2 + (l & 1);
}

static int mx_on(const struct mod_ui *u)
{
    struct cfw_view *v = &cfw_ram.view;
    return u && v->wmode == WMODE_LFO && u->view == VIEW_MATRIX && cfw_view_alive(v);
}

/* the corner pad of an LFO q on a destination it moves: its colour at the LFO's level now (16 steps, squared; u->rgb:
 * cfw_led_set passes no second colour, so stock copies it at once) */
static const u8 *mx_lvl(struct mod_ui *u, const struct mod_save *s, u32 q)
{
    u32 k = mx_level(s, q) + 1;
    for (u32 c = 0; c < 3; c++)
        u->rgb[c] = (u8)(mx_bright[q][c] * k * k >> 8);
    return u->rgb;
}

static const u8 *mx_led(struct mod_ui *u, const struct mod_save *s, u32 row, u32 col)
{
    if (col == MX_FADER_COL) { /* the selected route's amount: a bar from the middle */
        if (!u->mx_sel || row >= PAD_ROWS)
            return mx_off;
        s32 a = *route(u, (struct mod_save *)s, first_track(u)), v = mx_fader[row];
        int lit = v > 0 ? a >= (v == 8 ? 1 : v) : a <= (v == -8 ? -1 : v); /* (the middle rows: any amount that way) */
        return lit ? mx_bright[u->mx_sel_l] : mx_dim[u->mx_sel_l]; /* the whole column in its colour: the value fader */
    }
    s32 c = mx_cell(row, col);
    if (c < 0)
        return mx_off;
    if (c < MX_DST)
        return (u32)c == u->lfo || c == u->mx_held ? mx_bright[c] : mx_dim[c];
    if (c >= MX_RATE) { /* LFO d's rate (user, 2026-11-22: neutral until an LFO is held) */
        u32 d = (u32)c - MX_RATE;
        if (u->mx_held >= 0) /* held: the other LFOs' corners in their colours, the held one's dark, patched bright */
            return d == (u32)u->mx_held ? mx_off : s->rmod[u->mx_held][d] ? mx_bright[u->mx_held] : mx_dim[d];
        s32 q = rate_src(s, d); /* else one dim white block; a corner being moved pulses in the mover's colour */
        return q >= 0 ? mx_lvl(u, s, (u32)q) : mx_group[0];
    }
    u32 i = (u32)c - MX_DST, t = first_track(u), q = mx_corner(row, col);
    if (u->mx_held >= 0) /* a block held: its routes, whole */
        return s->amt[u->mx_held][t][i] ? mx_bright[u->mx_held] : mx_group[i / 2];
    if (s->amt[q][t][i]) /* this corner's LFO moves it: the corner pulses with it */
        return mx_lvl(u, s, q);
    return mx_group[i / 2]; /* the rest of the block keeps its colour: the destination stays readable */
}

static u32 mx_state(const struct mod_ui *u, const struct mod_save *s)
{
    u32 t = first_track(u), h = FNV_BASIS ^ u->lfo ^ (u32)(u8)u->mx_held << 8 ^ t << 16 ^ (u32)u->mx_sel << 20 ^ (u32)u->mx_sel_l << 28;
    if (u->mx_sel)
        h ^= (u32)(u8)*route(u, (struct mod_save *)s, t) * 0x9e3779b1u;
    for (u32 i = 0; i < sizeof s->rmod; i++)
        h = (h ^ (((const s8 *)s->rmod)[i] != 0)) * FNV_PRIME;
    for (u32 l = 0; l < MOD_LFOS; l++)
        for (u32 i = 0; i < MOD_TARGETS; i++)
            h = (h ^ (s->amt[l][t][i] != 0)) * FNV_PRIME;
    return h | 1;
}

/* every pass (mod tick): the pads follow the Matrix; when it goes they go back to stock */
static void mx_tick(void *ctrl, struct mod_ui *u, const struct mod_save *s)
{
    if (u->hand && (!mx_on(u) || u->bank || !u->focus ||
                    u->focus != (1u << ((u->hand >> 8) & 7)) || u->lfo != ((u->hand >> 11) & 3) ||
                    !cfw_mod_reader(first_track(u))))
        cfw_hand_end();
    if (!mx_on(u)) {
        if (u->mx_lit) {
            u->mx_lit = 0;
            u->mx_held = -1;
            cfw_refresh_pads(ctrl);
        }
        return;
    }
    u32 k = mx_state(u, s);
    if (!u->mx_lit || k != u->mx_key) {
        u->mx_lit = 1;
        u->mx_key = k;
        cfw_refresh_pads(ctrl);
        return;
    }
    /* the pulsing corners: only the pads whose level changed, at most every 30 ms */
    u32 now = fw_millis;
    if (u->mx_held >= 0 || now - u->mx_ms < 30)
        return;
    u->mx_ms = now;
    void *mode = PTR(ctrl, CTRL_MODE);
    u32 t = first_track(u);
    if (!cfw_ptr_ok(mode))
        return;
    for (u32 l = 0; l < MOD_LFOS; l++) {
        u8 lv = (u8)mx_level(s, l);
        if (lv == u->mx_lv[l])
            continue;
        u->mx_lv[l] = lv;
        for (u32 i = 0; i < MOD_TARGETS; i++)
            if (s->amt[l][t][i]) {
                u32 p = mx_pad_of(i, l);
                VFN(mode, MODE_VT_PAD_REFRESH, void, int, int)(mode, (int)(p / LED_COLS), (int)(p % LED_COLS));
            }
        for (u32 d = 0; d < MOD_LFOS; d++)
            if (rate_src(s, d) == (s32)l) {
                u32 p = mx_pad_of((u32)-1, d);
                VFN(mode, MODE_VT_PAD_REFRESH, void, int, int)(mode, (int)(p / LED_COLS), (int)(p % LED_COLS));
            }
    }
}

/* a pad while the Matrix is up (0 press / 1 release); 1 = taken */
static int mx_pad(struct mod_ui *u, struct mod_save *s, u32 id, u32 val)
{
    u32 row = id / LED_COLS, col = id % LED_COLS; /* (a grid pad: the side pads are the select's, cfw_lfo_input) */
    s32 c = mx_cell(row, col);
    if (col == MX_FADER_COL) { /* the fader: the selected route's amount */
        if (val == IN_PRESS && u->mx_sel && row < PAD_ROWS) {
            s32 a = mx_fader[row];
            for (u32 t = 0; t < MOD_TRACKS; t++)
                if (u->focus & (1u << t))
                    *route(u, s, t) = (s8)a;
            cfw_mod_touch();
        }
        return 1;
    }
    if (val == IN_HOLD || c < 0)
        return 1;
    if (c < MX_DST) { /* an LFO block */
        if (val == IN_PRESS) {
            u->mx_held = (s8)c;
            u->mx_patched = 0;
        } else if (u->mx_held == c) {
            if (!u->mx_patched)
                u->lfo = (u8)c; /* a tap: this LFO on the screen */
            u->mx_held = -1;
        }
        return 1;
    }
    if (val != IN_PRESS)
        return 1;
    /* the LFO held, else the one on the screen (tap a block, then tap destinations: user, 2026-11-20, a destination
     * alone used to do nothing and the Matrix looked frozen) */
    u32 i = (u32)c - MX_DST, l = u->mx_held >= 0 ? (u32)u->mx_held : u->lfo, t0 = first_track(u);
    if (c >= MX_RATE) { /* an LFO's rate: patched from the LFO held (else the one shown); never its own */
        u32 d = (u32)c - MX_RATE;
        if (d == l)
            return 1;
        s32 a = s->rmod[l][d] ? 0 : 50;
        s->rmod[l][d] = (s8)a;
        cfw_mod_touch();
        u->mx_patched = 1;
        u->lfo = (u8)l;
        u->mx_sel = a ? (u8)(MOD_TARGETS + 1 + d) : 0;
        u->mx_sel_l = (u8)l;
        return 1;
    }
    s32 a = s->amt[l][t0][i] ? 0 : 50;
    u->lfo = (u8)l;
    set_amt(u, s, i, a);
    u->mx_patched = 1;
    u->mx_sel = a ? (u8)(i + 1) : 0; /* the fader edits this route now */
    u->mx_sel_l = (u8)l;
    return 1;
}

/* ---- the select pads: the tracks being edited blink blue -------------------------------------------- */
#define BLINK_MS 250
#define SELECT_SIDE 3 /* side pad 3 = LED column 19 */
static const u8 led_blue[3] = {0x00, 0x28, 0xc0};

const u8 *cfw_lfo_led(u32 led)
{
    struct cfw_view *v = &cfw_ram.view;
    struct mod_ui *u = cfw_mod_ui();
    u32 row = led / LED_COLS;
    if (v->magic != VIEW_MAGIC || v->wmode != WMODE_LFO)
        return 0;
    if (u && led % LED_COLS < PAD_COLS && mx_on(u)) {
        const struct mod_save *s = cfw_mod_save_data();
        return s ? mx_led(u, s, row, led % LED_COLS) : 0;
    }
    if (led % LED_COLS != SELECT_COL)
        return 0;
    if (!u || !u->blink || u->bank || row >= MOD_TRACKS || !(u->focus & (1u << row)))
        return 0;
    return led_blue;
}

static void refresh_rows(void *ctrl, u32 rows)
{
    void *mode = PTR(ctrl, CTRL_MODE);
    if (!cfw_ptr_ok(mode) || U8(mode, MODE_BANK))
        return;
    for (u32 r = 0; r < MOD_TRACKS; r++)
        if (rows & (1u << r))
            VFN(mode, MODE_VT_SIDE_REFRESH, void, int, int, int)(mode, (int)r, SELECT_SIDE, 0);
}

/* every pass: while the panel is up the pads blink; when it is gone they go back to stock */
void cfw_lfo_blink(void *ctrl)
{
    struct cfw_view *v = &cfw_ram.view;
    struct mod_ui *u = cfw_mod_ui();
    if (!u)
        return;
    const struct mod_save *ms = cfw_mod_save_data();
    if (ms)
        mx_tick(ctrl, u, ms);
    void *bmode = PTR(ctrl, CTRL_MODE);
    u->bank = cfw_ptr_ok(bmode) && U8(bmode, MODE_BANK); /* for the LED hook: rows 1..8 are tracks 9..16 then */
    if (v->wmode != WMODE_LFO || !cfw_view_alive(v)) {
        if (u->lit) {
            u32 rows = u->lit;
            u->lit = 0;
            u->blink = 0;
            refresh_rows(ctrl, rows);
        }
        return;
    }
    u32 now = fw_millis, rows = u->lit;
    if (now - u->blink_ms >= BLINK_MS) {
        u->blink_ms = now;
        u->blink = !u->blink;
        rows |= u->focus;
    } else if (u->focus != u->lit) { /* another track: at once */
        rows |= u->focus;
    } else {
        return;
    }
    u->lit = u->focus;
    refresh_rows(ctrl, rows);
}

/* ---- drawing ------------------------------------------------------------------------------------- */
static char *put_hz(char *p, const struct mod_lfo *f) /* "1.25" or from 10 Hz "12.5" */
{
    u32 c = (u32)(cfw_lfo_hz(f->rate) * 100.0f + 0.5f);
    p = cfw_put_uint(p, c / 100);
    *p++ = '.';
    *p++ = (char)('0' + c / 10 % 10);
    if (c < 1000)
        *p++ = (char)('0' + c % 10);
    *p = 0;
    return p;
}

/* The LFO view (v3, as Start / End): the scope in an inset, the kit's left keys (LFO n, MAP), six value boxes.
 * Inside the inset: the LFO's name and the tracks being edited (left), what Map does next (right), the shape over two
 * cycles with a dot on the live position. A box is lit while it is the cell; taken: in the LFO's colour. */
static void draw_scope(const struct mod_lfo *f, u32 l, const struct mod_save *s, const struct mod_ui *u)
{
    u32 accent = lfo_rgb[l], dark = lfo_dark[l], phase, cyc;
    int cy = (SC_Y0 + 22 + SC_Y1 - 4) / 2, hh = (SC_Y1 - SC_Y0 - 26) / 2 - 6, depth = f->depth;
    cfw_lfo_where(l, &phase, &cyc);
    u32 c0 = cyc & ~1u;
    ui_rect(C_CARD, SC_X0 - 6, SC_Y0, SC_X1 + 6, SC_Y1, 6);
    dl(DL_SAVE_CONTEXT);
    dl(DL_SCISSOR_XY(SC_X0 - 5, SC_Y0 + 1));
    dl(DL_SCISSOR_SIZE(SC_W + 10, SC_Y1 - SC_Y0 - 2));
    /* the area under the curve, then the grid over it */
    dl(DL_COLOR_RGB(dark));
    for (int pass = 0; pass < 2; pass++) {
        if (pass) {
            dl(DL_COLOR_RGB(C_GRID));
            dl(DL_LINE_WIDTH(8));
            dl(DL_BEGIN(PRIM_LINES));
            dl(DL_VERTEX2F(SC_X0 * SUB, cy * SUB));
            dl(DL_VERTEX2F(SC_X1 * SUB, cy * SUB));
            vline((SC_X0 + SC_W / 2) * SUB, SC_Y0 + 22, SC_Y1);
            dl(DL_END);
            dl(DL_COLOR_RGB(accent));
            dl(DL_LINE_WIDTH(22));
        }
        dl(DL_BEGIN(pass ? PRIM_LINE_STRIP : PRIM_EDGE_STRIP_B));
        for (int x = 0; x <= SC_W; x += SC_STEP) {
            u32 t = (u32)x * 2u * 65536u / SC_W, c = c0 + (t >> 16); /* cycles, 16 bits of fraction */
            s32 w = cfw_lfo_sample(f, t << 16, c);
            dl(DL_VERTEX2F((SC_X0 + x) * SUB, scope_y(cy, hh, depth, w)));
        }
        dl(DL_END);
    }
    /* the dot: where the LFO is now, with a soft ring */
    {
        int x = (int)dot_x(phase, cyc) * SUB, y = scope_y(cy, hh, depth, cfw_lfo_sample(f, phase, cyc));
        dl(DL_COLOR_A(70));
        ui_dot(accent, x, y, 9 * SUB);
        dl(DL_COLOR_A(255));
        ui_dot(C_WHITE, x, y, 4 * SUB);
    }
    dl(DL_RESTORE_CONTEXT);
    /* the header: what Map does next, or how many parameters it moves on this track */
    u32 n = 0, hint = UI_SUB, ft = first_track(u);
    char b[28], *p = b;
    for (u32 i = 0; i < MOD_TARGETS; i++)
        n += s->amt[l][ft][i] != 0;
    if (u->held) {
        hint = accent;
        if (u->last >= 0) {
            s32 am = s->amt[l][ft][u->last];
            p = cfw_put_str(p, tgt_name[u->last]);
            p = cfw_put_str(p, "  ");
            if (am) {
                if (am < 0)
                    *p++ = '-';
                p = cfw_put_uint(p, (u32)(am < 0 ? -am : am));
            } else {
                p = cfw_put_str(p, "off");
            }
            *p = 0;
        } else {
            ui_put_s(p, "Touch a knob to map");
        }
    } else if (!n) {
        ui_put_s(p, "Hold Map + touch a knob");
    } else {
        p = cfw_put_uint(p, n);
        ui_put_s(p, n == 1 ? " target" : " targets");
    }
    ui_text(SC_X0 + 2, SC_Y0 + 5, UI_S, accent, 0, lfo_label[l]);
    ui_text(SC_X1 - 2, SC_Y0 + 5, UI_S, hint, OPT_RIGHTX, b);
}

static void draw_lfo(const struct mod_ui *u, const struct mod_save *s)
{
    const struct mod_lfo *f = &s->l[u->lfo];
    u32 accent = lfo_rgb[u->lfo];
    static const char *const lab[CELLS] = {"RATE", "SHAPE", "DEPTH", "SYNC", "RETRG", "POL"};
    static const char *const shape_short[LFO_SHAPES] = {"Sine", "Tri", "R Up", "R Dn", "Sqr", "Rand", "Drift"};
    char vb[CELLS][16];
    const char *val[CELLS], *unit[CELLS] = {0, 0, "%", 0, 0};
    for (u32 c = 0; c < CELLS; c++)
        val[c] = vb[c];
    if (f->sync) /* written out, not a loop over the cells: that one compiled to a jump table */
        ui_put_s(vb[0], div_name[f->div]);
    else
        put_hz(vb[0], f); /* (Hz: no room for the unit in a sixth of the screen) */
    ui_put_s(vb[1], shape_short[f->shape]);
    ui_put_u(vb[2], f->depth);
    ui_put_s(vb[3], f->sync ? "BPM" : "Free");
    u32 trg = cfw_trg_mask(s, u->lfo) & u->focus;
    ui_put_s(vb[4], trg && !(u->grab && u->cell == 4) ?
        (trg == u->focus ? (f->retrig ? "P+T" : "TRG") : "Mix") : f->retrig ? "Play" : "Off");
    ui_put_s(vb[5], f->polarity == LFO_UNI ? "Uni" : "Bi");
    /* the top key: the LFO shown (a press: the next); Shift held: "< LFO n", the one it steps back to (no hidden Shift
     * job: the control rules) */
    char back[8];
    ui_put_s(ui_put_s(back, "< "), lfo_label[(u->lfo + MOD_LFOS - 1) % MOD_LFOS]);
    ui_leftkeys(cfw_ram.view.shift & 1 ? back : lfo_label[u->lfo], "MAP", u->held ? 1 : 0, accent);
    draw_scope(f, u->lfo, s, u);
    cfw_v3_boxes(lab, val, unit, (s32)u->cell, u->grab ? accent : UI_SUB, CELLS);
    s32 q = rate_src(s, u->lfo);
    if (q >= 0) { /* another LFO moves this one's rate: a marker in its colour between RATE and the value */
        const int x = UI_LKEY_W + 4 + V3_SIX_PAD, y = 150 + 23;
        ui_rect(lfo_rgb[q], x, y + 3, x + 6, y + 9, 2);
        ui_text(x + 10, y, UI_S, lfo_rgb[q], 0, lfo_label[q]);
    }
}

/* The Matrix screen (user, 2026-11-20): the same map as the pads, using the whole screen (no left-key tiles; Back
 * leaves). Left, "LFO" over the four LFO blocks in their colours; right, the 15 cells laid out like the knobs, each in
 * its pair's colour, with the shown LFO's amount and a dot in the corner of every LFO patched there (the pads'
 * corners). Patch cables from each LFO block to every destination it moves: sagging curves, each a little different. */
#define MXC_X0 62 /* the cells */
#define MXC_Y0 30
#define MXC_W 51
#define MXC_H 62
#define MXL_X0 12 /* the LFO blocks */
#define MXL_X1 42
static const u32 grp_rgb[7] = {0x55555e, 0x8a6a10, 0x1f7a3c, 0x8a2a18, 0x2a46a0, 0x6a2c96, 0x1a7a7a};

static int moves_rate(const struct mod_save *s, u32 q)
{
    u32 any = 0;
    for (u32 d = 0; d < MOD_LFOS; d++)
        any |= (u8)s->rmod[q][d];
    return any != 0;
}

/* one cable: a cubic Bezier that hangs below the straight line, 8 segments (colour, width and alpha are set once per
 * LFO by the caller: every word counts, a busy Matrix went past the chip's 2048-word display list on hardware and
 * the screen went black, 2026-11-20) */
static void cable(int x0, int y0, int x1, int y1, int sag)
{
    dl(DL_BEGIN(PRIM_LINE_STRIP));
    float ax = (float)x0, ay = (float)y0, bx = (float)x0 + (float)(x1 - x0) * 0.35f, by = (float)y0 + (float)sag,
          cx = (float)x1 - (float)(x1 - x0) * 0.3f, cy = (float)y1 + (float)sag * 0.8f, ex = (float)x1, ey = (float)y1;
    for (int k = 0; k <= 8; k++) {
        float t = (float)k / 8.0f, m = 1.0f - t;
        float x = m * m * m * ax + 3.0f * m * m * t * bx + 3.0f * m * t * t * cx + t * t * t * ex;
        float y = m * m * m * ay + 3.0f * m * m * t * by + 3.0f * m * t * t * cy + t * t * t * ey;
        dl(DL_VERTEX2F((int)(x * SUB), (int)(y * SUB)));
    }
    dl(DL_END);
}

static void draw_matrix(const struct mod_ui *u, const struct mod_save *s)
{
    const struct mod_lfo *f = &s->l[u->lfo];
    u32 t = first_track(u);
    const s8 *amt = s->amt[u->lfo][t];
    char b[24];
    /* (no header row: the top bar reads "LFO" and the track, in its colour) */
    for (u32 l = 0; l < MOD_LFOS; l++) { /* the LFO blocks */
        int y0 = MXC_Y0 + (int)l * 46, on = l == u->lfo || (s8)l == u->mx_held;
        if (on)
            ui_rect(C_WHITE, MXL_X0 - 2, y0 - 2, MXL_X1 + 2, y0 + 44, 4);
        ui_rect(on ? lfo_rgb[l] : lfo_dark[l], MXL_X0, y0, MXL_X1, y0 + 42, 3);
        b[0] = (char)('1' + l), b[1] = 0;
        ui_text((MXL_X0 + MXL_X1) / 2, y0 + 12, UI_L, on ? 0x000000 : lfo_rgb[l], OPT_CENTERX, b);
    }
    for (u32 k = 0; k < NUM_KNOBS; k++) { /* the cells, as the knobs */
        int x0 = MXC_X0 + (int)(k % KNOB_COLS) * MXC_W, y0 = MXC_Y0 + (int)(k / KNOB_COLS) * MXC_H, x1 = x0 + MXC_W - 4, y1 = y0 + MXC_H - 4;
        s32 i = matrix_cell[k], a = i >= 0 ? amt[i] : 0;
        int israte = i < 0, touched = u->touch_cell == (s8)k, taken = touched && u->grab;
        if (touched)
            ui_rect(C_WHITE, x0 - 2, y0 - 2, x1 + 2, y1 + 2, 5);
        ui_rect(taken ? lfo_rgb[u->lfo] : israte ? C_CELL : grp_rgb[i / 2], x0, y0, x1, y1, 4);
        char *p = b;
        if (israte) {
            p = f->sync ? cfw_put_str(p, div_name[f->div]) : put_hz(p, f);
        } else if (a) {
            *p++ = a < 0 ? '-' : '+';
            p = cfw_put_uint(p, (u32)(a < 0 ? -a : a));
        }
        *p = 0;
        ui_text(x0 + 5, y0 + 5, UI_S, taken ? 0x000000 : C_WHITE, 0, matrix_name[k]);
        if (b[0])
            ui_text(x0 + 5, y0 + 20, UI_M, taken ? 0x000000 : C_WHITE, 0, b); /* (clear of the corner dots) */
        if (israte ? u->mx_sel > MOD_TARGETS : u->mx_sel == (u8)(i + 1)) { /* the route the pads' column 16 sets: framed,
                                                                            * with its amount as that column */
            u32 lc = lfo_rgb[u->mx_sel_l];
            s32 sa = *route(u, (struct mod_save *)s, t);
            int fx = x1 - 7, mid = (y0 + y1) / 2, hy = (y1 - y0) / 2 - 4, vy = mid - (sa > 50 ? 50 : sa < -50 ? -50 : sa) * hy / 50; /* (as the pads'
                                                                     * column: +-50 full; a knob goes to 100, the number shows it) */
            dl(DL_COLOR_RGB(lc));
            dl(DL_LINE_WIDTH(28));
            dl(DL_BEGIN(PRIM_LINE_STRIP));
            dl(DL_VERTEX2F(x0 * SUB, y0 * SUB));
            dl(DL_VERTEX2F(x1 * SUB, y0 * SUB));
            dl(DL_VERTEX2F(x1 * SUB, y1 * SUB));
            dl(DL_VERTEX2F(x0 * SUB, y1 * SUB));
            dl(DL_VERTEX2F(x0 * SUB, y0 * SUB));
            dl(DL_END);
            ui_rect(0x000000, fx - 3, mid - hy, fx + 3, mid + hy, 2);
            ui_rect(lc, fx - 2, sa >= 0 ? vy : mid, fx + 2, sa >= 0 ? mid : vy, 1);
        }
        for (u32 l = 0; l < MOD_LFOS; l++) /* every LFO patched here: a dot in its corner (as on the pads; Rate: the
                                            * corner of each LFO whose rate is moved) */
            if (israte ? rate_src(s, l) >= 0 : s->amt[l][t][i]) {
                ui_dot(lfo_rgb[l], ((l & 1) ? x1 - 6 : x1 - 16) * SUB, ((l & 2) ? y1 - 6 : y1 - 16) * SUB, 56);
            }
    }
    for (u32 n = 0; n < MOD_LFOS; n++) { /* the cables: the shown LFO's last, on top and brighter */
        u32 l = (u->lfo + 1 + n) % MOD_LFOS;
        dl(DL_COLOR_A(l == u->lfo ? 255u : 120u));
        dl(DL_COLOR_RGB(lfo_rgb[l]));
        dl(DL_LINE_WIDTH(26));
        for (int pass = 0; pass < 2; pass++) { /* the cables, then their plugs (one POINTS run) */
            if (pass) {
                dl(DL_POINT_SIZE(48));
                dl(DL_BEGIN(PRIM_POINTS));
            }
            for (u32 k = 0; k < NUM_KNOBS; k++) {
                s32 i = matrix_cell[k];
                if (i < 0 ? !moves_rate(s, l) : !s->amt[l][t][i])
                    continue;
                int cx = MXC_X0 + (int)(k % KNOB_COLS) * MXC_W + 2, cy = MXC_Y0 + (int)(k / KNOB_COLS) * MXC_H + 14 + (int)l * 7;
                int sag = 12 + (int)((l * 7u + (u32)i * 13u) % 15u); /* each cable hangs a little differently */
                if (pass)
                    dl(DL_VERTEX2F(cx * SUB, cy * SUB));
                else
                    cable(MXL_X1, MXC_Y0 + (int)l * 46 + 21, cx, cy, sag);
            }
            if (pass)
                dl(DL_END);
        }
    }
    dl(DL_COLOR_A(255u));
}

int cfw_lfo_render(void *w)
{
    struct mod_ui *u = cfw_mod_ui();
    struct mod_save *s = cfw_mod_save_data();
    (void)w;
    ui_begin(UI_PANEL | UI_BG);
    if (u && s) {
        if (u->view == VIEW_MATRIX)
            draw_matrix(u, s);
        else
            draw_lfo(u, s);
    }
    ui_end();
    return 0;
}
