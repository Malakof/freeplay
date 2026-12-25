/* Per-step articulation. The MIDI bank's unused parameter 11 is a 16-bit
 * field. Only its load range changes (target.json), not its default. The high
 * byte distinguishes our locks from old data. Never touch sample End. */
#include "jam.h"
extern char fw_app_obj[];
#define ART_VALUE 20
#define ART_LOCK 8u /* bit 11, in STEP_MASK + 1 */
#define ART_TAG 0x4a
#define STRUM 20
static const char *const labels[] = {
    "ARP Off", "Up 1/16", "Down 1/16", "UpDown 1/16", "Random 1/16",
    "Up 1/32", "Down 1/32", "UpDown 1/32", "Random 1/32",
    "Up 1/8", "Down 1/8", "UpDown 1/8", "Random 1/8", "Up 1/16T", "Down 1/16T",
    "Up 2 Oct", "UpDown 2 Oct", "Converge", "Diverge", "Pinky", "Strum",
    "Up 1/4", "Down 1/4", "UpDown 1/4", "Random 1/4",
    "Up 1/2", "Down 1/2", "UpDown 1/2", "Random 1/2"
};
#define NART (sizeof labels / sizeof labels[0])

u32 cfw_art_of(const u8 *st)
{
    return (st[STEP_MASK + 1] & ART_LOCK) && st[ART_VALUE + 1] == ART_TAG && st[ART_VALUE] < NART ?
           st[ART_VALUE] : 0;
}

/* One held MIDI trig + Shift + Chord. A detent edits that trig only. */
int cfw_art_input(u32 slot, u32 id, u32 val)
{
    if ((slot != IN_KNOB && (slot != IN_TOUCH || val != IN_PRESS)) || id != 7 || !(cfw_ram.view.shift & 1))
        return 0;
    u8 *ctrl = (u8 *)fw_app_obj + APP_CTRL, *mode = PTR(ctrl, CTRL_MODE);
    if (!cfw_is_step_grid(mode) || !U8(mode, MODE_BANK) || U8(mode, 0x18))
        return 0;
    u32 pos = 128;
    for (u32 i = 0; i < 4; i++) {
        u32 word = U32(mode, MODE_PRESSED + i * 4);
        if (!word)
            continue;
        if (pos != 128 || (word & (word - 1)))
            return 0;
        pos = i * 32 + (u32)__builtin_ctz(word);
    }
    if (pos >= 128)
        return 0;
    u32 t = 8 + pos / 16, page = U32(ctrl, CTRL_TRACK_PAGE + t * 4);
    u8 *pv = PTR(ctrl + CTRL_SEL, SEL_PVIEW);
    if (!cfw_ptr_ok(pv) || page >= NUM_STEPS / 16)
        return 0;
    u8 *st = pv + BUF_STEP0 + t * BUF_TRACK_STRIDE + (16 * page + pos % 16) * BUF_STEP_SIZE;
    if (!cfw_step_on(st) || (st[STEP_MASK + 3] & (MASK_CXTL >> 24)))
        return 0;
    int old = (int)cfw_art_of(st);
    if (!old && (st[STEP_MASK + 1] & ART_LOCK) && (st[ART_VALUE] || st[ART_VALUE + 1])) {
        cfw_toast("Step slot in use");
        return 1;
    }
    if (slot == IN_TOUCH) {
        cfw_toast(labels[old]);
        return 1;
    }
    int next = old + (s32)val;
    next = next < 0 ? 0 : next >= (int)NART ? (int)NART - 1 : next;
    if (old != next) {
        cfw_edit_begin(ctrl, "Step ARP");
        cfw_edit_lock();
        st[ART_VALUE] = (u8)next;
        st[ART_VALUE + 1] = next ? ART_TAG : 0;
        st[STEP_MASK + 1] = (u8)((st[STEP_MASK + 1] & ~ART_LOCK) | (next ? ART_LOCK : 0));
        cfw_edit_unlock();
    }
    cfw_toast(labels[next]);
    return 1;
}

static void silence(struct jam_chord *a)
{
    for (u32 i = 0; i < a->n; i++)
        if (a->strum >> i & 1)
            cfw_jam_send(a->ch, 5, a->notes[i], 0);
    if (a->sound)
        cfw_jam_send(a->ch, 5, a->sound - 1u, 0);
    a->sound = a->strum = 0;
}

/* Collect stock's resolved chord, including transposition and scale. Never
 * manufacture note keys for the stock scheduler. It owns the input gates. */
