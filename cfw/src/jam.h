/* Transient performance state. Never part of a project or a pattern. */
#pragma once
#include "slice.h"

struct jam {
    void *buf;
    volatile u32 hit[NUM_TRACKS];
    u16 lit;
    u8 bank, source; /* track + 1, only while stock fires a step */
    u8 dest[8];     /* last actual port + channel + 1 for each MIDI track */
    u8 selected_down;
};
struct jam *cfw_jam_state(void);
void cfw_jam_button(void *listener, u32 a, u32 b, u32 c);
void cfw_jam_main(struct jam *j, void *app, void *buf);
const u8 *cfw_jam_led(void *ctrl, u32 row);
void cfw_jam_trigger(void *step, void *ctx, void *event);
void cfw_jam_route(u32 ch);
int cfw_jam_select(void *l, u32 pad, u32 action);
