/* The panels' plumbing (in-image code): FreePlay screens are a widget in the firmware's own display manager (50
 * retained display-list widgets, each cached in RAM_G and APPENDed into every frame): a stock "rect" widget (type 9)
 * whose vtable is replaced by cfw_wave_vt, so the stock code owns allocation, caching, frame composition and
 * destruction, and FreePlay only supplies render(). The menu screen's update / hide hooks put up the Menu, LFO,
 * USB Audio, Track Colours and About pages; the knob pages, Sample Pool and questions have their own (pages.c,
 * colors.c, menu.c). Also here: the display-list helpers, the sample pool reader, the waveform window (cursor, zoom)
 * the Start / End page and the Slicer use, and the Sample Start / End formatter hook. */
#include "slice.h"

#include "dlw.h"
#include "ui.h"

/* ---- the display-list helpers (dlw.h) ---- */
void cfw_eve_sync(void)
{
    fw_eve_end();
    cfw_eve_wait(); /* (bounded: a display chip fault must not hang the main loop) */
    fw_eve_begin();
    DLW.n = 0;
}

u32 cfw_slen(const char *s)
{
    u32 n = 0;
    while (s[n])
        n++;
    return n;
}

void cfw_dl(u32 w)
{
    if ((w >> 30) == 1 && DLW.tot >= DL_BUDGET) /* VERTEX2F past the budget: dropped */
        return;
    DLW.tot++;
    if (DLW.n >= 640) /* keep each burst well inside the 4 KB command ring */
        eve_sync();
    fw_eve_word(w); /* (cfw_eve_w written out: this runs for every display-list word) */
    fw_eve_wp = (u16)((fw_eve_wp + 4) & 0xfff);
    DLW.n++;
}

/* CMD_TEXT: 3 words + the string padded to a word */
void cfw_text_f(int x, int y, u32 font, u32 color, u32 opts, const char *s)
{
    dl(DL_COLOR_RGB(color));
    if (DLW.n >= 600)
        eve_sync();
    if (DLW.tot >= DL_BUDGET)
        return; /* (text: the coprocessor writes about two display-list words a glyph) */
    fw_eve_text((u32)x & 0xffff, y, font, opts, s, 0);
    u32 n = slen(s);
    DLW.n += 3 + (n + 4) / 4;
    DLW.tot += 2 * n + 2;
}

void cfw_vline(int x16, int y0, int y1)
{
    dl(DL_VERTEX2F(x16, y0 * SUB));
    dl(DL_VERTEX2F(x16, y1 * SUB));
}

#define IS_USB(m) ((m) == WMODE_USB)

/* ---- firmware imports ------------------------------------------------------------------ */
extern void fw_menu_screen_update(void *scr);
extern void fw_menu_screen_hide(void *scr);
extern void fw_browser_update(void *scr); /* file browser screen vt+0x0c / +0x08 */
extern void fw_browser_mem(void *scr);    /* its memory bar + label shown (Play+ FUN_6010331c) */
extern void fw_browser_hide(void *scr);
extern void fw_kb_update(void *scr); /* name keyboard screen vt+0x0c / +0x08 */
extern void fw_kb_hide(void *scr);

/* the panel: screen coordinates (320x240: header 0..22, soft-key bar 218..240) */
#define PANEL_X 0
#define PANEL_Y 24
#define PANEL_W 320
#define PANEL_H 192

/* stock type-9 vtable (0x600770fc) with render replaced */
static int cfw_wave_render(void *w);
const void *const cfw_wave_vt[10] = {
    (const void *)cfw_wave_render, fw_w9_append, fw_w9_cache, fw_w9_nop, fw_w9_nop,
    fw_w9_nop, fw_w9_set_colors, fw_w9_nop, fw_w9_nop, fw_w9_delete,
};

/* ---- sample pool ------------------------------------------------------------------------- */

u32 cfw_sample_bytes(const struct sample *sm) { return ST_IN_RAM(sm->ch[0], sm->frames) * sm->channels * 2u; }

u32 cfw_pool_stats(void *pool, u32 *bytes)
{
    struct sample sm;
    u32 n = 0;
    *bytes = 0;
    for (u32 i = 0; i < POOL_SLOTS; i++)
        if (cfw_pool_sample(pool, i, &sm))
            n++, *bytes += cfw_sample_bytes(&sm);
    return n;
}

