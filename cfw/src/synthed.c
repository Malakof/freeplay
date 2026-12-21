/* The synth patch editor on the knobs (user, 2026-11-30; Play+): SAMPLE on the home of a synth track opens it, Back
 * closes it. The screen mirrors the 15 knobs (3 rows of 5, as on the panel): every page sets 15 parameters, one per
 * knob, each cell its parameter's short name (coloured by its section), stock's own value text and a bar (bipolar ones
 * from the centre). The knob turned last is lit and its full value shows in the header for a while.
 *
 * Pages per engine (etabs: by instrument type, items by their place in the metadata's flat list of every section's
 * items, gaps included):
 *   VAP / WTFM  TONE (osc, filter, amp) / SHAPE (env 1, env 2, LFOs) / MATRIX (slots 1-5 as columns) / MORE (/ VOICE)
 *   ACD / FAT   TONE / MOD;  DIRT TONE / SHAPE (shaper, mod env, LFO) / MORE
 *   PERC        a page a voice (KICK .. CYMBAL, PERC FX): its sound on the top rows, its mixer strip on the bottom one
 * An engine not in the table gets its parameters 15 a page in section order. Encoder: page. Top key: RANDOM
 * (synthrand.c, Medium; Shift: INIT, stock's Init patch); Shift + Back undoes either. Bottom key: MATRIX (VAP, WTFM;
 * below). Shift + knob: fine steps. */
#include "slice.h"
#include "ui.h"
#ifdef SYNTH_ED

extern const u32 fw_topt_none;
extern void fw_synth_title(void *str, void *mgr, u32 slot); /* std::string out: "Synth {} ({})" */
#define NONE 0xff

/* flat item indices, 15 a page (N: an empty knob); a row of the panel = a row of 5 */
#define N NONE
#define SEC_MAX 16 /* sections looked at (an engine has fewer) */
#define MX_SLOTS 6 /* the engine's matrix slots, each three ids: source, destination, amount */
#define STR_(x) #x
#define STR(x) STR_(x) /* a number's digits, as a string */
#define MX_IDS (3 * MX_SLOTS)
#define MX_SRC_ID(j) (3 * (j))
#define MX_DST(j) (3 * (j) + 1)
#define MX_AMT(j) (3 * (j) + 2)
static const u8 t_acd[2][NUM_KNOBS] = {{0, 1, 2, 3, 4, 9, 10, 11, 12, 14, 16, 17, 18, 19, 31},
                                {20, 21, 22, 23, 15, 26, 27, 28, 6, 5, 7, 8, 29, 30, N}};
static const u8 t_fat[2][NUM_KNOBS] = {{0, 1, 2, 4, 3, 6, 7, 8, 9, 10, 11, 12, 13, 14, 24},
                                {15, 16, 17, 18, 5, 19, 20, 21, 22, 23, N, N, N, N, N}};
static const u8 t_vap[3][NUM_KNOBS] = {{0, 1, 2, 6, 8, 13, 14, 15, 16, 17, 18, 19, 20, 21, 59},
                                {22, 23, 24, 25, 3, 26, 27, 28, 29, 4, 32, 33, 36, 37, 9},
                                {5, 7, 10, 11, 12, 31, 34, 35, 38, N, 57, 58, N, N, N}};
static const u8 t_wtfm[3][NUM_KNOBS] = {{0, 3, 4, 1, 2, 15, 16, 17, 18, 20, 24, 25, 26, 27, 64},
                                 {28, 29, 30, 31, 5, 32, 33, 34, 35, 6, 37, 38, 41, 42, 7},
                                 {8, 9, 10, 11, N, 12, 13, 14, 62, 63, 36, 39, 40, 43, N}};
static const u8 t_perc[6][NUM_KNOBS] = { /* a voice a page: its sound on the top rows, its mixer strip on the bottom one */
    {0, 1, 2, 3, 4, 5, 6, 7, 8, N, 49, 50, 51, 52, 53},
    {9, 10, 11, 12, 13, 14, 15, 16, 17, N, 54, 55, 56, 57, 58},
    {18, 19, 20, 21, 22, 23, 24, 25, 26, N, 59, 60, 61, 62, 63},
    {27, 28, 29, 30, 31, 32, 33, 34, 35, N, 64, 65, 66, 67, 68},
    {36, 37, 38, 39, 40, 41, 42, 43, 44, N, 69, 70, 71, 72, 73},
    {45, 46, 47, 48, N, 79, 80, 81, 82, 83, 74, 75, 76, 77, 78}};
static const u8 t_dirt[3][NUM_KNOBS] = {{0, 1, 2, 3, 4, 13, 14, 15, 16, 17, 19, 20, 21, 22, 34},
                                 {8, 9, 10, 11, 12, 23, 24, 25, 26, 18, 29, 30, 31, 5, 6},
                                 {7, N, N, N, N, N, N, N, N, N, 32, 33, N, N, N}};
