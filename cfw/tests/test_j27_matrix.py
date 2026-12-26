#!/usr/bin/env python3
"""Check all 32 Drift restarts and the eight linked filter targets without a boot.

python3 cfw/tests/test_j27_matrix.py cfw/build/post19/c18-p1
"""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from test_j23_lfo import AMOUNT, FILTER, K66, LFO, MASK, PLUS, RT, SIZE, UNI, Probe

SOURCES, TRACKS = range(4), range(8)
RATES = (8, 56, 64, 72)  # 0.1, 6.4, 12.8 and 25.6 Hz
LOCAL = struct.Struct('<8I8I8hBBxx')  # phase, cycle, output, active, pending


def drift(phase, seed):
    """Integer reference for unipolar Drift. No calls to the linked sampler."""
    def noise(index):
        v = (0x9e3779b1 * (index + 1)) & MASK
        v = (0x85ebca77 * (v ^ (v >> 15))) & MASK
        return ((v ^ (v >> 13)) >> 16) - 32768

    a, b = noise(seed), noise(seed + 1)
    q = phase >> 17
    weight = ((q * q >> 15) * (3 * 32768 - 2 * q)) >> 15
    value = a + (((b - a) >> 1) * weight >> 14)
    return min(32767, max(0, (value + 32768) >> 1))


