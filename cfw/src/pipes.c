/* The screensaver's Pipes (saver.c has the rules and the other styles; the approved look: design/screensaver/
 * preview.html): after the old Windows 3D pipes, twelve shaded pipes with ball joints in an isometric 13 x 9 x 13 grid,
 * each its own colour (any hue, deep, bright or pastel, now and then silver or gold, picked to stand apart from the
 * others; a new one each rebirth), a cell every 270 ms, straight for a planned 3 to 7 cells (a little shorter for busy
 * tracks), then toward the most room ahead, never zig-zagging back onto the axis before last. It never resets: over
 * 60 cells a pipe pulls its tail in as it grows, a boxed-in one pulls all of itself back and starts again somewhere free.
 *
 * Drawing: a pipe is a line strip per shading layer (its straight runs, one vertex each) and a point batch per ball
 * layer, pipes far to near as wholes. The preview's five tube layers (rim, body, shadow side, lit band, highlight) and
 * four ball layers for every run, each run sorted by depth, need about three times the display-list budget at full
 * density: the nearest pipes get them while the budget lasts (decided once a growth step), the others rim / body /
 * lit band and balls rim / body / lit, the farthest balls rim / body. */
#include "saver.h"

#define PIPE_MS 270u
static const u8 dim3[3] = {PX, PY, PZ};

static void unpack(u32 c, s32 *v) { v[0] = (s32)(c & 15), v[1] = (s32)(c >> 4 & 15), v[2] = (s32)(c >> 8 & 15); }
static u32 cell(const struct pipe *p, u32 i) { return p->c[(p->h0 + i) & (RING - 1)]; }
static u32 at(const s32 *v) { return (u32)(v[0] + PX * (v[1] + PY * v[2])); }
/* v moved one cell in direction d (axis d / 2, + or -): 1 = inside and free */
static int step_free(const struct pipes *P, s32 *v, u32 d)
{
    v[d >> 1] += d & 1 ? -1 : 1;
    return v[d >> 1] >= 0 && v[d >> 1] < dim3[d >> 1] && !(P->used[at(v) >> 3] >> (at(v) & 7) & 1);
}
static void use(struct pipes *P, u32 c, int on)
{
    s32 v[3];
    unpack(c, v);
    u32 i = at(v);
    P->used[i >> 3] = (u8)(on ? P->used[i >> 3] | 1u << (i & 7) : P->used[i >> 3] & ~(1u << (i & 7)));
}

static u32 hsl(float h, float sa, float l)
{
    static const u8 hn[3] = {0, 8, 4}; /* red, green, blue */
    u32 o = 0;
    for (u32 j = 0; j < 3; j++) {
        float k = (float)hn[j] + h * (1.f / 30.f), a = sa * (l < 1.f - l ? l : 1.f - l), m;
        k = k >= 12.f ? k - 12.f : k;
        m = k - 3.f < 9.f - k ? k - 3.f : 9.f - k;
        m = m > 1.f ? 1.f : m < -1.f ? -1.f : m;
        o = o << 8 | (u32)(255.f * (l - a * m) + 0.5f);
    }
    return o;
}

/* a new colour at each rebirth: the hue farthest from the other pipes' (of 10 tries), its own saturation and lightness
 * (deep, bright or pastel), now and then silver or gold */
static void recolour(struct saver *s, struct pipe *p)
{
    struct pipes *P = &s->u.p;
    float r = sv_rnd(s), best = 0, bd = -1;
    for (u32 k = 0; k < 10; k++) {
        float h = sv_rnd(s) * 360.f, d = 360.f;
        for (u32 q = 0; q < NPIPE; q++)
            if (&P->p[q] != p && P->p[q].n) {
                float e = h - (float)P->p[q].hue;
                e = e < 0 ? -e : e;
                e = e < 360.f - e ? e : 360.f - e;
                d = e < d ? e : d;
            }
        if (d > bd)
            bd = d, best = h;
    }
    float sa = 0.08f, l = 0.72f; /* silver */
    if (r < 0.06f) {
        best = 210.f;
    } else if (r < 0.12f) { /* gold */
        best = 44.f, sa = 0.72f, l = 0.52f;
    } else {
        sa = 0.45f + sv_rnd(s) * 0.5f;
        l = 0.4f + sv_rnd(s) * 0.3f;
    }
    p->hue = (u16)best;
    p->rgb = hsl(best, sa, l);
}