#undef N
/* the engines by their instrument type (synth slot +0) and flat item count (a check against another firmware) */
static const struct etab {
    u8 type, flat, pages;
    const char *names; /* the pages' names, NUL-separated */
    const u8 (*tab)[NUM_KNOBS];
} etabs[] = {{1, 32, 2, "TONE\0MOD", t_acd},
             {2, 25, 2, "TONE\0MOD", t_fat},
             {4, 60, 3, "TONE\0SHAPE\0MORE", t_vap}, /* (their mod matrix: the MATRIX key, below) */
             {5, 65, 3, "TONE\0SHAPE\0MORE", t_wtfm},
             {6, 84, 6, "KICK\0TOM\0SNARE\0HIHAT\0CYMBAL\0PERC FX", t_perc},
             {7, 35, 3, "TONE\0SHAPE\0MORE", t_dirt}};

struct eng {
    char *patch, *meta, *sb;
    const struct etab *et;
    u32 flat, pages;
};

static int eng_of(void *app, u32 slot, struct eng *e)
{
    if (slot >= SYNTH_SLOTS)
        return 0;
    e->sb = (char *)app + APP_SYNTHMGR + slot * SYNTH_SLOT_SIZE;
    e->patch = PTR(e->sb, SLOT_PATCH);
    if (!cfw_ptr_ok(e->patch))
        return 0;
    e->meta = VFN(e->patch, PATCH_VT_METADATA, char *)(e->patch);
    if (!cfw_ptr_ok(e->meta))
        return 0;
    char *s0 = PTR(e->meta, META_SECTIONS);
    u32 ns = (u32)((char *)PTR(e->meta, META_SECTIONS + 4) - s0) / SEC_SIZE, f = 0, real = 0;
    for (u32 i = 0; i < ns && i < SEC_MAX; i++) {
        char *sc = s0 + i * SEC_SIZE;
        u32 n = (u32)((char *)PTR(sc, SEC_ITEMS + 4) - (char *)PTR(sc, SEC_ITEMS)) / SEC_ITEM_SIZE;
        for (u32 k = 0; k < n; k++)
            real += U32(PTR(sc, SEC_ITEMS), k * SEC_ITEM_SIZE) == ITEM_PARAM;
        f += n;
    }
    e->flat = f;
    e->et = 0;
    for (u32 i = 0; i < sizeof etabs / sizeof etabs[0]; i++)
        if (etabs[i].type == U32(e->sb, 0) && etabs[i].flat == f)
            e->et = &etabs[i];
    e->pages = e->et ? e->et->pages : (real + NUM_KNOBS - 1) / NUM_KNOBS;
    return 1;
}

/* knob k of page p (past the engine's pages, as after a model change: its last page): its section and parameter id;
 * 0 = nothing on that knob */
static int item(const struct eng *e, u32 p, u32 k, char **sec, u32 *id)
{
    if (e->et && p >= e->pages)
        p = e->pages - 1;
    u32 want = e->et ? e->et->tab[p][k] : p * NUM_KNOBS + k, f = 0, real = 0;
    if (want == NONE)
        return 0;
    char *s0 = PTR(e->meta, META_SECTIONS);
    u32 ns = (u32)((char *)PTR(e->meta, META_SECTIONS + 4) - s0) / SEC_SIZE;
    for (u32 i = 0; i < ns && i < SEC_MAX; i++) {
        char *sc = s0 + i * SEC_SIZE, *it = PTR(sc, SEC_ITEMS);
        u32 n = (u32)((char *)PTR(sc, SEC_ITEMS + 4) - it) / SEC_ITEM_SIZE;
        for (u32 j = 0; j < n; j++, f++) {
            int on = U32(it, j * SEC_ITEM_SIZE) == ITEM_PARAM;
            if (e->et ? f == want : on && real++ == want) {
                *sec = sc;
                *id = U32(it, j * SEC_ITEM_SIZE + SEC_ITEM_ID);
                return on && *id < 128;
            }
        }
    }
    return 0;
}

static float raw_of(const struct eng *e, u32 id)
{
    u32 out = cfw_patch_get(e->patch, id, PATCH_VT_GET_VALUE);
    return out == fw_topt_none ? AT(PTR(e->meta, META_PARAMS), id * PARAM_SIZE + PARAM_DEFAULT, float) : AT(&out, 0, float); /* (its default) */
}
static float mapped_of(const struct eng *e, u32 id)
{
    u32 out = cfw_patch_get(e->patch, id, PATCH_VT_GET_MAPPED);
    float v = out == fw_topt_none ? 0.0f : AT(&out, 0, float);
    return v < 0.0f ? 0.0f : v > 1.0f ? 1.0f : v;
}

/* a std::string stock made, into b (n bytes with the terminator); its heap text freed */
static void take(char *b, u32 n, std_string *s)
{
    u32 k = !cfw_ptr_ok(s->p) ? 0 : s->n < n - 1 ? s->n : n - 1;
    cfw_copy(b, s->p, k);
    b[k] = 0;
    cfw_str_free(s);
}

