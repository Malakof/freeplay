/* The timing measurement build (CFW_MEASURE=1 with tools/build.py: PlayPlus_Timing.ppf / PolyendPlay_Timing.ppf; the
 * debug stage's step 0, docs/DEBUG_PLAN.md). Never in a release: the user flashes it once on the Play+ and once on the
 * Play RT, and the numbers calibrate the virtual devices' cycle model; the same image on the virtual device writes the
 * same file, so the two compare line by line.
 * Stock turns the Cortex-M7 cycle counter on at boot (DEMCR.TRCENA, DWT_CTRL.CYCCNTENA: its micros() reads it), so
 * every figure is in core cycles:
 *   setup    cycles a millisecond (the core clock), the cache and MPU setup, the clock and FlexRAM registers, where
 *            the stack, the heap, the sample pool and this code are;
 *   kernels  fixed code, interrupts off while each runs, the best and the worst of 5 runs: the core (dependent and
 *            independent ALU, multiply, divide, the FPU, taken branches, calls), straight code from a cold and a warm
 *            instruction cache, loads and stores in each memory (warm, cold, and strided past the 32 KB data cache);
 *   paths    while the device runs, stopped and playing apart: the audio render and the time from block to block, a
 *            main-loop pass and stock's update in it, a widget refresh sent to the screen chip (count, least, most, sum);
 *   card     64 KB written in 4 KB writes and read back, then deleted.
 * All of it goes to /FreePlay/timing.txt, written again every 5 s from 15 s after boot. */
#include "slice.h"
#include "ui.h"

#ifdef CFW_MEASURE
extern void fw_toast_show(void *toast, const char *msg); /* (its address: FLASH_AT) */

#define REG(a) (*(volatile u32 *)(a))
#define CYC MEAS_CYC()
#define SCB_CPUID 0xE000ED00
#define SCB_CCR 0xE000ED14       /* bit 16 data cache, bit 17 instruction cache */
#define SCB_CLIDR 0xE000ED78
#define SCB_CCSIDR 0xE000ED80
#define SCB_CSSELR 0xE000ED84
#define MPU_TYPE 0xE000ED90
#define MPU_CTRL 0xE000ED94
#define MPU_RNR 0xE000ED98
#define MPU_RBAR 0xE000ED9C
#define MPU_RASR 0xE000EDA0
#define ICIALLU 0xE000EF50       /* instruction cache: invalidate all */
#define DCCIMVAC 0xE000EF70      /* data cache: clean and invalidate a line by address */
#define LINE 32
#define MEAS_MAGIC 0x4d454153u   /* "MEAS" */
#define BUF_SIZE 4096            /* heap buffer: the OCRAM kernels, the card test, then the text */
#define STACK_BUF 512            /* the DTCM kernels' buffer on the stack */
/* the flash data kernels read stock code: the 64 KB block holding stock's toast function (a symbol, so verify.py
 * knows the address; always mapped flash) */
#define FLASH_AT ((u32)fw_toast_show & ~(STRIDE_SPAN - 1u))
#define OCRAM_AT 0x20200000u     /* OCRAM (read only here): MEAS_OCRAM_SIZE bytes answer (target.h) */
#define STRIDE_SPAN 0x10000u     /* the strided kernels: 64 KB, twice the data cache */
#define RUNS 5
#define KN 256                   /* passes of the core kernels (8 instructions each) */
#define CARD_PATH "/FreePlay/timing.bin"
#define OUT_PATH "/FreePlay/timing.txt"
#define CARD_BYTES 65536u

/* the paths, per phase (stopped, playing) */
enum { T_RENDER, T_BLOCK, T_PASS, T_STOCK, T_SHOW, T_N };
static const char *const t_name[T_N] = {"audio_render", "audio_block", "main_pass", "main_stock", "screen_refresh"};

