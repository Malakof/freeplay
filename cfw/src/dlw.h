/* Display-list output for CFW panels (sliceview.c and the rest).
 *
 * A CFW panel is a stock "rect" widget (type 9) of the firmware's display manager whose vtable is
 * replaced, so its render() streams our own EVE display list into RAM_CMD (between CMD_DLSTART
 * and the widget cache copy the stock code does). These helpers keep every burst well inside the
 * 4 KB command ring by waiting for the coprocessor whenever a burst gets long. */
#ifndef DLW_H
#define DLW_H

#include "cfw.h"

/* ---- firmware imports (symbols.ld) ------------------------------------------------------- */
extern void fw_eve_begin(void);             /* open a burst at RAM_CMD + wp */
extern void fw_eve_end(void);               /* close it, REG_CMD_WRITE = wp */
extern void fw_eve_word(u32 w);             /* stream one word (caller advances wp) */
extern int fw_eve_idle(void);               /* coprocessor caught up (resyncs wp) */
extern void fw_eve_text(u32 x, s32 y, u32 font, u32 opts, const char *s, u32 maxlen);
extern void fw_eve_dlstart(void);
extern volatile u16 fw_eve_wp;              /* RAM_CMD write offset */
int cfw_eve_wait(void);                      /* sliceview.c: the coprocessor done, bounded (0: it never was) */
extern char fw_w9_append[], fw_w9_cache[], fw_w9_nop[], fw_w9_set_colors[], fw_w9_delete[];

/* ---- display list words ---------------------------------------------------------------- */
#define DL_VERTEX2F(x, y) (0x40000000u | (((u32)(x) & 0x7fff) << 15) | ((u32)(y) & 0x7fff))
#define DL_BEGIN(p) (0x1f000000u | (p))
#define DL_END 0x21000000u
#define DL_COLOR_RGB(c) (0x04000000u | ((c) & 0xffffff))
#define DL_LINE_WIDTH(w) (0x0e000000u | ((w) & 0xfff))
#define DL_POINT_SIZE(s) (0x0d000000u | ((s) & 0x1fff))
#define DL_VERTEX_FORMAT(f) (0x27000000u | (f))
#define DL_SAVE_CONTEXT 0x22000000u
#define DL_RESTORE_CONTEXT 0x23000000u
#define DL_COLOR_A(a) (0x10000000u | (a))
#define DL_BITMAP_HANDLE(h) (0x05000000u | (h))
#define DL_CELL(c) (0x06000000u | ((c) & 127))
#define DL_BITMAP_SIZE(w, h) (0x08000000u | (((u32)(w) & 511) << 9) | ((u32)(h) & 511))
#define DL_XFORM(k, v) (((0x15u + (k)) << 24) | ((u32)(v) & ((k) == 2 || (k) == 5 ? 0xffffffu : 0x1ffffu))) /* BITMAP_TRANSFORM_A..F */
#define DL_SCISSOR_XY(x, y) (0x1b000000u | (((u32)(x) & 0x7ff) << 11) | ((u32)(y) & 0x7ff))
#define DL_SCISSOR_SIZE(w, h) (0x1c000000u | (((u32)(w) & 0xfff) << 12) | ((u32)(h) & 0xfff))
#define PRIM_BITMAPS 1
#define PRIM_POINTS 2
#define PRIM_LINES 3
#define PRIM_LINE_STRIP 4
#define PRIM_EDGE_STRIP_B 8
#define PRIM_RECTS 9
#define OPT_CENTERX 512
#define OPT_RIGHTX 2048
#define SUB 16 /* VERTEX_FORMAT(4): 1/16 pixel */

struct dlw {
    u32 n;   /* words in the current burst */
    u32 tot; /* display-list words this render has made so far (an estimate for text) */
};
/* RAM_DL holds 2048 words; a display list past it stops the chip's coprocessor and every wait for it then spins for
 * ever (the whole device froze, hardware 2026-11-20). Past this budget a render draws no more vertices: a very busy
 * picture loses detail instead. */
#define DL_BUDGET 1400 /* the panel's share: stock's bars and the other widgets fill the rest of the frame (1800 left a
                          * busy Matrix black on hardware, 2026-11-20) */

/* The display list being written. Only one render runs at a time, so the handle is global (cfw_ui_ram.dlw, ui.h)
 * instead of a parameter of every draw call (~1 KB on the K66, 2026-11-21). A render starts with dl_reset(). */
#define DLW (cfw_ui_ram.dlw)
#define dl_reset() (DLW.n = DLW.tot = 0)

/* One copy for the whole image, in sliceview.c (the base region on every board): as static inline helpers -Oz kept
 * one outlined copy per file. */
#define eve_sync cfw_eve_sync
#define slen cfw_slen
#define dl cfw_dl
#define text_f cfw_text_f
#define vline cfw_vline
void cfw_eve_sync(void);
u32 cfw_slen(const char *s);
void cfw_dl(u32 w);
void cfw_text_f(int x, int y, u32 font, u32 color, u32 opts, const char *s); /* CMD_TEXT */
void cfw_vline(int x16, int y0, int y1);

#endif
