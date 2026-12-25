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
from unicorn import UC_HOOK_CODE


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
    muted = link_symbol(ppf, 'cfw_thin_muted')
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    step = link_symbol(ppf, 'cfw_rnd_step')
    vp.call_fn(step, rnd, -40)
    vp.call_fn(step, rnd, 9 + 9)  # Thin Out, sample bank
    rows = []
    for t in range(16):
        trk = vp.call_fn(d.vfn(pv, 0), pv, t)
        length = trk + (0xc0 if PLAY else 0xcc)
        assert vp.r32(length) == vp.call_fn(d.vfn(trk, 4), trk) == 16
        vp.w32(length, 64)
        assert vp.call_fn(d.vfn(trk, 4), trk) == 64
        row = [d.step(t, c) for c in range(64)]
        for st in row:
            vp.call_fn(d.vfn(st, 8), st, 1)
            if t >= 8:
                vp.call_fn(d.vfn(st, 0x10), st, 6, 60)
        rows.append(row)
    vp.mu.mem_write(pairs, b''.join(bytes([t, c]) for t in range(16) for c in range(64)))
    vp.w32(pairs + 0x800, 1024)
    vp.w32(rnd + 0x10, 1234)
    vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 1))

    def measure(label, function, *args):
        count, start, spans = 0, None, []
        lock, unlock = [link_symbol(ppf, 'cfw_edit_' + name) & ~1 for name in ('lock', 'unlock')]

        def count_instruction(cpu, address, size, data):
            nonlocal start, count
            count += 1
            if address == lock:
                start = count
            if address == unlock and start is not None:
                spans.append(count - start)
                start = None

        handle = vp.mu.hook_add(UC_HOOK_CODE, count_instruction)
        try:
            result = vp.call_fn(function, *args)
        finally:
            vp.mu.hook_del(handle)
        print(label, count, 'instructions, lock to unlock entry', spans)
        assert count and not vp.stopped
        return result, spans

    measure('refresh', tick, state, rnd)
    before = [[vp.call_fn(muted, st) for st in row] for row in rows]
    assert [sum(row) for row in before] == [63] * 16
    print('PASS 16 tracks of length 64 each retain exactly one hit')
    idx = before[-1].index(1, 32)
    result, spans = measure('preview lookup', muted, rows[-1][idx])
    assert result == 1 and not spans
    print('PASS last track, second mask word, no edit lock during lookup')
    vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 0.99))
    assert vp.call_fn(muted, rows[-1][idx]) == 1
    print('PASS previous mask remains active between the turn and the next tick')
    vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 1))
    measure('apply', apply, rnd, pv)
    assert all(bool(vp.call_fn(d.vfn(st, 0x0c), st) & 255) == (not bit)
               for steps, bits in zip(rows, before) for st, bit in zip(steps, bits))
    print('PASS all 1008 disabled trigs agree with the preview')
    print('4/4 passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        run(sys.argv[1], work)
