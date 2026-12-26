/* MIDI FX (canvas 51; since 2026-12-01 the Shift layer of a MIDI track's Repeat page, pages.c): an arpeggiator and an echo on MIDI notes, per MIDI channel (ideas from play-envyu by
 * envyuu, MIT, used with the author's permission; FreePlay's own code).
 *
 *   ARP   plays the held notes (pads, or the trigs while they last) one by one: Up / Down / Up-Down / Random / Converge / Diverge / Pinky,
 *         Rate 1/32 .. 1/2, Octaves 1..4, Gate 10..100 %
 *   ECHO  repeats each note: Repeats 1..8, Time 1/16 .. 16/16, Fade 0..90 % or Swell, Pitch -12..+12 or Oct PP
 *   (both on: the arp's notes are echoed)
 *
 *   Hold Shift for both summaries. Shift + top / bottom key opens ARP / ECHO. Turn to move, click to edit.
 *   After the four Echo settings, choose a preset. Click again to load it or Back to cancel.
 *
 * Every note of a MIDI track goes to one of two MIDI outputs, Jack or USB (each an object whose flash vtable's slot 0
 * is its message handler; messages {u32 type: 4 on / 5 off, u8 channel @4, note @6, velocity @7}). hooks.c points both
 * handlers here on every board; notes on a channel with an effect stay here, and each arp and queued note goes out
 * through the output its note came to (its channel byte: channel | output << 4). The timing runs in the audio callback
 * (cfw_mfx_tick, every 128 frames: 2.9 ms), the same interrupt the sequencer plays notes from. Settings: one u32 per
 * channel in the project's FreePlay file (mod_save.mfx; bit 31 clear = the defaults). */
#include "slice.h"
#include "jam.h"
#include "dlw.h"
#include "ui.h"

#define MFX_CORE 1
#define MFX_DRAW 1

#define MFX_MAGIC 0x4d465831u /* "MFX1" */
#define SLOTS 4               /* channels arpeggiating at once */
#define CLAIMS 5              /* interrupted chords, independent of active ARP slots */
#define HELD 8
#define EVENTS 32
#define F_ARP 1u
_Static_assert(F_ARP == 1, "Update the Phrase channel check in jam.c");
#define F_ECHO 2u
#define ACC 0x9dc0ff /* MIDI FX's colour */
#define RX0 (UI_LKEY_W + 6)
#define RX1 312
#define RY0 50
#define RY1 142
/* the eight settings: bit position, count; arp's four, then echo's */
enum { ARP_MODE, ARP_RATE, ARP_OCT, ARP_GATE, ECHO_COUNT, ECHO_TIME, ECHO_FADE, ECHO_PITCH };
enum { ARPM_UP, ARPM_DOWN, ARPM_UPDOWN, ARPM_RANDOM, ARPM_CONVERGE, ARPM_DIVERGE, ARPM_PINKY }; /* ARP_MODE's values */
#define ED_ARP 1  /* the editor up: x->ed */
#define ED_ECHO 2
#define MSG_ON 4  /* stock's MIDI message types */
#define MSG_OFF 5
#define MSG_CC 6
static const u8 f_sh[8] = {2, 4, 7, 9, 13, 16, 20, 24}, f_n[8] = {7, 7, 4, 10, 8, 16, 11, 26};
#define MFX_DEF (1u << 31 | 2u << 4 | 5u << 9 | 3u << 13 | 2u << 16 | 3u << 20 | 12u << 24) /* 1/16, 60 %, 4 x 3/16, 30 % */
struct arp {
    u8 ch, n, deferred, pad;     /* ch: its channel | output << 4 */
    s16 sound;            /* the note playing, -1 none */
    u8 note[HELD], v[HELD];
    u32 pos, phase, off_at;
};
/* Stock may release a sequencer gate long after Stop. */
struct stopped_arp {
    u16 left;
    u8 ch, n, note[HELD];
};
#define STOP_BLOCKS 2757u  /* just over eight seconds at 44100 / 128 */
struct mfx {
    u32 magic, now, beat; /* samples: the clock, one beat at the tempo (main loop) */
    void *dev[3];         /* the MIDI outputs, in the order their first notes came; [2] the Play+'s synths' input */
    u8 ed, sel, edit, pending; /* Repeat editor, row (0 ON, 1..4 settings, 5 Echo preset), editing, staged preset */
    struct arp a[SLOTS];
    /* On: off is paired slot + 1 and vel is attack velocity.
     * Off: off is zero and vel counts releases, zero until the On fires. */
    struct { u32 due; u8 ch, note, vel, off; } ev[EVENTS];
    u32 (*send[3])(void *, const u32 *); /* each output's stock handler */
    u32 rnd;
    u16 interrupted; /* one bit per occupied stopped_arp */
    u16 stopped_on[3]; /* channels stopped since their last grid attack, per output */
    struct stopped_arp stopped[CLAIMS];
};

/* its fixed spot's room (target.h; the Play+: the state arena): the RT's up to usbdev.c's stems, the K66's up to cfw_ram
 * (256 B, its guard cookie the last word) */
#if defined MFX_STATE && defined CFW_GUARD_COOKIE
_Static_assert(sizeof(struct mfx) <= CFW_GUARD_COOKIE + 4 - 256 - MFX_STATE, "midifx.c's state runs into cfw_ram");
#elif defined MFX_STATE
#error "midifx.c: MFX_STATE's room unknown"
#endif

