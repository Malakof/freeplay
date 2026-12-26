/* Randomize: FreePlay's own types after stock's (batch 38; RE_NOTES "Randomize engine"). The stock type table can't
 * grow, so the type index runs on past stock's last (9 sample / 3 synth): there stock's own index stays at its last
 * and cfw_ram.rnd_x says which of ours. Stock's type step, value text and apply are reached by BL hooks; the stock
 * call site keeps doing the undo ("Randomize") and the pad refresh around apply. Each type sets the selected trigs by the
 * amount (0..1, reset to 0 after, like stock). While the amount is up stock plays the result before it is applied, by its
 * own type index: ours showed as its last type there (Duke Nuke / Velocity; GitHub issue 2). cfw_rnd_val gives a trig's
 * new value for both, from stock's seed (new with each type step, apply and reset): Apply sets what was heard. */
#include "jam.h"

extern void fw_rnd_step(void *rnd, int d);
extern void fw_rnd_text(void *rnd, void *w);
extern void fw_rnd_apply(void *rnd, void *pattern);
extern void fw_rnd_reroll(void *rnd);
extern u32 fw_rnd_samples[], fw_rnd_synths[]; /* stock type records: 0x64 B, +0 name */

#define RND_TYPE 0x0c
enum { T_WALK, T_OCT, T_MIRROR, T_HUMAN, T_ACCENT, T_RATCHET, T_CHANCE, T_ACTION, T_THIN,
       T_SWAP, T_SCAT, T_GATE_LOOP, T_VEL_LOOP, T_BEAT, T_LOOSE, T_DEGREES, T_SCALE_PLUS, T_SCALE, T_INVERT, T_LENGTH, T_REPLY, T_START, T_VARY, T_N };
_Static_assert(T_THIN + 1 == RND_THIN && T_SWAP + 1 == RND_SWAP && T_SCAT + 1 == RND_SCAT, "step modes");
static const char names[] = "Melodic Walk\0Octave Jump\0Mirror\0Humanize\0Accent\0Ratchet\0Chance Dice\0Action Dice\0"
                            "Thin Out\0Swap Steps\0Scatter Steps\0Loop Gate\0Loop Velocity\0Beat Accent\0Loose Timing\0Scale Walk\0"
                            "In Scale+\0In Scale\0Invert\0Note Length\0Call & Response\0Start Scatter\0Vary";

static int bank(void *rnd) { return U8(PTR(rnd, RND_SEL), SEL_SYNTH_BANK) != 0; }
static int smax(void *rnd) { return bank(rnd) ? 3 : 9; }
/* Samples skip both loops and Note Length. MIDI skips Start Scatter. Keep the knob position
 * separate from the table index, including when turning back to stock. */
static int visible(void *rnd) { return T_N - (bank(rnd) ? 1 : 3); }
#define SP_NOTE_LENGTH 1 /* MIDI only: the sample bank uses this slot for Pan */
/* ours, 1-based; 0 = a stock type */
static int ours(void *rnd)
{
    struct cfw_state *r = &cfw_ram;
    return r->rnd_x && r->rnd_bank == bank(rnd) + 1 && (int)U32(rnd, RND_TYPE) == smax(rnd) && r->rnd_x <= visible(rnd)
               ? r->rnd_x : 0;
}

static u32 kind(void *rnd)
{
    int pos = ours(rnd) - 1;
    if (!bank(rnd) && pos >= T_GATE_LOOP) {
        pos += 2;
        if (pos >= T_LENGTH)
            pos++;
    }
    if (bank(rnd) && pos == T_START)
        pos++;
    return (u32)pos;
}

void cfw_rnd_step(void *rnd, int d)
{
    int m = smax(rnd), x = ours(rnd), cur = x ? m + x : (int)U32(rnd, RND_TYPE), nw = cur + d;
    nw = nw < 0 ? 0 : nw > m + visible(rnd) ? m + visible(rnd) : nw;
    cfw_ram.rnd_x = (u8)(nw > m ? nw - m : 0);
    cfw_ram.rnd_bank = (u8)(bank(rnd) + 1);
    nw = nw > m ? m : nw;
    if (nw != (int)U32(rnd, RND_TYPE))
        fw_rnd_step(rnd, nw - (int)U32(rnd, RND_TYPE));
    else if (d)
        fw_rnd_reroll(rnd);
}

