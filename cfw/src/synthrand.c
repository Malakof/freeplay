/* Randomize synth patch (Play+): Menu > Synths > <synth> > Randomize > Subtle / Medium / Wild / Undo / Compare A-B.
 *
 * Backstage "Randomise function for synth patch edit". Works on any PolySynth engine through the
 * patch's own metadata, the same way a knob turn in the patch editor does: for each parameter,
 * getParamValueEditMapped / setParamValueEditMapped (0..1 along the parameter's edit curve), each
 * set inside its own audio-IRQ edit lock like the patch editor's knob path, then the slot is marked
 * modified so the firmware saves it with the project.
 *
 *   Subtle  continuous params move up to +-8 % of their range around the current value
 *   Medium  continuous params move up to +-25 %
 *   Wild    every param (enums and the mod matrix too) gets a new value; cutoff, attack and
 *           release stay in a playable part of their range
 * Never touched: volume / gain, coarse and fine tune, glide, oversampling, unnamed placeholders.
 * Undo puts back exactly the values from before the last randomize of that synth.
 *
 * The menu stays open so you can press again while playing the synth. */
#include "slice.h"
#include "ui.h"

extern char fw_app_obj[];
extern void fw_menu_build_synth(void *ctx, void *menu, u32 slot);
extern void fw_toast_show(void *toast, const char *msg);
extern const u32 fw_topt_none; /* tiny_optional<float> "no value" bit pattern */

#define RAND_MAX_PARAMS 128
#define UNDO_MAGIC 0x554e444fu /* "UNDO" */

/* Shares the one-level Undo record. A is the parent, B the last draw.
 * The optional B snapshot never falls back to the small stock heap. */
struct macro_route {
    void *patch, *owner, *inst;
    u32 name, base;
    void *volatile dev;
    volatile u8 armed, filter;
};

struct rand_pair {
    struct macro_route route;
    void *meta, *owner, *instrument;
    u32 active; /* 0 disabled, 1 playing A, 2 playing B */
    u32 v[RAND_MAX_PARAMS];
};

struct rand_undo {
    u32 magic;
    void *patch; /* the patch object the values belong to */
    u32 slot;
    u32 n;
    u32 name; /* the patch's name (a hash): another patch loaded at the old one's address has its own */
    u32 v[RAND_MAX_PARAMS]; /* raw parameter values before the last randomize (float bits,
                               fw_topt_none = no value) */
    struct rand_pair *pair;
};

enum { MODE_SUBTLE, MODE_MEDIUM, MODE_WILD, MODE_EDIT = 4 }; /* | MODE_EDIT: from Edit patch (patchedit.c) */

/* ---- helpers ----------------------------------------------------------------------------- */
static struct cfw_rand *rand_state(void)
{
    struct cfw_rand *r = &cfw_ram.rand;
    if (r->magic != RAND_MAGIC) {
        r->magic = RAND_MAGIC;
        r->seed = 0;
        r->undo = 0;
    }
    return r;
}

void cfw_rand_reset(void)
{
    struct rand_undo *u = rand_state()->undo;
    if (u) {
        u->magic = 0;
        if (u->pair)
            u->pair->route.armed = 0;
    }
}

static u32 next_rand(struct cfw_rand *r)
{
    u32 x = r->seed;
    if (x == 0) /* first use: seed from the cycle counter */
        x = MEAS_CYC() ^ 0x9e3779b9u;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    if (x == 0)
        x = 0x2545f491u;
    r->seed = x;
    return x;
}

static float rand01(struct cfw_rand *r) /* [0, 1) */
{
    return (float)(next_rand(r) >> 8) * (1.0f / 16777216.0f);
}

static int has(const char *s, u32 len, const char *pat)
{
    for (u32 i = 0; i < len; i++) {
        u32 k = 0;
        while (pat[k] && i + k < len && s[i + k] == pat[k])
            k++;
        if (!pat[k])
            return 1;
    }
    return 0;
}