static struct mfx *mx(void)
{
    struct mfx *x = cfw_ram.mfx;
    return x && x->magic == MFX_MAGIC ? x : 0;
}

/* External slots are allocated in order of first use, not by connector. */
extern u32 fw_midi_jack(void *out, const u32 *msg);
extern u32 fw_midi_usb(void *out, const u32 *msg);
int cfw_grid_usb(u32 port)
{
    struct mfx *x = mx();
    return x && port < 2 && x->dev[port] && x->send[port] == fw_midi_usb;
}

const char *cfw_jam_port(u32 port)
{
    struct mfx *x = mx();
    if (!x || port >= 3 || !x->send[port])
        return 0;
#ifdef SYNTH_MFX
    if (port == 2)
        return " Synth ";
#endif
    return x->send[port] == fw_midi_jack ? " Jack " : x->send[port] == fw_midi_usb ? " USB " : 0;
}

/* Menu channels are Jack 1..16 then USB 1..16. MIDI FX slots follow
 * first use. Never infer the connector from a slot or the last note. */
int cfw_live_cc(u32 channel, u32 number, u32 value)
{
    struct mfx *x = mx();
    struct jam *j = cfw_jam_state();
    if (!x || !j || j->live_cc || channel >= 32 || number > 127 || value > 127)
        return 0;
    u32 (*send)(void *, const u32 *) = channel < 16 ? fw_midi_jack : fw_midi_usb;
    for (u32 p = 0; p < 2; p++)
        if (x->send[p] == send && x->dev[p]) {
            /* Publish all three bytes together for the next audio tick. */
            j->live_cc = (p << 4 | (channel & 15)) | number << 8 | value << 16;
            return 1;
        }
    return 0;
}

/* the channel's settings word in the project's file (ch 0x20 | n: synth n); 0 none */
static u32 *slot_of(u32 ch)
{
    struct mod_save *s = cfw_mod_save_data();
    return s ? ch & 0x20 ? &s->smfx[ch & 3] : &s->mfx[ch & 15] : 0;
}
static u32 cfg(u32 ch)
{
    u32 *p = slot_of(ch), c = p ? *p : 0;
    return c >> 31 ? c : MFX_DEF;
}
/* Mode bits 2..3 are followed immediately by Rate. Keep all old settings in
 * place and take the high mode bit from unused bit 29 (Pitch ends at 28). */
#define MODE_HIGH (1u << 29)
static u32 fmask(u32 i) { return i == ARP_MODE ? 3u : (2u << (31 - __builtin_clz(f_n[i] - 1u))) - 1; }
static u32 fld(u32 c, u32 i) /* invalid saved values clamp to the last ordinary numeric setting */
{
    u32 v = c >> f_sh[i] & fmask(i);
    if (i == ARP_MODE && v != ARPM_RANDOM && (c & MODE_HIGH))
        v |= 4;
    return v < f_n[i] ? v : f_n[i] - (i == ECHO_FADE || i == ECHO_PITCH ? 2u : 1u);
}

/* play-envyu fx.c, CFG[11] and CFG[14]. Use unassigned values in the existing
 * fields. A preset writes only the four Echo fields, so edits still work and the
 * ARP settings, both switches and project layout stay intact. */
#define OCT_PP 25u
#define SWELL 10u
#define ECHO_MASK 0x1fffe000u
#define ECHO_PRESET 5
static const u16 presets[] = {(MFX_DEF & ECHO_MASK) >> 13,
                              3u | 2u << 7 | OCT_PP << 11,
                              3u | 1u << 3 | SWELL << 7 | 12u << 11};

static u32 preset_of(u32 c)
{
    for (u32 i = 0; i < 3; i++)
        if ((u16)(c >> 13) == presets[i])
            return i;
    return 3;
}

static u32 echo_vel(u32 fade, u32 pitch, u32 v)
{
    if (fade == SWELL)
        return v * 5 / 4 > 127 ? 127 : v * 5 / 4;
    v = v * (10 - fade) / 10;
    return !v && pitch == OCT_PP ? 1 : v;
}

static s32 echo_delta(u32 pitch, u32 k)
{
    return pitch == OCT_PP ? (k & 1 ? 12 : -12) : (s32)pitch - 12;
}

/* Index for step k, over the whole held chord and its octave copies. */
u32 cfw_arp_at(u32 mode, u32 k, u32 tot, u32 r)
{
    if (tot <= 1)
        return 0;
    /* envyu arp.c pick(), over the held chord and its octave copies. */
    u32 q = k % tot;
    if (mode == ARPM_CONVERGE)
        return q & 1 ? tot - 1 - q / 2 : q / 2;
    if (mode == ARPM_DIVERGE) {
        u32 mid = (tot - 1) / 2;
        return q & 1 ? mid + (q + 1) / 2 : mid - q / 2;
    }
    if (mode == ARPM_PINKY)
        return k & 1 ? tot - 1 : k / 2 % (tot - 1);
    u32 len = 2 * tot - 2, i = k % len;
    return mode == ARPM_RANDOM ? r % tot : mode == ARPM_UPDOWN ? (i < tot ? i : len - i) : mode ? tot - 1 - q : q;
}

/* the channel's arp (its held notes), 0 none */
static const struct arp *arp_of(const struct mfx *x, u32 ch)
{
    const struct arp *a = 0;
    for (u32 s = 0; s < SLOTS; s++)
        if (x->a[s].n && (ch & 0x20 ? x->a[s].ch == ch : !(x->a[s].ch & 0x20) && (x->a[s].ch & 15) == ch))
            a = &x->a[s];
    return a;
}