/* stock's text with our name in its record for the call (stock copies the name out) */
void cfw_rnd_text(void *rnd, void *w)
{
    u32 x = kind(rnd);
    u32 *rec = (bank(rnd) ? fw_rnd_synths : fw_rnd_samples) + smax(rnd) * 25, keep = rec[0];
    if (x < T_N)
        rec[0] = (u32)cfw_nth(names, x);
    fw_rnd_text(rnd, w);
    rec[0] = keep;
}

/* the parameters each type sets */
static const u8 ids[T_N][2] = {{SP_NOTE, SP_NOTE},     {SP_NOTE, SP_NOTE},     {SP_NOTE, SP_NOTE},
                               {SP_MICROMOVE, SP_VOLUME}, {SP_VOLUME, SP_VOLUME}, {SP_REPEAT_TYPE, SP_REPEAT_TYPE},
                               {SP_CHANCE, SP_CHANCE}, {SP_ACTION, SP_ACTION}, {255, 255}, {255, 255}, {255, 255},
                               {SP_NOTE_LENGTH, SP_NOTE_LENGTH}, {SP_VOLUME, SP_VOLUME},
                               {SP_VOLUME, SP_VOLUME}, {SP_MICROMOVE, SP_MICROMOVE}, {SP_NOTE, SP_NOTE},
                               {SP_NOTE, SP_NOTE}, {SP_NOTE, SP_NOTE},
                               {SP_NOTE, SP_NOTE}, {SP_NOTE_LENGTH, SP_NOTE_LENGTH}, {SP_NOTE, SP_NOTE}, {SP_START, SP_END}, {255, 255}};

struct sel1 { /* a track of the selection */
    void *trk;
    u8 *st0;  /* its step 0 */
    u32 t, m[2]; /* its selected steps */
};
/* the selected steps of track t (only: up to that step, enough for a type that looks at no other trig) */
static int pick(void *rnd, u8 *pv, u32 t, u32 only, struct sel1 *q)
{
    const s8 *pr = PTR(PTR(rnd, RND_SEL), SEL_PAIRS);
    u32 n = cfw_ptr_ok(pr) ? U32(pr, PAIRS_COUNT) : 0;
    q->t = t, q->st0 = pv + BUF_STEP0 + t * BUF_TRACK_STRIDE, q->m[0] = q->m[1] = 0;
    for (u32 i = 0; i < n && i < PAIRS_MAX; i++)
        if ((u32)pr[2 * i] == t && (u32)pr[2 * i + 1] < NUM_STEPS) {
            q->m[(u32)pr[2 * i + 1] >> 5] |= 1u << (pr[2 * i + 1] & 31);
            if ((u32)pr[2 * i + 1] == only)
                break;
        }
    q->trk = q->m[0] | q->m[1] ? VFN(pv, PV_VT_TRACK, void *, int)(pv, (int)t) : 0;
    return cfw_ptr_ok(q->trk);
}
static void *trig(const struct sel1 *q, u32 s) /* step s, 0 if it is no selected trig */
{
    void *p = q->st0 + s * BUF_STEP_SIZE;
    return (q->m[s >> 5] >> (s & 31) & 1) && cfw_step_on(p) ? p : 0;
}
/* Read only from a step. At the same vtable offset a track returns
 * the speed numerator and never writes an output parameter. */
static void draws(void *rnd, u32 t, u32 s, u32 *d)
{
    u32 x = U32(rnd, RND_SEED) ^ (t * NUM_STEPS + s + 1) * 2654435761u;
    for (u32 i = 0; i < 3; i++)
        d[i] = x = x * 1664525u + 1013904223u;
}
static u32 below(u32 r, u32 n) { return (u32)(((u64)(r >> 8) * n) >> 24); } /* a draw -> 0..n-1 */

/* Call & Response (play-envyu, fw/nis.c M_CR, MIT). Only the last floor(n/2)
 * pitched trigs answer. A gap or a controller-only step never becomes a note.
 * The scale affects the final variation, not the pitches copied from the call. */
extern const u16 fw_scale_masks[];

