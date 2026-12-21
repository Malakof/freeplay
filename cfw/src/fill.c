/* Scale fills (user, 2026-12-01): four more Fill types after stock's Random+, on the track's scale (scale.c: its own or
 * the project's; its root, octave 4). Stock's Fill screen keeps Random+ while one of these is shown (pages.c turns the
 * TYPE row past it and swaps the texts); the second Fill press runs cfw_fillx_run in place of stock's generator (hooks.c
 * cfw_fill_apply; stock's undo, dirty flags and pad refresh around it as for its own types).
 *   Scale Run     MODE    Up / Down / Up-Down over an octave, every step or every 2nd (1/8)
 *   Harmonize     CHORDS  the trigs keep their notes; each gets the chord its note makes in the scale (stock's Chord, param
 *                         10: Major / Minor / Dim / Aug, or Maj 7th / Min 7th / Dom 7th / MinMaj7); synth / MIDI tracks;
 *                         a scale with no triad there (Chromatic, pentatonics): the root's Major decides
 *   Bassline      PATTERN 8 patterns of root, fifth and octave (and a walk) an octave lower
 *   Melodic Walk  DENSITY a random line moving 1-2 scale steps at a time, 10 .. 100 % of the steps
 * The steps: the selection's (held / copied steps); none selected: every step of the selected tracks; none of those
 * (stock clears the selection when trigs are tapped in): the knob pages' track. */
#include "slice.h"
#include "ui.h"

extern int fw_sc_in(const u32 *sc, u32 note); /* stock: ((note - root) & 0xff) % 12 in the scale */
extern u32 fw_fill_default(void *sel); /* stock: what a new trig gets (Random fill's vt+0x38 argument) */

static const char names[] = "Scale Run\0Harmonize\0Bassline\0Melodic Walk";
static const char labs[] = "MODE\0CHORDS\0PATTERN\0DENSITY";
static const char runs[] = "Up\0Down\0Up-Down\0Up 1/8\0Down 1/8\0Up-Down 1/8";
static const u8 count[FILLX_N] = {6, 2, 8, 10};
/* Bassline: 16 steps a pattern, a nibble each: 15 rest, else the scale degree (0 root, 4 fifth, 7 octave) */
static const u32 bass[8][2] = { /* step 1 the first digit: beats, root-fifth, octaves, tresillo, walk, drive, sparse, arp */
    {0x0fff0fff, 0x0fff0fff},
    {0x0fff4fff, 0x0fff4fff},
    {0x0f7f0f7f, 0x0f7f0f7f},
    {0x0ff0ff0f, 0x0ff0ff4f},
    {0x0f1f2f3f, 0x4f3f2f1f},
    {0x00f0f04f, 0x00f0f47f},
    {0x0fffff0f, 0xff4fffff},
    {0x0f4f7f4f, 0x0f4f7f4f}};

/* the type's name, its second row's label and value ("50%" goes in b); *v clamped to the type's values */
const char *cfw_fillx_text(u32 e, s32 *vp, const char **lab, const char **val, char *b)
{
    e = e - 1u < FILLX_N ? e - 1u : 0;
    u32 v = (u32)(*vp < 0 ? 0 : *vp >= count[e] ? count[e] - 1 : *vp);
    *vp = (s32)v;
    *lab = cfw_nth(labs, e);
    if (e >= 2) { /* PATTERN 1 .. 8, DENSITY 10 .. 100 % (two tests, not a 4-way switch: no jump table) */
        u32 pat = e == 2;
        *cfw_put_str(cfw_put_uint(b, pat ? v + 1 : (v + 1) * 10), pat ? "" : "%") = 0;
        *val = b;
    } else {
        *val = e ? (v ? "Sevenths" : "Triads") : cfw_nth(runs, v);
    }
    return cfw_nth(names, e);
}

/* note n (-240 ..) in the scale: stock's test given its pitch class an octave above the root (stock's wraps at 256) */
static int in_sc(const u32 *sc, s32 n) { return fw_sc_in(sc, (u32)(n + 240) % 12 + 12); }

/* degree d of the scale from the base note up (d >= 0; 7 degrees an octave in a heptatonic scale) */
static s32 deg(const u32 *sc, s32 base, s32 d)
{
    for (s32 n = base, k = 0; n < base + 240; n++)
        if (in_sc(sc, n) && k++ == d)
            return n;
    return base;
}

/* degree d as a heptatonic scale's (Scale Run's octave, Bassline's 4 = the fifth, 7 = the octave): deg() in a 7-note
 * scale; in another (Chromatic, pentatonic ...) the major scale's step, down to the nearest note of the scale */
static s32 deg7(const u32 *sc, s32 base, s32 d)
{
    static const u8 maj[7] = {0, 2, 4, 5, 7, 9, 11};
    s32 n = 0;
    for (s32 i = 0; i < 12; i++)
        n += in_sc(sc, base + i);
    if (n == 7)
        return deg(sc, base, d);
    for (n = base + 12 * (d / 7) + maj[d % 7]; n > base && !in_sc(sc, n); n--)
        ;
    return n;
}

