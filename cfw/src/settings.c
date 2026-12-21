/* FreePlay's settings: the rows it adds to Menu > Settings and the file they persist in (the backlight they set: hooks.c).
 *
 *   Screen Brightness  10% .. 100% in ten steps (Backstage "Screen brightness setting")
 *   Screen Dim         Off / 30 s / 2 min / 10 min (Backstage "Automatic sleep mode")
 *   Knob Touch         Normal / Turn Only (Backstage "Avoid accidental parameter switches by touching knobs")
 *   Screensaver        Off / Life / Cascade / Pipes (saver.c, chrome.c)
 *   Screensaver After  1 / 2 / 5 / 10 / 30 min without input while stopped
 *   Controls           FreePlay / Stock (pages.c; Stock also keeps the stock display driver: perf.c)
 *   USB Audio          the Play's USB audio device, from the next start-up (usbdev.c, usbk66.c)
 *   Track Colors       a submenu (tcol.c)
 * The option rows are the stock option-row widget (the one "Grid Brightness" uses), so they look and work like the
 * stock settings.
 *
 * Screen Brightness and Screen Dim drive the backlight from the main loop (hooks.c backlight_tick); Screen Dim and the
 * screensaver wait on the same idle clock, held while a pattern plays.
 *
 * Knob Touch: the input listener's slot 3 (+0x0c, FUN_600d9d6c -> FUN_600cf308) is the knob *touch* event (id, state 0
 * touched / 1 released / 2 held): on touch the controller shows that knob's parameter and makes it the current one
 * (CTRL_KNOB). Turn Only drops those events (hooks.c cfw_in_track), so only turning a knob (slot 2, FUN_600cf1ec, which
 * also selects the parameter) changes the page.
 *
 * The choices persist in /Projects/cfwSettings (struct cfg_file, next to the stock globalSettings; older, shorter
 * files are read and widened: cfg_load), read once a power-up and written when a value is picked; a file the card failed
 * to read is not written over (CFG_UNREAD: the Settings menu reads it again). Defaults (no file) =
 * stock: 100 %, no dim, knob touch normal, FreePlay controls and colours, USB Audio's defaults; the screensaver Life
 * after 2 min. */
#include "slice.h"
#include "ui.h"

extern void fw_menu_build_settings(void *ctx, void *menu);
extern void *fw_menu_option_init(void *item, void *menu, const char *label, u32 *val, u32 max,
                                 const char *const *labels, const std_function *on_change);
extern int fw_fn_manager_word(void *dst, const void *src, int op);

#define CFG_MAGIC 0x43464734u    /* "CFG4": + the screensaver (2026-12-05) */
#define CFG_MAGIC_3 0x43464733u  /* "CFG3" (16 bytes): read, the screensaver's defaults */
#define CFG_MAGIC_2 0x43464732u  /* "CFG2" (12 bytes, bri = 0..9 for 10 .. 100 %): read, USB Audio's defaults */
#define CFG_MAGIC_OLD 0x43464731u /* "CFG1" (CFW2-5: bri 0..3 = 100 / 75 / 50 / 25 %) */
#define CFG_PATH "/Projects/cfwSettings"
#define CFG_UNREAD 0x40000000u /* cfw_screen.kt_dropped, next to SAVER_ON (past the knob ids): the file is there, the card
                                * failed to read it */
_Static_assert(NUM_KNOBS <= 16, "kt_dropped: the knob bits below WAKE_PAD, WAKE_IN, CFG_UNREAD");

static const char *const bri_item[BRI_STEPS] = {"10%", "20%", "30%", "40%", "50%", "60%", "70%", "80%", "90%", "100%"};
static const char *const dim_item[4] = {"Off", "30 s", "2 min", "10 min"};
static const char *const saver_item[4] = {"Off", "Life", "Cascade", "Pipes"};
static const char *const wait_item[5] = {"1 min", "2 min", "5 min", "10 min", "30 min"};
#define SAVER_DEFAULT 1 /* Life */
#define WAIT_DEFAULT 1  /* 2 min */

