#!/usr/bin/env python3
"""J77. Compare linked LFO 4 values at scheduled sixteenth-note boundaries.

python3 cfw/tests/test_j77_clock.py BUILD_ROOT
The fixture drives the foreground and Sample block routines on a synthetic
clock. It sends no MIDI. The seven-degree conversion is host-only.
"""
from hashlib import sha256
from pathlib import Path
import struct
import sys

from test_j23_lfo import Probe, PLUS, RT, K66, BI, UNI, LFO, AMOUNT, FILTER, SIZE


def degree(value, depth):
    # Round to nearest scale degree, with a symmetric rule for negative values.
    n = (abs(value)*depth*7 + 1638400) // 3276800
    return n if value >= 0 else -n


def schedule(root, profile, polarity, depth, timing):
    p = Probe(root, profile)
    e, b = p.e, p.b
    data = bytearray(p.load())
    offset = LFO+3*8
    # Sine, sync, one cycle per beat at 120 BPM. Retrigger on Play.
    data[offset:offset+8] = bytes([0, 1, 72, 5, depth, 1])+polarity
    data[AMOUNT+3*8*14+FILTER] = 50
    assert p.load(bytes(data)) == data
    e.write(p.target, struct.pack('<6h', 0, 500, 0, 0, 0, 1000))
    e.write(p.project+b.PROJ_TEMPO, struct.pack('<f', 120.0))
    p.playing = True
    start = e.r32(b.sym('fw_millis'))
    values, touched = [], set()
    for ms in range(2001):
        block = timing == 'voice' or (timing == 'middle' and 500 <= ms < 1500)
        foreground = not (timing == 'late' and 375 <= ms <= 610)
        if ms % 7 and (not block or ms % 3) and ms % 125:
            continue
        e.w32(b.sym('fw_millis'), start+ms)
        if ms % 7 == 0 and foreground:
            p.call('cfw_mod_tick', p.app)
        if block and ms % 3 == 0:
            # The mock sequencer has no real playing buffer. Supply the
            # instrument's filter target only while simulating this voice.
            e.w32(p.save+SIZE, p.inst)
            p.call('cfw_mod_block', p.inst+b.INST_READER)
            touched.add(e.r16s(p.target+2))
        if ms and ms % 125 == 0:
            phase = p.position(3)
            wave = p.signed('cfw_lfo_out', 3)
            assert p.position(3) == phase
            values.append((phase, wave, degree(wave, depth)))
    assert bytes(e.mu.mem_read(p.save, SIZE)) == data
    assert len(values) == 16 and len({phase for phase, _, _ in values}) > 8
    if block or timing == 'middle':
        assert (len(touched) > 1) == bool(depth), (timing, depth, touched)
    if polarity == UNI:
        assert all(wave >= 0 for _, wave, _ in values)
    return values, len(touched)


def run(root, profile):
    image = root / (PLUS if profile == PLUS else K66) / ('PlayPlus_FreePlay.ppf' if profile == PLUS
                                                         else 'PolyendPlay_FreePlay.ppf')
    print(profile, sha256(image.read_bytes()).hexdigest())
    results = []
    for polarity in (BI, UNI):
        for timing in ('foreground', 'voice', 'middle', 'late'):
            full, targets = schedule(root, profile, polarity, 100, timing)
            zero, _ = schedule(root, profile, polarity, 0, timing)
            assert [v[:2] for v in full] == [v[:2] for v in zero]
            assert all(value == 0 for _, _, value in zero)
            degrees = [value for _, _, value in full]
            if timing == 'foreground':
                first = full
            else:
                assert full != first, (timing, full)
            diff = max(abs(a[2]-b[2]) for a, b in zip(full, first))
            print('Uni' if polarity == UNI else 'Bi', timing, degrees, 'max change', diff,
                  'filter values at depth 100', targets)
            results.append((full, targets))
    return results


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print('Suite', sha256(Path(__file__).read_bytes()).hexdigest())
    rows = [run(Path(sys.argv[1]), target) for target in (PLUS, RT, K66)]
    assert rows[0] == rows[1] == rows[2]
    print('PASS identical timing comparisons on all three profiles')
