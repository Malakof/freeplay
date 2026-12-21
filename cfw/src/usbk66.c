/* The Play's USB audio on the K66 (Menu > USB Audio > USB Audio, off by default; Play 1.6.0, Kinetis K66 image).
 *
 * The K66 runs Teensyduino's full-speed USB stack (CDC + MIDI + RawHID, no audio). Switched on (from the next start-up),
 * FreePlay adds a USB Audio 1.0 function to it, stereo each way at 16 bits / 44.1 kHz (full speed has no room for the
 * Play+'s 28 channels):
 *   interfaces 4 (control), 5 (from the computer: EP 8 OUT, iso async, its feedback on EP 8 IN), 6 (to the computer:
 *   EP 9 IN, iso async, 43..46 frames a millisecond from a fill-level controller)
 * Stock's hooks (RE_NOTES "K66 USB"): the setup dispatch (usb_isr 0x12cfc) asks cfw_usbk_setup first (the config
 * descriptor, SET_CONFIGURATION's endpoints 8 / 9, SET / GET_INTERFACE of 4..6), the token path (0x12bac) hands
 * endpoints 8+ to cfw_usbk_ep; their buffer descriptors are in the unused half of stock's 512-byte BDT. The device
 * is already enumerated by then (usb_init runs before main), so the first main-loop pass that finds it wanted takes
 * the Play off the bus for 50 ms (the D+ pull-up): the computer enumerates it again, with the audio interfaces.
 * Off: nothing here answers and the endpoints stay disabled, the USB is stock.
 * usbaudio.c's pages run on top: cfw_usbd_in_mix (fw_usb_in_mix) gives it the computer's block, the
 * render's tail (hooks.c cfw_audio_post_k66) the Play's output. Rings: one writer each per index (USB interrupt /
 * audio interrupt). */
#include "slice.h"
#include "ui.h"

#ifdef USB_AUDIO_K66
extern const u8 fw_usb_cfg[]; /* stock's config descriptor (.data, 0xb5 B) */
extern u8 fw_xram[];          /* stock's external RAM allocator (bump; the sample pool came from it at start-up) */
extern u32 *fw_xram_alloc(void *a, u32 bytes); /* its vt[0]: 0 = not that much left */
#define USB0 0x40072000u
#define R8(o) (*(volatile u8 *)(USB0 + (o)))
#define ENDPT(n) (0xc0 + 4 * (n))
#define CONTROL 0x108   /* bit 4 DPPULLUPNONOTG: the D+ pull-up */
#define FRMNUML 0xa0    /* the USB frame number (11 bits, FRMNUMH at 0xa4) */
#define BDT ((volatile u32 *)0x1fff0000u) /* stock's BDT: 16 endpoints x 4 BDs {desc, addr}; it uses EP 0..7 */
#define OWN 0x80u
#define BD_OUT 32       /* EP 8: OUT even / odd 32 / 33, IN (feedback) 34 / 35; EP 9 IN 38 / 39 */
#define BD_FB 34
#define BD_IN 38
#define MAGIC 0x55534b36u /* "USK6" */
#define TH_N 512u       /* to the computer: stereo frames (L | R << 16); a block arrives in one piece, packets each */
#define FH_N 512u       /* from it                               millisecond: 256 frames swing either way of the aim */
#define TH_MID 256      /* to: the mean fill aimed at */
#define TH_START 128u   /* (one block, led by TH_PAD silent frames) */
#define TH_PAD 192
#define FH_MID 256      /* from: the same */
#define FH_START 320u   /* (a block taken leaves 192) */
#define IN_MAX 46       /* frames a packet (wMaxPacketSize 184) */
#define OUT_MAX 48      /* (192) */
#define RATE_NOM 0x2c1999u /* 44.1 frames a millisecond, 16.16 (the feedback sends 10.14: >> 2) */
#define STOCK_LEN 0xb5