static s32 ending(u32 t, s32 pitch, s32 lo, s32 hi, u32 draw)
{
    u32 sc[2];
    cfw_scale_of(t, sc);
    u32 mask = sc[0] < SCALES ? fw_scale_masks[sc[0]] : 0xfff;
    s32 dir = draw & 1 ? 1 : -1;
    for (u32 pass = 0; pass < 2; pass++, dir = -dir) {
        u32 left = pass ? 1 : 1 + ((draw >> 1) & 1);
        for (s32 p = pitch + dir; p >= lo && p <= hi; p += dir)
            if ((mask & (1u << (((u32)p + 12 - sc[1] % 12) % 12))) && !--left)
                return p;
    }
    return pitch;
}

/* Enumerate the selection once per track on Apply, once per requested note in
 * the audio preview. Only read from the untouched first half, even on Apply. */
static void respond(void *rnd, const struct sel1 *q, u32 amount, u32 only, s32 *preview)
{
    u8 steps[NUM_STEPS];
    u32 n = 0, d[3];
    s16 note;
    if (!amount || !CFW_EXT_CHECKED) /* scale.c may be absent on safe start */
        return;
    for (u32 j = 0; j < NUM_STEPS; j++) {
        u8 *p = trig(q, j);
        if (!p || (p[STEP_MASK + 3] & (MASK_CXTL >> 24)))
            continue;
        if (q->t >= MOD_TRACKS && (!cfw_param(p, SP_NOTE, &note) || note < 12)) /* MIDI No Note */
            continue;
        steps[n++] = (u8)j;
    }
    for (u32 i = 0; i < n / 2; i++) {
        u32 s = steps[n - n / 2 + i];
        if (preview && s != only)
            continue;
        draws(rnd, q->t, s, d);
        if (below(d[0], 100) >= amount)
            continue;
        void *src = q->st0 + steps[i] * BUF_STEP_SIZE, *dst = q->st0 + s * BUF_STEP_SIZE;
        s16 lo = 0, hi = 0, old;
        if (!cfw_param(src, SP_NOTE, &note) || !cfw_param(dst, SP_NOTE, &old))
            continue;
        VFN(dst, STEP_VT_RANGE, void, int, s16 *, s16 *)(dst, SP_NOTE, &lo, &hi);
        if (q->t >= MOD_TRACKS && lo < 12)
            lo = 12;
        if (note < lo || note > hi)
            continue;
        s32 next = i + 1 == n / 2 ? ending(q->t, note, lo, hi, d[1] >> 16) : note;
        if (preview)
            *preview = next;
        else if (old != next)
            VFN(dst, STEP_VT_SET_PARAM, void, int, int)(dst, SP_NOTE, next);
    }
}

/* In Scale (play-envyu, fw/nis.c). Draw uniformly among the other playable
 * scale notes up to an octave either way. Never resample in an unbounded loop. */
static s32 in_scale(u32 t, s32 v, s32 lo, s32 hi, u32 draw, int outside)
{
    if (!CFW_EXT_CHECKED)
        return v;
    u32 sc[2], n = 0;
    u8 notes[24];
    cfw_scale_of(t, sc);
    u32 mask = sc[0] < SCALES ? fw_scale_masks[sc[0]] : 0xfff;
    /* Keep In Scale's exact draws. In Scale+ can also sample the complement
     * unless the project snaps notes back to the scale. */
    u32 out = 0;
    for (s32 p = v - 12; p <= v + 12; p++) {
        if (p == v || p < lo || p > hi)
            continue;
        if (mask & 1u << (((u32)p + 12 - sc[1] % 12) % 12))
            notes[n++] = (u8)p;
        else
            notes[23 - out++] = (u8)p;
    }
    if (outside && out && !cfw_scale_filter_on())
        return notes[23 - below(draw, out)];
    return n ? notes[below(draw, n)] : v;
}

/* The first sounding note anchors the line. Do one pass per track on Apply
 * and replay only the requested prefix on preview. No mutable audio state. */
static int sounding(const struct sel1 *q, void *p, s16 *note)
{
    return p && !(U8(p, STEP_MASK + 3) & (MASK_CXTL >> 24)) && cfw_param(p, SP_NOTE, note) &&
           (q->t < MOD_TRACKS || *note >= 12);
}

