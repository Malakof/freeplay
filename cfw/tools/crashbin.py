#!/usr/bin/env python3
"""Reads the K66's /FreePlay/crash.bin (debug.c writes struct cfw_dbg as it is: no room for the text form).

    crashbin.py crash.bin [build dir]

The build dir (the one the tester's image came from) names the addresses: its link_k66*.map files and the K66
target's symbols.ld. Layout (ui.h, release images): magic fault state r0 r1 r2 r3 r12 lr pc xpsr cfsr hfsr mmfar bfar
ms n trail[TRAIL_N]; TRAIL_N follows from the file size."""
import bisect, os, re, struct, sys

TR = ['?', 'boot', 'panel', 'screen', 'key', 'knob', 'touch', 'pad', 'encoder', 'selftest']  # debug.c tr_name
CFSR = {0: 'IACCVIOL', 1: 'DACCVIOL', 3: 'MUNSTKERR', 4: 'MSTKERR', 5: 'MLSPERR', 7: 'MMARVALID', 8: 'IBUSERR',
        9: 'PRECISERR', 10: 'IMPRECISERR', 11: 'UNSTKERR', 12: 'STKERR', 13: 'LSPERR', 15: 'BFARVALID',
        16: 'UNDEFINSTR', 17: 'INVSTATE', 18: 'INVPC', 19: 'NOCP', 24: 'UNALIGNED', 25: 'DIVBYZERO'}
HFSR = {1: 'VECTTBL', 30: 'FORCED', 31: 'DEBUGEVT'}
HEAD = 17  # words before the trail


def symbols(d):
    syms = []
    for f in ('link_k66.map', 'link_k66_mod.map'):
        p = os.path.join(d, f)
        if os.path.exists(p):
            syms += [(int(a, 16) & ~1, n) for a, n in (l.split() for l in open(p) if l.startswith('0x'))]
    ld = os.path.join(os.path.dirname(__file__), '..', 'targets', 'play-1.6.0', 'k66', 'symbols.ld')
    syms += [(int(a, 16) & ~1, n) for n, a in re.findall(r'^\s*(\w+)\s*=\s*(0x[0-9a-fA-F]+)\s*;', open(ld).read(), re.M)]
    return sorted(syms)


def name(syms, a):
    i = bisect.bisect_right(syms, (a & ~1, '\xff')) - 1
    return f'{syms[i][1]}+0x{(a & ~1) - syms[i][0]:x}' if i >= 0 and (a & ~1) - syms[i][0] < 0x4000 else '?'


def bits(v, tab):
    return ' '.join(n for b, n in tab.items() if v >> b & 1) or '-'


def main(path, d=None):
    b = open(path, 'rb').read()
    w = struct.unpack(f'<{len(b) // 4}I', b[:len(b) // 4 * 4])
    if len(w) <= HEAD or w[0] != 0x44424731:
        sys.exit(f'{path}: not a FreePlay crash record ({len(b)} bytes)')
    syms = symbols(d) if d else []
    r = dict(zip('r0 r1 r2 r3 r12 lr pc xpsr cfsr hfsr mmfar bfar ms n'.split(), w[3:HEAD]))
    print(f"fault at {r['ms']} ms after boot ({'record complete' if w[1] == 0x464c5431 else f'flag 0x{w[1]:08x}'})")
    for k in ('pc', 'lr'):
        print(f'  {k:4} 0x{r[k]:08x}  {name(syms, r[k]) if syms else ""}')
    print('  ' + '  '.join(f'{k}=0x{r[k]:08x}' for k in 'r0 r1 r2 r3 r12 xpsr'.split()))
    print(f"  cfsr 0x{r['cfsr']:08x} {bits(r['cfsr'], CFSR)}   hfsr 0x{r['hfsr']:08x} {bits(r['hfsr'], HFSR)}")
    print(f"  mmfar 0x{r['mmfar']:08x}  bfar 0x{r['bfar']:08x}  (valid only with MMARVALID / BFARVALID)")
    tn, n = len(w) - HEAD, r['n']
    m = min(n, tn)
    print(f'trail (oldest first; t = ms, low 16 bits; {n} entries in all):')
    for k in range(m):
        e = w[HEAD + (n - m + k) % tn]
        c = e >> 8 & 0xff
        print(f'  t={e >> 16:5}  {TR[c] if c < len(TR) else "?"} {e & 0xff}')


if __name__ == '__main__':
    if not 2 <= len(sys.argv) <= 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
