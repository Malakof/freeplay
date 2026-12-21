/* The Play's USB audio device (Menu > USB Audio > USB Audio, off by default; Play 1.6.0 RT).
 *
 * Stock 1.6.0 carries Polyend's USB Audio 2.0 descriptors (the Play+'s, the to-computer channel count zeroed), the NXP
 * audio class driver and the SET_INTERFACE handlers, but switches audio off at start-up: no audio class registered, no
 * streaming (RE_NOTES "USB audio"). Switched on (from the next start-up: the device enumerates once), FreePlay
 * registers the two audio classes just before the stack starts and streams as the Play+ does:
 *   to the computer  22 x 32-bit channels, 44.1 kHz: 1-2 the Play's output, 3-18 tracks 1-8, 19-22 the FX (usbaudio.c
 *                    names them in the mixer's order; the Play+'s map less its synths, hardware 2026-12-04); each
 *                    microframe 5 or 6 frames (UAC: nominal +-1), a fill-level controller picking which
 *   from the computer 2 x 16-bit, the feedback endpoint telling it the Play's rate; usbaudio.c mixes it (THROUGH),
 *                    and without usbaudio.c's page it replaces the Play's sound as the Play+'s stock does
 * The stems: each track's block as the mixer receives it (`bl` at 0x60072ae2: before its level / pan), each FX node's
 * output after the mixer's FX call (the mixer's per-output callback, node + 0x160, is stock's Export stems mode: it
 * silences the output, so it is not used). Rings in DTCM above the stack (USBD_STATE, target.h; CPU only); the endpoint
 * buffers are stock's (DTCM). Off: nothing here runs, the Play's USB is stock. The endpoint / request events run in the
 * USB interrupt, cfw_usbd_post in the audio one: each ring has one writer,
 * except th_r, which the audio interrupt also resets (th_r = th_w) while nothing streams: th_send, its USB-side writer,
 * runs only while it does. */
#include "slice.h"

#ifdef USB_AUDIO_DEV
struct ep_msg { u8 *buf; u32 len; };              /* an endpoint's completion: len ~0 = cancelled */
struct ctl_req { void *setup; void *buf; u32 len; u8 is_setup; };
struct cls_cfg { void *cb; void *handle; const void *info; };
struct cls_info { const void *ifl; u8 type, cfgs; };
struct if_list { u32 count; const void *ifs; };

extern u32 fw_usbd_class_init(u32 ctrl, void *list, u8 *comp);
extern u32 fw_usbd_send(void *h, u32 ep, void *buf, u32 len);
extern u32 fw_usbd_recv(void *h, u32 ep, void *buf, u32 len);
extern u8 fw_usb_flags[];                  /* [1] audio to the computer, [2] from it (stock clears both at start-up) */
extern struct cls_cfg fw_usb_classes[5];   /* MIDI, MSC, CDC, two empty slots */
extern const u8 fw_usb_if_to[], fw_usb_if_from[]; /* stock's interface lists: AC 1 + AS 2, AC 1 + AS 3 */
extern u8 fw_usb_ep_in[], fw_usb_ep_out[]; /* stock's endpoint 2 (0x400) / 3 (0x100) buffers */
extern u32 fw_usb_fb;                      /* the feedback endpoint's buffer */
extern u8 *fw_usb_comp_ptr;                /* the composite device, as the SET_INTERFACE handlers read it */
extern u8 fw_usbd_ch0, fw_usbd_ch1, fw_usbd_ch2, fw_usbd_ch3; /* the to-computer channel counts (descriptors, .data) */

