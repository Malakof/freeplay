#!/usr/bin/env python3
"""J80. Compare both preview callbacks and two Saves on linked ARM images.

python3 cfw/tests/test_j80_presence.py BUILD_ROOT [--before]
Synthetic track methods distinguish a missing parameter from Note value 0.
The transport and real Jack evidence come from vdev_j80_absent.py.
"""

import hashlib
from pathlib import Path
import sys

from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def expected(notes, count):
    result = list(notes)
    for i in range(count):
        j = len(notes)-1-i
        if notes[i] is not None and notes[j] is not None:
            result[i], result[j] = notes[j], notes[i]
    return tuple(result)


def check(root, profile, before):
    folder = root / (PLUS if profile == PLUS else K66)
    image = folder / ('PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf')
    print(profile, image.name, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    saved = p.load()
    e, b = p.e, p.b
    buf = 0x2001e000
    track, vt, stvt = 0x20008800, 0x20008c00, 0x20008e00
    sel, rnd, pairs, out = 0x20009000, 0x20009200, 0x20009400, 0x20009f00
    def read(st, length):
        return bytes(e.mu.mem_read(st, length))

    def parameter(cpu, st, key, ptr, _):
        assert key == b.SP_NOTE
        if not cpu.r8(st+b.STEP_MASK) & (1 << key):
            return 0
        cpu.write(ptr, bytes([cpu.r8(st+4), 0]))
        return 1

    def write(cpu, st, key, value, _):
        assert key == b.SP_NOTE and cpu.r8(st+b.STEP_MASK) & (1 << key)
        cpu.w8(st+4, value)
        return 0

    # As in test_j61_avoid, getParam must be located in the code range.
    e.w32(buf, vt)
    e.w32(vt, e.fake_fn(lambda *_: track, 'row'))
    e.w32(stvt+b.STEP_VT_GET_PARAM, e.stub(p.sym['cfw_lfo_where'], parameter))
    e.w32(stvt+b.STEP_VT_SET_PARAM, e.fake_fn(write, 'set'))
    e.w32(stvt+b.STEP_VT_IS_ON, e.fake_fn(lambda *_: 1, 'is_on'))
    e.w32(rnd+b.RND_SEL, sel)
    e.w32(sel+b.SEL_PVIEW, buf)
    e.w32(sel+b.SEL_PAIRS, pairs)
    e.stub(b.sym('fw_rnd_reroll'), lambda *_: 0)
    cases = missing = phantoms = 0
    for bank in (0, 1):
        t = 8*bank
        e.w8(sel+b.SEL_SYNTH_BANK, bank)
        e.w32(rnd+12, 3 if bank else 9)
        p.call('cfw_rnd_step', rnd, 3)
        first = buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE
        for width in (4, 5):
            cells = [first+i*b.BUF_STEP_SIZE for i in range(width)]
            e.write(pairs, bytes(x for i in range(width) for x in (t, i)))
            e.w32(pairs+b.PAIRS_COUNT, width)
            for mask in range(1 << width):
                notes = tuple(n if mask >> i & 1 else None
                              for i, n in enumerate((0, 64, 67, 61, 59)[:width]))
                for i, (st, n) in enumerate(zip(cells, notes)):
                    e.w32(st, stvt)
                    e.w8(st+4, n if n is not None else 255)
                    e.w32(st+b.STEP_MASK, (1 << 31) | ((n is not None) << b.SP_NOTE))
                source = read(first, width*b.BUF_STEP_SIZE)
                for amount, count in ((0x3f000000, 1), (0x3f800000, 2)):
                    want = expected(notes, count)
                    e.w32(rnd+b.RND_AMOUNT, amount)
                    for i, (st, note) in enumerate(zip(cells, notes)):
                        e.w32(out, 47 if note is None else note)
                        enabled = note is not None or before
                        assert p.call('cfw_rnd_live', rnd, st, b.SP_NOTE, 0) == enabled
                        assert p.call('cfw_rnd_live', rnd, st, b.SP_NOTE, out) == enabled
                        if note is None:
                            missing += 1
                            partner = notes[-1-i]
                            extra = before and min(i, width-1-i) < count and partner is not None
                            phantoms += int(extra)
                            assert e.r32(out) == (partner if extra else 47)
                        else:
                            assert e.r32(out) == want[i]
                    assert read(first, len(source)) == source
                    p.call('cfw_rnd_apply', rnd, buf)
                    assert not e.r32(rnd+b.RND_AMOUNT)
                    assert tuple(e.r8(st+4) for st in cells) == tuple(n if n is not None else 255 for n in want)
                    e.w32(rnd+b.RND_AMOUNT, amount)
                    p.call('cfw_rnd_apply', rnd, buf)
                    assert read(first, len(source)) == source and not e.r32(rnd+b.RND_AMOUNT)
                    cases += 1
    assert read(p.save, SIZE) == saved and bool(phantoms) == before
    print('PASS', profile, cases, 'two-Save cases,', missing, 'missing-slot probes,',
          phantoms, 'missing-slot value changes')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) not in (2, 3) or sys.argv[2:] not in ([], ['--before']):
        raise SystemExit(__doc__)
    print('Suite', hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    for target in (PLUS, RT, K66):
        check(Path(sys.argv[1]), target, '--before' in sys.argv)
