/* Keep whole tracks through Perform transitions. Stock's Perform pad
 * groups tracks sharing one MIDI channel. Use the single-track setter. */
#include "jam.h"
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
    refresh(ctrl);
    return 1;
}

void cfw_jam_button(void *l, u32 a, u32 b, u32 c)
{
    u8 *ctrl = (u8 *)l - APP_LISTENER + APP_CTRL, *sel = ctrl + CTRL_SEL;
    void *before = PTR(ctrl, CTRL_MODE);
    u32 bank = !!U8(sel, SEL_SYNTH_BANK), rows = U32(sel, SEL_TRACKS) >> (8 * bank) & 255;
    int was = performing(ctrl);
    fw_in_button(l, a, b, c);
    if (!rows || bank != !!U8(sel, SEL_SYNTH_BANK) || U32(sel, SEL_TRACKS) || U8(l, LISTENER_SHIFT))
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

/* No channel inference. Only a synchronous note from the sequencer can
 * establish a route. Live keyboard notes and delayed sends have no source. */
void cfw_jam_route(u32 ch)
{
    struct jam *j = cfw_jam_state();
    if (j && j->source > 8 && j->source <= NUM_TRACKS)
        j->dest[j->source - 9] = (u8)(ch + 1);
}

void cfw_jam_trigger(void *step, void *ctx, void *event)
{
    struct jam *j = cfw_jam_state();
    u32 off = j ? (u32)ctx - (u32)j->buf - BUF_CTX : ~0u;
    if (!j || !j->buf || off >= NUM_TRACKS * BUF_TRACK_STRIDE || off % BUF_TRACK_STRIDE || !cfw_step_on(step)) {
        fw_trigger_step(step, ctx, event);
        return;
    }
    u32 t = off / BUF_TRACK_STRIDE;
    j->source = (u8)(t + 1);
    fw_trigger_step(step, ctx, event);
    j->source = 0;
    if (!(U8(step, STEP_MASK + 3) & (MASK_CXTL >> 24)) && !(cfw_ram.rnd_x == RND_THIN && cfw_thin_muted(step)))
        j->hit[t] = fw_millis | 1u;
}

const u8 *cfw_jam_led(void *ctrl, u32 row)
{
    static const u8 flash[2][3] = {{106, 255, 93}, {255, 185, 255}};
    struct jam *j = cfw_jam_state();
    static const u8 dim[2][3] = {{26, 64, 23}, {64, 46, 64}};
    if (!j || !performing(ctrl) || keyboard(ctrl) || !(j->lit & (1u << row)))
        return 0;
    u32 muted = U32(PTR(ctrl, CTRL_STEP_MODE), MODE_MUTE) >> (row + 8 * j->bank);
    return (muted & 1 ? dim : flash)[j->bank];
}

void cfw_jam_main(struct jam *j, void *app, void *buf)
{
    u8 *ctrl = (u8 *)app + APP_CTRL;
    j->buf = buf;
    if (!performing(ctrl) || keyboard(ctrl)) {
        j->lit = 0;
        return;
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