struct cfg_file {
    u32 magic;
    u8 bri, dim, ktouch, flags; /* flags: bit 0 Controls = Stock, bit 1 Track Colors = Stock (older files: 0) */
    u32 tcol; /* Settings > Track Colors (2026-11-22; the 8-byte files before it: the default colours) */
    u8 usb[4]; /* USB Audio: THROUGH, reverb send, delay send, options (CFG3) */
    u8 saver, wait, pad[2]; /* Screensaver, Screensaver After (CFG4) */
};
static const struct cfg_file cfg_default = { /* no file (or one not read): the header's defaults */
    CFG_MAGIC, BRI_STEPS - 1, 0, 0, 0, TCOL_DEFAULT, {100, 0, 0, 1} /* THROUGH 100 %, no sends, Wait For Signal */,
    SAVER_DEFAULT, WAIT_DEFAULT, {0, 0}};

static const char *const kt_item[2] = {"Normal", "Turn Only"};
static const char *const ctl_item[2] = {"FreePlay", "Stock"};

/* ---- settings ----------------------------------------------------------------------------- */
static u32 cfg_load(struct cfw_screen *sc) /* CFG_UNREAD: the card failed (the defaults stand) */
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    struct cfg_file c;
    int n = 0;
    cfw_copy(&c, &cfg_default, sizeof c);
    if (cfw_fopen(f, CFG_PATH, FA_READ)) {
        /* older files are shorter: what they lack keeps its default. CFG1 / CFG2: 8 or 12 bytes (before the track
         * colours: 8), CFG3: 16 */
        c.magic = 0;
        n = fw_file_read(f, &c, sizeof c);
        int old = c.magic == CFG_MAGIC_OLD;
        int ok = c.magic == CFG_MAGIC || c.magic == CFG_MAGIC_3 ? n >= 16 : (old || c.magic == CFG_MAGIC_2) && (n == 8 || n == 12);
        if (old && c.bri < 4) { /* CFW4 file: 100 / 75 / 50 / 25 % */
            static const u8 conv[4] = {9, 7, 4, 1};
            c.bri = conv[c.bri];
        } else if (old) {
            ok = 0;
        }
        if (!ok || c.bri >= BRI_STEPS || c.dim >= 4)
            cfw_copy(&c, &cfg_default, sizeof c);
        fw_file_close(f);
    }
    sc->bri = c.bri;
    sc->dim = c.dim;
    sc->ktouch = c.ktouch < 2 ? c.ktouch : 0;
    sc->controls = c.flags < 4 ? c.flags & 1 : 0;  /* older files: 0 = FreePlay */
    sc->tcol_stock = c.flags < 4 ? (c.flags >> 1) & 1 : 0; /* Track Colors = Stock Polyend: bit 1 */
    sc->tcol = c.tcol;
    for (u32 i = 0; i < 3; i++)
        cfw_ram.usb_set[i] = c.usb[i] <= 100 ? c.usb[i] : cfg_default.usb[i];
    cfw_ram.usb_set[US_OPT] = c.usb[3] & 7; /* Wait / Pause options, bit 2 the Play's USB audio device */
    sc->saver = c.saver < 4 ? c.saver : SAVER_DEFAULT;
    sc->saver_wait = c.wait < 5 ? c.wait : WAIT_DEFAULT;
    return n < 0 ? CFG_UNREAD : 0;
}

static int cfg_save(const struct cfw_screen *sc) /* 0: the card failed */
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    struct cfg_file c;
    c.magic = CFG_MAGIC;
    c.bri = sc->bri;
    c.dim = sc->dim;
    c.ktouch = sc->ktouch;
    c.flags = (u8)(sc->controls | sc->tcol_stock << 1);
    c.tcol = sc->tcol;
    for (u32 i = 0; i < 4; i++)
        c.usb[i] = cfw_ram.usb_set[i];
    c.saver = (u8)sc->saver, c.wait = (u8)sc->saver_wait, c.pad[0] = c.pad[1] = 0;
    if (sc->kt_dropped & CFG_UNREAD) /* (not read yet: nothing saved over the file) */
        return 1;
    if (!cfw_fopen(f, CFG_PATH, FA_WRITE_NEW))
        return 0;
    int ok = fw_file_write(f, &c, sizeof c) == (int)sizeof c;
    return fw_file_close(f) && ok;
}

/* The settings, valid in cfw_ram; the file is read once per boot (cfw_ram starts zeroed: cfw_boot_display) */
struct cfw_screen *cfw_settings(void)
{
    struct cfw_screen *sc = &cfw_ram.screen;
    if (sc->magic != SCREEN_MAGIC) {
        sc->kt_dropped = cfg_load(sc);
        sc->last_input = fw_millis;
        sc->last_step = fw_millis;
        sc->magic = SCREEN_MAGIC;
    }
    return sc;
}

