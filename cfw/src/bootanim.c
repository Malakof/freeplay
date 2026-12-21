/* FreePlay's page, Settings > Firmware > Version (user, 2026-12-01; the boot animation until then): the user's art
 * (design/boot; bootanim.h from tools/mkboot.py) plays once, 12 frames a second, up to the whole logo, which stays,
 * centred, nothing else on the page (user, 2026-12-05: no version number); any key leaves (firmware.c). A whole-screen view (sliceview.c WMODE_ABOUT, its start time in the
 * view's cursor; it asks for frames until ABOUT_ANIM_MS). */
#include "slice.h"
#include "dlw.h"
#include "ui.h"
#include "bootanim.h"

#define LIFT 50u /* the art (rows 108..231, mkboot.py) sat low under the version line: centred on the page (108 + 62 - 120) */
static void rect(u32 x0, u32 x1, u32 y)
{
    y -= LIFT;
    dl(DL_VERTEX2F(x0 * SUB + 8, y * SUB + 8));
    dl(DL_VERTEX2F(x1 * SUB - 8, (y + 1u) * SUB - 8));
}
_Static_assert((BOOT_HOLD + 1) * 1000 / BOOT_FPS < ABOUT_ANIM_MS, "the page asks for frames until the logo is whole");

#ifdef BOOT_COMPACT
/* RT / K66 (room): each frame's changed runs set into a 2-bit picture in RAM (BOOT_BUF; after it the count of frames
 * applied: an earlier frame starts the picture again), then its grey and white runs drawn. A frame's runs come by
 * row: [y][count][x, length | level << 6 ...], or [y | 0x80] for a row with the runs of the row group before it
 * (mkboot.py) */
#define LV(b, i) ((b)[(i) >> 2] >> (((i) & 3) * 2) & 3)
#ifdef USBK_CFG
_Static_assert(BOOT_BUF + ((BOOT_W * BOOT_H + 15) / 16) * 4 + 4 <= USBK_CFG, "the K66: the picture below usbk66.c's descriptor");
#endif
static void frame(u32 f)
{
    u8 *b = (u8 *)BOOT_BUF;
    u32 *done = (u32 *)(BOOT_BUF + ((BOOT_W * BOOT_H + 15) / 16) * 4);
    if (*done > f + 1 || !*done) {
        cfw_zero(b, (BOOT_W * BOOT_H + 3) / 4);
        *done = 0;
    }
    for (; *done <= f; ++*done) {
        const u8 *g = boot_runs; /* the row group's runs */
        u32 n = 0;
        for (const u8 *r = boot_runs + boot_at[*done], *e = boot_runs + boot_at[*done + 1]; r < e;) {
            u32 y = *r++;
            if (!(y & 0x80))
                n = *r++, g = r, r += 2 * n;
            y &= 0x7f;
            for (const u8 *q = g; q < g + 2 * n; q += 2)
                for (u32 x = q[0], xe = x + (q[1] & 63u), lv = q[1] >> 6u; x < xe; x++) {
                    u32 k = y * BOOT_W + x, sh = (k & 3) * 2;
                    b[k >> 2] = (u8)((b[k >> 2] & ~(3u << sh)) | lv << sh);
                }
        }
    }
    for (u32 lv = 1; lv <= 2; lv++) {
        dl(DL_COLOR_RGB(lv == 2 ? 0xffffffu : BOOT_GREY));
        dl(DL_BEGIN(PRIM_RECTS));
        for (u32 y = 0; y < BOOT_H; y++)
            for (u32 x = 0; x < BOOT_W;) {
                if (LV(b, y * BOOT_W + x) != lv) {
                    x++;
                    continue;
                }
                u32 s0 = x;
                while (x < BOOT_W && LV(b, y * BOOT_W + x) == lv)
                    x++;
                rect(BOOT_X0 + s0, BOOT_X0 + x, BOOT_Y0 + y);
            }
        dl(DL_END);
    }
}
#else
/* the Play+: whole frames (identical ones once), grey then white runs */
static void frame(u32 f)
{
    for (u32 lv = 0; lv < 2; lv++) {
        u32 k = boot_seq[f] * 2u + lv;
        dl(DL_COLOR_RGB(lv ? 0xffffffu : BOOT_GREY));
        dl(DL_BEGIN(PRIM_RECTS));
        for (const u8 *r = boot_runs + boot_at[k] * 3u, *e = boot_runs + boot_at[k + 1] * 3u; r < e; r += 3) {
            u32 x = r[1] | (u32)(r[2] >> 7) << 8;
            rect(x, x + (r[2] & 127u), r[0]);
        }
        dl(DL_END);
    }
}
#endif

int cfw_about_render(void *w)
{
    u32 f = (fw_millis - cfw_ram.view.cursor) * BOOT_FPS / 1000u;
    (void)w;
    ui_begin(UI_BG);
    dl(DL_LINE_WIDTH(8)); /* 0.5 px, the corners pulled in by as much: exact pixels (as ui_rect) */
    frame(f > BOOT_HOLD ? BOOT_HOLD : f);
    ui_end();
    return 0;
}