static void push(struct pipes *P, struct pipe *p, const s32 *v, u32 d)
{
    u32 c = (u32)(v[0] | v[1] << 4 | v[2] << 8) | d << 12;
    p->c[(p->h0 + p->n++) & (RING - 1)] = (u16)c;
    use(P, c, 1);
}

static void advance(struct saver *s, struct pipe *p)
{
    struct pipes *P = &s->u.p;
    if (p->wait) {
        p->wait--;
        return;
    }
    s32 h[3], v[3];
    if (!p->n) { /* reborn somewhere free */
        for (u32 k = 0; k < 80; k++) {
            for (u32 j = 0; j < 3; j++)
                h[j] = (s32)(sv_rnd(s) * (float)dim3[j]);
            if (!(P->used[at(h) >> 3] >> (at(h) & 7) & 1)) {
                p->h0 = 0;
                push(P, p, h, NO_DIR);
                p->d = (s8)(sv_rnd(s) * 6.f);
                p->dying = 0;
                recolour(s, p);
                return;
            }
        }
        return;
    }
    if (!p->dying) {
        unpack(cell(p, p->n - 1u), h);
        u32 opts = 0;
        for (u32 d = 0; d < 6; d++) {
            for (u32 j = 0; j < 3; j++)
                v[j] = h[j];
            opts |= (u32)step_free(P, v, d) << d;
        }
        if (!opts) {
            p->dying = 1;
        } else {
            /* straight to the run's planned length (3..7 cells, a little shorter for busy tracks) or until blocked, then the
             * way with the most room ahead, not back onto the axis before last (no zig-zag stairs) */
            s32 d = p->d;
            if (!(opts >> d & 1) || p->run >= p->goal) {
                s32 best = -1;
                float bs = -1e9f;
                for (u32 o = 0; o < 6; o++) {
                    if (!(opts >> o & 1) || ((s32)o == p->d && (opts & (opts - 1))))
                        continue;
                    u32 room = 0;
                    for (u32 j = 0; j < 3; j++)
                        v[j] = h[j];
                    while (room < 5 && step_free(P, v, o))
                        room++;
                    float sc = (float)room + sv_rnd(s) * 1.5f - (p->prev >= 0 && (s32)(o >> 1) == p->prev >> 1 ? 2.5f : 0.f);
                    if (sc > bs)
                        bs = sc, best = (s32)o;
                }
                if (best != d) {
                    p->prev = p->d;
                    s32 g = 3 + (s32)(sv_rnd(s) * 5.f) - (p->busy > 5);
                    p->goal = (u8)(g < 2 ? 2 : g);
                }
                d = best;
            }
            p->run = d == p->d ? p->run + 1 : 0;
            p->d = (s8)d;
            for (u32 j = 0; j < 3; j++)
                v[j] = h[j];
            step_free(P, v, (u32)d);
            push(P, p, v, (u32)d);
        }
    }
    if (p->dying || p->n > PLEN)
        for (u32 k = p->dying ? 2 : 1; k && p->n; k--, p->n--, p->h0++)
            use(P, cell(p, 0), 0);
    if (p->dying && !p->n)
        p->wait = 6;
}

/* runs (straight pieces) of a pipe */
static u32 runs(const struct pipe *p)
{
    u32 r = 0;
    for (u32 i = 1; i < p->n; i++)
        r += i == p->n - 1u || (cell(p, i + 1) ^ cell(p, i)) >> 12;
    return r;
}