int cfw_art_msg(u32 ch, u32 note, u32 vel, u32 now)
{
    struct jam *j = cfw_jam_state();
    if (!j)
        return 0;
    if (!vel) {
        /* Stock and live offs have no track ID. Observe, never absorb.
         * Account for the previous input gate before the replacement.
         * A main-loop Off can race the sequencer. No driver under PRIMASK. */
        u32 mask;
        __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(mask)::"memory");
        for (u32 pass = 0; pass < 2; pass++)
            for (u32 t = 0; t < 8; t++) {
                struct jam_chord *a = &j->chord[t];
                if ((pass ? !a->n : !a->pending) || (pass ? a->ch : a->previous) != ch)
                    continue;
                u8 *bits = pass ? &a->held : &a->pending;
                u8 *notes = pass ? a->notes : a->stale;
                for (u32 m = *bits; m; m &= m - 1) {
                    u32 i = (u32)__builtin_ctz(m);
                    if (notes[i] == note) {
                        if (pass || --a->count[i] == 0)
                            *bits &= (u8)~(1u << i);
                        goto done;
                    }
                }
            }
    done:
        __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
        return 0;
    }
    if (j->source < 9 || j->source > 16)
        return 0;
    u32 row = j->source - 9;
    struct jam_chord *a = &j->chord[row];
    if (j->first) {
        j->first = 0;
        silence(a);
        /* Multiple overlapping copies of the same chord can have more
         * than one pending gate per pitch. Keep eight distinct keys. */
        if (a->previous != a->ch)
            a->pending = 0;
        a->previous = a->ch;
        for (u32 m = a->n ? a->held : 0; m; m &= m - 1) {
            u8 key = a->notes[__builtin_ctz(m)];
            u32 i = 0;
            while (i < 8 && (!(a->pending >> i & 1) || a->stale[i] != key))
                i++;
            if (i == 8) {
                if (a->pending == 255)
                    continue;
                i = (u32)__builtin_ctz(255u ^ a->pending);
                a->pending |= (u8)(1u << i);
                a->stale[i] = key;
                a->count[i] = 0;
            }
            if (a->count[i] < 255)
                a->count[i]++;
        }
        if (!j->art) {
            a->n = 0;
            return 0;
        }
        a->ch = (u8)ch;
        a->started = a->due = now;
        a->style = j->art;
        a->n = a->held = a->pos = 0;
        a->vel = (u8)vel;
        j->dest[row] = (u8)(ch + 1);
    }
    if (!j->art || a->n >= 8 || a->ch != ch)
        return 0;
    u32 i = a->n++;
    a->held |= (u8)(1u << i);
    while (i && a->notes[i-1] > note) {
        a->notes[i] = a->notes[i-1];
        i--;
    }
    a->notes[i] = (u8)note;
    return 1;
}

static void advance(struct jam_chord *a, u32 now, u32 beat)
{
    u32 style = a->style, k = a->pos++;
    if (style == STRUM) {
        if (k < a->n) {
            a->strum |= (u8)(1u << k);
            cfw_jam_send(a->ch, 4, a->notes[k], a->vel);
            a->due = now + beat / 32;
        }
        return;
    }
    static const u8 rates[] = {24, 12, 48, 16};
    u32 rate = style >= 25 ? 192 : style >= 21 ? 96 : style >= 15 ? 24 : rates[(style - 1) / 4];
    u32 mode = style >= 17 && style <= 19 ? style - 13 : style == 15 ? 0 : style == 16 ? 2 : (style - 1) % 4;
    u32 n = a->n, span = (style == 15 || style == 16 || n == 1) ? 2*n : n;
    u32 idx = cfw_arp_at(mode, k, span, ((now ^ (k + 1)) * 2654435761u) >> 16);
    u32 note = a->notes[idx % n] + 12 * (idx / n);
    if (note > 127)
        note -= 12;
    silence(a);
    a->sound = (u8)(note + 1);
    cfw_jam_send(a->ch, 4, note, a->vel);
    u32 gap = beat * rate / 96;
    a->due = now + gap;
    a->off = now + gap * 3 / 5;
}

void cfw_art_tick(struct jam *j, u32 now, u32 beat)
{
    u32 stop = j->cancel;
    j->cancel = 0;
    for (u32 t = 0; t < 8; t++) {
        struct jam_chord *a = &j->chord[t];
        if (stop)
            a->pending = 0;
        if (!a->n)
            continue;
        if (stop || !a->held || now - a->started >= 32 * beat) {
            silence(a);
            a->n = 0;
            continue;
        }
        if (a->sound && (s32)(now - a->off) >= 0)
            silence(a);
        if ((s32)(now - a->due) >= 0 && (a->style != STRUM || a->pos < a->n))
            advance(a, now, beat);
    }
}
