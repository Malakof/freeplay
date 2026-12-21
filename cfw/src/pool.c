/* The Sample Pool / Browser (canvas step 23, approved): the stock pool view (file browser screen in pool mode) drawn
 * as one screen. Left: the folders with their colour stripe and sample count. Right on top: the highlighted sample
 * (or the folder) drawn big with its length; under it the folder's samples, each with a small waveform, the tracks
 * that use it and its length. Along the bottom: memory, a segment per folder in its colour. Stock keeps the screen
 * (cursor, entering a folder, audition, rename, Back); this file only draws what the browser and the pool hold.
 * colors.c owns the panel, the hidden stock widgets, the left keys (COLOR, ADD NEW) and the colour picker (drawn
 * here over the folders); stock's <Add New Folder> row is not shown (ADD NEW is its key).
 * Browser screen (Play+; RT / K66 checked on the virtual devices): +0x54 the cursor, +0x58 the rows, +0x28c the
 * shown rows' pool slots (inside a folder), +0x294 1 = the folder list / 0 = inside a folder, +0x295 its title. */
#include "slice.h"
#include "dlw.h"
#include "ui.h"

#define SAMPLE_TRACKS 8

#define FX0 24 /* folders */
#define FX1 118
#define RX0 122 /* the right side */
#define RX1 316
#define PV_Y0 27 /* preview */
#define PV_Y1 74
#define SL_Y0 78 /* the sample rows */
#define SL_H 17
#define SL_ROWS 7
#define FL_Y0 44 /* the folder rows */
#define FL_H 21
#define FL_ROWS 7
#define MEM_Y 200
#define C_SEL UI_LIGHT /* the highlighted row: light, dark text (as the mockup) */

/* "4.00 s" (centiseconds rounded) */
static char *put_len(char *p, const struct sample *sm)
{
    u32 cs = sm->rate > 0.0f ? (u32)((float)sm->frames * 100.0f / sm->rate + 0.5f) : 0;
    p = cfw_put_uint(p, cs / 100);
    *p++ = '.';
    *p++ = (char)('0' + cs / 10 % 10);
    *p++ = (char)('0' + cs % 10);
    return cfw_put_str(p, " s");
}

/* "14.6 MB" */
static char *put_mb(char *p, u32 bytes) { return cfw_put_str(cfw_put_mb(p, bytes >> 10), " MB"); }

/* which of the first 8 tracks play each slot (by their trigs: every trig locks its sample): bit t, once a redraw */
static void tracks_using(void *app, u8 *use)
{
    cfw_zero(use, POOL_SLOTS);
    for (u32 t = 0; t < SAMPLE_TRACKS; t++)
        for (u32 s = 0; s < NUM_STEPS; s++) {
            void *st = cfw_app_step(app, (int)t, (int)s);
            s16 v = -1;
            if (cfw_step_on(st) && (VFN(st, STEP_VT_GET_PARAM, u32, int, s16 *)(st, SP_SAMPLE, &v) & 0xff) && v >= 0 &&
                v < POOL_SLOTS)
                use[v] |= (u8)(1u << t);
        }
}

