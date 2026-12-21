/* The pixel icons (icons.h, drawn by tools/mkicons.py): the Randomize types, play modes, repeat types ... on the knob
 * pages and Perform. */
#include "slice.h"
#include "dlw.h"
#include "ui.h"
#include "icons.h"

/* a 24 x 24 pixel icon by the stock value text it stands for (icons.h, looked up by the text's FNV-1a hash): sc px a
 * pixel, its top-left at x, y; one rect per run of lit pixels, a run repeated on the rows below drawn once as a taller
 * rect (the Perform icons stay well inside the display-list budget); 0 = no icon of that name */
int cfw_icon(const char *name, int x, int y, int sc, u32 c)
{
    u32 h = ui_fnv(FNV_BASIS, name, slen(name)), rows[26]; /* rows[0] and rows[n + 1]: blank: no bounds checks */
    const u8 *d = icon_data;
    for (u32 k = 0; k < ICON_N; k++, d += 2 + 3 * d[1]) {
        if (icon_hash[k] != h)
            continue;
        if (!d[1]) /* a second name: the next record's picture */
            d += 2;
        int n = d[1];
        y += d[0] * sc - sc;
        rows[0] = rows[n + 1] = 0;
        for (int r = 1; r <= n; r++, d += 3)
            rows[r] = (u32)d[2] << 16 | (u32)d[3] << 8 | d[4];
        dl(DL_COLOR_RGB(c));
        dl(DL_LINE_WIDTH(8));
        dl(DL_BEGIN(PRIM_RECTS));
        for (int r = 1; r <= n; r++)
            for (int i = 0, j; i < 24; i = j) {
                for (j = i; j < 24 && (rows[r] >> (23 - j) & 1); j++)
                    ;
                if (j == i) {
                    j++;
                    continue;
                }
                u32 m = ((1u << (j - i)) - 1) << (24 - j), e = (m | m << 1 | m >> 1) & 0xffffff; /* the run, with its edges */
                if ((rows[r - 1] & e) == m)
                    continue; /* the same run on the row above: part of a rect already drawn */
                int b = r;
                while ((rows[b + 1] & e) == m)
                    b++;
                /* as ui_rect: half a pixel in from each edge, the 0.5 px line width takes it back; a pixel over at the
                 * bottom so rows meet without a seam */
                dl(DL_VERTEX2F((x + i * sc) * SUB + 8, (y + r * sc) * SUB + 8));
                dl(DL_VERTEX2F((x + j * sc) * SUB - 8, (y + (b + 1) * sc) * SUB + 8));
            }
        dl(DL_END);
        return 1;
    }
    return 0;
}
