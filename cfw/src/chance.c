/* Chance pairs (user, 2026-12-01; redesigned 2026-12-05): up to three chance / action pairs on a trig, each rolling on
 * its own (cfw_chance_more). Pair 1 is stock's Chance / Action (params 18 / 19); pairs 2 and 3 (8 actions each) and
 * lock-only live inside the step itself (layout.h STEP_CX2 / MASK_CX*: 18 bits, cfw_cx_get), so stock's copy,
 * paste, clear, undo, variations and pattern files carry them with the trig (user, 2026-12-02); its step clipboard keeps
 * params 0..20 only, hooks.c carries them across. The first non-empty condition always sits in stock's Chance: edits
 * are compacted. A new trig has none. Playback: hooks.c cfw_chance_dec (stock's
 * decision, then 2 and 3 with stock's own function); a trig with an entry whose Chance is Always (lock-only, or
 * condition 1 set to Always by stock's knob or Randomize) is read as CX_MARK, so it is decided too (stock decides only
 * a Chance that isn't Always).
 *
 * The Chance page (knob 4): three chance / action pairs; Shift + PAIR and the encoder pick the one the page shows
 * (pages.c, the control rules), knob 4 and the encoder edit it on the held trigs (else every trig of the selected
 * tracks). */
#include "jam.h"
#include "ui.h"

#define CX_CORE 1
#define CX_UI 1
extern char fw_app_obj[];
extern u32 fw_chance(void *st, u32 c, void *data); /* stock: the trig plays (c = a Chance option, data its play data) */

/* stock's Chance values (SP_CHANCE): 0 Always, 1..9 = 90% .. 10%, Group, then Play a | Skip b and Skip a | Play b
 * (a, b = 1..4: 16 each) */
#define CH_GROUP 10
#define CH_PLAY 11
#define CH_SKIP 27
/* an action index (pairs 2 / 3) as stock's value: a sample track's 8 (stock's without Rnd Microtune, Rnd Sample End),
 * bank 2's own 7 (7 = none) */
static const u8 act_s[8] = {0, 1, 2, 3, 5, 6, 7, 9};
static u32 act_val(u32 t, u32 i) { return t < MOD_TRACKS ? act_s[i & 7] : i < 7 ? i : 0; }
#if CX_CORE
/* an action index's name (the Chance page's box, pages.c) */
const char *cfw_act_name(u32 bank2, u32 i)
{
    return bank2 ? fw_action_names2[act_val(MOD_TRACKS, i)] : fw_action_names[act_val(0, i)];
}

/* a trig's pairs 2 / 3 and lock-only, from its step's own bytes: lock-only is mask bit 28 (MASK_CXTL); the pairs are
 * one number P = pair 2 + 344 x pair 3 (a pair: condition + 43 x action index), kept as P + 255 in the byte (STEP_CX2,
 * bits 0..7) and mask bits 21..27, 29, 30 (bits 8..16), so a pair always sets a mask bit stock never does: stock's junk
 * in the byte alone (layout.h) reads as no pairs (2026-12-13; before, it read as conditions 2 / 3 on the hardware) */
#define CX_PAIR (CHANCES * 8)
#define CX_OFF 255u
static u32 mask_of(const u8 *b) { return b[STEP_MASK] | b[STEP_MASK + 1] << 8 | b[STEP_MASK + 2] << 16 | (u32)b[STEP_MASK + 3] << 24; }
u32 cfw_cx_get(const void *st, u8 *c)
{
    const u8 *b = st;
    u32 m = mask_of(b), n = b[STEP_CX2] | (m >> 13 & 0x7f00) | (m >> 14 & 0x18000), p = n - CX_OFF;
    if (n <= CX_OFF || p >= CX_PAIR * CX_PAIR) /* (none, stock's junk, or past the list: a damaged step) */
        p = 0;
    u32 p2 = p % CX_PAIR, p3 = p / CX_PAIR;
    c[1] = (u8)(p2 % CHANCES), c[2] = (u8)(p3 % CHANCES), c[3] = !!(m & MASK_CXTL), c[4] = (u8)(p2 / CHANCES),
    c[5] = (u8)(p3 / CHANCES);
    return c[1] | c[2] | c[3] | c[4] | c[5];
}

/* ... and set from c[1..5] (conditions below 43, actions below 8; under the edit lock: the audio interrupt reads them;
 * the mask's top bytes hold the trig bit and stock's lock bits 16..20 too) */
