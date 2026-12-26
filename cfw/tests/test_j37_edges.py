#!/usr/bin/env python3
"""J37/J46 laboratory checks. No change to firmware playback or project files.

Read ARM envelope values at specified positions. The optional single-grain
edge attenuation is a host calculation. It is not a stock reader or a DSP hook.
"""

from pathlib import Path
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def check(root, profile):
    p = Probe(root, profile)
    b, e = p.b, p.e
    d = bytearray(p.load())
    d[532] = 2  # Slice, track 1
    d[1344:1350] = struct.pack('<HHH', 3, 8192, 22000)
    assert p.load(bytes(d)) == d
    inst = [e.alloc(1024), e.alloc(1024)]
    for i, base in enumerate(inst):
        e.w32(p.save + SIZE + 4 * i, base)
    rd, other = (a + b.INST_READER for a in inst)
    live = p.call('cfw_mod_ui') + 64
    stream = e.alloc(24)
    e.w32(stream, 0x5354524D)
    e.w32(b.sym('cfw_ram') + 160, stream)

    def block(pos):
        e.w32(rd + b.RD_POS, pos)
        e.w32(rd + b.RD_GAIN, 65536)
        e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis')) + 3)
        p.call('cfw_mod_block', rd)
        return e.r32(rd + b.RD_GAIN)

    for rev in (0, 1):
        e.w8(rd + b.RD_REVERSE, rev)
        for k, value in (
            (b.RD_BLOCK0, 1),
            (b.RD_BLOCK1, 9),
            (b.RD_ATTACK_END, 9 if rev else 1),
            (b.RD_DECAY_START, 1 if rev else 9),
        ):
            e.w32(rd + k, value)
        pos = list(range(0, 1025, 128))[:: 1 - 2 * rev]
        for sus, rel in ((0, 0), (100, 0), (0, 50), (100, 50)):
            e.w8(p.save + 4, sus)
            e.w8(p.save + 12, rel)
            if sus and not rel:
                off_grid = block(24 if rev else 1000)
                assert off_grid == (0 if rev else 21845)
                print(profile, 'off-grid', rev, off_grid, flush=True)
            gains = [block(x) for x in pos]
            old = e.r32(live + 8)
            assert block(pos[0]) == 65536 and e.r32(live + 8) != old
            assert gains[0] == 65536 and all(a >= z for a, z in zip(gains, gains[1:]))
            assert gains[-1] == (0 if sus or rel else 65536)
            print(profile, 'reverse', rev, 'sus', sus, 'rel', rel, gains, flush=True)
    e.w8(p.save + 4, 0)
    e.w8(p.save + 12, 0)
    e.w8(rd + b.RD_REVERSE, 0)
    inactive = bytes(e.mu.mem_read(other, 128))
    # A probe of one 1024-frame region. The host chooses each position and
    # applies an additional 64-frame linear taper at either end.
    for mismatch in (0, 1):
        source = [18000 if n < 512 or not mismatch else -18000 for n in range(1024)]
        out = []
        for _ in range(3):
            for start in range(0, 1024, 128):
                gain = block(start)
                for n in range(start, start + 128):
                    scale = min(64, n, 1023 - n)
                    value = source[n] * gain * scale // (65536 * 64)
                    assert abs(value) <= abs(source[n])
                    out.append(value)
        assert abs(source[0] - source[-1]) == 36000 * mismatch
        assert out[:1024] == out[1024:2048] == out[2048:]
        assert out[1023] == out[1024] == 0
        assert bytes(e.mu.mem_read(other, 128)) == inactive
    assert bytes(e.mu.mem_read(p.save, SIZE)) == d
    assert e.r32(stream + 4) == e.r32(stream + 8) == 0
    assert p.load(bytes(d)) == d
    print('PASS', profile, 'Slice, both seams, 3 x 1024-frame host taper, idle neighbour, recall', flush=True)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Supply one build root and keep assertions enabled')
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