int cfw_arp_enabled(u32 ch)
{
    struct mfx *x = mx();
    if (x && ch < 35 && (cfg(ch) & F_ARP)) {
        if (arp_of(x, ch))
            return 1;
        for (u32 i = 0; i < SLOTS; i++)
            if (!x->a[i].n)
                return 1;
    }
    return 0;
}


#if MFX_CORE
static const u8 rate_t[7] = {3, 4, 6, 8, 12, 24, 48}; /* in 24ths of a beat */

/* ---- the audio interrupt (and stock's MIDI calls, including transport with IRQs enabled) ----------------------------------- */

/* ch: the channel | output << 4 */
static void out(struct mfx *x, u32 ch, u32 note, u32 vel, int on)
{
    u32 m[2] = {on ? MSG_ON : MSG_OFF, (ch & 15) | note << 16 | vel << 24}, p = ch >> 4;
    x->send[p](x->dev[p], m);
}

/* The scene engine bypasses permanent channel effects on its own sends. */
void cfw_jam_send(u32 ch, u32 type, u32 note, u32 vel)
{
    struct mfx *x = mx();
    u32 p = ch >> 4;
    if (x && p < 3 && x->dev[p] && x->send[p]) {
        u32 m[2] = {type, (ch & 15) | note << 16 | vel << 24};
#ifdef SYNTH_MFX
        if (ch == 32 && type == MSG_CC && note == 105)
            cfw_macro_word(x->dev[p], m[1]); /* supersedes a pending return */
#endif
        x->send[p](x->dev[p], m);
    }
}

/* a repeat: its note on at due, its off len later; both queued or neither (full: that repeat is dropped) */
static void later(struct mfx *x, u32 due, u32 len, u32 ch, u32 note, u32 vel)
{
    u32 f[2], n = 0;
    for (u32 i = 0; i < EVENTS && n < 2; i++)
        if (!x->ev[i].ch)
            f[n++] = i;
    if (n != 2 && !(cfw_ram.meter.epoch & 1))
        return;
    /* A main-loop caller can be preempted by audio during the search.
     * Publish the pair together, or drop it if either slot was claimed. */
    u32 mask;
    __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(mask)::"memory");
    if (n == 2 && !x->ev[f[0]].ch && !x->ev[f[1]].ch)
        for (u32 k = 0; k < 2; k++) {
            x->ev[f[k]].due = due + k * len;
            x->ev[f[k]].note = (u8)note;
            x->ev[f[k]].vel = (u8)(k ? 0 : vel);
            x->ev[f[k]].off = (u8)(k ? 0 : f[1] + 1);
            x->ev[f[k]].ch = (u8)(ch + 1);
        }
    else if ((cfw_ram.meter.epoch & 1) && cfw_ram.meter.drops < 10000)
        cfw_ram.meter.drops++; /* one rejected pair, including a slot lost to preemption */
    __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
}

/* a note on: played, and its repeats queued when the channel echoes */
static void play(struct mfx *x, u32 ch, u32 note, u32 vel, u32 c)
{
    out(x, ch, note, vel, 1);
    if (!(c & F_ECHO))
        return;
    u32 t = (fld(c, ECHO_TIME) + 1) * x->beat / 4, v = vel;
    s32 n = (s32)note;
    u32 fade = fld(c, ECHO_FADE), pitch = fld(c, ECHO_PITCH);
    for (u32 k = 1; k <= fld(c, ECHO_COUNT) + 1; k++) {
        v = echo_vel(fade, pitch, v);
        n += echo_delta(pitch, k);
        if (!v || n < 0 || n > 127)
            break;
        later(x, x->now + k * t, t / 2, ch, (u32)n, v);
    }
}

static void stop_note(struct mfx *x, struct arp *a)
{
    if (a->sound >= 0) {
        u32 note = (u32)a->sound, ch = a->ch, count = 1u + a->deferred;
        a->sound = -1;
        a->deferred = 0;
        while (count--)
            out(x, ch, note, 0, 0);
    }
}

static void step(struct mfx *x, struct arp *a)
{
    u32 c = cfg(a->ch), tot = a->n * (fld(c, ARP_OCT) + 1), k = a->pos++, i;
    u32 mode = fld(c, ARP_MODE);
    stop_note(x, a);
    if (mode == ARPM_RANDOM)
        x->rnd = x->rnd * 1664525u + 1013904223u;
    i = cfw_arp_at(mode, k, tot, x->rnd >> 16);
    u32 note = a->note[i % a->n] + 12 * (i / a->n);
    if (note > 127)
        note = 127;
    a->sound = (s16)note;
    play(x, a->ch, note, a->v[i % a->n], c);
    a->off_at = x->now + (fld(c, ARP_GATE) + 1) * (x->beat * rate_t[fld(c, ARP_RATE)] / 24) / 10;
}

/* An incoming On always cancels the previous claim on this key, even if a
 * later stage consumes the attack. For an unmatched Off, consume one claim
 * only. A queued On does not qualify: the corresponding Off becomes active
 * only when that On has actually fired. Keep the queue capacity unchanged.
 * We never delay an ordinary release without this evidence from Stop. */
