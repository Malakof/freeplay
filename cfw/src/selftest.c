/* The self test (user, 2026-12-04: "a thorough self test for the units, that properly stresses all the features and
 * writes any crashes or hangs"; 2026-12-07: "a lot more human ... push the device to its limits, but the way an average
 * user would, not a machine"). Settings > Self Test, test images only (CFW_TEST / CFW_SELFTEST). The device drives
 * itself through stock's own input handlers, as a person making music would (selftest_blocks.h holds the script):
 *   1. setup: a new, empty project (File > New Project), the largest sample pack that fits;
 *   2. build: a song: every sample track filled (a Fill type each, tapped trigs, a Live Rec take, a break on the
 *      Slicer), samples picked by name, bank 2 tracks with notes; playing from the first track on;
 *   3. perform: every perform block in a seeded order, again until 60 % of RUN_MS, the song playing all the while:
 *      knob sweeps, p-locks, lock trigs, chance pairs, the LFOs, refills, variations, patterns, mute / solo, Perform,
 *      Live Rec, the Slicer, tempo ...; each block leaves the device as it found it (what O_HOME has to put back is
 *      logged as left over);
 *   4. a pause: Save Project while playing, then stopped until the screensaver is up (woken with a select pad);
 *   5. perform again until RUN_MS; 6. close: (a full run) the screensaver again, woken with a knob; Save Project; the
 *      device powers itself off (stock's own call).
 * Any real key stops it (the log says so).
 *
 * What it records on the card (/FreePlay):
 *   selftest.txt  the log, a line appended per block: the time, the block, the share of it played, the song (tracks
 *                 with trigs, trigs, locks, chance trigs, lock trigs, LFO routes), anything left over, the longest
 *                 main-loop gap and the longest with neither a pass nor a display refresh ("frozen") since the last line;
 *                 detail lines (fills, the pack, the screensaver);
 *                 a summary at the end
 *   st_run        exists while a run is going: found at the next boot, the run did not finish (st_result.txt says
 *                 where it stopped; a power-off by hand looks the same)
 *   hang.txt      the main loop and the screen stopped for HANG_MS: caught in the audio interrupt (cfw_stest_audio), the
 *                 stalled code's registers from the interrupt's stack, the action trail; the device resets itself and
 *                 the next boot writes it (debug.c, as crash.txt). The chip's watchdog (RTWDOG) is the backstop when
 *                 the interrupts stop too: a plain reset, st_run still there.
 *   crash.txt     a fault, as always (fault.c / debug.c)
 * Long stock operations (Open / Save Project, a pack load) hold the main loop for up to a minute but refresh the
 * display: a display refresh counts as alive (cfw_stest_alive, chrome.c). */
#include "slice.h"
#include "ui.h"

#ifdef CFW_SELFTEST

extern void cfw_in_pad(void *l, u32 a, u32 b, u32 c);
extern void cfw_in_button(void *l, u32 a, u32 b, u32 c);
extern void cfw_in_knob(void *l, u32 a, u32 b, u32 c);
extern void cfw_in_track(void *l, u32 a, u32 b, u32 c);
extern void cfw_in_encoder(void *l, u32 a, u32 b, u32 c);
extern void fw_menu_close(void *ctx);

#define ST_MAGIC 0x53543232u  /* "ST22" */
#define ST_SEED 0x25459069u   /* fixed: a hardware run replays on the vdev */
#define RUN_MS (20u * 60000u) /* the song's time, build to close: at least 20 minutes (user) */
#define HANG_MS 8000u         /* neither the main loop nor the display for this long: a hang */
#define WD_TICKS 1875u        /* the chip's watchdog: 15 s at LPO 32 kHz / 256 */
#define RUN_FILE "/FreePlay/st_run"
#define RESULT_FILE "/FreePlay/st_result.txt" /* (an old run's: gone as a run starts) */
#define LOG_FILE "/FreePlay/selftest.txt"
#define FA_APPEND 0x32u       /* FA_OPEN_APPEND | FA_WRITE: stock's f_open seeks to the end (FA_SEEKEND, Play+ 0x600be558) */
#define NVISIT 8              /* per-block visit counters (selftest_blocks.h VI_*) */

