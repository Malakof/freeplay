/* Raw deflate (RFC 1951) for the data FreePlay keeps compressed in flash: stock's display fonts (bmp.c, at the display
 * start-up) and Inter (ui.c). build.py compresses with a 512-byte window (zlib wbits 9: back-references reach at most
 * 250 bytes), so a 1 KB ring is the whole window; the output goes to put() in 256-byte pieces, each once complete. */
#include "inflate.h"

#define RING 1024u
#define PIECE 256u

struct inf {
    const u8 *in, *end;
    u32 bit, nbits, err;
    u32 pos, len; /* bytes out so far, bytes wanted */
    cfw_inflate_put put;
    void *ctx;
    u16 lcnt[16], lsym[288], dcnt[16], dsym[30], lbase[29], dbase[30];
    u8 ring[RING] __attribute__((aligned(4))); /* (ui.c sends its pieces as words) */
};

static u32 bits(struct inf *s, u32 n)
{
    while (s->nbits < n) {
        if (s->in == s->end) { /* (past the end: zeros, and the stream is bad) */
            s->err = 1;
            return 0;
        }
        s->bit |= (u32)*s->in++ << s->nbits;
        s->nbits += 8;
    }
    u32 v = s->bit & ((1u << n) - 1);
    s->bit >>= n;
    s->nbits -= n;
    return v;
}

static void out(struct inf *s, u32 b)
{
    if (s->pos == s->len) { /* (more than the length given: bad) */
        s->err = 1;
        return;
    }
    s->ring[s->pos++ % RING] = (u8)b;
    if (s->pos % PIECE == 0)
        s->put(s->ring + (s->pos - PIECE) % RING, PIECE, s->ctx);
}

/* n bytes as those dist back (a back-reference; most of a font's bytes are) */
static void copy(struct inf *s, u32 dist, u32 n)
{
    u32 p = s->pos;
    if (dist > p || dist > RING - PIECE || n > s->len - p) { /* (before the start, past the window or the length) */
        s->err = 1;
        return;
    }
    while (n--) {
        s->ring[p % RING] = s->ring[(p - dist) % RING];
        if (++p % PIECE == 0)
            s->put(s->ring + (p - PIECE) % RING, PIECE, s->ctx);
    }
    s->pos = p;
}

/* canonical Huffman: cnt[l] codes of length l, sym their symbols in code order; 1 = usable (complete or incomplete) */
static int build(u16 *cnt, u16 *sym, const u8 *len, u32 n)
{
    u16 offs[16];
    for (u32 l = 0; l < 16; l++)
        cnt[l] = 0;
    for (u32 i = 0; i < n; i++)
        cnt[len[i]]++;
    int left = 1;
    for (u32 l = 1; l < 16; l++)
        if ((left = (left << 1) - cnt[l]) < 0) /* over-subscribed */
            return 0;
    offs[1] = 0;
    for (u32 l = 1; l < 15; l++)
        offs[l + 1] = (u16)(offs[l] + cnt[l]);
    for (u32 i = 0; i < n; i++)
        if (len[i])
            sym[offs[len[i]]++] = (u16)i;
    return 1;
}

/* a symbol, a bit at a time from the bit buffer (bits() leaves fewer than 8 there: those of the byte begun), a new byte
 * only when they run out: no call per bit */
static u32 decode(struct inf *s, const u16 *cnt, const u16 *sym)
{
    u32 buf = s->bit, left = s->nbits, len = 1;
    int code = 0, first = 0, index = 0;
    const u16 *next = cnt + 1;
    for (;;) {
        while (left--) {
            code |= (int)(buf & 1);
            buf >>= 1;
            int c = *next++;
            if (code - c < first) {
                s->bit = buf;
                s->nbits = (s->nbits - len) & 7;
                return sym[index + code - first];
            }
            index += c;
            first = (first + c) << 1;
            code <<= 1;
            len++;
        }
        left = 16 - len;
        if (!left || s->in == s->end)
            break;
        buf = *s->in++;
        if (left > 8)
            left = 8;
    }
    s->err = 1; /* (a code with no symbol, or past the end) */
    return 256;
}

