#!/usr/bin/env python3
"""In Scale+ on both banks. Compare actual firmware draws against a seeded reference."""
import hashlib
import os
from pathlib import Path
import random
import struct
import sys
import tempfile

from vdev_midifx import Device, boot_snapshot, PLAY
from vdev_sliceview import link_symbol
from vdev_scale import TSC, NAMES
from unicorn.arm_const import UC_ARM_REG_SP


def run(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    snap = str(work / f'{Path(ppf).name}.{sha[:10]}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    print(vp.profile['name'], sha)
    rnd, pv, pairs = d.ctrl + 0x160, vp.r32(d.sel + 0x5c), vp.r32(d.sel + 4)
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    choose = link_symbol(ppf, 'cfw_rnd_step')
    save = vp.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    filt = vp.r32(vp.profile['app'] + (0x2e60 if PLAY else 0x4430)) + 0x1f8
    major = next(i for i in range(39) if bytes(vp.mu.mem_read(vp.r32(NAMES + 4*i), 5)).lower() == b'major')
    widget = {'playplus-1.3.0': 0x2001dc78, 'play-1.6.0-rt': 0x2000e49c, 'play-1.6.0-k66': 0x20001f30}
    results = []

    def check(title, ok, info=None):
        results.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + title, '' if ok else info, flush=True)

    def preview(i, pct, seed):
        vp.w32(rnd + 0x10, seed)
        vp.mu.mem_write(rnd + 0x30, struct.pack('<f', pct / 100))
        vp.w32((vp.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        return vp.call_fn(vp.r32(vp.r32(rnd)), rnd, steps[i], 6, notes[i])

    def set_filter(enabled):
        vp.mu.mem_write(filt, bytes([int(enabled)]))

    def inside(i, n):
        return (n - roots[cells[i][0]]) % 12 in (0, 2, 4, 5, 7, 9, 11)

    def expect(i, pct, seed, strict):
        t, c = cells[i]
        value = seed ^ ((64*t + c + 1) * 2654435761)
        draws = []
        for n in (100, 200, 200):
            value = (value * 1664525 + 1013904223) & 0xffffffff
            draws.append(((value >> 8) * n) >> 24)
        if draws[0] >= pct or c in (3, 4):
            return 0
        return -1 if not strict and draws[2] < pct - 50 else 1

    s.run_ms(300)
    s.pad(0, 0, hold_ms=40, after_ms=150)
    s.pad(0, 19, hold_ms=40, after_ms=150)
    s.touch(9)
    s.run_ms(320)
    s.tap(3, after_ms=200)
    s.knob(9, 40, after_ms=280)
    s.knob(9, -5, after_ms=300)
    name = bytes(vp.mu.mem_read(widget[vp.profile['name']] + 0x21, 33)).split(b'\0')[0]
    check('sample Type row selects In Scale+', name == b'In Scale+', name)
    s.shot(str(work / 'in-scale-plus.png'))
    set_filter(False)
    roots = {0: 0, 8: 1, 15: 6}
    cells = [(t, c) for t in roots for c in range(5)]
    steps = [d.step(*cell) for cell in cells]
    for t, root in roots.items():
        vp.mu.mem_write(save + TSC + t, bytes([major + 1]))
        vp.mu.mem_write(save + TSC + 16 + t, bytes([root + 1]))
    for st, (t, c) in zip(steps, cells):
        vp.call_fn(d.vfn(st, 8), st, int(c != 3 or t != 0))
        note = [60, 12 if t else 0, 127 if t else 119, 0, 60][c]
        vp.call_fn(d.vfn(st, 0x10), st, 6, note)
        if c == 4:
            vp.mu.mem_write(st + 41, bytes([vp.mu.mem_read(st + 41, 1)[0] | 16]))
    notes = [d.param(t, c, 6) for t, c in cells]
    vp.mu.mem_write(pairs, b''.join(bytes(cell) for cell in cells))
    vp.w32(pairs + 0x800, len(cells))
    rng = random.Random(402)
    seeds = [rng.getrandbits(32) for _ in range(512)]
    for pct in (0, 50, 51, 75, 100):
        changes, outside, bad = 0, 0, []
        for seed in seeds:
            i = 5
            v = preview(i, pct, seed)
            kind = 0 if v == notes[i] else 1 if inside(i, v) else -1
            if kind != expect(i, pct, seed, False) or abs(v - notes[i]) > 12:
                bad.append((seed, v))
            changes += kind != 0
            outside += kind == -1
        print(pct, 'percent', changes, 'changes', outside, 'outside')
        check(f'{pct}% exact draws on 512 seeds', not bad and (pct < 75 or outside), bad[:3])
    for enabled in (False, True):
        set_filter(enabled)
        for t in roots:
            bad = []
            for i, (tr, c) in enumerate(cells):
                if tr != t:
                    continue
                for seed in seeds[:32]:
                    v = preview(i, 100, seed)
                    kind = 0 if v == notes[i] else 1 if inside(i, v) else -1
                    if (kind != expect(i, 100, seed, enabled) or abs(v - notes[i]) > 12 or
                            (kind and not ((12 <= v <= 127) if t else (0 <= v <= 119)))):
                        bad.append((i, notes[i], v, seed))
            check(f'track {t+1}, filter {enabled}, range and protected steps', not bad, bad[:4])
    set_filter(False)
    for pct, chromatic, filtered in [(50, False, False), (100, True, False), (100, False, True)]:
        set_filter(filtered)
        vp.mu.mem_write(save + TSC + 8, bytes([1 if chromatic else major + 1]))
        plus = [preview(5, pct, seed) for seed in seeds[:64]]
        vp.call_fn(choose, rnd, 1)
        strict = [preview(5, pct, seed) for seed in seeds[:64]]
        check(f'In Scale equality at {pct}%, chromatic {chromatic}, filter {filtered}', plus == strict)
        vp.call_fn(choose, rnd, -1)
    set_filter(False)
    values = [preview(i, 100, 7023) for i in range(len(cells))]
    vp.call_fn(apply, rnd, pv)
    check('Apply writes only the heard pitches and clears amount',
          values == [d.param(t, c, 6) for t, c in cells] and vp.r32(rnd + 0x30) == 0, values)
    print(f'{sum(results)}/{len(results)} passed')
    return all(results)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        raise SystemExit(0 if run(sys.argv[1], work) else 1)
