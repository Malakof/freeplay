/* Synth presets per step (user, 2026-12-01; Play+). Stock keeps a Patch value on a synth trig (param 15, knob 2's bottom
 * row) but never plays it. Here a synth trig with a Patch lock plays with that patch; a trig without one with the synth's
 * own patch (Synths > Synth n > Patch), as a parameter lock does.
 *   - main loop (cfw_psw_tick, every 300 ms): the playing pattern's synth trigs' Patch locks; each patch not cached yet
 *     is made with the store's factory for the synth's model (vt[0]) and loaded by name (vt[3]), its name from the
 *     store's list for that model (vt[1], the list the Patch row counts in); each kept alive here, as many
 *     as the patterns lock (the table grows). An entry is keyed by its list index (the trig's lock), the name's hash
 *     kept: when the Menu closes (the lists change only there: Save patch / as), each slot's entries get their name's
 *     index in the list again (a save reorders it), one slot's list a pass; a name gone: the entry is never matched
 *     again and goes at the next eviction. (An entry of a slot's old model is never matched either.) A patch costs
 *     about 9.6 KB (its parameters), more than stock's DTCM heap can spare (its operator new stops the device when the
 *     heap runs out: all pads red, hardware 2026-12-14), so loads make their patches in a heap of their own in SDRAM
 *     (the patch heap, below), grown into the sample pool's free end as they need it. When samples want the room (a
 *     sample load, a USB take) the entries nothing uses go (no pattern buffer locks them, no instrument holds them:
 *     only the cache's reference left; under the edit lock, stock's release) and the heap's free bottom goes back to
 *     the pool. With the pool full the trig plays the synth's own patch (a toast says so);
 *   - the sequencer (hooks.c cfw_seq_param, a synth trig's Note read: just before its note): the synth's instrument gets
 *     the trig's patch (setPatch: it takes a reference; the old one stays owned by the cache or the synth's slot, so
 *     nothing is freed in the audio interrupt). The card is never read there.
 * The patch editor and the macros edit the synth's own patch (heard on unlocked trigs). */
#include "slice.h"
#include "ui.h"

#ifdef PATCH_STEP
extern char fw_app_obj[];
extern void fw_patch_list(void *out, void *mgr, u32 slot); /* the Patch row's names for a synth slot (std::vector) */
#define PSW_MAGIC 0x50535731u /* "PSW1" */
#define PSW_COST0 16384 /* a load's cost before one is measured (the largest measured so far is kept) */
#define PSW_ROOM 0x80000u /* the pool room samples keep from the patch heap: one insert's (a streamed sample's head 128 KB,
                           * a whole one under 256 KB: stream.c) or a USB take's ring (256 KB), with room to spare */
extern const char fw_patch_cb_vt[]; /* stock's shared_ptr control block vtable for a patch (FUN_600dbe04) */
extern u32 *fw_heap_free;           /* newlib-nano's free list (FUN_60150bf4): chunks {u32 size, next}, address order */
extern void *fw_impure;             /* newlib's reentrancy struct (stock's operator delete passes it) */
extern void fw_free_r(void *reent, void *p); /* newlib-nano _free_r: p's chunk into fw_heap_free's list, merged */

