/* Main-loop speed-ups for stock code: stock code branches here (in the image: the cave on the Play+).
 *
 * Profiled on the virtual Play+ playing four sample tracks (cfw/tests/latency.py and a per-function profile): the
 * audio interrupt (voices + sequencer) is ~0.3 % of the CPU, but about half of every main-loop pass went to two
 * idle checks that run on every pass:
 *   - the selected-step count: a 1024-bit selection bitmap (32 words at sel+0x98) counted word by word with a
 *     generic bit count (FUN_600a8dcc), twice a pass (FUN_600df0dc, and the loop inside FUN_600e0a38's neighbour
 *     at 0x600e0a40, which only asks "any selected?");
 *   - a 160-byte "first non-zero byte" scan (obj+0xaa1 .. obj+0xb41, FUN_600ac90c), one byte at a time.
 * Both now skip zero words, which is nearly all of them; the results are the same. The K66 gets the count only
 * (CFW_PERF_COUNT, entry 0x2CE24): its scan compiles differently and is not mapped.
 * Every byte to the display goes through a fast path too (CFW_FAST_EVE, CFW_FAST_EVE_K66: the display bus, below). */
#include "slice.h"

#if defined(CFW_PERF) || defined(CFW_PERF_COUNT)
/* stock FUN_600df0dc (RT 0x600529d8): number of set bits in the 32 words at sel + 0x98 */
u32 cfw_sel_count(const u8 *sel)
{
    const u32 *w = (const u32 *)(sel + 0x98);
    u32 n = 0;
    for (u32 i = 0; i < 32; i++)
        n += (u32)__builtin_popcount(w[i]);
    return n;
}
#endif

#ifdef CFW_PERF
/* Entered by a b.w that replaces `subs r1, r0, r3; asrs r2, r1, #2` in FUN_600ac90c (RT FUN_60023b9c), with
 * r3 = first byte (obj + 0xaa1, odd), r0 = end (obj + 0xb41). Leaves r3 at the first non-zero byte, or r0 if
 * there is none, exactly as the stock unrolled loop does, and continues where that loop ends (fw_scan_resume);
 * r1 / r2 are dead there (both are set again at once). Words are read only once r3 is aligned. */
__attribute__((naked)) void cfw_scan_nz(void)
{
    __asm__ volatile(
        "1: tst r3, #3\n"
        "   beq 2f\n"
        "   cmp r3, r0\n"
        "   beq 9f\n"
        "   ldrb r2, [r3]\n"
        "   cbnz r2, 9f\n"
        "   adds r3, #1\n"
        "   b 1b\n"
        "2: subs r1, r0, r3\n"
        "   cmp r1, #4\n"
        "   blo 4f\n"
        "   ldr r2, [r3]\n"
        "   cbnz r2, 4f\n"
        "   adds r3, #4\n"
        "   b 2b\n"
        "4: cmp r3, r0\n"
        "   beq 9f\n"
        "   ldrb r2, [r3]\n"
        "   cbnz r2, 9f\n"
        "   adds r3, #1\n"
        "   b 4b\n"
        "9: movw r1, #:lower16:fw_scan_resume\n"
        "   movt r1, #:upper16:fw_scan_resume\n"
        "   bx r1\n");
}
#endif

#ifdef CFW_FAST_EVE
/* ---- the display bus (Play+, Play RT) -----------------------------------------------------------
 * Every byte to the EVE display chip went through the NXP driver's LPSPI_MasterTransferBlocking (FUN_600afe5c ->
 * FUN_600b8bc0 on the Play+): FIFO resets, status clears, a transfer-command rewrite and drain waits for each byte,
 * ~170 instructions a byte, 3-4 KB a frame: most of the CPU work behind every screen update. The stock one-byte
 * wrapper (FUN_600a957c) now starts with a branch here. With the controller as stock leaves it (8-bit frames, RX
 * on: TCR bits 11..0 = 7, RXMSK / TXMSK clear) a byte is written to TDR and its answer read from RDR, the same
 * one-byte-at-a-time exchange, so the chip-select timing around it (GPIO, stock code) is unchanged. Anything else,
 * Settings > Controls = Stock, or before the settings are read: the stock driver. A wait that never ends (it
 * shouldn't) gives up after ~1 ms and turns the fast path off until the next boot. */
extern u32 fw_spi_xfer(void *handle, u32 byte, u32 pcs, u32 continuous); /* FUN_600afe5c: blocking, one byte */
extern void *fw_eve_spi;                                                  /* the display's LPSPI handle */
#define LPSPI_FSR (0x5c / 4)
#define LPSPI_TCR (0x60 / 4)
#define LPSPI_TDR (0x64 / 4)
#define LPSPI_RDR (0x74 / 4)
#define SPIN_MAX 100000