static void degrees(void *rnd, const struct sel1 *q, u32 a, u32 last, s32 *preview)
{
    if (!a || !CFW_EXT_CHECKED)
        return;
    u32 sc[2], d[3];
    cfw_scale_of(q->t, sc);
    u32 mask = sc[0] < SCALES ? fw_scale_masks[sc[0]] : 0xfff;
    s32 cur = -1;
    s16 lo = 0, hi = 0;
    for (u32 s = 0; s <= last; s++) {
        void *st = trig(q, s);
        s16 v;
        if (!sounding(q, st, &v))
            continue;
        if (cur < 0) {
            VFN(st, STEP_VT_RANGE, void, int, s16 *, s16 *)(st, SP_NOTE, &lo, &hi);
            if (q->t >= MOD_TRACKS && lo < 12)
                lo = 12;
            if (v < lo || v > hi)
                continue;
            cur = v;
            if (lo < v - 7) lo = v - 7;
            if (hi > v + 7) hi = v + 7;
            continue;
        }
        draws(rnd, q->t, s, d);
        int dir = d[2] >> 31 ? 1 : -1;
        for (u32 count = (below(d[1], 4) + 1) / 2; count; count--) {
            s32 n = cur;
            do n += dir; while (n >= lo && n <= hi && !(mask & (1u << ((n + 12 - sc[1] % 12) % 12))));
            if (n < lo || n > hi)
                break;
            cur = n;
        }
        if (below(d[0], 100) < a && cur != v) {
            if (!preview)
                VFN(st, STEP_VT_SET_PARAM, void, int, int)(st, SP_NOTE, cur);
            else if (s == last)
                *preview = cur;
        }
    }
}

/* Reflect the scale degrees on either side of the first playable degree.
 * Unchanged notes retain their places so a second Save uses the same pivot
 * and prefix. Rerolling the seed cannot change either choice. */
static void invert(const struct sel1 *q, u32 amount, u32 last, s32 *preview)
{
    if (!amount || !CFW_EXT_CHECKED)
        return;
    u32 sc[2], n = 0, index = 0;
    cfw_scale_of(q->t, sc);
    u32 mask = sc[0] < SCALES ? fw_scale_masks[sc[0]] : 0xfff;
    u32 root = sc[1] % 12;
    s16 pivot = -1, lo = 0, hi = 0;
    u8 tones[12];
    u32 count = 0;
    for (u32 s = 0; s < NUM_STEPS; s++) {
        /* Once this step belongs to the prefix, later hits can only
         * lengthen it. No eligible target before last means no edit. */
        if (preview && s > last && (!index || n * amount > 100 * (index - 1)))
            break;
        void *st = trig(q, s);
        s16 v;
        if (!sounding(q, st, &v) || v < 0 || !(mask & (1u << ((v + 12 - root) % 12))))
            continue;
        if (pivot < 0) {
            VFN(st, STEP_VT_RANGE, void, int, s16 *, s16 *)(st, SP_NOTE, &lo, &hi);
            if (q->t >= MOD_TRACKS && lo < 12)
                lo = 12;
        }
        if (v < lo || v > hi)
            continue;
        if (pivot < 0) {
            pivot = v;
            for (u32 d = 0; d < 12; d++)
                if (mask & (1u << ((pivot + d + 12 - root) % 12)))
                    tones[count++] = (u8)d;
            continue;
        }
        n++;
        if (preview && s == last)
            index = n;
    }
    u32 take = (n * amount + 99) / 100;
    if (!take || (preview && (!index || index > take)))
        return;
    int first = 1;
    for (u32 s = preview ? last : 0; s <= last && take; s++) {
        void *st = trig(q, s);
        s16 v;
        if (!sounding(q, st, &v) || v < 0 || v < lo || v > hi || !(mask & (1u << ((v + 12 - root) % 12))))
            continue;
        if (!preview && first) {
            first = 0;
            continue;
        }
        take--;
        /* Each complete octave stays a complete octave. For the remainder
         * look up the same number of degrees in the opposite direction. */
        s32 delta = v - pivot, part = (delta % 12 + 12) % 12;
        s32 next = pivot - delta;
        if (part) {
            u32 i = 1;
            while (i < count && tones[i] != part)
                i++;
            if (i == count)
                continue;
            next += part + tones[count - i] - 12;
        }
        if (next >= lo && next <= hi && next != v) {
            if (preview)
                *preview = next;
            else
                VFN(st, STEP_VT_SET_PARAM, void, int, int)(st, SP_NOTE, next);
        }
    }
}