enum key_action { RETRIGGER, RELEASE, ALREADY_DEFERRED, EXPIRY };
static int interrupted_key(struct mfx *x, u32 ch, u32 note, enum key_action action)
{
    u32 mask;
    int taken = 0;
    __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(mask)::"memory");
    for (u32 i = 0; i < CLAIMS; i++) {
        struct stopped_arp *a = &x->stopped[i];
        if (!a->n || a->ch != ch)
            continue;
        for (u32 k = a->n; k; ) {
            if (a->note[--k] != note)
                continue;
            a->note[k] = a->note[--a->n];
            if (!a->n)
                x->interrupted &= ~(1u << i);
            if (action == RETRIGGER)
                continue;
            if (action == ALREADY_DEFERRED)
                goto done;
            goto attach;
        }
    }
    /* A verified stock gate can also outlive Echo alone, an evicted
     * claim or its timeout. The channel must still be stopped. */
    if (action != EXPIRY)
        goto done;
attach:
    {
        /* Only one sounding repeat owns these releases. Choose the
         * earliest matching end even with fragmented queue slots. */
        u32 best = EVENTS;
        for (u32 j = 0; j < EVENTS; j++)
            if (x->ev[j].ch == ch + 1 && x->ev[j].note == note && !x->ev[j].off && x->ev[j].vel &&
                (best == EVENTS || (s32)(x->ev[j].due - x->ev[best].due) < 0))
                best = j;
        if (best < EVENTS && x->ev[best].vel <= HELD) {
            x->ev[best].vel++;
            taken = 1;
        } else if (best == EVENTS) {
            /* No echo, but a different held key may be playing this
             * octave. Attach releases to this gate, never a future one. */
            for (u32 j = 0; j < SLOTS; j++) {
                struct arp *arp = &x->a[j];
                if (arp->n && arp->ch == ch && arp->sound == (s16)note && arp->deferred < HELD) {
                    arp->deferred++;
                    taken = 1;
                    break;
                }
            }
        }
    }
done:
    __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
    return taken;
}

/* CC123 on one output/channel. later() always places an On before its Off in slot order.
 * Drop both if the On has not fired. A remaining Off belongs to a sounding repeat:
 * release it now, so it cannot cut a new note of the same pitch after a quick restart. */
static void all_notes_off(struct mfx *x, u32 ch)
{
    /* Transport Stop also comes from the main loop, with audio interrupts enabled.
     * Only detach events under PRIMASK. Never call a MIDI driver inside this section. */
    struct { u8 pitch, count; } notes[EVENTS + SLOTS];
    u32 count = 0, mask;
    __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(mask)::"memory");
    x->stopped_on[ch >> 4] |= 1u << (ch & 15);
    for (u32 i = 0; i < EVENTS; i++)
        if (x->ev[i].ch == ch + 1) {
            u32 off = x->ev[i].off;
            x->ev[i].ch = 0;
            if (off)
                x->ev[off - 1].ch = 0;
            else if (x->ev[i].vel) {
                notes[count].pitch = x->ev[i].note;
                notes[count++].count = x->ev[i].vel;
            }
        }
    for (u32 i = 0; i < SLOTS; i++)
        if (x->a[i].n && x->a[i].ch == ch) {
            /* Arp slots are reused across outputs. Prefer free storage,
             * then evict the oldest group, never an already scheduled Off. */
            u32 slot = 0;
            for (u32 j = 0; j < CLAIMS; j++) {
                if (!x->stopped[j].n) {
                    slot = j;
                    break;
                }
                if (x->stopped[j].left < x->stopped[slot].left)
                    slot = j;
            }
            struct stopped_arp *a = &x->stopped[slot];
            a->left = STOP_BLOCKS;
            a->ch = (u8)ch;
            a->n = x->a[i].n;
            for (u32 j = 0; j < a->n; j++)
                a->note[j] = x->a[i].note[j];
            x->interrupted |= 1u << slot;
            if (x->a[i].sound >= 0) {
                notes[count].pitch = (u8)x->a[i].sound;
                notes[count++].count = (u8)(1 + x->a[i].deferred);
                x->a[i].deferred = 0;
            }
            x->a[i].sound = -1;
            x->a[i].n = 0;
        }
    __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
    for (u32 i = 0; i < count; i++)
        for (u32 n = notes[i].count; n; n--)
            out(x, ch, notes[i].pitch, 0, 0);
}