void cfw_cx_put(void *st, const u8 *c)
{
    u8 *b = st;
    u32 p = c[1] + CHANCES * c[4] + CX_PAIR * (c[2] + CHANCES * (u32)c[5]), n = p ? p + CX_OFF : 0;
    cfw_edit_lock();
    if (!p && cfw_gate_of(b)) {
        b[STEP_MASK + 3] = (u8)((b[STEP_MASK + 3] & ~(MASK_CXTL >> 24)) | (c[3] ? MASK_CXTL >> 24 : 0));
        cfw_edit_unlock();
        return;
    }
    u32 m = (mask_of(b) & ~MASK_CXALL) | (n << 13 & 0x0fe00000) | (n << 14 & 0x60000000) | (c[3] ? MASK_CXTL : 0);
    b[STEP_CX2] = (u8)n, b[STEP_MASK + 2] = (u8)(m >> 16), b[STEP_MASK + 3] = (u8)(m >> 24);
    cfw_edit_unlock();
}

/* a step pad of track t (column col of its page on the grid) is a lock-only trig: dim (colors.c) */
int cfw_cx_lock_pad(u32 t, u32 col)
{
    char *ctrl = fw_app_obj + APP_CTRL, *pv = PTR(ctrl + CTRL_SEL, SEL_PVIEW);
    u32 k = t < NUM_TRACKS ? col + U32(ctrl, CTRL_TRACK_PAGE + 4 * t) * PAD_COLS : NUM_STEPS;
    const u8 *st = (u8 *)pv + BUF_STEP0 + t * BUF_TRACK_STRIDE + k * BUF_STEP_SIZE;
    return k < NUM_STEPS && cfw_ptr_ok(pv) && (mask_of(st) & (MASK_CXTL | 1u << 31)) == (MASK_CXTL | 1u << 31);
}

/* the sequencer reads a playing trig's Chance: a trig with pairs 2 / 3 or lock-only gets CX_MARK when its Chance is
 * Always (hooks.c; fw_chance treats the mark as pass, then cfw_chance_more decides) */
u32 cfw_chance_tl(void *st)
{
    u8 c[6];
    return cfw_cx_get(st, c) != 0;
}

/* playback (the audio interrupt): stock's decision r for pair 1 (hooks.c), then pairs 2 and 3, each on its own (user,
 * 2026-12-05): the trig plays if a passing pair's action is Play Step, or any pair has a Rnd action (as stock: a Rnd
 * action always plays the trig, its chance decides the randomizing); which pairs passed is kept for the Action getter
 * and the randomizer (cfw_chance_act / _rmod). A lock-only trig never plays: when it would, its locks go to its track's
 * sounding voice. */
u32 cfw_chance_more(void *st, void *data, u32 r)
{
    struct cfw_view *w = &cfw_ram.view;
    u8 c[6];
    w->cx_st = 0;
    if (!cfw_cx_get(st, c))
        return r;
    void *seq = PTR(fw_app_obj, APP_SEQ_PTR);
    char *buf = cfw_ptr_ok(seq) && cfw_ptr_ok(*(void **)seq) ? VFN(seq, SEQ_VT_PLAY_BUF, char *)(seq) : 0;
    u32 t = buf ? (u32)((char *)st - buf - BUF_STEP0) / BUF_TRACK_STRIDE : NUM_TRACKS; /* (its track in the buffer) */
    s16 a1 = 0;
    VFN(st, STEP_VT_GET_PARAM, u32, u32, s16 *)(st, SP_ACTION, &a1);
    u32 a2 = act_val(t, c[4]), a3 = act_val(t, c[5]), /* (a pair with an action and no condition: Always) */
        p2 = c[1] ? fw_chance(st, c[1], data) & 0xff : a2 != 0, p3 = c[2] ? fw_chance(st, c[2], data) & 0xff : a3 != 0,
        plays = r || a1 || p2 || a2 || p3 || a3;
    /* Bank 2 applies locked controllers through the ordinary randomizer.
     * Give it the same per-pair decisions as a note for this call only.
     * Sample locks use their stored values directly. */
    w->cx_pass = (u8)(!!r | p2 << 1 | p3 << 2), w->cx_a[0] = (u8)a2, w->cx_a[1] = (u8)a3, w->cx_st = st;
    if (c[3]) {
        if (plays && t < NUM_TRACKS)
            cfw_mod_lock(t, st, data, buf); /* (t < NUM_TRACKS: buf is there) */
        w->cx_st = 0;
        return 0;
    }
    return plays;
}

