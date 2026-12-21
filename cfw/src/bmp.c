/* Stock's bitmaps from compressed copies: stock's display start-up sends its boot logo and its five fonts through its
 * upload (fw_bmp_upload(src, len, RAM_G address); the calls are hooked, target.json), and the flash they took holds
 * FreePlay code and data. Here, in that flash (stock's range: it runs with or without the appended block), they are
 * sent as stock would; every other bitmap goes to stock's upload. The copies (cfw_bmp.h) are made by build.py from the
 * stock image:
 *  - the logo (target.json "logo"): row tokens of 1..64 bytes, kind in the top two bits: 0 literal bytes follow, 1 as
 *    the row above, 2 zeros, 3 the next byte repeated;
 *  - a font (target.json "fonts"): its first 256 bytes stay where they were (the metric block stock reads character
 *    widths from, then blank glyphs; only the upload reads past them, measured on all three boards), the rest is raw
 *    deflate (inflate.c). */
#include "slice.h"
#include "inflate.h"
#include "cfw_bmp.h"

extern void fw_bmp_upload(const void *src, u32 len, u32 addr);
extern const u8 fw_logo_bmp[]; /* symbols.ld: where stock reads the logo (= CFW_LOGO_SRC, build.py checks) */

static void logo(u32 addr)
{
    u8 row[2][CFW_LOGO_W];
    const u8 *r = cfw_logo_rle;
    u32 n = 0, k = 0, v = 0, x = 0, y = 0;
    for (u32 p = 0; p < CFW_LOGO_LEN; p++) {
        if (!n) {
            k = *r >> 6, n = (*r++ & 63u) + 1u;
            if (k == 3)
                v = *r++;
        }
        n--;
        u8 *cur = row[y & 1];
        cur[x] = (u8)(k == 0 ? *r++ : k == 1 ? row[~y & 1][x] : k == 2 ? 0 : v);
        if (++x == CFW_LOGO_W) {
            fw_bmp_upload(cur, CFW_LOGO_W, addr + y * CFW_LOGO_W);
            x = 0, y++;
        }
    }
}

static void put(const u8 *p, u32 n, void *at)
{
    fw_bmp_upload(p, n, *(u32 *)at);
    *(u32 *)at += n;
}

void cfw_bmp_upload(const u8 *src, u32 len, u32 addr)
{
    if (src == fw_logo_bmp) {
        logo(addr);
        return;
    }
    for (u32 i = 0; i < CFW_FONTS; i++)
        if ((u32)src == cfw_font_src[i] && len == cfw_font_len[i]) {
            fw_bmp_upload(src, CFW_FONT_HEAD, addr);
            addr += CFW_FONT_HEAD;
            cfw_inflate(cfw_font_z + cfw_font_zoff[i], cfw_font_zoff[i + 1] - cfw_font_zoff[i], len - CFW_FONT_HEAD, put,
                        &addr);
            return;
        }
    fw_bmp_upload(src, len, addr);
}