/* the chord on the note's degree: its third, fifth (and seventh) in the scale -> stock's chord index */
static u32 chord(const u32 *sc, s32 note, int sev)
{
    s32 b = note - 24, d = 0;
    for (s32 n = b; n < note; n++) /* the note's degree from b: the scale's notes below it */
        d += in_sc(sc, n);
    s32 r = deg(sc, b, d), t = deg(sc, b, d + 2) - r, f = deg(sc, b, d + 4) - r, s = deg(sc, b, d + 6) - r;
    if (sev && f == 7)
        return t == 4 ? (s == 11 ? 11 : s == 10 ? 14 : 3) : t == 3 ? (s == 10 ? 12 : s == 11 ? 13 : 4) : 2;
    return f == 7 ? (t == 4 ? 3 : t == 3 ? 4 : 2) : f == 6 ? 5 : f == 8 ? 6 : 0;
}

static u32 rnd(u32 *seed, u32 n)
{
    *seed = *seed * 1664525u + 1013904223u;
    return (*seed >> 16) % n;
}

struct fx {
    u32 e, v, seed, np, j; /* the type, its value; the held trigs' count, their place in their track */
    s32 walk, m, last, hz;
    void *sel;
};
static void fill_step(void *trk, void *st, u32 t, u32 k, void *arg)
{
    struct fx *x = arg;
    u32 e = x->e, v = x->v;
    if ((s32)t != x->last)
        x->last = (s32)t, x->m = 0, x->j = 0, x->walk = 7; /* each track from its first step */
    u32 sc[2];
    cfw_scale_of(t, sc);
    s32 base = 60 + (s32)(sc[1] % 12), note = -1, on = 1;
    if (e == 2) { /* Harmonize: the trigs that are there */
        s16 nv = 60;
        if (!cfw_step_on(st) || t < MOD_TRACKS)
            return;
        if (!cfw_param(st, SP_NOTE, &nv)) /* the trig's Note, else its track's */
            cfw_param(trk, SP_NOTE, &nv);
        u32 c = chord(sc, nv, v != 0), mj[2] = {2, sc[1]}; /* (2: Major) */
        VFN(st, STEP_VT_SET_PARAM, void, u32, s32)(st, SP_CHORD, (s32)(c ? c : chord(mj, nv, v != 0)));
        x->hz++;
        return;
    }
    u32 pos = x->np ? x->j++ : k;
    if (e == 1) { /* Scale Run */
        if (v >= 3 && (pos & 1))
            on = 0;
        else {
            u32 dir = v % 3, q = (u32)x->m++;
            s32 d = dir == 0 ? (s32)(q % 8) : dir == 1 ? 7 - (s32)(q % 8) : (s32)(q % 14 < 8 ? q % 14 : 14 - q % 14);
            note = deg7(sc, base, d);
        }
    } else if (e == 3) { /* Bassline */
        u32 d = bass[v & 7][(pos >> 3) & 1] >> (4 * (7 - (pos & 7))) & 15;
        on = d != 15;
        note = on ? deg7(sc, base - 12, (s32)d) : -1;
    } else { /* Melodic Walk */
        on = rnd(&x->seed, 100) < (v + 1) * 10;
        if (on) { /* -2 .. +2 scale steps, turned back towards the middle near the ends */
            s32 d = (s32)rnd(&x->seed, 5) - 2, w = x->walk;
            w += (w < 3 && d < 0) || (w > 11 && d > 0) ? -d : d;
            x->walk = w = w < 0 ? 0 : w > 14 ? 14 : w;
            note = deg(sc, base - 12, w);
        }
    }
    int was = cfw_step_on(st);
    VFN(st, STEP_VT_SET_ON, void, u32)(st, (u32)on);
    if (on && !was)
        VFN(st, STEP_VT_DEFAULTS, void, u32)(st, fw_fill_default(x->sel));
    if (on && note >= 0)
        VFN(st, STEP_VT_SET_PARAM, void, u32, s32)(st, SP_NOTE, note > 127 ? 127 : note);
}

/* stock's Fill object holds the selection (ctrl + CTRL_SEL) and runs on the pattern view: cfw_sel_each's (chance.c) */
int cfw_fillx_run(void *fill, u32 e, u32 v)
{
    void *sel = PTR(fill, 0);
    const s8 *pairs = cfw_ptr_ok(sel) ? PTR(sel, SEL_PAIRS) : 0;
    struct fx x = {e, v, fw_millis * 2654435761u, pairs ? U32(pairs, PAIRS_COUNT) : 0, 0, 7, 0, -1, 0, sel};
    cfw_sel_each(fill_step, &x);
    return e == 2 && !x.hz ? 2 : 1; /* 2: Harmonize found no synth / MIDI trig (hooks.c says so) */
}
