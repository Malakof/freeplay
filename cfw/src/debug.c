/* Crash reports, part 2 (user, 2026-11-20: "a crash log on the SD card"). The appended code; the trail and the fault
 * handler are in fault.c; the self test is selftest.c.
 *
 *   crash.txt   written at the next boot when the fault handler left a record: the registers, the fault status and
 *               the action trail up to the crash.
 *   debug.txt   Shift + Back held 3 s: the trail, FreePlay's view state and the display manager's queue. For freezes
 *               where the screen stops but the firmware still runs.
 *   hang.txt    the same for a hang the self test caught (selftest.c: Settings > Self Test, test images only).
 *   status.txt  the start-up check, 12 s into each boot: FreePlay's fonts on the display chip (how many copies this
 *               boot) and, on the K66, streaming's room at the sample pool's top; written when one is missing, or over
 *               an earlier report. */
#include "slice.h"
#include "ui.h"

#define DUMP_HOLD_MS 3000

struct dstate {
    u32 magic;
    u8 shift, back, dumped, booted, tried, ticked; /* tried: the crash record's file, this boot; ticked: a tick seen */
    u8 checked;                                    /* the start-up check done, this boot */
    u32 back_ms;
    u32 w_mode, w_scr;        /* what the trail saw last */
#ifdef CFW_SELFTEST
    u8 led_in[PAD_ROWS * LED_COLS][3], led_out[PAD_ROWS * LED_COLS][3]; /* each pad's last colour: stock's / drawn */
    char *led_txt; /* leds.txt's text (made once: dumps are rare) */
#endif
};
#define DS_MAGIC 0x44535431u
#ifdef CFW_SELFTEST
#define HANGS 1 /* hang records: only the self test makes them (selftest.c); a release build's code for them folds away */
#else
#define HANGS 0
#endif

static struct dstate *ds(void)
{
    return cfw_state_get(&cfw_dbg()->state, sizeof(struct dstate), DS_MAGIC, 1);
}

char *cfw_put_hex(char *p, u32 v) /* 8 hex digits, ended: the end */
{
    for (int i = 28; i >= 0; i -= 4)
        *p++ = "0123456789abcdef"[(v >> i) & 15u];
    *p = 0;
    return p;
}
#define hex8 cfw_put_hex

#ifdef CFW_SELFTEST
/* the pad trace (hardware 2026-11-25: whole tracks' trigs turned salmon / amber now and then): hooks.c cfw_led_set
 * hands each pad's colour, the one stock asked for and the one drawn; Shift + Back held writes them to leds.txt with
 * the track-colour settings, the pad mode and the selected tracks */
void cfw_dbg_led(u32 led, const u8 *in, const u8 *out)
{
    struct dstate *s = cfw_dbg()->state;
    if (!s || s->magic != DS_MAGIC || led >= PAD_ROWS * LED_COLS)
        return;
    for (u32 i = 0; i < 3; i++) {
        s->led_in[led][i] = in ? in[i] : 0;
        s->led_out[led][i] = out ? out[i] : 0;
    }
}

static char *hex6(char *p, const u8 *c)
{
    static const char hx[] = "0123456789abcdef";
    for (u32 i = 0; i < 3; i++)
        *p++ = hx[c[i] >> 4], *p++ = hx[c[i] & 15];
    return p;
}

static int write_file(const char *path, const char *text, u32 len);
static void write_leds(struct dstate *s, void *app)
{
    if (!s->led_txt)
        s->led_txt = fw_operator_new(3000);
    char *b = s->led_txt, *p = b;
    if (!b)
        return;
    struct cfw_screen *sc = &cfw_ram.screen;
    void *ctrl = (char *)app + APP_CTRL;
    p = cfw_put_str(p, "FreePlay pad trace (stock>drawn per pad, rows = tracks, columns 1..16 then the side pads)\nscreen magic ");
    p = hex8(p, sc->magic);
    p = cfw_put_str(p, " tcol ");
    p = hex8(p, sc->tcol);
    p = cfw_put_str(p, " stock ");
    p = cfw_put_uint(p, sc->tcol_stock);
    p = cfw_put_str(p, " mode ");
    p = hex8(p, (u32)PTR(ctrl, CTRL_MODE));
    p = cfw_put_str(p, " vt ");
    p = hex8(p, cfw_ptr_ok(PTR(ctrl, CTRL_MODE)) ? U32(PTR(ctrl, CTRL_MODE), 0) : 0);
    p = cfw_put_str(p, " sel ");
    p = hex8(p, U32((char *)ctrl + CTRL_SEL, SEL_TRACKS));
    p = cfw_put_str(p, " wmode ");
    p = cfw_put_uint(p, cfw_ram.view.wmode);
    p = cfw_put_str(p, "\n");
    for (u32 r = 0; r < PAD_ROWS; r++) {
        for (u32 c = 0; c < LED_COLS; c++) {
            u32 k = r * LED_COLS + c;
            p = hex6(p, s->led_in[k]);
            *p++ = '>';
            p = hex6(p, s->led_out[k]);
            *p++ = c + 1 < LED_COLS ? ' ' : '\n';
        }
    }
    write_file("/FreePlay/leds.txt", b, (u32)(p - b));
}
#endif