struct pe {                  /* a cache entry (made for one model; h: its name's hash) */
    u8 slot, model, used, _r; /* used: a pattern buffer locks it (the last pass) */
    u16 idx, next; /* next: remap's new idx */
    void *p;
    u32 *cb;
    u32 h;
};
struct psw {
    u32 magic, ms;
    u32 n, cap;              /* entries, the table's room */
    struct pe *c;            /* the table (in the patch heap) */
    u32 *other;              /* the free list not installed: the patch heap's, during a load stock's */
    u32 sent[2];             /* the patch heap list's last chunk {8, 0}: too small for any request (malloc takes 12
                              * and up), so the list is never empty and its head is in SDRAM while it is installed */
    u32 lo, hi;              /* the patch heap: its bottom (the pool's lowered end, its header there) and top (the
                              * arena's header); equal: empty (0: not set up) */
    u32 cost;                /* the largest patch heap cost of a load seen (0: none yet) */
    u32 refused;             /* the last load refused for room (slot << 16 | index, + 1; 0 none): its toast shown */
    u8 chk, menu;            /* slots to map again (bits); the Menu was shown */
    u8 nm_slot, nm_model;    /* the PATCH box's last name (cfw_psw_name): read from the card only when it changes */
    u16 nm_idx;
    u32 nm_ms;               /* (read again every 2 s: a patch saved meanwhile reorders the list) */
    char nm[24];
    void *later;             /* the patch heap's blocks deleted during a load: back in its list after it (part) */
};
_Static_assert(__builtin_offsetof(struct psw, n) == 8 && __builtin_offsetof(struct psw, c) == 16 &&
                   __builtin_offsetof(struct psw, lo) == 32 && __builtin_offsetof(struct psw, nm_slot) == 50 &&
                   __builtin_offsetof(struct psw, later) == 84 && sizeof(struct pe) == 20,
               "tests/vdev_patchsw.py: n +8, cap +12, c +16 (20 bytes an entry), lo / hi +32 / +36, nm_slot +50, later +84");

static struct psw *psw(int alloc)
{
    return cfw_state_get(cfw_pages_slot(PS_PSW, alloc), sizeof(struct psw), PSW_MAGIC, alloc);
}

static char *mgr(void) { return fw_app_obj + APP_SYNTHMGR; }

/* The patch heap (SDRAM): the sample pool's top, between its end (lowered for it; a header there, {bytes up to the
 * arena's header, PH_MAGIC, the pool's data start, 0}, which hooks.c arena() follows) and the arena. A load runs with
 * newlib's free list swapped for the heap's (swap), so what it makes comes from there (a request no chunk fits takes
 * stock's break, as before); operator delete (cfw_delete) gives a block back to its own memory's list. SDRAM is
 * write-back cached (stock's MPU region 8) and an SD read cleans its buffer's lines first and invalidates them after
 * (0x600c0f14): a line the buffer shared with a block the audio interrupt writes meanwhile (a patch playing, its control
 * block) would lose that write, so before a load the heap's free chunks are cut at cache lines (split): what a load
 * makes never shares a line with what was there. A block the load deletes stays out of the list until it is over
 * (cfw_delete, part): freed at once it would merge the cut pieces again (stock's load frees its path string before it
 * reads the file). All in the main loop (stock never allocates in an interrupt: its malloc lock is empty). */
#define SDRAM(a) ((u32)(a) >= 0x80000000u) /* (stock's heap and the stacks: DTCM) */
#define PH_HDR 16u
#define PH_STEP 0x10000u /* the heap grows 64 KB at a time (more for a dearer load) */

/* p's block into free list *l, not the one installed (stock's free with *l installed for the call: address order,
 * merged with its neighbours) */
static void put(u32 **l, void *p)
{
    u32 *t = fw_heap_free;
    fw_heap_free = *l;
    fw_free_r(fw_impure, p);
    *l = fw_heap_free;
    fw_heap_free = t;
}

/* stock's operator delete (entry hook at 0x601509ec: every C++ delete, FreePlay's too): p's block to the list of its
 * memory. The list installed is stock's (DTCM; at boot its head is 0), during a load the patch heap's (its head in
 * SDRAM: the sentinel keeps one there); a block of the other memory goes to the list not installed, a patch heap block
 * deleted during a load to later (linked through its first word: a block has 8 bytes at least). (Blocks in SDRAM and
 * loads exist only through the tick, which runs with the extras there.) */
void cfw_delete(void *p)
{
    struct psw *s;
    if (!p || (!SDRAM(p) && !SDRAM(fw_heap_free)) || !(s = psw(0)))
        fw_free_r(fw_impure, p);
    else if (SDRAM(p) != SDRAM(fw_heap_free))
        put(&s->other, p);
    else
        *(void **)p = s->later, s->later = p;
}

static void swap(struct psw *s) /* a load's start and end: the other list installed */
{
    u32 *t = fw_heap_free;
    fw_heap_free = s->other;
    s->other = t;
}

/* the two lists sorted by memory (a block given back by stock's free() itself, not operator delete, lands in the list
 * installed): stock's keeps no SDRAM chunk, the patch heap's nothing else; the blocks a load deleted back in its list */
