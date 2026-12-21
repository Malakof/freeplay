#!/usr/bin/env python3
"""Map Play 1.6.0 RT functions / data to the K66 image of the same firmware (same sources, other CPU).

The two images come from one source tree built for a Cortex-M7 and a Cortex-M4, so byte signatures
mostly differ (sigmatch.py finds 13 of 62), but the program's structure is the same:
  * the same strings are used by the same functions,
  * a function calls the same functions in (nearly) the same order,
  * vtables list the same methods in the same slots, literal pools hold the same objects.
This tool builds both images' functions (BL targets and vtable entries), describes each by its
strings, callees and size, and matches them: first by unique strings and seeds (known pairs), then
by propagation (a matched pair's callees in order, matched vtables slot by slot) until nothing new.

    k66map.py [--seed rt=k66 ...] [--want SYMBOLS_LD] [--json OUT]

Prints, for every symbol in the RT symbols.ld (or --want), the K66 address and how it was found.
Matches are leads: check each in a disassembly before trusting it (CLAUDE.md).
"""
import argparse
import bisect
import json
import os
import re
import struct
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS  # noqa: E402
from capstone.arm import ARM_OP_IMM, ARM_OP_MEM, ARM_REG_PC  # noqa: E402
from ppf import PPF  # noqa: E402

PLAY = os.path.join(TOP, 'stock_firmware', 'PolyendPlay_v1.6.0.ppf')
RT = dict(base=0x60020000, end=0x600D9064, data=(0x20000000, 0x600D3BE4, 0x1478))
K66 = dict(base=0x0, end=0xB069C, data=(0x1FFF1CA0, 0xAEC30, 0x1A6C))


class Img:
    def __init__(self, p, prof):
        self.base, self.end = prof['base'], prof['end']
        self.b = p.image(self.base)[:self.end - self.base]
        self.data = prof['data']
        md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
        md.detail = True
        md.skipdata = True
        self.md = md
        self._sweep()

    def in_code(self, a):
        return self.base <= a < self.end

    def r32(self, a):
        o = a - self.base
        if 0 <= o <= len(self.b) - 4:
            return struct.unpack_from('<I', self.b, o)[0]
        r, f, n = self.data
        if r <= a < r + n:
            return struct.unpack_from('<I', self.b, f + a - r - self.base)[0]
        return None

    def cstr(self, a):
        o = a - self.base
        if not 0 <= o < len(self.b):
            return None
        s = self.b[o:o + 96]
        z = s.find(b'\0')
        if z < 3:
            return None
        s = s[:z]
        return s.decode() if all(32 <= c < 127 for c in s) else None

    def _sweep(self):
        """linear sweep: every instruction, BL targets, literal loads"""
        self.ins = []
        for i in self.md.disasm(self.b, self.base):
            if i.id == 0:  # skipped data
                continue
            self.ins.append(i)
        self.addrs = [i.address for i in self.ins]
        bl = set()
        self.calls_at = {}
        self.lits_at = defaultdict(list)
        for i in self.ins:
            m = i.mnemonic
            if m in ('bl', 'blx') and i.operands and i.operands[0].type == ARM_OP_IMM:
                t = i.operands[0].imm
                if self.in_code(t):
                    bl.add(t)
                    self.calls_at[i.address] = t
            elif m.startswith('ldr') and len(i.operands) >= 2 and i.operands[1].type == ARM_OP_MEM and \
                    i.operands[1].mem.base == ARM_REG_PC:
                la = ((i.address + 4) & ~3) + i.operands[1].mem.disp
                v = self.r32(la)
                if v is not None:
                    self.lits_at[i.address].append(v)
        # vtable-ish entries: aligned words in the image that point at odd (thumb) code addresses
        self.vt_words = {}
        for o in range(0, len(self.b) - 3, 4):
            v = struct.unpack_from('<I', self.b, o)[0]
            if v & 1 and self.in_code(v & ~1) and (v & ~1) - self.base < len(self.b):
                self.vt_words[self.base + o] = v & ~1
        starts = set(bl)
        # code pointers loaded from literal pools (builders, callbacks, vtable-less methods)
        for vs in self.lits_at.values():
            for v in vs:
                if v & 1 and self.in_code(v & ~1):
                    starts.add(v & ~1)
        # a vtable entry is a start when its target begins with push / sub sp / a plain instruction
        for t in set(self.vt_words.values()):
            k = bisect.bisect_left(self.addrs, t)
            if k < len(self.addrs) and self.addrs[k] == t and self.ins[k].mnemonic in ('push', 'push.w', 'stmdb', 'sub', 'mov', 'movs', 'ldr', 'ldr.w', 'bx', 'b', 'b.w', 'cmp', 'ldrb', 'str'):
                starts.add(t)
        self.starts = sorted(s for s in starts if self.in_code(s))
        self.funcs = {}
        for n, s in enumerate(self.starts):
            e = self.starts[n + 1] if n + 1 < len(self.starts) else self.end
            if e - s > 0x3000:
                e = s + 0x3000
            k0, k1 = bisect.bisect_left(self.addrs, s), bisect.bisect_left(self.addrs, e)
            calls, strs, lits, mn = [], [], [], []
            for i in self.ins[k0:k1]:
                mn.append(i.mnemonic.split('.')[0])
                if i.address in self.calls_at:
                    calls.append(self.calls_at[i.address])
                for v in self.lits_at.get(i.address, ()):
                    s_ = self.cstr(v)
                    if s_:
                        strs.append(s_)
                    lits.append(v)
            self.funcs[s] = dict(end=e, calls=calls, strs=strs, lits=lits, n=k1 - k0, mn=mn)

    def func_of(self, a):
        k = bisect.bisect_right(self.starts, a) - 1
        return self.starts[k] if k >= 0 else None