/* value v of parameter id as stock's text (the parameter's own formatter, as the stock patch editor writes it) */
static void fmt_text(const struct eng *e, u32 id, float v, char *b, u32 n)
{
    char *pm = (char *)PTR(e->meta, META_PARAMS) + id * PARAM_SIZE;
    b[0] = 0;
    const std_function *fmt = (const std_function *)(pm + PARAM_FORMAT);
    if (!fmt->manager) { /* no formatter: the number */
        s32 c = (s32)(v * 100.0f + (v < 0 ? -0.5f : 0.5f));
        char *p = b;
        if (c < 0)
            *p++ = '-', c = -c;
        p = ui_put_u(p, (u32)c / 100);
        if (c % 100)
            *p++ = '.', *p++ = (char)('0' + c / 10 % 10), *p = 0;
        if (c % 10)
            *p++ = (char)('0' + c % 10), *p = 0;
        return;
    }
    std_string s; /* (made by the invoker: the result) */
    ((void (*)(void *, const void *, void *, float *))(void *)fmt->invoker)(&s, fmt, e->patch, &v);
    take(b, n, &s);
}
static void val_text(const struct eng *e, u32 id, char *b, u32 n) { fmt_text(e, id, raw_of(e, id), b, n); }

/* the cell's name in title case (narrower and easier to read than capitals in a 56 px cell): the long words cut, an
 * envelope's or LFO's number after it ("Envelope 1" Attack -> "Atk 1", "LFO 2" Waveform -> "Wave 2"); the section is
 * the cell's colour */
static void label(const char *sec, const char *nm, u32 nn, char *b)
{
    /* name, short name, ... (whole names first: the first match at a place wins; the last, Ratio, only on an LFO) */
    static const char wl[] =
        "Transient Timbre\0TrTmb\0" "Transient Level\0TrLvl\0" "Body/Snap Mix\0Mix\0" "Impact/Body Mix\0I/B\0"
        "Tone/Noise Mix\0T/N\0" "Body Attack\0BdyAtk\0" "Body Decay\0BdyDec\0" "Body Wave\0Wave\0"
        "Body Filter\0BdyFlt\0" "Impact Filter\0ImpFlt\0" "Impact Decay\0ImpDec\0" "Snap Attack\0SnAtk\0"
        "Snap Decay\0SnDec\0" "Snap Timbre\0SnTmb\0" "Mod Decay\0M Dec\0" "Mod Amount\0M Amt\0" "Pitch Mod\0P Mod\0"
        "Wave Mod\0W Mod\0" "Closed Decay\0Closed\0" "Open Decay\0Open\0" "Decay Shape\0DcShp\0" "HPF Cutoff\0HPF\0"
        "LPF Cutoff\0LPF\0" "Tone Pitch\0Pitch\0" "Sh Level\0ShLvl\0" "EQ High\0EQ Hi\0" "Variation\0Var\0"
        "Warp Env\0WrpEnv\0" "Warp LFO\0WrpLFO\0" "Pre Gain\0Gain\0" "Routing\0Route\0" "Mod Env\0M Env\0"
        "Fatness\0Fat\0" "Brightness\0Bright\0" "Panning\0Pan\0" "Output\0Out\0" "Attack\0Atk\0" "Decay\0Dec\0"
        "Sustain\0Sus\0" "Release\0Rel\0" "Resonance\0Reso\0" "Retrigger\0Retrig\0" "Waveform\0Wave\0"
        "Finetune\0Fine\0" "Note Track\0Key\0" "Glide Mode\0Mode\0" "Glide Time\0Glide\0" "Oversampling\0OS\0"
        "Character\0Char\0" "Feedback\0Fb\0" "Frequency\0Rate\0" "Env Amt\0Env\0" "LFO Amt\0LFO\0"
        "Pitch LFO\0Vibrato\0" "Sub Mode\0Sub md\0" "Saw Mix\0Saw\0" "Square Mix\0Square\0" "Sub Mix\0Sub\0"
        "Noise Mix\0Noise\0" "Ratio\0Rate\0";
    char *p = b;
    int lfo = sec[0] == 'L';
    u32 i = 0;
    if (sec[0] == 'M' && sec[1] == 'i') /* PERC's Mixer: "Kick Level" -> "Level" (the page is the voice) */
        while (i < nn && nm[i++] != ' ')
            ;
    for (; i < nn && p < b + 14;) {
        u32 hit = 0;
        for (const char *f = wl, *t, *nx; *f && !hit; f = nx) {
            u32 j = 0;
            for (t = f; *t++;)
                ;
            for (nx = t; *nx++;)
                ;
            while (f[j] && i + j < nn && nm[i + j] == f[j])
                j++;
            if (!f[j] && (*nx || lfo)) { /* (Ratio is a rate only on an LFO) */
                p = ui_put_s(p, t);
                i += j;
                hit = 1;
            }
        }
        if (!hit)
            *p++ = nm[i++];
    }
    if (sec[0] == 'E' || lfo) { /* "Envelope 1", "LFO 2": the number after the name */
        const char *d = sec;
        while (*d && *d != ' ')
            d++;
        if (*d)
            *p++ = ' ', *p++ = d[1];
    }
    *p = 0;
    if (p - b > 6) /* still long: the spaces out ("Shape 2" -> "Shape2") */
        for (char *q = b, *o = b;; q++)
            if (*q != ' ' && !(*o++ = *q))
                break;
}