static void part(struct psw *s)
{
    for (void *q = s->later, *nx; q; q = nx)
        nx = *(void **)q, put(&s->other, q);
    s->later = 0;
    for (u32 k = 0; k < 2; k++) {
        u32 **l = k ? &s->other : &fw_heap_free, *pv = 0, n = 0;
        for (u32 *c = *l, *nx; c && n < 8192; c = nx, n++) {
            nx = (u32 *)c[1];
            if (SDRAM(c) == k) {
                pv = c;
                continue;
            }
            if (pv)
                pv[1] = (u32)nx;
            else
                *l = nx;
            if (k)
                fw_free_r(fw_impure, c + 1);
            else
                put(&s->other, c + 1);
        }
    }
}

static void join(struct psw *s) /* the patch heap's neighbouring free chunks one again (split's pieces) */
{
    for (u32 *c = s->other; c; c = (u32 *)c[1])
        while (c[1] && (u32)c + c[0] == c[1]) {
            u32 *n = (u32 *)c[1];
            c[0] += n[0], c[1] = n[1];
        }
}

/* every free chunk of the patch heap cut at cache lines: [a, a2) [a2, e2) [e2, e), the outer pieces under 40 bytes
 * (8 at least: a chunk's size and link), too small for an SD read's buffer (a sector or more) */
static void split(struct psw *s)
{
    for (u32 *c = s->other; c; c = (u32 *)c[1]) {
        u32 a = (u32)c, e = a + c[0], a2 = (a + 31) & ~31u, e2 = e & ~31u;
        a2 += a2 - a && a2 - a < 8 ? 32 : 0;
        e2 -= e - e2 && e - e2 < 8 ? 32 : 0;
        if (e2 <= a2)
            continue;
        if (e2 < e) {
            u32 *q = (u32 *)e2;
            q[0] = e - e2, q[1] = c[1], c[1] = e2, c[0] = e2 - a;
        }
        if (a2 > a) {
            u32 *q = (u32 *)a2;
            q[0] = e2 - a2, q[1] = c[1], c[1] = a2, c[0] = a2 - a;
        }
    }
}

static u32 big(const struct psw *s, u32 *sum) /* the patch heap's largest free chunk (and all of them) */
{
    u32 b = 0, t = 0;
    for (const u32 *c = s->other; c; c = (const u32 *)c[1])
        b = c[0] > b ? c[0] : b, t += c[0];
    if (sum)
        *sum = t;
    return b;
}

/* the pool's end at lo, the patch heap's bottom: its header there first (none at the arena: the heap empty), then the
 * pool's capacity */
static void set_lo(struct psw *s, void *pl, u32 st, u32 lo)
{
    if (lo != s->hi) {
        u32 *h = (u32 *)lo;
        h[0] = s->hi - lo, h[2] = st, h[3] = 0;
        __asm__ volatile("dmb" ::: "memory");
        h[1] = PH_MAGIC;
    }
    __asm__ volatile("dmb" ::: "memory");
    U32(pl, POOL_CAP) = (lo - st) / 2;
    s->lo = lo;
}

/* n more bytes (32 multiples) for the patch heap: the pool's end lowered by them, not into its samples nor while a
 * USB take is armed (its ring sits under the end), the header written there first; 1 done */
static int grow(struct psw *s, u32 n)
{
    void *pl = cfw_app_pool(fw_app_obj);
    if (!pl || cfw_usb_take())
        return 0;
    u32 st = U32(pl, POOL_DATA), end = st + U32(pl, POOL_CAP) * 2, lo = end - n;
    if (!s->hi && U32(end, 4) == ARENA_MAGIC && U32(end, 8) == st)
        s->lo = s->hi = end;
    if (!s->hi || end != s->lo || lo < U32(pl, POOL_USED) || lo <= st || lo > end)
        return 0;
    u32 *c = (u32 *)(lo + PH_HDR);
    c[0] = (end == s->hi ? end : end + PH_HDR) - (u32)c; /* (the old header's room too) */
    set_lo(s, pl, st, lo);
    put(&s->other, c + 1);
    return 1;
}