/* trig s's new value of parameter id (v: now) at a %: its own three draws, so the others don't move it */
static s32 val(void *rnd, const struct sel1 *q, u32 x, u32 a, u32 s, u32 id, s32 v)
{
    void *st = trig(q, s), *p;
    s16 lo = 0, hi = 0, w;
    s32 n = -1, r = 1 + (s32)a / 25;
    u32 d[3], k = 0, i = 0, j;
    if (!st)
        return v;
    if (x == T_WALK) { /* each note a small step from the last (up to 1 + amount / 25 semitones) */
        for (j = 0; j <= s; j++)
            if ((p = trig(q, j)) && cfw_param(p, id, &w)) {
                draws(rnd, q->t, j, d);
                VFN(p, STEP_VT_RANGE, void, int, s16 *, s16 *)(p, (int)id, &lo, &hi);
                n = n < 0 ? w : n + (s32)below(d[1], (u32)(2 * r + 1)) - r;
                n = n < lo ? lo : n > hi ? hi : n;
            }
        return n < 0 ? v : n;
    }
    if (x == T_MIRROR) { /* the notes backwards, as far in as the amount says */
        for (j = 0; j < NUM_STEPS; j++)
            if (trig(q, j))
                i += j < s, k++;
        j = k - 1 - i; /* (the partner) */
        if ((i < j ? i : j) >= (k / 2 * a + 99) / 100)
            return v;
        /* Bound the second pass even if the partner disappears between reads. */
        for (k = 0; k < NUM_STEPS; k++)
            if ((p = trig(q, k)) && !j--)
                return cfw_param(p, id, &w) ? w : v;
        return v;
    }
    draws(rnd, q->t, s, d);
    VFN(st, STEP_VT_RANGE, void, int, s16 *, s16 *)(st, (int)id, &lo, &hi);
    int hit = below(d[0], 100) < a;
    if (x == T_GATE_LOOP || x == T_VEL_LOOP) {
        if (!a || q->t < MOD_TRACKS || v <= 0 || !sounding(q, st, &w))
            return v;
        struct jam *cfg = cfw_jam_state();
        if (!cfg)
            return v;
        /* Stable across type changes and independent of stock's reroll.
         * Use physical step positions so a rest never moves the contour. */
        u32 span = cfg->span & 15, seed = x == T_GATE_LOOP ? cfg->gates : cfg->accents;
        u32 h = (1 + s % (span ? span : 16) + 16 * (seed + 16 * (q->t + 16 * x))) * 2654435761u;
        h = (h ^ (h >> 16)) * 2246822519u;
        s32 delta = (s32)(h >> 24) - 128;
        v += delta * (s32)a * (x == T_GATE_LOOP ? 120 : 48) / 12800;
        if (lo < 1)
            lo = 1;
        return v < lo ? lo : v > hi ? hi : v;
    } else if (x == T_BEAT || x == T_LOOSE) {
        if (!a || v < lo || v > hi || !sounding(q, st, &w))
            return v;
        if (x == T_BEAT)
            return !(s & 3) || below(d[1], 400) < a ? v + (hi - v) * (s32)a / 100 : v - (v - lo) * (s32)a / 200;
        if (!hit)
            return v;
        n = (s32)below(d[1], 8);
        n = v + (n < 4 ? n - 4 : n - 3);
        return n < lo ? lo : n > hi ? hi : n;
    }
    if (x == T_SCALE || x == T_SCALE_PLUS || x == T_LENGTH || x == T_OCT) {
        if (!a || (U8(st, STEP_MASK + 3) & (MASK_CXTL >> 24)))
            return v;
        if (x != T_LENGTH) {
            if (q->t >= MOD_TRACKS && lo < 12)
                lo = 12;
            if (!hit || v < lo || v > hi)
                return v;
            if (x == T_SCALE || x == T_SCALE_PLUS)
                return in_scale(q->t, v, lo, hi, d[1], x == T_SCALE_PLUS && a > 50 && below(d[2], 200) < a - 50);
            /* Keep the octave exact. A clamped jump can change pitch class
             * or turn the lowest MIDI note into No Note. */
            s32 delta = below(d[1], 2) ? 12 : -12;
            if (v + delta < lo || v + delta > hi)
                delta = -delta;
            return v + delta < lo || v + delta > hi ? v : v + delta;
        }
        /* Note Length: a quarter note = 240 ticks. Scale the signed delta, not the
         * probability. Leave controller-only steps and the other bank alone. */
        if (q->t < MOD_TRACKS || !cfw_param(st, SP_NOTE, &w) || w < 12)
            return v;
        if (lo < 1)
            lo = 1;
        v += ((s32)below(d[1], 541) - 60) * (s32)a / 100;
    } else if (x == T_HUMAN) /* a little late, a little softer */
        v = id == SP_MICROMOVE ? (s32)below(d[1], (u32)(hi * (s32)a / 200 + 1)) : v - (s32)below(d[2], (u32)(v * (s32)a / 400 + 1));
    else if (x == T_ACCENT) /* about one in three loud, the rest down by up to 60 % */
        v = below(d[1], 3) ? v - v * (s32)a * 6 / 1000 : hi;
    else if (x == T_START) { /* each trig plays one of 8 / 16 slices */
        u32 sl = a > 50 ? 16 : 8;
        v = hit ? (s32)((below(d[1], sl) + (id == SP_END)) * SP_POS_MAX / sl) : v;
    } else /* some trigs repeat / get a chance (percent or play / skip) / get an action */
        v = hit ? 1 + (s32)below(d[1], (u32)hi) : 0;
    return v < lo ? lo : v > hi ? hi : v;
}
static u32 percent(void *rnd)
{
    float af = AT(rnd, RND_AMOUNT, float);
    return af <= 0 ? 0 : af >= 1 ? 100 : (u32)(af * 100 + 0.5f);
}

