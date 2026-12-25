/* Folder colours: every sample-pool folder has a colour, White by default (= stock look).
 *   Menu > Samples > View Sample Pool: a stripe in the folder's colour left of each folder row; on a
 *   highlighted folder the top key left of the screen opens a palette where the "Memory" row is:
 *   encoder = colour (pads follow live), encoder click or the top key = set, Back = cancel.
 *   Step pads: a trig whose sample sits in a coloured folder lights in that colour instead of the
 *   stock trig colour (per sample, not per track). Playhead, held / selected steps stay stock.
 * Colours are kept by folder name in /Projects/cfwColors (one file for all projects: a folder name
 * keeps its colour everywhere; stock Save copies only its own files into a project). A file the card failed to read is
 * not written over: the picker reads it again first.
 * The pad part runs from the LED set hook (cfw_led_set) and the main loop's tick. */
#include "slice.h"
#include "jam.h"
#include "dlw.h"
#include "ui.h"
extern char fw_app_obj[];

#define COL_CORE 1
#define COL_UI 1

#define COL_MAGIC 0x434f4c31u /* "COL1" */
#define COL_FILE "/Projects/cfwColors"
#define COL_MAX 96
#define NCOL CFW_NCOL
extern void fw_in_encoder(void *l, u32 a, u32 b, u32 c);
extern void fw_in_button(void *l, u32 a, u32 b, u32 c);

/* pad LED colours of 1.. (R, G, B; White = the stock trig) and the same colours on screen */
#if COL_CORE
static const u8 led_rgb[NCOL - 1][3] = {
    {0xa0, 0x08, 0x04}, {0xa0, 0x38, 0x00}, {0x90, 0x78, 0x00}, {0x48, 0xa0, 0x00},
    {0x00, 0xa0, 0x20}, {0x00, 0x8c, 0x8c}, {0x00, 0x28, 0xc0}, {0x60, 0x08, 0xc0}, {0xb0, 0x14, 0x60}};
#endif
static const u32 scr_rgb[NCOL] = {0xffffff, 0xff4a3d, 0xff9a2e, 0xffd23f, 0xa8e03a,
                                  0x2bd45a, 0x2ad4d4, 0x3a7bff, 0x9b5cff, 0xff5aa8};
#if COL_UI
static const char *const col_name[NCOL] = {"White", "Red", "Orange", "Yellow", "Lime",
                                           "Green", "Cyan", "Blue", "Purple", "Pink"};

#endif
struct col_entry {
    char name[POOL_NAME_LEN];
    u8 color;
    u8 pad[2];
};
struct colors {
    u32 magic;
    void *app;
    u32 n;
    u8 loaded, open, sel, folder; /* loaded: 1 read (or no file), 2 the card failed; picker: open, colour, folder index */
    u8 orig, nhid, inpool, lit;   /* inpool: the browser is showing the pool (its folder list was seen); lit: pads redrawn */
    u8 hid[8];                    /* stock widgets hidden under the Sample Pool screen (pool.c) */
    u32 key;
    u8 pat[16];                   /* pattern mode: the patterns with content, as stock lights them (pages.c) */
    struct col_entry e[COL_MAX];
};

#define COL_SHARED static

/* the state hangs off the knob pages' heap state (cfw_ram is full); 0 = not there (yet) */
#if COL_CORE
COL_SHARED struct colors *col_peek(void) { return cfw_state_get(cfw_pages_colors(0), sizeof(struct colors), COL_MAGIC, 0); }
static struct colors *col_state(void) { return cfw_state_get(cfw_pages_colors(1), sizeof(struct colors), COL_MAGIC, 1); }