int cfw_pool_render(void *app, void *br)
{
    void *pool = cfw_app_pool(app), *meta = pool ? PTR(pool, POOL_META) : 0;
    ui_begin(UI_PANEL | UI_PAGE);
    if (!cfw_ptr_ok(meta) || !cfw_ptr_ok(br)) {
        ui_end();
        return 0;
    }
    u32 nf = U32(meta, POOL_FOLDERS), top = U8(br, BR_FOLDERS), cur = U32(br, BR_LIST_CUR), cnt = U32(br, BR_LIST_N);
    nf = nf > POOL_FOLDER_MAX ? POOL_FOLDER_MAX : nf;
    const char *names = (const char *)meta + POOL_NAMES;
    struct sample sm;
    char b[48];
    /* the folder in view: the highlighted one (folder list), else the one open (its first row's) */
    const u32 *rows = PTR(br, BR_POOL_SLOTS);
    if (!cfw_ptr_ok(rows))
        cnt = 0;
    s32 fo = -1;
    if (top)
        fo = cur < nf ? (s32)cur : -1;
    else if (cnt && rows[0] < POOL_SLOTS)
        fo = (s32)U32(meta, 4 * rows[0]);
    if (fo >= (s32)nf)
        fo = -1; /* (a slot's folder past the POOL_FOLDER_MAX shown) */
    /* per folder: samples and bytes */
    u32 fcount[POOL_FOLDER_MAX], fbytes[POOL_FOLDER_MAX], total = 0;
    for (u32 k = 0; k < nf; k++)
        fcount[k] = fbytes[k] = 0;
    for (u32 si = 0; si < POOL_SLOTS; si++) {
        u32 f = U32(meta, 4 * si);
        if (f < nf && cfw_pool_sample(pool, si, &sm)) {
            u32 by = cfw_sample_bytes(&sm);
            fcount[f]++;
            fbytes[f] += by;
            total += by;
        }
    }
    u32 pick_f = 0, pick_sel = 0;
    int picking = cfw_colors_picker(&pick_f, &pick_sel);
    /* left keys (user, 2026-11-21): COLOR (the picker: SET), ADD NEW (a folder; stock's row is not shown) */
    ui_leftkeys(picking ? "SET" : "COLOUR", picking ? 0 : "ADD NEW", picking ? 0 : 2,
                picking ? cfw_colors_swatch(pick_sel) : UI_BLUE);
    /* folders */
    ui_text(FX0 + 2, FL_Y0 - 16, UI_S, UI_DIM, 0, "FOLDERS");
    u32 ff = cfw_first_row(nf, top ? cur : (u32)(fo < 0 ? 0 : fo), FL_ROWS);
    for (u32 k = 0; k < FL_ROWS && ff + k < nf; k++) {
        u32 i = ff + k;
        int y = FL_Y0 + (int)k * FL_H, focus = top && i == cur, open = !top && (s32)i == fo;
        /* the whole row in the folder's colour, the text black or white for contrast (user, 2026-11-22: a stripe was
         * not distinct enough); the highlight an outline (white: the folder list's cursor; grey: the folder open) */
        const char *nm = names + i * POOL_NAME_LEN;
        u32 col = picking && i == pick_f ? cfw_colors_swatch(pick_sel) : cfw_colors_folder_rgb(nm);
        u32 luma = ((col >> 16 & 255) * 77u + (col >> 8 & 255) * 150u + (col & 255) * 29u) >> 8;
        u32 fg = luma > 140 ? 0x000000 : 0xffffff, dimfg = ui_mix(fg, col, 110);
        if (focus || open) {
            ui_rect(focus ? UI_TEXT : UI_DIM, FX0 - 2, y - 2, FX1 + 2, y + FL_H, 4);
            ui_rect(UI_PAGE, FX0 - 1, y - 1, FX1 + 1, y + FL_H - 1, 4);
        }
        ui_rect(col, FX0, y, FX1, y + FL_H - 2, 3);
        cfw_put_uint(b, fcount[i])[0] = 0;
        int cw = ui_text_w(UI_S, b);
        ui_text(FX1 - 4, y + 2, UI_S, dimfg, OPT_RIGHTX, b);
        char nb[24];
        ui_fit(nb, sizeof nb, nm, UI_S, FX1 - FX0 - 12 - cw);
        ui_text(FX0 + 5, y + 2, UI_S, fg, 0, nb);
    }
    /* the samples of the folder in view (inside: stock's rows, in its order) */
    u8 slots[POOL_SLOTS]; /* (a folder can hold every slot: a 64-row list lost the highlight past row 64) */
    u32 n = 0;
    if (!top) {
        for (u32 i = 0; i < cnt && i < POOL_SLOTS; i++)
            slots[n++] = (u8)rows[i];
    } else if (fo >= 0) {
        for (u32 si = 0; si < POOL_SLOTS; si++)
            if (U32(meta, 4 * si) == (u32)fo && cfw_pool_sample(pool, si, &sm))
                slots[n++] = (u8)si;
    }
    s32 hl = !top && cur < n ? (s32)cur : -1;
    /* while the colour picker is up the right side is left out: its swatches come last and a full display list
     * (many folders / long names, hardware 2026-11-23) dropped them */
    if (!picking) {
        /* preview: the highlighted sample big; on the folder list, the folder and its first sample */
        ui_rect(UI_BG, RX0, PV_Y0, RX1, PV_Y1, 4);
        s32 pv = hl >= 0 ? (s32)slots[hl] : n && fo >= 0 ? (s32)slots[0] : -1;
        if (pv >= 0 && cfw_pool_sample(pool, (u32)pv, &sm)) {
            cfw_home_wave(&sm, RX0 + 2, PV_Y0 + 14, RX1 - 2, PV_Y1 - 2, 0xd8d8de);
            char c[24], tl[16] = ""; /* the name (or the folder, then " - n samples"), its chip: the name gives way */
            const char *t = sm.name;
            if (hl >= 0) {
                put_len(c, &sm)[0] = 0;
            } else {
                t = names + (u32)fo * POOL_NAME_LEN;
                ui_put_s(ui_put_u(ui_put_s(tl, " - "), fcount[fo]), fcount[fo] == 1 ? " sample" : " samples");
                put_mb(c, fbytes[fo])[0] = 0;
            }
            int cx = RX1 - 4 - ui_text_w(UI_S, c) - 8;
            ui_chip(cx, PV_Y0 + 2, UI_S, 0, UI_LIGHT, c);
            ui_put_s(b + ui_fit(b, sizeof b - sizeof tl, t, UI_S, cx - RX0 - 12 - ui_text_w(UI_S, tl)), tl);
            ui_text(RX0 + 5, PV_Y0 + 1, UI_S, UI_TEXT, 0, b);
        } else {
            ui_text((RX0 + RX1) / 2, PV_Y0 + 16, UI_S, UI_DIM, OPT_CENTERX, "Empty");
        }
        /* the sample rows */
        u32 fs = cfw_first_row(n, hl >= 0 ? (u32)hl : 0, SL_ROWS);
        u8 use[POOL_SLOTS];
        tracks_using(app, use);
        for (u32 k = 0; k < SL_ROWS && fs + k < n; k++) {
            u32 i = fs + k;
            int y = SL_Y0 + (int)k * SL_H, on = (s32)i == hl;
            if (!cfw_pool_sample(pool, slots[i], &sm))
                continue;
            if (on)
                ui_rect(C_SEL, RX0, y, RX1, y + SL_H - 1, 2);
            cfw_home_wave(&sm, RX0 + 3, y + 3, RX0 + 27, y + SL_H - 3, on ? 0x2a2a30 : 0x8a8a94);
            char len[16];
            put_len(len, &sm)[0] = 0;
            int lw = ui_text_w(UI_S, len);
            ui_text(RX1 - 4, y + 1, UI_S, on ? 0x3a3a40 : UI_DIM, OPT_RIGHTX, len);
            u32 used = slots[i] < POOL_SLOTS ? use[slots[i]] : 0;
            char ub[24], *p = ub;
            for (u32 t = 0; t < SAMPLE_TRACKS; t++)
                if ((used >> t) & 1) { /* "T1-3 5 7-8" (one per track was 153 px at eight: over the name and the wave) */
                    u32 e = t;
                    while (e + 1 < SAMPLE_TRACKS && (used >> (e + 1) & 1))
                        e++;
                    *p = p == ub ? 'T' : ' ';
                    p++;
                    p = cfw_put_uint(p, t + 1);
                    if (e > t)
                        *p++ = '-', p = cfw_put_uint(p, e + 1);
                    t = e;
                }
            *p = 0;
            int uw = ub[0] ? ui_text_w(UI_S, ub) + 6 : 0;
            if (ub[0])
                ui_text(RX1 - 10 - lw, y + 1, UI_S, on ? 0x1d4fbf : UI_BLUE, OPT_RIGHTX, ub);
            char nb[40];
            ui_fit(nb, sizeof nb, sm.name, UI_S, RX1 - RX0 - 40 - lw - uw - 10);
            ui_text(RX0 + 32, y + 1, UI_S, on ? 0 : UI_LIGHT, 0, nb);
        }
        if (!n && !top)
            ui_text((RX0 + RX1) / 2, SL_Y0 + 20, UI_S, UI_DIM, OPT_CENTERX, "No samples in this folder");
    }
    /* memory: one bar, a segment per folder in its colour */
    /* stock's "Memory n%" (FUN_60103d60: the pool's used samples x 100 / its capacity, in floats) */
    u32 cap = U32(pool, POOL_CAP), used = (u32)((s32)(U32(pool, POOL_USED) - U32(pool, POOL_DATA)) >> 1);
    s32 pct = cap ? (s32)((float)used * 100.0f / (float)cap) : -1;
    cap *= 2; /* bytes */
    ui_text(FX0 + 2, MEM_Y - 2, UI_S, UI_SUB, 0, "MEMORY");
    const int bx0 = 92, bx1 = RX1 - 106 - 8; /* (clear of the widest amount, "128.0 MB - 100%": 106 px) */
    ui_rect(0x1c1c22, bx0, MEM_Y, bx1, MEM_Y + 8, 2);
    int x = bx0;
    for (u32 k = 0; k < nf && cap; k++) {
        int wd = (int)((fbytes[k] >> 10) * (u32)(bx1 - bx0) / ((cap >> 10) | 1u)); /* KB: no 64-bit division */
        if (wd > 0) {
            ui_rect(cfw_colors_folder_rgb(names + k * POOL_NAME_LEN), x, MEM_Y, x + wd - (wd > 2), MEM_Y + 8, 0);
            x += wd;
        }
    }
    char *p = put_mb(b, total);
    if (pct >= 0)
        p = cfw_put_str(cfw_put_uint(cfw_put_str(p, " - "), (u32)pct), "%");
    *p = 0;
    ui_text(RX1, MEM_Y - 2, UI_S, UI_TEXT, OPT_RIGHTX, b);
    /* the colour picker over the folders */
    if (picking) {
        const int px0 = FX0, py0 = 132, px1 = px0 + 12 + CFW_NCOL * 18, py1 = py0 + 56; /* (8 px both sides of the row) */
        ui_popup(px0, py0, px1, py1, 6);
        char *q = cfw_put_str(b, "COLOUR - ");
        ui_fit(q, sizeof b - 10, cfw_colors_name(pick_sel), UI_S, 80);
        ui_text(px0 + 8, py0 + 5, UI_S, UI_SUB, 0, b);
        for (u32 k = 0; k < CFW_NCOL; k++) {
            int sx = px0 + 8 + (int)k * 18, sy = py0 + 26;
            if (k == pick_sel)
                ui_rect(UI_TEXT, sx - 2, sy - 2, sx + 16, sy + 20, 4);
            ui_rect(cfw_colors_swatch(k), sx, sy, sx + 14, sy + 18, 3);
        }
    }
    ui_end();
    return 0;
}