/* the patch heap's free bottom back to the pool (its end raised over it; all of it free: the end back at the arena) */
static void shrink(struct psw *s)
{
    void *pl = cfw_app_pool(fw_app_obj);
    u32 *c = s->other;
    if (!pl || s->lo == s->hi || (u32)c != s->lo + PH_HDR || cfw_usb_take())
        return;
    u32 st = U32(pl, POOL_DATA), e = (u32)c + c[0], lo = (e - PH_HDR) & ~7u;
    lo -= e - PH_HDR - lo ? 8 : 0; /* (what stays below the next block: none, or a chunk of 12 bytes) */
    lo = e >= s->hi ? s->hi : lo;
    if (st + U32(pl, POOL_CAP) * 2 != s->lo || lo < s->lo + 64)
        return;
    s->other = (u32 *)c[1]; /* (c: the list's head, its lowest chunk) */
    u32 *q = (u32 *)(lo + PH_HDR); /* (what stays above the new header: free again) */
    if (lo != s->hi && (u32)q < e)
        q[0] = e - (u32)q, put(&s->other, q + 1);
    set_lo(s, pl, st, lo);
}

/* the synth slot's model now (Synths > Synth n > Model) */
static u32 model_of(u32 slot) { return U32(mgr(), slot * SYNTH_SLOT_SIZE); }

/* a cache entry for patch idx of the slot's model now: an entry made for another model never goes to the instrument
 * (it would get a patch its engine does not know, in the audio interrupt) */
static int cached(const struct psw *s, u32 slot, u32 idx)
{
    u32 model = model_of(slot);
    for (u32 i = 0; i < s->n; i++)
        if (s->c[i].slot == slot && s->c[i].idx == idx && s->c[i].model == model)
            return (int)i;
    return -1;
}

/* the slot's Patch row list (stock FUN_600db8e4): std::vector of {u32 length, const char *name} into v; its count */
static u32 plist(u32 **v, u32 slot)
{
    fw_patch_list(v, mgr(), slot);
    return v[0] && v[1] >= v[0] ? (u32)(v[1] - v[0]) / 2 : 0;
}
static int pname_ok(u32 *const *v, u32 cnt, u32 idx) { return idx < cnt && cfw_ptr_ok((void *)v[0][2 * idx + 1]) && v[0][2 * idx] < 64; }
static void plist_free(u32 **v)
{
    if (v[0])
        fw_sized_delete(v[0], (u32)((char *)v[2] - (char *)v[0]));
}
static u32 pname_hash(u32 *const *v, u32 idx) { return ui_fnv(FNV_BASIS, (const void *)v[0][2 * idx + 1], v[0][2 * idx]); }

/* patch idx's name in synth slot's list; 0 = none (the PATCH box of a held trig, pages.c; the list reads the card:
 * once per patch, again after 2 s) */
const char *cfw_psw_name(u32 slot, u32 idx)
{
    struct psw *s = psw(1);
    u32 m = model_of(slot);
    if (!s)
        return 0;
    if (s->nm_slot != slot + 1 || s->nm_idx != idx || s->nm_model != m || fw_millis - s->nm_ms > 2000) {
        u32 *v[3] = {0, 0, 0}, cnt = plist(v, slot);
        s->nm[0] = 0;
        if (pname_ok(v, cnt, idx)) {
            u32 k = v[0][2 * idx] < sizeof s->nm - 1 ? v[0][2 * idx] : sizeof s->nm - 1;
            cfw_copy(s->nm, (const char *)v[0][2 * idx + 1], k);
            s->nm[k] = 0;
        }
        plist_free(v);
        s->nm_slot = (u8)(slot + 1), s->nm_idx = (u16)idx, s->nm_model = (u8)m, s->nm_ms = fw_millis;
    }
    return s->nm[0] ? s->nm : 0;
}

/* key 3 on a synth trig's PATCH row (stock 0x600e0bd0 -> 0x600c8928: the patch picker, which loads each pick into the
 * synth: hardware 2026-12-04, every trig changed): with trigs held (stock's selection) no picker, so stock's knob edit
 * writes the held trigs' Patch lock (param 15) and the synth keeps its own patch */