struct usbk {
    u32 menu, magic, on, since;     /* (menu first: its address is the symbol's) */
    u8 phase, alt[3];               /* alternate settings of interfaces 4, 5, 6 */
    volatile u32 th_w, th_r, fh_w, fh_r;
    s32 th_adj, fh_adj;             /* each direction's rate correction (16.16): its ring's mean fill against the aim */
    u32 th_sum, fh_sum, cnt;        /* the fills summed this window */
    u32 acc;
    u8 th_run, fh_run, th_pad, pad;  /* th_pad: silent frames still to lead a (re)start with */
    u32 rate, blocks, b0, f0;       /* the Play's frames a USB millisecond (16.16), measured: blocks / USB frames */
    u32 fb[2];
    u32 in_buf[2][IN_MAX];
    u32 out_buf[2][OUT_MAX];
    u32 *th, *fh;                   /* the rings: external RAM from stock's allocator (TH_N + FH_N words) */
};
extern struct usbk cfw_usbk_state; /* USBK_STATE (symbols.ld) */
#define K (&cfw_usbk_state)
_Static_assert(USBK_STATE + sizeof(struct usbk) <= 0x20000000u, "usbk66.c's state runs past SRAM_L");

/* the configuration descriptor, built in RAM at start-up (cfg_build): stock's (CDC, MIDI, RawHID: interfaces 0..3), then
 * the audio function: IAD, control (header, USB streaming -> speaker, line in -> USB streaming), the two streaming
 * interfaces */
extern u8 cfw_usbk_cfg[]; /* USBK_CFG (symbols.ld) */
#define CFG cfw_usbk_cfg
#define CFG_LEN 363
#define STOCK_FNV 0x18602b5au /* FNV-1a of stock's 0xb5 bytes as FreePlay knows them (the audio function's numbers follow) */
static const u8 tail[] = {
    0x08, 0x0b, 0x04, 0x03, 0x01, 0x01, 0x00, 0x00, 0x09, 0x04, 0x04, 0x00, 0x00, 0x01, 0x01, 0x00, 0x00, 0x0a,
    0x24, 0x01, 0x00, 0x01, 0x34, 0x00, 0x02, 0x05, 0x06, 0x0c, 0x24, 0x02, 0x01, 0x01, 0x01, 0x00, 0x02, 0x03,
    0x00, 0x00, 0x00, 0x09, 0x24, 0x03, 0x02, 0x01, 0x03, 0x00, 0x01, 0x00, 0x0c, 0x24, 0x02, 0x03, 0x03, 0x06,
    0x00, 0x02, 0x03, 0x00, 0x00, 0x00, 0x09, 0x24, 0x03, 0x04, 0x01, 0x01, 0x00, 0x03, 0x00, 0x09, 0x04, 0x05,
    0x00, 0x00, 0x01, 0x02, 0x00, 0x00, 0x09, 0x04, 0x05, 0x01, 0x02, 0x01, 0x02, 0x00, 0x00, 0x07, 0x24, 0x01,
    0x01, 0x01, 0x01, 0x00, 0x0b, 0x24, 0x02, 0x01, 0x02, 0x02, 0x10, 0x01, 0x44, 0xac, 0x00, 0x09, 0x05, 0x08,
    0x05, 0xc0, 0x00, 0x01, 0x00, 0x88, 0x07, 0x25, 0x01, 0x00, 0x00, 0x00, 0x00, 0x09, 0x05, 0x88, 0x11, 0x03,
    0x00, 0x01, 0x05, 0x00, 0x09, 0x04, 0x06, 0x00, 0x00, 0x01, 0x02, 0x00, 0x00, 0x09, 0x04, 0x06, 0x01, 0x01,
    0x01, 0x02, 0x00, 0x00, 0x07, 0x24, 0x01, 0x04, 0x01, 0x01, 0x00, 0x0b, 0x24, 0x02, 0x01, 0x02, 0x02, 0x10,
    0x01, 0x44, 0xac, 0x00, 0x09, 0x05, 0x89, 0x05, 0xb8, 0x00, 0x01, 0x00, 0x00, 0x07, 0x25, 0x01, 0x00, 0x00,
    0x00, 0x00};