int cfw_pool_sample(void *pool, u32 idx, struct sample *out)
{
    if (!pool || idx >= POOL_SLOTS)
        return 0;
    char *e = (char *)PTR(pool, POOL_ENTRIES) + idx * POOL_ENTRY_SIZE;
    const s16 **b = PTR(e, ENT_CH_BEGIN), **en = PTR(e, ENT_CH_END);
    u32 n = (u32)(en - b);
    out->frames = U32(e, ENT_FRAMES);
    if (n == 0 || n > 2 || out->frames == 0 || !b[0])
        return 0;
    out->channels = n;
    out->ch[0] = b[0];
    out->ch[1] = n > 1 && b[1] ? b[1] : b[0];
    out->rate = AT(e, ENT_RATE, float);
    out->name = e + ENT_NAME;
    return 1;
}

/* ---- a waveform view's window (the Start / End page, the Slicer) ------------------------------
 * Positions 0..32767 (the Sample Start / End scale). The window shows [view0, view0 + span) with
 * span = 32768 >> zoom; the cursor stays inside it. */
#define PTS_MAGIC 0x50545331u /* "PTS1" */
#define ZOOM_MAX 7

struct cfw_pts *cfw_pts(void)
{
    struct cfw_view *v = &cfw_ram.view;
    struct cfw_pts *t = v->pts;
    if ((!t || t->magic != PTS_MAGIC) && (t = cfw_state_make(&v->pts, sizeof *t, PTS_MAGIC))) /* (cfw_state_new: the pool arena) */
        t->cursor = 16384;
    return t;
}

u32 cfw_pts_span(const struct cfw_pts *t) { return 32768u >> t->zoom; }

void cfw_pts_keep_visible(struct cfw_pts *t)
{
    u32 sp = cfw_pts_span(t), c = t->cursor, v0 = t->view0;
    if (c < v0)
        v0 = c;
    if (c >= v0 + sp)
        v0 = c - sp + 1;
    if (v0 + sp > 32768u)
        v0 = 32768u - sp;
    t->view0 = (u16)v0;
}

void cfw_pts_move(struct cfw_pts *t, s32 d, u32 unit) /* unit: position units per detent */
{
    s32 c = (s32)t->cursor + d * (s32)unit;
    t->cursor = (u16)(c < 0 ? 0 : c > 32767 ? 32767 : c);
    cfw_pts_keep_visible(t);
}

void cfw_pts_zoom(struct cfw_pts *t, s32 d)
{
    s32 z = (s32)t->zoom + (d > 0 ? 1 : -1);
    if (z < 0 || z > ZOOM_MAX)
        return;
    cfw_pts_keep_visible(t); /* (a cursor set off screen, the Slicer's cut: in view first, rel no wrap) */
    u32 old = cfw_pts_span(t), rel = t->cursor - t->view0; /* keep the cursor at the same screen spot */
    t->zoom = (u8)z;
    u32 sp = cfw_pts_span(t);
    u32 off = rel * sp / old; /* < 2^30 */
    t->view0 = (u16)(t->cursor > off ? t->cursor - off : 0);
    cfw_pts_keep_visible(t);
}

int (cfw_ptr_ok)(const void *p) /* (in brackets: the analyzer's cfw_ptr_ok macro, slice.h) */
{
    u32 a = (u32)p;
    return CFW_IS_RAM(a) || CFW_IS_CODE(a);
}

/* a step or track object a screen got hold of (a cached pointer, the formatter's argument): in RAM (steps are
 * BUF_STEP_SIZE apart, so every other one is only 2-aligned), with a vtable whose getParam is code */
int cfw_step_ok(const void *o)
{
    u32 a = (u32)o, vt, fn;
    if ((a & 1) || !CFW_IS_RAM(a))
        return 0;
    vt = U32(o, 0);
    if ((vt & 3) || !(CFW_IS_RAM(vt) || CFW_IS_CODE(vt)))
        return 0;
    fn = U32((void *)vt, STEP_VT_GET_PARAM);
    return (fn & 1) && CFW_IS_CODE(fn);
}

int cfw_param(void *o, u32 id, s16 *v)
{
    return cfw_step_ok(o) && (VFN(o, STEP_VT_GET_PARAM, u32, int, s16 *)(o, (int)id, v) & 0xff);
}