enum {
    K_ALU_DEP, K_ALU_IND, K_MUL, K_DIV, K_BRANCH, K_CALL, K_FADD, K_FMLA, K_FDIV, K_FSQRT, K_CODE_WARM, K_CODE_COLD,
    K_LD_DTCM, K_ST_DTCM, K_LD_HEAP, K_LD_HEAP_COLD, K_ST_HEAP, K_LD_OCRAM, K_LD_OCRAM_COLD, K_LD_FLASH, K_LD_FLASH_COLD,
    K_LD_POOL, K_LD_POOL_COLD, K_STRIDE_FLASH, K_STRIDE_OCRAM, K_STRIDE_POOL, K_N
};
static const char *const k_name[K_N] = {
    "alu_dep", "alu_ind", "mul_dep", "udiv_dep", "branch", "call", "fadd_dep", "fmla_dep", "fdiv_dep", "fsqrt_dep",
    "code_warm", "code_cold", "ld_dtcm", "st_dtcm", "ld_heap", "ld_heap_cold", "st_heap", "ld_ocram", "ld_ocram_cold",
    "ld_flash", "ld_flash_cold", "ld_pool", "ld_pool_cold", "stride_flash", "stride_ocram", "stride_pool"};

struct st { u32 n, min, max, lo, hi; }; /* cycles: count, least, most, sum (64 bits) */

struct meas {
    u32 magic;
    u32 render_at, block_at, pass_at; /* where each path began (cycles) */
    u8 playing, skip, kernels_done, card_done, said, pad[3];
    struct st s[2][T_N];
    u32 ms0, cyc0, cpm, cpm_ms;       /* the clock: cycles over cpm_ms milliseconds */
    u32 k[K_N][3];                    /* kernel: best, worst, the bytes / passes it ran over */
    u32 card_w, card_r, card_w_ms, card_r_ms, card_err;
    u32 file_ms, files;
    u8 *buf;                          /* BUF_SIZE bytes from the heap */
    const void *pool;
};

/* its memory from FreePlay's state arena where there is one (hooks.c: stock's heap is tight on the RT: an allocation
 * that fails stops the Play with all pads red) */
#define take cfw_state_new

static struct meas *meas(int alloc)
{
    void **slot = cfw_pages_slot(PS_MEAS, alloc);
    struct meas *m = slot ? *slot : 0;
    if (m && m->magic == MEAS_MAGIC)
        return m;
    if (!alloc || !slot || !(m = take(sizeof *m)))
        return 0;
    cfw_zero(m, sizeof *m);
    m->magic = MEAS_MAGIC;
    *slot = m;
    return m;
}

static void add(struct st *s, u32 c)
{
    if (!s->n || c < s->min)
        s->min = c;
    if (c > s->max)
        s->max = c;
    u32 lo = s->lo + c;
    s->hi += lo < s->lo;
    s->lo = lo;
    s->n++;
}

static u32 irq_off(void)
{
    u32 pm;
    __asm__ volatile("mrs %0, primask\n cpsid i" : "=r"(pm)::"memory");
    return pm;
}
static void irq_restore(u32 pm) { __asm__ volatile("msr primask, %0" ::"r"(pm) : "memory"); }
static void barrier(void) { __asm__ volatile("dsb\n isb" ::: "memory"); }

/* ---- the hooks (hooks.c, chrome.c) ---------------------------------------------------------------------------- */
/* the audio callback: end 0 at its start (also the block-to-block time), 1 after the render */
void cfw_meas_audio(int end)
{
    struct meas *m = meas(0);
    if (!m)
        return;
    u32 c = CYC;
    if (!end) {
        if (m->block_at)
            add(&m->s[m->playing][T_BLOCK], c - m->block_at);
        m->block_at = m->render_at = c;
    } else if (m->render_at) {
        add(&m->s[m->playing][T_RENDER], c - m->render_at);
        m->render_at = 0;
    }
}

/* a widget refresh sent to the screen chip (the display manager's refresh, chrome.c sync_refresh) */
void cfw_meas_show(u32 cycles)
{
    struct meas *m = meas(0);
    if (m)
        add(&m->s[m->playing][T_SHOW], cycles);
}

/* ---- the kernels: 8 instructions a pass, n passes (r0), p (r1) -------------------------------------------------- */
#define K8(x) x x x x x x x x
#define KLOOP(body) "1:\n" body "subs r0, r0, #1\n bne 1b\n"
#define KERNEL(name, setup, body, ...)                                                                                \
    static void __attribute__((noinline, naked)) name(u32 n __attribute__((unused)), const void *p __attribute__((unused))) \
    {                                                                                                                  \
        __asm__ volatile(setup KLOOP(body) "bx lr\n");                                                                 \
    }