/* a MIDI output (dev, its stock handler send) got a message: 1 = taken (the effect plays it) */
int cfw_mfx_msg(void *dev, const u32 *m, u32 (*send)(void *, const u32 *), u32 flags)
{
    struct mfx *x = mx();
    u32 type = m[0], synth = flags & MFX_SYNTH;
    if (!x)
        return 0;
    if (type == MSG_CC && ((m[1] >> 16) & 255) == 123) {
        cfw_jam_stop();
        u32 port = synth ? 2u : x->dev[0] != dev;
        if (x->dev[port] == dev)
            all_notes_off(x, (m[1] & 15) | port << 4);
        return 0; /* pass the original CC through, without registering a new output */
    }
    if (type == MSG_CC && !synth) {
        u32 port = x->dev[0] && x->dev[0] != dev;
        x->dev[port] = dev;
        x->send[port] = send;
        cfw_jam_cc((m[1] & 15) | port << 4, m[1] >> 16 & 127, m[1] >> 24 & 127);
        return 0;
    }
    if (type != MSG_ON && type != MSG_OFF)
        return 0;
    u32 p = synth ? 2u : x->dev[0] && x->dev[0] != dev, ch = (m[1] & 15) | p << 4, note = m[1] >> 16 & 0x7f,
        vel = m[1] >> 24 & 0x7f, c = cfg(ch); /* (ch: the channel | its output << 4; the synths: 0x20 | synth) */
    x->dev[p] = dev, x->send[p] = send;
    if (type == MSG_ON && !vel)
        type = MSG_OFF;
    if (type == MSG_OFF) {
        struct jam *keys = cfw_jam_state();
        if (!synth && keys && keys->key_phase == 1 && keys->key_ch == ch && !(c & (F_ARP | F_ECHO)) &&
            keys->key_note == note && !keys->source && !keys->key_abort && (u32)(fw_millis - keys->key_time) < 24)
            keys->key_phase = 2;
        cfw_loop_off(keys, ch, note, x->now);
    }
    if (type == MSG_ON) {
        if (x->interrupted)
            interrupted_key(x, ch, note, RETRIGGER);
        struct jam *j = cfw_jam_state();
        if (j && !synth && (ch & 15) == 15)
            cfw_reply_conflict(j, p);
        /* Only the first physical key can establish the reply route. */
        if (j && j->key_ch == 254 && j->source >= 9 && j->source <= NUM_TRACKS && !j->grid_pitch && j->key_reply && j->key_note == note)
            j->key_ch = !synth && !(c & (F_ARP | F_ECHO)) && (u32)(fw_millis - j->key_time) < 24 ? (u8)ch : 255;
        if (j && j->source >= 9 && j->source <= NUM_TRACKS) {
            if (j->grid_pitch)
                x->stopped_on[p] &= ~(1u << (ch & 15));
            /* Hits advances once. A second voice disqualifies a Phrase leader. */
            j->attacked = j->attacked ? 2 : 1;
        }
    }
    if (cfw_art_msg(ch, note, type == MSG_ON ? vel : 0, x->now))
        return 1;
    if (type == MSG_ON)
        cfw_jam_route(ch, note, c & F_ARP ? 0 : vel, x->now, x->beat);
    if (type == MSG_ON && !(c & F_ARP)) {
        if (!(c & F_ECHO))
            return 0;
        play(x, ch, note, vel, c);
        return 1;
    }
    /* A last-key lift makes this slot available to the audio callback.
     * Keep lookup and mutation together. Detach the sounding note and
     * all its releases before exposing the empty slot. */
    u32 mask;
    __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(mask)::"memory");
    struct arp *a = 0, *f = 0;
    for (u32 s = 0; s < SLOTS; s++) {
        if (x->a[s].n && x->a[s].ch == ch)
            a = &x->a[s];
        if (!x->a[s].n && !f)
            f = &x->a[s];
    }
    if (type == MSG_OFF) { /* let go: out of the arp's held notes (the last one stops it); a note the arp never took (held
                      * before it was on, or no slot was free) is stock's to end */
        u32 j = 0, n = a ? a->n : 0;
        for (u32 i = 0; i < n; i++)
            if (i != j || a->note[i] != note) /* one Off per On, including unisons */
                a->note[j] = a->note[i], a->v[j] = a->v[i], j++;
        if (j == n) {
            __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
            /* Remaining ticks, message[2], device, original step, scratch.
             * A standalone MIDI message ends at m[1]. */
            u32 step = (flags & MFX_EXPIRY) && m[2] == (u32)dev + (synth ? 8 : 0) ? m[3] : 0;
            int deferred = cfw_art_defer(ch, note, step);
            int late = step && (x->stopped_on[p] >> (ch & 15) & 1);
            if ((x->interrupted || late) &&
                interrupted_key(x, ch, note, deferred ? ALREADY_DEFERRED : late ? EXPIRY : RELEASE))
                return 1;
            return deferred;
        }
        a->n = (u8)j;
        s32 sound = j ? -1 : a->sound;
        u32 count = 1u + a->deferred;
        if (!j) {
            a->sound = -1;
            a->deferred = 0;
        }
        __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
        if (sound >= 0)
            while (count--)
                out(x, ch, (u32)sound, 0, 0);
        return 1;
    }
    if (!a) { /* a new arp: its first note on the next tick (a chord's notes all arrive in the same block) */
        if (!(a = f)) {
            __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
            return 0; /* every slot busy: the note as it is */
        }
        a->ch = (u8)ch, a->n = 0, a->deferred = 0, a->pos = 0, a->phase = 0, a->sound = -1;
    }
    u32 i = a->n;
    if (i < HELD) {
        while (i && a->note[i - 1] > note) /* sorted, low to high */
            a->note[i] = a->note[i - 1], a->v[i] = a->v[i - 1], i--;
        a->note[i] = (u8)note, a->v[i] = (u8)vel;
        a->n++;
    }
    __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
    return 1;
}

/* Keep dispatch out of the four-way unrolled queue scan. */
static __attribute__((noinline)) void fire(struct mfx *x, u32 i)
{
    u32 off = x->ev[i].off, ch = x->ev[i].ch - 1u, note = x->ev[i].note;
    if (off) {
        x->ev[off - 1].vel = 1;
        out(x, ch, note, x->ev[i].vel, 1);
    } else {
        /* Preserve one Off per interrupted unison as well as the
         * echo's own Off. Generated releases use velocity zero. */
        for (u32 n = x->ev[i].vel; n; n--)
            out(x, ch, note, 0, 0);
    }
    x->ev[i].ch = 0;
}

