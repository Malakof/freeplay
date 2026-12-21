/* FreePlay UI kit (ui.h): palette, Inter fonts (from flash: inter.c), shapes and screen furniture. Linked past the
 * image end (ext region). */
#include "ui.h"
#include "inflate.h"

#ifdef CFW_EXT_BASE
/* the first words of the appended block ("ext"); the build fills in the length and the sum of the words after it, and
 * the in-image code checks them before it calls anything here (cfw_ext_ok) */
__attribute__((section(".ext_hdr"), used)) const u32 cfw_ext_header[3] = {CFW_EXT_MAGIC, 0, 0};
#endif

extern u32 fw_eve_rd32(u32 addr); /* one RAM_G / register read in its own transfer (not inside a burst) */

#define FONT_BASE 0xE0000u /* Inter's image (to 0xFF000, build.py checks): above the 50 widget caches (0x7A120 + slot *
                            * 0x2000, to 0xDE120) */
#define CMD_MEMWRITE 0xffffff1au
#define CMD_SETFONT2 0xffffff3bu

/* stock fallbacks (Inter not on the chip): handles 8 (regular, 22 px cells) / 12 (bold) / 10 (45 px cells) */
static const u8 stock_handle[UI_FONTS] = {8, 12, 12, 10};
static const u8 stock_height[UI_FONTS] = {22, 22, 22, 45};
static const u8 stock_w[UI_FONTS] = {7, 8, 8, 15}; /* their average advance (a rough fit only) */

/* ---- small helpers the kit's files share (one copy each) ---------------------------------------------------- */
u32 ui_fnv(u32 h, const void *p, u32 n)
{
    for (u32 i = 0; i < n; i++)
        h = (h ^ ((const u8 *)p)[i]) * FNV_PRIME;
    return h;
}

/* the always-present writers (slice.c), NUL-terminated here */
char *ui_put_u(char *p, u32 v)
{
    p = cfw_put_uint(p, v);
    *p = 0;
    return p;
}

char *ui_put_s(char *p, const char *s)
{
    p = cfw_put_str(p, s);
    *p = 0;
    return p;
}

/* a track's name: "Track 1".."Track 8", the second bank "MIDI 1".."MIDI 8" (user, 2026-11-29) */
char *ui_put_track(char *p, u32 t)
{
    return ui_put_u(ui_put_s(p, t >= MOD_TRACKS ? "MIDI " : "Track "), t % MOD_TRACKS + 1);
}

/* ---- colour ----------------------------------------------------------------------------------------------- */
u32 ui_mix(u32 a, u32 b, u32 t)
{
    u32 o = 0;
    for (u32 s = 0; s < 24; s += 8) {
        u32 x = (a >> s) & 255, y = (b >> s) & 255;
        o |= ((x * (256 - t) + y * t) >> 8) << s;
    }
    return o;
}

u32 ui_tint(u32 c) { return ui_mix(c, 0xffffff, 141); } /* 55 % white */
u32 ui_shade(u32 c, u32 t) { return ui_mix(c, 0, t); }
const u32 ui_pal_rgb[TRACK_PAL] = {0xff6a3d, 0xf2d43a, 0xd65cff, 0x34d6a8, 0xff5ca8, 0x2ec5d3,
                                   0xa6dc3c, 0x9a80ff, 0xf0b27a, 0x8aa0b8, 0x2aa88a, 0xe8e8ee};
const char *const ui_pal_name[TRACK_PAL] = {"Red-orange", "Yellow", "Magenta", "Mint", "Pink", "Cyan",
                                            "Lime", "Violet", "Sand", "Steel", "Teal", "White"};
u32 ui_track_pal(u32 t)
{
    u32 k = (cfw_ram.screen.magic == SCREEN_MAGIC ? cfw_ram.screen.tcol : TCOL_DEFAULT) >> (4 * (t & 7)) & 15;
    return k < TRACK_PAL ? k : t & 7;
}
u32 ui_track_color(u32 t) { return t < 8 ? ui_pal_rgb[ui_track_pal(t)] : ui_tint(ui_pal_rgb[ui_track_pal(t)]); }

/* ---- fonts ------------------------------------------------------------------------------------------------ */
struct cfw_ui *ui_state(void)
{
    struct cfw_ui *u = &cfw_ui_ram;
    if (u->magic != UI_MAGIC) {
        cfw_zero(u, sizeof *u - sizeof u->dlw);
        u->magic = UI_MAGIC;
    }
    return u;
}

static struct cfw_ui *ui(void) { return ui_state(); }

