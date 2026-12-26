#!/usr/bin/env python3
"""Check J4 allocations and the inactive playback path in an isolated emulator."""
import hashlib
import os
from pathlib import Path
import struct
import sys
import tempfile

from vdev_midifx import Device, boot_snapshot, K66, PLAY
from vdev_sliceview import link_symbol


def run(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    snap = str(work / f'{Path(ppf).name}.{sha[:10]}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    vp = d.vp
    print(vp.profile['name'], sha)
    state = vp.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    pool = vp.call_fn(link_symbol(ppf, 'cfw_app_pool'), vp.profile['app'])
    assert pool and state
    end = vp.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    assert end == state + 2096, 'preview and Jam layout changed'
    print('Preview storage', hex(state), 'pool', hex(pool))
    if K66:
        # The K66 uses the stock allocator. Request one more 4 KiB scratch block
        # on this throwaway instance. This is a lower bound, not a free-heap meter.
        probe = vp.call_fn(0x30c1, 4096)
        assert not vp.stopped and probe and (end <= probe or probe + 4096 <= state)
        print('PASS stock allocator returns an additional 4096 bytes', hex(probe))
    else:
        start = vp.r32(pool + 12)
        arena = start + 2 * vp.r32(pool + 16)
        if vp.r32(arena + 4) == 0x50484541:
            arena += vp.r32(arena)
        assert vp.r32(arena + 4) == 0x41524e41 and vp.r32(arena + 8) == start
        used = vp.r32(arena)
        assert arena <= state and end <= arena + used and used <= 65536
        print('PASS maps allocated in the 64 KiB sample pool arena, bytes remaining', 65536 - used)
    rnd = d.ctrl + 0x160
    choose = link_symbol(ppf, 'cfw_rnd_step')
    vp.call_fn(choose, rnd, -40)
    vp.call_fn(choose, rnd, 9 + 11)
    row = [d.step(0, c) for c in range(2)]
    vp.call_fn(d.vfn(row[0], 8), row[0], 1)
    pairs = vp.r32(d.sel + 4)
    vp.mu.mem_write(pairs, bytes([0, 0, 0, 1]))
    vp.w32(pairs + 0x800, 2)
    vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 1))
    vp.call_fn(link_symbol(ppf, 'cfw_thin_tick'), state, rnd)
    assert vp.call_fn(link_symbol(ppf, 'cfw_step_source'), row[1]) == row[0]
    print('PASS active Scatter redirects an empty sample step')
    triggered, accessed = [], []
    stock = 0x4904c if K66 else 0x6006ec4c if PLAY else 0x6010b5b8
    vp.hook_addr(stock, lambda cpu: triggered.append(True))
    vp.hook_addr(link_symbol(ppf, 'cfw_thin_state') & ~1, lambda cpu: accessed.append(True))
    # Simulate the uninitialised layout at startup. Stock sees its empty step
    # and returns before reading a context or event. No preview access is legal.
    vp.w32(d.cfw_ram, 0)
    vp.call_fn(link_symbol(ppf, 'cfw_trigger_step'), row[1], 0, 0)
    assert not vp.stopped and len(triggered) == 1 and not accessed, (triggered, accessed)
    print('PASS inactive startup goes straight to stock without accessing the maps')
    print('3/3 passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        run(sys.argv[1], work)
