/* One beat of sequencer history, frozen across Loop pad changes. Positions
 * use 96 ticks per quarter. Capture and playback run on the audio thread. */
#include "jam.h"
#define TICKS 96u
static const u8 lengths[] = {96, 72, 48, 24, 12, 8, 6, 3};
static const char *const names[] = {
    "Loop 1/4", "Loop 3/16", "Loop 1/8", "Loop 1/16", "Loop 1/32", "Loop 1/32T", "Loop 1/64", "Loop 1/128",
    "Reverse 1/4", "Reverse 3/16", "Reverse 1/8", "Reverse 1/16",
    "Reverse 1/32", "Reverse 1/32T", "Reverse 1/64", "Reverse 1/128"
};
const char *cfw_loop_name(u32 k) { return names[k & 15]; }

static void end(struct loop_note *n)
{
    if (n->on == 1)
        cfw_jam_send(n->ch, 5, n->note, 0);
    n->on = 0;
}

/* midifx advances now by exactly AUDIO_BLOCK on every tick. Even the
 * slowest accepted beat fits in 1034 blocks. Expire every tick so the
 * low 16 bits cannot alias an old loss when the block counter wraps. */
static u32 elapsed(struct jam *j, u32 row, u32 now)
{
    return (u16)(now / AUDIO_BLOCK - j->loop_gap_at[row]) * AUDIO_BLOCK;
}

void cfw_loop_record(struct jam *j, u32 ch, u32 note, u32 vel, u32 now, u32 beat)
{
    if (j->frozen || ch >= 48 || j->source < 9 || j->source > 16 || (j->mute >> (j->source - 9) & 1))
        return;
    /* Keep FIFO order for Off pairing, including simultaneous attacks.
     * Only the audio thread changes timestamps and rows. A live Off can
     * update duration during the search, so mask only the subsequent move. */
    u32 keep = j->loop_priority & ~j->mute, row = j->source - 9;
    u32 skip = 0;
    while (keep && beat && skip < JAM_HISTORY) {
        const struct loop_note *p = j->hist + (j->write + skip) % JAM_HISTORY;
        if (!p->vel || now - p->at > beat || !(keep >> p->row & 1))
            break;
        skip++;
    }
    if (skip == JAM_HISTORY) {
        if (!(keep >> row & 1)) {
            j->loop_gap_at[row] = (u16)(now / AUDIO_BLOCK);
            j->loop_gap |= (u8)(1u << row);
            return;
        }
        skip = 0; /* full of priority rows: keep their newest 32 */
    }
    struct loop_note *n = j->hist + (j->write + skip) % JAM_HISTORY;
    if (beat && n->vel && now - n->at <= beat &&
        (!(j->loop_gap >> n->row & 1) || now - n->at <= elapsed(j, n->row, now))) {
        j->loop_gap_at[n->row] = (u16)(n->at / AUDIO_BLOCK);
        j->loop_gap |= (u8)(1u << n->row);
    }
    u32 mask;
    __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(mask)::"memory");
    while (skip) {
        struct loop_note *older = j->hist + (j->write + --skip) % JAM_HISTORY;
        *n = *older;
        n = older;
    }
    n->at = now;
    n->duration = 0;
    n->ch = (u8)ch;
    n->note = (u8)note;
    n->vel = (u8)vel;
    n->row = (u8)row;
    j->write = (u8)((j->write + 1) % JAM_HISTORY);
    __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
}

void cfw_loop_off(struct jam *j, u32 ch, u32 note, u32 now)
{
    if (!j)
        return;
    /* A live Off may also arrive on the main thread. The audio thread
     * reuses duration for an absolute deadline once the buffer freezes. */
    u32 mask;
    __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(mask)::"memory");
    for (u32 i = 0; !j->frozen && i < JAM_HISTORY; i++) {
        struct loop_note *n = &j->hist[(j->write + i) % JAM_HISTORY];
        if (n->vel && n->ch == ch && n->note == note && !n->duration) {
            n->duration = now - n->at;
            break;
        }
    }
    __asm__ volatile("msr primask, %0" ::"r"(mask) : "memory");
}