u32 cfw_eve_byte(u32 b)
{
    struct cfw_screen *sc = &cfw_ram.screen;
    void *h = fw_eve_spi;
    if (sc->magic == SCREEN_MAGIC && !sc->controls && !sc->eve_off && cfw_ram.layout == CFW_RAM_LAYOUT && h) {
        volatile u32 *spi = *(volatile u32 **)h;
        u32 tcr = spi[LPSPI_TCR];
        if ((tcr & 0xfff) == 7 && !(tcr & (3u << 18))) {
            u32 n = 0;
            while ((spi[LPSPI_FSR] & 0x1f) >= 16 && ++n < SPIN_MAX)
                ;
            spi[LPSPI_TDR] = b & 0xff;
            while (!(spi[LPSPI_FSR] & 0x1f0000) && ++n < SPIN_MAX)
                ;
            if (n < SPIN_MAX)
                return spi[LPSPI_RDR] & 0xff;
            sc->eve_off = 1; /* never again this boot */
            return 0;
        }
    }
    return fw_spi_xfer(h, b & 0xff, 0, 1);
}
#endif

#ifdef CFW_FAST_EVE_K66
/* ---- the display bus (Play K66) ------------------------------------------------------------------
 * The K66 sends each EVE byte through the SPI object's vtbl[3] (0x72D8, called straight from the inlined EVE
 * helpers) -> the NXP DSPI_MasterTransferBlocking (0xC868), a generic driver that works out the instance, FIFO
 * size, frame size and command word again for every byte. vtbl[3] (0x9AE20) now points here, and for the display's
 * object this writes the SAME register sequence the driver writes for a one-byte transfer with the stock flags
 * (0x100000: CTAR0, PCS0, last frame, no CONT): halt, mask DMA / IRQ requests, flush both FIFOs, clear the flags and
 * set TXRXS (SR = 0xDA0A0000), run, push byte | EOQ | PCS0, wait for the answer, pop it, clear RFDF. Same bus
 * behaviour, a fraction of the CPU work. Any other object sharing the vtable, frames other than 8 bits, Settings >
 * Controls = Stock or a wait that never ends: the stock function. */
#define DSPI_MCR (0x00 / 4)
#define DSPI_CTAR0 (0x0c / 4)
#define DSPI_SR (0x2c / 4)
#define DSPI_RSER (0x30 / 4)
#define DSPI_PUSHR (0x34 / 4)
#define DSPI_POPR (0x38 / 4)
#define SPIN_MAX 100000
extern u32 fw_k66_spi_xfer(void *obj, u32 byte); /* 0x72D9: the stock vtbl[3], one blocking byte */
extern void *fw_eve_spi;                          /* the display's SPI object (vtbl, DSPI base, ...) */

u32 cfw_spi_byte(void **obj, u32 b)
{
    struct cfw_screen *sc = &cfw_ram.screen;
    if ((void *)obj == fw_eve_spi && obj[1] == (void *)0x400AC000 && sc->magic == SCREEN_MAGIC && !sc->controls &&
        !sc->eve_off && cfw_ram.layout == CFW_RAM_LAYOUT) {
        volatile u32 *d = (volatile u32 *)obj[1];
        if (((d[DSPI_CTAR0] >> 27) & 0xf) == 7 && !(d[DSPI_MCR] & 0x3000)) {
            u32 n = 0;
            d[DSPI_MCR] |= 1;
            d[DSPI_RSER] &= ~0x9a0a0000u;
            d[DSPI_MCR] |= 0xc00;
            d[DSPI_SR] = 0xda0a0000u;
            d[DSPI_MCR] &= ~1u;
            while (!(d[DSPI_SR] & 0x2000000) && ++n < SPIN_MAX)
                d[DSPI_SR] = 0x2000000;
            d[DSPI_PUSHR] = 0x08010000u | (b & 0xff);
            d[DSPI_SR] = 0x2000000;
            while (!(d[DSPI_SR] & 0x20000) && ++n < SPIN_MAX)
                ;
            if (n < SPIN_MAX) {
                u32 r = d[DSPI_POPR];
                d[DSPI_SR] = 0x20000;
                return r & 0xff;
            }
            sc->eve_off = 1; /* never again this boot */
            return 0;
        }
    }
    return fw_k66_spi_xfer(obj, b);
}
#endif