extern void fw_toast_show(void *toast, const char *msg);
extern char fw_app_obj[];
extern const char fw_step_mode_vt[]; /* the step grid's pad mode vtable (symbols.ld) */
int cfw_is_step_grid(const void *mode)
{
    return cfw_ptr_ok(mode) && PTR(mode, 0) == (const void *)fw_step_mode_vt;
}

int cfw_step_on(void *st)
{
    return cfw_ptr_ok(st) && (VFN(st, STEP_VT_IS_ON, u32)(st) & 0xff);
}

void cfw_menu_toast(void *ctx, const char *msg)
{
    fw_toast_show((char *)PTR(PTR(ctx, MENU_CTX_CTRL), CTRL_UI) + UI_TOAST, msg);
}

int cfw_toast(const char *msg)
{
    void *ui = PTR(fw_app_obj + APP_LISTENER, LISTENER_UI);
    if (!cfw_ptr_ok(ui))
        return 0;
    fw_toast_show((char *)ui + UI_TOAST, msg);
    return 1;
}

int cfw_str_is(const char *s, const char *prefix)
{
    while (*prefix && *s == *prefix)
        s++, prefix++;
    return !*prefix;
}

int cfw_str_eq(const char *a, const char *b)
{
    while (*a && *a == *b)
        a++, b++;
    return *a == *b;
}

/* the text of screen scr's first widget (its slot on the menu screen's display), 0 if none */
static const char *first_text(void *mscr, void *scr)
{
    void *disp = PTR(mscr, SCR_DISP);
    u32 slot = U32(scr, PSCR_SLOTS);
    void *w = cfw_ptr_ok(disp) && slot < DISP_SLOTS ? ((void **)PTR(disp, DISP_TABLE))[slot] : 0;
    const char *t = cfw_ptr_ok(w) ? PTR(w, W_TEXT) : 0;
    return cfw_ptr_ok(t) ? t : 0;
}

/* the Fill screen (Fill key): another class, but its six widgets sit where a knob page's do; it counts as a
 * two-row page when it is the current screen and its first name reads "Type" (checked, so a board whose manager
 * keeps another screen there is left alone) */
void *cfw_fill_screen(void *ui)
{
    void *cur = PTR(ui, UI_CUR_SCREEN), *mscr = PTR(ui, UI_MENU_SCREEN);
    if (!cfw_ptr_ok(cur) || cur != PTR(ui, UI_FILL_SCREEN) || !cfw_ptr_ok(mscr))
        return 0;
    const char *t = first_text(mscr, cur);
    return t && cfw_str_eq(t, "Type") ? cur : 0;
}

/* the screen showing knob pages, if it is the current one: ui+0 or ui+4 (two screens of the same
 * class; which one depends on context, e.g. ui+4 after boot, ui+0 once a pad was used) */
void *cfw_param_screen(void *ui)
{
    void *cur = PTR(ui, UI_CUR_SCREEN);
    if (cur && (cur == PTR(ui, UI_PARAM_SCREEN) || cur == PTR(ui, UI_PARAM_SCREEN2)))
        return cur;
    return cfw_fill_screen(ui);
}

const char *cfw_page_title(void *app)
{
    void *ui = PTR((char *)app + APP_LISTENER, LISTENER_UI);
    if (!cfw_ptr_ok(ui))
        return 0;
    void *mscr = PTR(ui, UI_MENU_SCREEN), *pscr = cfw_param_screen(ui);
    if (!cfw_ptr_ok(mscr) || !cfw_ptr_ok(pscr) || U8(mscr, SCR_VISIBLE))
        return 0;
    return first_text(mscr, pscr);
}

/* Code linked past the image end (Play+: export.c) is only used when the updater has written it:
 * header magic, length, and the sum of the words after the header must all match. */
#ifdef CFW_EXT_BASE
static int ext_valid(void) /* the appended block's header and checksum, read straight from flash */
{
    const u32 *w = (const u32 *)CFW_EXT_BASE;
    u32 n = w[1] / 4, sum = 0;
    if (w[0] != CFW_EXT_MAGIC || w[1] < 12 || w[1] > CFW_EXT_MAX) /* (bytes: a power of two, no address-like literal) */
        return 0;
    for (u32 i = 3; i < n; i++)
        sum += w[i];
    return sum == w[2];
}
#endif

