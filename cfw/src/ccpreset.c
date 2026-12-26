/* MIDI > CC Mapping > (channel) > Load Preset / Save Preset / Preview CC / Send CC.
 *
 * The stock CC Mapping keeps 8 CC numbers per channel in the project (project + 0x201 + channel * 8, channels
 * Jack 1..16 then USB 1..16). A preset is those 8 numbers. Save Preset writes the channel's numbers to one of
 * eight slots, kept in /Projects/cfwCC for every project. Load Preset lists the used slots, then the synths
 * (ccpresets.h, slots marked 255 stay as they are). The stock rows show the new numbers when the list is
 * opened again: the menu goes back after a load. Every save rechecks the file. If the read-open failed, only exclusive
 * creation is allowed. Existing files are updated in place after a complete, valid read. */
#include "slice.h"

#include "ccpresets.h"

extern void fw_menu_back(void *scr);

#define CC_FILE "/Projects/cfwCC"
#define CC_MAGIC 0x43434631u /* "CCF1" */
#define CC_SLOTS 8
#define ROW_NAME_LEN 8

struct cc_store {
    u32 magic;
    u32 used; /* bit = slot */
    u8 cc[CC_SLOTS][8];
};

/* state: the channel whose menu is open, the slots, the row labels */
struct cc_ui {
    u32 magic;
    void *ctx;
    u32 channel;
    struct cc_store s;
    /* These sibling menus cannot be open together. Load, Save and
     * Preview rebuild the user labels each time they open. */
    union {
        char names[CC_SLOTS][ROW_NAME_LEN];
        u32 live;
    };
};

/* factory preset k in the packed table: its 8 CC numbers, its name right after them */
static const u8 *factory(u32 k)
{
    const u8 *p = cc_factory;
    while (k--) {
        p += 8;
        while (*p++)
            ;
    }
    return p;
}

static struct cc_ui *ui(void)
{
    return cfw_state_get(cfw_pages_cc(1), sizeof(struct cc_ui), CC_MAGIC, 1);
}

/* 1: valid, 0: failed open (possibly missing), -1: failed read or close.
 * Unknown data must survive both an unsuccessful open and a short read. */
static int store_read(void *f, struct cc_store *s)
{
    if (!cfw_fopen(f, CC_FILE, FA_READ))
        return 0;
    int n = fw_file_read(f, s, sizeof *s);
    return fw_file_close(f) && n == (int)sizeof *s && s->magic == CC_MAGIC ? 1 : -1;
}

static void store_load(struct cc_ui *u)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    if (store_read(f, &u->s) != 1)
        u->s.used = 0;
}

static u8 *table(struct cc_ui *u)
{
    return (u8 *)PTR(u->ctx, MENU_CTX_PROJ) + PROJ_CC + u->channel * 8;
}

#define CC_CREATE_NEW (FA_WRITE | 0x04) /* FatFs FA_CREATE_NEW refuses an existing path. */

static int store_save(struct cc_ui *u, u32 k)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    struct cc_store next;
    int found = store_read(f, &next);
    if (found < 0 || !cfw_fopen(f, CC_FILE, found ? FA_WRITE : CC_CREATE_NEW))
        return 0;
    if (!found) {
        cfw_zero(&next, sizeof next);
        next.magic = CC_MAGIC;
    }
    cfw_copy(next.cc[k], table(u), 8);
    next.used |= 1u << k;
    int ok = fw_file_write(f, &next, sizeof next) == (int)sizeof next;
    if (!fw_file_close(f) || !ok)
        return 0;
    cfw_copy(&u->s, &next, sizeof next);
    return 1;
}

static void user_name(struct cc_ui *u, u32 k)
{
    char *p = cfw_put_str(u->names[k], "User ");
    p = cfw_put_uint(p, k + 1);
    *p = 0;
}

/* a row: the capture word is its number (slice.c cfw_add_action) */
#define add_row(menu, label, index, inv) cfw_add_action((void *)(index), menu, label, inv)

/* the project is marked changed, as a stock edit does */
static void changed(void *ctx)
{
    void *ctrl = PTR(ctx, MENU_CTX_CTRL);
    CFW_DIRTY(ctrl, A);
    CFW_DIRTY(ctrl, B);
}

/* index: 0..7 a user slot, then the synths */
static void inv_load(void *const *fnp)
{
    struct cc_ui *u = ui();
    u32 idx = (u32)fnp[0];
    if (!u || !u->ctx)
        return;
    const u8 *src = idx < CC_SLOTS ? u->s.cc[idx] : factory(idx - CC_SLOTS);
    u8 *dst = table(u);
    for (u32 i = 0; i < 8; i++)
        if (src[i] < 128)
            dst[i] = src[i];
    changed(u->ctx);
    char msg[33]; /* (stock's toast holds 32: "Loaded Elektron Analog Four MKII") */
    char *p = cfw_put_str(msg, "Loaded ");
    cfw_put_strn(p, idx < CC_SLOTS ? u->names[idx] : (const char *)src + 8, (u32)(msg + sizeof msg - p));
    cfw_menu_toast(u->ctx, msg);
    fw_menu_back(PTR(PTR(u->ctx, MENU_CTX_UI), UI_MENU_SCREEN));
}

static void inv_save(void *const *fnp)
{
    struct cc_ui *u = ui();
    u32 k = (u32)fnp[0];
    if (!u || !u->ctx || k >= CC_SLOTS)
        return;
    char msg[32];
    *cfw_put_str(cfw_put_str(msg, "Saved as "), u->names[k]) = 0; /* (its row's name, build_save) */
    cfw_menu_toast(u->ctx, store_save(u, k) ? msg : "Card error: check file");
    fw_menu_back(PTR(PTR(u->ctx, MENU_CTX_UI), UI_MENU_SCREEN));
}

