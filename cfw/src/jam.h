/* Transient performance state. Never part of a project or a pattern. */
#pragma once
#include "slice.h"

#define JAM_VOICES 12
struct jam_voice {
    u32 due, off;
    u8 ch, note, vel, left, on, reply; /* voice zero latches the pad mode */
};
struct jam_chord {
    u32 started, due, off;
    u8 notes[8], n, held, strum, sound, vel, style, pos, ch;
    u8 stale[8], count[8], pending, previous;
    u8 moved, deferred; /* one displaced inversion pitch or current upper octave */
};
#define JAM_HISTORY 32
struct loop_note {
    u32 at;
    union { u32 duration, off; }; /* freeze converts duration to ticks before playback */
    u8 ch, note, vel, row, gate, age, pos, on; /* on: 0 idle, 1 playing, 2 deferred, 3 first deferred */
};
struct pulses {
    volatile u8 state; /* idle, live, stored, confirm */
    u8 track, length, count, rotate, cursor, touched;
    volatile u8 flags; /* density/rotation edited, manual Fill for the published map */
    u8 keep[NUM_STEPS / 8], map[NUM_STEPS];
    u8 body[NUM_STEPS][BUF_STEP_SIZE - 4]; /* never copy a vtable */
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
    u8 value, art, first;
    volatile u8 cancel;
    struct jam_chord chord[8];
    u32 phase;
    u16 loop_down;
    u8 write, frozen, loop_len, loop_rows;
    volatile u8 reset_history, mute;
    struct loop_note hist[JAM_HISTORY];
    u32 classic, clear_selection, meter;
    u32 sum, blocks, stamp, load, invalid; /* meter snapshot, main only */
    u32 span, gates, accents, latch;
    volatile u8 drop_latch;
    u32 cycle_track, cycle_style[4];
    u8 turn[8], last_target, grid_pitch; /* grid and its Repeat, never a keyboard input */
    u16 known, passed;
    u8 decision, fill_key;
    volatile u8 fill, auto_len;
    u16 auto_mask;
    const void *line_step;
    u32 line, advance, groove, phrase;
    u32 pulse_on;
    struct pulses pulse;
    /* Use this space first for new session controls. Keep the Line and Fill
     * offsets stable for the ARM probes and the enclosing modulation object. */
    u32 avoid_ref; /* Off, Sample 1..8, MIDI 1..8 */
    u8 avoid_mask[8], avoid_src, avoid_pattern, avoid_num, avoid_den;
    u32 vary_links; /* next Vary audition, never saved */
    /* A tap is never eligible with a side pad held. With bit 15 of
     * variation_keys set, the same word tracks all 32 side pads. */
    union {
        volatile u32 variation_tap;
        volatile u32 variation_sides;
    };
    volatile u16 variation_keys;
    union {
        u8 session_room[2];
        volatile u8 reply_busy[2]; /* non-reply channel 16 note since project load */
    };
    u16 loop_gap_at[8];    /* latest missing block per MIDI row */
    volatile u16 loop_cue; /* request tag and capture result for the foreground */
    volatile u8 loop_priority;
    u8 loop_gap;           /* bit per row with an unexpired gap */
    volatile u32 gate_epoch;
    volatile u8 gate_hold; /* factor in upper nibble and MIDI row 1..8 below, zero when inactive */
    u8 gate_down, gate_pattern, gate_attack;
    u8 phase_line[8], last_line, key_line, attacked, index_line;
    u32 palette; /* LED session preference, never saved in a project */
    u32 auto_ref; /* 0 disabled, 1..16 reference row, never persisted */
    u16 auto_started;
    u8 auto_pos[NUM_TRACKS], auto_lengths[NUM_TRACKS];
    volatile u8 auto_warn;
    /* Session controls only. Never copy these bytes to project settings. */
    u32 melody;
    u32 chain;
    u8 chain_seen, chain_track, chain_pattern;
    volatile u8 chain_row, chain_due, chain_count;
    u16 chain_seed;
    u32 energy;
    volatile u32 live_cc;
    u32 reply;
    u32 trg_half, wander;
    u32 key_reply, key_time;
    volatile u8 key_phase, key_ch, key_note, key_abort;
    u32 usb_grid, usb_held[4], usb_time;
    u16 usb_touches;
    u8 usb_pattern, usb_reserved;
    u8 usb_route, usb_button;
    volatile u8 usb_abort;
};
int cfw_iso_on(void);
int cfw_grid_usb(u32 port);
void cfw_key_cancel(struct jam *j);
struct jam *cfw_jam_state(void);
void cfw_half_reset(void);

void cfw_links_reset(struct thin_state *x);

/* A live audition keeps its rule across redraws, rerolls and seed swaps.
 * Vary uses map 3 for this rule (1 = Links, 2 = refused before publication). */