int cfw_vary_zero(void *rnd)
{
    return cfw_ptr_ok(PTR(rnd, RND_SEL)) && kind(rnd) == T_VARY && !percent(rnd);
}

u32 cfw_thin_amount(void *rnd)
{
    u32 x = cfw_ram.rnd_x;
    return x >= RND_THIN && cfw_ptr_ok(PTR(rnd, RND_SEL)) &&
           (x <= RND_SCAT ? ours(rnd) : kind(rnd) == T_VARY) ? percent(rnd) : 0;
}

/* Keep preview and Save in agreement on sparse steps. Only the two
 * MIDI length types target slot 1. Sample Pan is not a target here. */
static int needs_value(u32 id)
{
    return id == SP_NOTE || id == SP_VOLUME || id == SP_NOTE_LENGTH;
}

/* the live preview (the audio interrupt, hooks.c): one of our types with its amount up */
int cfw_rnd_own(void *rnd) { return U32(rnd, RND_AMOUNT) && ours(rnd); }
/* ... it sets parameter id of this playing step: 1, *v the new value (v 0: only asked) */
int cfw_rnd_live(void *rnd, void *st, u32 id, s32 *v)
{
    u32 x = kind(rnd), off, t;
    u8 *pv = PTR(PTR(rnd, RND_SEL), SEL_PVIEW);
    struct sel1 q;
    if (x == T_VARY)
        return id == SP_NOTE && cfw_vary_live(rnd, st, v);
    if (x >= T_N || (x >= T_THIN && x <= T_SCAT) || (ids[x][0] != id && ids[x][1] != id) || !cfw_ptr_ok(pv))
        return 0;
    off = (u32)((u8 *)st - pv - BUF_STEP0), t = off / BUF_TRACK_STRIDE, off = off % BUF_TRACK_STRIDE / BUF_STEP_SIZE;
    /* These modes use other selected notes on the same row. The range
     * check on x above also bounds the shift for the stock type. */
    _Static_assert(T_N <= 32, "row mode mask");
    const u32 row_modes = (1u << T_WALK) | (1u << T_MIRROR) | (1u << T_DEGREES) | (1u << T_INVERT) | (1u << T_REPLY);
    if (t >= NUM_TRACKS || off >= NUM_STEPS ||
        !pick(rnd, pv, t, (row_modes & (1u << x)) ? NUM_STEPS : off, &q) || trig(&q, off) != st)
        return 0; /* (another pattern's, or not selected) */
    /* An explicit MIDI No Note is a value. */
    s16 current;
    if (needs_value(id) && !cfw_param(st, id, &current))
        return 0;
    if (v && x == T_DEGREES)
        degrees(rnd, &q, percent(rnd), off, v);
    else if (v && x == T_INVERT)
        invert(&q, percent(rnd), off, v);
    else if (v && x == T_REPLY)
        respond(rnd, &q, percent(rnd), off, v);
    else if (v)
        *v = val(rnd, &q, x, percent(rnd), off, id, *v);
    return 1;
}
/* ... the action it gives this step, -1 none. Every parameter read of a trig asks (the action's changes are in them), all
 * in one go: worked out once a millisecond (the whole selection searched each time cost 4 x stock's preview) */