/* stock's display start-up (fonts, the logo: logo.c, the first frame) as it is; FreePlay's own state starts afresh
 * first. CFW_RAMG_ZERO (the Play RT): the display RAM of the bitmaps stock no longer uploads (target.json freed: the
 * Play+ synth logos the Play never shows), {address, bytes} pairs, zeroed, so anything that would still draw one draws
 * black. The command-ring words are shared with bootanim.c. */
extern void fw_display_start(void *d, u32 mode, void *a, void *b, void *c);
void cfw_eve_w(u32 x)
{
    fw_eve_word(x);
    fw_eve_wp = (u16)((fw_eve_wp + 4) & 0xfff);
}
int cfw_eve_wait(void) /* the coprocessor done (bounded: nothing ever hangs on it) */
{
    for (u32 i = 0; i < 4000000u; i++)
        if (fw_eve_idle())
            return 1;
    return 0;
}
void cfw_boot_display(void *d, u32 mode, void *a, void *b, void *c)
{
    /* a new boot (this runs once, on the reset path, before any FreePlay code uses its state): what RAM kept over a
     * warm reset points into the old boot's heap, so cfw_ram (cfw_ram_check) and the kit's state (ui_state) start
     * afresh, the crash record keeps everything but its heap pointer */
    cfw_ram.layout = 0;
    cfw_ram_check();
    cfw_ui_ram.magic = 0;
    CFW_DBG->state = 0;
#ifdef CFW_SELFTEST
    CFW_DBG->st = 0; /* (a warm reset: the old boot's run is st_run's to report, not one to go on with) */
#endif
    fw_display_start(d, mode, a, b, c);
#ifdef CFW_RAMG_ZERO
    static const u32 zero[] = CFW_RAMG_ZERO;
    if (mode != 1 || !cfw_eve_wait())
        return;
    fw_eve_begin();
    for (u32 i = 0; i < sizeof zero / 4; i += 2) {
        cfw_eve_w(0xffffff1cu); /* CMD_MEMZERO ptr, num */
        cfw_eve_w(zero[i]);
        cfw_eve_w(zero[i + 1]);
    }
    fw_eve_end();
#endif
}

#ifdef CFW_EXT_BASE /* (the K66: everything in one block, cfw_ext_ok() is 1: slice.h) */
int cfw_ext_ok(void)
{
    struct cfw_view *v = cfw_view_state();
    if (!v->ext)
        v->ext = ext_valid() ? 1 : 2;
    return v->ext == 1;
}
#endif

#ifdef USB_SLOTS
static int sys_render(void *w) /* USB storage (canvas 39) */
{
    (void)w;
    ui_begin(UI_PANEL | UI_BG);
    ui_rect(0x5fd38d, 155, 74, 165, 84, 5); /* the card is with the computer */
    ui_text(160, 96, UI_L, UI_TEXT, OPT_CENTERX, "USB storage");
    ui_text(160, 130, UI_S, UI_SUB, OPT_CENTERX, "The card is open on the computer.");
    ui_text(160, 146, UI_S, UI_SUB, OPT_CENTERX, "Eject it there, then press Exit.");
    ui_end();
    return 0;
}
#endif

static int draw_none(void *w) { (void)w; return 0; }
static int cfw_wave_render(void *w)
{
    struct cfw_view *v = &cfw_ram.view;
    if (cfw_ram.screen.kt_dropped & SAVER_ON) { /* the screensaver is up (chrome.c): the panel draws nothing */
        ui_begin(UI_NO_BG);
        ui_end();
        return 0;
    }
    /* each panel's own drawing, by wmode (data, not a chain of tests); every slot filled: a hole test folds into a bit
     * mask the verifier reads as a code address */
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Winitializer-overrides"
    static int (*const rend[])(void *) = {
        [0 ... WMODE_ABOUT] = draw_none,
        [WMODE_PAGE] = cfw_pages_render, [WMODE_POOL] = cfw_colors_render, [WMODE_LFO] = cfw_lfo_render,
        [WMODE_MENU] = cfw_menu_render, [WMODE_DIALOG] = cfw_dialog_render, [WMODE_TCOL] = cfw_tcol_render,
        [WMODE_ABOUT] = cfw_about_render, [WMODE_USB] = cfw_usb_render, [WMODE_BROWSER] = cfw_browser_render,
        [WMODE_KB] = cfw_kb_render,
#ifdef PATCH_EDIT
        [WMODE_PATCH] = cfw_patch_render,
#endif
#ifdef USB_SLOTS
        [WMODE_SYS] = sys_render,
#endif
    };
#pragma clang diagnostic pop
    u32 m = v->wmode;
    return m < sizeof rend / sizeof rend[0] ? rend[m](w) : 0;
}

