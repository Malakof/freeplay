/* Shared helpers for CFW patches: freestanding, no libc, no writable sections.
 *
 * Firmware objects are reached through raw offsets (from cfw/targets/<t>/target.h) because
 * the stock firmware has no headers. Keep every access going through these macros so a port
 * to another firmware version only has to change target.h and symbols.ld. */
#ifndef CFW_H
#define CFW_H

#define CFW_JAM_REVISION "C03"
#define CFW_VERSION_STRING CFW_BASE_VERSION "-FreePlay1.0.2-" CFW_JAM_REVISION

typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef signed short s16;
typedef unsigned int u32;
typedef signed int s32;
typedef unsigned long long u64; /* multiply and shift only: no 64-bit division helpers */
typedef signed long long s64;   /* (as u64) */

/* Memory a pointer may sanely point into, per board: RAM (objects, heap) and code / flash (vtables, functions,
 * strings). Defaults: the i.MX RT boards (DTCM, OCRAM, SDRAM; FlexSPI flash); target.h may override. */
#ifndef CFW_IS_RAM
#define CFW_IS_RAM(a) (((a) >= 0x20000000u && (a) < 0x20080000u) || ((a) >= 0x20200000u && (a) < 0x20208000u) || \
                       ((a) >= 0x80000000u && (a) < 0x82000000u))
#endif
#ifndef CFW_IS_CODE
#define CFW_IS_CODE(a) ((a) >= 0x60000000u && (a) < 0x61000000u)
#endif

#define AT(base, off, type) (*(type *)((char *)(base) + (off)))
#define PTR(base, off) AT(base, off, void *)
#define U8(base, off) AT(base, off, u8)
#define U32(base, off) AT(base, off, u32)

/* A value the compiler must not fold into a literal: tools/verify.py takes every literal in FreePlay's code that falls in a
 * code range for an address and checks it (the K66's flash starts at 0, where sizes and offsets land). Read back at run
 * time; a size that is no Thumb-2 immediate goes in as KB (x >> 10, shifted back by the caller). */
static inline u32 cfw_opaque(u32 x)
{
    volatile u32 v = x;
    return v;
}

/* Call virtual method at byte offset `off` of the object's vtable. */
#define VFN(obj, off, ret, ...) ((ret(*)(void *, ##__VA_ARGS__))AT(*(void **)(obj), off, void *))

/* libstdc++ std::function<void()> on 32-bit ARM: 8-byte _Any_data, manager, invoker.
 * The menu copies it with manager(dst, src, 2) and runs invoker(&storage). A std::function with another signature has
 * the same layout; its invoker takes (&storage, its arguments): cast through (void *). */
typedef struct {
    void *capture;
    void *pad;
    int (*manager)(void *dst, const void *src, int op);
    void (*invoker)(void *const *storage);
} std_function;

/* libstdc++ std::string on 32-bit ARM: the text in buf while short (up to 15 chars), else on the heap (cap + 1 bytes) */
typedef struct {
    char *p;
    u32 n;
    union { u32 cap; char buf[16]; };
} std_string;

extern void *fw_operator_new(u32 size);     /* stock's operator new (symbols.ld) */
extern void fw_sized_delete(void *p, u32 n); /* stock's operator delete(p, n) (the Play+) */
extern int fw_file_read(void *f, void *buf, u32 n);        /* stock's file object (slice.c cfw_fopen opens one) */
extern int fw_file_write(void *f, const void *buf, u32 n);
extern int fw_file_close(void *f);
extern int fw_f_unlink(const char *path);                  /* FatFs f_unlink -> FRESULT (0: deleted) */
/* a std::string stock handed over: its heap text freed */
static inline void cfw_str_free(std_string *s)
{
    if (s->p != s->buf)
        fw_sized_delete(s->p, s->cap + 1);
}

#endif