extern void fw_patch_key(void *app, u32 slot, void *fn);
void cfw_patch_key(void *app, u32 slot, void *fn)
{
    const char *pairs = PTR((char *)app + APP_CTRL + CTRL_SEL, SEL_PAIRS);
    if (cfw_ext_ok() && cfw_ptr_ok(pairs) && U32(pairs, PAIRS_COUNT))
        return; /* (the caller destroys fn) */
    fw_patch_key(app, slot, fn);
}

/* load patch idx of synth slot's model into a new cache entry (main loop); a failure is cached too (p 0: not tried again) */
static void load(struct psw *s, u32 slot, u32 idx)
{
    char *m = mgr();
    void *store = PTR(m, SYNTHMGR_STORE);
    u32 model = model_of(slot);
    if (!cfw_ptr_ok(store)) /* (room: the caller's) */
        return;
    void **vt = *(void ***)store; /* (vt[0] returns through its first argument: out, this, model) */
    u32 *v[3] = {0, 0, 0}, cnt = plist(v, slot);
    void *p = 0;
    u32 h = 0;
    if (pname_ok(v, cnt, idx)) {
        h = pname_hash(v, idx);
        std_string nm; /* a std::string of the name (short: in place) */
        u32 n = v[0][2 * idx];
        nm.p = n < 16 ? nm.buf : fw_operator_new(n + 1);
        if (nm.p) {
            cfw_copy(nm.p, (const char *)v[0][2 * idx + 1], n);
            nm.p[n] = 0, nm.n = n;
            if (n >= 16)
                nm.cap = n;
            void *raw[1] = {0};
            ((void (*)(void *, void *, u32))vt[0])(raw, store, model); /* a new patch of that model */
            p = raw[0];
            if (p && !(VFN(store, 0xc, u32, std_string *, void *, u32)(store, &nm, p, 1) & 0xff))
                p = 0; /* (not loaded: the patch leaks rather than risk its delete path) */
            cfw_str_free(&nm);
        }
    }
    plist_free(v);
    u32 *cb = p ? fw_operator_new(16) : 0;
    if (cb)
        cb[0] = (u32)fw_patch_cb_vt, cb[1] = 1, cb[2] = 1, cb[3] = (u32)p; /* (the cache's reference: evict drops it) */
    s->c[s->n].slot = (u8)slot, s->c[s->n].model = (u8)model, s->c[s->n].idx = (u16)idx;
    s->c[s->n].p = cb ? p : 0, s->c[s->n].cb = cb;
    s->c[s->n].h = h;
    __asm__ volatile("" ::: "memory"); /* (the entry whole before the audio interrupt sees it: cfw_psw_note) */
    s->n++;
}

/* the entries no instrument holds (nothing but the cache's reference) and, unless all, no buffer locks: out, their
 * patches released as stock does (main loop, under the edit lock: the audio interrupt neither reads the cache nor takes
 * a reference meanwhile) */
static void evict(struct psw *s, u32 all)
{
    u32 k = 0;
    cfw_edit_lock();
    for (u32 i = 0; i < s->n; i++) {
        u32 *cb = s->c[i].cb;
        if ((s->c[i].used && !all) || (cb && cb[1] != 1)) {
            if (k != i)
                cfw_copy(&s->c[k], &s->c[i], sizeof s->c[0]);
            k++;
        } else if (cb) {
            cb[1] = 0;
            VFN(cb, 8, void)(cb); /* (dispose: the patch) */
            if (--cb[2] == 0)
                VFN(cb, 0xc, void)(cb); /* (the control block) */
        }
    }
    s->n = k;
    struct pe *t = k ? 0 : s->c; /* (none left: the table goes too, so the patch heap can empty) */
    u32 sz = s->cap * sizeof *t;
    if (t)
        s->c = 0, s->cap = 0;
    cfw_edit_unlock();
    if (t)
        fw_sized_delete(t, sz);
}

/* room for one load: a free chunk of the patch heap twice the dearest load so far (the heap grown for it, else the
 * entries nothing uses out), then the chunks cut at cache lines; 0 none (the pool full, or no arena: FreePlay's states
 * outside SDRAM) */