/* this trig's decision (cx_*), while the step still has pairs 2 / 3: stock decides a trig only when its Chance is set or
 * it has them, so a trig whose pairs were cleared since is not decided again and its old decision must not count */
static const struct cfw_view *dec_of(const void *st)
{
    const struct cfw_view *w = &cfw_ram.view;
    u8 c[6];
    return w->cx_st == st && cfw_cx_get(st, c) ? w : 0;
}

/* the sequencer reads the trig's Action (stock: after the decision; a non-zero one always plays it): pair 1's only when
 * pair 1 passed (another pair may be why it plays) */
u32 cfw_chance_act(void *st, u32 v)
{
    /* cfw_chance_more already sent the locks. A nonzero Rnd action
     * would make the sequencer trigger a note and send them again. */
    if (mask_of(st) & MASK_CXTL)
        return 0;
    const struct cfw_view *w = dec_of(st);
    return w && !(w->cx_pass & 1) ? 0 : v;
}

/* the randomizer modulator (stock's Rnd actions, read with every parameter of a playing trig; stock reads the action
 * from the step's own param 19, the live Randomize amount at mod + 0x30): each passing pair's action once (param 19
 * and its lock bit, mask bit 19, set to it for the call), the amount once at the end */
static u32 pair_act(const struct cfw_view *w, u32 k) { return w->cx_pass >> (k + 1) & 1 ? w->cx_a[k] : 0; }
s32 cfw_chance_rmod(void *mod, void *st, u32 idx, s32 v, u32 passed)
{
    const struct cfw_view *w = dec_of(st);
    if (!w)
        return fw_rnd_mod(mod, st, idx, v, passed);
    u8 *b = st, ka = b[STEP_ACT], km = b[STEP_MASK + 2];
    u32 amt = U32(mod, RND_AMOUNT);
    U32(mod, RND_AMOUNT) = 0;
    if (w->cx_pass & 1) /* pair 1: the step's own action */
        v = fw_rnd_mod(mod, st, idx, v, 1);
    for (u32 k = 0, a; k < 2; k++)
        if ((a = pair_act(w, k))) {
            b[STEP_ACT] = (u8)a, b[STEP_MASK + 2] = km | 8;
            v = fw_rnd_mod(mod, st, idx, v, 1);
        }
    b[STEP_ACT] = ka, b[STEP_MASK + 2] = km;
    U32(mod, RND_AMOUNT) = amt;
    return fw_rnd_mod(mod, st, idx, v, 0); /* (the live Randomize amount, no action) */
}
u32 cfw_chance_raff(void *mod, void *st, u32 idx)
{
    const struct cfw_view *w = dec_of(st);
    u32 r = fw_rnd_aff(mod, st, idx);
    if (r || !w)
        return r;
    u8 *b = st, ka = b[STEP_ACT], km = b[STEP_MASK + 2];
    for (u32 k = 0, a; k < 2 && !r; k++)
        if ((a = pair_act(w, k))) {
            b[STEP_ACT] = (u8)a, b[STEP_MASK + 2] = km | 8;
            r = fw_rnd_aff(mod, st, idx);
        }
    b[STEP_ACT] = ka, b[STEP_MASK + 2] = km;
    return r;
}

/* the steps an edit goes to: the held trigs (the selection's pairs), else every step of the selected tracks, else of the
 * knob pages' track; cb per step, in pair / step order (fill.c, pages.c too: resident on the K66). The selection is
 * ctrl + CTRL_SEL: stock's Fill object holds the same pointer (FUN_600f2dcc), and SEL_PVIEW is set with the controller's
 * pattern view (FUN_600d00ac) */
