/* Keep whole tracks through Perform transitions. Stock's Perform pad
 * groups tracks sharing one MIDI channel. Use the single-track setter. */
#include "jam.h"
extern char fw_app_obj[];
#define CTRL_PERFORM (CTRL_MODE + 0x24)
extern void fw_in_button(void *l, u32 a, u32 b, u32 c);
extern void fw_sel_track(void *sel, u32 track, int on);
extern void fw_sel_footer(void *ctrl);
extern void fw_trigger_step(void *step, void *ctx, void *event);

static int performing(void *ctrl)
{
    void *mode = PTR(ctrl, CTRL_MODE);
    return cfw_ptr_ok(mode) && mode == PTR(ctrl, CTRL_PERFORM);
}

static int keyboard(void *ctrl)
{
    void *grid = PTR(ctrl, CTRL_STEP_MODE);
    return !cfw_ptr_ok(grid) || U8(grid, 0x18);
}

static void refresh(void *ctrl)
{
    fw_sel_footer(ctrl);
    cfw_refresh_side(PTR(ctrl, CTRL_MODE));
}

int cfw_jam_select(void *l, u32 pad, u32 action)
{
    if (pad >= LED_COLS * PAD_ROWS || pad % LED_COLS != 19)
        return 0;
    struct jam *j = cfw_jam_state();
    if (!j)
        return 0;
    u32 bit = 1u << (pad / LED_COLS);
    if (action != IN_PRESS) {
        int ours = !!(j->selected_down & bit);
        if (action == IN_RELEASE)
            j->selected_down &= (u8)~bit;
        return ours;
    }
    u8 *ctrl = (u8 *)l - APP_LISTENER + APP_CTRL, *sel = ctrl + CTRL_SEL;
    if (!performing(ctrl) || keyboard(ctrl) || U8(l, LISTENER_SHIFT) || !U8(sel, SEL_SYNTH_BANK))
        return 0;
    j->selected_down |= (u8)bit;
    u32 t = 8 + pad / LED_COLS;
    fw_sel_track(sel, t, !(U32(sel, SEL_TRACKS) >> t & 1));
    j->loop_priority = j->classic ? 0 : (u8)(U32(sel, SEL_TRACKS) >> 8);
    refresh(ctrl);
    return 1;
}

static void auto_arm(struct jam *j, void *app, void *grid);

void cfw_jam_button(void *l, u32 a, u32 b, u32 c)
{
    u8 *ctrl = (u8 *)l - APP_LISTENER + APP_CTRL, *sel = ctrl + CTRL_SEL;
    if (a == BTN_PLAY) {
        /* A quick Stop/Play can fit between foreground ticks. Sample
         * transport before stock handles this press, even in Perform. */
        struct jam *j = cfw_jam_state();
        if (j)
            auto_arm(j, (u8 *)l - APP_LISTENER, PTR(ctrl, CTRL_STEP_MODE));
        fw_in_button(l, a, b, c);
        return;
    }
    void *before = PTR(ctrl, CTRL_MODE);
    u32 bank = !!U8(sel, SEL_SYNTH_BANK), rows = U32(sel, SEL_TRACKS) >> (8 * bank) & 255;
    int was = performing(ctrl);
    fw_in_button(l, a, b, c);
    struct jam *j = cfw_jam_state();
    if (!j || j->clear_selection || !rows || bank != !!U8(sel, SEL_SYNTH_BANK) || U32(sel, SEL_TRACKS) || U8(l, LISTENER_SHIFT))
        return;
    if (!(was && PTR(ctrl, CTRL_MODE) == PTR(ctrl, CTRL_STEP_MODE)) &&
        !(before == PTR(ctrl, CTRL_STEP_MODE) && performing(ctrl)))
        return;
    if (keyboard(ctrl) || (was && bank != !!U8(PTR(ctrl, CTRL_STEP_MODE), MODE_BANK)))
        return;
    for (u32 r = 0; r < PAD_ROWS; r++)
        if (rows >> r & 1)
            fw_sel_track(sel, 8 * bank + r, 1);
    refresh(ctrl);
}


/* One held scene pad at a time. Low byte = preset + 1, next byte = the
 * selected MIDI rows. A single aligned store publishes the whole gesture.
 * Only the audio thread touches the voices. */
static const struct echo_pad {
    u8 ticks, repeats, gain;
    s8 pitch;
    const char *label;
} echo[16] = {
    {24,3,70,0,"Echo 1/16"}, {48,3,65,0,"Echo 1/8"}, {72,3,60,0,"Echo 3/16"}, {96,3,60,0,"Echo 1/4"},
    {32,4,65,0,"Echo 1/8T"}, {16,4,70,0,"Echo 1/16T"}, {12,6,85,0,"Echo 1/32"}, {144,2,55,0,"Echo 3/8"},
    {48,3,70,12,"Echo Oct Up"}, {48,3,70,-12,"Echo Oct Down"}, {72,4,70,7,"Echo Fifth"}, {24,4,80,12,"Echo Oct PingPong"},
    {24,6,85,1,"Echo Rise"}, {24,6,85,-1,"Echo Fall"}, {48,4,125,0,"Echo Swell"}, {24,8,80,5,"Echo Fourth"}
};

/* A controller belongs to a port and channel. Skip ambiguous destinations
 * if another track on that channel was heard outside the selection. */
enum { TRI, RISE, FALL, SQUARE, HOLD, ONCE };
static const u8 watch[] = {74, 1, 10, 71, 7};
static const u8 neutral[] = {127, 0, 64, 0, 100};
static const struct motion_pad {
    u16 ticks;
    u8 index, shape, lo, hi;
    const char *label;
} motion[16] = {
    {24,0,TRI,20,120,"Cutoff 1/16"}, {48,0,TRI,20,120,"Cutoff 1/8"},
    {96,0,TRI,10,127,"Cutoff 1/4"}, {192,0,TRI,10,127,"Cutoff 1/2"},
    {384,0,RISE,0,127,"Cutoff Up"}, {384,0,FALL,0,127,"Cutoff Down"},
    {24,0,HOLD,10,127,"Cutoff S&H 1/16"}, {48,0,HOLD,10,127,"Cutoff S&H 1/8"},
    {96,1,TRI,0,127,"Mod Wheel 1/4"}, {768,1,ONCE,0,127,"Mod Swell"},
    {48,2,SQUARE,0,127,"Pan PingPong"}, {384,2,TRI,0,127,"Auto Pan"},
    {96,3,TRI,10,110,"Resonance 1/4"}, {12,0,SQUARE,15,127,"Filter Gate"},
    {48,4,TRI,40,127,"Tremolo"}, {48,3,HOLD,10,110,"Resonance S&H"}
};

/* Keep external values even during a gesture. Generated CCs bypass this
 * observer. Zero means unknown. MIDI value 127 is stored as 128. */
void cfw_jam_cc(u32 ch, u32 cc, u32 value)
{
    struct jam *j = cfw_jam_state();
    if (j && ch < 32)
        for (u32 i = 0; i < sizeof watch; i++)
            if (watch[i] == cc)
                j->last[ch][i] = (u8)(value + 1);
}

static u32 motion_value(const struct motion_pad *p, u32 dt, u32 beat)
{
    u32 len = beat * p->ticks / 96;
    if (!len)
        return p->lo;
    u32 phase = (dt % len) * 256 / len;
    switch (p->shape) {
    case TRI: phase = (phase < 128 ? phase : 255 - phase) * 2; break;
    case FALL: phase = 255 - phase; break;
    case SQUARE: phase = phase < 128 ? 0 : 255; break;
    case HOLD: phase = ((dt / len + 1) * 2654435761u) >> 24; break;
    case ONCE: if (dt >= len) phase = 255; break;
    }
    return p->lo + (phase * (p->hi - p->lo) + 127) / 255;
}

static void restore_cc(struct jam *j, u32 keep)
{
    if (!j->sent)
        return;
    u32 idx = motion[(j->active & 255) - 17].index;
    for (u32 drop = j->sent & ~keep; drop; drop &= drop - 1) {
        u32 ch = (u32)__builtin_ctz(drop), old = j->last[ch][idx];
        cfw_jam_send(ch, 6, watch[idx], old ? old - 1 : neutral[idx]);
    }
    j->sent &= keep;
}

static u32 routes(const struct jam *j, u32 selection)
{
    u32 yes = 0, no = 0;
    for (u32 r = 0; r < 8; r++) {
        u32 ch = j->dest[r] - 1u;
        if (ch >= 32)
            continue;
        if (selection >> (8 + r) & 1)
            yes |= 1u << ch;
        else
            no |= 1u << ch;
    }
    return yes & ~no;
}

static void move_cc(struct jam *j, u32 k, u32 now, u32 beat)
{
    u32 yes = routes(j, j->active);
    restore_cc(j, yes);
    const struct motion_pad *p = motion + k;
    if (!yes || (p->shape != SQUARE && p->shape != HOLD && (s32)(now - j->next) < 0))
        return;
    u32 value = motion_value(p, now - j->start, beat);
    /* At most four MIDI controllers per port. Continuous curves update
     * at most once per five blocks at 44.1 kHz. Restoration has no dependency on a note queue. */
    u32 count[2] = {0, 0};
    for (u32 left = yes; left; left &= left - 1) {
        u32 ch = (u32)__builtin_ctz(left);
        if (count[ch >> 4]++ >= 4 || ((j->sent >> ch & 1) && value == j->value))
            continue;
        cfw_jam_send(ch, 6, watch[p->index], value);
        j->sent |= 1u << ch;
    }
    j->value = (u8)value;
    j->next = now + (beat / 48 > 530 ? beat / 48 : 530);
}

int cfw_jam_pad(void *l, u32 pad, u32 action)
{
    u32 col = pad % LED_COLS;
    if (pad < LED_COLS * PAD_ROWS && action == IN_PRESS && !(cfw_ram.view.shift & 1) && (col < 16 || col == 18)) {
        struct jam *state = cfw_jam_state();
        void *grid = PTR((u8 *)l - APP_LISTENER + APP_CTRL, CTRL_MODE);
        if (state && state->pulse.state && cfw_is_step_grid(grid) && !U8(grid, 0x18)) {
            u32 row = pad / LED_COLS + (U8(grid, MODE_BANK) ? 8u : 0u);
            if (state->pulse.track != row && !(state->pulse.state == 1 && state->avoid_src == row + 1))
                goto ordinary;
            if (state->pulse.state == 1) {
                state->pulse.state = 0;
                cfw_toast("Pulses off");
                cfw_colors_refresh_pads();
            } else
                state->pulse.state = 2; /* a new destination needs fresh confirmation */
        }
    }
ordinary:
    if (pad >= LED_COLS * PAD_ROWS || col < 10 || col > 15)
        return 0;
    struct jam *j = cfw_jam_state();
    if (!j)
        return 0;
    u32 k = (col - 10) * 8 + pad / LED_COLS;
    u32 bit = 1u << (k & 31);
    if (action != IN_PRESS && ((k < 32 ? j->held : j->loop_down) & bit)) {
        if (action == IN_RELEASE) {
            if (k < 32)
                j->held &= ~bit;
            else
                j->loop_down &= (u16)~bit;
            if ((j->request & 255) == k + 1)
                j->request = 0;
        }
        return 1;
    }
    u8 *ctrl = (u8 *)l - APP_LISTENER + APP_CTRL, *sel = ctrl + CTRL_SEL;
    u32 rows = U32(sel, SEL_TRACKS) >> 8 & 255;
    if (j->classic || action != IN_PRESS || !rows || !performing(ctrl) || keyboard(ctrl) || !U8(sel, SEL_SYNTH_BANK) || U8(l, LISTENER_SHIFT))
        return 0;
    /* A refused Motion press takes over from the previous pad but must
     * never arm a sweep for a route discovered later in the hold. */
    int refused = k >= 16 && k < 32 && !routes(j, rows << 8);
    if (k < 32)
        j->held |= bit;
    else
        j->loop_down |= (u16)bit;
    j->request = refused ? 0 : (++j->serial << 16) | (rows << 8) | (k + 1);
    cfw_toast(k >= 32 ? cfw_loop_name(k - 32) :
              k == 8 && j->reply ? "Reply ch16, vel 96+" : k < 16 ? echo[k].label :
              refused ? "No MIDI route" : motion[k - 16].label);
    return 1;
}

/* Only one complete MIDI selection on Perform's empty Preset card. The
 * selected row bit alone does not establish that all 64 positions are ours. */