#define USBD_MAGIC 0x55534244u /* "USBD" */
#define TH_N 1024u   /* to the computer: frames of USB_CH s16 (44 KB) */
#define FH_N 2048u   /* from it: stereo frames (8 KB) */
#define TH_AIM 256u  /* frames held back for the computer (two blocks) */
#define FH_AIM (FH_N / 2)
#define COMP_FROM 0x50 /* the composite device: from-computer class handle, to-computer one, their alternate settings */
#define COMP_TO 0x5c
#define COMP_ALT_FROM 0xbd
#define COMP_ALT_TO 0xbf
#define FB_NOM 0x58333u      /* 44100 / 8000 frames a microframe, 16.16 */

struct usbd {
    u32 magic, on, menu;
    struct cls_info ci[2];
    struct if_list il[2];
    volatile u32 th_w, th_r, fh_w, fh_r;
    u32 acc, th_run, fh_run, seen, fx_n;
    u32 freq, req;
    u8 valid, pad[3];
    u16 range[7];
    s16 th[TH_N * USB_CH];
    s16 fh[FH_N * 2];
};
#define U ((struct usbd *)USBD_STATE)
#define STEMS ((s16 *)USBD_STEMS)
_Static_assert(USBD_STEMS + AUDIO_BLOCK * USB_CH * 2 <= USBD_STATE, "the stems run into usbdev.c's state");
_Static_assert(USBD_STATE + sizeof(struct usbd) <= 0x20070000u, "usbdev.c's state runs past DTCM (target.h)");

static struct usbd *on(void) { return U->magic == USBD_MAGIC && U->on ? U : 0; }
int cfw_usbd_on(void) { return on() != 0; }
u32 *cfw_usbd_menu(void) { return &U->menu; } /* Menu > USB Audio's row value (DTCM: there from start-up) */

/* the stack's class init (USB init 0x6003d8c4 `bl` at 0x6003d912), after stock cleared the audio flags */
u32 cfw_usbd_class_init(u32 ctrl, void *list, u8 *comp)
{
    struct usbd *u = U;
    u->magic = 0;
    u->on = cfw_usbdev_wanted() && !(fw_usbd_ch0 | fw_usbd_ch1 | fw_usbd_ch2 | fw_usbd_ch3) && !fw_usb_classes[3].info &&
            !fw_usb_classes[4].info; /* stock's layout as found, or stay stock */
    if (u->on) {
        fw_usbd_ch0 = fw_usbd_ch1 = fw_usbd_ch2 = fw_usbd_ch3 = USB_CH;
        u->il[0] = (struct if_list){2, fw_usb_if_to};
        u->il[1] = (struct if_list){2, fw_usb_if_from};
        for (u32 k = 0; k < 2; k++) {
            u->ci[k] = (struct cls_info){&u->il[k], 5, 1}; /* audio, one configuration */
            fw_usb_classes[3 + k] = (struct cls_cfg){(void *)cfw_usbd_cb, 0, &u->ci[k]};
        }
        fw_usb_flags[1] = fw_usb_flags[2] = 1;
        u->th_w = u->th_r = u->fh_w = u->fh_r = u->acc = u->th_run = u->fh_run = u->seen = u->fx_n = 0;
        u->freq = 44100;
        u->valid = 1;
        static const u16 range[7] = {1, 44100, 0, 44100, 0, 0, 0}; /* one range: 44100 .. 44100 Hz, step 0 */
        for (u32 i = 0; i < 7; i++)
            u->range[i] = range[i];
        for (u32 i = 0; i < AUDIO_BLOCK * USB_CH; i++)
            STEMS[i] = 0;
    }
    u32 r = fw_usbd_class_init(ctrl, list, comp);
    if (u->on && !r) {
        *(void **)(comp + COMP_TO) = fw_usb_classes[3].handle;
        *(void **)(comp + COMP_FROM) = fw_usb_classes[4].handle;
        fw_usb_comp_ptr = comp;
    }
    u->magic = USBD_MAGIC;
    return r;
}

/* ---- the USB interrupt ---------------------------------------------------------------------------------------- */

