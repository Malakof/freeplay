#!/usr/bin/env python3
"""Supply controlled ring coverage to the linked IRQ path in cfw_st_update.

No physical or emulated storage and no recordings. The replacement reader
observes availability at 128 nominal positions per block before interpolation.
"""

from pathlib import Path
import math
import struct
import sys
from vdev_stream import ENT0, ENT
from test_j23_lfo import Probe, PLUS, RT, K66, A

BLOCK = 128
RING = 16384
HEAD = 2048
CHUNK = 4096


def step(note):
    return struct.unpack('<f', struct.pack('<f', 2 ** ((note - 60) / 12)))[0]


def check(root, profile):
    p = Probe(root, profile)
    e, b = p.e, p.b
    st, rd, voice, ring, win, heads, base = [
        e.alloc(size) for size in (ENT0 + 255 * ENT + 16, 256, 256, RING * 4, 65536, 4096 * 2 * 48 + 48 * 8, 2)
    ]
    e.w32(b.sym('cfw_ram') + 160, st)
    e.w32(st, 0x5354524D)
    e.write(st + 64, struct.pack('<III', voice, win, heads))
    e.write(st + ENT0, struct.pack('<IIIIBB', 0x100000, 32768, base, 0, 1, 1))
    e.w8(rd + b.RD_ACTIVE, 1)
    e.w32(rd + b.RD_DATA, base)
    e.write(voice, struct.pack('<III', rd, base, 0))
    e.w32(voice + 28, ring)
    e.write(ring, b'\x11\x11' * RING)
    e.write(heads + 8, b'\x22\x22' * HEAD)
    observations = []

    def observe(cpu, reader, *args):
        assert reader == rd and cpu.mu.reg_read(A.UC_ARM_REG_IPSR)
        data = cpu.r32(rd + b.RD_DATA)
        values = [cpu.r16s(data + 2 * x) for x in positions]
        observations.append(values)
        adjacent = [cpu.r16s(data + 2 * (x + (-1 if rev else 1))) for x in positions]
        if note == 109 and tag == 'head' and not rev:
            assert values.count(0) == 10
            assert sum(a == 0 or z == 0 for a, z in zip(values, adjacent)) == 11
        return 0

    e.stub(b.sym('fw_reader_update'), observe)
    e.mu.reg_write(A.UC_ARM_REG_IPSR, 16)
    for note in (105, 108, 109, 114, 119):
        for rev in (0, 1):
            speed = step(note)
            pos = 131072 + (-1 if rev else 1) * 1536
            positions = [pos + (-1 if rev else 1) * math.floor(i * speed) for i in range(BLOCK)]
            e.w32(rd + b.RD_POS, pos)
            e.w8(rd + b.RD_REVERSE, rev)
            e.write(rd + b.RD_STEP, struct.pack('<f', speed))
            row = []
            for tag in ('full', 'half', 'empty', 'head', 'stale'):
                span = RING if tag in ('full', 'stale') else HEAD if tag == 'half' else 0
                low = pos + 2 - span if rev else pos
                e.write(voice + 16, struct.pack('<II', low, low + span))
                e.w8(voice + 26, int(tag == 'stale'))
                # heads() prepares the trigger Start minus a 64-frame lead.
                # A reverse reader chooses from the lower end of its span.
                start = pos - 64
                e.write(heads, struct.pack('<HBBI', 0, tag == 'head', 0, start))
                prior = e.r32(st + 4)
                observations.clear()
                p.call('ext_st_update' if 'ext_st_update' in p.sym else 'cfw_st_update', rd)
                assert e.r32(rd + b.RD_DATA) == base and e.r32(st + 8) == 0
                expect = [
                    0x2222
                    if tag == 'head' and not rev and start <= x < start + HEAD
                    else 0x1111
                    if tag != 'stale' and low <= x < low + span
                    else 0
                    for x in positions
                ]
                assert observations == [expect], (
                    profile,
                    note,
                    rev,
                    tag,
                    len(observations),
                    set(observations[0]),
                    observations[0][:5],
                    expect[:5],
                )
                row.append((expect.count(0), e.r32(st + 4) - prior))
            assert row[0][0] == 0 and row[2][0] == row[4][0] == BLOCK
            assert row[0][1] == 0
            assert row[3][0] == (BLOCK if rev else sum(x >= pos - 64 + HEAD for x in positions))
            print(profile, note, rev, row, flush=True)


def capacity():
    # Optimistic sustained bound after the initial lead runs out. Perfect
    # scheduling, no transfer overhead or contention, one chunk per pass.
    for note in (105, 108, 109, 114, 119):
        for voices in (1, 2, 8):
            limit_ms = 1000 * CHUNK / (voices * 44100 * step(note))
            print('ideal interval ms', note, voices, round(limit_ms, 4))
    assert 5.80 < 1000 * CHUNK / (44100 * step(108)) < 5.81


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Supply one build root and keep assertions enabled')
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
    capacity()