COL_SHARED void load(struct colors *c)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    u32 hdr[2];
    c->loaded = 1;
    c->n = 0;
    if (!cfw_fopen(f, COL_FILE, FA_READ))
        return;
    int r = fw_file_read(f, hdr, sizeof hdr);
    if (r == (int)sizeof hdr && hdr[0] == COL_MAGIC && hdr[1] <= COL_MAX) {
        r = fw_file_read(f, c->e, hdr[1] * sizeof c->e[0]);
        c->n = r > 0 ? (u32)r / sizeof c->e[0] : 0; /* (a short file: the whole entries in it; none would let the next
                                                     * save drop them all) */
    }
    if (r < 0)
        c->loaded = 2; /* the card failed: its colours unknown (none shown), nothing saved over them */
    fw_file_close(f);
    u32 kept = 0; /* only coloured folders stay (older files also hold White ones) */
    for (u32 i = 0; i < c->n; i++) {
        if (!c->e[i].color || c->e[i].color >= NCOL)
            continue;
        if (kept != i)
            cfw_copy(&c->e[kept], &c->e[i], sizeof c->e[0]);
        kept++;
    }
    c->n = kept;
}

#endif
#if COL_UI
static void save(const struct colors *c)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    u32 hdr[2] = {COL_MAGIC, c->n}, n = c->n * sizeof c->e[0];
    if (c->loaded != 1) /* (the card failed on the read: nothing saved over it) */
        return;
    int ok = cfw_fopen(f, COL_FILE, FA_WRITE_NEW);
    if (ok) {
        ok = fw_file_write(f, hdr, sizeof hdr) == (int)sizeof hdr && fw_file_write(f, c->e, n) == (int)n;
        ok = fw_file_close(f) && ok;
    }
    if (!ok)
        cfw_menu_toast(fw_app_obj + APP_MENU_CTX, "Card error: not saved");
}

#endif
static int name_eq(const char *a, const char *b)
{
    for (u32 i = 0; i < POOL_NAME_LEN; i++) {
        if (a[i] != b[i])
            return 0;
        if (!a[i])
            return 1;
    }
    return 1;
}

#if COL_CORE
COL_SHARED u32 color_of(struct colors *c, const char *name)
{
    if (!c->loaded)
        load(c);
    for (u32 i = 0; i < c->n; i++)
        if (name_eq(c->e[i].name, name))
            return c->e[i].color;
    return 0;
}

#endif
#if COL_UI
static void set_color(struct colors *c, const char *name, u32 col)
{
    u32 i;
    for (i = 0; i < c->n && !name_eq(c->e[i].name, name); i++)
        ;
    if (!col) { /* White = no entry: folders that went back to stock don't use up the list */
        if (i < c->n) {
            c->n--;
            cfw_copy(&c->e[i], &c->e[c->n], sizeof c->e[0]);
        }
        return;
    }
    if (i == c->n) {
        if (c->n >= COL_MAX)
            return;
        c->n++;
    }
    cfw_copy(c->e[i].name, name, POOL_NAME_LEN);
    c->e[i].name[POOL_NAME_LEN - 1] = 0;
    c->e[i].color = (u8)col;
}

/* the picker's colour for its folder, the pads following */
static void pick(struct colors *c, const char *names, u32 col)
{
    set_color(c, names + c->folder * POOL_NAME_LEN, col);
    cfw_colors_refresh_pads();
}

#endif
#if COL_CORE
/* ---- pads (from the LED hook) ----------------------------------------------------------------- */
/* ---- pad colours (canvas step 42): the stock layout with the track colours. Stock picks a colour constant per role;
 * the roles below are swapped for the track's colour (palette B, LED versions), the rest (playhead orange, Perform,
 * pattern mode, mute / solo / variation pads) stay stock. A coloured sample folder still wins on a plain trig. */
extern const u8 fw_led_trig_color[], fw_led_sel_trig[], fw_led_sel_empty[], fw_led_side_dim[], fw_led_side_sel[];
/* the track palette on the pads (ui.c ui_pal_rgb, the same order): vibrant (user, 2026-11-20), and /9 for the side
 * column's unselected tracks */