void cfw_mfx_tick(void)
{
    struct mfx *x = mx();
    if (!x)
        return;
    u32 now = x->now += AUDIO_BLOCK;
    cfw_jam_audio(now, x->beat);
    if (!(x->dev[0] || x->dev[2]))
        return;
    if (x->interrupted)
        for (u32 i = 0; i < CLAIMS; i++)
            if (x->stopped[i].n && !--x->stopped[i].left) {
                x->stopped[i].n = 0;
                x->interrupted &= ~(1u << i);
            }
#pragma clang loop unroll_count(4)
    for (u32 i = 0; i < EVENTS; i++)
        if (x->ev[i].ch && (s32)(now - x->ev[i].due) >= 0)
            fire(x, i);
    for (u32 s = 0; s < SLOTS; s++) {
        struct arp *a = &x->a[s];
        if (!a->n)
            continue;
        u32 c = cfg(a->ch);
        if (!(c & F_ARP)) { /* switched off while held: it stops (the notes' offs go on to stock) */
            stop_note(x, a);
            a->n = 0;
            continue;
        }
        if (a->sound >= 0 && (s32)(now - a->off_at) >= 0)
            stop_note(x, a);
        u32 len = x->beat * rate_t[fld(c, ARP_RATE)] / 24;
        if (!a->pos) /* just started (cfw_mfx_msg: phase 0) */
            step(x, a);
        else if ((a->phase += AUDIO_BLOCK) >= len) /* (a step shortened by the rate or tempo: one step, not a burst) */
            a->phase = a->phase - len < len ? a->phase - len : 0, step(x, a);
    }
}

/* ---- the Shift layer of a MIDI track's Repeat page (pages.c; user, 2026-12-01) ------------------------------------
 * Shift held: ARP and ECHO, each a card with its settings in a line (or Off) and a small picture. Shift + top / bottom
 * key: that effect's editor (the picture, the ON chip, four boxes), like the FX page's Reverb / Delay editors: the
 * encoder moves along the rows (ON first), a click edits the row (on ON: flips it), turning changes it; a click or Back
 * stops editing. On the Echo preset a click loads the choice and Back cancels it. Back again or the same key
 * returns to the page. The track's channel (its trigs' Device) picks the settings. */

int cfw_mfx_open(void)
{
    struct mfx *x = mx();
    return x ? x->ed : 0;
}

void cfw_mfx_close(void)
{
    struct mfx *x = mx();
    if (x)
        x->ed = 0, x->edit = 0;
}

static void set(u32 ch, u32 c)
{
    u32 *p = slot_of(ch);
    if (p)
        *p = c, cfw_mod_touch();
}

int cfw_mfx_input(u32 ch, u32 kind, u32 id, u32 val)
{
    struct mfx *x = mx();
    if (!x)
        return 0;
    u32 c = cfg(ch);
    if (kind == IN_ENC || (kind == IN_KNOB && id == 13 && x->ed && x->sel)) { /* knob 13 (the page's): the highlighted
                                                                              * row's value (the control rules) */
        s32 d = (s32)val, r = (s32)x->sel + d;
        if (kind == IN_ENC && !x->edit) {
            s32 end = x->ed == ED_ECHO ? ECHO_PRESET : 4;
            x->sel = (u8)(r < 0 ? 0 : r > end ? end : r);
        } else if (x->sel == ECHO_PRESET) {
            /* Browse without replacing four custom values until Click. Back cancels. */
            if (x->ed == ED_ECHO && x->edit && d) {
                s32 next = (x->pending == 3 ? 0 : (s32)x->pending) + d;
                x->pending = (u8)(next < 0 ? 0 : next > 2 ? 2 : next);
            }
        } else if (x->ed && x->sel && x->sel <= 4) {
            u32 b = (x->ed - 1u) * 4u + x->sel - 1u;
            s32 n = (s32)f_n[b], v = (s32)fld(c, b);
            /* Swell sits just below zero attenuation on the dial. */
            if (b == ECHO_FADE)
                v = (v + 1) % n;
            v += d;
            v = v < 0 ? 0 : v >= n ? n - 1 : v;
            if (b == ECHO_FADE)
                v = v ? v - 1 : (s32)SWELL;
            u32 m = fmask(b) << f_sh[b];
            if (b == ARP_MODE)
                c = (c & ~MODE_HIGH) | (v >= 4 ? MODE_HIGH : 0);
            set(ch, (c & ~m) | (((u32)v << f_sh[b]) & m));
        }
        return 1;
    }
    if (kind != IN_KEY)
        return kind == IN_KNOB; /* knobs: nothing while the editor is up; pads: stock's (a held pad is what the arp plays) */
    if (id != BTN_TOP && id != BTN_BOT && id != BTN_CLICK && id != BTN_BACK)
        return 0; /* a key whose press is stock's: its release and hold too (Shift's above all) */
    if (val != IN_PRESS)
        return 1;
    if (id == BTN_TOP || id == BTN_BOT) {
        u8 e = id == BTN_BOT ? 2 : 1;
        x->ed = x->ed == e ? 0 : e, x->sel = 0, x->edit = 0;
    } else if (id == BTN_CLICK && !x->sel) {
        set(ch, c ^ (x->ed == ED_ECHO ? F_ECHO : F_ARP));
    } else if (id == BTN_CLICK) {
        if (x->ed == ED_ECHO && x->sel == ECHO_PRESET) {
            if (!x->edit)
                x->pending = (u8)preset_of(c);
            else if (x->pending < 3 && x->pending != preset_of(c))
                set(ch, (c & ~ECHO_MASK) | (u32)presets[x->pending] << 13);
        }
        x->edit = !x->edit;
    } else if (x->edit) { /* Back: done editing, then the editor */
        x->edit = 0;
    } else {
        x->ed = 0;
    }
    return 1;
}