static u32 gate_row(const struct jam *j)
{
    u8 *ctrl = (u8 *)fw_app_obj + APP_CTRL, *sel = ctrl + CTRL_SEL;
    const u8 *pairs = PTR(sel, SEL_PAIRS);
    if (!j->buf || j->classic || j->request || j->active || j->held || j->loop_down || j->selected_down ||
        !performing(ctrl) || keyboard(ctrl) || U8(PTR(ctrl, CTRL_STEP_MODE), MODE_LIVE_REC) ||
        !U8(sel, SEL_SYNTH_BANK) || (cfw_ram.view.shift & 1) || cfw_ram.view.pool_busy ||
        (cfw_ram.screen.kt_dropped & SAVER_ON) || !cfw_gate_page() ||
        !cfw_ptr_ok(pairs) || U32(pairs, PAIRS_COUNT) != NUM_STEPS)
        return 0;
    u32 t = pairs[0];
    if (t < 8 || t >= NUM_TRACKS || U32(sel, SEL_TRACKS) != (1u << t))
        return 0;
    u32 seen[2] = {0, 0};
    for (u32 i = 0; i < NUM_STEPS; i++) {
        u32 k = pairs[2 * i + 1];
        if (pairs[2 * i] != t || k >= NUM_STEPS)
            return 0;
        seen[k >> 5] |= 1u << (k & 31);
    }
    return (seen[0] & seen[1]) == ~0u ? t - 7 : 0;
}

/* A release on the playing variation normally leaves another choice
 * queued. Withdraw only an observed, incomplete end-of-loop request.
 * Neither slot is discarded. Stock reloads the spare on the next choice.
 * The manager still has a bit set after a swap, while the previous slot
 * awaits writeback. Never touch that bit without the matching action. */
#define VAR_SIDE_DOWN 0x8000u
_Static_assert(BTN_VIEW < 15 && PAD_ROWS == 8 && LED_COLS - PAD_COLS == 4, "Check the variation pad mask");
#define VAR_QUEUE 0x68   /* variation manager, one index per track */
#define VAR_PENDING 0xa8 /* variation manager, track bits */
#define VAR_GRID_KEYS 0x18 /* the grid shows the piano keyboard */

/* One pair, one visible row, no synthetic edits. Learn the two slots from
 * stock's playing buffer while stopped. Never guess occupancy from LEDs. */
extern void fw_in_pad(void *listener, u32 pad, u32 action, u32 value);

static void chain_clear(struct jam *j)
{
    j->chain_row = 0;
    j->chain_due = j->chain_count = j->chain_seen = 0;
}

static int chain_idle(void *grid)
{
    for (u32 k = 0; k < 4; k++)
        if (U32(grid, MODE_PRESSED + 4 * k))
            return 0;
    return 1;
}

static void chain_learn(struct jam *j, u32 t, u32 pattern, u32 slot, u8 *steps)
{
    if (j->chain_track != t || j->chain_pattern != pattern) {
        chain_clear(j);
        j->chain_track = (u8)t;
        j->chain_pattern = (u8)pattern;
    }
    u32 bit = 1u << slot;
    if (j->chain_seen & (bit | bit << 2)) {
        if (j->chain_seen == 3 && !j->chain_row && cfw_toast("Chain ready V1 V2"))
            j->chain_row = (u8)(t + 1);
        return;
    }
    /* The other slot must also have been visited in this view. Only
     * learn normal-rate rows with at least four steps. */
    u8 *len = steps - 0x68;
    u32 n = U32(len, 0);
    const u8 *track = steps - BUF_STEP0 + 0x10;
    const void *mode = PTR(len, -12);
    if (n < 4 || n > NUM_STEPS || U32(len, 16) != 1 || U32(len, 20) != 1 || U8(len, 28) ||
        U32(track, 0x5c) != 0x3f800000 || U8(track, 0x60) || !cfw_ptr_ok(mode) || U8(mode, 0x164)) {
        j->chain_seen |= (u8)(bit << 2);
        return;
    }
    for (u32 k = 0; k < n; k++) {
        if (cfw_step_on(steps + k * BUF_STEP_SIZE)) {
            j->chain_seen |= (u8)bit;
            if (j->chain_seen == 3 && cfw_toast("Chain ready V1 V2"))
                j->chain_row = (u8)(t + 1);
            return;
        }
    }
    j->chain_seen |= (u8)(bit << 2);
}

static __attribute__((noinline)) void chain_main(struct jam *j, u8 *app, void *grid)
{
    u8 *ctrl = app + APP_CTRL, *l = app + APP_LISTENER;
    void *ui = PTR(l, LISTENER_UI);
    u8 *pm = app + APP_PATMGR, *vm = pm + PM_VARIATIONS;
    u32 pattern = U32(pm, PM_PLAYING);
    if (j->chain > 4 || j->auto_ref || !cfw_is_step_grid(grid) || grid != PTR(ctrl, CTRL_MODE) ||
        U8(grid, VAR_GRID_KEYS) || U8(grid, MODE_LIVE_REC) || !cfw_ptr_ok(ui) ||
        !cfw_param_screen(ui) || cfw_fill_screen(ui) || pattern >= 128 ||
        U32(pm, PM_QUEUED) != ~0u || !j->buf || PTR(ctrl + CTRL_SEL, SEL_PVIEW) != j->buf ||
        PTR(vm, 4) != pm || PTR(vm, 12) != PTR(app, APP_SEQ_PTR))
        return chain_clear(j);
    u32 rows = U32(grid, MODE_VARIATION_ROWS);
    if (!rows || rows > 0x8000 || (rows & (rows - 1)))
        return chain_clear(j);
    u32 t = __builtin_ctz(rows);
    if ((t >> 3) != !!U8(grid, MODE_BANK))
        return chain_clear(j);
    u8 *steps = (u8 *)j->buf + BUF_STEP0 + t * BUF_TRACK_STRIDE;
    u32 slot = U32(steps, -4);
    if (slot > 1)
        return chain_clear(j);
    if (j->variation_keys || cfw_ram.view.shift || U8(l, LISTENER_SHIFT) || !chain_idle(grid))
        return;
    if (!cfw_seq_playing(app)) {
        if (!U8(steps, -16) && !(U32(vm, VAR_PENDING) & rows))
            chain_learn(j, t, pattern, slot, steps);
        return;
    }
    if (j->chain_row != t + 1 || j->chain_pattern != pattern)
        return chain_clear(j);
    if (!j->chain_due)
        return;
    if (U8(steps, -16) || (U32(vm, VAR_PENDING) & rows))
        return; /* Stock may still be writing back our previous switch. */
    /* Call the original listener directly, bypassing our physical input
     * hooks. The IRQ reports a lost window by clearing due at step two.
     * Always pair a press, even if a transport interrupt lands inside it. */
    u32 epoch = j->gate_epoch;
    u32 pad = (t & 7) * LED_COLS + (1 - slot);
    if (!cfw_seq_playing(app) || !j->chain_due)
        return;
    j->chain_due = 0;
    if (j->chain >= 3) {
        /* One draw per admitted four-turn decision. The high two bits
         * give one ticket each. No press is needed if the winner stays. */
        u16 seed = (u16)(25173u * j->chain_seed + 13849u);
        j->chain_seed = seed;
        if ((u32)((seed >> 14) >= (j->chain == 3 ? 3 : 1)) == slot)
            return;
    }
    fw_in_pad(l, pad, IN_PRESS, 0);
    fw_in_pad(l, pad, IN_RELEASE, 0);
    if (epoch != j->gate_epoch || !cfw_seq_playing(app) || !chain_idle(grid) ||
        U8(steps, -16) != 3 || !(U32(vm, VAR_PENDING) & rows) ||
        U32(steps, -8) != 1 - slot || U32(vm, VAR_QUEUE + 4 * t) != 1 - slot)
        chain_clear(j);
}

static void variation_tap(struct jam *j, u32 pad, u32 action)
{
    u8 *ctrl = (u8 *)fw_app_obj + APP_CTRL, *grid = PTR(ctrl, CTRL_MODE);
    if (!cfw_is_step_grid(grid) || !U32(grid, MODE_VARIATION_ROWS) || U8(grid, VAR_GRID_KEYS) ||
        U8(grid, MODE_LIVE_REC) || cfw_ram.view.shift || U8(fw_app_obj + APP_LISTENER, LISTENER_SHIFT))
        return;
    u32 row = pad / LED_COLS, col = pad % LED_COLS;
    u32 t = row + (U8(grid, MODE_BANK) ? 8u : 0u), bit = 1u << t;
    if (!(U32(grid, MODE_VARIATION_ROWS) & bit))
        return;
    /* Stock's press must own exactly this pad. Its release clears it. */
    for (u32 k = 0; k < 4; k++)
        if (U32(grid, MODE_PRESSED + 4 * k) !=
            (action == IN_PRESS && k == row / 2 ? 1u << (col + 16 * (row & 1)) : 0u))
            return;
    void *ui = PTR(fw_app_obj + APP_LISTENER, LISTENER_UI), *seq = PTR(fw_app_obj, APP_SEQ_PTR);
    if (!cfw_ptr_ok(ui) || !cfw_param_screen(ui) || cfw_fill_screen(ui) || !cfw_ptr_ok(seq) ||
        !VFN(seq, SEQ_VT_PLAYING, int)(seq) || !cfw_ptr_ok(j->buf) ||
        PTR(ctrl + CTRL_SEL, SEL_PVIEW) != j->buf || VFN(seq, SEQ_VT_PLAY_BUF, void *)(seq) != j->buf)
        return;
    u8 *pm = (u8 *)fw_app_obj + APP_PATMGR, *vm = pm + PM_VARIATIONS;
    if (PTR(vm, 4) != pm || PTR(vm, 12) != seq)
        return;
    u8 *req = (u8 *)j->buf + BUF_STEP0 + t * BUF_TRACK_STRIDE - 16;
    /* No driver or firmware calls under PRIMASK. Recheck both owners at
     * the decision point, including a swap or Stop inside stock input. */
    u32 mask;
    __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(mask)::"memory");
    u32 other = U32(req, 8), flags = U32(vm, VAR_PENDING), pattern = U32(pm, PM_PLAYING);
    if ((flags & bit) && U8(req, 0) == 3 && U32(req, 12) == col && other < 16 && other != col &&
        U32(vm, VAR_QUEUE + 4 * t) == other && pattern < 128 && U32(pm, PM_QUEUED) == ~0u) {
        /* Track, active and spare occupy four bits each, pattern seven.
         * The two slots differ, so neither sentinel can be a valid tap. */
        u32 id = t | col << 4 | other << 8 | pattern << 12, now = fw_millis;
        u32 saved = j->variation_tap;
        if (action == IN_PRESS)
            j->variation_tap = id | now << 19;
        else if ((saved & 0x7ffff) == id && ((now - (saved >> 19)) & 8191) < 280) {
            U8(req, 0) = 0;
            U32(vm, VAR_PENDING) = flags & ~bit;
        }
    }
    __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
}

void cfw_variation_after(u32 pad, u32 action)
{
    struct jam *j = cfw_jam_state();
    if (!j || j->variation_keys)
        return;
    if (pad < LED_COLS * PAD_ROWS && pad % LED_COLS < PAD_COLS &&
        (action == IN_PRESS || (action == IN_RELEASE && j->variation_tap)))
        variation_tap(j, pad, action);
    /* Even a release that lost its grid or buffer retires this tap. */
    if (action != IN_PRESS)
        j->variation_tap = 0;
}

/* J49. One stopped session with the dedicated USB receiver. Only the
 * foreground emits events. Stop can interrupt it, so it only revokes. */
static int grid_ready(const struct jam *j)
{
    void *ctrl = fw_app_obj + APP_CTRL, *grid = PTR(ctrl, CTRL_MODE);
    void *ui = PTR(fw_app_obj + APP_LISTENER, LISTENER_UI);
    return !j->usb_abort && !cfw_iso_on() && j->buf && !j->key_reply && !j->reply && !j->request && !j->active &&
           !cfw_seq_playing(fw_app_obj) && cfw_is_step_grid(grid) && grid == PTR(ctrl, CTRL_STEP_MODE) &&
           !U8(grid, MODE_LIVE_REC) && !U8(grid, VAR_GRID_KEYS) && !keyboard(ctrl) &&
           cfw_ptr_ok(ui) && cfw_param_screen(ui) && !cfw_fill_screen(ui) &&
           PTR((u8 *)ctrl + CTRL_SEL, SEL_PVIEW) == j->buf;
}

static void grid_end(struct jam *j)
{
    u32 ch = j->usb_route;
    j->usb_route = j->usb_grid = 0;
    if (!ch || !cfw_grid_usb(ch >> 4))
        return;
    /* Keep ownership until each real release, including through Stop. */
    for (u32 n = 0; n < 128; n++)
        if (j->usb_held[n / 32] & (1u << (n % 32)))
            cfw_jam_send(ch, 5, n, 0);
    cfw_jam_send(ch, 6, 118, 0);
    cfw_toast("USB Grid off");
}

static void grid_watch(struct jam *j)
{
    if (!grid_ready(j) || j->usb_pattern != U32(fw_app_obj + APP_PATMGR, PM_PLAYING) ||
        !cfw_grid_usb(j->usb_route >> 4) || (u32)(fw_millis - j->usb_time) >= 500) {
        grid_end(j);
    } else if ((u32)(fw_millis - j->usb_time) >= 200) {
        j->usb_time = fw_millis;
        cfw_jam_send(j->usb_route, 6, 119, 1);
    }
}