/* ---- lifecycle --------------------------------------------------------------------------- */
struct cfw_view *cfw_view_state(void)
{
    struct cfw_view *v = &cfw_ram.view;
    if (v->magic != VIEW_MAGIC) {
        cfw_zero(v, sizeof *v);
        v->magic = VIEW_MAGIC;
        v->slot = -1;
    }
    return v;
}

/* Our widget still exists exactly where we left it (never touch a slot we don't own). */
int cfw_view_alive(struct cfw_view *v)
{
    if (v->magic != VIEW_MAGIC || v->slot < 0 || v->slot >= DISP_SLOTS || !v->disp || !v->widget)
        return 0;
    void **table = PTR(v->disp, DISP_TABLE);
    return table && table[v->slot] == v->widget && *(const void **)v->widget == (const void *)cfw_wave_vt;
}

/* n display slots (their numbers from scr + off, 4 apart) shown or hidden, each only if it isn't so already; e.g. the
 * menu's item list behind the slice panel (it would be drawn over it), shown again after */
void cfw_slots_show(void *scr, void *disp, u32 off, u32 n, int show)
{
    void **tab = PTR(disp, DISP_TABLE);
    for (u32 o = off; o < off + 4 * n; o += 4) {
        u32 sl = U32(scr, o);
        if (sl < DISP_SLOTS && tab[sl] && (int)(U32(tab[sl], WG_FLAGS) & WG_VISIBLE) != show)
            VFN(disp, show ? DISP_SHOW : DISP_HIDE, void, u32)(disp, sl);
    }
}

void cfw_view_close(void *scr, struct cfw_view *v)
{
    if (cfw_view_alive(v)) {
        void *disp = v->disp;
        if (v->wmode == WMODE_ABOUT)
            ui_furniture(disp, v->slot, 1);
        VFN(disp, DISP_FLUSH, void)(disp); /* never destroy a widget the manager still has queued */
        VFN(disp, DISP_DESTROY, void, u32)(disp, (u32)v->slot);
        if ((v->wmode == WMODE_LFO || v->wmode == WMODE_MENU || v->wmode == WMODE_TCOL || IS_USB(v->wmode)) &&
            PTR(scr, SCR_DISP) == disp) {
            cfw_slots_show(scr, disp, SCR_LIST_SLOT, 1, 1);
            /* stock's Back already drew its frame with the panel in it: one without */
            u32 ls = U32(scr, SCR_LIST_SLOT);
            if (ls < DISP_SLOTS && ((void **)PTR(disp, DISP_TABLE))[ls])
                VFN(disp, DISP_REFRESH, void, u32)(disp, ls);
        }
    }
    v->slot = -1;
    v->widget = 0;
    v->wmode = 0;
    v->mode = 0;
}

/* the LFO panel, when its submenu has been left: the menu screen's update doesn't always run (cfw_mod_tick) */
void cfw_lfo_close_if_left(void *scr)
{
    struct cfw_view *v = &cfw_ram.view;
    void *sub = PTR(scr, SCR_SUBMENU), *b = sub ? PTR(sub, SUBMENU_BUILDER) : 0;
    if (U8(scr, SCR_VISIBLE) && (b == (void *)cfw_menu_build_lfo || b == (void *)cfw_menu_build_matrix))
        return;
    cfw_view_close(scr, v);
}

/* a FreePlay panel: a stock rect widget in that box, drawn by cfw_wave_vt (also menu.c, colors.c, pages.c); 0: none free */
int cfw_view_open(void *disp, struct cfw_view *v, u32 want, int x, int y, int w, int h)
{
    u32 desc[9]; /* {text, value, data, flags, colors, x, y, w, h} */
    cfw_zero(desc, 5 * sizeof desc[0]);
    desc[5] = (u32)x;
    desc[6] = (u32)y;
    desc[7] = (u32)w;
    desc[8] = (u32)h;
    s32 slot = VFN(disp, DISP_CREATE, s32, u32, u32 *)(disp, WIDGET_TYPE_RECT, desc);
    if (slot < 0 || slot >= DISP_SLOTS)
        return 0;
    void *wg = ((void **)PTR(disp, DISP_TABLE))[slot];
    *(const void **)wg = (const void *)cfw_wave_vt;
    v->slot = slot;
    v->widget = wg;
    v->disp = disp;
    v->wmode = (u8)want;
    v->mode = 0;
    return 1;
}