static const u8 pal_led[TRACK_PAL][3] = {{0xff, 0x30, 0x00}, {0xff, 0xc0, 0x00}, {0xc0, 0x00, 0xff}, {0x00, 0xff, 0x80},
                                         {0xff, 0x00, 0x60}, {0x00, 0xe0, 0xff}, {0x80, 0xff, 0x00}, {0x60, 0x20, 0xff},
                                         {0xff, 0x80, 0x30}, {0x50, 0x70, 0xa0}, {0x00, 0xa0, 0x70}, {0xc0, 0xc0, 0xc0}};
static const u8 pal_dim[TRACK_PAL][3] = {{0x1c, 0x05, 0x00}, {0x1c, 0x15, 0x00}, {0x15, 0x00, 0x1c}, {0x00, 0x1c, 0x0e},
                                         {0x1c, 0x00, 0x0b}, {0x00, 0x19, 0x1c}, {0x0e, 0x1c, 0x00}, {0x0b, 0x04, 0x1c},
                                         {0x1c, 0x0e, 0x05}, {0x09, 0x0c, 0x12}, {0x00, 0x12, 0x0c}, {0x15, 0x15, 0x15}};

static const u8 pal_lock[TRACK_PAL][3] = {{0x33, 0x0a, 0x00}, {0x33, 0x26, 0x00}, {0x26, 0x00, 0x33}, {0x00, 0x33, 0x1a},
                                          {0x33, 0x00, 0x13}, {0x00, 0x2d, 0x33}, {0x1a, 0x33, 0x00}, {0x13, 0x06, 0x33},
                                          {0x33, 0x1a, 0x0a}, {0x10, 0x16, 0x20}, {0x00, 0x20, 0x16}, {0x26, 0x26, 0x26}};
static const u8 sel_lock[3] = {0x00, 0x0f, 0x33}; /* (pal_led / 5; stock's selected blue 00 4b ff / 5) */