static int grid_input(struct jam *j, u32 kind, u32 id, u32 val)
{
    if (kind == IN_KEY && id == BTN_PERFORM && j->usb_button) {
        if (val == IN_RELEASE)
            j->usb_button = 0;
        return 1;
    }
    int active = j->usb_route;
    if (active)
        grid_watch(j);
    int pad = kind == IN_PAD && id < PAD_ROWS * LED_COLS && id % LED_COLS < PAD_COLS;
    if (pad) {
        u32 n = id / LED_COLS * PAD_COLS + id % LED_COLS, bit = 1u << (n & 31);
        u32 *held = &j->usb_held[n >> 5];
        if (*held & bit) {
            if (val == IN_RELEASE) {
                *held &= ~bit;
                if (j->usb_route)
                    cfw_jam_send(j->usb_route, 5, n, 0);
            }
            return 1;
        }
        if (active && val == IN_PRESS) {
            *held |= bit;
            if (j->usb_route)
                cfw_jam_send(j->usb_route, 4, n, 100);
            return 1;
        }
    }
    if (kind == IN_TOUCH && id < 15) {
        u16 bit = (u16)(1u << id);
        int owned = !!(j->usb_touches & bit);
        if (val == IN_PRESS && j->usb_route) {
            j->usb_touches |= bit;
            return 1;
        }
        if (val == IN_RELEASE)
            j->usb_touches &= (u16)~bit;
        return owned;
    }
    if (j->usb_route) {
        if (kind == IN_KNOB && id < 15) {
            s32 d = (s32)val;
            cfw_jam_send(j->usb_route, 6, id + 1, d < -63 ? 1 : d > 63 ? 127 : 64 + d);
            return 1;
        }
        if (kind == IN_ENC || (kind == IN_PAD && !pad && val == IN_PRESS) ||
            (kind == IN_KEY && val == IN_PRESS)) {
            grid_end(j);
            if (kind == IN_KEY && id == BTN_PERFORM)
                return j->usb_button = 1;
        }
        return 0;
    }
    if (!j->usb_grid || kind != IN_KEY || id != BTN_PERFORM || val != IN_PRESS)
        return 0;
    j->usb_grid = j->usb_abort = 0; /* a Stop before this confirmation is allowed */
    j->usb_button = 1;
    u32 port = cfw_grid_usb(0) ? 0 : 1;
    u32 *h = j->usb_held;
    if (!grid_ready(j) || j->usb_touches || !cfw_grid_usb(port) || j->reply_busy[port] || j->variation_keys ||
        (cfw_ram.view.shift & 1) || (h[0] | h[1] | h[2] | h[3]) ||
        !chain_idle(PTR(fw_app_obj + APP_CTRL, CTRL_MODE))) {
        cfw_toast("Check USB and grid");
        return 1;
    }
    j->usb_pattern = (u8)U32(fw_app_obj + APP_PATMGR, PM_PLAYING);
    j->usb_route = (u8)(port << 4 | 15);
    j->usb_time = fw_millis;
    cfw_jam_send(j->usb_route, 6, 118, 127);
    cfw_toast("USB Grid on");
    return 1;
}

int cfw_gate_input(u32 kind, u32 id, u32 val)
{
    struct jam *j = cfw_jam_state();
    if (!j)
        return 0;
    if (j->key_phase)
        cfw_key_cancel(j);
    if ((j->usb_grid || j->usb_button || j->usb_route || j->usb_touches || (kind == IN_PAD &&
        (j->usb_held[0] | j->usb_held[1] | j->usb_held[2] | j->usb_held[3]))) && grid_input(j, kind, id, val))
        return 1;
    /* Manual choices always win. While stopped, allow just the two
     * learning taps. Any other input invalidates our occupancy proof. */
    if (j->chain_seen && !(kind == IN_KEY && id == BTN_PLAY) &&
        !(kind == IN_PAD && id / LED_COLS == (j->chain_track & 7) &&
          id % LED_COLS <= 1 && val != IN_HOLD && !j->variation_keys && !cfw_seq_playing(fw_app_obj)))
        chain_clear(j);
    if (kind == IN_PAD && id < PAD_ROWS * LED_COLS && id % LED_COLS >= PAD_COLS &&
        (val == IN_PRESS || val == IN_RELEASE)) {
        u32 bit = 1u << (4 * (id / LED_COLS) + id % LED_COLS - PAD_COLS);
        /* Stop can interrupt input. It must see the mask and tag together. */
        u32 mask;
        __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(mask)::"memory");
        u32 held = j->variation_keys & VAR_SIDE_DOWN ? j->variation_sides : 0;
        held = val == IN_PRESS ? held | bit : held & ~bit;
        j->variation_sides = held;
        j->variation_keys = (u16)((j->variation_keys & ~VAR_SIDE_DOWN) | (held ? VAR_SIDE_DOWN : 0));
        __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
    }
    /* A tap is only eligible while no panel key is down. Keep the
     * independent key mask through transport changes. */
    if (kind == IN_KEY && id <= BTN_VIEW) {
        u32 bit = 1u << id;
        if (val == IN_RELEASE)
            j->variation_keys &= (u16)~bit;
        else
            j->variation_keys |= (u16)bit;
    }
    if (!(kind == IN_PAD && val == IN_RELEASE) && !(j->variation_keys & VAR_SIDE_DOWN))
        j->variation_tap = 0;
    if (kind == IN_KEY && id == BTN_BOT) {
        if (val != IN_PRESS) {
            int ours = j->gate_down;
            if (val == IN_RELEASE) {
                /* Stock counts Bottom up while Shift is down as a combo.
                 * Keep that release from turning Shift into a lone tap. */
                if (ours && (cfw_ram.view.shift & 1))
                    cfw_ram.view.shift |= 2;
                j->gate_down = j->gate_hold = 0;
            }
            return ours;
        }
        j->gate_down = j->gate_hold = 0;
        u32 epoch = j->gate_epoch, row = gate_row(j);
        if (!row)
            return 0;
        j->gate_down = 1;
        j->gate_pattern = (u8)U32(fw_app_obj + APP_PATMGR, PM_PLAYING);
        cfw_edit_lock();
        if (epoch == j->gate_epoch)
            j->gate_hold = 0x20 | row;
        cfw_edit_unlock();
        return 1;
    }
    if (!j->gate_down)
        return 0;
    if (kind == IN_ENC) {
        /* After cancellation only the matching release is ours. A lost
         * release must never take the encoder away from the next page. */
        if (!j->gate_hold)
            return 0;
        if (!cfw_gate_page()) {
            j->gate_hold = 0;
            return 0;
        }
        /* Stop can cancel from an interrupt. A later turn cannot rearm. */
        cfw_edit_lock();
        u32 req = j->gate_hold;
        if (req) {
            s32 f = (s32)(req >> 4) + (s32)val;
            j->gate_hold = (u8)((f < 1 ? 1 : f > 4 ? 4 : f) << 4 | (req & 15));
        }
        cfw_edit_unlock();
        return req != 0;
    }
    if (val == IN_PRESS || kind == IN_KNOB)
        j->gate_hold = 0;
    return 0;
}

void cfw_jam_stop(void)
{
    struct jam *j = cfw_jam_state();
    if (j) {
        if (!(j->variation_keys & VAR_SIDE_DOWN))
            j->variation_tap = 0;
        j->gate_epoch++;
        j->usb_abort = j->key_abort = 1;
        j->chain_count = j->chain_due = 0;
        j->gate_hold = 0;
        j->request = 0;
        j->drop_latch = j->cancel = j->reset_history = 1;
    }
}

static void release(struct jam_voice *v)
{
    if (v->on)
        cfw_jam_send(v->ch, 5, v->note, 0);
    v->on = v->left = 0;
}

/* The reserved channel is unavailable after any observed non-reply
 * attack, even if an arp or articulation later takes that note. */
void cfw_reply_conflict(struct jam *j, u32 port)
{
    j->reply_busy[port] = 1;
    struct jam_voice *v = j->voice;
    if (j->source && j->grid_pitch && v->reply && v->ch == (port << 4 | 15))
        release(v); /* sequencer: release before the dry attack */
}

/* Auto Fill is disabled during Live Rec. Only grid attacks advance it. */
#define AUTO_READY 255
_Static_assert(BUF_STEP0 == 0x144 || BUF_STEP0 == 0x138, "Check the track header before step zero");

static void auto_cancel(struct jam *j)
{
    j->auto_len = 0;
    j->auto_warn = 1;
}

/* Once per block while active. Compare all lengths, even when two rows
 * change by opposite amounts. Stock keeps the headers before step zero.
 * Offset from track start to length: 0xcc on Play+, 0xc0 on Play. */
static int auto_headers(struct jam *j, int first)
{
    if (!j->buf)
        return 0;
    for (u32 t = 0; t < NUM_TRACKS; t++) {
        const u8 *track = (const u8 *)j->buf + 0x10 + t * BUF_TRACK_STRIDE;
        const u8 *length = track + (BUF_STEP0 - 0x78);
        const void *mode = PTR(length, -12);
        u32 n = U32(length, 0);
        if (!n || n > NUM_STEPS || (!first && j->auto_lengths[t] != n) ||
            U32(length, 16) != 1 || U32(length, 20) != 1 || U8(length, 28) ||
            U32(track, 0x5c) != 0x3f800000 || U8(track, 0x60) ||
            !cfw_ptr_ok(mode) || U8(mode, 0x164) || U8(length, 0x58) || U32(length, 0x64))
            return 0;
        if (first)
            j->auto_lengths[t] = (u8)n;
    }
    return 1;
}

void cfw_auto_grid(void *step, void *ctx)
{
    struct jam *j = cfw_jam_state();
    if (!j || !j->auto_len)
        return;
    u32 off = (u32)ctx - (u32)j->buf - BUF_CTX;
    if (off >= NUM_TRACKS * BUF_TRACK_STRIDE || off % BUF_TRACK_STRIDE)
        return auto_cancel(j);
    u32 t = off / BUF_TRACK_STRIDE, bit = 1u << t;
    if (j->auto_len == AUTO_READY) {
        u32 ref = j->auto_ref - 1;
        if (ref >= NUM_TRACKS || !auto_headers(j, 1))
            return auto_cancel(j);
        j->auto_mask = j->auto_started = 0;
        j->auto_len = j->auto_lengths[ref];
    }
    u32 len = j->auto_len, pos = j->auto_pos[t];
    if (!(j->auto_started & bit)) {
        if ((u32)step != (u32)j->buf + BUF_STEP0 + off)
            return auto_cancel(j);
        j->auto_started |= bit;
        pos = 0;
    }
    if (pos >= 3 * len)
        j->auto_mask |= bit;
    else
        j->auto_mask &= ~bit;
    j->auto_pos[t] = pos + 1 == 4 * len ? 0 : (u8)(pos + 1);
}

static __attribute__((noinline)) void auto_arm(struct jam *j, void *app, void *grid)
{
    if (!j->auto_ref)
        return;
    if (!cfw_ptr_ok(grid) || U8(grid, MODE_LIVE_REC)) {
        if (j->auto_len)
            auto_cancel(j);
    } else if (j->auto_len != AUTO_READY && !cfw_seq_playing(app)) {
        /* Only the stopped foreground can arm. CC123 and a buffer change
         * also request cancel, neither is proof of a new transport start. */
        cfw_edit_lock();
        if (!cfw_seq_playing(app)) {
            j->auto_warn = 0;
            j->auto_len = AUTO_READY;
        }
        cfw_edit_unlock();
    }
}

void cfw_jam_audio(u32 now, u32 beat)
{
    struct jam *j = cfw_jam_state();
    if (!j)
        return;
    u32 control = j->live_cc;
    if (control) {
        j->live_cc = 0;
        cfw_jam_send(control & 31, 6, control >> 8 & 127, control >> 16 & 127);
    }
    if (j->cancel) {
        j->last_target = 0;
        j->known = j->passed = 0;
        j->last_line = 0;
    }
    /* CC123 can arrive during playback, even exactly on step one. Only
     * an observed stop arms a new cycle, never the cancellation alone. */
    if (j->auto_len && j->auto_len != AUTO_READY && (j->cancel || !auto_headers(j, 0)))
        auto_cancel(j);
    cfw_art_tick(j, now, beat);
    u32 req = j->request;
    /* An Echo Off must precede a Loop On on the same channel and key.
     * Loop capture and Motion restore still need the old active pad. */
    if (req != j->active)
        for (u32 i = 0; i < JAM_VOICES; i++)
            release(j->voice + i);
    cfw_loop_tick(j, req, now, beat);
    if (req != j->active) {
        restore_cc(j, 0);
        j->start = j->next = now;
        j->voice[0].reply = (req & 255) == 9 && j->reply == 1;
        j->active = req;
    }
    if (!req)
        return;
    u32 k = (req & 255) - 1;
    if (k >= 32)
        return;
    if (k >= 16) {
        move_cc(j, k - 16, now, beat);
        return;
    }
    const struct echo_pad *e = &echo[k];
    u32 gap = beat * e->ticks / 96;
    for (u32 i = 0; i < JAM_VOICES; i++) {
        struct jam_voice *v = j->voice + i;
        if (v->reply && (v->left || v->on) && j->reply_busy[v->ch >> 4]) {
            release(v);
            continue;
        }
        if (v->on && (s32)(now - v->off) >= 0) {
            cfw_jam_send(v->ch, 5, v->note, 0);
            v->on = 0;
        }
        if (!v->left || v->on || (s32)(now - v->due) < 0)
            continue;
        s32 n = v->note + (k == 11 && (v->left & 1) ? -e->pitch : e->pitch);
        if (n < 0 || n > 127) {
            v->left = 0;
            continue;
        }
        u32 vel = v->vel * e->gain / 100;
        v->vel = (u8)(vel > 127 ? 127 : vel ? vel : 1);
        v->note = (u8)n;
        v->off = now + gap / 2;
        v->due += gap;
        v->on = 1;
        v->left--;
        cfw_jam_send(v->ch, 4, v->note, v->vel);
    }
}