_Static_assert(STOCK_LEN + sizeof tail == CFG_LEN, "config descriptor length (wTotalLength)");
_Static_assert(USBK_CFG + CFG_LEN <= USBK_STATE, "the descriptor: below the state (above bootanim.c's picture: there)");

static struct usbk *on(void)
{
    struct usbk *k = K;
    return k->magic == MAGIC && k->on && fw_millis >= k->since ? k : 0; /* (since: not an older boot's state) */
}
int cfw_usbd_on(void) { return on() != 0; }
u32 *cfw_usbd_menu(void) { return &K->menu; } /* Menu > USB Audio's row value */

static int cfg_build(void) /* 0: stock's is not the one known */
{
    u8 *c = CFG;
    if (ui_fnv(FNV_BASIS, fw_usb_cfg, STOCK_LEN) != STOCK_FNV)
        return 0;
    for (u32 i = 0; i < CFG_LEN; i++)
        c[i] = i < STOCK_LEN ? fw_usb_cfg[i] : tail[i - STOCK_LEN];
    c[2] = CFG_LEN & 0xff, c[3] = CFG_LEN >> 8, c[4] = 7; /* wTotalLength, bNumInterfaces */
    return 1;
}

/* main loop, before usbaudio.c's tick: once a boot (cfw_ram zeroed at start-up, its usb pointer not set yet) the
 * setting decides; the device leaves the bus when it changes what the computer saw (on, or a warm reset's state) */
void cfw_usbk_tick(void)
{
    struct usbk *k = K;
    u32 now = fw_millis;
    if (k->magic != MAGIC || !cfw_ram.usb) {
        u32 was = k->magic == MAGIC && k->on;
        k->magic = 0;
        __asm__ volatile("dmb" ::: "memory");
        cfw_zero(k, sizeof *k);
        k->on = cfw_usbdev_wanted() && cfg_build() && (k->th = fw_xram_alloc(&fw_xram, (TH_N + FH_N) * 4)) != 0;
        k->fh = k->th + TH_N;
        k->since = now;
        k->rate = RATE_NOM;
        if (k->on || was)
            R8(CONTROL) = 0, k->phase = 1;
        __asm__ volatile("dmb" ::: "memory");
        k->magic = MAGIC;
    } else if (k->phase != 1) {
        k->since = now; /* (kept current: after the ms counter's wrap (49.7 days) on() is off for a pass, not for days) */
    } else if (now - k->since >= 50) {
        R8(CONTROL) = 0x10; /* back on the bus: enumerated again */
        k->phase = 2;
    }
}

/* ---- the USB interrupt ---------------------------------------------------------------------------------------- */

__attribute__((noinline)) static void arm(u32 bd, void *buf, u32 len)
{
    BDT[2 * bd + 1] = (u32)buf;
    BDT[2 * bd] = len ? len << 16 | OWN : 0; /* (iso: no DATA0/1) */
}

/* to the computer: this millisecond's frames, at the measured rate and its ring's correction */
static u32 th_fill(struct usbk *k, u32 *o)
{
    u32 a = k->acc + k->rate + (u32)k->th_adj, n = a >> 16, r = k->th_r, fill = k->th_w - r;
    k->acc = a & 0xffff;
    if (!k->th_run || fill < n) /* (re)start once a block is there, led by silent frames: */
        k->th_run = fill >= TH_START, k->th_pad = TH_PAD; /* the fill then swings around TH_MID (silence meanwhile) */
    for (u32 i = 0; i < n; i++)
        o[i] = !k->th_run ? 0 : k->th_pad ? (k->th_pad--, 0) : k->th[r++ % TH_N];
    k->th_r = r;
    return n;
}

static u32 frame(void) { return (R8(FRMNUML) | R8(FRMNUML + 4) << 8) & 0x7ff; }

static void restart(struct usbk *k) /* a new window, no correction (an interface switched) */
{
    k->th_adj = k->fh_adj = 0;
    k->th_sum = k->fh_sum = k->cnt = 0;
    k->f0 = frame(), k->b0 = k->blocks;
}