def increment(rate):
    # All selected rates use an exact octave of the 0.05 Hz base.
    def f32(x):
        return struct.unpack('<f', struct.pack('<f', x))[0]
    return int(f32(f32(0.05) * 2 ** (rate // 8) * 4294967.0)) * 3


def advance(pos, step):
    carry, phase = divmod(pos[0] + step, 1 << 32)
    return phase, (pos[1] + carry) & MASK


def run(root, profile):
    folder = root / (PLUS if profile == PLUS else K66)
    image = folder / ('PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf')
    symbols = folder / {PLUS: 'link.map', RT: 'link_rt1062.map', K66: 'link_k66.map'}[profile]
    for path in (image, symbols):
        print(profile, path.name, sha256(path.read_bytes()).hexdigest())

    p = Probe(root, profile)
    e, b = p.e, p.b

    def amount(src, t):
        return AMOUNT + 14 * (8 * src + t) + FILTER

    fixture = bytearray(p.load())
    fixture[580:588] = bytes([254, 147, 229, 8, 0, 0, 0, 0])
    for src, rate in enumerate(RATES):
        fixture[LFO + 8 * src:LFO + 8 * src + 8] = bytes([6, 0, rate, 5, 100, 0]) + UNI
        for t in TRACKS:
            fixture[amount(src, t)] = 10
    assert p.load(bytes(fixture)) == fixture
    local = p.call('cfw_jam_state') + 4136 + 8 * 2 * 4 * 4
    assert local == p.mod + 9576 and LOCAL.size == 84

    def row(src):
        return LOCAL.unpack(e.mu.mem_read(local + LOCAL.size * src, LOCAL.size))

    def target(_, inst, i, *_args):
        offset = {1: 64, 8: 132, 9: 148}.get(i)
        return inst + offset if offset else 0

    voices = [e.alloc(1024) for _ in TRACKS]
    vt = e.fake_vtable({0x18: (target, 'sample target')})
    for t, inst in enumerate(voices):
        e.w32(p.save + SIZE + 4 * t, inst)
        e.w32(inst, vt)
        e.write(inst + 64, struct.pack('<6h', 0, 500, 0, 0, 0, 1000))

    def toggle(bits):
        for src in SOURCES:
            p.call('cfw_lfo_trigger', src, bits)
            fixture[584 + src] ^= bits
        assert bytes(e.mu.mem_read(p.save, SIZE)) == fixture

    def cutoff(waves):
        # Depth 100, amount +10, range 0..1000. Truncate each source first.
        return 500 + (sum((w >> 1) // 10 for w in waves) * 1000 >> 14)

    shared = [p.position(src) for src in SOURCES]
    steps = list(map(increment, RATES))
    positions = {}
    distinct = set()
    clock = b.sym('fw_millis')
    blocks = 0

    def block(*hits):
        nonlocal blocks
        blocks += 1
        pending = 0
        for t in hits:
            assert p.call('cfw_mod_note', voices[t] + 132, 123) == 123
            pending |= 1 << t
            assert all(row(src)[25] == pending & fixture[584 + src] for src in SOURCES)
        e.w32(clock, e.r32(clock) + 3)
        for inst in voices:  # eight readers, one update
            p.call('cfw_mod_block', inst + b.INST_READER)
        shared_waves = []
        waves = [[] for _ in TRACKS]
        for src in SOURCES:
            shared[src] = advance(shared[src], steps[src])
            assert p.position(src) == shared[src], (blocks, src, p.position(src), shared[src])
            common = drift(*shared[src])
            shared_waves.append(common)
            assert p.signed('cfw_lfo_out', src) == common
            r = row(src)
            for t in TRACKS:
                old = positions.get((src, t), (0, 0))
                mapped = fixture[amount(src, t)]
                if not mapped or not fixture[584 + src] & (1 << t):
                    positions.pop((src, t), None)
                    assert r[8 + t] == 0
                elif t in hits:
                    positions[src, t] = (0, (old[1] + 1) & MASK)
                elif (src, t) in positions:
                    positions[src, t] = advance(old, steps[src])
                if (src, t) in positions:
                    phase, count = positions[src, t]
                    out = drift(phase, (src << 24) + ((t + 1) << 20) + count)
                    got = r[t], r[8 + t], r[16 + t]
                    assert got == (phase, count, out), (blocks, src, t, got, phase, count, out)
                    waves[t].append(out)
                else:
                    waves[t].append(common if mapped else 0)
            active = sum(1 << t for t in TRACKS if (src, t) in positions)
            assert r[24:] == (active, 0), (blocks, src, r[24:], active)
        filters = [e.r16s(inst + 66) for inst in voices]
        for t, w in enumerate(waves):
            assert filters[t] == cutoff(w), (blocks, t, filters[t], w, cutoff(w))
            for src in SOURCES:
                # Every pair must make a difference in a real, rounded target
                # compared with both dropping it and using the shared phase.
                missing = cutoff(w[:src] + w[src + 1:])
                fallback = cutoff(w[:src] + [shared_waves[src]] + w[src + 1:])
                if (src, t) in positions and filters[t] not in (missing, fallback):
                    distinct.add((src, t))
        return filters

    toggle(255)
    assert all(row(src)[24:] == (0, 0) for src in SOURCES)
    assert p.call('cfw_mod_note', voices[0] + 148, 123) == 123  # End alone
    assert len(set(block())) == 1 and not positions
    first = block(*TRACKS)
    assert len(positions) == 32
    for t in TRACKS:
        block(t, t)  # two hits before one update, staggered across voices
    for src in SOURCES:
        assert len(set(row(src)[:8])) == 8
    for _ in range(54):
        block()
    assert len(distinct) == 32
    assert all(row(src)[8 + t] >= 3 for src in (1, 2, 3) for t in TRACKS)
    print(profile, blocks, 'blocks, 32 distinct contributions, first filters', first)

    # Accelerate track 8 only. Leave its neighbour and all shared clocks running.
    for count in (65535, MASK):
        for src in SOURCES:
            phase = (-2 * steps[src]) & MASK
            e.w32(local + LOCAL.size * src + 28, phase)
            e.w32(local + LOCAL.size * src + 60, count)
            positions[src, 7] = phase, count
        block()
        before = row(0)[23]
        block()
        after = row(0)[23]
        assert all(row(src)[7] == 0 and row(src)[15] == (count + 1) & MASK for src in SOURCES)
        assert abs(before - after) <= 2  # slow LFO, 0.0003 cycle per update
        if count == 65535:
            assert after != drift(0, 8 << 20)  # catch a 16-bit restart at zero
        block()
        print(profile, 'track 8 cycle', count, 'to', row(0)[15], 'Drift', before, after)

    toggle(2)  # track 2 goes back to the shared source on all four LFOs
    block(1)
    values = [block(0), block(), block()]
    assert len(positions) == 28 and any(v[0] != v[1] for v in values)
    print(profile, 'four sources, tracks 1 and 2', [v[:2] for v in values])

    # The guide's two-track case. Keep just one common source mapped to both.
    for src in SOURCES:
        for t in TRACKS:
            if src or t >= 2:
                fixture[amount(src, t)] = 0
                e.w8(p.save + amount(src, t), 0)
    block(1)
    values = block(0)
    assert set(positions) == {(0, 0)} and row(0)[0] == 0
    assert values[0] != values[1] and values[2:] == [500] * 6
    block()
    assert bytes(e.mu.mem_read(p.save, SIZE)) == fixture
    print('PASS', profile, blocks, 'updates, track 1 retrigger and track 2 shared', values[:2])


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__ + '\nRun with assertions enabled.')
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