/* the drawing order (far to near) and each pipe's layers for this step: what the budget holds */
static void pipes_plan(struct pipes *P)
{
    u32 depth[NPIPE], w[NPIPE], tot = DL_HEAD, avail = DL_BUDGET - 8;
    for (u32 q = 0; q < NPIPE; q++) {
        const struct pipe *p = &P->p[q];
        u32 sum = 0, r = runs(p);
        s32 v[3];
        for (u32 i = 0; i < p->n; i++)
            unpack(cell(p, i), v), sum += (u32)(v[0] + v[1] + v[2]);
        depth[q] = p->n ? sum * 64u / p->n : 0;
        w[q] = r;
        tot += p->n < 2 ? 0 : 3 * (4 + r) + 2 * (3 + r + 1); /* the least: tube rim / body / lit, balls rim / body */
        P->order[q] = (u8)q;
        P->p[q].lvl = 0;
    }
    for (u32 a = 1; a < NPIPE; a++) /* far to near */
        for (u32 b = a; b && depth[P->order[b - 1]] > depth[P->order[b]]; b--) {
            u8 t = P->order[b];
            P->order[b] = P->order[b - 1], P->order[b - 1] = t;
        }
    for (u32 j = 0; tot > avail && j < NPIPE; j++) /* even the least too much (a crowded grid, short runs): the farthest
                                                    * pipes left out this step, not the nearest cut off by the budget */
        if (P->p[P->order[j]].n >= 2)
            tot -= 5 * w[P->order[j]] + 20, P->p[P->order[j]].lvl = 3;
    for (u32 lv = 1; lv <= 2; lv++) /* near first: the ball's lit dot, then all five tube and four ball layers */
        for (u32 j = NPIPE; j--;) {
            struct pipe *p = &P->p[P->order[j]];
            u32 more = lv == 1 ? 3 + w[P->order[j]] + 1 : 2 * (4 + w[P->order[j]]) + 3 + w[P->order[j]] + 1;
            if (p->n >= 2 && p->lvl == lv - 1 && tot + more <= avail)
                tot += more, p->lvl = (u8)lv;
        }
}

void pipes_init(struct saver *s)
{
    struct pipes *P = &s->u.p;
    for (u32 k = 0; k < NPIPE; k++) {
        struct pipe *p = &P->p[k];
        u32 t = k % TRACKS, first = 0, busy = 0, n;
        for (u32 j = s->len[t]; j--;)
            if (sv_trig(s, t, j, &n))
                first = j, busy++;
        s32 v[3] = {(s32)((first * 3 + k * 2) % PX), (s32)((k * 5 + 3) % PY), (s32)((first + k * 4) % PZ)};
        push(P, p, v, NO_DIR);
        p->d = (s8)((k + first) % 6);
        p->busy = (u8)busy; /* (at most NUM_STEPS) */
        p->goal = 3;
        p->prev = -1;
        p->wait = (u8)k;
        p->hue = (u16)(k * 30);
    }
    for (u32 k = 0; k < NPIPE; k++)
        recolour(s, &P->p[k]);
    pipes_plan(P);
}

void pipes_tick(struct saver *s, u32 dt)
{
    struct pipes *P = &s->u.p;
    if ((P->acc += dt) < PIPE_MS)
        return;
    P->acc = 0;
    for (u32 k = 0; k < NPIPE; k++)
        advance(s, &P->p[k]);
    pipes_plan(P);
}