/* to the computer: this microframe's frames (44100 / 8000, 5 or 6, the ring's fill choosing near TH_AIM) */
static u32 th_send(struct usbd *u, void *h)
{
    u32 fill = u->th_w - u->th_r;
    u->acc += 44100;
    u32 n = u->acc / 8000;
    u->acc -= n * 8000;
    n = fill > TH_AIM + 64 ? 6 : fill + 64 < TH_AIM ? 5 : n; /* 44100 / 8000 = 5.51: never past 5..6 */
    if (!u->th_run || fill < n)
        u->th_run = fill >= TH_AIM; /* (re)start once the ring holds its aim: silence meanwhile */
    s32 *o = (s32 *)fw_usb_ep_in;
    if (u->th_run) {
        u32 rd = u->th_r;
        for (u32 f = 0; f < n; f++, rd++) {
            const s16 *s = u->th + (rd % TH_N) * USB_CH;
            for (u32 c = 0; c < USB_CH; c++)
                *o++ = (s32)s[c] << 16;
        }
        __asm__ volatile("dmb" ::: "memory");
        u->th_r = rd;
    } else {
        for (u32 i = 0; i < n * USB_CH; i++)
            *o++ = 0;
    }
    return fw_usbd_send(h, 2, fw_usb_ep_in, n * USB_CH * 4);
}

/* the feedback endpoint: the rate the Play takes the computer's frames at, less as its ring fills */
static u32 fb_send(struct usbd *u, void *h)
{
    s32 err = (s32)(u->fh_w - u->fh_r) - (s32)FH_AIM;
    fw_usb_fb = (u32)((s32)FB_NOM - err * 4);
    return fw_usbd_send(h, 3, &fw_usb_fb, 4);
}

static void fh_put(struct usbd *u, const u8 *b, u32 len)
{
    u32 n = len / 4;
    if (n > FH_N - (u->fh_w - u->fh_r))
        return; /* full: the Play isn't taking them (dropped) */
    const s16 *s = (const s16 *)b;
    u32 w = u->fh_w;
    for (u32 i = 0; i < n; i++, w++) {
        s16 *d = u->fh + (w % FH_N) * 2;
        d[0] = s[2 * i];
        d[1] = s[2 * i + 1];
    }
    __asm__ volatile("dmb" ::: "memory");
    u->fh_w = w;
}

/* the audio classes' callback (both): 1 = an IN endpoint done (to the computer, or the feedback), 2 = OUT done (from
 * it), else the clock source's requests (0x10: GET 0x8130 frequency / 0x8131 valid / 0x8630 range, SET 0x130 / 0x131) */
u32 cfw_usbd_cb(void *h, u32 ev, void *p)
{
    struct usbd *u = on();
    u8 *c = fw_usb_comp_ptr;
    if (!u || !c)
        return 5;
    if (ev == 1 || ev == 2) {
        const struct ep_msg *m = p;
        if (m->len == ~0u)
            return 0; /* cancelled: the interface went to alternate 0, or the cable */
        if (ev == 2) {
            fh_put(u, m->buf, m->len);
            return fw_usbd_recv(h, 3, fw_usb_ep_out, 0x100);
        }
        return h == *(void **)(c + COMP_FROM) ? fb_send(u, h) : th_send(u, h);
    }
    struct ctl_req *q = p;
    void *buf;
    u32 len;
    if (ev == 0x8130 || ev == 0x130)
        buf = ev == 0x130 ? (void *)&u->req : (void *)&u->freq, len = 4; /* (a SET keeps 44.1 kHz: the only rate) */
    else if (ev == 0x8131 || ev == 0x131)
        buf = &u->valid, len = 1;
    else if (ev == 0x8630)
        buf = u->range, len = 14;
    else
        return 5;
    if (ev < 0x8000 && q->is_setup != 1)
        return 0; /* a SET's data arrived */
    q->buf = buf;
    q->len = len;
    return 0;
}

/* ---- the audio interrupt -------------------------------------------------------------------------------------- */