static float clamp01(float v)
{
    return v < 0.0f ? 0.0f : v > 1.0f ? 1.0f : v;
}

static void *slot_base(void *ctx, u32 slot)
{
    return (char *)PTR(ctx, MENU_CTX_APP) + APP_SYNTHMGR + slot * SYNTH_SLOT_SIZE;
}

/* (resident here, not in the appended block: Randomize runs without it; synthed.c uses them too)
 * a patch parameter: its raw value (vt PATCH_VT_GET_VALUE) or 0..1 knob position (_GET_MAPPED); fw_topt_none: unset */
u32 cfw_patch_get(void *patch, u32 id, u32 vt)
{
    u32 out = fw_topt_none;
    VFN(patch, vt, void, void *, u32)(&out, patch, id);
    return out;
}

/* set one (vt PATCH_VT_SET_VALUE / _MAPPED) as a stock knob change: under its own audio-interrupt lock, as the patch
 * editor does, so the interrupt never waits for more than one parameter */
void cfw_patch_set(void *patch, u32 id, u32 vt, u32 bits)
{
    if (patch == PTR((char *)fw_app_obj + APP_SYNTHMGR, SLOT_PATCH))
        cfw_macro_end(1);
    cfw_edit_lock();
    VFN(patch, vt, void, u32, const u32 *, u32)(patch, id, &bits, PATCH_SRC_KNOB);
    cfw_edit_unlock();
}

/* (each set is one stock-style knob change: cfw_patch_set) */
static float get_mapped(void *patch, u32 id, u32 *raw)
{
    *raw = cfw_patch_get(patch, id, PATCH_VT_GET_MAPPED);
    return AT(raw, 0, float);
}
static void set_mapped(void *patch, u32 id, u32 raw) { cfw_patch_set(patch, id, PATCH_VT_SET_MAPPED, raw); }
static u32 get_raw(void *patch, u32 id) { return cfw_patch_get(patch, id, PATCH_VT_GET_VALUE); }
static void set_raw(void *patch, u32 id, u32 raw) { cfw_patch_set(patch, id, PATCH_VT_SET_VALUE, raw); }

static char *param_at(void *patch, u32 i)
{
    char *meta = VFN(patch, PATCH_VT_METADATA, char *)(patch);
    return (char *)PTR(meta, META_PARAMS) + i * PARAM_SIZE;
}

static u32 param_count(void *patch)
{
    char *meta = VFN(patch, PATCH_VT_METADATA, char *)(patch);
    u32 n = (u32)((char *)PTR(meta, META_PARAMS + 4) - (char *)PTR(meta, META_PARAMS)) / PARAM_SIZE;
    return n > RAND_MAX_PARAMS ? RAND_MAX_PARAMS : n;
}

static void toast(void *ctx, const char *msg)
{
    fw_toast_show((char *)PTR(ctx, MENU_CTX_UI) + UI_TOAST, msg);
}

/* ---- the edit ----------------------------------------------------------------------------
 * Some parameters (an LFO's "Sync") change other parameters' metadata: "Ratio" turns from a free
 * 0..100 rate into a 0..15 tempo-division enum and the firmware remaps its value. So both the
 * randomize and the undo run in two batches: those switches first, then everything else read
 * against the final metadata. */
