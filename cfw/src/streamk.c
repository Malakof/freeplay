/* The K66's room for SD streaming's state (stream.c): the top of the sample pool in SDRAM (target.h: a 32-byte header at
 * ST_RES_BASE, the state from ST_STATE_AT to the pool's end ST_POOL_END), taken once a boot by lowering the pool's
 * capacity, at streaming's first use (the boot's workspace load, the pool still empty). The RT / Play+: hooks.c's arena. */
#include "slice.h"
#include "ui.h"

#ifdef ST_STATE_AT
_Static_assert(ST_STATE_AT == ST_POOL_END - CFW_STREAM_RESERVE && ST_RES_BASE == ST_STATE_AT - 32,
               "target.h: streaming's state up to the pool's end, its header right under it");
extern char fw_app_obj[];

int cfw_res_take(void)
{
    void *pool = cfw_app_pool(fw_app_obj);
    u32 *a = (u32 *)ST_RES_BASE;
    if (!pool)
        return 0;
    u32 st = U32(pool, POOL_DATA), end = st + U32(pool, POOL_CAP) * 2;
    if (end == ST_RES_BASE && a[0] == RES_MAGIC && a[1] == st)
        return 1;
    if (end != ST_POOL_END || U32(pool, POOL_USED) > ST_RES_BASE)
        return 0; /* not stock's pool as measured, or already fuller than that */
    U32(pool, POOL_CAP) = (ST_RES_BASE - st) / 2;
    a[1] = st;
    __asm__ volatile("dmb" ::: "memory");
    a[0] = RES_MAGIC;
    return 1;
}

char *cfw_res_put(char *p) /* debug.c's start-up check, the room not taken: the pool's numbers */
{
    void *pool = cfw_app_pool(fw_app_obj);
    u32 st = pool ? U32(pool, POOL_DATA) : 0, end = pool ? st + U32(pool, POOL_CAP) * 2 : 0;
    p = cfw_put_hex(cfw_put_str(p, "streaming: no room (pool "), st);
    p = cfw_put_hex(cfw_put_str(p, ".."), end);
    p = cfw_put_hex(cfw_put_str(p, ", used "), pool ? U32(pool, POOL_USED) : 0);
    return cfw_put_str(cfw_put_hex(cfw_put_str(p, "; FreePlay needs the end at "), ST_POOL_END), ")\n");
}
#endif
