/* Settings > Track Colors (canvas step 47): each sample track's colour from the 12-colour palette, or Stock Polyend.
 *
 *   encoder          the track's colour (live on the pads)
 *   Shift + encoder  the track; a select pad (rightmost pad of a row) picks it too
 *   top key          DEFAULT: this track back to its own colour
 *   bottom key       STOCK POLYEND on / off (stock's pad colours)
 *   click            keep;  Back: the colours as they were on entry
 *
 * A change is saved once the screen has closed, however it was left (cfw_tcol_tick).
 * Tracks 9..16 (the MIDI bank) show the same colours, lighter (ui_track_color). The choice is saved with the other
 * FreePlay settings (settings.c cfg_file.tcol, tcol_stock). */
#include "slice.h"
#include "dlw.h"
#include "ui.h"

#define ENTRY_STOCK 0x100u /* tc[0]: Stock was on when the screen opened */
#define TC_DIRTY 0x200u    /* tc[0]: a colour changed, not saved yet */

void cfw_menu_build_tcol(void *ctx, void *menu) { (void)ctx, (void)menu; } /* no rows: the panel is the screen */

/* main loop (colors.c's tick): the colours saved once the screen is gone */
void cfw_tcol_tick(void)
{
    u32 *tc = cfw_pages_tc();
    if (tc && tc[0] & TC_DIRTY && cfw_ram.view.wmode != WMODE_TCOL) {
        tc[0] &= ~TC_DIRTY;
        cfw_settings_save();
    }
}


extern void fw_menu_back(void *scr);

#define LX0 (UI_LKEY_W + 6)
#define LX1 118
#define ROW_Y 30
#define GX0 128
#define GX1 312
#define GY0 32
#define CELL_W ((GX1 - GX0) / 4)
#define CELL_H 38

static int live(void)
{
    struct cfw_view *v = &cfw_ram.view;
    return v->wmode == WMODE_TCOL && cfw_view_alive(v) &&
           cfw_ram.screen.magic == SCREEN_MAGIC && cfw_pages_tc();
}

void cfw_tcol_enter(void)
{
    u32 *tc = cfw_pages_tc();
    if (tc && cfw_ram.screen.magic == SCREEN_MAGIC)
        tc[0] = (tc[0] & TC_DIRTY) | (cfw_ram.screen.tcol_stock ? ENTRY_STOCK : 0), tc[1] = cfw_ram.screen.tcol;
}

static void set_pal(u32 t, u32 k)
{
    struct cfw_screen *sc = &cfw_ram.screen;
    sc->tcol = (sc->tcol & ~(15u << 4 * t)) | k << 4 * t;
    sc->tcol_stock = 0; /* a colour picked: FreePlay's colours */
}

int cfw_tcol_input(u32 kind, u32 id, u32 val)
{
    if (!live())
        return 0;
    struct cfw_view *v = &cfw_ram.view;
    struct cfw_screen *sc = &cfw_ram.screen;
    u32 *tc = cfw_pages_tc(), t = tc[0] & 7;
    int pads = 0;
    if (kind == IN_PAD) { /* a select pad: that track */
        if (id % LED_COLS != SELECT_COL || id / LED_COLS >= 8)
            return 0;
        if (val == IN_PRESS)
            tc[0] = (tc[0] & ~7u) | id / LED_COLS;
    } else if (kind == IN_ENC) {
        s32 d = (s32)val;
        if (v->shift)
            tc[0] = (tc[0] & ~7u) | (u32)((s32)t + d % 8 + 8) % 8;
        else
            set_pal(t, (u32)((s32)ui_track_pal(t) + d % TRACK_PAL + TRACK_PAL) % TRACK_PAL), pads = 1;
    } else if (kind == IN_KEY) {
        if (id != BTN_TOP && id != BTN_BOT && id != BTN_CLICK && id != BTN_BACK)
            return 0;
        if (val != IN_PRESS)
            return 1;
        if (id == BTN_TOP) {
            set_pal(t, t), pads = 1;
        } else if (id == BTN_BOT) {
            sc->tcol_stock = !sc->tcol_stock, pads = 1;
        } else { /* the submenu has no rows: stock's Back / click would do nothing, so leaving is done here */
            if (id == BTN_BACK) { /* Back: the colours as they were, nothing to save */
                sc->tcol = tc[1], sc->tcol_stock = (tc[0] & ENTRY_STOCK) != 0;
                tc[0] &= ~TC_DIRTY;
                cfw_colors_refresh_pads();
            }
            if (v->ctx) /* (the tick saves once the screen is gone) */
                fw_menu_back(v->ctx);
            return 1;
        }
    } else {
        return 0; /* knobs: stock's */
    }
    if (pads)
        tc[0] |= TC_DIRTY, cfw_colors_refresh_pads();
    VFN(v->disp, DISP_REFRESH, void, u32)(v->disp, (u32)v->slot);
    return 1;
}

int cfw_tcol_render(void *w)
{
    u32 *tc = cfw_pages_tc();
    int stock = cfw_ram.screen.tcol_stock;
    (void)w;
    ui_begin(UI_PANEL | UI_BG);
    if (!tc) {
        ui_end();
        return 0;
    }
    u32 t = tc[0] & 7, cur = ui_track_pal(t);
    ui_leftkeys("DEFAULT", "STOCK", stock ? 1 : 2, UI_BLUE);
    char b[12];
    for (u32 k = 0; k < 8; k++) { /* the tracks */
        int y = ROW_Y + (int)k * UI_ROW_H;
        if (k == t)
            ui_rect(UI_CELL, LX0, y, LX1, y + UI_ROW_H - 3, 3);
        ui_rect(stock ? UI_DIM : ui_track_color(k), LX0 + 5, y + 4, LX0 + 17, y + UI_ROW_H - 7, 2);
        ui_put_track(b, k);
        ui_text(LX0 + 24, y + (UI_ROW_H - 3 - (int)ui_font_h(UI_S)) / 2, UI_S, k == t ? UI_TEXT : UI_SUB, 0, b);
    }
    for (u32 k = 0; k < TRACK_PAL; k++) { /* the palette */
        int x = GX0 + (int)(k % 4) * CELL_W, y = GY0 + (int)(k / 4) * CELL_H;
        if (k == cur && !stock)
            ui_rect(UI_TEXT, x, y, x + CELL_W - 4, y + CELL_H - 4, 5);
        ui_rect(ui_pal_rgb[k], x + 3, y + 3, x + CELL_W - 7, y + CELL_H - 7, 3);
    }
    int ny = GY0 + 3 * CELL_H + 8;
    ui_text((GX0 + GX1) / 2, ny, UI_M, UI_TEXT, OPT_CENTERX, stock ? "Stock Polyend" : ui_pal_name[cur]);
    ui_text((GX0 + GX1) / 2, ny + 26, UI_S, UI_DIM, OPT_CENTERX, "Shift + turn: track");
    ui_end();
    return 0;
}