/* what the page shows changed: the settings, the editor's rows, the held notes */
u32 cfw_mfx_key(u32 ch)
{
    struct mfx *x = mx();
    if (!x)
        return 0;
    const struct arp *a = arp_of(x, ch);
    u32 h = cfg(ch) ^ (u32)x->ed << 1 ^ (u32)x->sel << 3 ^ (u32)x->edit << 6 ^ ch << 7;
    if (x->edit && x->sel == ECHO_PRESET)
        h ^= (u32)x->pending << 16;
    return a ? ui_fnv(h ^ a->n, a->note, a->n) : h;
}

/* main loop: the clock's beat from the tempo */
void cfw_mfx_main(void *app)
{
    struct mfx *x = cfw_ram.mfx;
    if (!x) {
#ifdef MFX_STATE
        x = (struct mfx *)MFX_STATE;
#else
        x = cfw_state_new(sizeof *x); /* (the Play+: the pool arena, hooks.c) */
        if (!x)
            return;
#endif
        cfw_zero(x, sizeof *x);
        cfw_ram.mfx = x;
        __asm__ volatile("dmb" ::: "memory");
        x->magic = MFX_MAGIC;
    }
    if (x->magic != MFX_MAGIC)
        return;
    void *proj = PTR((char *)app + APP_PATMGR, PM_PROJECT);
    float bpm = cfw_ptr_ok(proj) ? AT(proj, PROJ_TEMPO, float) : 120.0f;
    x->beat = (u32)(2646000.0f / (bpm > 20.0f && bpm < 400.0f ? bpm : 120.0f)); /* 44100 x 60 / bpm */
}

#endif /* MFX_CORE */

#if MFX_DRAW
/* the piano roll in x0..x1, y0..y1: what is held (the arp's notes, else C E G), faint; on top what the effect makes of
 * it, 16 steps */
static void roll(const struct mfx *x, u32 ch, u32 c, u32 fx, int x0, int y0, int x1, int y1)
{
    static const u8 demo[3] = {0, 4, 7};
    const struct arp *a = arp_of(x, ch);
    /* Read the count once after lookup. A release interrupt can empty the slot. */
    u32 n = a ? *(const volatile u8 *)&a->n : 0;
    if (!n || n > HELD)
        a = 0, n = 3;
    u32 on = c >> fx & 1, lo = a && !fx ? a->note[0] : 60, cw = (u32)(x1 - x0 - 4) / 16;
    int sc = fx ? 1 : (int)fld(c, ARP_OCT) + 1; /* (the held notes on the steps' scale, both kept in the box) */
#define ROLL_Y(nt) ({ int y_ = y1 - 8 - (int)((nt) - lo) * 3 / sc; y_ < y0 + 4 ? y0 + 4 : y_ > y1 - 4 ? y1 - 4 : y_; })
    for (u32 i = 0; i < n && !fx; i++) {
        int y = ROLL_Y(a ? a->note[i] : 60 + demo[i]);
        ui_rect(UI_GRID, x0 + 2, y, x1 - 2, y + 2, 1);
    }
    u32 fade = fld(c, ECHO_FADE), pitch = fld(c, ECHO_PITCH), vel = fade == SWELL ? 48 : 100;
    s32 echo = 60;
    for (u32 k = 0; k < 16; k++) {
        u32 note, ht = 4;
        if (fx) { /* one note and its repeats, height follows velocity */
            u32 t = fld(c, ECHO_TIME) + 1, r = k / t;
            if (k % t || r > fld(c, ECHO_COUNT) + 1)
                continue;
            if (r) {
                echo += echo_delta(pitch, r);
                vel = echo_vel(fade, pitch, vel);
                if (!vel || echo < 0 || echo > 127)
                    break;
            }
            note = (u32)echo;
            ht = 2 + vel / 12;
        } else {
            u32 tot = n * (fld(c, ARP_OCT) + 1), i = cfw_arp_at(fld(c, ARP_MODE), k, tot, k * 7 + 3);
            note = (a ? a->note[i % n] : 60 + demo[i % n]) + 12 * (i / n);
        }
        int y = ROLL_Y(note);
        ui_rect(on ? ACC : UI_DIM, x0 + 2 + (int)(k * cw), y - (int)ht / 2, x0 + (int)((k + 1) * cw) - 1, y + 2, 1);
    }
#undef ROLL_Y
}

static const char *const lab[8] = {"MODE", "RATE", "OCT", "GATE", "COUNT", "TIME", "FADE", "PITCH"};
static const char *const mode[7] = {"Up", "Down", "Up/Dn", "Rnd", "Conv", "Div", "Pinky"};
static const char *const rate[7] = {"1/32", "1/16T", "1/16", "1/8T", "1/8", "1/4", "1/2"};

