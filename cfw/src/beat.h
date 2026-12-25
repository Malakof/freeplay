#ifndef CFW_BEAT_H
#define CFW_BEAT_H

#include <stdint.h>

#define BEAT_SLICES 32
/* One temporary analysis for the visible page. No PCM pointer retained by the detector. */
struct beat_scan {
    uint32_t next, envelope, prior, last, pending, strength, maximum, count;
    uint16_t pos[BEAT_SLICES - 1], peak[BEAT_SLICES - 1];
};

/* Start with a zeroed scan. Planar 16-bit PCM, right == left for mono. Return 1 when complete. */
int beat_scan_tick(struct beat_scan *s, const int16_t *left, const int16_t *right, uint32_t frames, uint32_t rate);
/* Emit a FreePlay cut list (count in slot 0). Zero count means no usable internal cuts. */
void beat_pick(const struct beat_scan *s, uint32_t level, uint16_t *cuts);
/* Search at most 15 other levels, wrapping at either end. cuts is the
 * current beat_pick result. No PCM access or change to the scan. */
uint32_t beat_distinct(const struct beat_scan *s, uint32_t level, int direction, uint16_t *cuts);
#endif