#define SC_OSC 0xe8a840 /* the sections' colours */
#define SC_FILTER 0x48b4f0
#define SC_AMP 0x6cd070
#define SC_ENV1 0xc090ff
#define SC_ENV2 0xf080b0
#define SC_LFO 0x50d8c8
#define SC_SHAPER 0xf06048
#define SC_VOICE 0xc8c8d0
static u32 sec_color(const char *s)
{
    switch (s[0]) {
    case 'O': return SC_OSC; /* oscillators */
    case 'F': return SC_FILTER; /* filter */
    case 'A': return SC_AMP; /* amp */
    case 'E': return s[9] == '2' ? SC_ENV2 : SC_ENV1; /* envelopes 1 / 2 */
    case 'L': return SC_LFO; /* LFOs */
    case 'M': return UI_SYNTH; /* modulation, PERC's mixer */
    case 'S': return SC_SHAPER; /* DIRT's shaper, PERC's snare */
    case 'K': case 'T': return SC_OSC; /* PERC: kick, tom */
    case 'H': return SC_LFO; /* hihat */
    case 'C': return SC_FILTER; /* cymbal */
    case 'P': return SC_ENV1; /* percussion */
    default: return SC_VOICE; /* voice */
    }
}

/* a cell's value, each its own size (user, 2026-11-29): 16 px; too wide, first the space before a unit goes ("0.50 s" ->
 * "0.50s") and a number loses decimals ("0.0003" -> "0.00"); then 12 px; a name still too wide on two lines ("Osc1" /
 * "Pitch"), cut only past that */
static void value(char *s, int x, int y, int room)
{
    char v[24];
    for (char *q = s; q[0] && q[1] && ui_text_w(UI_M, s) > room; q++)
        if (q > s && q[0] == ' ' && q[-1] >= '0' && q[-1] <= '9' && (!q[2] || !q[3] || !q[4])) /* (a unit: 3 letters at most) */
            for (char *o = q; (o[0] = o[1]); o++)
                ;
    u32 n = 0;
    while (s[n])
        n++;
    int num = (s[0] >= '0' && s[0] <= '9') || ((s[0] == '-' || s[0] == '+') && s[1] >= '0' && s[1] <= '9');
    char *dot = s;
    while (*dot && *dot != '.')
        dot++;
    if (num && *dot)
        while (ui_text_w(UI_M, s) > room && s + n > dot) { /* decimals off the end (a unit after them stays) */
            char *e = s + n - 1;
            while (e > dot && !(*e >= '0' && *e <= '9'))
                e--;
            for (char *o = e; (o[0] = o[1]); o++)
                ;
            n--;
            if (e == dot) /* no digit after the dot: it just went */
                break;
            if (e == dot + 1) { /* the last decimal: the dot too */
                for (char *o = dot; (o[0] = o[1]); o++)
                    ;
                n--;
                break;
            }
        }
    if (ui_text_w(UI_M, s) <= room) {
        ui_text(x, y + 22, UI_M, UI_TEXT, 0, s);
        return;
    }
    if (ui_text_w(UI_S, s) <= room || num) {
        ui_fit(v, sizeof v, s, UI_S, room);
        ui_text(x, y + 24, UI_S, UI_TEXT, 0, v);
        return;
    }
    u32 k = n; /* two lines: at the last space or word start ("Osc1Pitch": before the P) whose first part fits */
    for (; k > 0; k--) {
        char c = s[k], d = s[k - 1];
        int up = c >= 'A' && c <= 'Z', dig = c >= '0' && c <= '9', low = d >= 'a' && d <= 'z';
        if (c != ' ' && !(up && (low || (d >= '0' && d <= '9'))) && !(dig && low)) /* (a space, "Osc1|Pitch", "Classic|9") */
            continue;
        u32 i = 0;
        for (; i < k && i < sizeof v - 1; i++)
            v[i] = s[i];
        v[i] = 0;
        if (ui_text_w(UI_S, v) <= room)
            break;
    }
    if (!k) { /* one long word: split with a hyphen ("Rectifi-" / "er") */
        u32 i = n - 3 < sizeof v - 2 ? n - 3 : sizeof v - 2; /* 3 letters at least on the second line */
        do {
            k = i--;
            for (u32 j = 0; j < k; j++)
                v[j] = s[j];
            v[k] = '-', v[k + 1] = 0;
        } while (k > 1 && ui_text_w(UI_S, v) > room);
    }
    ui_text(x, y + 20, UI_S, UI_TEXT, 0, v);
    ui_fit(v, sizeof v, s + k + (s[k] == ' '), UI_S, room);
    ui_text(x, y + 34, UI_S, UI_TEXT, 0, v);
}

