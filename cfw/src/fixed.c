/* Fixed Sample. Only explicit sample edits and a pad that creates a trig may write.
 * Never infer new notes from an Undo, a paste or a change of pattern. */
#include "slice.h"
#include "dlw.h"
#include "ui.h"

#define FIX_TAG 0x46583100u /* FX1 + track mask. Old cx_n was a count, at most 128. */

static u32 mask(const struct mod_save *m)
{
    return m && (m->cx_n & ~255u) == FIX_TAG ? m->cx_n & 255 : 0;
}

static int slot(void *st)
{
    s16 id = -1;
    return cfw_step_on(st) && cfw_param(st, SP_SAMPLE, &id) && (u32)id < POOL_SLOTS ? id : -1;
}

/* Count in the visible pattern, including pages beyond the first 16. First occurrence wins ties. */
static int source(void *app, u32 t, struct fixed_view *v, void *skip)
{
    u32 n;
    void *trk = cfw_app_track(app, t, &n);
    void *pm = (char *)app + APP_PATMGR, *pr = PTR(pm, PM_PROJECT);
    if (!trk || !n || n > NUM_STEPS || !cfw_ptr_ok(pr))
        return -1;
    u8 freq[POOL_SLOTS], ids[NUM_STEPS];
    cfw_zero(freq, sizeof freq);
    u32 h = ui_fnv(FNV_BASIS ^ U32(pm, PM_PLAYING) ^ (u32)trk, (char *)pr + PROJ_NAME, PROJ_NAME_LEN);
    u32 total = 0;
    for (u32 i = 0; i < n; i++) {
        void *st = VFN(trk, TRACK_VT_STEP, void *, int)(trk, i);
        int k = st == skip ? -1 : slot(st);
        ids[i] = (u8)k;
        if (k >= 0)
            freq[k]++, total++;
    }
    int best = -1;
    for (u32 i = 0; i < n; i++)
        if (ids[i] < POOL_SLOTS && (best < 0 || freq[ids[i]] > freq[best]))
            best = ids[i];
    if (v && best >= 0) {
        v->signature = ui_fnv(h, ids, n);
        v->hits = freq[best];
        v->other = (u8)(total - v->hits);
        v->merge = v->pick != best && freq[v->pick];
    }
    return best;
}

static void assign(void *st, int id)
{
    cfw_edit_lock();
    VFN(st, STEP_VT_SET_PARAM, void, int, int)(st, SP_SAMPLE, id);
    cfw_edit_unlock();
}

/* Stock creates the trig and takes its own Undo snapshot. Only follow that particular transition. */
void *cfw_fixed_before(void *app, u32 pad)
{
    if (pad >= LED_COLS * PAD_ROWS || pad % LED_COLS >= PAD_COLS || cfw_ram.view.shift ||
        !(mask(cfw_mod_save_data()) & (1u << (pad / LED_COLS))))
        return 0;
    void *grid = PTR((char *)app + APP_CTRL, CTRL_MODE);
    if (!cfw_is_step_grid(grid) || U8(grid, 0x18) || U8(grid, MODE_BANK))
        return 0;
    void *st = cfw_pad_step(app, pad);
    return st && !cfw_step_on(st) ? st : 0;
}

void cfw_fixed_after(void *app, u32 pad, void *st)
{
    if (!cfw_step_on(st) || st != cfw_pad_step(app, pad))
        return;
    u32 t = pad / LED_COLS;
    struct sample sm;
    int id = source(app, t, 0, st);
    if (id >= 0 && cfw_pool_sample(cfw_app_pool(app), (u32)id, &sm))
        assign(st, id);
}

static int candidate(void *app, struct fixed_view *v)
{
    struct sample sm;
    if (!cfw_pool_sample(cfw_app_pool(app), v->pick, &sm))
        return 0;
    v->pcm = sm.ch[0];
    v->frames = sm.frames;
    return 1;
}