/* one block's symbols, to its end code */
static void codes(struct inf *s)
{
    for (u32 sym; !s->err && (sym = decode(s, s->lcnt, s->lsym)) != 256;) {
        if (sym < 256) {
            out(s, sym);
            continue;
        }
        sym -= 257;
        if (sym >= 29) {
            s->err = 1;
            return;
        }
        u32 n = s->lbase[sym] + bits(s, sym < 8 || sym == 28 ? 0 : (sym >> 2) - 1), d = decode(s, s->dcnt, s->dsym);
        if (d >= 30) {
            s->err = 1;
            return;
        }
        copy(s, s->dbase[d] + bits(s, d < 4 ? 0 : (d >> 1) - 1), n);
    }
}

static void dynamic(struct inf *s)
{
    static const u8 order[19] = {16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15};
    u8 len[288 + 30];
    u32 nl = bits(s, 5) + 257, nd = bits(s, 5) + 1, nc = bits(s, 4) + 4, i = 0;
    if (nl > 286 || nd > 30) {
        s->err = 1;
        return;
    }
    for (u32 k = 0; k < 19; k++)
        len[order[k]] = (u8)(k < nc ? bits(s, 3) : 0);
    if (!build(s->lcnt, s->lsym, len, 19)) { /* (the code-length code, in the literal table for now) */
        s->err = 1;
        return;
    }
    while (i < nl + nd && !s->err) {
        u32 sym = decode(s, s->lcnt, s->lsym), v = 0, rep = 1;
        if (sym < 16)
            v = sym;
        else if (sym == 16) {
            if (!i)
                s->err = 1;
            v = i ? len[i - 1] : 0, rep = 3 + bits(s, 2);
        } else
            rep = sym == 17 ? 3 + bits(s, 3) : 11 + bits(s, 7);
        if (i + rep > nl + nd)
            s->err = 1;
        while (rep-- && i < nl + nd)
            len[i++] = (u8)v;
    }
    if (s->err || !len[256] || !build(s->lcnt, s->lsym, len, nl) || !build(s->dcnt, s->dsym, len + nl, nd))
        s->err = 1;
}

static void fixed(struct inf *s)
{
    u8 len[288];
    for (u32 i = 0; i < 288; i++)
        len[i] = i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8;
    build(s->lcnt, s->lsym, len, 288);
    for (u32 i = 0; i < 30; i++)
        len[i] = 5;
    build(s->dcnt, s->dsym, len, 30);
}

int cfw_inflate(const u8 *in, u32 in_len, u32 out_len, cfw_inflate_put put, void *ctx)
{
    struct inf s;
    s.in = in, s.end = in + in_len, s.bit = s.nbits = s.err = s.pos = 0, s.len = out_len, s.put = put, s.ctx = ctx;
    for (u32 i = 0, b = 3; i < 29; i++) /* the length and distance bases (RFC 1951 3.2.5) */
        s.lbase[i] = (u16)(i == 28 ? 258 : b), b += 1u << (i < 8 ? 0 : (i >> 2) - 1);
    for (u32 i = 0, b = 1; i < 30; i++)
        s.dbase[i] = (u16)b, b += 1u << (i < 4 ? 0 : (i >> 1) - 1);
    u32 last;
    do {
        last = bits(&s, 1);
        u32 type = bits(&s, 2);
        if (type == 0) { /* stored: to the byte, then LEN, NLEN, the bytes */
            s.bit = s.nbits = 0;
            u32 n = bits(&s, 16);
            if (bits(&s, 16) != (~n & 0xffffu))
                s.err = 1;
            while (n-- && !s.err)
                out(&s, bits(&s, 8));
        } else if (type == 1 || type == 2) {
            if (type == 1)
                fixed(&s);
            else
                dynamic(&s);
            codes(&s);
        } else
            s.err = 1;
    } while (!last && !s.err);
    if (s.err || s.pos != out_len)
        return 0;
    if (s.pos % PIECE)
        put(s.ring + (s.pos - s.pos % PIECE) % RING, s.pos % PIECE, ctx);
    return 1;
}