u32 cfw_sed_pages(void *app, u32 slot)
{
    struct eng e;
    return eng_of(app, slot, &e) ? e.pages : 0;
}

/* a key of what the screen shows: redraw when it changes */
u32 cfw_sed_key(void *app, u32 slot, u32 page, u32 lit)
{
    struct eng e;
    if (!eng_of(app, slot, &e))
        return 1;
    u32 h = (page * 31 + lit) * 0x9e3779b9u ^ (u32)e.patch;
    for (u32 k = 0; k < NUM_KNOBS; k++) {
        char *sc;
        u32 id;
        if (item(&e, page, k, &sc, &id))
            h = h * FNV_PRIME ^ AT(&(float){raw_of(&e, id)}, 0, u32);
    }
    return h | 1;
}

static void set_val(const struct eng *e, u32 id, u32 vt, float v)
{
    cfw_patch_set(e->patch, id, vt, AT(&v, 0, u32));
    U8(e->sb, SLOT_MODIFIED) = 1; /* saved with the project, as the stock editor's knobs do */
}

/* parameter id turned by d detents (fine: Shift): an option a detent, else along its edit curve */
static void edit(const struct eng *e, u32 id, s32 d, int fine)
{
    char *pm = (char *)PTR(e->meta, META_PARAMS) + id * PARAM_SIZE;
    float v;
    if (U8(pm, PARAM_IS_ENUM)) {
        float lo = (float)AT(pm, PARAM_MIN, __fp16), hi = (float)AT(pm, PARAM_MAX, __fp16);
        v = raw_of(e, id) + (d > 0 ? 1.0f : -1.0f);
        set_val(e, id, PATCH_VT_SET_VALUE, v < lo ? lo : v > hi ? hi : v);
        return;
    }
    v = mapped_of(e, id) + (float)d * (fine ? 0.002f : 0.01f);
    v = v < 0.0f ? 0.0f : v > 1.0f ? 1.0f : v;
    set_val(e, id, PATCH_VT_SET_MAPPED, v);
}

/* knob k turned by d detents (fine: Shift) */
void cfw_sed_knob(void *app, u32 slot, u32 page, u32 k, s32 d, int fine)
{
    struct eng e;
    char *sc;
    u32 id;
    if (k < NUM_KNOBS && d && eng_of(app, slot, &e) && item(&e, page, k, &sc, &id))
        edit(&e, id, d, fine);
}

/* the knob grid (both screens): its left / right edge, the header's top, the cells' top, a cell's size */
enum { X0 = UI_LKEY_W + 4, X1 = 316, HY = UI_TOP_H + 2, GY = HY + 24, CW = (X1 - X0 - 4 * 3) / 5,
       CH = (UI_KEYS_Y - 2 - GY - 2 * 3) / 3 };
static void frame(int x, int y, u32 c, int on, int bar) /* a cell's ground: lit, a shade of c (and c's bar on top) */
{
    ui_rect(on ? ui_shade(c, 70) : UI_CELL, x, y, x + CW, y + CH, 4);
    if (on && bar)
        ui_rect(c, x, y, x + CW, y + 3, 0);
}