/* a tube layer: the pipe's strip, offset (1/16 px), half its width (1/16 px) */
static void tube(const s16 *xy, u32 m, u32 c, s32 ox, s32 oy, u32 w)
{
    dl(DL_COLOR_RGB(c));
    dl(DL_LINE_WIDTH(w));
    dl(DL_BEGIN(PRIM_LINE_STRIP));
    for (u32 j = 0; j < m; j++)
        dl(DL_VERTEX2F(xy[2 * j] + ox, xy[2 * j + 1] + oy));
}
/* a ball layer at every joint: radius and offset (1/16 px) at full size, the ones growing / shrinking (z) last */
static void balls(const s16 *xy, const float *z, u32 m, u32 c, float ox, float oy, float r)
{
    dl(DL_COLOR_RGB(c));
    dl(DL_POINT_SIZE((u32)r));
    dl(DL_BEGIN(PRIM_POINTS));
    for (u32 pass = 0; pass < 2; pass++)
        for (u32 j = 1; j + 1 < m; j++) {
            float k = z[j];
            if ((k < 1.f) != pass || k <= 0.02f)
                continue;
            if (pass)
                dl(DL_POINT_SIZE((u32)(r * k)));
            dl(DL_VERTEX2F(xy[2 * j] + (s32)(ox * k), xy[2 * j + 1] + (s32)(oy * k)));
        }
}

void pipes_draw(struct saver *s)
{
    struct pipes *P = &s->u.p;
    float f = (float)P->acc * (1.f / PIPE_MS), z[RING];
    s16 xy[2 * RING];
    for (u32 q = 0; q < NPIPE; q++) {
        const struct pipe *p = &P->p[P->order[q]];
        u32 n = p->n, tail = p->dying || n > PLEN - 1, m = 0;
        if (n < 2 || p->lvl > 2)
            continue;
        for (u32 i = 0; i < n; i++) {
            if (i && i != n - 1 && !((cell(p, i + 1) ^ cell(p, i)) >> 12))
                continue; /* (inside a straight run) */
            /* the head grows in from the cell before it, a pulled-in tail toward the cell after it */
            u32 ia = i, ib = i, grow = i == n - 1 && !p->dying, pull = i == 0 && tail;
            ia = grow ? n - 2 : ia, ib = pull ? 1 : ib;
            float k = grow || pull ? f : 0.f;
            s32 a[3], b[3];
            unpack(cell(p, ia), a);
            unpack(cell(p, ib), b);
            float x = (float)a[0] + (float)(b[0] - a[0]) * k, y = (float)a[1] + (float)(b[1] - a[1]) * k,
                  zz = (float)a[2] + (float)(b[2] - a[2]) * k;
            /* isometric: 12 px a cell, the grid centred */
            xy[2 * m] = (s16)((160.f + (x - zz) * (12.f * 0.866f)) * 16.f);
            xy[2 * m + 1] = (s16)((120.f + (x + zz - (PX + PZ - 2) / 2) * 6.f - (y - (PY - 1) / 2) * 12.f) * 16.f);
            /* the ball where this run starts: grows in as the head turns, shrinks away as the tail passes */
            z[m++] = i == n - 2 && !p->dying ? sv_ss(f * 2.f) : i == 1 && tail ? 1.f - sv_ss(f) : 1.f;
        }
        u32 c = p->rgb, lv = p->lvl, rim = ui_shade(c, 185), body = ui_shade(c, 70), lit = ui_shade(c, 25);
        tube(xy, m, rim, 0, 0, 76);
        tube(xy, m, body, 0, 0, 60);
        if (lv == 2)
            tube(xy, m, ui_shade(c, 130), 14, 21, 18);       /* its shadow side */
        tube(xy, m, lit, -13, -16, 29);                       /* the lit band */
        if (lv == 2)
            tube(xy, m, sv_lift(c, 45), -22, -29, 10);       /* a soft highlight (matte, not glossy) */
        balls(xy, z, m, rim, 0, 0, 99.f);
        balls(xy, z, m, body, 0, 0, 85.f);
        if (lv)
            balls(xy, z, m, lit, -14.f, -18.f, 58.f);
        if (lv == 2)
            balls(xy, z, m, sv_lift(c, 50), -26.f, -30.f, 19.f);
    }
}