static int room(struct psw *s)
{
    u32 need = 2 * (s->cost ? s->cost : PSW_COST0);
    if (!SDRAM(s))
        return 0;
    if (!s->other)
        s->sent[0] = 8, s->other = s->sent;
    part(s);
    join(s);
    if (big(s, 0) < need && !grow(s, (need + PH_STEP - 1) & ~(PH_STEP - 1))) {
        evict(s, 0); /* (its frees merge: put) */
        if (big(s, 0) < need)
            return 0;
    }
    split(s);
    return 1;
}

/* the table twice as big (during a load: in the patch heap), swapped in under the edit lock */
static void more(struct psw *s)
{
    u32 m = s->cap ? 2 * s->cap : 16;
    struct pe *t = fw_operator_new(m * sizeof *t), *old = s->c;
    if (!t)
        return;
    cfw_copy(t, old, s->n * sizeof *t);
    cfw_edit_lock();
    s->c = t, s->cap = m;
    cfw_edit_unlock();
    if (old)
        fw_sized_delete(old, m / 2 * sizeof *t);
}

/* synth slot's entries (of its model now) to their names' places in its list now (under the edit lock: no two entries
 * share a place meanwhile); a name gone: never matched again */
static void remap(struct psw *s, u32 slot)
{
    u32 *v[3] = {0, 0, 0}, cnt = plist(v, slot), model = model_of(slot);
    for (u32 i = 0; cnt && i < s->n; i++) /* (the places found first, the audio interrupt on) */
        if (s->c[i].slot == slot && s->c[i].model == model) {
            u32 j = 0;
            while (j < cnt && !(pname_ok(v, cnt, j) && pname_hash(v, j) == s->c[i].h))
                j++;
            s->c[i].next = j < cnt ? (u16)j : 0xffff;
        }
    cfw_edit_lock();
    for (u32 i = 0; cnt && i < s->n; i++)
        if (s->c[i].slot == slot && s->c[i].model == model)
            s->c[i].idx = s->c[i].next;
    cfw_edit_unlock();
    plist_free(v);
}

/* the patches the synth trigs of one pattern buffer lock: their entries marked used; the first one not cached yet to
 * *miss (slot << 16 | index) */
static void scan(struct psw *s, char *buf, u32 *miss)
{
    for (u32 t = MOD_TRACKS; t < NUM_TRACKS; t++) {
        void *trk = buf + BUF_TRACK0 + t * BUF_TRACK_STRIDE;
        u32 len = VFN(trk, TRACK_VT_LEN, u32)(trk);
        for (u32 k = 0; k < len && k < NUM_STEPS; k++) {
            void *st = VFN(trk, TRACK_VT_STEP, void *, int)(trk, (int)k);
            s16 d = -1, ix = 0;
            if (!cfw_step_on(st))
                continue;
            VFN(st, STEP_VT_GET_PARAM, u32, u32, s16 *)(st, SP_DEVICE, &d);
            if (d < DEV_SYNTH0 || d >= DEV_SYNTH0 + DEV_SYNTH_N || !(VFN(st, STEP_VT_GET_PARAM, u32, u32, s16 *)(st, SP_PATCH, &ix) & 0xff) || ix < 0)
                continue;
            int i = cached(s, (u32)d - DEV_SYNTH0, (u32)ix);
            if (i >= 0)
                s->c[i].used = 1;
            else if (miss && *miss == ~0u)
                *miss = ((u32)d - DEV_SYNTH0) << 16 | (u32)ix;
        }
    }
}

/* every 300 ms (one card read at most): the Menu closed: the entries mapped again; then the shown pattern's locks, and
 * while a switch is queued the next pattern's too (the other buffer holds it), so its first trigs play their patches:
 * one load a pass (a load reads the card, ~0.3 s on a slow one: hardware 2026-12-05) */