const u8 *cfw_track_pad(u32 idx, const u8 *rgb)
{
    struct colors *c = col_peek();
    if (!c || !c->app || !rgb)
        return 0;
    const u8 *ik = cfw_iso_rgb(idx); /* the isometric keyboard's pads (iso.c) */
    if (ik)
        return ik;
    u32 row = idx / LED_COLS, col = idx % LED_COLS;
    if (row >= PAD_ROWS)
        return 0;
    void *ctrl = (char *)c->app + APP_CTRL, *mode = PTR(ctrl, CTRL_MODE);
    if (cfw_ptr_ok(mode) && mode == PTR(ctrl, CTRL_PAT_MODE) && col < PAD_COLS) { /* empty = stock's 050e0a */
        u32 k = row * PAD_COLS + col, bit = 1u << (k & 7);
        c->pat[k >> 3] = (u8)(rgb[0] != 0x05 || rgb[1] != 0x0e || rgb[2] != 0x0a ? c->pat[k >> 3] | bit : c->pat[k >> 3] & ~bit);
        /* its colour (pages.c pattern colours): with content full, empty dim; the playing and the queued one stock's */
        const struct mod_save *ms = cfw_mod_save_data();
        void *pm = (char *)c->app + APP_PATMGR;
        u32 pc = ms ? ms->pcol[k] : 0; /* (1..TRACK_PAL: mod.c checks them on load) */
        if (!pc || k == U32(pm, PM_PLAYING) || k == U32(pm, PM_QUEUED))
            return 0;
        return c->pat[k >> 3] & bit ? pal_led[pc - 1] : pal_dim[pc - 1];
    }
    if (col == 16 && !cfw_is_step_grid(mode))
        return cfw_jam_led(ctrl, row);
    if (!cfw_is_step_grid(mode))
        return 0; /* Perform, pattern mode: stock */
    u32 bank = U8(mode, MODE_BANK) ? 1u : 0u, k = row;
    if (col < PAD_COLS && !U8(mode, 0x18) && !(U32(mode, MODE_VARIATION_ROWS) & (1u << (row + bank * 8))) &&
        (rgb == fw_led_trig_color || rgb == fw_led_sel_trig || rgb == fw_led_sel_empty || !(rgb[0] | rgb[1] | rgb[2]))) {
        u32 t = bank * 8 + row;
        const u8 *led = cfw_pulse_led(t, U32(ctrl, CTRL_TRACK_PAGE + t * 4) * PAD_COLS + col);
        if (led)
            return led;
    }
    if (col < PAD_COLS && cfw_ram.rnd_x >= RND_THIN && cfw_ram.rnd_x <= RND_SCAT) {
        static const u8 empty[3] = {0, 0, 0}, moved[3] = {0, 0xcb, 0xad}, lock[3] = {0, 0x29, 0x23};
        if (rgb == fw_led_trig_color || rgb == fw_led_sel_trig || rgb == fw_led_sel_empty || !(rgb[0] | rgb[1] | rgb[2])) {
            void *st = cfw_pad_step(c->app, idx);
            u8 *from = cfw_step_source(st);
            if (from != st) {
                if (!from || !cfw_step_on(from))
                    return rgb == fw_led_sel_trig || rgb == fw_led_sel_empty ? fw_led_sel_empty : empty;
                return from[STEP_MASK + 3] & (MASK_CXTL >> 24) ? lock : moved;
            }
        }
    }
    if ((rgb == fw_led_trig_color || rgb == fw_led_sel_trig) && col < PAD_COLS && cfw_cx_lock_pad(k + bank * 8u, col))
        /* a lock trig (chance.c): a fifth as bright as a trig (hardware 2026-12-12: a third was too close), the selected
         * row's blue too (bank 2: a grey, as its white) */
        return rgb == fw_led_sel_trig ? sel_lock : pal_lock[bank ? TRACK_PAL - 1 : ui_track_pal(k)];
    if (bank && col < PAD_COLS && !U8(mode, 0x18) && (rgb == fw_led_trig_color || rgb == fw_led_sel_trig)) {
        const u8 *led = cfw_line_led(row, U32(ctrl, CTRL_TRACK_PAGE + (8 + row) * 4) * PAD_COLS + col);
        if (led)
            return led;
    }
    if (cfw_ram.screen.tcol_stock) /* Settings > Track Colors = Stock: stock's pads */
        return 0;
    if (col < PAD_COLS) {
        if (bank) /* the MIDI / synth bank: stock's trigs (white, blue selected, a Play+ synth's own colour; hardware
                   * 2026-12-04: the sample tracks' colours showed through) */
            return 0;
        /* selected (a held / Shift-latched trig, the selected track's row): stock's dark blue, everywhere; the rest
         * in the track colours at full brightness (user, 2026-11-21: no dimming of the others) */
        if (rgb == fw_led_trig_color)
            return pal_led[ui_track_pal(k)];
        return 0;
    }
    if (col != SELECT_COL || bank) /* mute / solo / variations; bank 2: stock's purple (user, 2026-12-05: no track colours) */
        return 0;
    if (rgb == fw_led_side_sel)
        return fw_led_sel_trig; /* a selected track: blue (00 4b ff), as its trigs */
    if (rgb == fw_led_side_dim)
        return pal_dim[ui_track_pal(k)];
    return 0;
}

/* pool slot si's folder colour: an index into the colour tables, 0 = White / not coloured / unknown */
static u32 slot_color(struct colors *c, s32 si)
{
    void *pool = cfw_app_pool(c->app);
    s32 fo = pool ? cfw_pool_folder(pool, si) : -1;
    return fo >= 0 ? color_of(c, (const char *)PTR(pool, POOL_META) + POOL_NAMES + (u32)fo * POOL_NAME_LEN) : 0;
}