static void capture(struct jam *j, u32 req, u32 now, u32 beat)
{
    u32 k = (req & 255) - 33, len = lengths[k & 7];
    j->loop_len = (u8)len;
    j->loop_rows = 0;
    if (!j->frozen)
        j->phase = 0;
    u32 latest = TICKS + 1, lo = len, hi = 0;
    for (u32 i = 0; i < JAM_HISTORY; i++) {
        struct loop_note *n = j->hist + i;
        if (!j->frozen) {
            u32 age = now - n->at;
            n->age = n->vel && age && age <= beat ? (u8)(1 + (age * TICKS - 1) / beat) : 0;
            n->gate = n->duration && n->duration <= beat ? (u8)(n->duration * TICKS / beat) : 0;
        }
        n->pos = 255;
        if (n->age && (req >> (8 + n->row) & 1) && n->age < latest)
            latest = n->age;
    }
    /* Always include the most recent selected attack, even for a short
     * cut pressed between steps. Keep its original phase modulo the cut. */
    for (u32 i = 0; i < JAM_HISTORY; i++) {
        struct loop_note *n = j->hist + i;
        if (!n->age || n->age - latest >= len || !(req >> (8 + n->row) & 1))
            continue;
        n->pos = (u8)((len - n->age % len) % len);
        if (n->pos < lo) lo = n->pos;
        if (n->pos > hi) hi = n->pos;
        j->loop_rows |= (u8)(1u << n->row);
    }
    if (k >= 8)
        for (u32 i = 0; i < JAM_HISTORY; i++) {
            struct loop_note *n = j->hist + i;
            if (n->pos != 255)
                n->pos = (u8)(lo + hi - n->pos);
        }
    /* Only the first pad captures. Switching cuts keeps the pad name.
     * A missing attack older than the requested cut does not shorten it. */
    u32 gaps = j->loop_gap & (req >> 8), cue = 0;
    if (!j->frozen) {
        if (!j->loop_rows)
            cue = LOOP_EMPTY;
        else
            for (u32 row = 0; gaps; row++, gaps >>= 1)
                if ((gaps & 1) && elapsed(j, row, now) * TICKS <= (latest + len - 1) * beat)
                    cue = LOOP_SHORT;
    }
    j->loop_cue = cue ? (u16)(LOOP_TAG(req) | cue) : 0;
    j->frozen = 1;
}

void cfw_loop_tick(struct jam *j, u32 req, u32 now, u32 beat)
{
    int loop = (req & 255) >= 33;
    for (u32 row = 0, gaps = j->loop_gap; gaps; row++, gaps >>= 1)
        if ((gaps & 1) && (!beat || elapsed(j, row, now) > beat))
            j->loop_gap &= (u8)~(1u << row);
    if (j->reset_history || (j->frozen && req != j->active)) {
        for (u32 i = 0; i < JAM_HISTORY; i++)
            end(j->hist + i);
        j->loop_rows = 0;
        if (j->reset_history || !loop) {
            for (u32 i = 0; i < JAM_HISTORY; i++)
                j->hist[i].vel = 0;
            /* The previous freeze did not record new attacks. */
            j->loop_gap = j->reset_history ? 0 : 255;
            for (u32 i = 0; i < 8; i++)
                j->loop_gap_at[i] = (u16)(now / AUDIO_BLOCK - 1);
            j->loop_cue = 0;
            j->frozen = j->reset_history = 0;
        }
    }
    if (!loop)
        return;
    u32 start = 0;
    for (u32 i = 0; i < JAM_HISTORY; i++) {
        struct loop_note *n = j->hist + i;
        if (n->on == 3)
            start = i;
        if (n->on == 1 && (!beat || (s32)(now - n->off) >= 0))
            end(n);
    }
    if (!beat)
        return;
    if (!j->frozen || req != j->active)
        capture(j, req, now, beat);
    /* One bounded pass per block. Keep a phase in tick-samples, including
     * the remainder at the loop boundary. End old voices before new Ons. */
    u32 period = j->loop_len * beat, from = j->phase % period;
    u32 advance = AUDIO_BLOCK * TICKS;
    /* 288 is the least common multiple of the eight lengths. */
    j->phase = (j->phase + advance) % (288 * beat);
    u32 budget[3] = {2, 2, 4};
    /* Start the next block at the first unsent attack. A fast cut
     * cannot keep spending every block on the same few voices. */
    u8 deferred = 3;
    for (u32 i = 0; i < JAM_HISTORY; i++) {
        struct loop_note *n = j->hist + (start + i) % JAM_HISTORY;
        if (n->pos == 255 || n->ch >= 48)
            continue;
        if (j->mute >> n->row & 1) {
            end(n);
            continue;
        }
        u32 pos = n->pos * beat;
        if (n->on < 2 && (pos < from ? period - from + pos : pos - from) >= advance)
            continue;
        end(n);
        if (!budget[n->ch >> 4]) {
            n->on = deferred;
            deferred = 2;
            continue;
        }
        u32 gate = n->gate && n->gate < j->loop_len ? n->gate : j->loop_len / 2;
        n->off = now + gate * beat / TICKS;
        n->on = 1;
        budget[n->ch >> 4]--;
        cfw_jam_send(n->ch, 4, n->note, n->vel);
    }
}