static int ui_fonts_ok(void) { return ui()->fonts == 1; } /* Inter is loaded on the chip */
u32 ui_font(u32 f) { return ui_fonts_ok() ? cfw_inter[f].handle : stock_handle[f]; }
u32 ui_font_h(u32 f) { return ui_fonts_ok() ? cfw_inter[f].height : stock_height[f]; }

/* s copied into b (n bytes), cut and ended with a dot until it fits room px ("Chromatic" -> "Chrom."); its length */
u32 ui_fit(char *b, u32 n, const char *s, u32 f, int room)
{
    u32 i = (u32)(cfw_put_strn(b, s ? s : "", n) - b);
    while (i > 1 && ui_text_w(f, b) > room) {
        b[--i] = 0;
        b[i - 1] = '.';
        if (i > 2 && b[i - 2] == ' ') /* a cut at a word end: the word dropped ("0.0 dB" -> "0.0", not "0.0 .") */
            b[i -= 2] = 0;
    }
    return i;
}

int ui_has_any(const char *s, const char *k) /* k: NUL-ended keys, the list ended by an empty one */
{
    for (; *k; k = cfw_nth(k, 1))
        if (ui_has(s, k))
            return 1;
    return 0;
}

int ui_has(const char *s, const char *k)
{
    for (; *s; s++) {
        u32 i = 0;
        while (k[i] && s[i] == k[i])
            i++;
        if (!k[i])
            return 1;
    }
    return 0;
}

int ui_text_w(u32 f, const char *s)
{
    struct cfw_ui *u = ui();
    int w = 0;
    for (; *s; s++) {
        u32 c = (u8)*s;
        if (c >= 32 && c < 128)
            w += u->fonts == 1 ? cfw_inter[f].width[c - 32] : stock_w[f];
    }
    return w;
}

/* the chip still has the fonts (RAM_G is lost whenever the chip is reset): the first metric block's glyph pointer */
static int chip_has_fonts(void) { return fw_eve_rd32(cfw_inter[0].metric + 144) == cfw_inter[0].metric + 148; }

/* Inter's image into RAM_G: inflated from flash (inter.c) in 256-byte CMD_MEMWRITEs through the command ring. Runs
 * inside an open burst. 1 = there, 0 = its data is bad (the stock fonts stand in). */
static void font_put(const u8 *p, u32 n, void *at)
{
    if (DLW.n >= 560)
        eve_sync();
    DLW.tot = 0; /* raw data: never budgeted (a dropped data word would corrupt the upload and stop the chip) */
    dl(CMD_MEMWRITE);
    dl(*(u32 *)at);
    dl(n);
    for (u32 k = 0; k < n; k += 4) /* (whole words: the image is, and inflate.c's pieces are aligned) */
        dl(*(const u32 *)(const void *)(p + k));
    *(u32 *)at += n;
}

static int fonts_load(void)
{
    u32 at = FONT_BASE;
    return cfw_inflate(cfw_inter_z, cfw_inter_zlen, cfw_inter_size, font_put, &at);
}

/* ---- a kit screen ------------------------------------------------------------------------------------------ */
void ui_begin(u32 bg)
{
    struct cfw_ui *u = ui();
    /* the chip lost RAM_G (a reset since the last copy): copy again */
    if (u->fonts == 1 && !chip_has_fonts())
        u->fonts = 0;
    int load = !u->fonts;
    dl_reset(); /* a fresh display list: its budget too (without this a screen redrawn often ran out and went blank) */
    fw_eve_begin();
    if (load) {
        u->fonts = fonts_load() ? 1 : 2;
        u->font_loads += u->fonts == 1 && u->font_loads < 255;
        eve_sync(); /* the chip has the fonts before any SETFONT2 refers to them */
        DLW.tot = 0;   /* (the upload is no part of this display list) */
    }
    fw_eve_dlstart();
    if (u->fonts == 1)
        for (u32 i = 0; i < UI_FONTS; i++) {
            /* registers the font with the coprocessor (CMD_TEXT) and sets the handle in this display list */
            dl(CMD_SETFONT2);
            dl(cfw_inter[i].handle);
            dl(cfw_inter[i].metric);
            dl(32);
        }
    dl(DL_SAVE_CONTEXT);
    dl(DL_VERTEX_FORMAT(4));
    if (bg != UI_NO_BG)
        ui_rect(bg, 0, bg & UI_PANEL ? UI_TOP_H : 0, 320, bg & UI_PANEL ? UI_KEYS_Y : 240, 0);
}

int ui_chip_ok(void) { return ui()->fonts == 1 && chip_has_fonts(); }