static u32 randomize_pass(struct cfw_rand *r, void *patch, int mode, int switches)
{
    u32 n = param_count(patch), changed = 0, mx[RAND_MAX_PARAMS / 32] = {0};
    char *meta = VFN(patch, PATCH_VT_METADATA, char *)(patch), *s0 = PTR(meta, META_SECTIONS);
    for (char *sc = s0; sc < (char *)PTR(meta, META_SECTIONS + 4); sc += SEC_SIZE) /* the mod matrix's parameters (the
                                     * "Modulation" section): Wild alone changes them (an amount = a slot in use) */
        if (cfw_str_is(PTR(sc, SEC_NAME), "Modulation"))
            for (char *it = PTR(sc, SEC_ITEMS); it < (char *)PTR(sc, SEC_ITEMS + 4); it += SEC_ITEM_SIZE)
                if (U32(it, SEC_ITEM_ID) < RAND_MAX_PARAMS)
                    mx[U32(it, SEC_ITEM_ID) >> 5] |= 1u << (U32(it, SEC_ITEM_ID) & 31);
    for (u32 i = 0; i < n; i++) {
        char *p = param_at(patch, i);
        if ((U8(p, PARAM_INVALIDATES) != 0) != (switches != 0))
            continue;
        const char *name = PTR(p, PARAM_NAME);
        u32 len = U32(p, PARAM_NAME + 4);
        u32 raw;
        float cur = get_mapped(patch, i, &raw);
        if (raw == fw_topt_none || !name || len == 0 || len > 64 ||
            AT(p, PARAM_MIN, u16) == AT(p, PARAM_MAX, u16))
            continue;
        if (has(name, len, "Volume") || has(name, len, "Gain") || has(name, len, "Tune") || /* (case-sensitive: */
            has(name, len, "Finetune") || has(name, len, "Glide") || has(name, len, "Oversampling")) /* "Finetune 2") */
            continue;
        float v;
        if (mode == MODE_WILD) {
            float lo = 0.0f, hi = 1.0f;
            if (has(name, len, "Cutoff"))
                lo = 0.3f; /* keep the filter audible */
            else if (has(name, len, "Attack"))
                hi = 0.45f;
            else if (has(name, len, "Release"))
                hi = 0.6f;
            v = lo + (hi - lo) * rand01(r);
        } else {
            if (U8(p, PARAM_IS_ENUM) || mx[i >> 5] >> (i & 31) & 1)
                continue;
            float amt = mode == MODE_SUBTLE ? 0.08f : 0.25f;
            v = clamp01(cur + (rand01(r) * 2.0f - 1.0f) * amt);
        }
        set_mapped(patch, i, AT(&v, 0, u32));
        changed++;
    }
    return changed;
}

static void restore_pass(void *patch, const u32 *values, u32 count, int switches)
{
    for (u32 i = 0; i < count; i++)
        if ((U8(param_at(patch, i), PARAM_INVALIDATES) != 0) == (switches != 0) && values[i] != fw_topt_none)
            set_raw(patch, i, values[i]);
}

static struct rand_undo *reserve(struct cfw_rand *r, int fallback)
{
    struct rand_undo *u = r->undo;
    if (!u) {
        u = cfw_try_state_new(sizeof *u + sizeof(struct rand_pair));
        if (u) {
            u->pair = (struct rand_pair *)(u + 1);
            u->pair->route.armed = 0;
            u->pair->active = 0;
        } else if (fallback && (u = cfw_state_new(sizeof *u)))
            u->pair = 0;
        if (u) {
            u->magic = 0;
            __asm__ volatile("dmb" ::: "memory");
            r->undo = u;
        }
    }
    return u;
}

/* the values before an edit, for Undo (one level) */
static struct rand_undo *snap(struct cfw_rand *r, void *patch)
{
    if (patch == PTR((char *)fw_app_obj + APP_SYNTHMGR, SLOT_PATCH))
        cfw_macro_end(1);
    struct rand_undo *u = reserve(r, 1);
    if (u) {
        u->magic = 0;
        if (u->pair)
            u->pair->active = 0;
        u->n = param_count(patch);
        for (u32 i = 0; i < u->n; i++)
            u->v[i] = get_raw(patch, i);
    }
    return u;
}

static u32 name_of(void *sb)
{
    const char *s = PTR(sb, SLOT_PATCH_NAME);
    u32 n = U32(sb, SLOT_PATCH_NAME + 4);
    return cfw_ptr_ok((void *)s) && n < 64 ? ui_fnv(n, s, n) : 0;
}

/* One performance route, for one transport run. Only the sequencer's
 * synchronous filter apply for a lock-only step scopes a possible write.
 * Never call a patch setter from the interrupt. */