static inline int cfw_vary_links(struct thin_state *x)
{
    if (x) {
        const struct thin_plan *p = &x->plan[x->index];
        if (p->amount && p->mode > RND_SCAT)
            return p->map[3][0] == 1;
    }
    struct jam *j = cfw_jam_state();
    return j && j->vary_links == 1;
}
void cfw_meter_start(void);
void cfw_meter_end(void);
void cfw_iso_watch(struct jam *j);
const char *cfw_jam_port(u32 port);
int cfw_latch_route(void);
int cfw_arp_enabled(u32 ch);
void cfw_jam_button(void *listener, u32 a, u32 b, u32 c);
void cfw_jam_main(struct jam *j, void *app, void *buf);
const u8 *cfw_preview_led(int locked);
const u8 *cfw_jam_led(void *ctrl, u32 row);
void cfw_pulse_validate(struct jam *j);
int cfw_repeat_guard(u32 slot, u32 val);
int cfw_pulse_input(u32 slot, u32 id, u32 val);
void *cfw_pulse_source(void *step);
const u8 *cfw_pulse_led(u32 t, u32 s);
void cfw_auto_grid(void *step, void *ctx);
void cfw_cycle_step(void *track, u32 index);
s32 cfw_line_param(void *step, u32 id, s32 value);
const u8 *cfw_line_led(u32 row, u32 pos);
s32 cfw_cycle_param(u32 id, s32 value);
void cfw_jam_trigger(void *step, void *ctx, void *event, void *grid_step, int sequenced);
void cfw_variation_after(u32 pad, u32 action);
int cfw_jam_pad(void *l, u32 pad, u32 action);
int cfw_gate_page(void);
int cfw_gate_input(u32 kind, u32 id, u32 val);
void cfw_jam_stop(void);
void cfw_reply_conflict(struct jam *j, u32 port);
void cfw_jam_route(u32 ch, u32 note, u32 vel, u32 now, u32 beat);
void cfw_jam_audio(u32 now, u32 beat);
void cfw_jam_send(u32 ch, u32 type, u32 note, u32 vel);
int cfw_jam_select(void *l, u32 pad, u32 action);
void cfw_jam_cc(u32 ch, u32 cc, u32 value);
u32 cfw_gate_of(const void *step);
void cfw_jam_decision(void *step, u32 pass);
u32 cfw_art_of(const u8 *st);
int cfw_art_input(u32 slot, u32 id, u32 val);
int cfw_art_defer(u32 ch, u32 note, u32 step);
int cfw_art_msg(u32 ch, u32 note, u32 vel, u32 now);
void cfw_art_tick(struct jam *j, u32 now, u32 beat);
u32 cfw_arp_at(u32 mode, u32 k, u32 tot, u32 r);
const char *cfw_loop_name(u32 k);
/* The pad number and low serial byte identify the current hold. */
#define LOOP_TAG(req) (((req) & 63u) | (((req) >> 8) & 0xff00u))
enum { LOOP_EMPTY = 64, LOOP_SHORT = 128 };
void cfw_loop_record(struct jam *j, u32 ch, u32 note, u32 vel, u32 now, u32 beat);
void cfw_loop_off(struct jam *j, u32 ch, u32 note, u32 now);
void cfw_loop_tick(struct jam *j, u32 req, u32 now, u32 beat);
/* Virtual MIDI fixtures inject only the transient source and articulation. */
_Static_assert(__builtin_offsetof(struct jam, source) == 71 && __builtin_offsetof(struct jam, art) == 465 &&
               __builtin_offsetof(struct jam, first) == 466, "Update the Step ARP and inversion probes");
_Static_assert(__builtin_offsetof(struct jam, auto_len) == 1465 &&
               __builtin_offsetof(struct jam, auto_ref) == 4076 &&
               __builtin_offsetof(struct jam, auto_pos) == 4082, "Update the grid phase probe");
_Static_assert(NUM_STEPS % 8 == 0 && sizeof(struct pulses) == 2512, "Pulse pin and body layout");
_Static_assert(__builtin_offsetof(struct jam, pulse) == 1492 &&
               __builtin_offsetof(struct jam, pulse.flags) == 1499 &&
               __builtin_offsetof(struct jam, pulse.keep) == 1500 &&
               __builtin_offsetof(struct jam, pulse.map) == 1508 &&
               __builtin_offsetof(struct jam, pulse.body) == 1572 &&
               __builtin_offsetof(struct jam, avoid_ref) == 4004 &&
               __builtin_offsetof(struct jam, loop_gap_at) == 4032 &&
               __builtin_offsetof(struct jam, vary_links) == 4020 &&
               __builtin_offsetof(struct jam, variation_tap) == 4024 &&
               __builtin_offsetof(struct jam, variation_keys) == 4028 &&
               __builtin_offsetof(struct jam, session_room) == 4030 &&
               __builtin_offsetof(struct jam, gate_epoch) == 4052 &&
               __builtin_offsetof(struct jam, gate_hold) == 4056 &&
               __builtin_offsetof(struct jam, phase_line) == 4060, "Update the Pulses, palette and Line probes");
/* The grid flag occupies the original padding before the 16-bit masks. */
_Static_assert(__builtin_offsetof(struct jam, grid_pitch) == 1457 &&
               __builtin_offsetof(struct jam, known) == 1458, "Cycle trigger flags");
_Static_assert(__builtin_offsetof(struct jam, melody) == 4116 &&
               __builtin_offsetof(struct jam, chain) == 4120 &&
               __builtin_offsetof(struct jam, energy) == 4132 && __builtin_offsetof(struct jam, key_abort) == 4163 &&
               __builtin_offsetof(struct jam, usb_abort) == 4194 && sizeof(struct jam) == 4196, "Perform state budget");