void ui_end(void)
{
    dl(DL_RESTORE_CONTEXT);
    fw_eve_end();
}

void ui_furniture(void *disp, s32 own, int show)
{
    struct cfw_ui *u = ui();
    void **tab = cfw_ptr_ok(disp) ? PTR(disp, DISP_TABLE) : 0;
    if (!tab)
        return;
    for (s32 i = 0; i < DISP_SLOTS; i++) {
        u32 bit = 1u << (i & 31), *m = &u->hidden[i >> 5];
        void *w = tab[i];
        if (!w || i == own)
            continue;
        if (show) {
            if ((*m & bit) && !(U32(w, WG_FLAGS) & WG_VISIBLE))
                VFN(disp, DISP_SHOW, void, u32)(disp, (u32)i);
        } else {
            s32 y = AT(w, W_Y, s32);
            if ((U32(w, WG_FLAGS) & WG_VISIBLE) && (y < UI_TOP_H || y >= UI_KEYS_Y - 8)) {
                VFN(disp, DISP_HIDE, void, u32)(disp, (u32)i);
                *m |= bit;
            }
        }
    }
    if (show)
        u->hidden[0] = u->hidden[1] = 0;
}

/* ---- shapes ------------------------------------------------------------------------------------------------ */
void ui_rect(u32 c, int x0, int y0, int x1, int y1, int r)
{
    if (x1 <= x0 || y1 <= y0)
        return;
    if (2 * r > x1 - x0)
        r = (x1 - x0) / 2;
    if (2 * r > y1 - y0)
        r = (y1 - y0) / 2;
    dl(DL_COLOR_RGB(c));
    dl(DL_LINE_WIDTH(r ? (u32)r * SUB : 8));
    dl(DL_BEGIN(PRIM_RECTS));
    if (r) {
        dl(DL_VERTEX2F((x0 + r) * SUB, (y0 + r) * SUB));
        dl(DL_VERTEX2F((x1 - r) * SUB, (y1 - r) * SUB));
    } else { /* a plain rect: the 0.5 px line width grows it by 0.5 px each side, take it back */
        dl(DL_VERTEX2F(x0 * SUB + 8, y0 * SUB + 8));
        dl(DL_VERTEX2F(x1 * SUB - 8, y1 * SUB - 8));
    }
    dl(DL_END);
}

void ui_popup(int x0, int y0, int x1, int y1, int r)
{
    ui_rect(UI_GRID, x0, y0, x1, y1, r);
    ui_rect(UI_POPUP, x0 + 1, y0 + 1, x1 - 1, y1 - 1, r - 1);
}

void ui_line(u32 c, int x0, int y0, int x1, int y1, int w16)
{
    dl(DL_COLOR_RGB(c));
    dl(DL_LINE_WIDTH((u32)w16));
    dl(DL_BEGIN(PRIM_LINES));
    dl(DL_VERTEX2F(x0 * SUB, y0 * SUB));
    dl(DL_VERTEX2F(x1 * SUB, y1 * SUB));
    dl(DL_END);
}

void ui_dot(u32 c, int x16, int y16, u32 size16)
{
    dl(DL_COLOR_RGB(c));
    dl(DL_POINT_SIZE(size16));
    dl(DL_BEGIN(PRIM_POINTS));
    dl(DL_VERTEX2F(x16, y16));
    dl(DL_END);
}

void ui_text(int x, int y, u32 f, u32 c, u32 opts, const char *s)
{
    text_f(x, y, ui_font(f), c, opts, s);
}

/* turned 90 degrees counter-clockwise (reads bottom to top, as the mockups' left-key tiles), centred on cx and
 * between y0..y1. Each glyph cell (cw x h) is drawn as a bitmap with the transform u = cw - 1 - y', v = x' in a box
 * h wide and cw tall: the glyph's left edge at the box bottom, its top facing left. */