/* each token: the rings' fill summed; every 256 USB frames the Play's blocks in them give its rate (16.16, low-passed;
 * the crystals differ, both directions use it), and each ring's mean fill against its aim a correction that makes up
 * half the difference in the next window (frames in 256 ms = x 256 in 16.16 a ms; halved) */
static void measure(struct usbk *k)
{
    u32 f = frame(), d = (f - k->f0) & 0x7ff, b = k->blocks;
    k->th_sum += k->th_w - k->th_r, k->fh_sum += k->fh_w - k->fh_r, k->cnt++;
    if (d < 256)
        return;
    u32 r = d < 512 ? (b - k->b0) * (128u << 16) / d : 0;     /* (longer: a pause) */
    if ((r >> 12) - (RATE_NOM / 4096 - 21) < 43) /* (within 3 %: else a pause, a wrap) */
        k->rate += ((s32)r - (s32)k->rate) / 8;   /* (whole blocks: 88 or 89 a window = 44.0 or 44.5: smoothed) */
    k->th_adj = k->alt[2] ? ((s32)(k->th_sum / k->cnt) - TH_MID) * 128 : 0;
    k->fh_adj = k->alt[1] ? ((s32)(k->fh_sum / k->cnt) - FH_MID) * 128 : 0;
    k->th_sum = k->fh_sum = k->cnt = 0;
    k->b0 = b, k->f0 = f;
}

static void set_alt(struct usbk *k, u32 itf, u32 alt)
{
    k->alt[itf - 4] = (u8)alt;
    restart(k);
    for (u32 o = 0; o < 2; o++)
        if (itf == 5) {
            k->fh_w = k->fh_r;
            k->fb[o] = k->rate >> 2;
            arm(BD_OUT + o, k->out_buf[o], alt ? OUT_MAX * 4 : 0);
            arm(BD_FB + o, &k->fb[o], alt ? 3 : 0);
        } else if (itf == 6) {
            k->th_r = k->th_w, k->th_run = 0;
            arm(BD_IN + o, k->in_buf[o], alt ? th_fill(k, k->in_buf[o]) * 4 : 0);
        }
}

/* usb_isr's setup dispatch (before stock's): {data, length} to send, 1 = stall, 0 = stock's request */
#define RET(p, n) ((u64)(n) << 32 | (u32)(p))
u64 cfw_usbk_setup(u32 w0, u32 w1)
{
    struct usbk *k = on();
    u32 rq = w0 & 0xffff, val = w0 >> 16, itf = w1 & 0xffff;
    if (!k)
        return 0;
    if (rq == 0x0680 && val == 0x0200)
        return RET(CFG, CFG_LEN);
    if (rq == 0x0900) { /* SET_CONFIGURATION: endpoints 8 / 9 (stock sets 1..7 and answers) */
        for (u32 i = 2 * BD_OUT; i < 2 * BD_IN + 4; i++)
            BDT[i] = 0;
        R8(ENDPT(8)) = val ? 0x1c : 0; /* TX + RX, no handshake (iso) */
        R8(ENDPT(9)) = val ? 0x14 : 0;
        k->alt[0] = k->alt[1] = k->alt[2] = 0;
        k->rate = RATE_NOM;
        restart(k);
        return 0;
    }
    if (itf - 4 > 2)
        return 0;
    if (rq == 0x0a81) /* GET_INTERFACE */
        return RET(&k->alt[itf - 4], 1);
    if (rq != 0x0b01) /* (class requests: none, the endpoints declare no controls) */
        return 0;
    if (val > (itf != 4)) /* SET_INTERFACE */
        return 1;
    set_alt(k, itf, val);
    return RET(CFG, 0);
}

