/* Menu > USB Audio (canvas 40; every board: the Play's device is usbdev.c / usbk66.c).
 * The Play+ is a USB audio interface in stock (USB Audio 2.0, always on): 28
 * channels to the computer (master + 13 stereo stems: tracks 1-8, synths 1-3, reverb, delay; 32-bit, 44.1 kHz) and
 * stereo back, which stock puts on the outputs in place of the Play's own sound. FreePlay builds on that (ideas from
 * play-envyu by envyuu, MIT, used with the author's permission; this is FreePlay's own code):
 *
 *   Outputs          what the computer receives, a meter per channel pair, and what comes back
 *   Audio In         the computer's audio mixed with the Play (THROUGH) and sent to the reverb / delay
 *                    top key THRU, bottom key SEND (again: the other send), encoder = the value (Shift: x10)
 *   Sample from USB  the computer's audio to /Samples/USB Takes/Take NN.wav, then into the pool folder USB Takes
 *                    top key / click ARM (again: Stop and keep), bottom key Wait For Signal, Shift + bottom key
 *                    Pause On Silence; while armed: Back = Cancel, Perform = Stop
 *
 * The audio half runs in the audio interrupt: hooks.c hooks the render callback (FUN_600ad378: before the render
 * and in place of stock's host-audio copy) and the mixer's FX call (0x6010f7b4); they call in here once the ext block
 * is checked (mod_live). Settings: cfw_ram.usb_set (THROUGH, reverb send, delay send, options), saved in cfwSettings. */
#include "slice.h"
#include "dlw.h"
#include "ui.h"

#define USB_CORE 1
#define USB_UI 1

extern void fw_usb_in_mix(s16 *l, s16 *r, u32 n); /* stock: the computer's block over l / r (when it streams) */
extern void *volatile fw_audio_obj;              /* the render object (0 until the engine runs) */
#ifndef fw_usb_stems
extern const s16 fw_usb_stems[];                 /* the render's 128 x 28 channels (s16, interleaved) */
#endif
extern const char fw_fx_reverb_entry[];          /* the reverb node's FX entry (its vt[0]) */
extern void fw_menu_back(void *scr);
extern int fw_f_unlink(const char *path);
extern int fw_pool_add_folder(void *pool, const char *name);
extern int fw_pool_find_folder(void *pool, const char *name);
extern int fw_import_files(void *proj, const char *dir, char *const *names, int count, int folder);

#define UA_MAGIC 0x55534231u /* "USB1" */
#ifndef USB_OUT_CH
#define USB_OUT_CH USB_CH        /* the channels the computer gets (the K66: 2, the output; full speed, usbk66.c) */
#endif
#ifndef USB_STEM
#define USB_STEM(i, c) fw_usb_stems[(i) * USB_OUT_CH + (c)] /* frame i, channel c of what the computer gets */
#endif
#define DIR "/Samples/USB Takes"
#define FOLDER "USB Takes"
#define THRESH 64             /* -54 dBFS: "a signal" */
_Static_assert(!(THRESH & (THRESH - 1)), "cfw_usb_mix tests pl | pr against THRESH");
#define SILENT_BLOCKS 345     /* 1 s of blocks under THRESH: Pause On Silence */
#define COLS 276              /* the take's waveform columns (the box less its margins) */
#define OPT_WAIT 1
#define OPT_PAUSE 2
#define FA_NEW (FA_WRITE | 0x04) /* FatFs FA_CREATE_NEW: fails when the file is there (stock's File passes the mode on) */
#define USB_RING_N 65536u /* Sample from USB: the ring's frames (256 KB, 1.5 s of card stalls) */
enum { R_OFF, R_ARMED, R_ON, R_PAUSED };
enum { PG_OUT, PG_IN, PG_REC };