/* the computer's block over l / r while it streams (the Play+'s stock copy; usbaudio.c's fw_usb_in_mix) */
void cfw_usbd_in_mix(s16 *l, s16 *r, u32 n)
{
    struct usbd *u = on();
    u8 *c = fw_usb_comp_ptr;
    if (!u || !c || !c[COMP_ALT_FROM]) {
        if (u)
            u->fh_r = u->fh_w, u->fh_run = 0;
        return;
    }
    u32 fill = u->fh_w - u->fh_r;
    if (!u->fh_run || fill < n)
        u->fh_run = fill >= FH_AIM;
    if (!u->fh_run)
        return;
    u32 rd = u->fh_r;
    for (u32 i = 0; i < n; i++, rd++) {
        const s16 *s = u->fh + (rd % FH_N) * 2;
        l[i] = s[0];
        r[i] = s[1];
    }
    __asm__ volatile("dmb" ::: "memory");
    u->fh_r = rd;
}

/* the stems: a pair's 128 frames (r = l: mono) */
static void stem(struct usbd *u, u32 pair, const s16 *l, const s16 *r)
{
    s16 *s = STEMS + 2 * pair;
    for (u32 i = 0; i < AUDIO_BLOCK; i++, s += USB_CH)
        s[0] = l[i], s[1] = r[i];
    u->seen |= 1u << pair;
}

/* the mixer's input `in` (0..7 = tracks 1-8): {?, u32 channels, s16 [channels][128] at +8}, before the mixer's level /
 * pan; FX nodes' outputs in the mixer's order (usbaudio.c names the two pairs by it) */
void cfw_usbd_track(u32 in, const void *blk)
{
    struct usbd *u = on();
    u32 n = ((const u32 *)blk)[1];
    if (!u || in >= 8 || !n || n > 2)
        return;
    const s16 *d = (const s16 *)((const u8 *)blk + 8);
    stem(u, USB_TRACK1 + in, d, d + (n - 1) * AUDIO_BLOCK);
}
void cfw_usbd_fx(const s16 *l, const s16 *r)
{
    struct usbd *u = on();
    if (u && u->fx_n < 2)
        stem(u, USB_FX1 + u->fx_n++, l, r);
}

/* after the render (hooks.c cfw_audio_post): the stems with the Play's output to the computer, then its block in */
void cfw_usbd_post(s16 *l, s16 *r)
{
    struct usbd *u = on();
    u8 *c = fw_usb_comp_ptr; /* (0 until the stack is up: the stems and usbaudio.c's mix still run) */
    if (!u)
        return;
    s16 *s = STEMS;
    for (u32 p = 1; p < USB_CH / 2; p++)
        if (!(u->seen >> p & 1)) /* a pair the mixer skipped this block: silent */
            for (u32 i = 0; i < AUDIO_BLOCK; i++)
                s[i * USB_CH + 2 * p] = s[i * USB_CH + 2 * p + 1] = 0;
    u->seen = u->fx_n = 0;
    for (u32 i = 0; i < AUDIO_BLOCK; i++)
        s[i * USB_CH] = l[i], s[i * USB_CH + 1] = r[i];
    if (!c || !c[COMP_ALT_TO]) {
        u->th_r = u->th_w; /* not streaming: nothing kept (its endpoint is idle) */
    } else if (TH_N - (u->th_w - u->th_r) >= AUDIO_BLOCK) {
        u32 w = u->th_w; /* (the frames first, then the index the USB side reads: published once) */
        for (u32 f = 0; f < AUDIO_BLOCK; f++, w++) {
            s16 *d = u->th + (w % TH_N) * USB_CH;
            for (u32 k = 0; k < USB_CH; k++)
                d[k] = s[f * USB_CH + k];
        }
        __asm__ volatile("dmb" ::: "memory");
        u->th_w = w;
    }
    cfw_usb_post(l, r, AUDIO_BLOCK);
}
#endif