KERNEL(k_alu_dep, "", K8("adds r2, r2, #1\n"))
KERNEL(k_alu_ind, "", K8("adds r2, r2, #1\n adds r3, r3, #1\n adds.w r12, r12, #1\n adds r1, r1, #1\n"))
KERNEL(k_mul, "movs r2, #3\n movs r3, #5\n", K8("muls r2, r3, r2\n"))
KERNEL(k_div, "movw r2, #0xca07\n movt r2, #0x3b9a\n movs r3, #7\n", /* 1000000007 / 7 */ K8("udiv r12, r2, r3\n add r2, r12, r2\n"))
KERNEL(k_branch, "", K8("b 2f\n 2:\n"))
KERNEL(k_fadd, "vmov.f32 s1, #1.0\n vmov.f32 s0, #1.0\n", K8("vadd.f32 s0, s0, s1\n"))
KERNEL(k_fmla, "vmov.f32 s1, #1.0\n vmov.f32 s2, #0.5\n vmov.f32 s0, #1.0\n", K8("vmla.f32 s0, s1, s2\n"))
KERNEL(k_fdiv, "vmov.f32 s1, #1.0\n vmov.f32 s0, #2.0\n", K8("vdiv.f32 s0, s0, s1\n"))
KERNEL(k_fsqrt, "vmov.f32 s0, #2.0\n", K8("vsqrt.f32 s0, s0\n"))
/* loads / stores: 8 words a pass, the next 32 bytes (one cache line) each pass */
KERNEL(k_ld, "", "ldr r2, [r1]\n ldr r3, [r1, #4]\n ldr r2, [r1, #8]\n ldr r3, [r1, #12]\n ldr r2, [r1, #16]\n"
                 " ldr r3, [r1, #20]\n ldr r2, [r1, #24]\n ldr r3, [r1, #28]\n adds r1, #32\n")
KERNEL(k_st, "", "str r0, [r1]\n str r0, [r1, #4]\n str r0, [r1, #8]\n str r0, [r1, #12]\n str r0, [r1, #16]\n"
                 " str r0, [r1, #20]\n str r0, [r1, #24]\n str r0, [r1, #28]\n adds r1, #32\n")
/* one load a cache line, 8 lines a pass */
KERNEL(k_stride, "", "ldr r2, [r1]\n ldr r3, [r1, #32]\n ldr r2, [r1, #64]\n ldr r3, [r1, #96]\n ldr r2, [r1, #128]\n"
                     " ldr r3, [r1, #160]\n ldr r2, [r1, #192]\n ldr r3, [r1, #224]\n adds r1, #256\n")
/* straight code, no loop: 256 instructions (512 bytes, 16 cache lines) */
static void __attribute__((noinline, naked)) k_code(u32 n __attribute__((unused)), const void *p __attribute__((unused)))
{
    __asm__ volatile(K8(K8("adds r2, r2, #1\n adds r3, r3, #1\n adds r1, r1, #1\n adds r2, r2, #1\n")) "bx lr\n");
}
static void __attribute__((noinline)) k_leaf(void) { __asm__ volatile(""); }
static void __attribute__((noinline)) k_call(u32 n, const void *p)
{
    (void)p;
    while (n--) {
        k_leaf(), k_leaf(), k_leaf(), k_leaf();
        k_leaf(), k_leaf(), k_leaf(), k_leaf();
    }
}

static void dcache_out(const void *p, u32 bytes) /* clean and invalidate: the next loads miss */
{
    for (u32 a = (u32)p & ~(LINE - 1u); a < (u32)p + bytes; a += LINE)
        REG(DCCIMVAC) = a;
    barrier();
}

/* cold: 1 instruction cache out, 2 the data lines of p out, before each run. Interrupts are off while a run lasts,
 * except over the 64 KB spans (a strided run from flash takes ~1 ms: the audio interrupt must not wait that long; the
 * best of the runs is one no interrupt fell into) */
static void time_k(struct meas *m, u32 k, void (*f)(u32, const void *), u32 n, const void *p, u32 span, int cold)
{
    u32 best = ~0u, worst = 0;
    f(n, p); /* (warm-up: a page of code and data in) */
    int mask = span < STRIDE_SPAN;
    for (u32 r = 0; r < RUNS; r++) {
        u32 pm = mask ? irq_off() : 0;
        if (cold == 1) {
            REG(ICIALLU) = 0;
            barrier();
        } else if (cold == 2) {
            dcache_out(p, span);
        }
        u32 t = CYC;
        f(n, p);
        t = CYC - t;
        if (mask)
            irq_restore(pm);
        best = t < best ? t : best;
        worst = t > worst ? t : worst;
    }
    m->k[k][0] = best, m->k[k][1] = worst, m->k[k][2] = span ? span : n;
}