/* ---- menus ------------------------------------------------------------------------------------ */
/* A stock option row: label on the left, labels[*val] on the right; the firmware changes *val
 * (0..max) itself and then runs on_change (capture = ctx). */
static void add_option(void *ctx, void *menu, const char *label, u32 *val, u32 max, const char *const *labels,
                       void (*on_change)(void *const *))
{
    std_function fn = {ctx, 0, fw_fn_manager_word, on_change};
    fw_menu_option_init(fw_operator_new(OPTION_SIZE), menu, label, val, max, labels, &fn);
}

static void changed(void *const *f)
{
    if (!cfg_save(cfw_settings())) /* (the key that changed it set last_input: hooks.c activity) */
        cfw_menu_toast(*f, "Card error: not saved");
}

/* Settings > Controls: FreePlay (0) or Stock (1); Stock keeps the stock display driver (cfw_eve_byte, cfw_spi_byte) */
static void controls_changed(void *const *f)
{
    u32 *v = cfw_pages_controls();
    if (v)
        cfw_settings()->controls = (u8)(*v ? 1 : 0);
    changed(f);
}

#if defined(USB_AUDIO_DEV) || defined(USB_AUDIO_K66)
/* Menu > USB Audio > USB Audio Off / On (the Play): its USB audio device (usbdev.c, usbk66.c), from the next start-up;
 * read before the USB stack starts (the card is mounted by then) */
int cfw_usbdev_wanted(void) { return cfw_settings(), cfw_ram.usb_set[US_OPT] >> 2 & 1; }
static const char *const usbdev_item[2] = {"Off", "On"};
static void usbdev_changed(void *const *f)
{
    cfw_ram.usb_set[US_OPT] = (u8)((cfw_ram.usb_set[US_OPT] & 3) | (*cfw_usbd_menu() & 1) << 2);
    changed(f);
    cfw_menu_toast(*f, "From the next start-up");
}

/* the USB Audio category's first row on the Play (in Settings before: user 2026-12-14, the menus as the Play+'s) */
void cfw_menu_usb_switch(void *ctx, void *menu)
{
    *cfw_usbd_menu() = cfw_ram.usb_set[US_OPT] >> 2 & 1;
    add_option(ctx, menu, "USB Audio", cfw_usbd_menu(), 1, usbdev_item, usbdev_changed);
}
#endif

/* Settings > Track Colors (tcol.c) saves through here */
void cfw_settings_save(void) { cfg_save(cfw_settings()); }

static const struct {
    const char *label;
    const char *const *items;
    u8 max, at; /* the last item; the field in struct cfw_screen */
} opt[5] = {{"Screen Brightness", bri_item, BRI_STEPS - 1, __builtin_offsetof(struct cfw_screen, bri)},
            {"Screen Dim", dim_item, 3, __builtin_offsetof(struct cfw_screen, dim)},
            {"Knob Touch", kt_item, 1, __builtin_offsetof(struct cfw_screen, ktouch)},
            {"Screensaver", saver_item, 3, __builtin_offsetof(struct cfw_screen, saver)},
            {"Screensaver After", wait_item, 4, __builtin_offsetof(struct cfw_screen, saver_wait)}};

void cfw_menu_build_settings(void *ctx, void *menu)
{
    fw_menu_build_settings(ctx, menu);
    struct cfw_screen *sc = cfw_settings();
    if (sc->kt_dropped & CFG_UNREAD) /* the card failed at power-up: the file again, before a row saves over it */
        sc->kt_dropped = (sc->kt_dropped & ~CFG_UNREAD) | cfg_load(sc);
    for (u32 i = 0; i < 5; i++) {
        if (i == 3 && !cfw_ext_ok()) /* (the screensaver and the rest: ext code) */
            return;
        add_option(ctx, menu, opt[i].label, (u32 *)((char *)sc + opt[i].at), opt[i].max, opt[i].items, changed);
    }
    u32 *ctl = cfw_pages_controls();
    if (ctl) {
        *ctl = sc->controls;
        add_option(ctx, menu, "Controls", ctl, 1, ctl_item, controls_changed);
    }
    /* Settings > Track Colors: each track's colour, or Stock Polyend (tcol.c, canvas step 47) */
    cfw_add_submenu(menu, "Track Colours", (void *)cfw_menu_build_tcol); /* (UK spelling: user, 2026-12-07) */
#ifdef CFW_SELFTEST
    cfw_stest_menu(ctx, menu); /* (test images) */
#endif
}