enum { SAME_ABOVE = 12, CONTRA_ABOVE, XY_PATH, SHAPE8, SHAPE16 };

/* A single lookup. Across a row the line moves horizontally, then starts
 * again on the next row. Both axes change on a row boundary. */
static s32 clock_pitch(u32 phrase, u32 pos)
{
    static const s8 xy[4][4] = {
        {0, 1, -1, 2}, {1, 2, 0, 3}, {-1, 0, -2, 1}, {-2, -1, -3, 0}
    };
    if (phrase == XY_PATH)
        return xy[(pos >> 2) & 3][pos & 3];
    if (phrase != SHAPE8 && phrase != SHAPE16)
        return 0;
    const struct mod_save *s = cfw_mod_save_data();
    if (!s)
        return 0;
    /* Read the shape from LFO 4, never its audio clock. Four seeded
     * anchor values per pattern keep Random and Drift moving. */
    const struct mod_lfo *f = &s->l[3];
    u32 phase = pos << (phrase == SHAPE8 ? 29 : 28);
    u32 irregular = f->shape == LFO_RANDOM || f->shape == LFO_DRIFT;
    s32 wave = cfw_lfo_sample(f, irregular ? phase << 2 : phase, phase >> 30);
    s32 depth = f->depth > 100 ? 100 : f->depth;
    s32 steps = ((wave < 0 ? -wave : wave) * depth * 7 + 1638400) / 3276800;
    return wave < 0 ? -steps : steps;
}

static int above(const struct jam *j)
{
    return j->phrase - SAME_ABOVE <= 1 && j->line - 2u < 7;
}

/* Mode and target changes invalidate any reference, even on a silent row.
 * Keep the original Grid/Hits counter independent of the pitch source. */
static u32 melody_mode(const struct jam *j)
{
    return j->phrase - XY_PATH <= 2 ? 128u : above(j) ? 32u << (j->phrase - SAME_ABOVE) : 0;
}

/* Require explicit monophonic external steps. Restrict the first version to
 * distinct channel numbers, even between Jack and USB. Neither slot number
 * in the driver is itself evidence of a particular physical connector. */
static int mono_device(const struct jam *j)
{
    s16 device, chord;
    void *step = (void *)j->line_step;
    const struct mod_save *s = cfw_mod_save_data();
    if (!j->grid_pitch || j->art || j->loop_rows || !s || !step ||
        !(U8(step, STEP_MASK) & (1u << SP_NOTE)) ||
        !cfw_param(step, SP_CHORD, &chord) || chord ||
        !cfw_param(step, SP_DEVICE, &device) || (u32)device >= 32 ||
        (s->mfx[device & 15] & 0x80000001u) == 0x80000001u)
        return -1;
    return device;
}

static u32 melody_pattern(void)
{
    return U32(fw_app_obj + APP_PATMGR, PM_PLAYING) & 255;
}

/* Seven bits each for pitch and pivot, five each for the observed source
 * and written destination, then the current pattern number. Zero = wait.
 * Commit only a resolved attack. No inference from a grid position. */
static void remember_leader(struct jam *j, u32 ch, u32 note, u32 vel)
{
    int dev = mono_device(j);
    if (!vel || note < 12 || note > 127 || dev < 0 || ch >= 32 ||
        (ch & 15) != ((u32)dev & 15) || j->attacked != 1 || j->cancel) {
        j->melody = 0;
        return;
    }
    u32 old = j->melody, pattern = melody_pattern();
    if (!old || old >> 24 != pattern || ((old >> 14) & 31) != (u32)dev)
        old = (pattern << 24) | ((u32)dev << 14) | (note << 7) | (u32)dev << 19;
    j->melody = (old & ~127u) | note;
}

/* No channel inference. Only a synchronous note from the sequencer can
 * establish a route. Live keyboard notes and delayed sends have no source. */
void cfw_jam_route(u32 ch, u32 note, u32 vel, u32 now, u32 beat)
{
    struct jam *j = cfw_jam_state();
    if (j && j->source > 8 && j->source <= NUM_TRACKS)
        j->dest[j->source - 9] = (u8)(ch + 1);
    else
        return;
    if (above(j) && j->source == j->line + 7)
        remember_leader(j, ch, note, vel);
    if (vel)
        cfw_loop_record(j, ch, note, vel, now, beat);
    u32 req = j->active;
    if (!vel || (req & 255u) - 1u >= 16u || req != j->request || !(req & (1u << (j->source - 1))))
        return;
    u32 reply = j->voice[0].reply;
    if (reply) {
        /* Reserve just voice zero. Keep the attack's actual connector,
         * never infer the route from the row or send to an internal synth. */
        if (!j->grid_pitch || vel < 96 || note > 115 || ch >= 32 || (ch & 15) == 15 ||
            j->reply_busy[ch >> 4] || j->voice[0].on || j->voice[0].left)
            return;
        ch |= 15;
    }
    const struct echo_pad *e = &echo[(req & 255) - 1];
    for (u32 i = 0; i < JAM_VOICES; i++) {
        struct jam_voice *v = j->voice + i;
        if (!v->on && !v->left) {
            v->ch = (u8)ch;
            v->note = (u8)note;
            v->vel = (u8)vel;
            v->left = reply ? 1 : e->repeats;
            v->due = now + beat * e->ticks / 96;
            break;
        }
    }
}

/* A Rnd action always sounds, even when its modulation loses the roll. */
void cfw_jam_decision(void *step, u32 pass)
{
    struct jam *j = cfw_jam_state();
    if (j && j->source && !pass && !(U8(step, STEP_MASK + 2) & 8 && U8(step, STEP_ACT)))
        j->decision = 0;
}

#define PULSE_EDITED 1u
#define PULSE_MANUAL 2u

/* The menu writes its field before the callback runs. The sequencer must
 * still see the previous Fill policy until the matching map is ready. */
static u8 pulse_flags(const struct jam *j)
{
    u32 mode = j->pulse_on;
    return (j->pulse.flags & PULSE_EDITED) | (mode - 2u <= 8 && !(mode & 1) ? PULSE_MANUAL : 0);
}

static int on_fill(const struct jam *j)
{
    return j->pulse.flags & PULSE_MANUAL;
}

void cfw_jam_trigger(void *step, void *ctx, void *event, void *grid_step, int sequenced)
{
    struct jam *j = cfw_jam_state();
    u32 off = j ? (u32)ctx - (u32)j->buf - BUF_CTX : ~0u;
    if (!j || !j->buf || off >= NUM_TRACKS * BUF_TRACK_STRIDE || off % BUF_TRACK_STRIDE || !cfw_step_on(step)) {
        fw_trigger_step(step, ctx, event);
        return;
    }
    u32 t = off / BUF_TRACK_STRIDE;
    if (j->loop_rows && above(j))
        j->melody = 0;
    if (t >= 8 && (j->loop_rows >> (t - 8) & 1))
        return; /* only replace rows that have notes in this exact cut */
    u32 gate = cfw_gate_of(step), fill = j->fill;
    /* An On Fill pulse map is still strictly manual. Keep the same gate
     * and direction as its source lookup on the previewed row. */
    if (sequenced && j->auto_len - 1u < NUM_STEPS &&
        !(j->pulse.state == 1 && j->pulse.track == t && on_fill(j)))
        fill |= (j->auto_mask >> t) & 1;
    u32 bit = 1u << t, prev = t % 8 ? bit >> 1 : 0;
    int allow = gate <= 2 ? !gate || !prev || ((j->known & prev) && (!!(j->passed & prev) == (gate == 1)))
                          : !!fill == (gate == 3);
    j->known |= bit;
    j->passed &= ~bit;
    /* Energy is a sequencer attack gate, independent of both mute masks.
     * A skipped attack is known and silent for the next neighbour. Keep
     * live keys, Loop, delayed sends and all existing releases untouched. */
    u32 energy = j->energy;
    if (sequenced && energy && (t & 7) >= energy)
        return;
    if (!allow)
        return;
    j->decision = !(U8(step, STEP_MASK + 3) & (MASK_CXTL >> 24)) &&
                  !(cfw_ram.rnd_x == RND_THIN && cfw_thin_muted(step));
    /* Sample rows participate in neighbour conditions, never in the
     * MIDI melody, chord or held-gate paths. Avoid their per-hit cost. */
    if (t < 8) {
        j->grid_pitch = 0;
        /* Use the visited column, even when Pulse or Swap supplied another
         * object. Only the matching Start read can change local modulation. */
        if (j->trg_half && sequenced) {
            u32 slot = (u32)grid_step - (u32)j->buf - BUF_STEP0 - off;
            if (slot < NUM_STEPS * BUF_STEP_SIZE && !(slot % BUF_STEP_SIZE) &&
                (slot / BUF_STEP_SIZE & 15u) + 1 == j->trg_half)
                j->grid_pitch = 3;
        }
        j->source = (u8)(t + 1);
        fw_trigger_step(step, ctx, event);
        j->source = j->grid_pitch = 0;
        goto result;
    }
    u32 advance = j->advance;
    u32 key = j->line + 16 * !!advance;
    if ((j->last_line & 31) != key)
        cfw_zero(j->phase_line, sizeof j->phase_line);
    key |= melody_mode(j);
    if (j->last_line != key) {
        j->melody = 0;
        j->last_line = (u8)key;
    }
    j->line_step = step;
    j->grid_pitch = (u8)sequenced;
    j->attacked = 0;
    j->key_line = t >= 8 && (j->line == 9 || j->line + 7 == t);
    /* Latch the direction for every voice of this attack. */
    if (j->key_line && advance == 2 && fill)
        j->key_line = 2;
    if (j->key_line)
        j->index_line = advance ? j->phase_line[t - 8] :
            (u8)(((u32)grid_step - (u32)j->buf - BUF_STEP0 - off) / BUF_STEP_SIZE);
    /* Latch one scale offset per attack in the high six bits. A rest
     * consumes no Hits position. Groove keeps its own 210-count phase. */
    u32 shift = (t & 7) * 4;
    if (j->key_line && (key & 128)) {
        u32 pos = advance ? (j->melody >> shift) & 15 : j->index_line;
        j->key_line |= (u8)((clock_pitch(j->phrase, pos) + 8) << 2);
    }
    j->art = t >= 8 ? (u8)cfw_art_of(step) : 0;
    if (j->art && above(j) && t + 1 == j->line + 7)
        j->melody = 0;
    j->first = 1;
    j->source = (u8)(t + 1);
    /* One snapshot per attack. No changes to running notes, the stored
     * Length, manual keyboard events or generated Loop notes. */
    u32 held = j->gate_hold;
    if (held && j->gate_pattern != U32(fw_app_obj + APP_PATMGR, PM_PLAYING))
        held = j->gate_hold = 0;
    j->gate_attack = sequenced && t >= 8 && (held & 15) == t - 7 ? held >> 4 : 0;
    fw_trigger_step(step, ctx, event);
    j->gate_attack = 0;
    j->line_step = 0;
    j->source = j->art = 0;
    if (j->key_line && j->attacked && advance && t >= 8) {
        j->phase_line[t - 8] = (j->phase_line[t - 8] + 1) % 210;
        if (key & 128) {
            u32 mask = 15u << shift;
            u32 next = (j->melody + (1u << shift)) & mask;
            j->melody = (j->melody & ~mask) | next;
        }
    }
result:
    if (j->decision) {
        j->passed |= bit;
        j->hit[t] = fw_millis | 1u;
    }
}

/* RGB triplets are read by the foreground pad renderer only. Preserve the
 * default across all roles, including the small differences between greens.
 * Side selection stays stock blue. The cursor stays white in every palette. */
enum jam_colour {
    SAMPLE_FLASH, MIDI_FLASH, SAMPLE_MUTED, MIDI_MUTED, ACCENT_UP, ACCENT_DOWN,
    PITCH, HIT, PIN, REST, MOVED, LOCKED, COLOURS
};