/* the screen; lit = the knob turned last (NUM_KNOBS: none), shown = its full name and value in the header */
struct mxt;
static const struct mxt *mx_of(const struct eng *e, u32 *ids);
void cfw_sed_draw(void *app, u32 slot, u32 page, u32 lit, int shown, int shift)
{
    struct eng e;
    char b[28], v[24];
    u32 ids[MX_IDS];
    ui_rect(UI_BG, 0, UI_TOP_H, 320, UI_KEYS_Y, 0);
    int ok = eng_of(app, slot, &e), mx = ok && mx_of(&e, ids);
    ui_leftkeys(shift ? "INIT" : "RANDOM", mx ? "MATRIX" : 0, 2, UI_SYNTH); /* (Shift + RANDOM: Init patch) */
    if (!ok) {
        ui_text(168, 110, UI_M, UI_SUB, OPT_CENTERX, "No patch on this synth");
        return;
    }
    if (e.et && page >= e.pages) /* (a page from before a model change: the last, as item() takes it) */
        page = e.pages - 1;
    /* the header: the page name and where it is; the synth and patch, or the knob being turned */
    if (e.et) { /* the page's name */
        const char *q = e.et->names;
        for (u32 i = 0; i < page; i++)
            while (*q++)
                ;
        ui_put_s(b, q);
    } else
        ui_put_u(ui_put_s(b, "PAGE "), page + 1);
    int pw = ui_text_w(UI_S, b);
    ui_text(X1, HY + 5, UI_S, UI_TEXT, OPT_RIGHTX, b);
    for (u32 i = 0; i < e.pages; i++) /* page dots, right to left before the name */
        ui_rect(i == page ? UI_TEXT : UI_DIM, X1 - pw - 10 - (int)(e.pages - i) * 9, HY + 9, X1 - pw - 4 - (int)(e.pages - i) * 9,
                HY + 15, 3);
    char *sc;
    u32 id;
    if (shown && lit < NUM_KNOBS && item(&e, page, lit, &sc, &id)) {
        char *pm = (char *)PTR(e.meta, META_PARAMS) + id * PARAM_SIZE;
        const char *sn = PTR(sc, SEC_NAME), *nm = PTR(pm, PARAM_NAME); /* in full: "Envelope 1 Attack", "Cutoff" */
        u32 nn = U32(pm, PARAM_NAME + 4);
        char *p = sn[0] == 'E' || sn[0] == 'L' || sn[0] == 'A' ? ui_put_s(ui_put_s(b, sn), " ") : b;
        nn = nn < (u32)(b + sizeof b - 1 - p) ? nn : (u32)(b + sizeof b - 1 - p);
        cfw_copy(p, nm, nn);
        p[nn] = 0;
        ui_text(X0 + 2, HY + 1, UI_M, sec_color(sn), 0, b);
        val_text(&e, id, v, sizeof v);
        ui_text(X0 + 8 + ui_text_w(UI_M, b), HY + 1, UI_M, UI_TEXT, 0, v);
    } else {
        void *nm = PTR(e.sb, SLOT_PATCH_NAME);
        u32 nn = U32(e.sb, SLOT_PATCH_NAME + 4);
        std_string st; /* stock's "Synth 3 (WTFM)" */
        fw_synth_title(&st, (char *)app + APP_SYNTHMGR, slot);
        take(b, sizeof b, &st);
        ui_text(X0 + 2, HY + 5, UI_S, UI_SUB, 0, b);
        int x = X0 + 8 + ui_text_w(UI_S, b);
        if (cfw_ptr_ok(nm)) {
            nn = nn < sizeof v - 1 ? nn : sizeof v - 1;
            cfw_copy(v, nm, nn);
            v[nn] = 0;
            ui_fit(b, sizeof b, v, UI_M, X1 - pw - 16 - (int)e.pages * 9 - x);
            ui_text(x, HY + 1, UI_M, UI_TEXT, 0, b);
        }
    }
    /* the 15 cells, as the knobs sit */
    for (u32 k = 0; k < NUM_KNOBS; k++) {
        int x = X0 + (int)(k % KNOB_COLS) * (CW + 3), y = GY + (int)(k / KNOB_COLS) * (CH + 3), on = k == lit;
        if (!item(&e, page, k, &sc, &id)) {
            ui_rect(UI_CARD, x, y, x + CW, y + CH, 4);
            continue;
        }
        char *pm = (char *)PTR(e.meta, META_PARAMS) + id * PARAM_SIZE;
        u32 c = sec_color(PTR(sc, SEC_NAME)), mn = AT(pm, PARAM_MIN, u16), en = U8(pm, PARAM_IS_ENUM);
        frame(x, y, c, on, 1);
        label(PTR(sc, SEC_NAME), PTR(pm, PARAM_NAME), U32(pm, PARAM_NAME + 4), b);
        ui_fit(v, sizeof v, b, UI_S, CW - 6);
        ui_text(x + 4, y + 6, UI_S, on ? UI_TEXT : c, 0, v);
        val_text(&e, id, b, sizeof b);
        if (cfw_str_is(b, "Free Running")) /* (the one stock option too long for a cell: "Free" says it) */
            b[4] = 0;
        value(b, x + 4, y, CW - 6);
        if (en) /* an option: its name is the picture */
            continue;
        s32 m = (s32)(mapped_of(&e, id) * 1000.0f);
        if ((mn & 0x8000) && (mn & 0x7fff))
            ui_bipolar(x + 4, y + CH - 9, CW - 8, 4, m - 500, 500, c, UI_GRID);
        else
            ui_bar(x + 4, y + CH - 9, CW - 8, 4, m, 1000, c, UI_GRID);
    }
}
/* ---- the mod matrix (VAP, WTFM; the MATRIX key): as FreePlay's Matrix, the knobs are the destinations, each on or
 * next to its own knob on TONE; knob 13 (and the top key, the encoder) picks the source; turning a knob sets the source's
 * amount on it. The engine's 6 slots are handed out behind the scenes: a mapping's own slot, else a free one (amount 0);
 * back at 0 the slot is free again. Shift + touch: the mapping off. ---- */
#define MX_SRC 13 /* the source knob */
static const struct mxt {
    u8 type, dest[NUM_KNOBS]; /* the destination option on each knob (NONE: the source knob) */
    char own[4][7];           /* the labels of knobs 0, 8, 9, 10 (the rest: mx_com) */
} mxts[] = {{4, {2, 12, 13, 8, 9, 3, 10, 5, 0, 1, 11, 6, 4, NONE, 7}, {"Mix", "PWM 1", "PWM 2", "Noise"}},
            {5, {7, 2, 3, 0, 1, 8, 13, 10, 4, 5, 6, 11, 9, NONE, 12}, {"FM", "Fb 1", "Fb 2", "Fb 2>1"}}};
