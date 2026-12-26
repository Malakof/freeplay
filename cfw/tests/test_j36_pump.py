#!/usr/bin/env python3
"""Exercise the actual foreground pump and IRQ ring handoff in controlled schedules.

Memory-backed reads encode the source position in each frame. A reader stub samples
128 nominal positions per audio block. No project, audio file or boot required.
"""

from pathlib import Path
import struct
import sys
from vdev_stream import ENT0, ENT
from test_j36_stream import Probe, PLUS, RT, K66, A, RING, HEAD, BLOCK, step

N = 20


def run(root, profile):
    p = Probe(root, profile)
    e, b = p.e, p.b
    st, rd, v, ring, win, h, base, rdmem, runs = [
        e.alloc(n) for n in (ENT0 + 255 * ENT + 16, 8 * 256, 256, 8 * RING * 2, 65536, 2 * HEAD * 2 * 48 + 48 * 8, 2, 0x4800, 8)
    ]
    app = b.sym('fw_app_obj') + b.APP_ENGINE + 4
    e.w32(b.sym('cfw_ram') + 160, st)
    e.w32(st, 0x5354524D)
    e.write(st + 60, struct.pack('<IIIII', rdmem, v, win, h, runs))
    e.write(st + ENT0, struct.pack('<IIIIBBH', 0x100000, 32768, base, 0, 1, 1, 1))
    e.write(runs, struct.pack('<II', 128, 4096))
    e.write(h, b'\xff' * (2 * HEAD * 2 * 48 + 48 * 8))
    e.w8(b.sym('fw_fatfs'), 1)
    e.w32(b.sym('fw_millis'), 0)

    # Prime period well above one ring and coprime to chunk length.
    period = struct.pack('<32749H', *range(1, 32750))
    signal = period * 33

    def disk(cpu, drive, out, lba, count):
        assert not cpu.mu.reg_read(A.UC_ARM_REG_IPSR)
        assert 128 <= lba and lba + count <= 4224 and count <= 17
        offset = (lba - 128) * 512
        cpu.write(out, signal[offset : offset + count * 512])
        return 0

    e.stub(b.sym('fw_disk_read'), disk)

    def observe(cpu, reader, *a):
        assert cpu.mu.reg_read(A.UC_ARM_REG_IPSR)
        start = cpu.r32(reader + b.RD_DATA) + 2 * min(positions)
        span = max(positions) - min(positions) + 1
        data = struct.unpack(f'<{span}H', cpu.mu.mem_read(start, span * 2))
        first = min(positions)
        values = [data[x - first] for x in positions]
        assert all(y in (0, x % 32749 + 1) for x, y in zip(positions, values))
        missing.append(values.count(0))
        cpu.w32(reader + b.RD_POS, next_pos)
        return 0

    e.stub(b.sym('fw_reader_update'), observe)
    update = 'ext_st_update' if 'ext_st_update' in p.sym else 'cfw_st_update'

    for n in (1, 2, 8):
        for note in (108, 119):
            for reverse in (0, 1):
                speed = step(note)
                for per in (n, 1 if n > 1 else 0):
                    start = 131072
                    direction = -1 if reverse else 1
                    e.w32(st + 4, 0)
                    e.w32(st + 8, 0)
                    e.write(v, bytes(256))
                    e.write(ring, bytes(8 * RING * 2))
                    for t in range(8):
                        reader = rd + t * 256
                        e.w32(app + 4 * t, reader - b.INST_READER if t < n else 0)
                        e.w8(reader + b.RD_ACTIVE, 1)
                        e.w8(reader + b.RD_REVERSE, reverse)
                        e.w32(reader + b.RD_POS, start)
                        e.write(reader + b.RD_STEP, struct.pack('<f', speed))
                        e.w32(reader + b.RD_DATA, base)
                        e.write(
                            v + t * 32,
                            struct.pack(
                                '<IIIIIIBBBBI', reader, base, 0, start, 0, 0, reverse, 0, 0, 0, ring + t * 2 * RING
                            ),
                        )
                    for _ in range(n * 4):
                        p.call('cfw_st_tick')
                    assert e.r32(st + 8) == 4 * n
                    missing = []
                    for index in range(N):
                        pos = start + direction * int(index * BLOCK * speed)
                        next_pos = start + direction * int((index + 1) * BLOCK * speed)
                        positions = [pos + direction * int(i * speed) for i in range(BLOCK)]
                        e.mu.reg_write(A.UC_ARM_REG_IPSR, 16)
                        for t in range(n):
                            p.call(update, rd + t * 256)
                        e.mu.reg_write(A.UC_ARM_REG_IPSR, 0)
                        for _ in range(per if per else int(index % 2 == 1)):
                            p.call('cfw_st_tick')
                    assert len(missing) == n * N
                    if per == n:
                        assert sum(missing) == 0 and not e.r32(st + 4)
                    print(
                        profile,
                        n,
                        note,
                        reverse,
                        per or 0.5,
                        sum(missing),
                        n * N * BLOCK,
                        e.r32(st + 4),
                        e.r32(st + 8),
                        flush=True,
                    )


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Supply one build root and keep assertions enabled')
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