struct st {
    u32 magic;
    void *app;
    volatile u8 on, wd;
    u8 phase, blk, round, quiet, tidy, row; /* tidy: a block out of time is being put back; row: the block's track row */
    volatile u32 alive_ms, frame_ms;
    u32 t0, perf_t0, run_ms, wait, blk_t0, last_tick, gap_max, frames_gap, steps, seed; /* (run_ms: RUN_MS; a vdev
                                                                                       * test shortens it) */
    u32 sub, k, pend, held;      /* the step's phase; the step; a key / pad to let go (O_TAP / O_PAD); the held pad + 1 */
    u8 order[32];                /* this pass's block order */
    u16 nblk, fails;
    u16 misses, left;            /* C steps that missed their screen; blocks that left something on (put back, logged) */
    u32 c0, c1, c2;              /* a C step's own (0 when it starts) */
    u32 bms, bplay, rms, rplay, pms, pplay; /* time / time playing: the block, the run (from the build), the perform passes */
    u32 saver_ms;                /* the screensaver up, the longest */
    u16 down;                    /* keys held down by O_DOWN (let go on a time-out) */
    u8 ktouch, lcol;             /* the user's Knob Touch (put back at the end); the column pressed last (CL) */
    u8 saver, saver_wait;        /* the user's Screensaver and its wait (put back at the end) */
    u8 var[8];                   /* the block's variables (V0.., set by C steps, read by the steps' a) */
    u8 visit[NVISIT];            /* visits of the blocks that change each time (LFO, chance, fill, patterns ...) */
    u8 lc[64];                   /* each O_LOOP's count (by its step: loops nest) */
};

_Static_assert(__builtin_offsetof(struct st, on) == 8 && __builtin_offsetof(struct st, phase) == 10 &&
                   __builtin_offsetof(struct st, run_ms) == 32 && __builtin_offsetof(struct st, steps) == 56 &&
                   __builtin_offsetof(struct st, nblk) == 112 && __builtin_offsetof(struct st, fails) == 114 &&
                   __builtin_offsetof(struct st, left) == 118 && __builtin_offsetof(struct st, rms) == 140 &&
                   __builtin_offsetof(struct st, saver_ms) == 156,
               "tests/vdev_stest.py reads these");

/* ---- small helpers ------------------------------------------------------------------------------------------- */
static struct st *st_get(int alloc)
{
    return cfw_state_get(&cfw_dbg()->st, sizeof(struct st), ST_MAGIC, alloc);
}

static u32 rnd(struct st *s)
{
    u32 x = s->seed;
    x ^= x << 13, x ^= x >> 17, x ^= x << 5;
    return s->seed = x;
}
static u32 rn(struct st *s, u32 n) { return n ? rnd(s) % n : 0; }

static void write_file(const char *path, const char *text, u32 len, u32 mode)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    if (!cfw_fopen(f, path, mode))
        return;
    fw_file_write(f, text, len);
    fw_file_close(f);
}
static int file_exists(const char *path)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    if (!cfw_fopen(f, path, FA_READ))
        return 0;
    fw_file_close(f);
    return 1;
}

static void *ui_of(struct st *s) { return cfw_ptr_ok(s->app) ? PTR((char *)s->app + APP_LISTENER, LISTENER_UI) : 0; }

/* mm:ss since the start */
static char *put_time(char *p, u32 ms)
{
    u32 t = ms / 1000;
    p = cfw_put_uint(p, t / 60);
    *p++ = ':', *p++ = (char)('0' + t % 60 / 10), *p++ = (char)('0' + t % 10);
    *p = 0;
    return p;
}

/* a log line, appended to the file: the time, the text, the gaps since the last line */
static void log_line(struct st *s, const char *text)
{
    char b[300], *p = put_time(b, fw_millis - s->t0);
    p = cfw_put_str(cfw_put_str(p, "  "), text);
    p = cfw_put_uint(cfw_put_str(p, "  (gap "), s->gap_max);
    p = cfw_put_str(cfw_put_uint(cfw_put_str(p, " ms, frozen "), s->frames_gap), " ms)\n"); /* (neither a pass nor a
                                                                                          * display refresh) */
    write_file(LOG_FILE, b, (u32)(p - b), FA_APPEND);
    s->gap_max = s->frames_gap = 0; /* (after the write: its own card time is no gap of the next block's) */
    s->last_tick = s->frame_ms = fw_millis;
}

static char *put_pct(char *p, u32 a, u32 b) { return cfw_put_str(cfw_put_uint(p, b ? a * 100u / b : 0), "%"); }

