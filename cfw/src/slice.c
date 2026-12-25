/* FreePlay's shared core (the in-image code, always present): the menu hooks (the root menu: LFO / Matrix rows;
 * MIDI > CC Mapping), the edit helpers every feature uses (undo entry, project dirty, audio-IRQ edit lock, pad
 * refresh, menu rows) and the number / string writers. The 0.1 "Slice" submenu (x4 .. x64 on the held steps) is gone
 * (2026-11-22): the Slicer is a view of a Slice track's Start / End knob page (slicer.c).
 *
 * Hooks (data-only, see target.json): root menu builder literal, firmware version string. */
#include "slice.h"

/* ---- firmware imports (addresses in cfw/targets/<t>/symbols.ld) ----------------------- */
extern void *fw_menu_submenu_init(void *item, void *parent, const char *label, void *builder, u32 adj);
extern void *fw_menu_action_init(void *item, void *menu, const char *label, std_function *fn, u32 flag);
extern void fw_menu_build_root(void *ctx, void *menu);
extern int fw_fn_manager_word(void *dst, const void *src, int op);
extern void fw_undo_push(void *undo, const char *label);
extern void fw_audio_irq_off(void);
extern void fw_audio_irq_on(void);
extern volatile s32 fw_edit_lock_depth;

/* The boot screen and Settings > Version show this; it lives in the code cave, so seeing it
 * on the device proves the cave was flashed. */
#ifndef CFW_GUARD /* (K66: guard.c, in stock flash: readable without the appended records) */
const char cfw_version[] = CFW_VERSION_STRING;
#endif

/* ---- helpers --------------------------------------------------------------------------- */
void cfw_edit_lock(void)
{
    if (fw_edit_lock_depth == 0)
        fw_audio_irq_off();
    fw_edit_lock_depth++;
}

void cfw_edit_unlock(void)
{
    fw_edit_lock_depth--;
    if (fw_edit_lock_depth == 0)
        fw_audio_irq_on();
}

extern int fw_file_open(void *f, const char *path, u32 mode);
int cfw_fopen(void *f, const char *path, u32 mode)
{
    cfw_zero(f, FILE_OBJ_SIZE);
    if (fw_file_open(f, path, mode))
        return 1;
    if ((mode & FA_WRITE_NEW) != FA_WRITE_NEW || !cfw_str_is(path, "/FreePlay/")) /* (a new file there: the folder may be
                                                                                    * missing, FreePlay needs no files) */
        return 0;
    fw_f_mkdir("/FreePlay");
    cfw_zero(f, FILE_OBJ_SIZE);
    return fw_file_open(f, path, mode);
}

/* stock's progress callback (a std::function taking a float *), if set: the part done */
void cfw_progress(void *prog, float f)
{
    if (((const std_function *)prog)->manager)
        ((void (*)(void *, float *))(void *)((const std_function *)prog)->invoker)(prog, &f);
}

/* stock's file copy (the file system's vt + 0x2c: Save / Open Project's files, Save As ...), the same with the copy's
 * clusters taken first (a seek to its size, then back to 0): FatFs's one window on the FAT otherwise went back and
 * forth between the source's chain (read) and the copy's (a cluster taken: that FAT sector written back, both FATs) at
 * every cluster. As stock: its 10 KB buffer, the progress every 11 pieces and 1.0 at the end under 100 KB, the
 * result (0: a file didn't open; its callers don't look). Unlike stock, a failed read or write ends the copy there,
 * and a copy that then holds less than its taken clusters is deleted (their old card data is not the file's end). A
 * full card takes only the clusters it has: the copy keeps what fit, as stock's. */
#define COPY_PIECE 0x2800u
int cfw_file_copy(void *fs, const char *src, const char *dst, void *prog)
{
    u32 in[FILE_OBJ_SIZE / 4], out[FILE_OBJ_SIZE / 4];
    if (!cfw_fopen(in, src, FA_READ))
        return 0;
    int ok = cfw_fopen(out, dst, FA_WRITE_NEW);
    if (ok) {
        void *buf = PTR(fs, FSYS_BUF), *fil = PTR(out, FILE_FIL);
        u32 size = U32(PTR(in, FILE_FIL), FIL_SIZE), done = 0, w = COPY_PIECE;
        if (!fw_f_lseek(fil, size))
            fw_f_lseek(fil, 0);
        u32 held = U32(fil, FIL_SIZE); /* its size now: the clusters taken */
        for (u32 k = 0, n = COPY_PIECE; n == COPY_PIECE && w == n;) {
            n = (u32)fw_file_read(in, buf, COPY_PIECE);
            w = n > COPY_PIECE ? 0 : (u32)fw_file_write(out, buf, n); /* (-1: an error) */
            done += w <= n ? w : 0;
            if (++k == 11)
                k = 0, cfw_progress(prog, (float)done / (float)size);
        }
        if (done < 0x19000)
            cfw_progress(prog, 1.0f);
        fw_file_close(out);
        if (done < held)
            fw_f_unlink(dst);
    }
    fw_file_close(in);
    return ok;
}