int cfw_fixed_input(void *app, struct fixed_view *v, u32 t, u32 kind, u32 id, u32 val)
{
    struct mod_save *m = cfw_mod_save_data();
    if (!m || t >= MOD_TRACKS)
        return v->open = 0;
    int key = kind == IN_KEY;
    if (!v->open) {
        if (!key || id != BTN_TOP || !(cfw_ram.view.shift & 1))
            return 0;
        if (val == IN_PRESS) {
            v->pick = 0;
            int k = source(app, t, v, 0);
            if (k < 0)
                cfw_toast("Place a trig first");
            else {
                v->track = (u8)t;
                v->pick = v->base = (u8)k;
                v->merge = 0;
                v->open = candidate(app, v);
                if (!v->open)
                    cfw_toast("Sample missing");
            }
        }
        return 1;
    }
    if (key && id == BTN_BACK) {
        v->open = 0;
        return 1;
    }
    if (kind != IN_ENC && !(key && (id == BTN_CLICK || id == BTN_TOP || id == BTN_BOT))) {
        if (kind == IN_KNOB || kind == IN_PAD || (key && id != BTN_SHIFT && val == IN_PRESS))
            v->open = 0;
        return 0;
    }
    if (key && (val != IN_PRESS || id == BTN_TOP))
        return 1;
    struct fixed_view now;
    now.pick = v->pick;
    if (t != v->track || source(app, t, &now, 0) != v->base || v->signature != now.signature ||
        !candidate(app, &now) || v->pcm != now.pcm || v->frames != now.frames) {
        v->open = 0;
        cfw_toast("Source changed");
        return 1;
    }
    if (kind == IN_ENC) {
        for (u32 i = 0; i < POOL_SLOTS; i++) {
            now.pick = (u8)((now.pick + ((s32)val < 0 ? POOL_SLOTS - 1 : 1)) % POOL_SLOTS);
            if (candidate(app, &now)) {
                v->pick = now.pick;
                v->pcm = now.pcm;
                v->frames = now.frames;
                source(app, t, v, 0);
                break;
            }
        }
        return 1;
    }
    u32 bits = mask(m), bit = 1u << t;
    v->open = 0;
    if (id == BTN_CLICK && v->base != v->pick) {
        u32 n;
        void *trk = cfw_app_track(app, t, &n);
        if (!trk || n > NUM_STEPS)
            return 1;
        cfw_edit_begin((char *)app + APP_CTRL, "Fixed Sample");
        for (u32 i = 0; i < n; i++) {
            void *st = VFN(trk, TRACK_VT_STEP, void *, int)(trk, i);
            if (slot(st) == v->base)
                assign(st, v->pick);
        }
    }
    u32 next = id == BTN_CLICK ? bits | bit : bits & ~bit;
    if (next != bits) {
        if ((m->cx_n & ~255u) != FIX_TAG)
            m->cx[127] = 0; /* reserved for J27, never interpret historical chance pairs as routes */
        m->cx_n = FIX_TAG | next;
        cfw_mod_touch();
    }
    cfw_toast(id == BTN_CLICK ? "Fixed Sample on" : "Fixed Sample off");
    return 1;
}

void cfw_fixed_draw(void *app, const struct fixed_view *v, u32 t, u32 acc)
{
    struct sample sm;
    if (t != v->track || !cfw_pool_sample(cfw_app_pool(app), v->pick, &sm))
        return;
    char hits[8], other[8], index[8];
    ui_put_u(hits, v->base == v->pick ? 0 : v->hits);
    ui_put_u(other, v->other);
    ui_put_u(index, v->pick + 1u);
    const char *lab[3] = {"SAMPLE", "CHANGE", "KEEP"}, *val[3] = {index, hits, other};
    ui_text(168, 50, UI_M, UI_TEXT, OPT_CENTERX, sm.name);
    ui_text(168, 79, UI_S, UI_SUB, OPT_CENTERX, v->merge ? "Matching hits will join" :
            cfw_slicer_on(t) ? "Slice cuts stay" : "Click to apply");
    ui_text(168, 101, UI_S, acc, OPT_CENTERX, mask(cfw_mod_save_data()) & (1u << t) ? "Fixed Sample On" : "Fixed Sample Off");
    cfw_v3_boxes(lab, val, 0, V3_EDIT, acc, 3);
    ui_leftkeys("FIXED", "OFF", 0, acc);
}
