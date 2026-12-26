#!/usr/bin/env python3
"""Exercise the linked streaming pump and IRQ ring handoff under fixed schedules.

Run with a build root. Pass C24 and C25 roots, in order, for a comparison.
Use --extended for the 120-block Play+ comparison with a longer runway in both directions.
Each file occupies one contiguous extent. Memory-backed reads have zero
latency. The reader samples 128 nominal positions per block before interpolation.
Columns are profile, voices, note, reverse, ticks per block, missing positions,
total positions, firmware misses, total successful reads, case, priming reads,
peak read attempts per playback tick, most missing positions on one voice and firmware version.
This measures availability, not rendered audio, physical throughput or CPU time.
"""

import argparse
from collections import namedtuple
from pathlib import Path
import struct
from vdev_stream import ENT0, ENT
from test_j36_stream import Probe, PLUS, RT, K66, A, RING, HEAD, BLOCK, CHUNK, step

SECTORS = 8192  # space for 2**20 signed 16-bit stereo frames
PERIOD = 32749
Result = namedtuple('Result', 'lost worst reads prime')


def run(root, profile, extended=False):
    blocks = 120 if extended else 20
    p = Probe(root, profile)
    e, b = p.e, p.b
    ring_size = RING * (4 if profile == PLUS else 2)
    ring = 0x81200000  # dedicate a separate mapping to the eight rings outside the 1 MiB emulator heap
    e.mu.mem_map(ring, 8 * ring_size)
    sizes = (ENT0 + 255 * ENT + 16, 8 * 256, 256, 65536,
             (2 * HEAD * 2 + 8) * 48, 8 * 4, 0x4800, 8 * 8)
    st, rd, v, win, h, base, rdmem, runs = [e.alloc(n) for n in sizes]
    app = b.sym('fw_app_obj') + b.APP_ENGINE + 4
    e.w32(b.sym('cfw_ram') + 160, st)
    e.w32(st, 0x5354524D)
    e.write(st + 60, struct.pack('<IIIII', rdmem, v, win, h, runs))
    for slot in range(8):
        e.write(st + ENT0 + slot * ENT, struct.pack('<IIIIBBHI', 0x100000, 32768, base + 4 * slot, 0, 1, 1, 1, slot))
        e.write(runs + slot * 8, struct.pack('<II', 128 + slot * SECTORS, SECTORS))
    e.write(h, b'\xff' * (2 * HEAD * 2 * 48 + 48 * 8))
    e.w8(b.sym('fw_fatfs'), 1)
    e.w32(b.sym('fw_millis'), 0)

    # A nonzero ramp with a prime period and a different phase per file.
    signal = struct.pack(f'<{PERIOD}H', *range(1, PERIOD + 1)) * 67

    def disk(cpu, drive, out, lba, count):
        nonlocal calls
        assert not cpu.mu.reg_read(A.UC_ARM_REG_IPSR)
        slot, sector = divmod(lba - 128, SECTORS)
        assert 0 <= slot < 8 and 0 < count <= CHUNK * channels // 256 + 1 and sector + count <= SECTORS
        calls += 1
        if failing or (restart and calls > 1):
            return 1
        if restart:
            # A reader changed away and back to the same slot during the transfer.
            cpu.w8(v + 7 * 32 + 25, 2)  # generation no longer matches gen_seen
        offset = 2 * (sector * 256 + slot * 7919)
        cpu.write(out, signal[offset : offset + count * 512])
        return 0

    e.stub(b.sym('fw_disk_read'), disk)

    def tick():
        nonlocal peak
        before = calls
        p.call('cfw_st_tick')
        peak = max(peak, calls - before)
        assert peak <= 2, ('too many reads per tick', peak)

    def observe(cpu, reader, *a):
        assert reader == rd + t * 256 and cpu.mu.reg_read(A.UC_ARM_REG_IPSR)
        first = min(positions)
        span = max(positions) - first + 1
        for c in range(channels):
            start = cpu.r32(reader + b.RD_DATA + 4 * c) + 2 * first
            data = struct.unpack(f'<{span}H', cpu.mu.mem_read(start, span * 2))
            values = [data[x - first] for x in positions]
            for x, y in zip(positions, values):
                expected = (channels * x + c + slots[t] * 7919) % PERIOD + 1
                assert y in (0, expected), (profile, case, t, x, y, expected)
            if c == 0:
                absent = [y == 0 for y in values]
            else:
                assert absent == [y == 0 for y in values]
        missing[t] += sum(absent)
        cpu.w32(reader + b.RD_POS, next_pos)
        return 0

    e.stub(b.sym('fw_reader_update'), observe)
    update = 'ext_st_update' if 'ext_st_update' in p.sym else 'cfw_st_update'

    results = {}
    cases = [('sync', 1), ('sync', 2), ('sync', 8), ('pairs', 8), ('distinct', 8), ('offset', 8)]
    if profile == PLUS:
        cases.append(('stereo', 8))
    for case, n in cases:
        channels = 2 if case == 'stereo' else 1
        e.w8(st + ENT0 + 16, channels)
        # Start stereo inside a chunk to cross the ring boundary in both directions.
        origin = (524288 if extended else 131072) + (2047 if channels == 2 else 0)
        slots = [i if case == 'distinct' else i // 2 if case == 'pairs' else 0 for i in range(n)]
        starts = [origin + (4359 * i if case == 'offset' else 0) for i in range(n)]
        for note in (108, 119):
            for reverse in (0, 1):
                speed = step(note)
                for per in (n, 1 if n > 1 else 0):
                    direction = -1 if reverse else 1
                    e.w32(st + 4, 0)
                    e.w32(st + 8, 0)
                    e.write(v, bytes(256))
                    e.write(ring, bytes(8 * ring_size))
                    for t in range(8):
                        reader = rd + t * 256
                        e.w32(app + 4 * t, reader - b.INST_READER if t < n else 0)
                        if t >= n:
                            continue
                        slot = slots[t]
                        source = base + 4 * slot
                        e.w8(reader + b.RD_ACTIVE, 1)
                        e.w8(reader + b.RD_REVERSE, reverse)
                        e.w32(reader + b.RD_POS, starts[t])
                        e.write(reader + b.RD_STEP, struct.pack('<f', speed))
                        e.w32(reader + b.RD_DATA, source)
                        if channels == 2:
                            e.w32(reader + b.RD_DATA + 4, base + 4)
                        e.write(v + t * 32, struct.pack(
                            '<IIIIIIBBBBI', reader, source, slot, starts[t], 0, 0, reverse, 0, 0, 0, ring + t * ring_size))

                    # One failed transfer must neither publish frames nor retry in the same tick.
                    calls = peak = 0
                    restart = False
                    failing = True
                    tick()
                    assert calls == 1 and e.r32(st + 8) == 0
                    assert all(e.r32(v + i * 32 + 16) == e.r32(v + i * 32 + 20) for i in range(n))
                    failing = False
                    if case == 'stereo' and note == 119 and per == n:
                        # Stale recipients must not receive the first transfer. Fail any second
                        # read so that a legitimate subsequent refill cannot obscure that check.
                        saved = bytes(e.mu.mem_read(v, 256))
                        calls = 0
                        restart = True
                        tick()
                        assert e.r32(st + 8) == 1 and any(e.mu.mem_read(ring, ring_size))
                        assert not any(e.mu.mem_read(ring + 7 * ring_size, ring_size))
                        restart = False
                        e.write(v, saved)
                        e.write(ring, bytes(8 * ring_size))
                        e.w32(st + 8, 0)
                    calls = 0
                    for _ in range(n * (RING // CHUNK)):
                        tick()
                    prime = calls
                    for i in range(n):
                        lo = starts[i] + 2 - RING if reverse else starts[i]
                        assert (e.r32(v + i * 32 + 16), e.r32(v + i * 32 + 20)) == (lo, lo + RING)

                    peak = 0
                    missing = [0] * n
                    for index in range(blocks):
                        e.mu.reg_write(A.UC_ARM_REG_IPSR, 16)
                        for t in range(n):
                            pos = starts[t] + direction * int(index * BLOCK * speed)
                            next_pos = starts[t] + direction * int((index + 1) * BLOCK * speed)
                            positions = [pos + direction * int(i * speed) for i in range(BLOCK)]
                            p.call(update, rd + t * 256)
                            assert e.r32(rd + t * 256 + b.RD_POS) == next_pos
                            assert e.r32(rd + t * 256 + b.RD_DATA) == base + 4 * slots[t]
                            if channels == 2:
                                assert e.r32(rd + t * 256 + b.RD_DATA + 4) == base + 4
                        e.mu.reg_write(A.UC_ARM_REG_IPSR, 0)
                        for _ in range(per if per else int(index % 2 == 1)):
                            tick()
                    assert e.r32(st + 8) == calls
                    if per == n:
                        assert sum(missing) == 0 and not e.r32(st + 4)
                    key = case, n, note, reverse, per or 0.5
                    results[key] = Result(sum(missing), max(missing), calls - prime, prime)
                    print(profile, n, note, reverse, per or 0.5, sum(missing), n * blocks * BLOCK,
                          e.r32(st + 4), calls, case, prime, peak, max(missing), p.version, flush=True)
    return results


def compare(before, after):
    assert before.keys() == after.keys()
    for key, old in before.items():
        case, n, note, reverse, per = key
        new = after[key]
        # Distinguish playback reads from the one-time cost of loading each ring.
        streams = n if case in ('distinct', 'offset') else n // 2 if case == 'pairs' else 1
        assert old.prime == n * (RING // CHUNK) and new.prime == streams * (RING // CHUNK), (key, old, new)
        assert new.lost <= old.lost and new.worst <= old.worst and new.reads <= old.reads, (key, old, new)
        if n == 8 and per == 1:
            if case in ('sync', 'stereo'):
                assert new == after['sync', 1, note, reverse, 1] and new.reads < old.reads, (key, old, new)
            elif case == 'pairs':
                assert new.lost < old.lost, (key, old, new)
            else:
                assert new.worst < old.worst, (key, old, new)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path, nargs='?')
    parser.add_argument('--extended', action='store_true', help='run 120 blocks on Play+ only')
    args = parser.parse_args()
    if not __debug__:
        parser.error('keep assertions enabled')
    profiles = (PLUS,) if args.extended else (PLUS, RT, K66)
    for board in profiles:
        old = run(args.baseline, board, args.extended)
        if args.candidate:
            compare(old, run(args.candidate, board, args.extended))
