/* The screensaver's state (saver.c: the rules, Life, Cascade; pipes.c: Pipes; two files so each board can place them
 * where its flash has room). */
#ifndef SAVER_H
#define SAVER_H
#include "ui.h"

#define TRACKS 8
#define LC 32          /* Life / Cascade: squares across, down (10 px each) */
#define LR 24
#define LN (LC * LR)
#define NFALL 64       /* Cascade: squares falling at once */
#define NPIPE 12
#define PX 13          /* Pipes: the grid */
#define PY 9
#define PZ 13
#define PLEN 60        /* longer pipes pull their tails in */
#define RING 64        /* cells a pipe holds (PLEN + 1 at most) */
#define NO_DIR 7
#define DL_HEAD 40     /* ui_begin's words before the picture */

struct life {
    u8 st[LN];   /* bits 0-1: the cell (0 dead, 1 alive, 2 sown by a track's trig but track 1's), bits 2-3: the state
                  * shown, bit 4: the next generation's (life_step) */
    u8 from[LN]; /* the level its last change started from, 0..255 */
    u16 ts[LN];  /* (u16) ms of that change (1 at least), 0 = settled */
    u32 hist[12];
    u32 acc;     /* ms into this generation's sweep */
    u16 gen, last_gen;
    u8 nh, radial;
    float ox, oy, ca, sa, f1, f2, p1, p2, amp; /* this generation's wave front */
    float blob[TRACKS][4];                     /* the colour clouds: x / y rates, phases */
};

struct fall {
    u8 t, col;
    float y, v;  /* rows from the top; speed, 1 = ~3 rows a second */
};
struct cascade {
    u8 g[LR][LC];  /* row from the bottom: 0 empty, else 1 + track */
    u16 at[LR][LC]; /* (u16) ms it landed (1 at least), 0 = settled */
    struct fall f[NFALL];
    u32 clr_at;
    s32 last;      /* the step played last */
    u8 nf;
    s8 clr;        /* the full row clearing, -1 none */
};

struct pipe {
    u16 c[RING];   /* x | y << 4 | z << 8 | the direction it came from << 12, tail first from h0 */
    u8 h0, n, run, goal, busy, dying, wait, lvl;
    s8 d, prev;
    u16 hue;
    u32 rgb;
};
struct pipes {
    struct pipe p[NPIPE];
    u8 used[(PX * PY * PZ + 7) / 8];
    u8 order[NPIPE]; /* far to near (decided each step, with the layers: lvl) */
    u32 acc;
};

struct saver {
    u32 seed, t0, now, lw;
    float bpm;
    void *app;
    u8 style, demo, trk, len[TRACKS]; /* tracks with trigs (bit t), their lengths */
    union {
        struct life l;
        struct cascade c;
        struct pipes p;
    } u;
};

/* saver.c's helpers for both files */
float sv_rnd(struct saver *s);                     /* 0..1 */
float sv_ss(float u);                              /* smoothstep, u clamped to 0..1 */
u32 sv_lift(u32 c, u32 t);                         /* towards white, t of 256 (towards black: ui_shade) */
int sv_trig(struct saver *s, u32 t, u32 k, u32 *n); /* track t's trig on step k: 1, its note & 3 in *n */
void pipes_init(struct saver *s);
void pipes_tick(struct saver *s, u32 dt);
void pipes_draw(struct saver *s);
#endif