static const u8 *jam_colour(const struct jam *j, enum jam_colour role)
{
    static const u8 rgb[][COLOURS][3] = {
        {{106,255,93},{255,185,255},{26,64,23},{64,46,64},{255,24,128},{72,8,90},
         {0,175,144},{0,175,145},{255,32,115},{50,5,24},{0,203,173},{0,41,35}},
        {{255,176,0},{80,210,255},{51,35,0},{16,42,51},{255,176,0},{51,35,0},
         {0,196,255},{0,196,255},{255,176,0},{51,35,0},{0,196,255},{0,39,51}},
        {{0,255,32},{255,100,100},{0,51,6},{51,20,20},{255,36,0},{51,7,0},
         {0,230,24},{0,230,24},{255,36,0},{51,7,0},{0,230,24},{0,46,4}},
    };
    u32 p = j ? j->palette : 0;
    return rgb[p < sizeof rgb / sizeof *rgb ? p : 0][role];
}

const u8 *cfw_preview_led(int locked)
{
    return jam_colour(cfw_jam_state(), locked ? LOCKED : MOVED);
}

const u8 *cfw_jam_led(void *ctrl, u32 row)
{
    struct jam *j = cfw_jam_state();
    if (!j || !performing(ctrl) || keyboard(ctrl) || !(j->lit & (1u << row)))
        return 0;
    u32 muted = U32(PTR(ctrl, CTRL_STEP_MODE), MODE_MUTE) >> (row + 8 * j->bank);
    return jam_colour(j, (muted & 1 ? SAMPLE_MUTED : SAMPLE_FLASH) + !!j->bank);
}

void cfw_jam_main(struct jam *j, void *app, void *buf)
{
    u8 *ctrl = (u8 *)app + APP_CTRL;
    void *grid = PTR(ctrl, CTRL_STEP_MODE);
    if (cfw_ptr_ok(grid)) {
        u32 solo = U32(grid, MODE_MUTE + 4);
        j->mute = (u8)((U32(grid, MODE_MUTE) | (solo ? ~solo : 0)) >> 8);
    }
    /* Retire a lost release before the short gesture timer can wrap. */
    u32 tap = j->variation_tap;
    if (!(j->variation_keys & VAR_SIDE_DOWN) && tap && ((fw_millis - (tap >> 19)) & 8191) >= 280)
        j->variation_tap = 0;
    /* Publish the last completed selection even when no scene pad is held. */
    j->loop_priority = !j->classic && U8(ctrl + CTRL_SEL, SEL_SYNTH_BANK) &&
                       performing(ctrl) && !keyboard(ctrl) ? (u8)(U32(ctrl + CTRL_SEL, SEL_TRACKS) >> 8) : 0;
    u32 req = j->gate_hold;
    if (req && (buf != j->buf || j->gate_pattern != U32(fw_app_obj + APP_PATMGR, PM_PLAYING) ||
                gate_row(j) != (req & 15)))
        j->gate_hold = 0;
    if (j->request && (j->classic || buf != j->buf || !performing(ctrl) || keyboard(ctrl) || !U8(ctrl + CTRL_SEL, SEL_SYNTH_BANK) ||
                       ((j->request ^ U32(ctrl + CTRL_SEL, SEL_TRACKS)) & 0xff00)))
        j->request = 0;
    if (j->pulse.state && cfw_ptr_ok(grid) && U8(grid, MODE_LIVE_REC)) {
        j->pulse.state = 0;
        cfw_toast("Pulses off");
        cfw_colors_refresh_pads();
    }
    if (buf != j->buf || !j->pulse_on)
        j->pulse.state = 0;
    if (buf != j->buf) {
        cfw_edit_lock();
        j->drop_latch = j->cancel = j->reset_history = 1;
        cfw_zero(j->dest, sizeof j->dest);
        j->auto_len = 0;
        if (!(j->variation_keys & VAR_SIDE_DOWN))
            j->variation_tap = 0;
        chain_clear(j);
        j->buf = buf;
        cfw_edit_unlock();
    }
    if (j->chain)
        chain_main(j, app, grid);
    auto_arm(j, app, grid);
    if (j->auto_ref && j->auto_warn && cfw_toast("Manual Fill only"))
        j->auto_warn = 0;
    if (j->usb_route)
        grid_watch(j);
    cfw_iso_watch(j);
    if (!performing(ctrl) || keyboard(ctrl)) {
        j->lit = 0;
        return;
    }
    u16 cue = j->loop_cue;
    req = j->request;
    if (cue && (req & 255) >= 33 && (cue & ~192u) == LOOP_TAG(req)) {
        j->loop_cue = 0;
        cfw_toast(cue & LOOP_EMPTY ? "Loop empty" : "Loop short");
    }
    void *mode = PTR(ctrl, CTRL_MODE);
    u32 bank = !!U8(ctrl + CTRL_SEL, SEL_SYNTH_BANK), mask = 0;
    for (u32 row = 0; row < PAD_ROWS; row++) {
        u32 at = j->hit[bank * 8 + row];
        if (at && (fw_millis | 1u) - at < 70)
            mask |= 1u << row;
    }
    u32 change = bank != j->bank ? j->lit | mask : j->lit ^ mask;
    j->bank = (u8)bank;
    j->lit = (u16)mask;
    for (u32 r = 0; r < PAD_ROWS; r++)
        if (change >> r & 1)
            VFN(mode, MODE_VT_SIDE_REFRESH, void, int, int, int)(mode, r, 0, 0);
}

/* Session settings. Menu-owned rows point into the lifetime of the mod arena. */
extern void *fw_menu_option_init(void *, void *, const char *, u32 *, u32, const char *const *, const std_function *);
extern int fw_fn_manager_word(void *, const void *, int);
extern void *volatile fw_audio_obj;
#ifdef USB_AUDIO_K66
extern const volatile u32 fw_jam_prof[];
#else
extern const volatile u32 fw_cycles_per_us;
#endif

/* Start after stock enters its profiler, before USB/MIDI. Play+ always calls
 * the USB mix after a render. RT also ends after USB. Neither M7's stock
 * profiler subtracts the start time, so use the already running DWT. */
void cfw_meter_start(void)
{
    struct cfw_meter *m = &cfw_ram.meter;
    m->armed = fw_audio_obj ? m->epoch : 0;
#ifndef USB_AUDIO_K66
    if (m->armed)
        m->start = MEAS_CYC();
#endif
}

void cfw_meter_end(void)
{
    struct cfw_meter *m = &cfw_ram.meter;
    u32 epoch = m->armed;
    m->armed = 0; /* consume the matching start even if this session ended */
    if (!(epoch & 1) || epoch != m->epoch)
        return;
#ifdef USB_AUDIO_K66
    u32 dt = fw_jam_prof[1]; /* K66 does subtract, in us, just after USB */
#else
    u32 dt = MEAS_CYC() - m->start; /* modulo 2^32, even across a wrap */
    if (fw_cycles_per_us != m->mhz)
        dt = 0;
#endif
    if (epoch != m->session) {
        m->session = epoch;
        m->sum = m->blocks = m->invalid = m->peak = m->late = 0;
    }
    if (!dt || !m->limit) {
        m->invalid++;
    } else {
        m->sum += dt;
        if (dt > m->peak)
            m->peak = dt;
        if (dt > m->limit && m->late < 10000)
            m->late++;
    }
    m->last_ms = fw_millis;
    m->blocks++;
}

/* Reconfigure only on Off <-> active. Switching views keeps the same peak,
 * overrun and rejected-echo counts. UI never resets audio's accumulators. */
static void meter_mode(struct jam *j)
{
    struct cfw_meter *m = &cfw_ram.meter;
    if ((m->epoch & 1) == !!j->meter)
        return;
    if (j->meter) {
#ifdef USB_AUDIO_K66
        u32 mhz = 1;
#else
        u32 mhz = fw_cycles_per_us;
#endif
        m->mhz = mhz;
        /* 128 frames / 44100 Hz. Compare cycles to the exact fractional
         * deadline, with the division performed once outside the IRQ. */
        m->limit = mhz <= 1000 ? 1280000u * mhz / 441 : 0;
        m->shown_drops = m->drops = 0;
        j->sum = j->blocks = j->invalid = j->load = 0;
        j->stamp = fw_millis;
    }
    m->epoch++;
}

/* Touch bits 0..4 belong to the five Pulse knobs. */
#define PULSE_CONFIRMED 0x20u
#define PULSE_FOLLOW 0x40u
#define PULSE_STACK 0x80u
#define PULSE_DRAW (PULSE_FOLLOW | PULSE_STACK)
#define PULSE_REMAP 15u

/* Independent of manual Fill. The same source and order survive toggling Fill. */
static u32 pulse_style(const struct jam *j)
{
    return j->pulse_on >= 7 ? PULSE_DRAW : j->pulse_on >= 5 ? PULSE_STACK :
           j->pulse_on >= 3 ? PULSE_FOLLOW : 0;
}

static void distribute(struct jam *j, u32 id, s32 delta);

/* A snapshot on edit, never polled by the audio callback. A new target or
 * clock resets its counters at the next step, so don't show the old phase. */
static void option_context(struct jam *j, u32 offset)
{
#define MEMBER(name) __builtin_offsetof(struct jam, name)
    if (offset == MEMBER(wander)) {
        cfw_toast(j->wander ? "HAND: Attack/Decay" : "Wander Off");
        return;
    }
    if (offset == MEMBER(trg_half)) {
        cfw_half_reset();
        cfw_toast(j->trg_half ? "Sample TRG only" : "Full TRG depth");
        return;
    }
    if (offset == MEMBER(avoid_ref)) {
        if (j->pulse.state == 1 && j->avoid_ref != j->avoid_src) {
            j->pulse.state = 0;
            cfw_colors_refresh_pads();
        }
        cfw_toast(!j->avoid_ref ? "Avoid Off" : !j->pulse_on ? "Enable Pulse Tools" : "Avoid preview only");
        return;
    }
    if (offset == MEMBER(reply)) {
        j->request = 0;
        cfw_toast(j->reply ? "Reserve ch16, vel 96+" : "Normal Echo Oct Up");
        return;
    }
    if (offset == MEMBER(energy)) {
        cfw_toast(j->energy ? "Both banks, mutes kept" : "Energy Off");
        return;
    }
    if (offset == MEMBER(usb_grid)) {
        j->usb_abort = 0;
        cfw_toast(j->usb_grid ? "Stop, press Perform" : "USB Grid off");
        return;
    }
    if (offset == MEMBER(chain)) {
        chain_clear(j);
        j->chain_seed = 0;
        cfw_toast(!j->chain ? "Chain Off" : j->auto_ref ? "Disable Auto Fill" : "Stop, visit V1 V2");
        return;
    }
    if (offset == MEMBER(auto_ref)) {
        j->auto_len = j->auto_warn = 0;
        cfw_toast(!j->auto_ref ? "Auto Fill Off" : cfw_seq_playing(fw_app_obj) ? "Stop to arm" : "Fill on turn 4");
        return;
    }
    int cycles = offset >= MEMBER(cycle_track) && offset <= MEMBER(cycle_style[3]);
    if (!cycles && (offset < MEMBER(line) || offset > MEMBER(phrase)))
        return;
#undef MEMBER
    u32 track = cycles ? j->cycle_track : j->line;
    if (!track) {
        cfw_toast(cycles ? "Cycles Off" : "Line Off");
        return;
    }
    char msg[28], *p = msg;
    if (!cycles && j->phrase - SHAPE8 <= 1) {
        cfw_toast("LFO4 depth shared");
        return;
    }
    if (!cycles && j->phrase - SAME_ABOVE <= 1) {
        if (!above(j)) {
            cfw_toast("Choose MIDI 2-8");
            return;
        }
        u32 lead = j->dest[track - 2], dest = j->dest[track - 1];
        *p++ = 'M';
        *p++ = '0' + track;
        p = cfw_put_str(p, " from M");
        *p++ = '0' + track - 1;
        if (lead && dest && ((lead - 1) & 15) == ((dest - 1) & 15))
            p = cfw_put_str(p, " Share ch");
        else if (!j->melody || (j->last_line & ~31u) != melody_mode(j) || (j->last_line & 15) != track)
            p = cfw_put_str(p, " Wait");
        *p = 0;
        cfw_toast(msg);
        return;
    }
    if (track == 9) {
        u32 rows = U32(fw_app_obj + APP_CTRL + CTRL_SEL, SEL_TRACKS) >> 8 & 255;
        if (!rows || (rows & (rows - 1))) {
            cfw_toast("All MIDI / per track");
            return;
        }
        track = 1 + __builtin_ctz(rows);
        p = cfw_put_str(p, "All ");
    }
    u32 r = track - 1, dest = j->dest[r];
    *p++ = 'M';
    *p++ = '0' + track;
    int inactive = cycles ? !(j->cycle_style[0] | j->cycle_style[1] | j->cycle_style[2] | j->cycle_style[3])
                          : !(j->groove | j->phrase);
    if (inactive)
        p = cfw_put_str(p, " No effect");
    else if (j->cancel || (cycles ? j->last_target != j->cycle_track : (j->last_line & 31) != j->line + 16 * !!j->advance))
        p = cfw_put_str(p, " Restart");
    else if (cycles) {
        u32 turn = j->turn[r];
        p = turn ? cfw_put_uint(cfw_put_str(p, " Turn "), turn) : cfw_put_str(p, " Wait");
    } else
        p = j->advance ? cfw_put_uint(cfw_put_str(p, " Hit "), 1 + j->phase_line[r]) : cfw_put_str(p, " Grid");
    /* Longest: "All M8 No effect Synth 16". Only display a witnessed route. */
    const char *port = dest ? cfw_jam_port((dest - 1) >> 4) : 0;
    p = port ? cfw_put_uint(cfw_put_str(p, port), 1 + ((dest - 1) & 15)) : cfw_put_str(p, " --");
    *p = 0;
    cfw_toast(msg);
}