def load_syms(path):
    out = {}
    for ln in open(path):
        m = re.match(r'\s*(\w+)\s*=\s*(0x[0-9a-fA-F]+)\s*;', ln)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def match(rt, k6, seeds):
    pairs = {}          # rt func -> (k66 func, how)
    rev = {}

    def add(a, b, how):
        if a in pairs or b in rev or a not in rt.funcs or b not in k6.funcs:
            return False
        pairs[a] = (b, how)
        rev[b] = a
        return True
    for a, b in seeds.items():
        add(a, b, 'seed')
    # 1. strings: a set of strings used by exactly one function in each image
    def sig(img):
        d = defaultdict(list)
        for f, x in img.funcs.items():
            if x['strs']:
                d[tuple(sorted(set(x['strs'])))].append(f)
        return d
    sr, sk = sig(rt), sig(k6)
    for key, fs in sr.items():
        if len(fs) == 1 and len(sk.get(key, ())) == 1:
            add(fs[0], sk[key][0], 'strings')
    # single strings
    one_r, one_k = defaultdict(set), defaultdict(set)
    for f, x in rt.funcs.items():
        for s in set(x['strs']):
            one_r[s].add(f)
    for f, x in k6.funcs.items():
        for s in set(x['strs']):
            one_k[s].add(f)
    for s, fs in one_r.items():
        if len(fs) == 1 and len(one_k.get(s, ())) == 1:
            add(next(iter(fs)), next(iter(one_k[s])), f'string "{s[:30]}"')
    # 2. propagation: callees in order, when the two call lists line up
    changed = True
    while changed:
        changed = False
        for a, (b, _) in list(pairs.items()):
            ca, cb = rt.funcs[a]['calls'], k6.funcs[b]['calls']
            # distinct callees in first-call order
            da, db = list(dict.fromkeys(ca)), list(dict.fromkeys(cb))
            if len(da) == len(db):
                for x, y in zip(da, db):
                    if x in pairs:
                        continue
                    if add(x, y, f'callee of {a:#x}'):
                        changed = True
            else:  # anchor by already matched callees, fill gaps of equal length
                ia = [k for k, x in enumerate(da) if x in pairs]
                for k0, k1 in zip([-1] + ia, ia + [len(da)]):
                    if k1 < len(da):
                        try:
                            j1 = db.index(pairs[da[k1]][0])
                        except ValueError:
                            continue
                    else:
                        j1 = len(db)
                    if k0 >= 0:
                        try:
                            j0 = db.index(pairs[da[k0]][0])
                        except ValueError:
                            continue
                    else:
                        j0 = -1
                    if k1 - k0 == j1 - j0 and k1 - k0 > 1:
                        for x, y in zip(da[k0 + 1:k1], db[j0 + 1:j1]):
                            if add(x, y, f'callee gap of {a:#x}'):
                                changed = True
    # 3. vtables and other function-pointer tables, slot by slot, around words already matched
    changed = True
    while changed:
        changed = False
        kloc = defaultdict(list)
        for w, t in k6.vt_words.items():
            kloc[t].append(w)
        for w, t in list(rt.vt_words.items()):
            if t not in pairs:
                continue
            ws = kloc.get(pairs[t][0], [])
            if len(ws) != 1:
                continue
            wk = ws[0]
            for d in range(-64, 65, 4):
                x, y = rt.vt_words.get(w + d), k6.vt_words.get(wk + d)
                if x is None or y is None:
                    continue
                if add(x, y, f'table slot {d:+d} of {w:#x}/{wk:#x}'):
                    changed = True
        if changed:  # and propagate calls again
            for a, (b, _) in list(pairs.items()):
                da, db = list(dict.fromkeys(rt.funcs[a]['calls'])), list(dict.fromkeys(k6.funcs[b]['calls']))
                if len(da) == len(db):
                    for x, y in zip(da, db):
                        add(x, y, f'callee of {a:#x}')
    return pairs