#ifdef CFW_DEBUG_DUMP /* (the text forms: Play+, RT; the K66 has no room and writes the raw record) */
/* ---- text --------------------------------------------------------------------------------------------------- */
static const char tr_name[][9] = {"?", "boot", "panel", "screen", "key", "knob", "touch", "pad", "encoder", "selftest"};

static char *trail_text(char *p, char *end)
{
    struct cfw_dbg *g = cfw_dbg();
    u32 n = g->n < TRAIL_N ? g->n : TRAIL_N;
    p = cfw_put_str(p, "trail (oldest first; t = ms, low 16 bits):\n");
    for (u32 k = 0; k < n && p + 40 < end; k++) {
        u32 e = g->trail[(g->n - n + k) % TRAIL_N], c = (e >> 8) & 0xffu;
        p = cfw_put_str(p, "  t=");
        p = cfw_put_uint(p, e >> 16);
        p = cfw_put_str(p, "  ");
        p = cfw_put_str(p, c < sizeof tr_name / sizeof tr_name[0] ? tr_name[c] : "?");
        p = cfw_put_str(p, " ");
        p = cfw_put_uint(p, e & 0xffu);
        p = cfw_put_str(p, "\n");
    }
    *p = 0;
    return p;
}

#endif

static int write_file(const char *path, const char *text, u32 len) /* 1 = all of it written */
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    if (!cfw_fopen(f, path, FA_WRITE_NEW))
        return 0;
    int ok = fw_file_write(f, text, len) == (int)len;
    fw_file_close(f);
    return ok;
}

#ifdef CFW_DEBUG_DUMP
/* the crash record, as text */
static int write_crash(int hang)
{
    struct cfw_dbg *g = cfw_dbg();
    char b[1600], *p = b, *end = b + sizeof b;
    static const char *const rn[8] = {"r0", "r1", "r2", "r3", "r12", "lr", "pc", "xpsr"};
    /* (a hang: the stalled code's registers; cfsr / hfsr = the self test's block / step, mmfar / bfar = the main
     * loop's and the display's last ms) */
    p = cfw_put_str(p, hang ? "FreePlay hang report (the self test: main loop and display stopped)\n" : "FreePlay crash report\n");
    p = cfw_put_str(p, cfw_version);
    p = cfw_put_str(p, "\nfault at ms ");
    p = cfw_put_uint(p, g->ms);
    p = cfw_put_str(p, "\n");
    for (u32 i = 0; i < 8; i++) {
        p = cfw_put_str(p, rn[i]);
        p = cfw_put_str(p, " ");
        p = hex8(p, g->r[i]);
        p = cfw_put_str(p, "\n");
    }
    p = hex8(cfw_put_str(p, "cfsr "), g->cfsr);
    p = hex8(cfw_put_str(p, "\nhfsr "), g->hfsr);
    p = hex8(cfw_put_str(p, "\nmmfar "), g->mmfar);
    p = hex8(cfw_put_str(p, "\nbfar "), g->bfar);
    p = cfw_put_str(p, "\n");
    p = trail_text(p, end);
    return write_file(hang ? "/FreePlay/hang.txt" : "/FreePlay/crash.txt", b, (u32)(p - b));
}

#endif

#ifdef CFW_DEBUG_DUMP
/* Shift + Back held: the state of things now (a freeze where the firmware still runs) */
static void write_dump(void *app)
{
    char b[1600], *p = b, *end = b + sizeof b;
    struct cfw_view *v = &cfw_ram.view;
    void *ui = cfw_ptr_ok(app) ? PTR((char *)app + APP_LISTENER, LISTENER_UI) : 0;
    void *mscr = cfw_ptr_ok(ui) ? PTR(ui, UI_MENU_SCREEN) : 0, *disp = cfw_ptr_ok(mscr) ? PTR(mscr, SCR_DISP) : 0;
    p = cfw_put_str(p, "FreePlay debug dump\n");
    p = cfw_put_str(p, cfw_version);
    p = cfw_put_str(p, "\nms ");
    p = cfw_put_uint(p, fw_millis);
    p = cfw_put_str(p, "\npanel wmode ");
    p = cfw_put_uint(p, v->wmode);
    p = cfw_put_str(p, " slot ");
    p = cfw_put_uint(p, (u32)v->slot);
    p = cfw_put_str(p, " alive ");
    p = cfw_put_uint(p, (u32)cfw_view_alive(v));
    if (cfw_ptr_ok(disp)) { /* the display manager's queue: a stuck one stops every frame */
        p = cfw_put_str(p, "\ndisplay queue head ");
        p = cfw_put_uint(p, U32(disp, DISP_QHEAD));
        p = cfw_put_str(p, " tail ");
        p = cfw_put_uint(p, U32(disp, DISP_QTAIL));
    }
    p = cfw_put_str(p, "\nscreen ");
    p = hex8(p, cfw_ptr_ok(ui) ? U32(ui, UI_CUR_SCREEN) : 0);
    const char *t = cfw_page_title(app);
    p = cfw_put_str(p, "\nknob page ");
    p = cfw_put_str(p, t ? t : "-");
    p = cfw_put_str(p, "\n");
    p = trail_text(p, end);
    write_file("/FreePlay/debug.txt", b, (u32)(p - b));
}
#endif