static int in_sdram(u32 a) { return a >= 0x80000000u && a < 0x90000000u; }

/* where a kernel's p points: nothing, a stack buffer (DTCM), the heap buffer (wherever the heap is: its address is in
 * the file), OCRAM, stock code (flash), the sample pool's memory (SDRAM); the 64 KB spans of OCRAM (where it is that
 * big) and of the pool (the strided kernels; OCRAM and the pool only read) */
enum { M_NONE, M_DTCM, M_HEAP, M_OCRAM, M_FLASH, M_POOL, M_OCRAM64, M_POOL64 };
#define SPAN64 0xffffu
static const struct kdef {
    void (*f)(u32, const void *);
    u16 n, span; /* passes; bytes (0: none, SPAN64: the 64 KB span) */
    u8 mem, cold;
} kdef[K_N] = {
    [K_ALU_DEP] = {k_alu_dep, KN, 0, M_NONE, 0}, [K_ALU_IND] = {k_alu_ind, KN, 0, M_NONE, 0},
    [K_MUL] = {k_mul, KN, 0, M_NONE, 0}, [K_DIV] = {k_div, KN, 0, M_NONE, 0},
    [K_BRANCH] = {k_branch, KN, 0, M_NONE, 0}, [K_CALL] = {k_call, KN, 0, M_NONE, 0},
    [K_FADD] = {k_fadd, KN, 0, M_NONE, 0}, [K_FMLA] = {k_fmla, KN, 0, M_NONE, 0},
    [K_FDIV] = {k_fdiv, KN, 0, M_NONE, 0}, [K_FSQRT] = {k_fsqrt, KN, 0, M_NONE, 0},
    [K_CODE_WARM] = {k_code, 0, 512, M_NONE, 0}, [K_CODE_COLD] = {k_code, 0, 512, M_NONE, 1},
    [K_LD_DTCM] = {k_ld, STACK_BUF / LINE, STACK_BUF, M_DTCM, 0}, [K_ST_DTCM] = {k_st, STACK_BUF / LINE, STACK_BUF, M_DTCM, 0},
    [K_LD_HEAP] = {k_ld, BUF_SIZE / LINE, BUF_SIZE, M_HEAP, 0}, [K_LD_HEAP_COLD] = {k_ld, BUF_SIZE / LINE, BUF_SIZE, M_HEAP, 2},
    [K_ST_HEAP] = {k_st, BUF_SIZE / LINE, BUF_SIZE, M_HEAP, 0},
    [K_LD_OCRAM] = {k_ld, BUF_SIZE / LINE, BUF_SIZE, M_OCRAM, 0}, [K_LD_OCRAM_COLD] = {k_ld, BUF_SIZE / LINE, BUF_SIZE, M_OCRAM, 2},
    [K_LD_FLASH] = {k_ld, BUF_SIZE / LINE, BUF_SIZE, M_FLASH, 0}, [K_LD_FLASH_COLD] = {k_ld, BUF_SIZE / LINE, BUF_SIZE, M_FLASH, 2},
    [K_LD_POOL] = {k_ld, BUF_SIZE / LINE, BUF_SIZE, M_POOL, 0}, [K_LD_POOL_COLD] = {k_ld, BUF_SIZE / LINE, BUF_SIZE, M_POOL, 2},
    [K_STRIDE_FLASH] = {k_stride, STRIDE_SPAN / 256, SPAN64, M_FLASH, 0},
    [K_STRIDE_OCRAM] = {k_stride, STRIDE_SPAN / 256, SPAN64, M_OCRAM64, 0},
    [K_STRIDE_POOL] = {k_stride, STRIDE_SPAN / 256, SPAN64, M_POOL64, 0},
};

static void __attribute__((noinline)) kernels(struct meas *m)
{
    u32 sb[STACK_BUF / 4]; /* DTCM (the stack) */
    cfw_zero(sb, sizeof sb);
    u32 pl = (u32)m->pool & ~(STRIDE_SPAN - 1u);
    const void *pool = in_sdram(pl) ? (const void *)pl : 0;
    const void *at[] = {0, sb, m->buf, (const void *)OCRAM_AT, (const void *)FLASH_AT, pool,
                        MEAS_OCRAM_SIZE >= STRIDE_SPAN ? (const void *)OCRAM_AT : 0, pool};
    for (u32 k = 0; k < K_N; k++) {
        const struct kdef *d = &kdef[k];
        if (d->mem && !at[d->mem])
            continue; /* (no such memory here: not run) */
        time_k(m, k, d->f, d->n, at[d->mem], d->span == SPAN64 ? STRIDE_SPAN : d->span, d->cold);
    }
}

