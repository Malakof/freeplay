/* Menu > Synths > Synth n > Edit patch in the new look (canvas 36, Play+). Stock's patch editor keeps everything it
 * does (knobs set the 9 parameters of a page, the encoder pages, its value texts); its 3 x 3 cells and title are
 * hidden (sliceview.c cfw_patch_screen_update) and this draws them again: the patch's sections down the left (the
 * open one white, "1/2" when it has two pages), a picture of an envelope or filter section, the page's parameters
 * as rows (name, bar (bipolar ones from the centre), stock's value text; the one being turned in the synth colour).
 * Left keys: RANDOM (synthrand.c, Medium), INIT (stock's Init patch); Shift + Back undoes either. Edit macros is a
 * stock menu and is drawn as one (menu.c). */
#include "slice.h"
#include "ui.h"
#ifdef PATCH_EDIT

extern void fw_patch_page(void *scr, s32 dsec, s32 dsub);
#define ACC UI_SYNTH
#define X0 94      /* the right column */
#define RY1 214
#define TY(y, h) ((y) + ((h) - 10) / 2 - 4) /* 12 px text centred in a row (8 px caps, 4 px into the cell; rect h - 2) */

static char *patch_of(char *scr)
{
    char *sb = (char *)PTR(scr, PE_MGR) + U32(scr, PE_SLOT) * SYNTH_SLOT_SIZE;
    return U32(scr, PE_SLOT) < SYNTH_SLOTS && cfw_ptr_ok(sb) ? PTR(sb, SLOT_PATCH) : 0;
}

static char *cell(char *scr, u32 i) { return scr + PE_CELL0 + i / 3 * PE_ROW + i % 3 * PE_CELLSZ; }

static u32 frac1k(char *c) /* the bar, 0..1000 */
{
    u32 r = U32(c, C_RANGE);
    float f = r ? AT(c, C_POS, float) * 1000.0f / (float)r : 0.0f;
    return f < 0.0f ? 0 : f > 1000.0f ? 1000 : (u32)f;
}

/* "Amp Envelope" -> "Amp Env": the long words cut (at most ~16 characters: the page's " n/m" follows in a 24-byte
 * buffer) */
static void shorten(char *b, const char *s)
{
    static const char *const lw[4] = {"Envelope", "Oscillator", "Modulation", "Amplifier"};
    for (char *e = b + 14; *s && b < e;) {
        u32 k = 0, j = 0;
        for (; k < 4; k++) {
            for (j = 0; lw[k][j] && s[j] == lw[k][j]; j++)
                ;
            if (!lw[k][j])
                break;
        }
        if (k < 4) { /* its first three letters */
            for (j = 0; j < 3; j++)
                *b++ = *s++;
            while (*s && *s != ' ')
                s++;
        } else
            *b++ = *s++;
    }
    *b = 0;
}