/* the colour for LED idx (row * 20 + column) showing a plain trig, or 0 = stock */
const u8 *cfw_colors_pad(u32 idx)
{
    struct colors *c = col_peek();
    if (!c || !c->app || !c->loaded || !c->n)
        return 0; /* the tick sets app and loads the file; nothing coloured yet = stock */
    if (!cfw_is_step_grid(PTR((char *)c->app + APP_CTRL, CTRL_MODE)))
        return 0;
    /* The folder tint runs before the standard pad hook. Leave its stock
     * trigger colour intact so the live distribution can also hide a hit. */
    u8 *ctrl = (u8 *)c->app + APP_CTRL, *mode = PTR(ctrl, CTRL_MODE);
    if (idx < LED_COLS * PAD_ROWS && idx % LED_COLS < PAD_COLS && !U8(mode, 0x18)) {
        u32 t = idx / LED_COLS + (U8(mode, MODE_BANK) ? 8u : 0u);
        if (!(U32(mode, MODE_VARIATION_ROWS) & (1u << t)) &&
            cfw_pulse_led(t, U32(ctrl, CTRL_TRACK_PAGE + t * 4) * PAD_COLS + idx % LED_COLS))
            return 0;
    }
    void *st = cfw_pad_step(c->app, idx);
    if (cfw_ram.rnd_x >= RND_THIN && cfw_ram.rnd_x <= RND_SCAT && cfw_step_source(st) != st)
        return 0;
    u32 k = cfw_step_on(st) ? slot_color(c, cfw_step_sample(st)) : 0;
    return k ? led_rgb[k - 1] : 0;
}

/* a pool slot's folder colour on screen (the top bar's sample chips, chrome.c); 0 = White / not coloured / unknown */
u32 cfw_colors_sample_rgb(s32 si)
{
    struct colors *c = col_peek();
    if (!c || !c->app || !c->loaded || !c->n)
        return 0;
    u32 k = slot_color(c, si);
    return k ? scr_rgb[k] : 0;
}

/* ---- the pool view ---------------------------------------------------------------------------- */

/* the step pads drawn again (Settings > Track Colors changed) */
int cfw_colors_refresh_pads(void)
{
    struct colors *c = col_peek();
    void *ctrl = c && c->app ? (char *)c->app + APP_CTRL : 0, *mode = ctrl ? PTR(ctrl, CTRL_MODE) : 0;
    if (!cfw_is_step_grid(mode))
        return 0;
    cfw_refresh_pads(ctrl);
    return 1;
}

const u8 *cfw_pat_used(void)
{
    struct colors *c = col_peek();
    return c ? c->pat : 0;
}

#endif
#if COL_UI
/* for pool.c: the colours on screen, the picker */
u32 cfw_colors_swatch(u32 k) { return scr_rgb[k < NCOL ? k : 0]; }
const char *cfw_colors_name(u32 k) { return col_name[k < NCOL ? k : 0]; }
u32 cfw_colors_folder_rgb(const char *name)
{
    struct colors *c = col_peek();
    return scr_rgb[c ? color_of(c, name) : 0];
}
int cfw_colors_picker(u32 *folder, u32 *sel)
{
    struct colors *c = col_peek();
    if (!c || !c->open)
        return 0;
    *folder = c->folder;
    *sel = c->sel;
    return 1;
}

/* the browser screen is up showing the pool's folders: its folder list widget, else 0 */
static void *pool_list(void *app, void **disp_out, void **meta_out)
{
    void *ui = PTR((char *)app + APP_LISTENER, LISTENER_UI), *pool = cfw_app_pool(app), *meta;
    *meta_out = meta = pool ? PTR(pool, POOL_META) : 0; /* (first: the picker left by another key takes its colour back) */
    if (!cfw_ptr_ok(ui) || PTR(ui, UI_CUR_SCREEN) != PTR(ui, UI_BROWSER_SCREEN))
        return 0;
    void *mscr = PTR(ui, UI_MENU_SCREEN), *disp = cfw_ptr_ok(mscr) ? PTR(mscr, SCR_DISP) : 0;
    if (!cfw_ptr_ok(disp) || !cfw_ptr_ok(meta))
        return 0;
    void **tab = PTR(disp, DISP_TABLE), *list = 0;
    int title = 0;
    for (u32 i = 0; i < DISP_SLOTS; i++) {
        void *w = tab[i];
        if (!cfw_ptr_ok(w) || !(U32(w, WG_FLAGS) & WG_VISIBLE))
            continue;
        const char *t = PTR(w, W_TEXT);
        if (cfw_ptr_ok(t) && cfw_str_is(t, "Sample Pool"))
            title = 1;
        if (U32(w, W_X) == 10 && U32(w, W_Y) == 28 && U32(w, W_H) == 150)
            list = w;
    }
    *disp_out = disp;
    return title ? list : 0;
}