int cfw_rnd_act(void *rnd, void *st)
{
    if (ours(rnd) != T_ACTION + 1)
        return -1;
    u32 k = ((u32)st * 2654435761u ^ U32(rnd, RND_SEED) ^ fw_millis * 40503u) << 4, c = cfw_ram.rnd_act;
    s32 a = 0;
    if ((c ^ k) >> 4)
        cfw_ram.rnd_act = c = k | (cfw_rnd_live(rnd, st, SP_ACTION, &a) ? (u32)a : 15);
    return (c & 15) == 15 ? -1 : (int)(c & 15);
}

void cfw_rnd_apply(void *rnd, void *pattern)
{
    u32 x = kind(rnd), a = percent(rnd);
    if (x >= T_N) {
        fw_rnd_apply(rnd, pattern);
        return;
    }
    if (x == T_VARY || (x >= T_THIN && x <= T_SCAT)) {
        /* A second Save after a refusal (including a roundoff residue at
         * 0%) must leave the draw available when the player turns back up. */
        int applied = a && CFW_EXT_CHECKED && cfw_thin_apply(rnd, pattern);
        if (x == T_VARY && !applied) {
            /* The stock dispatcher has already announced a successful edit. */
            if (!a && CFW_EXT_CHECKED)
                cfw_toast("Vary 0% - No Redo");
            return;
        }
        AT(rnd, RND_AMOUNT, float) = 0;
        fw_rnd_reroll(rnd);
        return;
    }
    cfw_edit_lock();
    for (u32 t = 0; a && t < NUM_TRACKS; t++) {
        struct sel1 q;
        s16 nv[NUM_STEPS][2], v;
        u32 set[2][2] = {{0, 0}, {0, 0}};
        if (!pick(rnd, pattern, t, NUM_STEPS, &q))
            continue;
        if (x == T_DEGREES) {
            degrees(rnd, &q, a, NUM_STEPS - 1, 0);
            continue;
        }
        if (x == T_INVERT) {
            invert(&q, a, NUM_STEPS - 1, 0);
            continue;
        }
        if (x == T_REPLY) {
            respond(rnd, &q, a, 0, 0);
            continue;
        }
        for (u32 i = 0; i < 2 * NUM_STEPS; i++) { /* all worked out before any is set: Walk and Mirror read the others */
            u32 s = i / 2, id = ids[x][i & 1];
            void *p = trig(&q, s);
            v = 0;
            if (!p || (!cfw_param(p, id, &v) && needs_value(id)))
                continue;
            nv[s][i & 1] = (s16)val(rnd, &q, x, a, s, id, v);
            if (nv[s][i & 1] != v)
                set[i & 1][s >> 5] |= 1u << (s & 31);
        }
        for (u32 i = 0; i < 2 * NUM_STEPS; i++)
            if (set[i & 1][i / 2 >> 5] >> (i / 2 & 31) & 1) {
                void *p = trig(&q, i / 2);
                VFN(p, STEP_VT_SET_PARAM, void, int, int)(p, ids[x][i & 1], nv[i / 2][i & 1]);
            }
    }
    /* Playback must never apply the preview again to already saved steps. */
    AT(rnd, RND_AMOUNT, float) = 0;
    cfw_edit_unlock();
    fw_rnd_reroll(rnd);
}
