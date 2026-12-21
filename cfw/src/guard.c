/* The K66's guard (CFW_GUARD, target.json "guard"): FreePlay's code is in HEX records appended past the image, and
 * whether the Play's loader programs them is unproven. Every hook in stock flash goes to a stub (build.py writes them
 * from the hook table into the Auto Name room, also stock flash) that asks cfw_guard_ok() and then jumps to FreePlay's
 * function, or runs stock's instructions / callee: without the records the Play is stock, and says so once.
 *
 * The check: the block's header {magic, length, sum of the words after}, done once per block; the answer is a cookie in
 * the last word of cfw_ram's window, XORed with the block's sum: that RAM outlives a warm reset, and an update restarts
 * warm, so a cookie left by the block before (OK, BAD or SAID) does not answer for a new one, which is checked again.
 * (RAM is random at power-on: the answers are 32-bit values, and OK also needs the magic word.) cfw_ram_check zeroes
 * struct cfw_state only, so the cookie outlives it; a cookie that matches nothing just asks again. */
#include "slice.h"

#define OK 0x4f4b2101u
#define BAD 0x42414421u
#define SAID 0x42414423u /* BAD and the notice given */
#define COOKIE (*(volatile u32 *)CFW_GUARD_COOKIE)
_Static_assert(sizeof(struct cfw_state) <= CFW_GUARD_COOKIE - 0x1fff9000u, "the cookie word overlaps cfw_ram");

const char cfw_version[] = CFW_VERSION_STRING; /* (slice.c on the other boards) the version is readable as stock too */

extern const volatile u32 cfw_guard_block[]; /* symbols.ld: the appended block (target.json append.at) and its limit */
extern const u32 cfw_guard_limit[];
int cfw_guard_ok(void)
{
    const volatile u32 *w = cfw_guard_block;
    u32 id = w[2], c = COOKIE ^ id; /* (the block's sum: the answer is this block's) */
    int ok = w[0] == CFW_GUARD_MAGIC;
    if (ok && c == OK)
        return 1;
    if (c == BAD || c == SAID)
        return 0;
    u32 n = w[1];
    ok = ok && n >= 12 && !(n & 3) && n <= (u32)cfw_guard_limit - (u32)w; /* (a damaged length must not wrap) */
    if (ok) {
        u32 s = 0;
        for (u32 i = 3; i < n / 4; i++)
            s += w[i];
        ok = s == w[2];
    }
    COOKIE = (ok ? OK : BAD) ^ id;
    return ok;
}

/* the app's per-loop update without the block: stock's, and the notice once the screen is up */
extern void fw_app_update(void *app);
extern void fw_toast_show(void *toast, const char *msg);
void cfw_guard_update(void *app)
{
    fw_app_update(app);
    if ((COOKIE ^ cfw_guard_block[2]) == BAD && fw_millis > 4000) {
        COOKIE = SAID ^ cfw_guard_block[2];
        u32 ui = U32((char *)app + APP_LISTENER, LISTENER_UI);
        if (CFW_IS_RAM(ui))
            fw_toast_show((char *)ui + UI_TOAST, "FreePlay extras off: reinstall");
    }
}

/* The stubs' shared part. A stub (build.py guard_stubs) pushed the hook's lr and called this, its next halfword a
 * `b.w` to FreePlay's function, then the stock target (a `b.w`, or the stock instructions). This keeps r0-r3, r12 and
 * the flags (an entry hook may sit after a compare), asks, writes the hook's lr and the address to go on at (the
 * stub's return address, 4 bytes on without the block) over the two return addresses and pops it all: the target sees the
 * hook's registers, flags and stack. */
__asm__(".syntax unified\n .thumb\n .section .text.cfw_guard_common,\"ax\",%progbits\n .p2align 1\n"
        " .global cfw_guard_common\n .type cfw_guard_common, %function\n .thumb_func\n"
        "cfw_guard_common:\n"
        " push.w {r0, r1, r2, r3, r12, lr}\n mrs r0, apsr\n push {r0}\n bl cfw_guard_ok\n"
        " ldrd r1, r2, [sp, #24]\n cbnz r0, 1f\n adds r1, #4\n"
        "1: strd r2, r1, [sp, #24]\n pop {r0}\n msr apsr_nzcvq, r0\n pop.w {r0, r1, r2, r3, r12, lr}\n pop {pc}\n");