void cfw_psw_tick(void *app)
{
    struct psw *s = psw(1);
    char *seq = PTR(app, APP_SEQ_PTR), *pv = PTR((char *)app + APP_CTRL + CTRL_SEL, SEL_PVIEW);
    void *ui = PTR((char *)app + APP_LISTENER, LISTENER_UI);
    if (!s || fw_millis - s->ms < 300 || !cfw_ptr_ok(seq) || !cfw_ptr_ok(pv) || !cfw_ptr_ok(ui))
        return;
    s->ms = fw_millis;
    u32 in = PTR(ui, UI_CUR_SCREEN) == PTR(ui, UI_MENU_SCREEN);
    if (s->menu && !in)
        s->chk = (1u << SYNTH_SLOTS) - 1;
    s->menu = (u8)in;
    while (s->chk) {
        u32 slot = (u32)__builtin_ctz(s->chk), any = 0;
        s->chk &= (u8)~(1u << slot);
        for (u32 i = 0; i < s->n; i++)
            any |= s->c[i].slot == slot;
        if (any) {
            remap(s, slot);
            return;
        }
    }
    u32 miss = ~0u, f0, f1;
    for (u32 i = 0; i < s->n; i++)
        s->c[i].used = 0;
    scan(s, pv, &miss);
    scan(s, pv == seq + SEQ_BUF0 ? seq + SEQ_BUF0 + SEQ_BUF_STRIDE : seq + SEQ_BUF0, /* (its entries kept either way) */
         (s32)U32((char *)app + APP_PATMGR, PM_QUEUED) >= 0 ? &miss : 0);
    if (miss == ~0u)
        return;
    if (!room(s)) { /* the pool full: the trig plays the synth's own patch */
        if (s->refused != miss + 1)
            s->refused = miss + 1, cfw_toast("Memory full: patch not loaded");
        return;
    }
    big(s, &f0);
    swap(s); /* (the load's blocks: the patch heap's) */
    if (s->n == s->cap)
        more(s);
    if (s->n < s->cap)
        load(s, miss >> 16, miss & 0xffff);
    swap(s);
    part(s);
    big(s, &f1);
    s->cost = f0 - f1 < 0x100000u && f0 - f1 > s->cost ? f0 - f1 : s->cost;
    s->refused = 0;
}

/* the pool wants room (a sample load, a USB take: hooks.c, usbaudio.c): with less than PSW_ROOM free, the entries no
 * pattern locks go, then, still short, those no instrument plays (reloaded when room is back), and the patch heap's
 * free bottom goes back each time */
void cfw_psw_room(void)
{
    struct psw *s = psw(0);
    void *pl = cfw_app_pool(fw_app_obj);
    for (u32 all = 0; all < 2 && s && pl && s->lo != s->hi && s->lo - U32(pl, POOL_USED) < PSW_ROOM; all++) {
        evict(s, all);
        part(s);
        join(s);
        shrink(s);
    }
}

/* the sequencer reads a synth trig's Note (audio interrupt): its synth gets the trig's patch, or its own */
void cfw_psw_note(void *st)
{
    struct psw *s = psw(0);
    s16 d = -1, ix = -1;
    if (!s || !cfw_ptr_ok(st))
        return;
    VFN(st, STEP_VT_GET_PARAM, u32, u32, s16 *)(st, SP_DEVICE, &d);
    if (d < DEV_SYNTH0 || d >= DEV_SYNTH0 + DEV_SYNTH_N)
        return;
    u32 slot = (u32)d - DEV_SYNTH0;
    char *sl = mgr() + slot * SYNTH_SLOT_SIZE;
    void *inst = PTR(sl, SLOT_INST), *want = PTR(sl, SLOT_PATCH);
    u32 *cb = PTR(sl, SLOT_PATCH_CB);
    if (VFN(st, STEP_VT_GET_PARAM, u32, u32, s16 *)(st, SP_PATCH, &ix) & 0xff) {
        int i = ix >= 0 ? cached(s, slot, (u32)ix) : -1;
        if (i >= 0 && s->c[i].p)
            want = s->c[i].p, cb = s->c[i].cb;
    }
    if (!cfw_ptr_ok(inst) || !want || !cb || PTR(inst, INST_PATCH) == want)
        return;
    if (!slot)
        cfw_macro_cancel(); /* no return to a per-step patch */
    void *sp[2] = {want, cb};
    cb[1]++; /* (setPatch takes this reference over) */
    VFN(inst, 0, void, void **)(inst, sp);
}
#endif