void cfw_sel_each(void (*cb)(void *trk, void *st, u32 t, u32 k, void *arg), void *arg)
{
    void *ctrl = fw_app_obj + APP_CTRL, *sel = (char *)ctrl + CTRL_SEL, *pv = PTR(sel, SEL_PVIEW);
    const s8 *pairs = PTR(sel, SEL_PAIRS);
    u32 np = cfw_ptr_ok(pairs) ? U32(pairs, PAIRS_COUNT) : 0, mask = U32(sel, SEL_TRACKS) & 0xffffu;
    if (!cfw_ptr_ok(pv))
        return;
    if (!np && !mask && cfw_pages_track() < NUM_TRACKS) /* (stock clears the selection when steps are tapped) */
        mask = 1u << cfw_pages_track();
    for (u32 i = 0; i < (np ? np : NUM_TRACKS * NUM_STEPS) && i < PAIRS_MAX; i++) {
        u32 t = np ? (u32)pairs[2 * i] : i / NUM_STEPS, k = np ? (u32)pairs[2 * i + 1] : i % NUM_STEPS;
        if (t >= NUM_TRACKS || k >= NUM_STEPS || (!np && !(mask >> t & 1)))
            continue;
        void *trk = VFN(pv, PV_VT_TRACK, void *, int)(pv, (int)t);
        void *st = cfw_ptr_ok(trk) && k < VFN(trk, TRACK_VT_LEN, u32)(trk) ? VFN(trk, TRACK_VT_STEP, void *, int)(trk, (int)k) : 0;
        if (cfw_ptr_ok(st))
            cb(trk, st, t, k, arg);
    }
}

#endif /* CX_CORE */

#if CX_UI

/* the trigs (steps on) of cfw_sel_each: fn per trig; the first and the count kept */
struct trigs { void (*fn)(void *st, void *arg); void *arg, *first; u32 n; };
static void trig_of(void *trk, void *st, u32 t, u32 k, void *arg)
{
    struct trigs *x = arg;
    (void)trk, (void)t, (void)k;
    if (!cfw_step_on(st))
        return;
    if (!x->n++)
        x->first = st;
    if (x->fn)
        x->fn(st, x->arg);
}

/* a trig's three pairs: c[0] condition 1 (stock's Chance), c[1..5] as cfw_cx_get, c[6] action 1 (stock's value), c[7]
 * its track is bank 2's (action names, indexes) */
static void get_all(void *st, u32 bank2, u8 *c)
{
    __builtin_assume(st != 0); /* (a trig trig_of found on) */
    s16 v = 0, a = 0;
    VFN(st, STEP_VT_GET_PARAM, u32, u32, s16 *)(st, SP_CHANCE, &v);
    VFN(st, STEP_VT_GET_PARAM, u32, u32, s16 *)(st, SP_ACTION, &a);
    c[0] = (u8)(v > 0 && v < CHANCES ? v : 0), c[6] = (u8)(a > 0 && a < 10 ? a : 0), c[7] = (u8)bank2;
    cfw_cx_get(st, c);
}

struct set { u32 pair, row, b2; s32 d; u32 at; };
static void set_pair(void *st, void *arg)
{
    if (cfw_gate_of(st))
        return;
    struct set *x = arg;
    u32 b2 = x->b2;
    u8 c[8];
    get_all(st, b2, c);
    u8 *v = x->row ? &c[3 + x->pair] : &c[x->pair]; /* (pair 2: c[1] / c[4], pair 3: c[2] / c[5]) */
    s32 n = (s32)*v + x->d, hi = x->row ? (b2 ? 6 : 7) : CHANCES - 1; /* (actions: indexes, bank 2 0..6) */
    *v = (u8)(n < 0 ? 0 : n > hi ? hi : n);
    /* compacted: a pair with a condition or an action moves forward into an empty one (pair 1: stock's own) */
    u32 at = x->pair, gone = !c[x->pair] && !c[3 + x->pair]; /* where the edited pair ends up (the boxes follow it) */
    if (!c[1] && !c[4] && (c[2] || c[5]))
        c[1] = c[2], c[4] = c[5], c[2] = c[5] = 0, at -= at == 2;
    cfw_edit_lock(); /* (pair 1 and the rest in one go: the audio interrupt never sees a pair twice; it nests) */
    if (!c[0] && !c[6] && (c[1] || c[4])) {
        VFN(st, STEP_VT_SET_PARAM, void, u32, s32)(st, SP_CHANCE, c[1]);
        VFN(st, STEP_VT_SET_PARAM, void, u32, s32)(st, SP_ACTION, (s32)act_val(b2 ? MOD_TRACKS : 0, c[4]));
        c[1] = c[2], c[4] = c[5], c[2] = c[5] = 0, at--;
    }
    x->at = gone ? 1u + (c[1] || c[4]) : at; /* (emptied: the first empty pair after the others) */
    cfw_cx_put(st, c);
    cfw_edit_unlock();
}

