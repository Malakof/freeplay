/* Native boundary and detector tests. See docs/beat-slicer.md for the sanitizer build. */
#include "beat.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int16_t l[200000], r[200000];
static uint16_t cuts[BEAT_SLICES];

static void clear(void)
{
    memset(l, 0, sizeof l);
    memset(r, 0, sizeof r);
}

static struct beat_scan scan(const int16_t *a, const int16_t *b, uint32_t frames, uint32_t rate)
{
    struct beat_scan s = {0};
    uint32_t hop = rate / 172;
    if (hop < 64)
        hop = 64;
    for (;;) {
        uint32_t prev = s.next;
        int done = beat_scan_tick(&s, a, b, frames, rate);
        assert(s.next <= frames && s.next - prev <= 8 * hop && s.next - prev <= 2284 && s.count < BEAT_SLICES);
        if (done)
            break;
        assert(s.next > prev);
    }
    assert(s.next == frames);
    uint16_t previous[BEAT_SLICES] = {0};
    for (unsigned level = 0; level <= 17; level++) {
        beat_pick(&s, level, cuts);
        assert(cuts[0] != 1 && cuts[0] <= BEAT_SLICES && cuts[0] >= previous[0]);
        unsigned j = 1;
        for (unsigned i = 1; i < cuts[0]; i++) {
            assert(cuts[i] > (i == 1 ? 0 : cuts[i - 1]) && cuts[i] < 32767);
            if (j < previous[0] && cuts[i] == previous[j])
                j++;
        }
        assert(j >= previous[0]); /* higher sensitivity never removes an earlier marker */
        memcpy(previous, cuts, sizeof previous);
    }
    for (unsigned level = 1; level <= 16; level++) {
        for (int dir = -1; dir <= 1; dir++) {
            uint16_t target[BEAT_SLICES] = {0};
            beat_pick(&s, level, cuts);
            unsigned expected = level;
            for (int i = 1; i <= 16; i++) {
                expected = 1 + ((int)level - 1 + 16 + dir * i) % 16;
                beat_pick(&s, expected, target);
                if (target[0] != cuts[0] || memcmp(cuts, target, target[0] * sizeof *cuts))
                    break;
            }
            assert(beat_distinct(&s, level, dir, cuts) == expected);
            assert(cuts[0] == target[0] && !memcmp(cuts, target, target[0] * sizeof *cuts));
        }
    }
    beat_pick(&s, 16, cuts); /* scan callers inspect the highest sensitivity */
    return s;
}

int main(void)
{
    scan(NULL, NULL, 0, 44100);
    assert(!cuts[0]);
    scan(l, l, 44100, 44100);
    assert(!cuts[0]);
    for (int i = 0; i < 44100; i++)
        l[i] = INT16_MIN;
    scan(l, l, 44100, 44100);
    assert(!cuts[0]); /* DC */
    for (int i = 0; i < 44100; i++)
        l[i] = i % 2 ? 3 : -3;
    scan(l, l, 44100, 44100);
    assert(!cuts[0]); /* noise floor */

    clear();
    unsigned hit[] = {0, 6120, 14300, 20200, 26300, 35200, 40000, 47200};
    for (unsigned i = 0; i < 8; i++) {
        int16_t x = (int16_t)(i == 0 ? 30000 : 9000 + i * 1200);
        l[hit[i]] = i == 2 ? 0 : x;
        r[hit[i]] = i == 4 ? -x : x;
    }
    struct beat_scan s = scan(l, r, 52920, 44100);
    beat_pick(&s, 8, cuts);
    assert(cuts[0] == 8);
    for (int i = 1; i < 8; i++) {
        unsigned lead = hit[i] - cuts[i] * 52920u / 32767;
        assert(lead >= 42 && lead <= 44);
    }
    beat_pick(&s, 1, cuts);
    assert(!cuts[0]); /* first hit dominates, no internal marker at this level */
    scan(l, l, 52920, 44100);
    assert(cuts[0] == 7); /* right-channel-only hit absent */

    clear();
    l[0] = 10000;
    l[882] = INT16_MIN;
    scan(l, l, 5000, 44100);
    assert(!cuts[0]); /* a second attack within 20 ms belongs to the first group */
    l[882] = 0;
    l[1323] = INT16_MIN;
    scan(l, l, 5000, 44100);
    assert(cuts[0] == 2); /* a second attack at 30 ms is separate */
    clear();
    l[2560] = l[3839] = 20000;
    scan(l, l, 16384, 44100);
    assert(cuts[0] == 3); /* 29 ms apart even though the window starts are only 23 ms apart */
    clear();
    l[2560] = l[3839] = 20000;
    for (unsigned i = 2561; i < 3839; i++)
        l[i] = 6000;
    scan(l, l, 16384, 44100);
    assert(cuts[0] == 3); /* the tail of the first attack must not swallow the second */
    clear();
    l[2815] = l[3840] = 20000;
    scan(l, l, 16384, 44100);
    assert(cuts[0] == 2); /* within 25 ms despite the gap between the window starts */
    clear();
    l[16384] = INT16_MIN;
    scan(l, l, 16385, 44100);
    assert(cuts[0] == 2 && cuts[1] > 32000); /* 1-frame final window */
    clear();
    for (int i = 0; i < 41; i++)
        l[i * 3000] = 17000;
    scan(l, l, 126000, 44100);
    assert(cuts[0] == 32 && cuts[31] < 25000); /* on ties, keep the earliest */
    l[120000] = INT16_MIN;
    scan(l, l, 126000, 44100);
    assert(cuts[0] == 32 && cuts[31] > 31000); /* late, stronger onset displaces a weaker one */

    uint32_t rates[] = {8000, 22050, 44100, 48000, 49151, 96000, 98303, 192000};
    for (unsigned k = 0; k < sizeof rates / sizeof rates[0]; k++) {
        uint32_t rate = rates[k];
        clear();
        for (unsigned j = 0; j < 16; j++)
            l[j * rate / 16] = INT16_MIN;
        scan(l, l, rate, rate);
        assert(cuts[0] == 16);
        for (unsigned n = 1; n < 3000; n += 7) {
            /* Exact allocation catches one-past-end access on any partial last window. */
            int16_t *p = calloc(n, sizeof *p);
            assert(p);
            for (unsigned j = 0; j < n; j++)
                p[j] = j % 2 ? INT16_MIN : INT16_MAX;
            scan(p, p, n, rate);
            free(p);
        }
    }
    puts("PASS native Beat tests, including monotone sensitivity, stereo and short buffers");
}
