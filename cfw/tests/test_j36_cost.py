#!/usr/bin/env python3
"""Compare streaming foreground work for one reader and eight synchronous or staggered readers.

Run with C24 and C25 build roots in order. Count emulated ARM instructions in
the first tick and until every ring holds two chunks. Positions stay fixed.
This excludes playback, physical I/O latency and device-specific cycle costs.
"""

from pathlib import Path
import struct
import sys
from unicorn import UC_HOOK_CODE
from vdev_stream import ENT0, ENT
from test_j36_stream import Probe, PLUS, RT, K66, A, RING, HEAD, CHUNK, step

START = 131072 + 14001  # odd frame, wraps the ring during the first chunk
HEADER = 44
PERIOD = 32749


def run(root, profile, channels, voices, staggered, version):
    p = Probe(root, profile)
    assert p.version.endswith('-' + version), (root, p.version, version)
    e, b = p.e, p.b
    stride = RING * (4 if profile == PLUS else 2)
    ring = 0x81200000  # separate mapping outside the 1 MiB emulator heap
    e.mu.mem_map(ring, 8 * stride)
    heads_size = (2 * HEAD * 2 + 8) * 48
    sizes = (ENT0 + 255 * ENT + 16, 8 * 256, 256, 65536, heads_size, 8 * 4, 0x4800, 8)
    st, rd, v, win, heads, base, rdmem, runs = [e.alloc(size) for size in sizes]
    app = b.sym('fw_app_obj') + b.APP_ENGINE + 4
    e.w32(b.sym('cfw_ram') + 160, st)
    e.w32(st, 0x5354524D)
    e.write(st + 60, struct.pack('<IIIII', rdmem, v, win, heads, runs))
    e.write(st + ENT0, struct.pack('<IIIIBBHI', 0x100000, 32768, base, HEADER, channels, 1, 1, 0))
    e.write(runs, struct.pack('<II', 128, 8193))
    e.write(heads, b'\xff' * heads_size)
    e.w8(b.sym('fw_fatfs'), 1)
    e.w32(b.sym('fw_millis'), 0)
    starts = [START + (2 * i if staggered else 0) for i in range(voices)]
    for i, start in enumerate(starts):
        reader = rd + i * 256
        e.w32(app + 4 * i, reader - b.INST_READER)
        e.w8(reader + b.RD_ACTIVE, 1)
        e.w32(reader + b.RD_POS, start)
        e.w32(reader + b.RD_DATA, base)
        e.write(reader + b.RD_STEP, struct.pack('<f', step(119)))
        e.write(v + i * 32, struct.pack('<IIIIIIBBBBI', reader, base, 0, start, 0, 0, 0, 0, 0, 0, ring + i * stride))

    signal = struct.pack(f'<{PERIOD}H', *range(1, PERIOD + 1)) * 65
    reads = instructions = 0

    def disk(cpu, drive, out, lba, sectors):
        nonlocal reads
        assert not cpu.mu.reg_read(A.UC_ARM_REG_IPSR)
        offset = (lba - 128) * 512
        assert 0 <= offset and 0 < sectors <= CHUNK * channels // 256 + 1
        assert offset + sectors * 512 <= len(signal)
        reads += 1
        cpu.write(out, signal[offset:offset + sectors * 512])
        return 0

    def count(*args):
        nonlocal instructions
        instructions += 1

    e.stub(b.sym('fw_disk_read'), disk)
    hook = e.mu.hook_add(UC_HOOK_CODE, count)
    shared = version == 'C25' and not staggered
    ticks = 1 if shared else voices
    for tick in range(1, ticks + 1):
        p.call('cfw_st_tick')
        assert reads == 2 * tick
        chunks = 0
        for i, start in enumerate(starts):
            low, high = struct.unpack('<II', e.mu.mem_read(v + i * 32 + 16, 8))
            assert low == start and high - low in (0, CHUNK, 2 * CHUNK)
            chunks += (high - low) // CHUNK
        assert chunks == 2 * tick * (voices if shared else 1)
        if tick == 1:
            first, delivered = instructions, chunks
    e.mu.hook_del(hook)
    for i, start in enumerate(starts):
        for c in range(channels):
            addr = ring + i * stride + c * 2 * RING
            data = struct.unpack(f'<{RING}H', e.mu.mem_read(addr, 2 * RING))
            for frame in range(start, start + RING):
                expected = (HEADER // 2 + channels * frame + c) % PERIOD + 1 if frame < start + 2 * CHUNK else 0
                assert data[frame % RING] == expected, (p.version, profile, i, c, frame)
    case = 'offset' if staggered else 'sync'
    print(p.version, profile, channels, voices, case, delivered, first, instructions, ticks, reads, flush=True)
    return first, instructions


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('usage: test_j36_cost.py C24_BUILD_ROOT C25_BUILD_ROOT')
    old, new = map(Path, sys.argv[1:])
    print('version profile channels voices case first_chunks first_tick_instructions total_instructions ticks reads')
    for board in (PLUS, RT, K66):
        for nch in ((1, 2) if board == PLUS else (1,)):
            for n, offset in ((1, False), (8, False), (8, True)):
                before = run(old, board, nch, n, offset, 'C24')
                after = run(new, board, nch, n, offset, 'C25')
                # Only a shared eight-voice stereo tick can cost more than C24.
                # Allow up to 20% for its burst, and no increase at equal volume.
                burst = 120 if nch == 2 and n == 8 and not offset else 100
                assert 0 < after[0] * 100 <= before[0] * burst, (before, after)
                assert 0 < after[1] <= before[1], (before, after)