def data_map(rt, k6, pairs):
    """RT data / table addresses -> K66, by the literal pools of matched functions (votes)"""
    votes = defaultdict(lambda: defaultdict(int))
    for a, (b, _) in pairs.items():
        la, lb = rt.funcs[a]['lits'], k6.funcs[b]['lits']
        if len(la) != len(lb):
            continue
        for x, y in zip(la, lb):
            if x & 1 and rt.in_code(x & ~1):
                continue
            votes[x][y] += 1
    return votes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', action='append', default=[])
    ap.add_argument('--want', default=os.path.join(TOP, 'cfw/targets/play-1.6.0/rt1062/symbols.ld'))
    ap.add_argument('--json')
    a = ap.parse_args()
    p = PPF(PLAY)
    rt, k6 = Img(p, RT), Img(p, K66)
    print(f'RT: {len(rt.funcs)} functions, K66: {len(k6.funcs)} functions', file=sys.stderr)
    seeds = {}
    for s in a.seed:
        x, y = s.split('=')
        seeds[int(x, 16) & ~1] = int(y, 16) & ~1
    pairs = match(rt, k6, seeds)
    print(f'{len(pairs)} functions matched', file=sys.stderr)
    votes = data_map(rt, k6, pairs)
    want = load_syms(a.want)
    res = {}
    for n, v in sorted(want.items(), key=lambda x: x[1]):
        f = v & ~1
        if not rt.in_code(f) or not (v & 1):
            vs = votes.get(v)
            if not vs:  # a table: the nearest literal at or below it, plus the offset
                near = [x for x in votes if x <= v and v - x < 0x200 and (x >> 28) == (v >> 28)]
                if near:
                    x = max(near)
                    vs = {y + (v - x): c for y, c in votes[x].items()}
                    tag = f'via {x:#x}+{v - x:#x}'
                else:
                    tag = ''
            else:
                tag = ''
            if vs:
                best = sorted(vs.items(), key=lambda kv: -kv[1])
                res[n] = [best[0][0], f'data {tag} votes {best[:3]}']
                print(f'{n:26s} {v:#x} -> {best[0][0]:#x}  data {tag} votes {[(hex(y), c) for y, c in best[:3]]}')
            else:
                res[n] = None
                print(f'{n:26s} {v:#x}  data ?')
            continue
        m = pairs.get(f)
        if m:
            res[n] = [m[0] | (v & 1), m[1]]
            # a matched start that isn't one: the RT function saves registers first and the K66 one doesn't
            # (a getter just before it, or a block boundary inside it); seen for fw_file_write, fw_fx_saturation
            ri = next(rt.md.disasm(rt.b[f - rt.base:f - rt.base + 4], f), None)
            ki = next(k6.md.disasm(k6.b[m[0] - k6.base:m[0] - k6.base + 4], m[0]), None)
            warn = ''
            if ri and ki and ri.mnemonic.startswith('push') and not ki.mnemonic.startswith('push'):
                warn = '   <-- CHECK: RT starts with push, K66 does not'
            print(f'{n:26s} {v:#x} -> {m[0] | (v & 1):#x}  ({m[1]}){warn}')
        else:
            res[n] = None
            fs = rt.func_of(f)
            print(f'{n:26s} {v:#x}  ?  (function start known: {fs == f})')
    if a.json:
        json.dump({'pairs': {hex(k): [hex(b), h] for k, (b, h) in pairs.items()}, 'want': res}, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