static void option_changed(void *const *f)
{
    struct jam *j = cfw_jam_state();
    if (j) {
        meter_mode(j);
        option_context(j, (u32)*f);
    }
    if (j && !j->pulse_on)
        j->pulse.state = 0;
    else if (j && j->pulse.state == 1) {
        cfw_pulse_validate(j);
        if (j->pulse.state == 1) {
            /* The last style tag covers both Mutate and Groove XY. Always
             * remap between their modes before publishing the Fill policy. */
            if ((j->pulse.touched & PULSE_DRAW) != pulse_style(j) ||
                ((u32)*f == __builtin_offsetof(struct jam, pulse_on) && pulse_style(j) == PULSE_DRAW))
                distribute(j, PULSE_REMAP, 0);
            else if ((u32)*f == __builtin_offsetof(struct jam, pulse_on))
                j->pulse.flags = pulse_flags(j); /* same map, one byte */
        }
    }
    if (j && j->classic)
        j->request = 0;
    cfw_colors_refresh_pads();
}

void cfw_jam_menu(void *ctx, void *menu)
{
    static const char *const reply[] = {"Off", "Ch 16"};
    static const char *const energy[] = {
        "Off", "Row 1", "Rows 1-2", "Rows 1-3", "Rows 1-4", "Rows 1-5", "Rows 1-6", "Rows 1-7", "All rows"};
    static const char *const chains[] = {"Off", "V1 V2", "V1 V2 x4", "V1:V2 3:1", "V1:V2 1:3"};
    static const char *const fx[] = {"Creative", "Classic"};
    static const char *const keep[] = {"On", "Off"};
    static const char *const usb_choices[] = {"Off", "Arm USB 16"};
    static const char *const toggle[] = {"Off", "On"};
    static const char *const palettes[] = {"Default", "Red-Green", "Blue-Yellow"};
    static const char *const pulse_modes[] = {"Off", "On", "On Fill", "Follow", "Fill Follow", "Stack", "Fill Stack",
                                               "Mutate", "Fill Mutate", "Groove XY", "Fill XY"};
    static const char *const meters[] = {"Off", "Average", "Peak", "Overruns", "Echo Loss"};
    static const char *const lengths[] = {"16","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15"};
    static const char *const seeds[] = {"A","B","C","D","E","F","G","H","I","J","K","L","M","N","O","P"};
    static const char *const rows[] = {"Off","MIDI 1","MIDI 2","MIDI 3","MIDI 4","MIDI 5","MIDI 6","MIDI 7","MIDI 8","All MIDI"};
    static const char *const styles[] = {"Base","Short","Long","Soft","Loud","Short Soft","Long Loud","Short Loud","Long Soft",
                                         "Up 1","Down 1","Up 2","Down 2"};
    static const char *const clocks[] = {"Grid","Hits","Hits Mirror"};
    static const char *const grooves[] = {"Off","Push 3","Skip 5","Sway 7"};
    static const char *const references[] = {
        "Off", "Sample 1", "Sample 2", "Sample 3", "Sample 4", "Sample 5", "Sample 6", "Sample 7", "Sample 8",
        "MIDI 1", "MIDI 2", "MIDI 3", "MIDI 4", "MIDI 5", "MIDI 6", "MIDI 7", "MIDI 8"};
    static const char *const home_times[] = {"Off","Now","1 bar","2 bars","4 bars","8 bars"};
    static const char *const half_steps[] = {
        "Off","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16"};
    static const char *const phrases[] = {
        "Off","Rise 5","Fall 3","Arch 7",
        "Deja 5 A","Deja 5 B","Deja 5 C","Deja 5 D",
        "Deja 7 A","Deja 7 B","Deja 7 C","Deja 7 D",
        "Same Above","Contra Above","XY 4x4",
        "LFO4 Shape 8","LFO4 Shape 16"
    };
    struct jam *j = cfw_jam_state();
    if (!j)
        return;
    /* Keep descriptors in flash. Stock binds each row to a u32 in this session. */
    static const struct {
        const char *label;
        const char *const *names;
        u16 offset, max;
    } settings[] = {
#define ROW(label, member, list) \
    {label, list, _Generic(&j->member, u32 *: __builtin_offsetof(struct jam, member)), sizeof(list) / sizeof(*list) - 1}
        ROW("Perform FX", classic, fx),
        ROW("Keep Selection", clear_selection, keep),
        ROW("ARP Latch", latch, toggle),
        ROW("Random Steps", span, lengths),
        ROW("Gate Pattern", gates, seeds),
        ROW("Vel Pattern", accents, seeds),
        ROW("Cycles", cycle_track, rows),
        ROW("Cycle 1", cycle_style[0], styles),
        ROW("Cycle 2", cycle_style[1], styles),
        ROW("Cycle 3", cycle_style[2], styles),
        ROW("Cycle 4", cycle_style[3], styles),
        ROW("Line", line, rows),
        ROW("Advance", advance, clocks),
        ROW("Groove", groove, grooves),
        ROW("Phrase", phrase, phrases),
        ROW("Pulse Tools", pulse_on, pulse_modes),
        ROW("Audio CPU", meter, meters),
        ROW("LED palette", palette, palettes),
        ROW("Auto Fill", auto_ref, references),
        ROW("Pulse Avoid", avoid_ref, references),
        ROW("Vary Links", vary_links, toggle),
        ROW("Chain", chain, chains),
        ROW("Energy", energy, energy),
        ROW("Accent Reply", reply, reply),
        ROW("TRG Half", trg_half, half_steps),
        ROW("Wander Home", wander, home_times),
        ROW("Key Reply", key_reply, toggle),
        ROW("USB Grid", usb_grid, usb_choices),
#undef ROW
    };
    (void)ctx;
    for (u32 i = 0; i < sizeof settings / sizeof *settings; i++) {
        u32 offset = settings[i].offset;
        std_function fn = {(void *)offset, 0, fw_fn_manager_word, option_changed};
        fw_menu_option_init(fw_operator_new(OPTION_SIZE), menu, settings[i].label, (u32 *)((u8 *)j + offset),
                            settings[i].max, settings[i].names, &fn);
    }
}

static u32 percent(u32 us)
{
    return us > 29024 ? 1000 : (us * 441 + 6400) / 12800;
}

/* Audio is the sole, non-reentrant writer. On this single core, if an IRQ
 * published during the copy, defer to the next frame. The u32 deltas wrap
 * intentionally. Under 3 s at <= 1 GHz, a window fits in a u32. */
static void meter_sample(struct jam *j)
{
    struct cfw_meter *m = &cfw_ram.meter;
    if (fw_millis - j->stamp < 1000)
        return;
    u32 session = m->session;
    u32 n = m->blocks, total = m->sum, invalid = m->invalid;
    u32 peak = m->peak, late = m->late, last = m->last_ms;
    u32 now = fw_millis, age = now - j->stamp;
    if (n != m->blocks || session != m->session)
        return;
    j->stamp = now;
    j->load = 0;
    m->shown_drops = m->drops;
    if (session != m->epoch)
        return;
    u32 blocks = n - j->blocks;
    if (age < 3000 && blocks && invalid == j->invalid && m->limit && now - last < 1000) {
        j->load = 1 + percent((total - j->sum) / blocks / m->mhz);
        m->shown_peak = percent(peak / m->mhz);
        m->shown_late = late;
    }
    j->blocks = n;
    j->sum = total;
    j->invalid = invalid;
}

void cfw_jam_meter(char *pattern)
{
    struct jam *j = cfw_jam_state();
    if (!j)
        return;
    meter_mode(j);
    if (!j->meter)
        return;
    meter_sample(j);
    struct cfw_meter *m = &cfw_ram.meter;
    u32 mode = j->meter;
    char *p = cfw_put_str(pattern, mode == 1 ? "CPU " : mode == 2 ? "PK " : mode == 3 ? "Late " : "Echo ");
    if (!j->load && mode != 4) {
        *cfw_put_str(p, "--") = 0;
        return;
    }
    u32 value = mode == 1 ? j->load - 1 : mode == 2 ? m->shown_peak : mode == 3 ? m->shown_late : m->shown_drops;
    u32 cap = mode <= 2 ? 999 : 9999;
    p = cfw_put_uint(p, value > cap ? cap : value);
    if (value > cap)
        *p++ = '+';
    if (mode <= 2)
        *p++ = '%';
    *p = 0;
}

/* Advance on the physical first step, even a rest. Each row owns its phase. */
void cfw_cycle_step(void *track, u32 index)
{
    struct jam *j = cfw_jam_state();
    if (!j)
        return;
    /* Never call the listener in the sequencer. Offer the first-step
     * window to the foreground once, independently of Cycles or Auto Fill. */
    u32 row = j->chain_row;
    if (row && track && track == (u8 *)j->buf + 0x10 + (row - 1) * BUF_TRACK_STRIDE) {
        j->chain_due = 0;
        if (!index && ++j->chain_count >= (j->chain == 1 ? 1 : 4)) {
            j->chain_count = 0;
            j->chain_due = 1;
        }
    }
    u32 target = j->cycle_track;
    if (j->last_target != target) {
        cfw_zero(j->turn, sizeof j->turn);
        j->last_target = (u8)target;
    }
    /* A direct key or Repeat still consumes the pending reset. */
    if (!track || index || !target || !j->buf)
        return;
    u32 off = (u32)track - (u32)j->buf - 0x10;
    if (off >= NUM_TRACKS * BUF_TRACK_STRIDE || off % BUF_TRACK_STRIDE)
        return;
    u32 t = off / BUF_TRACK_STRIDE;
    if (t >= 8)
        j->turn[t - 8] = (j->turn[t - 8] & 3) + 1;
}

/* Both callers validate the MIDI source before indexing its per-row counter. */
static u32 cycle_style(const struct jam *j)
{
    u32 row = j->source - 9, turn = j->turn[row];
    if (!turn || turn > 4 || (j->cycle_track != 9 && j->cycle_track != row + 1))
        return 0;
    return j->cycle_style[turn - 1];
}

/* Only inside a playing MIDI trig, after Chance and Randomize. */
s32 cfw_cycle_param(u32 id, s32 value)
{
    enum { MIDI_GATE = 1 };
    struct jam *j = cfw_jam_state();
    if (!j || value <= 0 || j->source < 9 || j->source > 16)
        return value;
    u32 style = j->cycle_track ? cycle_style(j) : 0;
    if (id == SP_VOLUME && value <= 127) {
        if (style == 3 || style == 5 || style == 8)
            return value > 24 ? value - 24 : 1;
        if (style == 4 || style == 6 || style == 7)
            return value < 103 ? value + 24 : 127;
    } else if (id == MIDI_GATE && value <= 3840) {
        if (style == 1 || style == 5 || style == 7)
            value = value > 1 ? value / 2 : 1;
        if (style == 2 || style == 6 || style == 8)
            value = value < 1920 ? value * 2 : 3840;
        if (j->gate_attack) {
            value = j->gate_attack == 1 ? value * 3 / 4 : value >> (j->gate_attack - 1);
            return value ? value : 1;
        }
    }
    return value;
}

/* The first byte is the length. The combined phases repeat within 3*5*7. */
static const s8 accents[][8] = {{1}, {3,24,-12,0}, {5,22,0,-16,14,-8}, {7,24,-8,0,16,-14,8,-6}};
/* Common downbeat. Adjacent A/B and C/D answer by changing direction. */
static const s8 contours[][8] = {
    {1}, {5,0,1,2,-1,0}, {3,0,-1,-2}, {7,0,1,2,3,2,1,-1},
    {5,0,2,0,1,-1}, {5,0,-2,0,-1,1}, {5,0,1,3,2,-2}, {5,0,-1,-3,-2,2},
    {7,0,2,1,0,3,-1,1}, {7,0,-2,-1,0,-3,1,-1},
    {7,0,1,0,2,0,3,2}, {7,0,-1,0,-2,0,-3,-2}
};

_Static_assert(sizeof contours / sizeof *contours == SAME_ABOVE, "Check Phrase menu offsets");

static s32 line_value(const s8 table[][8], u32 preset, u32 pos)
{
    u32 count = table == accents ? sizeof accents / sizeof *accents : sizeof contours / sizeof *contours;
    const s8 *p = table[preset < count ? preset : 0];
    return p[1 + pos % (u32)p[0]];
}