/* Preview resolves skipped slots against the live channel on every click.
 * Eight three-digit numbers plus seven spaces fit the stock 32-byte toast. */
#define CC_CURRENT (CC_SLOTS + CC_FACTORY_N)
static void inv_preview(void *const *fnp)
{
    struct cc_ui *u = ui();
    u32 idx = (u32)fnp[0];
    if (!u || !u->ctx || idx > CC_CURRENT || u->channel >= DEV_SYNTH0)
        return;
    const u8 *dst = table(u);
    const u8 *src = idx == CC_CURRENT ? dst : idx < CC_SLOTS ? u->s.cc[idx] : factory(idx - CC_SLOTS);
    char msg[33], *p = msg;
    for (u32 i = 0; i < 8; i++) {
        if (i)
            *p++ = ' ';
        u32 value = src[i] < 128 ? src[i] : dst[i];
        if (value < 128)
            p = cfw_put_uint(p, value);
        else
            *p++ = '-';
    }
    *p = 0;
    cfw_menu_toast(u->ctx, msg);
}

static void preset_rows(void *menu, void (*inv)(void *const *))
{
    struct cc_ui *u = ui();
    if (!u)
        return;
    store_load(u);
    if (inv == inv_preview)
        add_row(menu, "Current", CC_CURRENT, inv);
    for (u32 k = 0; k < CC_SLOTS; k++)
        if (u->s.used & (1u << k)) {
            user_name(u, k);
            add_row(menu, u->names[k], k, inv);
        }
    for (u32 i = 0; i < CC_FACTORY_N; i++)
        add_row(menu, (const char *)factory(i) + 8, CC_SLOTS + i, inv);
}

static void build_load(void *ctx, void *menu)
{
    (void)ctx;
    preset_rows(menu, inv_load);
}

static void build_preview(void *ctx, void *menu)
{
    (void)ctx;
    preset_rows(menu, inv_preview);
}

static void build_save(void *ctx, void *menu)
{
    struct cc_ui *u = ui();
    (void)ctx;
    if (!u)
        return;
    for (u32 k = 0; k < CC_SLOTS; k++) {
        user_name(u, k);
        add_row(menu, u->names[k], k, inv_save);
    }
}

/* A second set of controllers on the same channel, outside the eight
 * lock slots. Opening the list or turning the selector never transmits. */
static void live_choice(void *const *fnp)
{
    (void)fnp;
}

extern int cfw_live_cc(u32 channel, u32 number, u32 value);
static void live_send(void *const *fnp)
{
    struct cc_ui *u = ui();
    u32 value = (u32)*fnp;
    if (!u || !u->ctx || u->channel >= DEV_SYNTH0 || u->live >= 8 || value > 127)
        return;
    u32 cc = (u->live < 4 ? 80 : 98) + u->live;
    const u8 *dst = table(u);
    for (u32 i = 0; i < 8; i++)
        if (dst[i] == cc) {
            cfw_menu_toast(u->ctx, "In CC Mapping");
            return;
        }
    if (!cfw_live_cc(u->channel, cc, value)) {
        cfw_menu_toast(u->ctx, "Busy or port unseen");
        return;
    }
    char msg[32];
    char *p = cfw_put_uint(cfw_put_str(msg, u->channel < 16 ? "Queue Jack " : "Queue USB "), 1 + (u->channel & 15));
    p = cfw_put_uint(cfw_put_str(p, " CC"), cc);
    *cfw_put_uint(cfw_put_str(p, " = "), value) = 0;
    cfw_menu_toast(u->ctx, msg);
}

extern void *fw_menu_option_init(void *, void *, const char *, u32 *, u32, const char *const *, const std_function *);
extern int fw_fn_manager_word(void *, const void *, int);

static void build_live(void *ctx, void *menu)
{
    (void)ctx;
    struct cc_ui *u = ui();
    if (!u)
        return;
    static const char *const names[] = {"CC80","CC81","CC82","CC83","CC102","CC103","CC104","CC105"};
    static const char *const levels[] = {"Send 0","Send 16","Send 32","Send 48","Send 64",
                                          "Send 80","Send 96","Send 112","Send 127"};
    /* Stock rebuilds the submenu after a selector edit. Keep a valid
     * choice, but never treat an old user label as a controller index. */
    if (u->live >= 8)
        u->live = 0;
    std_function fn = {0, 0, fw_fn_manager_word, live_choice};
    fw_menu_option_init(fw_operator_new(OPTION_SIZE), menu, "Control", &u->live, 7, names, &fn);
    for (u32 i = 0; i < 9; i++)
        add_row(menu, levels[i], i == 8 ? 127 : i * 16, live_send);
}

/* after the stock rows of a channel's list (cfw_menu_build_cc, slice.c) */
void cfw_cc_append(void *ctx, void *menu, u32 channel)
{
    struct cc_ui *u = ui();
    if (!u || channel >= DEV_SYNTH0) /* (the 32 MIDI channels: Jack, USB) */
        return;
    if (u->channel != channel)
        u->live = 0;
    u->ctx = ctx;
    u->channel = channel;
    cfw_add_submenu(menu, "Load Preset", (void *)build_load);
    cfw_add_submenu(menu, "Save Preset", (void *)build_save);
    cfw_add_submenu(menu, "Preview CC", (void *)build_preview);
    cfw_add_submenu(menu, "Send CC", (void *)build_live);
}