/* ---- the card: 64 KB in 4 KB writes, read back, deleted ------------------------------------------------------- */
static void card(struct meas *m)
{
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    for (u32 i = 0; i < BUF_SIZE; i++)
        m->buf[i] = (u8)(i * 7 + 1);
    u32 ms = fw_millis, t = CYC, open = cfw_fopen(f, CARD_PATH, FA_WRITE_NEW), ok = open;
    for (u32 i = 0; ok && i < CARD_BYTES / BUF_SIZE; i++)
        ok = fw_file_write(f, m->buf, BUF_SIZE) == (int)BUF_SIZE;
    if (open)
        fw_file_close(f); /* (also after a failed write: an open file could not be deleted below) */
    m->card_w = CYC - t, m->card_w_ms = fw_millis - ms;
    m->card_err = !ok;
    ms = fw_millis, t = CYC, open = ok && cfw_fopen(f, CARD_PATH, FA_READ), ok = open;
    for (u32 i = 0; ok && i < CARD_BYTES / BUF_SIZE; i++)
        ok = fw_file_read(f, m->buf, BUF_SIZE) == (int)BUF_SIZE && m->buf[5] == (u8)(5 * 7 + 1);
    if (open)
        fw_file_close(f);
    m->card_r = CYC - t, m->card_r_ms = fw_millis - ms;
    m->card_err |= !ok << 1;
    fw_f_unlink(CARD_PATH);
}

/* ---- the file -------------------------------------------------------------------------------------------------- */
static char *hex(char *p, u32 v)
{
    *p++ = '0', *p++ = 'x';
    for (int s = 28; s >= 0; s -= 4)
        *p++ = "0123456789abcdef"[(v >> s) & 15];
    return p;
}
static char *kv(char *p, const char *k, u32 v) { return cfw_put_uint(cfw_put_str(cfw_put_str(p, " "), k), v); }
static char *kx(char *p, const char *k, u32 v) { return hex(cfw_put_str(cfw_put_str(p, " "), k), v); }

static char *flush(void *f, char *b, char *p)
{
    fw_file_write(f, b, (u32)(p - b));
    return b;
}

