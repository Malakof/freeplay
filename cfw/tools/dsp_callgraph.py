#!/usr/bin/env python3
"""The audio render's call tree, measured (engine scouting, 2026-11-22): inside the render callback, every block
that starts with push {..., lr} is a function entry; its caller is the function holding LR. Prints the tree from the
callback down with inclusive instructions per audio block and calls per block, so vtable-dispatched graph nodes
(effects, voices) show where they sit. Uses dsp_profile.py's boot snapshot.

usage: dsp_callgraph.py [image.ppf] [setting]   (setting: a ko_<name>.snap from dsp_knockout.py, default reverb)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [os.path.join(TOP, 'cfw', 'vdev'), os.path.join(TOP, 'cfw', 'tests'), HERE]
AUDIO_CB = 0x13a18


def main():
    import unicorn
    import hle
    from session import Session
    ppf = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith('.ppf') else os.path.join(TOP, 'PlayPlus_v1.3.0.ppf')
    setting = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith('.ppf') else 'reverb'
    work = os.path.join(os.environ.get('VPLAY_DIR', '/tmp/vplay-dsp'), 'dsp')
    s = Session(os.path.join(work, f'ko_{setting}.snap'), ppf=ppf)
    vp, mu = s.vp, s.vp.mu
    st = dict(on=False, n=0)
    edges, cost, entries, starts = {}, {}, {}, {}
    stack = []  # (function, sp at entry)
    call_fn = vp.call_fn

    def cf(addr, *a, **k):
        if (addr & ~1) != AUDIO_CB:
            return call_fn(addr, *a, **k)
        st['on'], stack[:] = True, [(AUDIO_CB, 1 << 32)]
        st['n'] += 1
        try:
            return call_fn(addr, *a, **k)
        finally:
            st['on'] = False
    vp.call_fn = cf

    def is_entry(a):
        r = starts.get(a)
        if r is None:
            h = int.from_bytes(mu.mem_read(a, 2), 'little')
            r = (h & 0xff00) == 0xb500 or (h == 0xe92d and mu.mem_read(a + 3, 1)[0] & 0x40)
            starts[a] = r
        return r

    def bh(m, a, sz, u):
        if not st['on']:
            return
        sp = m.reg_read(unicorn.arm_const.UC_ARM_REG_SP)
        while len(stack) > 1 and sp >= stack[-1][1]:  # returned past those frames
            stack.pop()
        if is_entry(a):
            caller = stack[-1][0]
            edges[(caller, a)] = edges.get((caller, a), 0) + 1
            entries[a] = entries.get(a, 0) + 1
            stack.append((a, sp))
        for f, _ in stack:  # inclusive cost
            cost[f] = cost.get(f, 0) + sz // 2
    mu.hook_add(unicorn.UC_HOOK_BLOCK, bh)
    hle.enable_audio(vp)
    s.run_ms(200)
    nb = max(st['n'], 1)
    kids = {}
    for (c, f), n in edges.items():
        kids.setdefault(c, set()).add(f)
    names = {}
    for ln in open(os.path.join(TOP, 'rebuild', 'export', 'functions.tsv')).read().splitlines()[1:]:
        r = ln.split('\t')
        names[int(r[0], 16)] = int(r[4])
    seen = set()

    def show(f, depth):
        c = cost.get(f, 0) / nb
        if c < 300 or depth > 9:
            return
        print(f'{"  " * depth}{f:#010x}  {c:8.0f} insns/blk  {entries.get(f, 0) / nb:5.1f} calls/blk  {names.get(f, 0):5d} B'
              + ('  (again)' if f in seen else ''))
        if f in seen:
            return
        seen.add(f)
        for k in sorted(kids.get(f, ()), key=lambda x: -cost.get(x, 0)):
            show(k, depth + 1)
    print(f'{nb} blocks; tree from the audio callback (inclusive cost, functions >= 300 insns/block)')
    show(AUDIO_CB, 0)


if __name__ == '__main__':
    main()