int cfw_patch_render(void *w)
{
    char *scr = cfw_ram.view.ctx, *patch = cfw_ptr_ok(scr) ? patch_of(scr) : 0;
    (void)w;
    ui_begin(UI_PANEL | UI_BG);
    if (!patch) {
        ui_end();
        return 0;
    }
    ui_leftkeys("RANDOM", "INIT", 2, ACC);
    /* the sections */
    char *meta = VFN(patch, PATCH_VT_METADATA, char *)(patch), b[24];
    char *s0 = PTR(meta, META_SECTIONS);
    u32 ns = (u32)((char *)PTR(meta, META_SECTIONS + 4) - s0) / SEC_SIZE, cur = U32(scr, PE_SEC);
    int h = ns ? (RY1 - 26) / (int)ns : 0;
    h = h > 20 ? 20 : h;
    for (u32 i = 0; i < ns && i < 12; i++) {
        char *sc = s0 + i * SEC_SIZE, *q = b;
        int y = 26 + (int)i * h, on = i == cur;
        u32 np = ((u32)((char *)PTR(sc, SEC_ITEMS + 4) - (char *)PTR(sc, SEC_ITEMS)) / SEC_ITEM_SIZE + 8) / 9;
        shorten(q, cfw_ptr_ok(PTR(sc, SEC_NAME)) ? PTR(sc, SEC_NAME) : "");
        if (on && np > 1) {
            while (*q)
                q++;
            *cfw_put_uint(cfw_put_str(cfw_put_uint(cfw_put_str(q, " "), U32(scr, PE_SUB) + 1), " / "), np) = 0;
        }
        if (on)
            ui_rect(UI_TEXT, UI_LKEY_W + 3, y, X0 - 4, y + h - 2, 3);
        ui_text(UI_LKEY_W + 6, TY(y, h), UI_S, on ? 0 : UI_SUB, 0, b);
    }
    /* the picture: an envelope (Attack Decay Sustain Release) or a filter (Cutoff Resonance Type) */
    int y = 26;
    const char *l0 = PTR(cell(scr, 0), C_LABEL);
    if (cfw_ptr_ok((void *)l0) && (cfw_str_is(l0, "Attack") || cfw_str_is(l0, "Cutoff"))) {
        const int x0 = X0 + 6, x1 = 310, y0 = 30, y1 = 70;
        ui_rect(UI_CARD, X0, y, 316, 74, 4);
        if (*l0 == 'A') { /* A D S R: a quarter of the width each at most, sustain held to 3/4 */
            const int q = (x1 - x0) / 4, ys = y1 - (int)frac1k(cell(scr, 2)) * (y1 - y0) / 1000;
            int xa = x0 + (int)frac1k(cell(scr, 0)) * q / 1000, xd = xa + (int)frac1k(cell(scr, 1)) * q / 1000;
            int xr = x0 + 3 * q + (int)frac1k(cell(scr, 3)) * q / 1000;
            const s16 pts[10] = {(s16)(x0 * SUB), (s16)(y1 * SUB), (s16)(xa * SUB), (s16)(y0 * SUB), (s16)(xd * SUB),
                                 (s16)(ys * SUB), (s16)((x0 + 3 * q) * SUB), (s16)(ys * SUB), (s16)(xr * SUB), (s16)(y1 * SUB)};
            ui_fill_below(pts, 5, x0, y0, x1, y1, ACC, 60);
            ui_curve(pts, 5, ACC, 28);
        } else {
            const char *t = PTR(cell(scr, 2), C_VALUE);
            u32 f = frac1k(cell(scr, 0)) * 10, hp = cfw_ptr_ok((void *)t) && (*t == 'H' || *t == 'B'),
                bp = hp && *t == 'B';
            cfw_fcurve(hp ? (s32)f : -(s32)(10000 - f), (s32)frac1k(cell(scr, 1)) * 10, bp ? 4 : 0, x0, y0, x1 - x0, y1,
                       ACC, ACC);
        }
        y = 78;
    }
    /* the rows */
    u32 n = 0;
    while (n < 9 && U8(cell(scr, n), C_USED))
        n++;
    h = n ? (RY1 - y) / (int)n : 0;
    h = h > 22 ? 22 : h;
    char *pb = PTR(meta, META_PARAMS);
    for (u32 i = 0; i < n; i++, y += h) {
        char *c = cell(scr, i);
        int on = U8(c, C_TURN) != 0, ty = TY(y, h);
        u32 id = U32(c, C_ID), v = frac1k(c);
        char *pm = cfw_ptr_ok(pb) && id < 128 ? pb + id * PARAM_SIZE : 0;
        u32 mn = pm ? AT(pm, PARAM_MIN, u16) : 0, en = pm && U8(pm, PARAM_IS_ENUM);
        if (on)
            ui_rect(UI_CARD, X0, y, 316, y + h - 2, 3);
        ui_fit(b, sizeof b, cfw_ptr_ok(PTR(c, C_LABEL)) ? PTR(c, C_LABEL) : "", UI_S, 100);
        ui_text(X0 + 6, ty, UI_S, on ? UI_TEXT : UI_SUB, 0, b);
        if (!en && (mn & 0x8000) && (mn & 0x7fff)) /* min < 0 (__fp16): from the centre */
            ui_bipolar(204, y + h / 2 - 3, 40, 5, (s32)v - 500, 500, on ? ACC : UI_SUB, UI_GRID);
        else if (!en) /* an enum has no bar: its name gets the room */
            ui_bar(204, y + h / 2 - 3, 40, 5, (s32)v, 1000, on ? ACC : UI_SUB, UI_GRID);
        ui_fit(b, sizeof b, cfw_ptr_ok(PTR(c, C_VALUE)) ? PTR(c, C_VALUE) : "", UI_S, en ? 116 : 62);
        ui_text(312, ty, UI_S, on ? ACC : UI_TEXT, OPT_RIGHTX, b);
    }
    ui_end();
    return 0;
}

/* top key RANDOM, bottom key INIT, Shift + Back undo; 1 = taken */
int cfw_patch_input(u32 kind, u32 id, u32 val)
{
    struct cfw_view *v = &cfw_ram.view;
    char *scr = v->ctx;
    if (kind == IN_KEY && id == BTN_BACK && val == IN_PRESS) /* Shift + Back's press ours: its hold and release too, */
        v->pe_back = (u8)(v->shift & 1);                     /* Shift let go first or not (stock never saw the press) */
    if (kind != IN_KEY || v->wmode != WMODE_PATCH || !cfw_view_alive(v) || !cfw_ptr_ok(scr) ||
        !(id == BTN_TOP || id == BTN_BOT || (id == BTN_BACK && v->pe_back)))
        return 0;
    if (val != IN_PRESS)
        return 1;
    void *cap = PTR(scr, PE_CTX);
    if (!cfw_ptr_ok(cap) || U32(cap, MENU_CTX_SYNTH_SLOT) != U32(scr, PE_SLOT))
        return 1;
    if (id == BTN_BACK)
        cfw_rand_undo(cap);
    else if (id == BTN_TOP)
        cfw_rand_do(cap);
    else
        cfw_rand_init(cap);
    fw_patch_page(scr, 0, 0); /* the page's cells read again */
    return 1;
}
#endif