const u8 *cfw_line_led(u32 row, u32 pos)
{
    struct jam *j = cfw_jam_state();
    if (!j || j->advance || (j->line != 9 && j->line != row + 1))
        return 0;
    s32 g = line_value(accents, j->groove, pos);
    if (g)
        return jam_colour(j, g > 0 ? ACCENT_UP : ACCENT_DOWN);
    if (j->phrase >= XY_PATH)
        return clock_pitch(j->phrase, pos) ? jam_colour(j, PITCH) : 0;
    return j->phrase < SAME_ABOVE && line_value(contours, j->phrase, pos) ? jam_colour(j, PITCH) : 0;
}

extern const u16 fw_scale_masks[];
/* Start strictly beyond the input pitch. A partial move at either edge
 * is discarded, including on scales with only one note per octave. */
static s32 walk_degrees(const struct jam *j, s32 value, s32 delta)
{
    u32 sc[2];
    cfw_scale_of(j->source - 1, sc);
    u32 mask = sc[0] < SCALES ? fw_scale_masks[sc[0]] : 0xfff;
    s32 sign = delta < 0 ? -1 : 1, n = value;
    for (u32 i = 0; i < 36; i++) {
        n += sign;
        if (n < 12 || n > 127)
            break;
        if ((mask >> ((n + 12 - (s32)(sc[1] % 12)) % 12)) & 1) {
            delta -= sign;
            if (!delta)
                return n;
        }
    }
    return value;
}

/* Follow the last sounding pitch class at the nearest octave, or invert
 * its movement from the first note in the target scale. Limit contrary
 * motion to one octave. Off-scale pivots and notes keep the written pitch. */
static s32 answer(struct jam *j, s32 value)
{
    u32 ref = j->melody;
    if (!ref)
        return value;
    int dev = mono_device(j);
    u32 leader = (ref >> 14) & 31, target = (ref >> 19) & 31;
    if (j->cancel || dev < 0 || ref >> 24 != melody_pattern() ||
        ((u32)dev & 15) == (leader & 15) || (target != leader && target != (u32)dev)) {
        j->melody = 0;
        return value;
    }
    j->melody = (ref & ~(31u << 19)) | (u32)dev << 19;
    s32 pitch = ref & 127, first = (ref >> 7) & 127;
    if (j->phrase == SAME_ABOVE) {
        s32 near = value + (pitch + 132 - value + 5) % 12 - 5;
        return near < 12 ? near + 12 : near > 127 ? near - 12 : near;
    }
    u32 sc[2];
    cfw_scale_of(j->source - 1, sc);
    u32 mask = sc[0] < SCALES ? fw_scale_masks[sc[0]] : 0xfff;
    s32 root = sc[1] % 12, dir = pitch < first ? -1 : 1, delta = 0;
    if (pitch - first > 12 || first - pitch > 12 ||
        !((mask >> ((pitch + 12 - root) % 12)) & 1))
        return value;
    for (s32 n = first; n != pitch; n += dir) {
        int in_scale = (mask >> ((n + 12 - root) % 12)) & 1;
        if (!in_scale && n == first)
            return value;
        if (in_scale)
            delta -= dir;
    }
    return delta ? walk_degrees(j, value, delta) : value;
}

s32 cfw_line_param(void *step, u32 id, s32 value)
{
    struct jam *j = cfw_jam_state();
    if (!j || step != j->line_step || j->source < 9 || j->source > 16)
        return value;
    s32 direction = (j->key_line & 2) ? -1 : 1;
    if (id == SP_VOLUME && j->key_line && value > 0 && value <= 127) {
        value += direction * line_value(accents, j->groove, j->index_line);
        return value > 127 ? 127 : value < 1 ? 1 : value;
    }
    if (id != SP_NOTE || value < 12 || value > 127)
        return value;
    /* The contour starts at the Cycle result. Combining the deltas would
     * lose the fallback at either end of the range or on a chromatic note. */
    /* Keep direct input, automation and inherited pitch out of Cycles. */
    if (j->grid_pitch && j->cycle_track) {
        u32 style = cycle_style(j);
        if (style >= 9 && style <= 12 && !(U8(step, STEP_MASK + 3) & (MASK_CXTL >> 24)) &&
            (U8(step, STEP_MASK) & (1u << SP_NOTE))) {
            s32 n = style > 10 ? 2 : 1;
            value = walk_degrees(j, value, style & 1 ? n : -n);
        }
    }
    if (j->key_line >> 2) {
        s32 delta = direction * ((j->key_line >> 2) - 8);
        return delta ? walk_degrees(j, value, delta) : value;
    }
    if (j->key_line && above(j))
        return answer(j, value);
    s32 delta = j->key_line && j->phrase < SAME_ABOVE ?
                direction * line_value(contours, j->phrase, j->index_line) : 0;
    return delta ? walk_degrees(j, value, delta) : value;
}

/* Live Euclidean distribution. The foreground publishes one bounded lookup
 * table. The sequencer never writes a step, allocates memory or runs a search. */

static u8 *pulse_step(struct jam *j, u32 i)
{
    return (u8 *)j->buf + BUF_STEP0 + j->pulse.track * BUF_TRACK_STRIDE + i * BUF_STEP_SIZE;
}

void *cfw_pulse_source(void *step)
{
    struct jam *j = cfw_jam_state();
    if (!j || j->pulse.state != 1 || (on_fill(j) && !j->fill))
        return step;
    u32 off = (u32)step - (u32)pulse_step(j, 0);
    if (off >= j->pulse.length * BUF_STEP_SIZE || off % BUF_STEP_SIZE)
        return step;
    u32 from = j->pulse.map[off / BUF_STEP_SIZE];
    if (from) {
        u8 *source = pulse_step(j, from - 1);
        /* Undo can remove a source while its pattern is waiting for Fill. */
        return source == step || cfw_step_on(source) ? source : step;
    }
    /* Preserve stock processing of an originally empty slot. */
    return cfw_step_on(step) ? 0 : step;
}

/* Only the foreground updates pins. Keep the published playback map
 * independent so the sequencer never has to unpack a bit. */
static inline int pulse_pinned(const struct pulses *p, u32 i)
{
    return p->keep[i >> 3] & (1u << (i & 7));
}

static inline void pulse_pin(struct pulses *p, u32 i, int on)
{
    u8 *byte = &p->keep[i >> 3];
    u32 bit = 1u << (i & 7);
    *byte = (u8)(on ? *byte | bit : *byte & ~bit);
}

const u8 *cfw_pulse_led(u32 t, u32 s)
{
    static const u8 cursor[] = {255,255,255}, gap[] = {0,0,0};
    struct jam *j = cfw_jam_state();
    if (!j || j->pulse.state != 1 || t != j->pulse.track || s >= j->pulse.length)
        return 0;
    struct pulses *p = &j->pulse;
    if (s == p->cursor)
        return cursor;
    if (pulse_pinned(p, s))
        return jam_colour(j, p->map[s] ? PIN : REST);
    return p->map[s] ? jam_colour(j, HIT) : gap;
}

static void pulse_number(const char *label, u32 n)
{
    char msg[28];
    *cfw_put_uint(cfw_put_str(msg, label), n) = 0;
    cfw_toast(msg);
}

/* Only the foreground inspects the track. Until Store, body is unused:
 * keep a byte per step to detect Undo/Redo changing eligibility. */
static u8 pulse_kind(struct jam *j, u32 i)
{
    u8 *st = pulse_step(j, i);
    s16 note;
    if (!cfw_step_on(st))
        return 0;
    if ((st[STEP_MASK + 3] & (MASK_CXTL >> 24)) ||
        (j->pulse.track >= MOD_TRACKS && (!cfw_param(st, SP_NOTE, &note) || note < 12)))
        return 2;
    return 1;
}

static u32 pulse_length(struct jam *j, u32 t)
{
    void *trk = VFN(j->buf, PV_VT_TRACK, void *, int)(j->buf, (int)t);
    return cfw_step_ok(trk) ? VFN(trk, TRACK_VT_LEN, u32)(trk) : 0;
}

/* Only the foreground reads the other row. A snapshot reserves written
 * positions, including automation, before Chance, Fill or any live map. */
static const char *avoid_check(struct jam *j)
{
    struct pulses *p = &j->pulse;
    u32 src = j->avoid_ref - 1;
    if (src >= NUM_TRACKS || src == p->track)
        return "Choose other row";
    if (pulse_length(j, src) != p->length)
        return "Match lengths";
    u32 pattern = U32(fw_app_obj + APP_PATMGR, PM_PLAYING);
    u32 num = 0, den = 0;
    for (u32 k = 0; k < 2; k++) {
        void *track = VFN(j->buf, PV_VT_TRACK, void *, int)(j->buf, k ? p->track : src);
        if (!cfw_step_ok(track))
            return "Check tracks";
        u32 a = VFN(track, TRACK_VT_SPEED_NUM, u32)(track);
        u32 b = VFN(track, TRACK_VT_SPEED_DEN, u32)(track);
        if (a - 1u >= 255 || b - 1u >= 255 || (k && (a != num || b != den)))
            return "Match speeds";
        num = a;
        den = b;
    }
    u8 mask[8] = {0};
    u32 used = 0;
    u8 *step = (u8 *)j->buf + BUF_STEP0 + src * BUF_TRACK_STRIDE;
    for (u32 i = 0; i < p->length; i++, step += BUF_STEP_SIZE) {
        if (!cfw_step_ok(step))
            return "Check source";
        if (cfw_step_on(step)) {
            mask[i >> 3] |= (u8)(1u << (i & 7));
            used++;
        }
    }
    if (!used || used == p->length)
        return used ? "No room" : "Empty source";
    if (p->state) {
        if (j->avoid_src != src + 1 || j->avoid_pattern != pattern ||
            j->avoid_num != num || j->avoid_den != den)
            return "Source changed";
        for (u32 i = 0; i < sizeof mask; i++)
            if (mask[i] != j->avoid_mask[i])
                return "Source changed";
    } else {
        j->avoid_src = (u8)(src + 1);
        j->avoid_pattern = (u8)pattern;
        j->avoid_num = (u8)num;
        j->avoid_den = (u8)den;
        cfw_copy(j->avoid_mask, mask, sizeof mask);
    }
    return 0;
}

static int avoid_slot(const struct jam *j, u32 i)
{
    return j->avoid_src && (j->avoid_mask[i >> 3] & (1u << (i & 7)));
}

static char *pulse_row(char *p, u32 t)
{
    *p++ = t < 8 ? 'S' : 'M';
    *p++ = '1' + (t & 7);
    return p;
}

static void avoid_message(const struct jam *j, const char *what)
{
    char msg[28];
    char *p = pulse_row(msg, j->pulse.track);
    if (what)
        p = cfw_put_str(p, what);
    else
        p = cfw_put_str(cfw_put_uint(cfw_put_str(p, " Pulses "), j->pulse.count), " Avoid ");
    *pulse_row(p, j->avoid_src - 1u) = 0;
    cfw_toast(msg);
}

void cfw_pulse_validate(struct jam *j)
{
    struct pulses *p = &j->pulse;
    if (p->state != 1)
        return;
    if (cfw_ptr_ok(j->buf) && PTR((u8 *)fw_app_obj + APP_CTRL + CTRL_SEL, SEL_PVIEW) == j->buf &&
        p->length == pulse_length(j, p->track) && (!j->avoid_src || !avoid_check(j))) {
        u32 i = 0;
        while (i < p->length && p->body[i][0] == pulse_kind(j, i))
            i++;
        if (i == p->length)
            return;
    }
    p->state = 0;
    cfw_colors_refresh_pads();
}

/* Only the active positions are published. Keeping this copy out of line
 * lets both ARM targets use post-indexed byte transfers under the lock. */
static __attribute__((noinline)) void pulse_copy(volatile u8 *dst, const u8 *src, u32 n)
{
    do {
        *dst++ = *src++;
    } while (--n);
}

/* The draft uses body[][0] for source validation. The other bytes are
 * available until Store replaces the draft with the step payloads. */
#define MUTATION(p) ((p)->body[0][1])
#define GROOVE(p) ((p)->body[0][2])

/* Walk a 3x3 pad in a continuous snake using a single knob. Start at its
 * centre. The coordinates select strengths, never samples or MIDI pitches. */
static const char *const xy_labels[] = {
    "XY 0 0", "XY 1 0", "XY 2 0", "XY 2 1", "XY 1 1", "XY 0 1", "XY 0 2", "XY 1 2", "XY 2 2"
};