static const char mx_com[NUM_KNOBS][7] = {"", "Shape1", "Shape2", "Pitch1", "Pitch2", "Cutoff", "F Dec", "F Sus", "", "",
                                          "", "W Sus", "A Sus", "Source", "Volume"};
static const char *mx_lab(const struct mxt *m, u32 k) { return mx_com[k][0] ? mx_com[k] : m->own[k ? k - 7 : 0]; }
static const char src_name[5][8] = {"Amp Env", "Env 1", "Env 2", "LFO 1", "LFO 2"};
static const u32 src_col[5] = {SC_AMP, SC_ENV1, SC_ENV2, SC_LFO, 0x4890f0};
static const u8 knob_kind[NUM_KNOBS] = {0, 0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 3, 2, 4, 4}; /* osc, filter, amp, env 2, voice */
static const u32 kind_col[5] = {SC_OSC, SC_FILTER, SC_AMP, SC_ENV2, SC_VOICE};

/* the engine's matrix table, and its MX_SLOTS slots' Src / Dest / Amt ids from the "Modulation" section (MX_IDS
 * items); 0 = no matrix */
static const struct mxt *mx_of(const struct eng *e, u32 *ids)
{
    const struct mxt *m = 0;
    for (u32 i = 0; i < 2 && !m; i++)
        if (e->et && e->et->type == mxts[i].type)
            m = &mxts[i];
    if (!m)
        return 0;
    char *s0 = PTR(e->meta, META_SECTIONS);
    u32 ns = (u32)((char *)PTR(e->meta, META_SECTIONS + 4) - s0) / SEC_SIZE;
    for (u32 i = 0; i < ns && i < SEC_MAX; i++) {
        char *sc = s0 + i * SEC_SIZE, *it = PTR(sc, SEC_ITEMS);
        if (!cfw_str_is(PTR(sc, SEC_NAME), "Modulation") || (u32)((char *)PTR(sc, SEC_ITEMS + 4) - it) != MX_IDS * SEC_ITEM_SIZE)
            continue;
        int ok = 1;
        for (u32 j = 0; j < MX_IDS; j++)
            ok &= (ids[j] = U32(it, j * SEC_ITEM_SIZE + SEC_ITEM_ID)) < 128; /* (every id a parameter's) */
        return ok ? m : 0;
    }
    return 0;
}

/* the slot mapping source src to the destination option dst (its amount not 0), -1 none */
static s32 mx_find(const struct eng *e, const u32 *ids, u32 src, u32 dst)
{
    for (u32 j = 0; j < MX_SLOTS; j++)
        if (raw_of(e, ids[MX_AMT(j)]) != 0.0f && (u32)raw_of(e, ids[MX_SRC_ID(j)]) == src && (u32)raw_of(e, ids[MX_DST(j)]) == dst)
            return (s32)j;
    return -1;
}

int cfw_sed_has_mx(void *app, u32 slot)
{
    struct eng e;
    u32 ids[MX_IDS];
    return eng_of(app, slot, &e) && mx_of(&e, ids);
}

u32 cfw_sed_mx_key(void *app, u32 slot, u32 src, u32 lit)
{
    struct eng e;
    u32 ids[MX_IDS], h = (src * 31 + lit) * 0x85ebca77u ^ 0x4d415458u;
    if (eng_of(app, slot, &e) && mx_of(&e, ids))
        for (u32 j = 0; j < MX_IDS; j++)
            h = h * FNV_PRIME ^ AT(&(float){raw_of(&e, ids[j])}, 0, u32);
    return h | 1;
}

/* knob k turned: src's amount on its destination. 1 = every slot is taken (nothing done) */
int cfw_sed_mx_knob(void *app, u32 slot, u32 src, u32 k, s32 d, int fine)
{
    struct eng e;
    u32 ids[MX_IDS];
    const struct mxt *m;
    if (k >= NUM_KNOBS || k == MX_SRC || !d || !eng_of(app, slot, &e) || !(m = mx_of(&e, ids)))
        return 0;
    s32 j = mx_find(&e, ids, src, m->dest[k]);
    for (u32 i = 0; j < 0 && i < MX_SLOTS; i++)
        if (raw_of(&e, ids[MX_AMT(i)]) == 0.0f) { /* a free slot: this source and destination */
            j = (s32)i;
            set_val(&e, ids[MX_SRC_ID(i)], PATCH_VT_SET_VALUE, (float)src);
            set_val(&e, ids[MX_DST(i)], PATCH_VT_SET_VALUE, (float)m->dest[k]);
        }
    if (j < 0)
        return 1;
    edit(&e, ids[MX_AMT(j)], d, fine);
    float a = raw_of(&e, ids[MX_AMT(j)]);
    if (a > -0.001f && a < 0.001f) /* back to about 0 (float steps miss it): exactly 0, the slot free again */
        set_val(&e, ids[MX_AMT(j)], PATCH_VT_SET_VALUE, 0.0f);
    return 0;
}