/* the browser screen showing the pool: FreePlay's panel over it (pool.c) and the picker; else the panel gone */
static void pool_view(void *app, struct colors *c)
{
    struct cfw_view *v = cfw_view_state();
    void *disp = 0, *meta = 0, *list = pool_list(app, &disp, &meta); /* (disp: the browser screen is the current one) */
    void *ui = PTR((char *)app + APP_LISTENER, LISTENER_UI), *br = cfw_ptr_ok(ui) ? PTR(ui, UI_BROWSER_SCREEN) : 0;
    c->inpool = disp && cfw_ptr_ok(br) && (list || c->inpool); /* inside a folder the title is the folder's: the pool still */
    int mine = v->wmode == WMODE_POOL && cfw_view_alive(v);
    if (!c->inpool) {
        for (u32 i = 0; mine && i < c->nhid; i++)
            VFN(v->disp, DISP_SHOW, void, u32)(v->disp, c->hid[i]);
        c->nhid = 0;
        if (c->open && cfw_ptr_ok(meta)) /* the picker left by another key: its trial colour taken back, as Back does */
            pick(c, (const char *)meta + POOL_NAMES, c->orig);
        c->open = 0;
        if (mine)
            cfw_view_close(0, v); /* (the pool panel: no menu list to bring back, so no screen needed) */
        return;
    }
    if (!mine) {
        if (cfw_view_alive(v) || !cfw_view_open(disp, v, WMODE_POOL, 0, UI_TOP_H, 320, UI_KEYS_Y - UI_TOP_H))
            return;
        c->key = 0;
        VFN(disp, DISP_SHOW, void, u32)(disp, (u32)v->slot);
    }
    v->ctx = br;
    { /* the screen is all ours: stock's list and memory row hidden (stock shows them again on each move); not the toast,
       * which shows over any screen */
        void **tab = PTR(disp, DISP_TABLE);
        const u32 *ts = (const u32 *)((char *)ui + UI_TOAST + TOAST_BOX);
        for (u32 i = 0; i < DISP_SLOTS; i++) {
            void *w = tab[i];
            if (!cfw_ptr_ok(w) || !(U32(w, WG_FLAGS) & WG_VISIBLE) || w == v->widget || (s32)U32(w, W_Y) < 24 ||
                (s32)U32(w, W_Y) >= 210 || i == ts[0] || i == ts[1] || i == ts[2])
                continue;
            VFN(disp, DISP_HIDE, void, u32)(disp, i);
            u32 k = 0;
            while (k < c->nhid && c->hid[k] != i)
                k++;
            if (k == c->nhid && c->nhid < sizeof c->hid)
                c->hid[c->nhid++] = (u8)i;
        }
    }
    u32 key = U32(br, BR_LIST_CUR) * 131u ^ U32(br, BR_LIST_N) * 7u ^ (u32)U8(br, BR_FOLDERS) << 16 ^ (u32)c->open << 20 ^
              (u32)c->sel << 24 ^ c->n;
    for (u32 i = 0; i < c->n; i++)
        key = key * 31u + c->e[i].color;
    if (key != c->key) {
        c->key = key;
        VFN(disp, DISP_REFRESH, void, u32)(disp, (u32)v->slot);
    }
}

