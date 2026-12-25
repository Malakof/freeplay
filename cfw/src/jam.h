/* Transient performance state. Never part of a project or a pattern. */
#pragma once
#include "slice.h"

#define JAM_VOICES 12
struct jam_voice {
    u32 due, off;
    u8 ch, note, vel, left, on;
};
struct jam {
    void *buf;
    volatile u32 hit[NUM_TRACKS];
    u16 lit;
    u8 bank, source; /* track + 1, only while stock fires a step */
    u8 dest[8];     /* last actual port + channel + 1 for each MIDI track */
    u8 selected_down;
    volatile u32 request;
    u32 active, serial, held;
    struct jam_voice voice[JAM_VOICES];
    u32 sent, start, next;
    volatile u8 last[32][5];
    u8 value;
};
struct jam *cfw_jam_state(void);
void cfw_jam_button(void *listener, u32 a, u32 b, u32 c);
void cfw_jam_main(struct jam *j, void *app, void *buf);
const u8 *cfw_jam_led(void *ctrl, u32 row);
void cfw_jam_trigger(void *step, void *ctx, void *event);
int cfw_jam_pad(void *l, u32 pad, u32 action);
void cfw_jam_stop(void);
void cfw_jam_route(u32 ch, u32 note, u32 vel, u32 now, u32 beat);
void cfw_jam_audio(u32 now, u32 beat);
void cfw_jam_send(u32 ch, u32 type, u32 note, u32 vel);
int cfw_jam_select(void *l, u32 pad, u32 action);
void cfw_jam_cc(u32 ch, u32 cc, u32 value);