/* setting f's value text (its unit apart) */
static const char *val_of(u32 c, u32 f, char *q)
{
    u32 v = fld(c, f);
    if (f == 0)
        return v == ARPM_CONVERGE ? "Converge" : v == ARPM_DIVERGE ? "Diverge" : mode[v];
    if (f == 1)
        return rate[v];
    if (f == ECHO_FADE && v == SWELL)
        return "Swell";
    if (f == ECHO_PITCH && v == OCT_PP)
        return "Oct PP";
    char *p = q;
    if (f == 7)
        *p++ = v < 12 ? '-' : '+', v = v < 12 ? 12 - v : v - 12;
    p = cfw_put_uint(p, f == 3 ? (v + 1) * 10 : f == 6 ? v * 10 : f == 7 ? v : v + 1);
    *(f == ECHO_TIME ? cfw_put_str(p, "/16") : p) = 0;
    return q;
}

int cfw_mfx_draw(u32 ch)
{
    struct mfx *x = mx();
    if (!x)
        return 0;
    u32 c = cfg(ch);
    char b[4][17]; /* use the short mode names in the summary beside the roll */
    static const char *const names[4] = {"Default", "Oct PingPong", "Swell", "Custom"};
    int pending = x->ed == ED_ECHO && x->sel == ECHO_PRESET && x->edit && x->pending < 3;
    if (pending)
        c = (c & ~ECHO_MASK) | (u32)presets[x->pending] << 13;
    u32 style = preset_of(c);
    if (!x->ed) { /* the Shift layer: a card per effect */
        for (u32 k = 0; k < 2; k++) {
            const int x0 = UI_LKEY_W + 3, x1 = 316, y = k ? 122 : 28, h = 90;
            u32 on = c >> k & 1;
            char *p = b[0];
            ui_rect(UI_CARD, x0, y, x1, y + h, 4);
            ui_text(x0 + 8, y + 6, UI_S, UI_SUB, 0, k ? "ECHO" : "ARP");
            if (!on)
                p = cfw_put_str(p, "Off");
            else if (!k) /* Up 1/16 x2 */
                p = cfw_put_str(cfw_put_str(cfw_put_str(cfw_put_str(p, mode[fld(c, ARP_MODE)]), " "), rate[fld(c, ARP_RATE)]), " x"),
                p = cfw_put_uint(p, fld(c, ARP_OCT) + 1);
            else if (style == 1 || style == 2)
                p = cfw_put_str(p, names[style]);
            else /* 4 x 3/16 */
                p = cfw_put_str(cfw_put_uint(p, fld(c, ECHO_COUNT) + 1), " x "), p = cfw_put_uint(p, fld(c, ECHO_TIME) + 1),
                p = cfw_put_str(p, "/16");
            *p = 0;
            int rx = x1 - 14 - ui_text_w(UI_L, b[0]); /* the roll ends before the summary ("Up/Dn 1/16T x4": 150 px) */
            roll(x, ch, c, k, x0 + 4, y + 22, rx < x0 + 180 ? rx : x0 + 180, y + h - 2);
            ui_text(x1 - 8, y + h - (int)ui_font_h(UI_L) - 6, UI_L, on ? UI_TEXT : UI_DIM, OPT_RIGHTX, b[0]);
        }
        ui_leftkeys("ARP", "ECHO", 2, ACC);
        return 1;
    }
    u32 fx = x->ed - 1u, on = c >> fx & 1;
    const char *nm = fx ? "ECHO" : "ARP", *val[4], *unit[4];
    *cfw_put_uint(cfw_put_str(b[0], ch & 0x20 ? "Synth " : "Channel "), (ch & 15) + 1u) = 0;
    ui_text(RX0, 26, UI_M, UI_TEXT, 0, nm);
    ui_text(RX0 + ui_text_w(UI_M, nm) + 8, 29, UI_S, UI_SUB, 0, b[0]);
    if (fx) {
        int active = x->sel == ECHO_PRESET;
        if (active && !x->edit)
            ui_rect(ui_shade(ACC, 200), 161, 24, 164 + ui_text_w(UI_S, names[style]) + 15, 45, 4);
        ui_chip(164, 27, UI_S, active ? (x->edit ? 0 : ACC) : UI_SUB,
                active ? (x->edit ? ACC : UI_CELL) : UI_CARD, names[style]);
    }
    if (!x->sel) /* the ON row */
        ui_rect(ui_shade(ACC, 200), RX1 - 40, 24, RX1 + 2, 45, 4);
    const char *os = on ? "ON" : "OFF"; /* centred in the row's frame (ui_chip: the text + 12) */
    ui_chip(RX1 - 19 - (ui_text_w(UI_S, os) + 12) / 2, 27, UI_S, on ? 0 : UI_SUB, on ? ACC : UI_CELL, os);
    ui_rect(UI_CARD, RX0, RY0, RX1, RY1, 4);
    roll(x, ch, c, fx, RX0, RY0, RX1, RY1);
    if (pending)
        ui_text(RX1 - 8, RY0 + 5, UI_S, ACC, OPT_RIGHTX, "Click to load");
    for (u32 i = 0; i < 4; i++) {
        u32 f = fx * 4 + i;
        val[i] = val_of(c, f, b[i]);
        unit[i] = f == 3 || (f == ECHO_FADE && fld(c, f) != SWELL) ? "%" : "";
    }
    cfw_v3_boxes(lab + fx * 4, val, unit, x->sel && x->sel <= 4 ? (s32)(x->sel - 1u) | (x->edit ? V3_EDIT : 0) : -1, ACC, 4);
    ui_leftkeys("ARP", "ECHO", fx, ACC);
    return 1;
}
#endif /* MFX_DRAW */