#endif
#if COL_CORE
void cfw_tcol_tick(void); /* tcol.c: Track Colors saved once its screen is gone */
void cfw_colors_tick(void *app)
{
    cfw_tcol_tick();
    struct colors *c = col_state();
    if (!c)
        return;
    c->app = app;
    if (!c->loaded)
        load(c);
    if (!c->lit) /* stock lit the pads at boot before this state existed: once in its colours (hardware 2026-11-24) */
        c->lit = (u8)cfw_colors_refresh_pads();
    pool_view(app, c);
}
#endif
#if COL_UI

int cfw_colors_input(u32 kind, u32 id, u32 val)
{
    struct cfw_view *v = &cfw_ram.view;
    struct colors *c = col_peek();
    if (v->wmode != WMODE_POOL || !cfw_view_alive(v) || !c || !c->app)
        return 0;
    void *disp = 0, *meta = 0;
    pool_list(c->app, &disp, &meta);
    void *br = v->ctx;
    if (!c->inpool || !cfw_ptr_ok(meta) || !cfw_ptr_ok(br))
        return 0;
    /* (user, 2026-11-21) left keys: COLOR = the folder's colour (the highlighted one, or the one open), ADD NEW = a
     * new folder (stock's <Add New Folder> row, which the screen no longer shows) */
    u32 top = U8(br, BR_FOLDERS), sel = U32(br, BR_LIST_CUR), nf = U32(meta, POOL_FOLDERS);
    const u32 *rows = PTR(br, BR_POOL_SLOTS);
    u32 fo = top ? sel : U32(br, BR_LIST_N) && cfw_ptr_ok((void *)rows) && rows[0] < POOL_SLOTS ? U32(meta, 4 * rows[0]) : nf;
    const char *name = (const char *)meta + POOL_NAMES;
    void *l = (char *)c->app + APP_LISTENER;
    if (!c->open) {
        if (kind == IN_ENC && top && (s32)val > 0 && sel + val >= nf) { /* the last folder is the end of the list */
            if (nf && sel + 1 < nf)
                fw_in_encoder(l, 0, nf - 1 - sel, 0);
            return 1;
        }
        if (kind != IN_KEY || (id != BTN_TOP && id != BTN_BOT))
            return 0;
        if (val == IN_PRESS && id == BTN_TOP && fo < nf) {
            if (c->loaded == 2)
                load(c); /* the card failed at start-up: again, before a pick is saved over the file */
            c->folder = (u8)fo;
            c->orig = c->sel = (u8)color_of(c, name + fo * POOL_NAME_LEN);
            c->open = 1;
        } else if (val == IN_PRESS && id == BTN_BOT && top) { /* stock's own flow: its row, then Enter */
            if (sel != nf)
                fw_in_encoder(l, 0, nf - sel, 0);
            fw_in_button(l, BTN_CLICK, 0, 0);
            fw_in_button(l, BTN_CLICK, 1, 0);
        }
        return 1; /* both keys are ours in the pool view (no accidental Enter) */
    }
    if (kind == IN_ENC) {
        s32 s = (s32)c->sel + (s32)val;
        c->sel = (u8)(s < 0 ? 0 : s >= NCOL ? NCOL - 1 : s);
        pick(c, name, c->sel); /* live */
        return 1;
    }
    if (kind == IN_KNOB)
        return 1;
    if (kind != IN_KEY)
        return 0;
    if (val != IN_PRESS)
        return id == BTN_CLICK || id == BTN_TOP || id == BTN_BOT || id == BTN_BACK;
    if (id == BTN_CLICK || id == BTN_TOP) {
        pick(c, name, c->sel);
        save(c);
        c->open = 0;
        return 1;
    }
    if (id == BTN_BACK) {
        pick(c, name, c->orig);
        c->open = 0;
        return 1;
    }
    return id == BTN_BOT; /* (nothing: as without the picker, no accidental Enter) */
}

#endif
#if COL_CORE
int cfw_colors_render(void *w)
{
    (void)w;
    struct cfw_view *v = &cfw_ram.view;
    struct colors *c = col_peek();
    return c && c->app && c->inpool ? cfw_pool_render(c->app, v->ctx) : 0;
}
#endif