/* Shift + touch: knob k's mapping from src off (its slot free) */
void cfw_sed_mx_clear(void *app, u32 slot, u32 src, u32 k)
{
    struct eng e;
    u32 ids[MX_IDS];
    const struct mxt *m;
    s32 j;
    if (k < NUM_KNOBS && k != MX_SRC && eng_of(app, slot, &e) && (m = mx_of(&e, ids)) &&
        (j = mx_find(&e, ids, src, m->dest[k])) >= 0)
        set_val(&e, ids[MX_AMT(j)], PATCH_VT_SET_VALUE, 0.0f);
}

void cfw_sed_mx_draw(void *app, u32 slot, u32 src, u32 lit, int shown)
{
    struct eng e;
    u32 ids[MX_IDS];
    const struct mxt *m;
    char b[28], v[24];
    ui_rect(UI_BG, 0, UI_TOP_H, 320, UI_KEYS_Y, 0);
    ui_leftkeys(src_name[src], "MATRIX", 1, src_col[src]);
    if (!eng_of(app, slot, &e) || !(m = mx_of(&e, ids)))
        return;
    u32 used = 0;
    for (u32 j = 0; j < MX_SLOTS; j++)
        used += raw_of(&e, ids[MX_AMT(j)]) != 0.0f;
    ui_text(X1, HY + 5, UI_S, UI_TEXT, OPT_RIGHTX, "MATRIX");
    s32 lj = lit < NUM_KNOBS && lit != MX_SRC ? mx_find(&e, ids, src, m->dest[lit]) : -1;
    if (shown && lit < NUM_KNOBS && lit != MX_SRC) { /* the knob being turned: its destination in full and the amount */
        fmt_text(&e, ids[MX_DST(0)], (float)m->dest[lit], b, 21); /* (the name: Dest's own formatter; 20 characters) */
        ui_text(X0 + 2, HY + 1, UI_M, kind_col[knob_kind[lit]], 0, b);
        if (lj >= 0)
            val_text(&e, ids[MX_AMT(lj)], v, sizeof v);
        else
            ui_put_s(v, "off");
        ui_text(X0 + 8 + ui_text_w(UI_M, b), HY + 1, UI_M, UI_TEXT, 0, v);
    } else { /* the source and the slots */
        ui_text(X0 + 2, HY + 1, UI_M, src_col[src], 0, src_name[src]);
        ui_put_s(ui_put_u(b, used), " of " STR(MX_SLOTS) " slots");
        ui_text(X0 + 10 + ui_text_w(UI_M, src_name[src]), HY + 5, UI_S,
                used < MX_SLOTS ? UI_SUB : SC_SHAPER /* red: every slot taken */, 0, b);
    }
    for (u32 k = 0; k < NUM_KNOBS; k++) {
        int x = X0 + (int)(k % KNOB_COLS) * (CW + 3), y = GY + (int)(k / KNOB_COLS) * (CH + 3), on = k == lit;
        u32 c = kind_col[knob_kind[k]];
        if (k == MX_SRC) { /* the source knob: the five sources, the shown one lit */
            frame(x, y, src_col[src], on, 0);
            ui_text(x + 4, y + 6, UI_S, on ? UI_TEXT : UI_SUB, 0, mx_lab(m, k));
            ui_put_s(v, src_name[src]);
            value(v, x + 4, y, CW - 6);
            for (u32 i = 0; i < 5; i++)
                ui_rect(i == src ? src_col[i] : UI_GRID, x + 4 + (int)i * 10, y + CH - 9, x + 11 + (int)i * 10, y + CH - 5, 1);
            continue;
        }
        s32 j = mx_find(&e, ids, src, m->dest[k]);
        frame(x, y, src_col[src], on, 1);
        ui_fit(v, sizeof v, mx_lab(m, k), UI_S, CW - 6);
        ui_text(x + 4, y + 6, UI_S, on ? UI_TEXT : c, 0, v);
        if (j >= 0) {
            val_text(&e, ids[MX_AMT(j)], b, sizeof b);
            value(b, x + 4, y, CW - 6);
            ui_bipolar(x + 4, y + CH - 9, CW - 8, 4, (s32)(mapped_of(&e, ids[MX_AMT(j)]) * 1000.0f) - 500, 500,
                       src_col[src], UI_GRID);
        } else {
            ui_text(x + 4, y + 22, UI_M, UI_DIM, 0, "-");
        }
        for (u32 i = 0, n = 0; i < 5; i++) /* the other sources on this destination: a dot each, top right */
            if (i != src && mx_find(&e, ids, i, m->dest[k]) >= 0) {
                ui_rect(src_col[i], x + CW - 9 - (int)n * 8, y + 7, x + CW - 4 - (int)n * 8, y + 12, 2);
                n++;
            }
    }
}
#endif