/* a view over a stock screen: between the top bar and the soft keys (FreePlay's page: the whole screen) */
static int view_open(void *disp, struct cfw_view *v, u32 want)
{
    int whole = want == WMODE_ABOUT;
    return cfw_view_open(disp, v, want, PANEL_X, whole ? 0 : PANEL_Y, PANEL_W, whole ? 240 : PANEL_H);
}

void cfw_menu_screen_update(void *scr)
{
    fw_menu_screen_update(scr);
    struct cfw_view *v = cfw_view_state();
    u32 want = 0;
    void *lsub = PTR(scr, SCR_SUBMENU), *b = lsub && U8(scr, SCR_VISIBLE) ? PTR(lsub, SUBMENU_BUILDER) : 0;
    int lmatrix = b == (void *)cfw_menu_build_matrix;
    if (cfw_ext_ok()) { /* ext code: only once it is there */
        if (lmatrix || b == (void *)cfw_menu_build_lfo)
            want = WMODE_LFO;
        else if (b == (void *)cfw_menu_build_tcol)
            want = WMODE_TCOL;
        else if (b == (void *)cfw_menu_build_about) /* Settings > Firmware > Version: FreePlay's page (firmware.c) */
            want = WMODE_ABOUT;
        else if (cfw_usb_page_of(b) >= 0) /* (0: -1) */
            want = WMODE_USB;
        else if (cfw_menu_ours(scr))
            want = WMODE_MENU;
    }
    if (!want) {
        cfw_view_close(scr, v); /* also takes down the Start / End panel while a menu is up */
        return;
    }
    void *disp = PTR(scr, SCR_DISP);
    int created = 0, alive = cfw_view_alive(v);
    if (!alive || v->wmode != want) {
        created = 1;
        if (alive)
            cfw_view_close(scr, v);
        if (!view_open(disp, v, want))
            return;
        if (want == WMODE_LFO) {
            cfw_lfo_enter(lmatrix);
            /* A Map touch can arrive before the first modulation tick. */
            cfw_lfo_opened(fw_app_obj + APP_CTRL);
        }
        if (want == WMODE_TCOL)
            cfw_tcol_enter();
        if (want == WMODE_ABOUT)
            v->cursor = fw_millis; /* the animation's start (bootanim.c) */
        if (want == WMODE_USB)
            cfw_usb_enter(scr, cfw_usb_page_of(b));
        VFN(disp, DISP_SHOW, void, u32)(disp, (u32)v->slot);
        if (want == WMODE_ABOUT)
            ui_furniture(disp, v->slot, 0);
    }
    cfw_slots_show(scr, disp, SCR_LIST_SLOT, 1, 0); /* every pass: the stock code shows its list again on its own */
    if (want == WMODE_LFO) {
        struct mod_ui *mu = cfw_mod_ui();
        if (mu)
            mu->scr = scr;
        return; /* cfw_mod_tick keeps it drawn */
    }
    v->ctx = scr; /* for leaving / its Back (firmware.c, tcol.c, usbaudio.c) */
    if (want == WMODE_MENU) /* stock's update runs on every move: draw what it now has */
        cfw_slots_show(scr, disp, SCR_LIST_SLOT + 4, 4, 0); /* stock's number / model editors */
    if (created || want == WMODE_MENU) /* (the rest redraw themselves: the About page on its tick, firmware.c; tcol.c
                                        * on input; usbaudio.c on its tick) */
        VFN(disp, DISP_REFRESH, void, u32)(disp, (u32)v->slot);
}

void cfw_menu_screen_hide(void *scr)
{
    struct cfw_view *v = cfw_view_state();
    cfw_view_close(scr, v);
    fw_menu_screen_hide(scr);
}

/* ---- stock screens redrawn by browser.c: the file browser (Load Files / Sample Pack, folder lists) and the name
 * keyboard. Stock keeps the screen (its rows / keys, cursor, keys, soft keys); while ours is up, the screen's own list
 * widgets are hidden. Hooks: each screen's vtable +0x0c update and +0x08 hide (browser Play+ 0x6008608c / RT 0x600cee84
 * / K66 0xa9798; keyboard Play+ 0x6007baac / RT 0x600c5f2c / K66 0xa0840). */
