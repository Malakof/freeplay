#!/usr/bin/env python3
"""Exercise all 1024 trigs on a disposable virtual project. Count ARM instructions, not hardware cycles."""
import hashlib
import os
from pathlib import Path
import struct
import sys
import tempfile

from vdev_midifx import Device, boot_snapshot, PLAY
from vdev_sliceview import link_symbol
from vdev_thin_dense import measure


def run(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    snap = str(work / f'{Path(ppf).name}.{sha[:10]}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    vp = d.vp
    print(vp.profile['name'], sha)
    rnd = d.ctrl + 0x160
    pv = vp.r32(d.sel + 0x5c)
    pairs = vp.r32(d.sel + 4)
    state = vp.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    assert state
    tick = link_symbol(ppf, 'cfw_thin_tick')
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    step = link_symbol(ppf, 'cfw_rnd_step')
    source = link_symbol(ppf, 'cfw_step_source')
    rows = []
    for t in range(16):
        trk = vp.call_fn(d.vfn(pv, 0), pv, t)
        length = trk + (0xc0 if PLAY else 0xcc)
        vp.w32(length, 64)
        assert vp.call_fn(d.vfn(trk, 4), trk) == 64
        row = [d.step(t, c) for c in range(64)]
        for c, st in enumerate(row):
            vp.call_fn(d.vfn(st, 8), st, 1)
            vp.call_fn(d.vfn(st, 0x10), st, 6, 24 + c)
            vp.call_fn(d.vfn(st, 0x10), st, 2, c + t)
        rows.append(row)
    vp.mu.mem_write(pairs, b''.join(bytes([t, c]) for t in range(16) for c in range(64)))
    vp.w32(pairs + 0x800, 1024)

    def data():
        return [[bytes(vp.mu.mem_read(st, 42)) for st in row] for row in rows]

    for mode, name in [(10, 'Swap'), (11, 'Scatter')]:
        if mode == 11:
            for t, row in enumerate(rows):
                for st in row[::2 if t < 8 else 64]:
                    vp.call_fn(d.vfn(st, 8), st, 0)
        vp.call_fn(step, rnd, -40)
        vp.call_fn(step, rnd, 9 + mode)
        vp.w32(rnd + 0x10, 1234)
        vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 1))
        before = data()
        measure(vp, ppf, name + ' refresh', tick, state, rnd)
        orders = [[row.index(vp.call_fn(source, st)) for st in row] for row in rows]
        assert all(sorted(order) == list(range(64)) and not any(i == k for i, k in enumerate(order)) for order in orders)
        assert len({tuple(order) for order in orders}) == 16 and data() == before
        print('PASS', name, '16 independent row permutations, all 1024 positions moved')
        result, spans = measure(vp, ppf, name + ' lookup', source, rows[15][63])
        assert result == rows[15][orders[15][63]] and not spans
        print('PASS', name, 'last position resolves with no edit lock')
        _, spans = measure(vp, ppf, name + ' apply', apply, rnd, pv)
        assert len(spans) == 16 and max(spans) < 50000, spans
        print('PASS', name, 'separate bounded edits for 16 rows, max instructions', max(spans))
        assert data() == [[row[i] for i in order] for row, order in zip(before, orders)]
        print('PASS', name, 'all payload bytes preserved including disabled steps')
        assert vp.r32(rnd + 0x30) == 0 and all(vp.call_fn(source, st) == st for row in rows for st in row)
        print('PASS', name, 'no active mappings after apply')
    print('10/10 passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        run(sys.argv[1], work)
