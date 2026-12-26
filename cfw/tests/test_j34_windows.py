#!/usr/bin/env python3
"""J34 study. Feed the linked ARM detector rolling windows without touching storage.

Usage: python3 cfw/tests/test_j34_windows.py BUILD_ROOT
The moving origin is an emulator address translation, not valid C pointer arithmetic.
No interface, stream, audio callback, filesystem or firmware code is changed.
"""

from functools import partial
from pathlib import Path
import struct
import sys
from unittest.mock import patch
from unicorn import UC_HOOK_MEM_READ
from emu import Emu
from test_j34_beat import Slicer, PLUS, PCM, impulses


def compare(d, frames, channels, rate, count):
    e = d.e
    full = PCM, PCM + 0x100000 if channels == 2 else PCM
    moving = (0x82200000, 0x82300000)[:channels]
    planes = impulses(frames, count, channels)[:channels]
    hop = rate // 172
    budget = 8 if rate < 48 * 1024 else 4 if rate < 96 * 1024 else 2
    # Deliberately straddle an analysis-pass boundary with an onset.
    for p in planes:
        for i in range(budget * hop * 5 - 3, budget * hop * 5 + 60):
            struct.pack_into('<h', p, 2 * i, (1 if i & 1 else -1) * 16000)
    for address, p in zip(full, planes):
        e.write(address, p)
    resident, sliding = e.alloc(156), e.alloc(156)
    cuts1, cuts2 = e.alloc(64), e.alloc(64)
    maximum = accesses = stack = ticks = 0

    def observe(mu, access, address, size, value, user):
        nonlocal accesses
        assert any(base <= address and address + size <= base + span for base in moving)
        accesses += 1

    hook = e.mu.hook_add(UC_HOOK_MEM_READ, observe, begin=moving[0], end=moving[-1] + 0x3FFF)
    while True:
        ticks += 1
        start = e.r32(resident)
        begin = max(0, start - hop)
        end = min(frames, start + budget * hop)
        span = 2 * (end - begin)
        maximum = max(maximum, span * channels)
        for base, p in zip(moving, planes):
            e.write(base, p[2 * begin : 2 * end])
        done = e.call(d.cfw['beat_scan_tick'], resident, *full, frames, rate)
        e.write(e.stack_top - 1024, b'\x5a' * 1024)
        after = e.call(d.cfw['beat_scan_tick'], sliding, moving[0] - 2 * begin, moving[-1] - 2 * begin, frames, rate)
        used = bytes(e.mu.mem_read(e.stack_top - 1024, 1024)).lstrip(b'\x5a')
        stack = max(stack, len(used))
        assert done == after and start < e.r32(sliding) == end
        assert e.mu.mem_read(resident, 156) == e.mu.mem_read(sliding, 156)
        if done:
            break
    e.mu.hook_del(hook)
    assert accesses >= frames and 0 < stack < 1024
    for level in range(1, 17):
        e.call(d.cfw['beat_pick'], resident, level, cuts1)
        e.call(d.cfw['beat_pick'], sliding, level, cuts2)
        assert e.mu.mem_read(cuts1, 64) == e.mu.mem_read(cuts2, 64)
        n = e.r16s(cuts1)
        assert n >= count and e.r16s(cuts1 + 2 * (n - 1)) > 30000
    print(f'PASS {rate=} {frames=} {channels=} {ticks=} {maximum=} B {accesses=} {stack=} B', flush=True)


def check(root):
    with patch('emu_slice.Emu', partial(Emu, count_instructions=False)):
        d = Slicer(root, PLUS)
    for addr, n in ((PCM, 0x200000), (0x82200000, 0x4000), (0x82300000, 0x4000)):
        d.e.mu.mem_map(addr, n)
    for rate in (44100, 48000):
        for bars, channels in ((1, 2), (2, 1), (2, 2)):
            compare(d, round(rate * 240 * bars / 170), channels, rate, 16 * bars)
        compare(d, rate * 2, 2, rate, 16)
    compare(d, 384000, 2, 192000, 16)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Supply one build root and keep assertions enabled')
    check(Path(sys.argv[1]))
