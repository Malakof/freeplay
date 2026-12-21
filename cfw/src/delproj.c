/* Menu > File > Delete Project (Backstage "Delete projects directly from the Play", 25 votes).
 *
 * Lists the saved projects (the folders in /Projects). Press a name once: a toast asks to press
 * it again; press it again within 3 s: the folder is deleted with the firmware's own recursive
 * delete (FUN_600aa6cc: f_opendir / f_readdir, f_unlink of every file and folder, then the folder
 * itself), and the menu goes back to File. The open project lives in /workspace, which this never
 * touches; deleting the saved copy of the open project is allowed (Save writes it again).
 *
 * With no saved projects the list is empty. Names longer than NAME_MAX, or with characters that would leave /Projects ('/', '\', "..",
 * a leading '.'), are not listed. */
#include "slice.h"

extern void fw_menu_build_file(void *ctx, void *menu);
extern void fw_menu_back(void *scr);
extern int fw_f_opendir(void *dir, const char *path);
extern int fw_f_readdir(void *dir, void *fno);
extern int fw_f_closedir(void *dir);
extern int fw_rmtree(void *unused, char *path, u32 path_size, void *fno); /* FatFs delete_node: path and its buffer size */

#define ROWS 24
#define NAME_MAX 31
#define ARM_MS 3000
#define PROJECTS "/Projects"

#define DELPROJ_MAGIC 0x44454c50u /* "DELP" */
struct delproj {
    u32 magic;
    void *ctx;
    u32 n;
    u32 armed; /* row + 1 that was pressed once, 0 = none */
    u32 armed_ms;
    char names[ROWS][NAME_MAX + 1];
};

static struct delproj *state(void) /* (FreePlay code has no writable sections: the pointer is in cfw_ram) */
{
    return cfw_state_get(&cfw_ram.delproj, sizeof(struct delproj), DELPROJ_MAGIC, 1);
}

static void say(void *ctx, const char *a, const char *name) /* the toast: a + name (it keeps 31 characters) */
{
    char msg[32], *p = cfw_put_strn(msg, a, sizeof msg);
    cfw_put_strn(p, name, (u32)(msg + sizeof msg - p));
    cfw_menu_toast(ctx, msg);
}

static int name_ok(const char *s)
{
    u32 n = 0;
    if (s[0] == 0 || s[0] == '.')
        return 0;
    for (; s[n]; n++)
        if (s[n] == '/' || s[n] == '\\' || n >= NAME_MAX)
            return 0;
    return 1;
}

static void row_pressed(void *const *storage) /* the capture word is the row's index */
{
    u32 i = (u32)storage[0];
    struct delproj *d = state();
    if (!d || i >= d->n)
        return;
    void *ctx = d->ctx;
    const char *name = d->names[i];
    u32 now = fw_millis;
    if (d->armed != i + 1 || now - d->armed_ms > ARM_MS) {
        d->armed = i + 1;
        d->armed_ms = now;
        say(ctx, "Again to delete ", name);
        return;
    }
    d->armed = 0;
    char path[sizeof PROJECTS + NAME_MAX + 2 + 256];
    u8 fno[FNO_SIZE] __attribute__((aligned(4)));
    *cfw_put_str(cfw_put_str(path, PROJECTS "/"), name) = 0;
    int err = fw_rmtree(0, path, sizeof path, fno); /* (a nested path past the buffer: an error, not an overrun) */
    if (!err) { /* and its Sustain / Release / LFO settings (mod.c): a new project of that name starts clean */
        fw_f_unlink(cfw_mod_file_path(path, name)); /* no such file: nothing to do */
    }
    say(ctx, err ? "Delete failed: " : "Deleted ", name);
    fw_menu_back(PTR(PTR(ctx, MENU_CTX_UI), UI_MENU_SCREEN)); /* back to File: the list is rebuilt */
}

#define DP_ROW static
void cfw_menu_build_delproj(void *ctx, void *menu)
{
    struct delproj *d = state();
    if (!d)
        return;
    u8 dir[DIR_SIZE] __attribute__((aligned(4)));
    u8 fno[FNO_SIZE] __attribute__((aligned(4)));
    d->ctx = ctx;
    d->n = 0;
    d->armed = 0;
    if (fw_f_opendir(dir, PROJECTS) == 0) {
        while (d->n < ROWS && fw_f_readdir(dir, fno) == 0) {
            const char *nm = (const char *)fno + FNO_NAME;
            if (nm[0] == 0)
                break;
            if (!(fno[FNO_ATTR] & AM_DIR) || (fno[FNO_ATTR] & AM_HID) || !name_ok(nm))
                continue;
            *cfw_put_str(d->names[d->n], nm) = 0;
            d->n++;
        }
        fw_f_closedir(dir);
    }
    for (u32 i = 0; i < d->n; i++)
        cfw_add_action((void *)i, menu, d->names[i], row_pressed); /* no saved projects: an empty list */
}

DP_ROW void cfw_delproj_row(void *menu)
{
    cfw_add_submenu(menu, "Delete Project", (void *)cfw_menu_build_delproj);
}

/* Replaces the "File" submenu builder: stock items, then "Delete Project". */
void cfw_menu_build_file(void *ctx, void *menu)
{
    fw_menu_build_file(ctx, menu);
    cfw_delproj_row(menu);
}

