/* Adapted from play-envyu f82b95f, fw/slview.c (sv_scan_start, sv_scan_run, sv_beat_pick).
 * Copyright (c) 2026 play-envyu contributors. MIT, see ../licenses/play-envyu-LICENSE.txt.
 * Keep the attack envelope, onset refinement and 16 sensitivity levels. Analyse both channels
 * without phase cancellation. Bound work per UI tick and retain only the strongest 31 cuts. */
#include "beat.h"

static uint32_t magnitude(int x) { return x < 0 ? (uint32_t)-x : (uint32_t)x; }

static void keep(struct beat_scan *s)
{
    uint32_t p = s->pending, k = s->count;
    if (s->strength > s->maximum)
        s->maximum = s->strength;
    if (!p || p >= 32767 || (k && p <= s->pos[k - 1]))
        return;
    if (k == BEAT_SLICES - 1) {
        uint32_t weak = 0;
        for (uint32_t j = 1; j < k; j++)
            if (s->peak[j] <= s->peak[weak])
                weak = j;
        if (s->strength <= s->peak[weak])
            return;
        for (uint32_t j = weak; j + 1 < k; j++) {
            s->peak[j] = s->peak[j + 1];
            s->pos[j] = s->pos[j + 1];
        }
        k--;
    }
    s->peak[k] = (uint16_t)s->strength;
    s->pos[k] = (uint16_t)p;
    s->count = k + 1;
}

int beat_scan_tick(struct beat_scan *s, const int16_t *left, const int16_t *right, uint32_t frames, uint32_t rate)
{
    uint32_t hop = rate / 172u;
    if (hop < 64)
        hop = 64;
    /* At most 2284 new frames per UI pass, even at 192 kHz. Include the last, partial window. */
    unsigned budget = rate < 48u * 1024 ? 8 : rate < 96u * 1024 ? 4 : 2;
    for (; budget && s->next < frames; budget--) {
        uint32_t start = s->next, end = frames - start < hop ? frames : start + hop;
        uint32_t sum = 0, dif = 0, pk = 0;
        int prev_a = 0, prev_b = 0;
        for (uint32_t i = start; i < end; i++) {
            int a = left[i], b = right[i];
            uint32_t amp = magnitude(a) >= magnitude(b) ? magnitude(a) : magnitude(b);
            sum += amp;
            if (i != start) {
                uint32_t da = magnitude(a - prev_a), db = magnitude(b - prev_b);
                dif += da > db ? da : db;
            }
            prev_a = a;
            prev_b = b;
            if (amp > pk)
                pk = amp;
        }
        s->next = end;
        uint32_t energy = (sum + 4 * dif) / (end - start) + pk / 4, env = s->envelope;
        s->envelope = energy > env ? energy : env - env / 8;
        uint32_t previous = s->prior;
        s->prior = pk;
        if (energy < 80 || energy <= env + env / 3)
            continue;
        /* Search only this window. A previous peak at least as loud as this
         * attack would otherwise pull the cut back into the previous tail.
         * Leave about 1 ms of lead-in after locating the new attack. */
        uint32_t f = start;
        uint32_t th = previous > pk / 4 ? previous : pk / 4;
        if (th >= pk)
            th = pk - 1;
        while (f < end && magnitude(left[f]) <= th && magnitude(right[f]) <= th)
            f++;
        f = f > hop / 6 ? f - hop / 6 : 0;
        if (s->strength && (f <= s->last || f - s->last < (rate + 39u) / 40u)) {
            if (pk > s->strength)
                s->strength = pk;
            continue;
        }
        if (s->strength)
            keep(s);
        s->strength = pk;
        s->last = f;
        s->pending = f <= rate / 40 ? 0 : (uint32_t)((float)f * 32767.0f / (float)frames);
    }
    if (s->next < frames)
        return 0;
    if (s->strength)
        keep(s);
    s->strength = 0;
    return 1;
}

void beat_pick(const struct beat_scan *s, uint32_t level, uint16_t *cuts)
{
    static const uint8_t percent[] = {90, 80, 70, 60, 50, 42, 35, 28, 22, 17, 13, 10, 7, 5, 3, 2};
    level = level < 1 ? 1 : level > 16 ? 16 : level;
    uint32_t threshold = s->maximum * percent[level - 1] / 100, n = 1;
    for (uint32_t i = 0; i < s->count; i++)
        if (s->peak[i] >= threshold)
            cuts[n++] = s->pos[i];
    cuts[0] = n > 1 ? (uint16_t)n : 0;
}

uint32_t beat_distinct(const struct beat_scan *s, uint32_t level, int direction, uint16_t *cuts)
{
    /* Thresholds are nested. At equal count the accepted positions are
     * identical, so there is no need to compare or copy the whole list. */
    uint32_t start = level, n = cuts[0];
    if (direction)
        for (unsigned i = 1; i < 16; i++) {
            level = ((level + (direction > 0 ? 0u : 14u)) & 15u) + 1;
            beat_pick(s, level, cuts);
            if (cuts[0] != n)
                return level;
        }
    return start;
}