void ui_vtext(int cx, int y0, int y1, u32 f, u32 c, const char *s)
{
    if (!ui_fonts_ok()) { /* no metrics for a rotation: plain, from the tile's left edge, cut at its right edge */
        ui_clip(cx - UI_LKEY_W / 2, y0, cx + UI_LKEY_W / 2, y1);
        ui_text(cx - UI_LKEY_W / 2 + 2, (y0 + y1) / 2 - 11, f, c, 0, s);
        ui_unclip();
        return;
    }
    const struct cfw_font *ft = &cfw_inter[f];
    int h = ft->height, cw = ft->cell_w, len = ui_text_w(f, s);
    dl(DL_SAVE_CONTEXT);
    dl(DL_COLOR_RGB(c));
    dl(DL_BITMAP_HANDLE(ft->handle));
    dl(DL_BITMAP_SIZE(h, cw));
    dl(DL_XFORM(0, 0));
    dl(DL_XFORM(1, -256));
    dl(DL_XFORM(2, (cw - 1) * 256));
    dl(DL_XFORM(3, 256));
    dl(DL_XFORM(4, 0));
    dl(DL_XFORM(5, 0));
    dl(DL_BEGIN(PRIM_BITMAPS));
    int x = cx - h / 2, yp = (y0 + y1 + len) / 2; /* pen: the bottom of the next glyph */
    for (; *s; s++) {
        u32 ch = (u8)*s;
        if (ch < 32 || ch >= 128)
            continue;
        dl(DL_CELL(ch));
        dl(DL_VERTEX2F(x * SUB, (yp - cw) * SUB));
        yp -= ft->width[ch - 32];
    }
    dl(DL_END);
    dl(DL_RESTORE_CONTEXT);
}

int ui_chip(int x, int y, u32 f, u32 fg, u32 bg, const char *s)
{
    int w = ui_text_w(f, s) + 2 * ((int)ui_font_h(f) / 3 + 1), h = (int)ui_font_h(f);
    ui_rect(bg, x, y, x + w, y + h, 2);
    ui_text(x + w / 2, y, f, fg, OPT_CENTERX, s);
    return w;
}

void ui_bar(int x, int y, int w, int h, s32 v, s32 max, u32 fg, u32 bg)
{
    int r = h >= 4 ? 2 : 0, fill = max > 0 ? (int)((s32)v * w / max) : 0;
    if (fill < 0)
        fill = 0;
    if (fill > w)
        fill = w;
    ui_rect(bg, x, y, x + w, y + h, r);
    if (fill > 0)
        ui_rect(fg, x, y, x + (fill < 2 * r ? 2 * r : fill), y + h, r);
}

void ui_bipolar(int x, int y, int w, int h, s32 v, s32 range, u32 fg, u32 bg)
{
    int mid = x + w / 2, half = w / 2, k = range > 0 ? (int)((s32)v * half / range) : 0;
    if (k > half)
        k = half;
    if (k < -half)
        k = -half;
    ui_rect(bg, x, y, x + w, y + h, 0);
    if (k > 0)
        ui_rect(fg, mid, y, mid + k, y + h, 0);
    else if (k < 0)
        ui_rect(fg, mid + k, y, mid, y + h, 0);
    ui_rect(UI_TEXT, mid - 1, y - 2, mid + 1, y + h + 2, 0);
}

void ui_curve(const s16 *p, u32 n, u32 c, int w16)
{
    if (n < 2)
        return;
    dl(DL_COLOR_RGB(c));
    dl(DL_LINE_WIDTH((u32)w16));
    dl(DL_BEGIN(PRIM_LINE_STRIP));
    for (u32 i = 0; i < n; i++)
        dl(DL_VERTEX2F(p[2 * i], p[2 * i + 1]));
    dl(DL_END);
}

/* ---- the playhead layer -----------------------------------------------------------------------------------
 * A panel whose picture holds still while only a playhead moves draws the picture once; for the frames after, the
 * picture is still at the start of its slot's display-list cache (the display manager copies each render there), so a
 * frame appends it (CMD_APPEND, on the chip) and draws only the playheads after it: a frame costs a few words, so the
 * playhead can move every display frame. The first word is checked against the cache (a chip reset empties RAM_G). */
#define REG_CMD_DL 0x302100u
#define RAM_DL 0x300000u
#define CMD_APPEND 0xffffff1eu
#define SLOT_CACHE(s) (0x7a120u + (u32)(s) * 0x2000u)

int ui_layer_reuse(struct ui_layer *L, void *w, u32 slot, u32 key)
{
    if (!L->n || L->w != w || L->slot != slot || L->key != key || fw_eve_rd32(SLOT_CACHE(slot)) != L->w0) {
        L->n = 0;
        return 0;
    }
    DLW.n = 0;
    fw_eve_begin();
    fw_eve_dlstart();
    dl(CMD_APPEND);
    dl(SLOT_CACHE(slot));
    dl(L->n);
    DLW.tot += L->n / 4; /* the appended picture is in the display list too */
    return 1;
}

void ui_layer_mark(struct ui_layer *L, void *w, u32 slot, u32 key)
{
    fw_eve_end();
    L->n = cfw_eve_wait() ? fw_eve_rd32(REG_CMD_DL) : 0; /* (bounded, as every wait: a chip fault must not hang the loop) */
    L->w0 = fw_eve_rd32(RAM_DL);
    L->w = w;
    L->slot = slot;
    L->key = key;
    if (L->n >= 0x1c00u) /* too big to keep beside the playheads in an 8 KB cache: draw it every frame */
        L->n = 0;
    fw_eve_begin();
    DLW.n = 0;
}

