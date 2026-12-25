/* Settings > Firmware's Version row (user, 2026-12-01: the boot is stock's again, FreePlay's animation moved to the
 * Firmware page). Resident on every board (hooks lead here); the page's drawing is bootanim.c. */
#include "slice.h"

/* Settings > Firmware (stock's builder, hooked in the Settings builder's literal pool): stock's rows, then its
 * "Version: ..." text row becomes a submenu row without rows, a shorter label in the same place: a click opens
 * FreePlay's page (sliceview.c WMODE_ABOUT, bootanim.c); any key leaves it (cfw_about_input). Stock's menu classes
 * (menu.c): an item +0x08 type (1 text), a submenu +0x28 / +0x2c its rows, +0x34 / +0x38 their labels, +0x0c their
 * count; a text row's deleting destructor is its vtable +0x04. */
extern void fw_menu_build_fw(void *ctx, void *menu);
extern void fw_menu_back(void *scr);
void cfw_menu_build_about(void *ctx, void *menu) { (void)ctx, (void)menu; } /* no rows: the page is the screen */
void cfw_menu_build_fw(void *ctx, void *menu)
{
    fw_menu_build_fw(ctx, menu);
    if (!cfw_ext_ok()) /* (the page is in the appended block / the K66's module) */
        return;
    u32 n = (U32(menu, SUB_ROWS + 4) - U32(menu, SUB_ROWS)) / 4;
    for (u32 i = 0; i < n; i++) {
        void *it = ((void **)PTR(menu, SUB_ROWS))[i];
        const char *l = ((const char **)PTR(menu, SUB_LABELS))[i];
        if (!cfw_ptr_ok(it) || U8(it, IT_TYPE) != IT_TEXT || !cfw_ptr_ok(l) || !cfw_str_is(l, "Version:"))
            continue;
        /* The stock label clips the release suffix even when selected. */
        cfw_add_submenu(menu, "FreePlay Jam " CFW_JAM_REVISION "  " CFW_BASE_VERSION, (void *)cfw_menu_build_about);
        void **rows = PTR(menu, SUB_ROWS);
        const char **labs = PTR(menu, SUB_LABELS);
        rows[i] = rows[n], labs[i] = labs[n];
        U32(menu, SUB_ROWS + 4) -= 4, U32(menu, SUB_LABELS + 4) -= 4, U32(menu, SUB_N) -= 1;
        VFN(it, IT_VT_DELETE, void)(it); /* the text row */
        return;
    }
}

/* the page's frames while the animation runs, in step with stock's (chrome.c ui_anim; every main-loop pass) */
void cfw_about_tick(void)
{
    struct cfw_view *v = &cfw_ram.view;
    if (v->wmode == WMODE_ABOUT && cfw_view_alive(v) && fw_millis - v->cursor < ABOUT_ANIM_MS)
        ui_anim(v->disp, (u32)v->slot);
}

/* the page: any key (a button or a pad) leaves it on its release, so stock never gets a release without its press; a
 * release whose press came before the page (the click that opened it) does nothing (v->mode: a press seen here); the
 * encoder's turns do nothing; knobs are stock's */
int cfw_about_input(u32 kind, u32 id, u32 val)
{
    struct cfw_view *v = &cfw_ram.view;
    (void)id;
    if (v->wmode != WMODE_ABOUT || !cfw_view_alive(v))
        return 0;
    if (kind == IN_ENC)
        return 1;
    if (kind > IN_KEY)
        return 0;
    if (val == IN_PRESS)
        v->mode = 1;
    else if (val == IN_RELEASE && v->mode && v->ctx)
        fw_menu_back(v->ctx);
    return 1;
}