/* ---- the watchdogs ------------------------------------------------------------------------------------------- */
/* RTWDOG (WDOG3): stock's start-up leaves it unlocked for updates (CS.UPDATE) and off */
#define WD_CS (*(volatile u32 *)0x400BC000u)
#define WD_CNT (*(volatile u32 *)0x400BC004u)
#define WD_TOVAL (*(volatile u32 *)0x400BC008u)
static void wd_set(int on)
{
    u32 pm; /* (the new settings within the unlock's 255 bus clocks: no interrupt between) */
    __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(pm)::"memory");
    WD_CNT = 0xD928C520u; /* unlock (32-bit command) */
    for (u32 i = 0; i < 1000 && !(WD_CS & (1u << 11)); i++)
        ;
    WD_TOVAL = WD_TICKS;
    /* CMD32EN | PRES /256 | CLK = LPO | EN (on) | UPDATE */
    WD_CS = 1u << 13 | 1u << 12 | 1u << 8 | (on ? 1u << 7 : 0) | 1u << 5;
    __asm__ volatile("msr primask, %0" ::"r"(pm) : "memory");
    for (u32 i = 0; i < 1000 && !(WD_CS & (1u << 10)); i++)
        ;
}
static void wd_feed(void) { WD_CNT = 0xB480A602u; }

/* alive: the main loop's pass or a display refresh (stock's long operations refresh their progress) */
void cfw_stest_alive(void)
{
    struct st *s = st_get(0);
    if (s && s->on) {
        u32 now = fw_millis;
        if (now - s->frame_ms > s->frames_gap)
            s->frames_gap = now - s->frame_ms;
        s->frame_ms = s->alive_ms = now;
        if (s->wd)
            wd_feed();
    }
}

/* audio interrupt, once a block: neither the main loop nor the display for HANG_MS -> a hang record and a reset. The
 * stalled code's registers: the frame the hardware stacked when this interrupt came in (the main loop runs on the
 * main stack): above the handler's saved EXC_RETURN, the first one found going up from here. */
void cfw_stest_audio(void)
{
    struct st *s = st_get(0);
    if (!s || !s->on || !s->alive_ms || fw_millis - s->alive_ms < HANG_MS)
        return;
    struct cfw_dbg *g = cfw_dbg();
    const u32 *sp, *fr = 0;
    __asm__ volatile("mov %0, sp" : "=r"(sp));
    for (u32 i = 0; i < 512 && !fr; i++)
        if ((sp[i] & 0xffffffe3u) == 0xffffffe1u) { /* EXC_RETURN: 0xffffffe1 / e9 / ed / f1 / f9 / fd (bit 1 clear) */
            if (sp[i] & 4u)
                __asm__ volatile("mrs %0, psp" : "=r"(fr));
            else
                fr = sp + i + 1;
        }
    for (u32 i = 0; i < 8; i++)
        g->r[i] = fr ? fr[i] : 0;
    g->cfsr = s->blk, g->hfsr = s->k, g->mmfar = s->alive_ms, g->bfar = s->frame_ms; /* (hang.txt names them) */
    g->ms = fw_millis;
    g->fault = HANG_MAGIC;
    TRAIL(TR_SELFTEST, 253);
    __asm__ volatile("dsb");
    *(volatile u32 *)0xE000ED0Cu = 0x05FA0004u; /* AIRCR: SYSRESETREQ */
    for (;;)
        ;
}

/* ---- input injection (as debug.c's first self test did) -------------------------------------------------------- */
static void inj(struct st *s, void (*fn)(void *, u32, u32, u32), u32 a, u32 b)
{
    s->quiet = 1;
    fn((char *)s->app + APP_LISTENER, a, b, 0);
    s->quiet = 0;
}
static void key(struct st *s, u32 btn, u32 v)
{
    inj(s, cfw_in_button, btn, v);
    if (btn == BTN_SHIFT && v == IN_PRESS)
        inj(s, cfw_in_button, btn, IN_HOLD); /* (Shift + the encoder wants Shift held) */
}
static void tap(struct st *s, u32 btn)
{
    key(s, btn, IN_PRESS);
    key(s, btn, IN_RELEASE);
}
static void pad(struct st *s, u32 led, u32 v) { inj(s, cfw_in_pad, led, v); }
static void ptap(struct st *s, u32 row, u32 col)
{
    pad(s, row * LED_COLS + col, IN_PRESS);
    pad(s, row * LED_COLS + col, IN_RELEASE);
}
static void knob(struct st *s, u32 k, s32 d)
{
    inj(s, cfw_in_track, k, IN_PRESS);
    if (d) /* (0: only touched, its page shown) */
        inj(s, cfw_in_knob, k, (u32)d);
    inj(s, cfw_in_track, k, IN_RELEASE);
}
static void enc(struct st *s, s32 d) { inj(s, cfw_in_encoder, 0, (u32)d); }

