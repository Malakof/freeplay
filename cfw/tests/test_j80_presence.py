#!/usr/bin/env python3
"""J80. Compare both preview callbacks and two Saves on linked ARM images.

python3 cfw/tests/test_j80_presence.py BUILD_ROOT [--before]
Synthetic track methods distinguish a missing parameter from Note value 0.
The transport and real Jack evidence come from vdev_j80_absent.py.
"""

import hashlib
from pathlib import Path

from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def expected(notes, bank, half, before):
    # C05 paired physical positions, including No Note and missing locks.
    # C24 pairs only pitched hits. Sample note zero is still a valid pitch.
    play = [i for i, n in enumerate(notes) if before or (n is not None and (not bank or n >= 12))]
    pairs = len(play) // 2
    result = list(notes)
    for k in range((pairs + 1) // 2 if half else pairs):
        i, j = play[k], play[-1-k]
        if notes[i] is not None and notes[j] is not None:
            result[i], result[j] = notes[j], notes[i]
    return tuple(result)


def check(root, profile, before, modes=False, old=False, seeds=16):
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
    if modes:
        def bounds(cpu, st, key, lo, hi):
            cpu.write(lo, bytes(2))
            cpu.write(hi, bytes([127 if bank else 119, 0]))
            return 0

        e.w8(b.sym('cfw_ram') + 0x33, 1)
        e.w32(stvt + b.STEP_VT_RANGE, e.fake_fn(bounds, 'bounds'))
        e.w32(b.sym('fw_app_obj') + b.APP_PATMGR + b.PM_PROJECT, p.project)
        major = next(i for i in range(39) if e.r16s(b.sym('fw_scale_masks') + 2*i) == 0xab5)
        e.w32(p.project + b.PROJ_SCALE, major)
        for bank in (0, 1):
            t = 8*bank
            e.w8(sel + b.SEL_SYNTH_BANK, bank)
            e.w32(rnd + 12, 3 if bank else 9)
            e.write(pairs, bytes(x for i in range(4) for x in (t, i)))
            e.w32(pairs + b.PAIRS_COUNT, 4)
            first = buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE
            cells = [first+i*b.BUF_STEP_SIZE for i in range(4)]
            current = 0
            for name, pos in zip(('Walk', 'Octave', 'Mirror', 'Degrees', 'In Scale+', 'In Scale', 'Reply'),
                                 (1, 2, 3, 16, 17, 18, 21) if bank else (1, 2, 3, 14, 15, 16, 18)):
                p.call('cfw_rnd_step', rnd, pos-current)
                current = pos
                changed = missing = calls = 0
                for seed in range(seeds):
                    for mask in range(16):
                        notes = [60, 64, 67, 62]
                        if seed % 4 < 2:
                            notes[seed % 4] = 0
                        for amount in (0x3f000000, 0x3f800000):
                            e.w32(rnd+b.RND_AMOUNT, amount)
                            e.w32(rnd+b.RND_SEED, seed)
                            for i, st in enumerate(cells):
                                e.w32(st, stvt)
                                e.w8(st+4, notes[i] if mask >> i & 1 else 255)
                                e.w32(st+b.STEP_MASK, (1 << 31) | ((mask >> i & 1) << b.SP_NOTE))
                            source = read(first, 4*b.BUF_STEP_SIZE)
                            want = []
                            for i, st in enumerate(cells):
                                present = bool(mask >> i & 1)
                                active = present or (old and name != 'Mirror')
                                assert p.call('cfw_rnd_live', rnd, st, b.SP_NOTE, 0) == active, (name, i, mask)
                                for value in ([notes[i]] if present else [0, 61]):
                                    e.w32(out, value)
                                    assert p.call('cfw_rnd_live', rnd, st, b.SP_NOTE, out) == active
                                    if not present:
                                        missing += 1
                                        assert active or e.r32(out) == value
                                want.append(e.r32(out) if present else 255)
                            assert read(first, len(source)) == source
                            p.call('cfw_rnd_apply', rnd, buf)
                            got = [e.r8(st+4) for st in cells]
                            assert got == want, (name, bank, seed, mask, got, want)
                            if bank and not old:
                                assert all(got[i] == 0 for i in range(4) if mask >> i & 1 and not notes[i])
                            changed += any(v != 255 and v != notes[i] for i, v in enumerate(got))
                            calls += 1
                assert changed, name
                print('PASS', profile, bank, name, calls, 'saves', missing, 'missing probes', changed, 'edits')
        assert read(p.save, SIZE) == saved
        return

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
                    want = expected(notes, bank, amount == 0x3f000000, before)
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
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--before', action='store_true', help='C05 Mirror control')
    group.add_argument('--all-notes', action='store_true', help='all seven Note transforms')
    group.add_argument('--c11', action='store_true', help='C11 control before the wider guard')
    parser.add_argument('--seeds', type=int, default=16)
    parser.add_argument('--profile', choices=(PLUS, RT, K66))
    args = parser.parse_args()
    if not __debug__ or not 1 <= args.seeds <= 16:
        raise SystemExit(__doc__)
    print('Suite', hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    for target in ([args.profile] if args.profile else (PLUS, RT, K66)):
        check(args.root, target, args.before, args.all_notes or args.c11, args.c11, args.seeds)