static void groove_order(const struct jam *j, u32 *order, u32 hits)
{
    static const u8 corner[4][16] = {
        {96,12,35,18,83,24,29,5,92,14,53,9,80,31,45,28},
        {18,37,91,13,36,15,88,39,27,38,84,34,11,12,95,14},
        {88,27,15,71,19,34,82,16,43,61,35,29,78,20,33,74},
        {44,71,8,79,10,85,15,47,42,75,35,87,11,64,21,95}
    };
    const struct pulses *p = &j->pulse;
    u32 index = GROOVE(p), x = index % 3, y = index / 3;
    if (y == 1)
        x = 2 - x;
    u16 weights[16];
    for (u32 i = 0; i < 16; i++)
        weights[i] = (2-y) * ((2-x)*corner[0][i] + x*corner[1][i]) +
                     y * ((2-x)*corner[2][i] + x*corner[3][i]);
    /* Repeat the 16 strengths on longer rows. Scan equal scores in actual
     * step order, skip protected slots, then rotate in free space like Stack.
     * At most 16 distinct scores. This work runs before the audio lock. */
    order[0] = order[1] = 0;
    while (hits) {
        u32 best = 0;
        for (u32 i = 0; i < 16; i++)
            if (weights[i] > best)
                best = weights[i];
        if (!best)
            break;
        u32 rank = 0;
        for (u32 i = 0; i < p->length && hits; i++) {
            if (pulse_pinned(p, i) || avoid_slot(j, i))
                continue;
            if (weights[i & 15] == best) {
                order[rank >> 5] |= 1u << (rank & 31);
                hits--;
            }
            rank++;
        }
        for (u32 i = 0; i < 16; i++)
            if (weights[i] == best)
                weights[i] = 0;
    }
}

/* Enumerate the free hit/rest pairs in a permuted order. The prime stride
 * exceeds every possible count on 64 steps. Each new draw starts from
 * Stack again and carries the chosen hit's original source with it. */
static void mutate(struct jam *j, u8 *map, u32 hits, u32 free)
{
    struct pulses *p = &j->pulse;
    u32 draw = MUTATION(p);
    if (!draw || !hits || hits >= free)
        return;
    u32 pick = (draw - 1) * 1031u + 17u;
    u32 on = pick % hits, off = (pick / hits) % (free - hits);
    u32 src = p->length, dst = p->length;
    for (u32 i = 0; i < p->length; i++) {
        if (pulse_pinned(p, i) || avoid_slot(j, i))
            continue;
        if (map[i]) {
            if (!on--)
                src = i;
        } else if (!off--)
            dst = i;
    }
    if (src < p->length && dst < p->length) {
        map[dst] = map[src];
        map[src] = 0;
    }
}

static void distribute(struct jam *j, u32 id, s32 delta)
{
    struct pulses *p = &j->pulse;
    u32 n = p->length, free = 0, fixed = 0, seed = 0, rank = 0;
    if (!n || n > NUM_STEPS)
        return;
    u8 map[NUM_STEPS];
    u32 style = pulse_style(j);
    int follow = style == PULSE_FOLLOW;
    s32 d = delta > 64 ? 64 : delta < -64 ? -64 : delta;
    u8 flags = pulse_flags(j);
    if (id < 12)
        flags |= PULSE_EDITED;
    if (id == 12)
        p->cursor = (p->cursor + n * 64 + d) % n;
    int old_pin = pulse_pinned(p, p->cursor);
    if (id == 13)
        pulse_pin(p, p->cursor, d > 0);
    for (u32 i = 0; i < n; i++) {
        u8 kind = pulse_kind(j, i);
        p->body[i][0] = kind;
        map[i] = kind ? i + 1 : 0;
        if (kind == 2)
            pulse_pin(p, i, 1);
        else if (kind && !seed && (!follow || !pulse_pinned(p, i)))
            seed = i + 1;
        if (!pulse_pinned(p, i)) {
            if (!avoid_slot(j, i))
                free++;
        } else if (map[i]) {
            if (avoid_slot(j, i)) {
                if (id == 13)
                    pulse_pin(p, p->cursor, old_pin);
                cfw_toast("Pinned conflict");
                return;
            }
            fixed++;
        }
    }
    if (j->avoid_src && !free && !fixed) {
        if (id == 13)
            pulse_pin(p, p->cursor, old_pin);
        cfw_toast("No room");
        return;
    }
    if (!seed && !(follow && fixed)) {
        p->state = 0;
        cfw_toast("Need a note");
        return;
    }
    /* Passing through Follow with every source pinned must not erase the
     * requested density. With no seed, free positions still map to zero. */
    s32 count = seed || id == PULSE_REMAP ? p->count + (id == 10 ? d : 0) : (s32)fixed;
    p->count = count < (s32)fixed ? fixed : count > (s32)(fixed + free) ? fixed + free : (u32)count;
    int draw = style == PULSE_DRAW;
    int xy = j->pulse_on >= 9;
    if (xy && id == 11) {
        s32 next = (p->flags & PULSE_EDITED) ? GROOVE(p) + d : 4;
        GROOVE(p) = next < 0 ? 0 : next > 8 ? 8 : next;
    } else if (draw && id == 11) {
        /* From an untouched row, let the first turn establish Stack. */
        s32 next = (p->flags & PULSE_EDITED) ? MUTATION(p) + d : 0;
        MUTATION(p) = next < 0 ? 0 : next > 128 ? 128 : next;
    }
    p->rotate = free ? (p->rotate + free * 64 + (id == 11 && !draw ? d : 0)) % free : 0;
    u32 hits = p->count - fixed;
    u32 order[2];
    int stack = style == PULSE_STACK || draw;
    if (xy)
        groove_order(j, order, hits);
    else if (stack) {
        /* Split the space between hits before filling shorter gaps. Rank
         * only free slots. Repeated positions for uneven lengths count once.
         * Every density is a prefix of the same order, independent of history. */
        order[0] = order[1] = 0;
        for (u32 i = 0, left = hits; i < 64 && left; i++) {
            u32 at = ((__builtin_bitreverse32(i) >> 26) * free) >> 6;
            u32 bit = 1u << (at & 31);
            if (!(order[at >> 5] & bit)) {
                order[at >> 5] |= bit;
                left--;
            }
        }
    }
    /* A displaced step can still seed later slots in Follow. */
    u32 last = seed;
    for (u32 i = 0; i < n; i++) {
        if (!(flags & PULSE_EDITED) || pulse_pinned(p, i))
            continue;
        if (follow && map[i])
            last = map[i];
        if (avoid_slot(j, i)) {
            map[i] = 0;
            continue;
        }
        u32 at = (rank++ + free - p->rotate) % free;
        int hit = stack ? (order[at >> 5] >> (at & 31)) & 1 : (at * hits) % free < hits;
        map[i] = hit ? (map[i] ? map[i] : last) : 0;
    }
    if (draw && !xy && (flags & PULSE_EDITED))
        mutate(j, map, hits, free);
    p->touched = (p->touched & ~PULSE_DRAW) | style;
    cfw_edit_lock();
    pulse_copy(p->map, map, n);
    p->flags = flags;
    p->state = 1;
    cfw_edit_unlock();
    if (id == PULSE_REMAP)
        return;
    if (id == 13)
        pulse_number(pulse_pinned(p, p->cursor) ? "Pinned " : "Free ", p->cursor + 1);
    else if (id == 12)
        pulse_number("Step ", p->cursor + 1);
    else if (id == 11 && xy)
        cfw_toast(xy_labels[GROOVE(p)]);
    else if (id == 11 && draw)
        pulse_number(!hits || hits == free ? "No swap / seed " : "Mutate seed ", MUTATION(p));
    else if (id == 11)
        pulse_number("Rotate ", p->rotate);
    else if (seed && on_fill(j) && cfw_gate_of(pulse_step(j, seed - 1)) == 4)
        pulse_number("No Fill / hits ", p->count);
    else if (j->avoid_src)
        avoid_message(j, 0);
    else
        pulse_number(xy ? "XY hits " : draw ? "Mutate hits " : stack ? "Stack " : "Pulses ", p->count);
}

static void pulse_store(struct jam *j, u8 *ctrl, u32 id, s32 delta)
{
    struct pulses *p = &j->pulse;
    if (p->state == 1 && j->avoid_src) {
        avoid_message(j, " Preview only / ");
        return;
    }
    if (cfw_seq_playing(fw_app_obj)) {
        cfw_toast("Stop first");
        return;
    }
    if (p->state == 1) {
        cfw_pulse_validate(j);
        if (!p->state) {
            cfw_toast("Source changed");
            return;
        }
        if (!p->count) {
            cfw_toast("No pulses");
            return;
        }
        for (u32 i = 0; i < p->length; i++)
            if (p->map[i]) {
                u8 *src = pulse_step(j, p->map[i] - 1);
                cfw_copy(p->body[i], src + 4, BUF_STEP_SIZE - 4);
            }
        p->state = 2;
        cfw_toast("Pick empty var");
        return;
    }
    for (u32 i = 0; i < NUM_STEPS; i++)
        if (!cfw_step_ok(pulse_step(j, i)) || cfw_step_on(pulse_step(j, i))) {
            p->state = 2;
            cfw_toast("Need empty var");
            return;
        }
    if (p->state == 2 && id == 14 && delta > 0)
        p->state = 3;
    else if (p->state == 3 && id == 13 && delta > 0) {
        cfw_edit_begin(ctrl, "Pulses");
        cfw_edit_lock();
        for (u32 i = 0; i < p->length; i++)
            if (p->map[i])
                cfw_copy(pulse_step(j, i) + 4, p->body[i], BUF_STEP_SIZE - 4);
        p->state = 0;
        cfw_edit_unlock();
        p->touched |= PULSE_CONFIRMED;
        cfw_toast("Pulses saved");
        return;
    }
    cfw_toast(p->state == 3 ? "4 Repeat + Save" : "5 Move + Arm");
}

/* Keep turns from one successful confirmation out of every other page.
 * A fresh press also recovers from a lost release, even before Shift. */
int cfw_repeat_guard(u32 slot, u32 val)
{
    struct jam *j = cfw_jam_state();
    if (!j)
        return 0;
    if (slot == IN_KNOB)
        return !!(j->pulse.touched & PULSE_CONFIRMED);
    if (val == IN_PRESS || val == IN_RELEASE)
        j->pulse.touched &= (u8)~PULSE_CONFIRMED;
    if (val == IN_PRESS)
        j->pulse.touched &= (u8)~(1u << (13 - 10));
    return 0;
}

int cfw_pulse_input(u32 slot, u32 id, u32 val)
{
    struct jam *j = cfw_jam_state();
    if (!j)
        return 0;
    u32 bit = 1u << (id - 10);
    if (slot == IN_TOUCH && val != IN_PRESS) {
        int ours = !!(j->pulse.touched & bit);
        if (val == IN_RELEASE)
            j->pulse.touched &= (u8)~bit;
        return ours;
    }
    if (!j->pulse_on || !(cfw_ram.view.shift & 1))
        return 0;
    u8 *ctrl = (u8 *)fw_app_obj + APP_CTRL, *mode = PTR(ctrl, CTRL_MODE), *sel = ctrl + CTRL_SEL;
    if (!cfw_is_step_grid(mode) || U8(mode, 0x18) || U32(mode, MODE_VARIATION_ROWS) || U8(mode, MODE_LIVE_REC) ||
        U32(mode, MODE_PRESSED) || U32(mode, MODE_PRESSED + 4) || U32(mode, MODE_PRESSED + 8) ||
        U32(mode, MODE_PRESSED + 12))
        return 0;
    struct pulses *p = &j->pulse;
    u32 rows = U32(sel, SEL_TRACKS) & 0xffff;
    if (!p->state && !rows)
        return 0;
    if (slot == IN_TOUCH) {
        p->touched |= bit;
        cfw_ram.view.shift |= 2;
        return 1;
    }
    if (!val)
        return 1;
    if (id == 14 && (s32)val < 0) {
        p->state = 0;
        cfw_toast("Pulses off");
    } else {
        if (!rows || (rows & (rows - 1)) || !cfw_ptr_ok(j->buf) || PTR(sel, SEL_PVIEW) != j->buf) {
            cfw_toast("Select one track");
            return 1;
        }
        u32 t = __builtin_ctz(rows);
        if ((t >= 8) != !!U8(mode, MODE_BANK) || (p->state && p->track != t)) {
            cfw_toast("Select same row");
            return 1;
        }
        u32 n = pulse_length(j, t);
        if (!n || n > NUM_STEPS || (p->state && n != p->length)) {
            if (p->state == 1) {
                p->state = 0;
                cfw_colors_refresh_pads();
            }
            cfw_toast("Check length");
            return 1;
        }
        if (p->state == 1 && j->avoid_src) {
            cfw_pulse_validate(j);
            if (!p->state) {
                cfw_toast("Source changed");
                return 1;
            }
        }
        if (!p->state) {
            if (id == 14) {
                cfw_toast("Set pulses first");
                return 1;
            }
            p->length = n;
            p->track = t;
            j->avoid_src = 0;
            if (j->avoid_ref) {
                const char *why = avoid_check(j);
                if (why) {
                    cfw_toast(why);
                    return 1;
                }
            }
            p->count = p->cursor = p->rotate = p->flags = 0;
            MUTATION(p) = 0;
            GROOVE(p) = 4;
            cfw_zero(p->keep, sizeof p->keep);
            for (u32 i = 0; i < n; i++)
                p->count += !!cfw_step_on(pulse_step(j, i));
        }
        if (id == 14 || p->state > 1)
            pulse_store(j, ctrl, id, (s32)val);
        else
            distribute(j, id, (s32)val);
    }
    cfw_colors_refresh_pads();
    return 1;
}