extern u32 fw_synth_in(void *dev, const u32 *msg);

static struct macro_route *route(void)
{
    struct rand_undo *u = cfw_ram.rand.magic == RAND_MAGIC ? cfw_ram.rand.undo : 0;
    return u && u->pair ? &u->pair->route : 0;
}

static int bound(struct macro_route *m)
{
    char *sb = fw_app_obj + APP_SYNTHMGR;
    return U32(sb, 0) == 4 && PTR(sb, SLOT_INST) == m->inst && PTR(sb, SLOT_PATCH) == m->patch &&
           PTR(sb, SLOT_PATCH_CB) == m->owner && PTR(m->inst, INST_PATCH) == m->patch &&
           name_of(sb) == m->name;
}

void cfw_macro_filter(int entering)
{
    struct macro_route *m = route();
    if (m && m->armed)
        m->filter = entering;
}

/* Return the message word to deliver. Non-lock traffic always wins,
 * including another writer setting a value equal to the last output. */
u32 cfw_macro_word(void *dev, u32 word)
{
    struct macro_route *m = route();
    if (!m || !m->armed)
        return word;
    if (!m->filter || (word >> 24) > 127) {
        m->dev = 0;
        return word;
    }
    m->filter = 0;
    struct mod_save *s = cfw_mod_save_data();
    if (!s || !bound(m)) {
        m->armed = 0;
        return word;
    }
    s32 d = cfw_lfo_out(0) * s->l[0].depth * 24;
    s32 x = (s32)(word >> 24) + (d + (d < 0 ? -1638400 : 1638400)) / 3276800;
    u32 out = (word & 0x00ffffff) | ((u32)(x < 0 ? 0 : x > 127 ? 127 : x) << 24);
    m->base = word;
    m->dev = out != word ? dev : 0;
    return out;
}

static void release_macro(struct macro_route *m, int restore)
{
    m->armed = 0;
    if (restore && m->dev && bound(m)) {
        u32 msg[2] = {6, m->base};
        fw_synth_in(m->dev, msg);
    }
}

/* The sequencer still owns the old instrument here. Restore its
 * last written lock before switching to the per-step patch. */
void cfw_macro_cancel(void)
{
    struct macro_route *m = route();
    if (m && m->armed)
        release_macro(m, 1);
}

/* Main loop only. No pending write may outlive its device or patch. */
void cfw_macro_end(int restore)
{
    struct macro_route *m = route();
    if (!m || !m->armed)
        return;
    cfw_edit_lock();
    if (m->armed)
        release_macro(m, restore);
    cfw_edit_unlock();
}

static void inv_macro(void *const *f)
{
    void *ctx = f[0];
    if (U32(ctx, MENU_CTX_SYNTH_SLOT))
        return;
    if (U32(slot_base(ctx, 0), 0) != 4) {
        toast(ctx, "Use VAP on Synth 1");
        return;
    }
    struct rand_undo *u = reserve(rand_state(), 0);
    if (!u || !u->pair) {
        toast(ctx, "No room for LFO");
        return;
    }
    struct macro_route *m = &u->pair->route;
    if (m->armed) {
        cfw_macro_end(1);
        toast(ctx, "Filter locks Off");
        return;
    }
    if (cfw_seq_playing(PTR(ctx, MENU_CTX_APP))) {
        toast(ctx, "Stop to arm");
        return;
    }
    void *sb = slot_base(ctx, 0);
    m->inst = PTR(sb, SLOT_INST);
    m->patch = PTR(sb, SLOT_PATCH);
    m->owner = PTR(sb, SLOT_PATCH_CB);
    m->name = name_of(sb);
    if (!m->name || !cfw_ptr_ok(m->inst) || !m->patch || !m->owner || !bound(m)) {
        toast(ctx, "Check Synth 1");
        return;
    }
    m->dev = 0;
    m->filter = 0;
    __asm__ volatile("dmb" ::: "memory");
    m->armed = 1;
    toast(ctx, "LFO1 until Stop");
}