static void *menu_scr(struct st *s)
{
    void *ui = ui_of(s), *m = cfw_ptr_ok(ui) ? PTR(ui, UI_MENU_SCREEN) : 0;
    return cfw_ptr_ok(m) && U8(m, SCR_VISIBLE) ? m : 0;
}

static int playing(struct st *s) { return cfw_seq_playing(s->app); }

#include "selftest_blocks.h" /* the blocks (the performer's script) */

/* ---- the run --------------------------------------------------------------------------------------------------- */
enum { PH_IDLE, PH_SETUP, PH_BUILD, PH_PERF1, PH_PAUSE, PH_PERF2, PH_CLOSE, PH_END };
#define PERFORMING(ph) ((ph) == PH_PERF1 || (ph) == PH_PERF2)
static const struct stage {
    const struct block *b;
    u8 n;
} prog[] = {{setup, NSETUP}, {build, NBUILD}, {perform, NPERF}, {pause, NPAUSE}, {perform, NPERF}, {closing, NCLOSE}};

static void shuffle(struct st *s)
{
    for (u32 i = 0; i < NPERF; i++)
        s->order[i] = (u8)i;
    for (u32 i = NPERF; i > 1; i--) {
        u32 j = rn(s, i), t = s->order[i - 1];
        s->order[i - 1] = s->order[j], s->order[j] = (u8)t;
    }
}

static void start(struct st *s)
{
    char b[96], *p = cfw_put_str(b, "FreePlay self test\n");
    p = cfw_put_str(p, cfw_version);
    p = cfw_put_str(cfw_put_uint(cfw_put_str(p, "\nseed "), ST_SEED), "\n\n");
    write_file(LOG_FILE, b, (u32)(p - b), FA_WRITE_NEW);
    write_file(RUN_FILE, "running\n", 8, FA_WRITE_NEW);
    fw_f_unlink(RESULT_FILE);
    cfw_zero((char *)s + __builtin_offsetof(struct st, on), sizeof *s - __builtin_offsetof(struct st, on));
    s->on = 1, s->run_ms = RUN_MS, s->seed = ST_SEED;
    s->ktouch = (u8)cfw_ram.screen.ktouch, cfw_ram.screen.ktouch = 0; /* (a touch shows its page: Knob Touch Normal) */
    s->saver = (u8)cfw_ram.screen.saver, s->saver_wait = (u8)cfw_ram.screen.saver_wait;
    s->t0 = s->alive_ms = s->frame_ms = s->last_tick = fw_millis;
    s->phase = PH_SETUP;
    s->wait = fw_millis + 800; /* the Settings menu closes first */
    wd_set(1);
    s->wd = 1;
    TRAIL(TR_SELFTEST, 255);
    log_line(s, "start");
}

/* the end: stopped by a key (stay on), or finished (the save done by the last block; power off) */
static void finish(struct st *s, int ok)
{
    let_go(s); /* (stopped by a key mid-block: what it held let go, Shift above all) */
    s->wd = 0;
    wd_set(0);
    s->on = 0;
    cfw_ram.screen.ktouch = s->ktouch;
    cfw_ram.screen.saver = s->saver, cfw_ram.screen.saver_wait = s->saver_wait;
    struct song x;
    song(s, &x);
    char b[256], *p = cfw_put_str(b, ok ? "FINISHED OK: " : "stopped by a key: ");
    p = put_pct(cfw_put_str(cfw_put_uint(p, s->nblk), " blocks, played "), s->rplay, s->rms);
    p = cfw_put_str(put_pct(cfw_put_str(p, " (performing "), s->pplay, s->pms), "), ");
    p = put_song(p, &x);
    p = cfw_put_str(cfw_put_uint(cfw_put_str(p, ", screensaver up "), s->saver_ms / 1000), " s, ");
    p = cfw_put_str(cfw_put_uint(p, s->fails), " timed out, ");
    p = cfw_put_str(cfw_put_uint(p, s->left), " left something on, ");
    *cfw_put_str(cfw_put_uint(p, s->misses), " missed a screen") = 0; /* (at most ~230 characters) */
    log_line(s, b);
    fw_f_unlink(RUN_FILE);
    cfw_toast(ok ? "Self test done: powering off" : "Self test stopped");
    s->phase = ok ? PH_END : PH_IDLE;
    s->wait = fw_millis + 3000;
}