/* everything drawn until ui_unclip stays inside x0..x1, y0..y1 */
void ui_clip(int x0, int y0, int x1, int y1)
{
    dl(DL_SAVE_CONTEXT);
    dl(DL_SCISSOR_XY(x0, y0));
    dl(DL_SCISSOR_SIZE(x1 > x0 ? x1 - x0 : 0, y1 > y0 ? y1 - y0 : 0));
}

void ui_unclip(void) { dl(DL_RESTORE_CONTEXT); }

void ui_fill_below(const s16 *p, u32 n, int x0, int y0, int x1, int y1, u32 c, u32 alpha)
{
    if (n < 2 || x1 <= x0 || y1 <= y0)
        return;
    ui_clip(x0, y0, x1, y1);
    dl(DL_COLOR_RGB(c));
    dl(DL_COLOR_A(alpha));
    dl(DL_BEGIN(PRIM_EDGE_STRIP_B));
    for (u32 i = 0; i < n; i++)
        dl(DL_VERTEX2F(p[2 * i], p[2 * i + 1]));
    dl(DL_END);
    ui_unclip();
}

/* a solid waveform: one vertical line per column from min to max */
void ui_wave(int x, int cy, int hh, const s8 *mm, u32 cols, u32 c)
{
    dl(DL_COLOR_RGB(c));
    dl(DL_LINE_WIDTH(8));
    dl(DL_BEGIN(PRIM_LINES));
    for (u32 i = 0; i < cols; i++) {
        int lo = mm[2 * i] * hh / 127, hi = mm[2 * i + 1] * hh / 127;
        if (hi - lo < 1)
            hi = lo + 1;
        dl(DL_VERTEX2F((x + (int)i) * SUB + 8, (cy - hi) * SUB));
        dl(DL_VERTEX2F((x + (int)i) * SUB + 8, (cy - lo) * SUB));
    }
    dl(DL_END);
}

void ui_grid_v(int x, int y0, int y1, int w, u32 n, u32 c)
{
    dl(DL_COLOR_RGB(c));
    dl(DL_LINE_WIDTH(8));
    dl(DL_BEGIN(PRIM_LINES));
    for (u32 k = 1; k < n; k++) {
        int xx = x * SUB + (int)((s32)w * SUB * (s32)k / (s32)n);
        dl(DL_VERTEX2F(xx, y0 * SUB));
        dl(DL_VERTEX2F(xx, y1 * SUB));
    }
    dl(DL_END);
}

void ui_vlines(const s16 *x, u32 n, u32 c, u32 w16, int y0, int y1, u32 hl, u32 hc)
{
    dl(DL_COLOR_RGB(c));
    dl(DL_LINE_WIDTH(w16));
    dl(DL_BEGIN(PRIM_LINES));
    for (u32 k = 0; k < n; k++)
        if (x[k] >= 0) {
            if (k == hl)
                dl(DL_COLOR_RGB(hc));
            vline(x[k] * SUB, y0, y1);
            if (k == hl)
                dl(DL_COLOR_RGB(c));
        }
    dl(DL_END);
}

/* ---- furniture (mockups: HeaderStates, KeysStates, PopupStates; sizes from the hardware test) ------------------ */
/* the two keys left of the screen: tiles flush with the edge, 12 px labels turned; the active one in the accent */
void ui_leftkeys(const char *top, const char *bot, u32 active, u32 accent)
{
    const int y0 = UI_TOP_H + 3, y2 = UI_KEYS_Y - 1, ym = (y0 + y2) / 2;
    const char *lab[2] = {top, bot};
    for (u32 i = 0; i < 2; i++) {
        int a = i ? ym + 2 : y0, b = i ? y2 : ym - 1;
        if (!lab[i])
            continue;
        ui_rect(active == i ? accent : UI_CELL, -4, a, UI_LKEY_W, b, 3);
        ui_vtext(UI_LKEY_W / 2, a, b, UI_S, active == i ? 0 : UI_SUB, lab[i]);
    }
}

void ui_dim(u32 a)
{
    dl(DL_SAVE_CONTEXT);
    dl(DL_COLOR_A(a));
    ui_rect(0, 0, UI_TOP_H, 320, UI_KEYS_Y, 0);
    dl(DL_RESTORE_CONTEXT);
}