static void keep(struct rand_undo *u, void *sb, u32 slot)
{
    if (u) {
        u->magic = UNDO_MAGIC;
        u->patch = PTR(sb, SLOT_PATCH);
        u->name = name_of(sb);
        u->slot = slot;
    }
}

static int pair_size(void *meta, u32 n)
{
    return n && U32(meta, META_PARAMS + 4) - U32(meta, META_PARAMS) == n * PARAM_SIZE;
}

static void remember_draw(struct rand_undo *u, void *sb)
{
    if (!u || !u->pair || !u->name)
        return;
    struct rand_pair *b = u->pair;
    b->meta = VFN(u->patch, PATCH_VT_METADATA, void *)(u->patch);
    if (!pair_size(b->meta, u->n))
        return;
    b->owner = PTR(sb, SLOT_PATCH_CB);
    b->instrument = PTR(sb, SLOT_INST);
    for (u32 i = 0; i < u->n; i++) {
        b->v[i] = get_raw(u->patch, i);
        if ((b->v[i] == fw_topt_none) != (u->v[i] == fw_topt_none))
            return; /* No setter for changing a value back to unset. */
    }
    b->active = 2;
}

static int matches(void *patch, const u32 *values, u32 n)
{
    for (u32 i = 0; i < n; i++)
        if (get_raw(patch, i) != values[i])
            return 0;
    return 1;
}

static void do_compare(void *ctx)
{
    struct rand_undo *u = rand_state()->undo;
    u32 slot = U32(ctx, MENU_CTX_SYNTH_SLOT);
    if (slot >= SYNTH_SLOTS || !u || u->magic != UNDO_MAGIC || slot != u->slot ||
        !u->pair || !u->pair->active) {
        toast(ctx, "No A/B pair");
        return;
    }
    if (cfw_seq_playing(PTR(ctx, MENU_CTX_APP))) {
        toast(ctx, "Stop first");
        return;
    }
    struct rand_pair *b = u->pair;
    void *sb = slot_base(ctx, slot), *patch = PTR(sb, SLOT_PATCH);
    int to_a = b->active == 2;
    if (patch != u->patch || PTR(sb, SLOT_PATCH_CB) != b->owner || PTR(sb, SLOT_INST) != b->instrument ||
        name_of(sb) != u->name || VFN(patch, PATCH_VT_METADATA, void *)(patch) != b->meta ||
        !pair_size(b->meta, u->n) || !matches(patch, to_a ? b->v : u->v, u->n)) {
        u->magic = 0;
        toast(ctx, "Patch changed / A/B off");
        return;
    }
    const u32 *target = to_a ? u->v : b->v;
    for (int pass = 1; pass >= 0; pass--)
        restore_pass(patch, target, u->n, pass);
    U8(sb, SLOT_MODIFIED) = 1;
    if (!matches(patch, target, u->n)) {
        u->magic = 0;
        toast(ctx, "Check patch / A/B off");
        return;
    }
    b->active = to_a ? 1 : 2;
    toast(ctx, to_a ? "A / Original" : "B / Variation");
}

static void do_randomize(void *ctx, int mode)
{
    struct cfw_rand *r = rand_state();
    u32 slot = U32(ctx, MENU_CTX_SYNTH_SLOT);
    if (slot >= SYNTH_SLOTS)
        return;
    void *sb = slot_base(ctx, slot);
    void *patch = PTR(sb, SLOT_PATCH);
    if (!patch) {
        toast(ctx, "No patch on this synth");
        return;
    }
    struct rand_undo *u = snap(r, patch);
    u32 changed = 0;
    for (int pass = 1; pass >= 0; pass--) /* switches first */
        changed += randomize_pass(r, patch, mode & 3, pass);
    U8(sb, SLOT_MODIFIED) = 1;
    keep(u, sb, slot);
    remember_draw(u, sb);
    if (mode & MODE_EDIT) {
        toast(ctx, "Randomized. Shift + Back: undo");
        return;
    }
    char msg[40], *q = cfw_put_str(msg, mode == MODE_SUBTLE ? "Subtle: " : mode == MODE_MEDIUM ? "Medium: " : "Wild: ");
    q = cfw_put_uint(q, changed);
    q = cfw_put_str(q, " params changed");
    *q = 0;
    toast(ctx, msg);
}