/* a trigless lock trig (user, 2026-12-07: Elektron-style p-locks): a step pad held and the encoder clicked -> its trig
 * becomes a lock trig (lock-only: its locks change the track's sounding voice, no note; a fifth as bright, colors.c) or
 * a trig again; on an empty step, the trig stock placed on the press. The held pad's release keeps it (hooks.c taken()).
 * Hold + knob is stock's lock (an empty step: a playing trig with it). *held: pages.c's step pad down + 1 */
static int hold_input(void *app, u8 *held, u32 kind, u32 id, u32 val)
{
    void *ctrl = (char *)app + APP_CTRL;
    if (kind == IN_PAD) {
        if (val == IN_PRESS && !*held && id / LED_COLS < PAD_ROWS && id % LED_COLS < PAD_COLS && cfw_is_step_grid(PTR(ctrl, CTRL_MODE)))
            *held = (u8)(id + 1);
        else if (val == IN_RELEASE && *held == id + 1)
            *held = 0;
        return 0; /* (stock's) */
    }
    if (!*held) /* (the encoder click: the Menu) */
        return 0;
    void *st = cfw_pad_step(app, *held - 1u);
    if (val == IN_PRESS && cfw_step_on(st)) {
        u8 c[6];
        cfw_edit_begin(ctrl, "Lock Trig");
        cfw_cx_get(st, c);
        c[3] ^= 1;
        cfw_cx_put(st, c);
        cfw_refresh_pads(ctrl);
        cfw_toast(c[3] ? "P-Lock added" : "P-Lock off");
    }
    return 1; /* (the click's press and release: not the Menu) */
}

/* the Chance page (knob 4; user, 2026-12-05): its two boxes show pair *ed + 1 (Shift + PAIR: pages.c); pair 1 is
 * stock's own (its knob and encoder edit it); pairs 2 / 3: knob 4 and the encoder edit the row *slot (0 the chance,
 * 1 the action) of the held trigs (else every trig of the selected tracks) */
int cfw_chance_input(void *app, u8 *ed, u8 *slot, u32 kind, u32 id, u32 val)
{
    if (kind & 0x80) /* every step pad and encoder click (pages.c): the lock trig; ed = its held pad */
        return hold_input(app, ed, kind & 0x7f, id, val);
    if (!*ed || !((kind == IN_KNOB && id == 4) || kind == IN_ENC))
        return 0; /* (pair 1: stock's) */
    void *ctrl = (char *)app + APP_CTRL, *mode = PTR(ctrl, CTRL_MODE);
    struct set a = {*ed, *slot & 1u, cfw_ptr_ok(mode) && U8(mode, MODE_BANK), (s32)val, *ed};
    const char *pairs = PTR((char *)ctrl + CTRL_SEL, SEL_PAIRS);
    struct mod_ui *u = cfw_mod_ui();
    struct trigs x = {0, &a, 0, 0};
    cfw_sel_each(trig_of, &x);
    if (!x.n) /* (no trig: no undo step, nothing to save) */
        return 1;
    if (!u || fw_millis - u->cx_ms > GESTURE_MS) /* (one undo step per gesture) */
        cfw_edit_begin(ctrl, "Chance");
    else
        CFW_DIRTY(ctrl, A);
    if (u)
        u->cx_ms = fw_millis;
    x.fn = set_pair;
    cfw_sel_each(trig_of, &x);
    *ed = (u8)a.at; /* (a pair moved forward into an empty one: the boxes with it, the next detent edits it again) */
    if (cfw_ptr_ok(mode) && cfw_ptr_ok(pairs) && U32(pairs, PAIRS_COUNT)) /* held trigs edited: their release keeps them (as */
        U8(mode, MODE_HELD_EDITED) = 1;                                /* after a knob turn; else stock deletes them) */
    return 1;
}

/* the held trig's (else the track's first trig's) pairs: c[8] as get_all; the number of trigs an edit goes to */
u32 cfw_chance_peek(void *app, u8 *c)
{
    void *mode = PTR((char *)app + APP_CTRL, CTRL_MODE);
    struct trigs x = {0, 0, 0, 0};
    cfw_sel_each(trig_of, &x);
    cfw_zero(c, 8);
    if (x.n)
        get_all(x.first, cfw_ptr_ok(mode) && U8(mode, MODE_BANK), c);
    return x.n;
}
#endif /* CX_UI */
