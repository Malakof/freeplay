#!/usr/bin/env python3
"""Switch patterns using the virtual panel with a live Thin Out mask."""
from pathlib import Path
import hashlib
import os
import struct
import sys
import tempfile

from vdev_midifx import Device, boot_snapshot
from vdev_sliceview import link_symbol


def run(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    snap = str(work / f'{Path(ppf).name}.{sha[:10]}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    vp, s = d.vp, d.s
    print(vp.profile['name'], sha)
    rnd = d.ctrl + 0x160
    muted = link_symbol(ppf, 'cfw_thin_muted')
    step = link_symbol(ppf, 'cfw_rnd_step')

    def switch(col):
        s.tap(2, after_ms=400)
        s.pad(0, col, hold_ms=60, after_ms=800)
        s.tap(2, after_ms=400)

    s.run_ms(300)
    for c in range(4):
        s.pad(0, c, hold_ms=40, after_ms=110)
    assert all(d.is_on(0, c) for c in range(4))
    vp.call_fn(step, rnd, -40)
    vp.call_fn(step, rnd, 9 + 9)
    pairs = vp.r32(d.sel + 4)
    vp.mu.mem_write(pairs, bytes([0, 0, 0, 1, 0, 2, 0, 3]))
    vp.w32(pairs + 0x800, 4)
    vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 1))
    s.run_ms(130)
    mask = [c for c in range(4) if vp.call_fn(muted, d.step(0, c))]
    assert len(mask) == 3, mask
    print('PASS pending preview on pattern 1', mask)
    switch(1)
    assert not any(d.is_on(0, c) or vp.call_fn(muted, d.step(0, c)) for c in range(4))
    print('PASS pattern 2 starts empty without a stale mask')
    c = mask[0]
    s.pad(0, c, hold_ms=40, after_ms=220)
    assert d.is_on(0, c) and not vp.call_fn(muted, d.step(0, c))
    print('PASS a new hit in a previously muted column is live')
    switch(0)
    assert all(d.is_on(0, c) for c in range(4))
    print('PASS leaving the preview wrote nothing into pattern 1')
    print('4/4 passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        run(sys.argv[1], work)
