/* MIDI > CC Mapping > (channel) > Load Preset / Save Preset (Backstage "CC presets for MIDI mode", Play+, Play RT).
 *
 * The stock CC Mapping keeps 8 CC numbers per channel in the project (project + 0x201 + channel * 8, channels
 * Jack 1..16 then USB 1..16). A preset is those 8 numbers. Save Preset writes the channel's numbers to one of
 * eight slots, kept in /Projects/cfwCC for every project. Load Preset lists the used slots, then the synths
 * (ccpresets.h, slots marked 255 stay as they are). The stock rows show the new numbers when the list is
 * opened again: the menu goes back after a load. A file the card failed to read is read again before a save, never
 * written over. */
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
    u32 loaded; /* 1: the file read (or none), 2: the card failed */
    struct cc_store s;
    char names[CC_SLOTS][ROW_NAME_LEN];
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

static void store_load(struct cc_ui *u)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    if (u->loaded == 1)
        return;
    u->loaded = 1;
    if (!cfw_fopen(f, CC_FILE, FA_READ))
        return;
    struct cc_store r;
    int n = fw_file_read(f, &r, sizeof r);
    if (n == (int)sizeof r && r.magic == CC_MAGIC)
        cfw_copy(&u->s, &r, sizeof r);
    else if (n < 0)
        u->loaded = 2; /* the card failed: read again with the next list */
    fw_file_close(f);
}

static int store_save(struct cc_ui *u) /* 0: not saved */
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    u->s.magic = CC_MAGIC;
    if (u->loaded != 1 || !cfw_fopen(f, CC_FILE, FA_WRITE_NEW))
        return 0;
    int ok = fw_file_write(f, &u->s, sizeof u->s) == (int)sizeof u->s;
    return fw_file_close(f) && ok;
}

static u8 *table(struct cc_ui *u)
{
    return (u8 *)PTR(u->ctx, MENU_CTX_PROJ) + PROJ_CC + u->channel * 8;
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
    const u8 *src = table(u);
    for (u32 i = 0; i < 8; i++)
        u->s.cc[k][i] = src[i];
    u->s.used |= 1u << k;
    char msg[32];
    *cfw_put_str(cfw_put_str(msg, "Saved as "), u->names[k]) = 0; /* (its row's name, build_save) */
    cfw_menu_toast(u->ctx, store_save(u) ? msg : "Card error: not saved");
    fw_menu_back(PTR(PTR(u->ctx, MENU_CTX_UI), UI_MENU_SCREEN));
}

static void build_load(void *ctx, void *menu)
{
    struct cc_ui *u = ui();
    (void)ctx;
    if (!u)
        return;
    store_load(u);
    for (u32 k = 0; k < CC_SLOTS; k++)
        if (u->s.used & (1u << k)) {
            user_name(u, k);
            add_row(menu, u->names[k], k, inv_load);
        }
    for (u32 i = 0; i < CC_FACTORY_N; i++)
        add_row(menu, (const char *)factory(i) + 8, CC_SLOTS + i, inv_load);
}

static void build_save(void *ctx, void *menu)
{
    struct cc_ui *u = ui();
    (void)ctx;
    if (!u)
        return;
    store_load(u);
    for (u32 k = 0; k < CC_SLOTS; k++) {
        user_name(u, k);
        add_row(menu, u->names[k], k, inv_save);
    }
}

/* after the stock rows of a channel's list (cfw_menu_build_cc, slice.c) */
void cfw_cc_append(void *ctx, void *menu, u32 channel)
{
    struct cc_ui *u = ui();
    if (!u || channel >= DEV_SYNTH0) /* (the 32 MIDI channels: Jack, USB) */
        return;
    u->ctx = ctx;
    u->channel = channel;
    cfw_add_submenu(menu, "Load Preset", (void *)build_load);
    cfw_add_submenu(menu, "Save Preset", (void *)build_save);
}
