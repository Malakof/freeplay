/* Crash reports, part 1 (user, 2026-11-20): the action trail and the fault handler. In the image's own code area (the
 * cave): it must work even when the appended code is missing or broken.
 *
 * The record lives at the end of the UI RAM window (cfw_ui_ram): the start-up code leaves that RAM alone, so a record
 * survives the reset the handler makes (not a power-off). debug.c writes it to /FreePlay/crash.txt on the next boot.
 *
 * The trail: the last TRAIL_N things FreePlay saw (screens, panels, keys, knobs), each {ms, code, arg}. The fault
 * handler (HardFault and the three configurable faults; their vector literals point here) copies the stacked
 * registers and the fault status registers into the record and resets the device. */
#include "slice.h"
#include "ui.h"


struct cfw_dbg *cfw_dbg(void)
{
    struct cfw_dbg *g = CFW_DBG;
    if (g->magic != DBG_MAGIC) { /* cold boot: RAM holds anything */
        cfw_zero(g, sizeof *g);
        g->magic = DBG_MAGIC;
    }
    return g;
}

void cfw_trail(u32 code, u32 arg)
{
    struct cfw_dbg *g = cfw_dbg();
    g->trail[g->n % TRAIL_N] = (fw_millis & 0xffffu) << 16 | (code & 0xffu) << 8 | (arg & 0xffu);
    g->n++;
}

/* the handler proper: sp = the stacked frame {r0 r1 r2 r3 r12 lr pc xpsr} */
__attribute__((used)) void cfw_fault_c(const u32 *sp)
{
    struct cfw_dbg *g = cfw_dbg();
    for (u32 i = 0; i < 8; i++)
        g->r[i] = sp[i];
    g->cfsr = *(volatile u32 *)0xE000ED28u;
    g->hfsr = *(volatile u32 *)0xE000ED2Cu;
    g->mmfar = *(volatile u32 *)0xE000ED34u;
    g->bfar = *(volatile u32 *)0xE000ED38u;
    g->ms = fw_millis;
    g->fault = FAULT_MAGIC;
    __asm__ volatile("dsb");
    *(volatile u32 *)0xE000ED0Cu = 0x05FA0004u; /* AIRCR: SYSRESETREQ */
    for (;;)
        ;
}

/* the vector: which stack the frame is on (EXC_RETURN bit 2), then the C part */
__attribute__((naked)) void cfw_fault(void)
{
    __asm__ volatile("tst lr, #4\n"
                     "ite eq\n"
                     "mrseq r0, msp\n"
                     "mrsne r0, psp\n"
                     "b cfw_fault_c\n");
}