static void screen_view(void *scr, u32 want, int ours, u32 off, u32 n)
{
    struct cfw_view *v = cfw_view_state();
    void *disp = PTR(scr, SCR_DISP);
    if (!U8(scr, SCR_VISIBLE) || !ours) {
        if (v->wmode == want) {
            cfw_view_close(scr, v);
            cfw_slots_show(scr, disp, off, n, 1);
        }
        return;
    }
    int alive = cfw_view_alive(v);
    if (!alive || v->wmode != want) {
        if (alive)
            cfw_view_close(scr, v);
        if (!view_open(disp, v, want))
            return;
        VFN(disp, DISP_SHOW, void, u32)(disp, (u32)v->slot);
        if (want == WMODE_KB)
            cfw_lkeys_refresh(disp);
    }
    v->ctx = scr;
    cfw_slots_show(scr, disp, off, n, 0); /* every pass: stock shows them again on its own */
    VFN(disp, DISP_REFRESH, void, u32)(disp, (u32)v->slot);
}

void cfw_browser_screen_update(void *scr)
{
    fw_browser_update(scr);
    screen_view(scr, WMODE_BROWSER, cfw_ext_ok() && cfw_browser_ours(scr), BR_SLOTS, 3);
}

/* the browser screen our list is up on, 0 none */
static char *br_scr(void)
{
    struct cfw_view *v = cfw_view_state();
    return v->wmode == WMODE_BROWSER && cfw_view_alive(v) && cfw_ptr_ok(v->ctx) ? v->ctx : 0;
}

/* stock's memory bar and label (fw_browser_mem: from the browser's refresh and its memory-% update) hidden at once while
 * our list is up: the pack loader refreshes after each folder with no screen update between (hardware 2026-12-07: they
 * stayed up over the rows until the pack was in) */
void cfw_browser_mem(void *scr)
{
    fw_browser_mem(scr);
    if (br_scr() == scr)
        cfw_slots_show(scr, PTR(scr, SCR_DISP), BR_SLOTS + 4, 2, 0);
}

void cfw_kb_screen_update(void *scr)
{
    fw_kb_update(scr);
    screen_view(scr, WMODE_KB, cfw_ext_ok(), KB_SLOTS, 2);
}

static void screen_hide(void *scr, u32 want)
{
    struct cfw_view *v = cfw_view_state();
    if (v->wmode == want)
        cfw_view_close(scr, v);
}

void cfw_kb_screen_hide(void *scr)
{
    screen_hide(scr, WMODE_KB);
    fw_kb_hide(scr);
}

#ifdef PATCH_EDIT
/* Edit patch (patchedit.c): stock's title and 3 x 3 cells hidden, every pass (stock shows a cell again when it changes) */
extern void fw_patch_update(void *scr);
extern void fw_patch_hide(void *scr);
void cfw_patch_screen_update(void *scr)
{
    if (cfw_live() && !U32(scr, PE_SLOT))
        cfw_macro_end(1);
    fw_patch_update(scr);
    screen_view(scr, WMODE_PATCH, cfw_ext_ok(), PE_TITLE, 1);
    if (cfw_view_state()->wmode == WMODE_PATCH)
        for (u32 i = 0; i < 9; i++)
            cfw_slots_show(scr, PTR(scr, SCR_DISP), PE_CELL0 + i / 3 * PE_ROW + i % 3 * PE_CELLSZ, 3, 0);
}
void cfw_patch_screen_hide(void *scr)
{
    screen_hide(scr, WMODE_PATCH);
    fw_patch_hide(scr);
}
#endif

#ifdef USB_SLOTS
/* Settings > Enter USB Storage Mode (canvas 39): quiet and full screen, one short sentence, a green dot while the card
 * is open on the computer; stock's Exit key stays */
extern void fw_usb_update(void *scr);
extern void fw_usb_hide(void *scr);
void cfw_usb_screen_update(void *scr)
{
    fw_usb_update(scr);
    screen_view(scr, WMODE_SYS, cfw_ext_ok(), USB_SLOTS, 2);
}
void cfw_usb_screen_hide(void *scr)
{
    screen_hide(scr, WMODE_SYS);
    fw_usb_hide(scr);
}
#endif