/* no memset / memcpy in a CFW: one copy of each, volatile so the compiler makes no call out of them */
void cfw_zero(void *p, u32 n)
{
    for (u32 i = 0; i < n; i++)
        ((volatile u8 *)p)[i] = 0;
}

void cfw_copy(void *d, const void *s, u32 n)
{
    for (u32 i = 0; i < n; i++)
        ((volatile u8 *)d)[i] = ((const u8 *)s)[i];
}

char *cfw_put_strn(char *d, const char *s, u32 n) /* s copied into d[n] (cut to fit, ended): the end */
{
    u32 i = 0;
    for (; i + 1 < n && s[i]; i++)
        d[i] = s[i];
    d[i] = 0;
    return d + i;
}

char *cfw_put_str(char *p, const char *s)
{
    while (*s)
        *p++ = *s++;
    return p;
}

const char *cfw_nth(const char *s, u32 i)
{
    while (i--)
        while (*s++)
            ;
    return s;
}

char *cfw_put_mb(char *p, u32 kb)
{
    u32 t = (kb * 10u + 512u) >> 10; /* tenths of a MB (shifts: no address-like constant) */
    p = cfw_put_uint(p, t / 10);
    *p++ = '.';
    return cfw_put_uint(p, t % 10);
}

char *cfw_put_uint(char *p, u32 v)
{
    char tmp[10];
    int n = 0;
    do {
        u32 q = v / 10; /* (a multiply: no division helper) */
        tmp[n++] = (char)('0' + (v - q * 10));
        v = q;
    } while (v);
    while (n)
        *p++ = tmp[--n];
    return p;
}

/* ---- menu hooks ------------------------------------------------------------------------ */

#define ROOT_LFO_ROW 2       /* File, Samples, LFO, Matrix, ... */

/* Replaces the root "Menu" builder. Runs before the menu screen is shown when the menu opens,
 * and again when navigating back to the root (then the menu screen is already current). */
void cfw_menu_build_root(void *ctx, void *menu)
{
    fw_menu_build_root(ctx, menu);
    if (cfw_ext_ok()) {
        cfw_add_submenu(menu, "LFO", (void *)cfw_menu_build_lfo);
        cfw_add_submenu(menu, "Matrix", (void *)cfw_menu_build_matrix);
        /* up the list, under Samples: the menu keeps its items and their labels in two parallel lists */
        for (u32 off = SUB_ROWS; off <= SUB_LABELS; off += SUB_LABELS - SUB_ROWS) {
            void **a = PTR(menu, off), **e = PTR(menu, off + 4);
            u32 n = (u32)(e - a);
            if (n >= ROOT_LFO_ROW + 2) {
                void *x = a[n - 2], *y = a[n - 1];
                for (u32 i = n - 1; i >= ROOT_LFO_ROW + 2; i--)
                    a[i] = a[i - 2];
                a[ROOT_LFO_ROW] = x;
                a[ROOT_LFO_ROW + 1] = y;
            }
        }
        cfw_add_submenu(menu, "USB Audio", (void *)cfw_menu_build_usb);
        cfw_add_submenu(menu, "Jam", (void *)cfw_jam_menu);
    }
}

/* MIDI > CC Mapping > (channel): stock rows, then Load / Save Preset (ccpreset.c) */
extern void fw_menu_build_cc(void *ctx, void *menu, u32 channel);
void cfw_menu_build_cc(void *ctx, void *menu, u32 channel)
{
    fw_menu_build_cc(ctx, menu, channel);
    if (cfw_ext_ok())
        cfw_cc_append(ctx, menu, channel);
}

void cfw_add_submenu(void *menu, const char *label, void *build)
{
    fw_menu_submenu_init(fw_operator_new(SUBMENU_SIZE), menu, label, build, 0);
}

void cfw_add_action(void *ctx, void *menu, const char *label, void (*inv)(void *const *))
{
    std_function fn = {ctx, 0, fw_fn_manager_word, inv};
    void *item = fw_operator_new(ACTION_SIZE);
    fw_menu_action_init(item, menu, label, &fn, 0); /* (no destroy: fw_fn_manager_word's does nothing, all boards) */
}

/* ---- the edit -------------------------------------------------------------------------- */
/* Stock edit recipe (FUN_600d08c4): undo snapshot, then the project's two dirty flags. */
void cfw_edit_begin(void *ctrl, const char *label)
{
    fw_undo_push((char *)ctrl + CTRL_UNDO, label);
    CFW_DIRTY(ctrl, A);
    CFW_DIRTY(ctrl, B);
}

/* Redraw every step pad and side pad from the (edited) pattern, as Delete Steps does. */
void cfw_refresh_side(void *mode)
{
    for (int k = 0; k < PAD_ROWS * SIDE_COLS; k++)
        VFN(mode, MODE_VT_SIDE_REFRESH, void, int, int, int)(mode, k / SIDE_COLS, k % SIDE_COLS, 0);
}

void cfw_refresh_pads(void *ctrl)
{
    void *mode = PTR(ctrl, CTRL_MODE);
    for (int k = 0; k < PAD_ROWS * PAD_COLS; k++)
        VFN(mode, MODE_VT_PAD_REFRESH, void, int, int)(mode, k / PAD_COLS, k % PAD_COLS);
    cfw_refresh_side(mode);
}