static void inv_selftest(void *const *f)
{
    struct st *s = st_get(1);
    if (!s)
        return;
    fw_menu_close(f[0]);
    start(s);
}

void cfw_stest_menu(void *ctx, void *menu) { cfw_add_action(ctx, menu, "Self Test", inv_selftest); }

int cfw_stest_input(u32 kind, u32 id, u32 val)
{
    struct st *s = st_get(0);
    (void)id;
    if (!s || s->quiet || !s->on || s->phase == PH_END)
        return 0;
    if (kind != IN_KEY || val == IN_PRESS) { /* a real input: stop */
        finish(s, 0);
        return 1;
    }
    return 0;
}

/* once after boot (the card is up): the last run did not finish */
void cfw_stest_boot(void *app)
{
    (void)app;
    if (!file_exists(RUN_FILE))
        return;
    struct cfw_dbg *g = cfw_dbg();
    char b[200], *p = cfw_put_str(b, "The last self test did not finish: ");
    p = cfw_put_str(p, g->fault == HANG_MAGIC ? "a hang (hang.txt). " : g->fault == FAULT_MAGIC ? "a crash (crash.txt). "
                                                                                              : "a reset or power-off (the chip's watchdog, or by hand). ");
    p = cfw_put_str(p, "selftest.txt's last line is where it was.\n");
    write_file(RESULT_FILE, b, (u32)(p - b), FA_WRITE_NEW);
    fw_f_unlink(RUN_FILE);
}

/* a stage done: the next one (shuffled); the perform passes go on until their share of run_ms */
static void next_stage(struct st *s, u32 now)
{
    s->blk = 0;
    shuffle(s);
    if (PERFORMING(s->phase) && now - s->perf_t0 < (s->phase == PH_PERF1 ? s->run_ms / 5u * 3u : s->run_ms)) {
        s->round++;
        return;
    }
    if (s->phase == PH_BUILD) /* the song is there: performing from here */
        s->perf_t0 = now, s->round = 1;
    if (++s->phase == PH_PERF2 && now - s->perf_t0 >= s->run_ms) /* (a short vdev run: one pass) */
        s->phase++;
    if (s->phase == PH_END)
        finish(s, 1);
}

void cfw_stest_tick(void *app)
{
    struct st *s = st_get(0);
    if (!s)
        return;
    s->app = app;
    u32 now = fw_millis;
    if (!s->on) {
        if (s->phase == PH_END && now >= s->wait) { /* finished: off (stock's power-off, as the power key held) */
            s->phase = PH_IDLE;
            st_power_off(s);
        }
        return;
    }
    u32 dt = now - s->last_tick, pl = playing(s) ? dt : 0;
    if (dt > s->gap_max)
        s->gap_max = dt;
    s->last_tick = now;
    s->bms += dt, s->bplay += pl;
    if (s->phase >= PH_BUILD)
        s->rms += dt, s->rplay += pl;
    if (PERFORMING(s->phase))
        s->pms += dt, s->pplay += pl;
    cfw_stest_alive();
    if (now < s->wait)
        return;
    const struct stage *sg = &prog[s->phase - 1];
    const struct block *bl = &sg->b[PERFORMING(s->phase) ? s->order[s->blk] : s->blk];
    if (!s->blk_t0) { /* a block starts */
        s->blk_t0 = now;
        s->bms = s->bplay = 0;
        TRAIL(TR_SELFTEST, 32u * s->phase + s->blk); /* (32 .. 223: a phase's blocks, under 32; 253 a hang, 254 the pack, 255 the end) */
    }
    s->steps++;
    u32 w = run_ops(s, s->tidy ? op_tidy : bl->ops);
    if (w && now - s->blk_t0 < (s->tidy ? 30000u : bl->max_s * 1000u)) { /* still going */
        s->wait = now + w;
        return;
    }
    if (w && !s->tidy) { /* its time ran out: what it held let go, then put back as after any block (op_tidy) */
        s->fails++;
        log_line(s, "  (did not complete in time)");
        let_go(s);
        s->tidy = 1, s->k = s->sub = s->c0 = s->c1 = s->c2 = 0, s->blk_t0 = now; /* (c_home starts afresh) */
        s->wait = now + 300;
        return;
    }
    block_line(s, bl->name);
    s->nblk++;
    s->tidy = 0, s->k = s->sub = s->blk_t0 = s->c0 = s->c1 = s->c2 = 0;
    cfw_zero(s->lc, sizeof s->lc);
    s->wait = now + 300;
    if (++s->blk >= sg->n)
        next_stage(s, now);
}
#endif