/* ---- the tick (main loop) and the inputs ---------------------------------------------------------------------- */
#if defined CFW_DEBUG_DUMP || defined CFW_SELFTEST /* (the K66: neither, no input wanted) */
int cfw_debug_input(u32 kind, u32 id, u32 val)
{
    struct dstate *s = ds();
    if (!s)
        return 0;
    if (kind == IN_KEY && id == BTN_SHIFT && val <= IN_RELEASE)
        s->shift = val == IN_PRESS;
    if (kind == IN_KEY && id == BTN_BACK && val <= IN_RELEASE) {
        s->back = val == IN_PRESS;
        s->back_ms = fw_millis;
        s->dumped = 0;
    }
#ifdef CFW_SELFTEST
    if (cfw_stest_input(kind, id, val)) /* (its own inputs pass; a real one stops it) */
        return 1;
#endif
    return 0;
}
#endif

/* ---- the start-up check (K66 tester, 2026-12-15: stock fonts and an empty screensaver, and nothing said why) ---- */
#define CHECK_MS 12000 /* past the first screens */
#define STATUS_PATH "/FreePlay/status.txt"

static void start_check(void)
{
    struct cfw_ui *u = ui_state();
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    char b[256], *p = hex8(cfw_put_str(b, "FreePlay start-up check, build "), CFW_BUILD_ID);
    int bad = u->fonts == 2;
    p = cfw_put_str(p, "\nfonts: ");
    if (u->fonts == 1)
        p = cfw_put_str(cfw_put_uint(cfw_put_str(p, "on the display (copies: "), u->font_loads), ")\n");
    else
        p = cfw_put_str(p, !u->fonts ? "not copied yet\n" : "bad data\n");
#ifdef ST_STATE_AT
    if (!cfw_res_take()) /* (taken now if streaming has not run yet: the pool is still as stock made it) */
        p = cfw_res_put(p), bad = 1;
#endif
    if (!bad && cfw_fopen(f, STATUS_PATH, FA_READ)) /* all loaded: an earlier report is brought up to date */
        bad = 1, fw_file_close(f);
    if (bad)
        write_file(STATUS_PATH, b, (u32)(p - b));
}

void cfw_debug_tick(void *app)
{
    struct cfw_dbg *g = cfw_dbg();
    struct dstate *s = ds();
    u32 now = fw_millis;
    if (!s)
        return;
    if (!s->ticked) /* (this state is new each boot: sliceview.c clears its pointer) */
        TRAIL(TR_BOOT, 0);
    s->ticked = 1;
    if (now > CHECK_MS && !s->checked)
        s->checked = 1, start_check();
    if ((g->fault == FAULT_MAGIC || (HANGS && g->fault == HANG_MAGIC)) && now > 4000 && !s->tried) { /* the card is up by now */
        s->tried = 1; /* (once a boot: the record stays until its file is written, a warm reset tries again) */
#ifdef CFW_SELFTEST
        cfw_stest_boot(app); /* (first: it names the record) */
        s->booted = 1;
#endif
        int hang = HANGS && g->fault == HANG_MAGIC;
#ifdef CFW_DEBUG_DUMP
        if (write_crash(hang))
            g->fault = 0, cfw_toast(hang ? "Hang log: /FreePlay/hang.txt" : "Crash log: /FreePlay/crash.txt");
#else
        (void)hang;
        if (write_file("/FreePlay/crash.bin", (const char *)g, sizeof *g)) /* the record as it is (decoded on the Mac) */
            g->fault = 0, cfw_toast("Crash log: /FreePlay/crash.bin");
#endif
    }
    /* the trail: panels and screens as they change */
    struct cfw_view *v = &cfw_ram.view;
    void *ui = cfw_ptr_ok(app) ? PTR((char *)app + APP_LISTENER, LISTENER_UI) : 0;
    u32 w = cfw_view_alive(v) ? v->wmode : 0, sc = cfw_ptr_ok(ui) ? U32(ui, UI_CUR_SCREEN) : 0;
    if (w != s->w_mode)
        TRAIL(TR_WMODE, w);
    if (sc != s->w_scr)
        TRAIL(TR_SCREEN, (sc >> 4) & 0xffu);
    s->w_mode = w;
    s->w_scr = sc;
#ifdef CFW_DEBUG_DUMP
    if (s->shift && s->back && !s->dumped && now - s->back_ms >= DUMP_HOLD_MS) {
        s->dumped = 1;
        write_dump(app);
#ifdef CFW_SELFTEST
        write_leds(s, app);
#endif
        cfw_toast("Debug: /FreePlay/debug.txt");
    }
#endif
#ifdef CFW_SELFTEST
    if (!s->booted && now > 4000) { /* the last self test did not finish (st_run on the card) */
        s->booted = 1;
        cfw_stest_boot(app);
    }
    cfw_stest_tick(app);
#endif
}