struct usb_au {
    u32 magic;
    s16 hl[AUDIO_BLOCK], hr[AUDIO_BLOCK], fx[AUDIO_BLOCK]; /* the computer's block (this callback); an FX node's input with the send */
    u32 *ring;               /* the take on its way to the card: L | R << 16, ring_n frames (a power of 2) */
    u32 ring_n;
    volatile u32 head, tail; /* the interrupt moves head, the main loop tail */
    volatile u32 gaps;       /* blocks lost to a full ring */
    u32 silent;              /* blocks under THRESH (Pause On Silence) */
    volatile u16 pk[16];     /* peaks since the main loop read them: the pairs, then the computer's L / R (sized for the
                              * Play+'s 14 on every board: the tests' offsets) */
    volatile u8 rec, fetched, meters, rev_first;
    u8 fx_n, page, sel, file_open;
    u16 lv[16];              /* the meters as shown (falling) */
    u32 frames;              /* frames in the take */
    u32 fpc, acc_n;          /* waveform: frames per column, frames in the column being built */
    s32 lo, hi;
    u32 cols;
    s8 mm[2 * COLS];
    u32 drawn, tick_ms;
    void *scr, *sub;         /* the menu screen (Back, the project, the toast); the submenu item shown on entry */
    char path[48], name[12];
    u8 file[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    u8 dirty; /* the settings changed on a page: saved when it closes, however it is left (last: tests read the rest) */
};

#if defined USB_STATE && defined MFX_STATE
_Static_assert(sizeof(struct usb_au) <= MFX_STATE - USB_STATE, "usbaudio.c's state runs into midifx.c's");
#endif

static struct usb_au *ua(void)
{
    struct usb_au *u = cfw_ram.usb;
    return u && u->magic == UA_MAGIC ? u : 0;
}
#ifdef PATCH_STEP
int cfw_usb_take(void) /* (patchsw.c leaves the pool's end alone meanwhile) */
{
    struct usb_au *u = ua();
    return u && u->file_open;
}
#endif

#if USB_CORE
static inline s32 sat16(s32 x) { return __builtin_arm_ssat(x, 16); }
static inline u32 absv(s32 x) { return (u32)(x < 0 ? -x : x); }
#endif

#define USB_FIN static
#define USB_FRAME static

#if USB_CORE
/* ---- the audio interrupt -------------------------------------------------------------------------------------- */

/* before the render: the computer's block, so the sends can use it while the mixer runs */
void cfw_usb_fetch(void)
{
    struct usb_au *u = ua();
    if (!u || !fw_audio_obj)
        return;
    for (u32 i = 0; i < AUDIO_BLOCK; i++)
        u->hl[i] = u->hr[i] = 0; /* stock writes only while the computer streams */
    fw_usb_in_mix(u->hl, u->hr, AUDIO_BLOCK);
    u->fx_n = 0;
    u->fetched = 1;
}

/* the mixer's FX node about to run on its send block: the computer's audio added at its send level */
const s16 *cfw_usb_fx_in(void *node, const s16 *in)
{
    struct usb_au *u = ua();
    if (!u || !u->fetched)
        return in;
    int rev = *(const u32 *)*(void **)node == (u32)fw_fx_reverb_entry;
    if (u->fx_n++ == 0)
        u->rev_first = (u8)rev; /* which of the two stems (25-26, 27-28) is the reverb */
    u32 g = cfw_ram.usb_set[rev ? US_REVERB : US_DELAY] * 656u >> 9; /* % -> /256, halved: (L + R) / 2 */
    if (!g)
        return in;
    for (u32 i = 0; i < AUDIO_BLOCK; i++)
        u->fx[i] = (s16)sat16(in[i] + (((s32)u->hl[i] + u->hr[i]) * (s32)g >> 8));
    return u->fx;
}

static void push(struct usb_au *u)
{
    u32 h = u->head;
    if (u->ring_n - (h - u->tail) < AUDIO_BLOCK) {
        u->gaps++;
        return;
    }
    for (u32 i = 0; i < AUDIO_BLOCK; i++)
        u->ring[(h + i) & (u->ring_n - 1)] = (u16)u->hl[i] | (u32)(u16)u->hr[i] << 16;
    __asm__ volatile("dmb" ::: "memory"); /* the frames, then head */
    u->head = h + AUDIO_BLOCK;
}

/* after the render, in place of stock's copy (which replaced the Play's sound): mixed at THROUGH; 0 = not ours */
int cfw_usb_mix(s16 *l, s16 *r, u32 n)
{
    struct usb_au *u = ua();
    if (!u || !u->fetched || n != AUDIO_BLOCK)
        return 0;
    u->fetched = 0;
    if (u->meters) /* the Outputs page is up: the pairs the computer gets (USB_OUT_CH; before the mix: the K66
                    * meters l / r themselves) */
        for (u32 c = 0; c < USB_OUT_CH; c++) {
            u32 m = 0;
            /* The Outputs page scans every frame of every channel in the audio interrupt. */
#pragma clang loop unroll_count(4)
            for (u32 i = 0; i < AUDIO_BLOCK; i++)
                m |= absv(USB_STEM(i, c));
            if (m > u->pk[c >> 1])
                u->pk[c >> 1] = (u16)m;
        }
    s32 g = (s32)(cfw_ram.usb_set[US_THRU] * 656u >> 8); /* 0..100 % -> 0..256 */
    u32 pl = 0, pr = 0;
    for (u32 i = 0; i < AUDIO_BLOCK; i++) {
        s32 a = u->hl[i], b = u->hr[i];
        pl |= absv(a), pr |= absv(b); /* (an OR: a peak to within a factor of 2, enough for meters and gates) */
        l[i] = (s16)sat16(l[i] + (a * g >> 8));
        r[i] = (s16)sat16(r[i] + (b * g >> 8));
    }
    if (pl > u->pk[USB_PAIRS])
        u->pk[USB_PAIRS] = (u16)pl;
    if (pr > u->pk[USB_PAIRS + 1])
        u->pk[USB_PAIRS + 1] = (u16)pr;
    u8 st = u->rec;
    if (st != R_OFF) {
        u32 opt = cfw_ram.usb_set[US_OPT]; /* (THRESH a power of 2: pl | pr reaches it when either does) */
        if ((pl | pr) >= THRESH || !(opt & (st == R_ARMED ? OPT_WAIT : OPT_PAUSE))) /* (an option off during the take: on) */
            st = R_ON, u->silent = 0;
        else if (st != R_ARMED && ++u->silent >= SILENT_BLOCKS)
            st = R_PAUSED;
        u->rec = st;
        if (st == R_ON)
            push(u);
    }
    return 1;
}

#endif
/* ---- the take ------------------------------------------------------------------------------------------------- */

static void wav_header(u32 *h, u32 frames)
{
    u32 bytes = frames * 4;
    static const u32 tpl[11] = {WAV_RIFF, 0, WAV_WAVE, WAV_FMT, 16, 1u | 2u << 16, 44100, 44100 * 4,
                                4u | 16u << 16, WAV_DATA, 0}; /* PCM stereo 16 bit */
    for (u32 i = 0; i < 11; i++)
        h[i] = tpl[i];
    h[1] = 36 + bytes;
    h[10] = bytes;
}

#if USB_CORE
/* the waveform: min / max of (L + R) / 2 per column; full: two columns into one, twice the time each */
static void wave_add(struct usb_au *u, const u32 *p, u32 k)
{
    for (u32 j = 0; j < k; j++) {
        s32 m = ((s32)(s16)p[j] + (s16)(p[j] >> 16)) >> 1;
        if (m < u->lo)
            u->lo = m;
        if (m > u->hi)
            u->hi = m;
        if (++u->acc_n < u->fpc)
            continue;
        if (u->cols == COLS) {
            for (u32 c = 0; c < COLS / 2; c++) {
                s8 a = u->mm[4 * c], b = u->mm[4 * c + 2], x = u->mm[4 * c + 1], y = u->mm[4 * c + 3];
                u->mm[2 * c] = a < b ? a : b;
                u->mm[2 * c + 1] = x > y ? x : y;
            }
            u->cols = COLS / 2;
            u->fpc *= 2;
        }
        u->mm[2 * u->cols] = (s8)(u->lo >> 8);
        u->mm[2 * u->cols + 1] = (s8)(u->hi >> 8);
        u->cols++;
        u->acc_n = 0, u->lo = 32767, u->hi = -32768;
    }
}

/* main loop: what the interrupt queued, to the card, straight from the ring (its cache lines cleaned first: the card's
 * DMA reads memory). Sector-aligned pieces (the 44-byte header: the first 117 frames, then 128-frame multiples), so
 * the card gets whole-sector multi-block writes; at most DRAIN_MAX frames a pass (all: Stop), the ring rides out the
 * rest. (Hardware 2026-12-04: 1 KB writes off the sector grid were slower than the take on the Play+'s card, 240 KB/s
 * at best for 176 needed: the main loop never left drain, keys froze, the screen jittered.) */
#define DRAIN_MAX 4096u /* 16 KB: ~70 ms on the slowest card measured */
static void drain(struct usb_au *u, int all)
{
    if (u->file_open != 1)
        return; /* (2: a write failed, the take ends there) */
    u32 h = u->head, t = u->tail, left = all ? ~0u : DRAIN_MAX;
    while (t != h && left) {
        u32 i = t & (u->ring_n - 1), k = h - t, pos = (44u + u->frames * 4u) & 511u;
        if (k > u->ring_n - i)
            k = u->ring_n - i; /* (at the ring's end a short piece; the next one aligns again) */
        if (pos && k > (512u - pos) / 4u)
            k = (512u - pos) / 4u;
        if (k > left)
            k = left;
        if (!pos && !all && k >= 128u)
            k &= ~127u;
        else if (!pos && !all && k < u->ring_n - i)
            break; /* less than a sector: the next pass */
        const u32 *p = u->ring + i;
#ifndef CFW_NO_DCACHE
        for (u32 a = (u32)p & ~31u; a < (u32)(p + k); a += 32)
            *(volatile u32 *)0xE000EF68u = a; /* SCB DCCMVAC */
        __asm__ volatile("dsb" ::: "memory");
#endif
        wave_add(u, p, k);
        if (fw_file_write(u->file, p, k * 4) != (int)(k * 4)) {
            u->rec = R_OFF;
            u->file_open = 2; /* card full / write error: the page says so, Stop keeps what is there */
            break;
        }
        u->frames += k;
        t += k;
        left -= k;
        u->tail = t;
    }
}

#endif
static void *menu_ctx(struct usb_au *u) { return u->scr ? PTR(u->scr, SCR_CTX) : 0; }

static void *proj_of(struct usb_au *u) /* the project, 0 if none */
{
    void *ctx = menu_ctx(u), *p = ctx ? PTR(ctx, MENU_CTX_PROJ) : 0;
    return cfw_ptr_ok(p) ? p : 0;
}

static void say(struct usb_au *u, const char *msg)
{
    void *ctx = menu_ctx(u);
    if (ctx)
        cfw_menu_toast(ctx, msg);
}

#if USB_UI
/* Sample from USB's ring: the sample pool's free tail, while a take is armed (nothing loads into the pool then; the
 * take is imported after the ring is done). 0 = the pool has no room for it */
static u32 *take_ring(void *proj)
{
    void *pool = proj ? PTR(proj, PROJ_POOL) : 0;
    if (!cfw_ptr_ok(pool))
        return 0;
    u32 end = (U32(pool, POOL_DATA) + U32(pool, POOL_CAP) * 2) & ~3u, ring = end - USB_RING_N * 4;
    return U32(pool, POOL_USED) <= ring && ring < end ? (u32 *)ring : 0;
}

static const char *arm(struct usb_au *u)
{
#ifdef PATCH_STEP
    cfw_psw_room();
#endif
    if (!(u->ring = take_ring(proj_of(u)))) /* the sample pool's free tail */
        return "Sample pool full";
    u->ring_n = USB_RING_N;
    fw_f_mkdir("/Samples");
    fw_f_mkdir(DIR);
    for (u32 k = 1;; k++) { /* the first free Take NN, made only where none is (never one overwritten) */
        if (k == 100)
            return "No free take name";
        char *q = cfw_put_str(u->name, "Take ");
        *q++ = (char)('0' + k / 10), *q++ = (char)('0' + k % 10);
        *cfw_put_str(q, ".wav") = 0;
        *cfw_put_str(cfw_put_str(cfw_put_str(u->path, DIR), "/"), u->name) = 0;
        if (cfw_fopen(u->file, u->path, FA_NEW))
            break;
        if (!cfw_fopen(u->file, u->path, FA_READ))
            return "Card write failed"; /* not there, yet not made: the card */
        fw_file_close(u->file);
    }
    u32 h[11];
    wav_header(h, 0);
    if (fw_file_write(u->file, h, sizeof h) != (int)sizeof h) {
        fw_file_close(u->file);
        fw_f_unlink(u->path);
        return "Card write failed";
    }
    u->frames = u->cols = u->acc_n = 0;
    u->fpc = 441; /* 10 ms a column to start with */
    u->lo = 32767, u->hi = -32768;
    u->gaps = u->silent = 0;
    u->tail = u->head;
    u->file_open = 1;
    u->rec = cfw_ram.usb_set[US_OPT] & OPT_WAIT ? R_ARMED : R_ON;
    return 0;
}

#endif
#if USB_CORE
/* Stop (keep) or Cancel: the header, then the take into the pool */
USB_FIN void finish(struct usb_au *u, int keep)
{
    u->rec = R_OFF;
    if (!u->file_open)
        return;
    __asm__ volatile("dmb" ::: "memory");
    drain(u, 1);
    u32 cut = u->file_open == 2, ok = 0; /* cut: a card write failed, the take ends there */
    fw_file_close(u->file);
    u->file_open = 0;
    if (!keep || !u->frames) {
        fw_f_unlink(u->path);
        say(u, !keep ? "Take discarded" : cut ? "Card write failed" : "Nothing recorded");
        return;
    }
    u32 h[11];
    wav_header(h, u->frames);
    if (cfw_fopen(u->file, u->path, FA_WRITE)) {
        ok = fw_file_write(u->file, h, sizeof h) == (int)sizeof h;
        ok &= (u32)fw_file_close(u->file); /* (the sector reaches the card here) */
    }
    void *proj = proj_of(u), *pool = proj ? PTR(proj, PROJ_POOL) : 0;
    const char *msg = ok ? "No project" : "Card write failed"; /* (no header: the take stays on the card, not imported) */
    if (ok && pool) {
        fw_pool_add_folder(pool, FOLDER); /* 2 = there already */
        int folder = fw_pool_find_folder(pool, FOLDER);
        msg = "No free sample folder";
        if (folder >= 0) {
            char *names[1] = {u->name};
            int r = fw_import_files(proj, DIR, names, 1, folder);
            msg = r == 0 ? (cut ? "Card error: take cut short" : u->gaps ? "Saved, with gaps (card slow)" : "Saved to USB Takes")
                         : r == 1 ? "Not enough sample memory" : "Limit of 255 samples";
        }
    }
    say(u, msg);
}

/* ---- the pages ------------------------------------------------------------------------------------------------ */

void cfw_menu_build_usb_out(void *ctx, void *menu) { (void)ctx, (void)menu; } /* no rows: the panel is the page */
void cfw_menu_build_usb_in(void *ctx, void *menu)
{
    (void)ctx, (void)menu;
    __asm__ volatile("nop"); /* three different functions, whatever the compiler would like to merge */
}
void cfw_menu_build_usb_rec(void *ctx, void *menu)
{
    (void)ctx, (void)menu;
    __asm__ volatile("nop\n nop");
}

static void (*const page_fn[3])(void *, void *) = {cfw_menu_build_usb_out, cfw_menu_build_usb_in,
                                                    cfw_menu_build_usb_rec}; /* PG_OUT, PG_IN, PG_REC */

void cfw_menu_build_usb(void *ctx, void *menu)
{
    static const char *const lab[3] = {"Outputs", "Audio In", "Sample from USB"};
    (void)ctx;
#if defined(USB_AUDIO_DEV) || defined(USB_AUDIO_K66)
    cfw_menu_usb_switch(ctx, menu); /* (the Play: its device Off / On first; the pages while it runs) */
    if (!cfw_usbd_on())
        return;
#endif
    for (u32 k = 0; k < 3; k++)
        cfw_add_submenu(menu, lab[k], (void *)page_fn[k]);
}

/* the page a menu builder stands for, -1 none */
int cfw_usb_page_of(void *builder)
{
    for (int k = 0; k < 3; k++)
        if (builder == (void *)page_fn[k])
            return k;
    return -1;
}

#endif
#if USB_UI
static void key_labels(struct usb_au *u)
{
    int busy = u->page == PG_REC && u->file_open;
    ui_state()->chrome.key_label[0] = busy ? "Cancel" : 0;
    ui_state()->chrome.key_label[2] = busy ? "Stop" : 0;
}

void cfw_usb_enter(void *scr, int page)
{
    struct usb_au *u = ua();
    if (!u)
        return;
    u->scr = scr;
    u->sub = PTR(scr, SCR_SUBMENU); /* compared, never followed later: stock frees items on its own schedule */
    u->page = (u8)page;
    u->sel = 0;
    u->drawn = 0;
    for (u32 i = 0; i < USB_PAIRS + 2; i++)
        u->lv[i] = 0, u->pk[i] = 0;
    u->meters = page == PG_OUT;
    key_labels(u);
}

#endif
static int live(void)
{
    struct cfw_view *v = &cfw_ram.view;
    return v->wmode == WMODE_USB && cfw_view_alive(v) && ua();
}

#if USB_UI
int cfw_usb_input(u32 kind, u32 id, u32 val)
{
    if (!live())
        return 0;
    struct usb_au *u = ua();
    struct cfw_view *v = &cfw_ram.view;
    u8 *set = cfw_ram.usb_set;
    if (kind == IN_ENC) {
        if (u->page != PG_IN)
            return 1;
        s32 d = (s32)val * (v->shift & 1 ? 10 : 1), x = set[u->sel] + d;
        set[u->sel] = (u8)(x < 0 ? 0 : x > 100 ? 100 : x);
        u->dirty = 1;
        return 1;
    }
    if (kind != IN_KEY)
        return 0; /* pads, knobs: stock's */
    if (id != BTN_TOP && id != BTN_BOT && id != BTN_CLICK && id != BTN_BACK && !(id == BTN_PERFORM && u->file_open))
        return 0;
    if (val != IN_PRESS)
        return 1;
    if (u->page == PG_REC && u->file_open && (id == BTN_BACK || id == BTN_PERFORM || id == BTN_TOP || id == BTN_CLICK)) {
        finish(u, id != BTN_BACK);
    } else if (u->page == PG_REC && (id == BTN_TOP || id == BTN_CLICK)) {
        const char *e = arm(u);
        if (e)
            say(u, e);
    } else if (u->page == PG_REC && id == BTN_BOT) {
        set[US_OPT] ^= v->shift & 1 ? OPT_PAUSE : OPT_WAIT;
        u->dirty = 1;
    } else if (u->page == PG_IN && id == BTN_TOP) {
        u->sel = 0;
    } else if (u->page == PG_IN && id == BTN_BOT) {
        u->sel = u->sel == 1 ? 2 : 1;
    } else if (id == BTN_BACK || id == BTN_CLICK) { /* the submenu has no rows: leaving is done here */
        if (id == BTN_CLICK && u->page != PG_IN)
            return 1;
        u->meters = 0;
        if (u->scr)
            fw_menu_back(u->scr); /* (the settings are saved as the page closes: cfw_usb_tick) */
        return 1;
    } else {
        return 1;
    }
    key_labels(u); /* (the picture follows: cfw_usb_frame's hash has the page's state) */
    return 1;
}

#define X0 (UI_LKEY_W + 6)
#define X1 312

/* a peak 0..32768 -> 0..max on a square-root curve (quiet sounds stay visible) */
static u32 lvl(u32 v, u32 max)
{
    u32 x = (v > 32767 ? 32767 : v) << 17, r = 0, b = 1u << 30;
    while (b > x)
        b >>= 2;
    for (; b; b >>= 2)
        if (x >= r + b)
            x -= r + b, r = (r >> 1) + b;
        else
            r >>= 1;
    return (r + 2) * max >> 16; /* (r tops at 65534: + 2, so full scale lights the top) */
}

/* Output meters use pixels. The two rounded input bars have a minimum
 * visible fill of four pixels. Keep the two rounding steps of ui_bar. */
static u32 meter_width(u32 k)
{
    if (k >= USB_PAIRS)
        return (k == USB_PAIRS ? 140 - X0 : X1 - 170) - 12;
    return k < (USB_PAIRS + 1) / 2 ? 140 - X0 : X1 - 170;
}

static u32 meter_fill(u32 k, u32 v)
{
    u32 px = lvl(v, 1000) * meter_width(k) / 1000;
    return k >= USB_PAIRS && px && px < 4 ? 4 : px;
}

/* main loop, the page up: the meters falling, a redraw when the picture changes */
USB_FRAME void cfw_usb_frame(void *au)
{
    struct usb_au *u = au;
    struct cfw_view *v = &cfw_ram.view;
    u32 now = fw_millis, dt = now - u->tick_ms;
    if (dt < 30)
        return;
    u->tick_ms = now;
    u32 fall = dt * 40, h = FNV_BASIS ^ u->rec; /* 16 bits in ~1.6 s */
    for (u32 i = 0; i < USB_PAIRS + 2; i++) {
        u32 p = u->pk[i], l = u->lv[i];
        u->pk[i] = 0;
        l = l > fall ? l - fall : 0;
        u->lv[i] = (u16)(l = p > l ? p : l);
        /* Compare what the page draws. A quiet return can already light
         * five segments before the raw level reaches 1024. */
        if (i >= USB_PAIRS || (u->page == PG_OUT && i < USB_OUT_CH / 2)) {
            u8 shown = l ? (u8)(u->page == PG_OUT ? meter_fill(i, l) : lvl(l, 30)) : 0;
            h = ui_fnv(h, &shown, 1);
        }
    }
    u32 x[5] = {u->page, u->sel, cfw_ram.usb_set[US_THRU] | cfw_ram.usb_set[US_REVERB] << 8 | cfw_ram.usb_set[US_DELAY] << 16 |
                (u32)cfw_ram.usb_set[US_OPT] << 24, u->frames / 4410, u->cols | (u32)u->file_open << 16};
    if (USB_OUT_CH > 2 && u->page == PG_OUT)
        x[4] |= (u32)u->rev_first << 24;
    h = ui_fnv(h, x, sizeof x) | 1;
    if (h != u->drawn) {
        u->drawn = h;
        ui_anim(v->disp, (u32)v->slot);
    }
}

#endif
#if USB_CORE
/* main loop: the take to the card; the page's frames while it is up */
void cfw_usb_tick(void)
{
    struct usb_au *u = cfw_ram.usb;
    if (!u) {
#ifdef USB_STATE
        u = (struct usb_au *)USB_STATE; /* (the K66: its own RAM, target.h) */
#else
        u = cfw_state_new(sizeof *u); /* (the pool arena, hooks.c) */
#endif
        cfw_zero(u, sizeof *u);
        cfw_ram.usb = u;
        __asm__ volatile("dmb" ::: "memory");
        u->magic = UA_MAGIC; /* last: the interrupt uses it from here on */
        return;
    }
    if (u->magic != UA_MAGIC)
        return;
    drain(u, 0);
    struct cfw_view *v = &cfw_ram.view;
    if (!live()) { /* closed (Back, another screen): the take kept, stock's key labels back */
        if (u->scr) {
            if (u->file_open)
                finish(u, 1);
            if (u->dirty)
                u->dirty = 0, cfw_settings_save();
            ui_state()->chrome.key_label[0] = ui_state()->chrome.key_label[2] = 0;
            u->scr = 0;
        }
        u->meters = 0;
        return;
    }
    if (!u->scr || !U8(u->scr, SCR_VISIBLE) || PTR(u->scr, SCR_SUBMENU) != u->sub) {
        if (u->scr)
            cfw_view_close(u->scr, v); /* the next pass (not live) keeps the take and the labels */
        return;
    }
    cfw_usb_frame(u);
}

#endif
#if USB_UI
/* ---- drawing -------------------------------------------------------------------------------------------------- */

static void seg_meter(int x, int y, int w, int h, u32 v)
{
    u32 on = lvl(v, 30);
    int pitch = w / 30;
    for (u32 i = 0; i < 30; i++) {
        u32 c = i >= 27 ? UI_RED : i >= 24 ? UI_MTR_LOUD : i >= 19 ? UI_MTR_HOT : UI_MTR_OK;
        ui_rect(i < on ? c : ui_shade(c, 200), x + (int)i * pitch, y, x + (int)i * pitch + pitch - 2, y + h, 1);
    }
}

static void head(int y, const char *s) { ui_text(X0, y, UI_S, UI_DIM, 0, s); }

/* the computer's L / R: segment meters across the page, rows dy apart, the letters dt above their meters */
static void lr_meters(const struct usb_au *u, int y, int dy, int dt, int h)
{
    for (u32 k = 0; k < 2; k++) {
        ui_text(X0, y - dt + dy * (int)k, UI_S, UI_DIM, 0, k ? "R" : "L");
        seg_meter(X0 + 12, y + dy * (int)k, X1 - X0 - 12, h, u->lv[USB_PAIRS + k]);
    }
}

static void draw_out(struct usb_au *u)
{
    static const char *const nm[USB_PAIRS] = {"Master", "Track 1", "Track 2", "Track 3", "Track 4", "Track 5", "Track 6",
                                              "Track 7", "Track 8",
#if USB_SYNTHS
                                              "Synth 1", "Synth 2", "Synth 3",
#endif
                                              "Reverb", "Delay"};
    u32 rev_first = u->rev_first;
    head(28, "TO THE COMPUTER");
    ui_text(X1, 28, UI_S, UI_DIM, OPT_RIGHTX, USB_OUT_CH == USB_CH ? (USB_SYNTHS ? "28 channels" : "22 channels") : "Stereo");
    for (u32 k = 0; k < USB_OUT_CH / 2; k++) { /* two columns: 7 + 7 rows (Play+), 6 + 5 (Play) */
        u32 s = k >= USB_FX1 && !rev_first ? 2 * USB_FX1 + 1 - k : k, rc = (USB_PAIRS + 1) / 2; /* (the FX stems in the mixer's order) */
        int col = k / rc, x = col ? 170 : X0, y = 46 + (int)(k % rc) * 20, w = (int)meter_width(k);
        char b[8];
        *cfw_put_uint(cfw_put_str(cfw_put_uint(b, 2 * k + 1), "-"), 2 * k + 2) = 0;
        ui_text(x, y, UI_S, UI_SUB, 0, nm[s]);
        ui_text(x + w, y, UI_S, UI_DIM, OPT_RIGHTX, b);
        u32 c = k == USB_MASTER ? UI_TEXT : k < USB_SYNTH1 ? ui_track_color(k - USB_TRACK1) : k < USB_FX1 ? 0x9a80ff : 0x2ec5d3;
        ui_bar(x, y + 14, w, 3, (s32)meter_fill(k, u->lv[k]), w, c, UI_CELL);
    }
    head(186, "FROM THE COMPUTER");
    for (u32 k = 0; k < 2; k++) {
        int x = k ? 170 : X0, w = (int)meter_width(USB_PAIRS + k);
        ui_text(x, 198, UI_S, UI_DIM, 0, k ? "R" : "L"); /* (caps centred on the bar) */
        ui_bar(x + 12, 204, w, 5, (s32)meter_fill(USB_PAIRS + k, u->lv[USB_PAIRS + k]), w, UI_MTR_OK, UI_CELL);
    }
    ui_leftkeys("", "", 2, UI_BLUE);
}

static void draw_in(struct usb_au *u)
{
    static const char *const nm[3] = {"THROUGH", "REVERB SEND", "DELAY SEND"};
    head(28, "FROM THE COMPUTER");
    lr_meters(u, 46, 15, 3, 9);
    for (u32 k = 0; k < 3; k++) {
        int y = 78 + 46 * (int)k, on = k == u->sel;
        u32 v = cfw_ram.usb_set[k];
        char b[6];
        *cfw_put_str(cfw_put_uint(b, v), "%") = 0;
        if (on)
            ui_rect(UI_CELL, X0 - 4, y - 4, X1 + 2, y + 40, 4);
        ui_text(X0 + 2, y + 6, UI_S, on ? UI_TEXT : UI_SUB, 0, nm[k]);
        ui_text(X1 - 4, y, UI_L, on ? UI_TEXT : UI_SUB, OPT_RIGHTX, b);
        ui_bar(X0 + 2, y + 28, X1 - X0 - 8, 5, (s32)v, 100, on ? UI_TEXT : UI_DIM, UI_GRID);
    }
    ui_leftkeys("THRU", "SEND", u->sel ? 1 : 0, UI_BLUE);
}

static void draw_rec(struct usb_au *u)
{
    int on = u->rec == R_ON || u->rec == R_PAUSED, busy = u->file_open != 0;
    char b[16];
    u32 ds = u->frames / 4410, s = ds / 10; /* tenths of a second */
    char *q = cfw_put_uint(b, s / 60);
    *q++ = ':', *q++ = (char)('0' + s % 60 / 10), *q++ = (char)('0' + s % 10), *q++ = '.';
    *cfw_put_uint(q, ds % 10) = 0;
    const char *pill = !busy ? "READY" : u->file_open == 2 ? "CARD ERROR" : u->rec == R_ARMED ? "ARMED" : u->rec == R_PAUSED ? "PAUSED" : "REC";
    ui_chip(X0, 28, UI_S, on ? 0 : busy ? UI_RED : UI_SUB, on ? UI_RED : UI_CELL, pill);
    ui_text(X1, 25, UI_L, busy ? UI_TEXT : UI_DIM, OPT_RIGHTX, b);
    ui_rect(UI_CARD, X0, 52, X1, 144, 4);
    if (u->cols) {
        ui_wave(X0 + 4, 98, 42, u->mm, u->cols, on ? UI_TEXT : UI_SUB);
        int hx = X0 + 4 + (int)u->cols;
        if (busy)
            ui_rect(UI_RED, hx, 54, hx + 1, 142, 0);
    } else {
        ui_text((X0 + X1) / 2, 92, UI_S, UI_SUB, OPT_CENTERX,
                u->rec == R_ARMED ? "Waiting for sound from the computer" : "ARM records the computer's sound");
    }
    lr_meters(u, 152, 13, 4, 8);
    static const char *const opt[3] = {"WAIT FOR SIGNAL", "PAUSE ON SILENCE", "TO USB TAKES"};
    for (u32 k = 0, x = X0; k < 3; k++) { /* two rows: the three are 369 px wide at 12 px, the screen 286 */
        int lit = k < 2 && (cfw_ram.usb_set[US_OPT] >> k & 1);
        x += (u32)ui_chip(k < 2 ? (int)x : X0, k < 2 ? 176 : 194, UI_S, lit ? 0 : UI_SUB, lit ? UI_TEXT : UI_CELL, opt[k]) + 4;
    }
    ui_leftkeys(busy ? "STOP" : "ARM", "OPTIONS", busy ? 0 : 2, UI_RED);
}

int cfw_usb_render(void *w)
{
    struct usb_au *u = ua();
    (void)w;
    ui_begin(UI_PANEL | UI_BG);
    if (u) {
        if (u->page == PG_OUT)
            draw_out(u);
        else if (u->page == PG_IN)
            draw_in(u);
        else
            draw_rec(u);
    }
    ui_end();
    return 0;
}
#endif
