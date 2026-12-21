/* inflate.c: raw deflate from flash (stock's fonts, Inter), out in 256-byte pieces */
#ifndef INFLATE_H
#define INFLATE_H
#include "cfw.h"
typedef void (*cfw_inflate_put)(const u8 *p, u32 n, void *ctx);
/* in_len compressed bytes to exactly out_len bytes through put(); 1 = done, 0 = bad data (put may have had a part) */
int cfw_inflate(const u8 *in, u32 in_len, u32 out_len, cfw_inflate_put put, void *ctx);
#endif