/* the browser's keys (user, 2026-11-23): Back and the bottom left key go up a folder (stock's "/.." row, entered),
 * landing on the folder just left; at the top folder Back leaves as stock does. 1 = ours. */
extern void fw_in_button(void *l, u32 a, u32 b, u32 c);
extern void fw_in_encoder(void *l, u32 a, u32 b, u32 c);
int cfw_browser_input(void *l, u32 id, u32 val)
{
    struct cfw_view *v = cfw_view_state();
    char *scr = br_scr();
    if (!scr)
        return 0;
    if (id == BTN_SHIFT && val <= IN_RELEASE) { /* the top key's label follows Shift (FAVOURITE): redraw, Shift goes on to stock */
        VFN(v->disp, DISP_REFRESH, void, u32)(v->disp, (u32)v->slot);
        return 0;
    }
    if (id == BTN_TOP && (v->shift & 1) && !U8(scr, BR_FOLDERS)) { /* Shift + top key: favourite (browser.c) */
        v->shift |= 2;
        if (val == IN_PRESS)
            cfw_browser_fav(l, scr, FAV_STAR, 0, 0);
        return 1;
    }
    if (id == BTN_PERFORM && val == IN_PRESS && !U8(scr, BR_FOLDERS)) /* Load Wav: the browser reopens in this folder */
        cfw_browser_fav(l, scr, FAV_LOADED, 0, 0);
    if (cfw_browser_fav(l, scr, IN_KEY, id, val)) /* the Favourites row / list (browser.c) */
        return 1;
    if (id != BTN_BACK && id != BTN_BOT)
        return 0;
    const char *const *nm = PTR(scr, BR_NAMES), *path = PTR(scr, BR_PATH);
    u32 n = U32(scr, BR_ROWS);
    int up = cfw_ptr_ok((void *)nm) && n && cfw_ptr_ok((void *)nm[0]) && cfw_str_eq(nm[0], "/..");
    if (!up || U8(scr, BR_FOLDERS)) /* the folder picker (the sub-list): its Back is stock's */
        return id == BTN_BOT; /* the top folder: Back is stock's (it leaves), the bottom key does nothing */
    if (val != IN_PRESS)
        return 1; /* (the release: ours too) */
    char was[40];
    const char *leaf = cfw_ptr_ok((void *)path) ? path : "";
    for (const char *q = leaf; *q; q++)
        if (*q == '/' && q[1])
            leaf = q + 1;
    u32 k = 0;
    for (; leaf[k] && leaf[k] != '/' && k + 1 < sizeof was; k++)
        was[k] = leaf[k];
    was[k] = 0;
    fw_in_encoder(l, 0, (u32)-(s32)U32(scr, BR_CURSOR), 0); /* to "/.." */
    fw_in_button(l, BTN_TOP, IN_PRESS, 0);                          /* enter it: the folder above */
    fw_in_button(l, BTN_TOP, IN_RELEASE, 0);
    nm = PTR(scr, BR_NAMES);
    n = U32(scr, BR_ROWS);
    for (u32 i = 0; cfw_ptr_ok((void *)nm) && i < n && i < 4096; i++) /* the folder we came from */
        if (cfw_ptr_ok((void *)nm[i]) && nm[i][0] == '/' && cfw_str_is(nm[i] + 1, was) &&
            (!nm[i][1 + k] || k + 1 == sizeof was)) { /* the whole name ("Kick", not "Kicks"; a cut one: its start) */
            fw_in_encoder(l, 0, i - U32(scr, BR_CURSOR), 0);
            break;
        }
    return 1;
}

void cfw_browser_tick(void *app)
{
    char *scr = br_scr();
    if (scr)
        cfw_browser_fav((char *)app + APP_LISTENER, scr, FAV_TICK, 0, 0);
}

int cfw_browser_enc(void *l, u32 d)
{
    char *scr = br_scr();
    return scr && cfw_browser_fav(l, scr, IN_ENC, 0, d);
}

void cfw_browser_screen_hide(void *scr)
{
    if (cfw_ext_ok()) /* (browser.c is in the appended block) */
        cfw_browser_fav(0, scr, FAV_CLOSE, 0, 0);
    screen_hide(scr, WMODE_BROWSER);
    fw_browser_hide(scr);
}