static void do_undo(void *ctx)
{
    struct cfw_rand *r = rand_state();
    struct rand_undo *u = r->undo;
    u32 slot = U32(ctx, MENU_CTX_SYNTH_SLOT);
    if (slot >= SYNTH_SLOTS || !u || u->magic != UNDO_MAGIC || u->slot != slot) {
        toast(ctx, "Nothing to undo");
        return;
    }
    void *sb = slot_base(ctx, slot);
    void *patch = PTR(sb, SLOT_PATCH);
    if (patch != u->patch || param_count(patch) != u->n || name_of(sb) != u->name) { /* the synth got another patch
                                                             * (load, model change; at the old one's address too) */
        u->magic = 0;
        toast(ctx, "Patch changed, can't undo");
        return;
    }
    for (int pass = 1; pass >= 0; pass--)
        restore_pass(patch, u->v, u->n, pass);
    U8(sb, SLOT_MODIFIED) = 1;
    u->magic = 0; /* one level */
    toast(ctx, "Undone");
}

static void inv_subtle(void *const *f) { do_randomize(f[0], MODE_SUBTLE); }
static void inv_medium(void *const *f) { do_randomize(f[0], MODE_MEDIUM); }
static void inv_wild(void *const *f) { do_randomize(f[0], MODE_WILD); }
static void inv_compare(void *const *f) { do_compare(f[0]); }
static void inv_undo(void *const *f) { do_undo(f[0]); }

#ifdef PATCH_EDIT
/* Edit patch's keys (patchedit.c): RANDOM = Medium, INIT = stock's Init patch with the old values kept for Undo (the
 * new patch has the same parameters; its name stays "Init") */
extern void fw_init_patch(void **cap);
void cfw_rand_do(void *ctx) { do_randomize(ctx, MODE_MEDIUM | MODE_EDIT); }
void cfw_rand_undo(void *ctx) { do_undo(ctx); }
void cfw_rand_init(void *ctx)
{
    u32 slot = U32(ctx, MENU_CTX_SYNTH_SLOT);
    void *sb = slot_base(ctx, slot), *p = slot < SYNTH_SLOTS ? PTR(sb, SLOT_PATCH) : 0;
    struct rand_undo *u = p ? snap(rand_state(), p) : 0;
    fw_init_patch(&ctx);
    keep(u, sb, slot);
    toast(ctx, "Init patch. Shift + Back: undo");
}
#endif

/* ---- menus ------------------------------------------------------------------------------- */
void cfw_menu_build_rand(void *ctx, void *menu)
{
    cfw_add_action(ctx, menu, "Subtle", inv_subtle);
    cfw_add_action(ctx, menu, "Medium", inv_medium);
    cfw_add_action(ctx, menu, "Wild", inv_wild);
    cfw_add_action(ctx, menu, "Undo", inv_undo);
    cfw_add_action(ctx, menu, "Compare A-B", inv_compare);
}

/* Replaces the per-synth submenu builder (3-argument pointer-to-member call, slot in r2). */
void cfw_menu_build_synth(void *ctx, void *menu, u32 slot)
{
    fw_menu_build_synth(ctx, menu, slot);
    if (cfw_ext_ok()) /* (its hashes are ui.c's, in the appended block: safe start shows stock's menu) */
        cfw_add_submenu(menu, "Randomize", (void *)cfw_menu_build_rand);
    if (!slot && cfw_ext_ok())
        cfw_add_action(ctx, menu, "LFO1 Filter Locks", inv_macro);
}