/* usb_isr's token path for endpoints 8+ (stat: endpoint << 4 | IN << 3 | odd << 2), stock acknowledges it */
void cfw_usbk_ep(u32 stat)
{
    struct usbk *k = on();
    u32 bd = stat >> 2, o = bd & 1;
    if (!k)
        return;
    measure(k);
    if (bd >> 1 == BD_OUT / 2 && k->alt[1]) { /* the computer's frames */
        u32 w = k->fh_w, n = (BDT[2 * bd] >> 18) & 0xff;
        if (n <= FH_N - (w - k->fh_r)) { /* (else full: dropped) */
            for (u32 i = 0; i < n; i++)
                k->fh[w++ % FH_N] = k->out_buf[o][i];
            __asm__ volatile("dmb" ::: "memory");
            k->fh_w = w;
        }
        arm(bd, k->out_buf[o], OUT_MAX * 4);
    } else if (bd >> 1 == BD_FB / 2 && k->alt[1]) { /* the feedback: the rate the Play takes them at */
        k->fb[o] = (k->rate - (u32)k->fh_adj) >> 2; /* (10.14) */
        arm(bd, &k->fb[o], 3);
    } else if (bd >> 1 == BD_IN / 2 && k->alt[2]) {
        arm(bd, k->in_buf[o], th_fill(k, k->in_buf[o]) * 4);
    }
}

/* the two hooks in usb_isr: r2 = endpoint, r3 = stat (token path); r6 / r1 = the setup packet, r3 its request, flags
 * from `cmp r3, r8` (0x681) (setup dispatch). Stock's instructions they replace are run here for stock's requests. */
__attribute__((naked)) void cfw_usbk_ep_hook(void)
{
    __asm__ volatile("cmp r2, #8\n bhs 1f\n movw r5, #0\n movt r5, #0x1fff\n lsrs r6, r3, #2\n b fw_usb_isr_ep\n"
                     "1: mov r0, r3\n bl cfw_usbk_ep\n b fw_usb_isr_next");
}
__attribute__((naked)) void cfw_usbk_setup_hook(void)
{
    __asm__ volatile("push {r0-r3}\n mov r0, r6\n bl cfw_usbk_setup\n cmp r0, #1\n bhi 2f\n pop {r0-r3}\n beq 3f\n"
                     " cmp r3, r8\n bls 4f\n b fw_usb_setup_hi\n"
                     "4: cmp.w r3, #0x680\n b fw_usb_setup_lo\n"
                     "3: b fw_usb_setup_stall\n"
                     "2: mov r3, r0\n mov r2, r1\n ldr r0, [sp]\n add sp, #16\n b fw_usb_setup_send");
}

/* ---- the audio interrupt -------------------------------------------------------------------------------------- */

/* before the render (usbaudio.c cfw_usb_fetch): the computer's block over l / r while it streams */
void cfw_usbd_in_mix(s16 *l, s16 *r, u32 n)
{
    struct usbk *k = on();
    if (!k)
        return;
    u32 rd = k->fh_r, fill = k->fh_w - rd;
    if (!k->alt[1])
        k->fh_run = 0, rd += fill;
    else if (!k->fh_run || fill < n)
        k->fh_run = fill >= FH_START;
    if (k->fh_run)
        for (u32 i = 0; i < n; i++) {
            u32 v = k->fh[rd++ % FH_N];
            l[i] = (s16)v, r[i] = (s16)(v >> 16);
        }
    k->fh_r = rd;
}

/* after the render (hooks.c cfw_audio_post_k66): the Play's output to the computer, then usbaudio.c's mix */
void cfw_usbk_post(s16 *l, s16 *r)
{
    struct usbk *k = on();
    if (!k)
        return;
    u32 w = k->th_w, fill = w - k->th_r;
    k->blocks++;
    if (k->alt[2] && fill <= TH_N - AUDIO_BLOCK) {
        for (u32 i = 0; i < AUDIO_BLOCK; i++)
            k->th[w++ % TH_N] = (u16)l[i] | (u32)(u16)r[i] << 16;
        __asm__ volatile("dmb" ::: "memory");
        k->th_w = w;
    }
    cfw_usb_post(l, r, AUDIO_BLOCK);
}

#endif