static void write_out(struct meas *m)
{
    struct st s[2][T_N];
    u32 pm = irq_off(); /* (the audio interrupt adds to them) */
    cfw_copy(s, m->s, sizeof s);
    irq_restore(pm);
    u8 f[FILE_OBJ_SIZE] __attribute__((aligned(4)));
    if (!cfw_fopen(f, OUT_PATH, FA_WRITE_NEW))
        return;
    char *b = (char *)m->buf, *p = b;
    p = cfw_put_str(p, "FreePlay timing " MEAS_BOARD);
    p = kx(p, "build=", CFW_BUILD_ID);
    p = kv(p, "ms=", fw_millis);
    p = kv(p, "file=", m->files + 1);
    p = kv(p, "\nclock cycles_per_ms=", m->cpm);
    p = kv(p, "over_ms=", m->cpm_ms);
    p = kx(p, "\ncore cpuid=", REG(SCB_CPUID));
    p = kx(p, "ccr=", REG(SCB_CCR));
    p = kx(p, "clidr=", REG(SCB_CLIDR));
    u32 pm2 = irq_off(), sel = REG(SCB_CSSELR), nreg = (REG(MPU_TYPE) >> 8) & 0xff, rnr = REG(MPU_RNR);
    REG(SCB_CSSELR) = 0; /* level 1 data */
    barrier();
    u32 dc = REG(SCB_CCSIDR);
    REG(SCB_CSSELR) = 1; /* level 1 instruction */
    barrier();
    u32 ic = REG(SCB_CCSIDR);
    REG(SCB_CSSELR) = sel;
    irq_restore(pm2);
    p = kx(p, "ccsidr_d=", dc);
    p = kx(p, "ccsidr_i=", ic);
    p = kx(p, "\nmpu ctrl=", REG(MPU_CTRL));
    p = kv(p, "regions=", nreg);
    for (u32 r = 0; r < nreg && r < 16; r++) {
        pm2 = irq_off();
        REG(MPU_RNR) = r;
        u32 rb = REG(MPU_RBAR), ra = REG(MPU_RASR);
        REG(MPU_RNR) = rnr;
        irq_restore(pm2);
        if (ra & 1)
            p = kx(kx(kv(p, "\nmpu_region ", r), "rbar=", rb), "rasr=", ra);
    }
#ifdef MEAS_CLOCK_REGS /* (the RT1062's clock and FlexRAM setup: target.h) */
    static const u32 regs[] = {MEAS_CLOCK_REGS};
    p = cfw_put_str(p, "\nregs");
    for (u32 i = 0; i < sizeof regs / sizeof *regs; i++)
        p = hex(cfw_put_str(hex(cfw_put_str(p, " "), regs[i]), "="), REG(regs[i]));
#endif
    u32 sp;
    __asm__ volatile("mov %0, sp" : "=r"(sp));
    p = kx(p, "\naddr stack=", sp);
    p = kx(p, "heap=", (u32)m->buf);
    p = kx(p, "pool=", (u32)m->pool);
    p = kx(p, "code=", (u32)k_alu_dep);
    p = flush(f, b, p); /* (each section well under BUF_SIZE) */
    for (u32 k = 0; k < K_N; k++)
        if (m->k[k][0])
            p = kv(kv(kv(cfw_put_str(cfw_put_str(p, "\nkernel "), k_name[k]), "best=", m->k[k][0]), "worst=",
                      m->k[k][1]), "size=", m->k[k][2]);
    p = flush(f, b, p);
    for (u32 ph = 0; ph < 2; ph++)
        for (u32 t = 0; t < T_N; t++) {
            const struct st *x = &s[ph][t];
            p = cfw_put_str(cfw_put_str(cfw_put_str(p, "\npath "), t_name[t]), ph ? " playing" : " stopped");
            p = kx(kx(kv(kv(kv(p, "n=", x->n), "min=", x->min), "max=", x->max), "sum_hi=", x->hi), "sum_lo=", x->lo);
        }
    p = kv(p, "\ncard bytes=", CARD_BYTES);
    p = kv(p, "write_cycles=", m->card_w);
    p = kv(p, "write_ms=", m->card_w_ms);
    p = kv(p, "read_cycles=", m->card_r);
    p = kv(p, "read_ms=", m->card_r_ms);
    p = kv(p, "errors=", m->card_err);
    p = cfw_put_str(p, "\n");
    flush(f, b, p);
    fw_file_close(f);
    m->files++;
    if (!m->said)
        m->said = (u8)cfw_toast("Timing file written");
}

/* ---- every main-loop pass (hooks.c cfw_app_update): the pass began at t0, stock's update ran t0 .. t1 ---------- */
void cfw_meas_pass(void *app, u32 t0, u32 t1)
{
    u32 now = fw_millis;
    struct meas *m = now >= 5000 ? meas(1) : 0;
    if (!m)
        return;
    m->playing = cfw_seq_playing(app);
    if (m->pass_at && !m->skip) {
        add(&m->s[m->playing][T_PASS], t0 - m->pass_at);
        add(&m->s[m->playing][T_STOCK], t1 - t0);
    }
    m->pass_at = t0, m->skip = 0;
    if (!m->buf) {
        if (!(m->buf = take(BUF_SIZE)))
            return; /* (no room: nothing measured, no file) */
        void *pool = cfw_app_pool(app);
        m->pool = pool ? PTR(pool, POOL_DATA) : 0;
        m->ms0 = now, m->cyc0 = CYC;
        return;
    }
    if (!m->cpm && now - m->ms0 >= 1000) { /* (well inside the counter's 7 s turn at 600 MHz) */
        m->cpm_ms = now - m->ms0;
        m->cpm = (CYC - m->cyc0) / m->cpm_ms;
    }
    if (now >= 10000 && !m->kernels_done) {
        m->kernels_done = 1, m->skip = 1;
        kernels(m);
    } else if (now >= 12000 && !m->card_done) {
        m->card_done = 1, m->skip = 1;
        card(m);
    } else if (now >= 15000 && now - m->file_ms >= 5000) {
        m->file_ms = now, m->skip = 1;
        write_out(m);
    }
}
#endif
