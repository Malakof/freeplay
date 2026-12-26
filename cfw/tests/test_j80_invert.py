#!/usr/bin/env python3
"""Compare Invert with a sorted pitch list. Run on a linked BUILD_ROOT."""

import argparse
import hashlib
from pathlib import Path
import struct
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def reference(notes, allowed, amount, locked):
    order = {note: i for i, note in enumerate(allowed)}
    positions = [i for i, v in enumerate(notes) if i not in locked and v in order]
    result = list(notes)
    if positions:
        center = order[notes[positions[0]]]
        limit = ((len(positions)-1)*amount+99)//100
        for i in positions[1:1+limit]:
            j = 2*center-order[notes[i]]
            if 0 <= j < len(allowed):
                result[i] = allowed[j]
    return tuple(result)


def check(root, profile, exhaustive):
    p = Probe(root, profile)
    saved = p.load()
    e, b = p.e, p.b
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    buf, vt, track, stvt = 0x2001e000, 0x20008c00, 0x20008800, 0x20008e00
    sel, rnd, pairs, out = 0x20009000, 0x20009200, 0x20009400, 0x20009f00

    def parameter(cpu, st, key, ptr, _):
        assert key == b.SP_NOTE
        v = cpu.r8(st+4)
        if v == 255:
            return 0
        cpu.write(ptr, bytes([v, 0]))
        return 1

    def write(cpu, st, key, value, _):
        assert key == b.SP_NOTE and low <= value <= high
        assert st in cells and cells.index(st) not in locked
        assert cpu.r8(st+4) != 255
        cpu.w8(st+4, value)
        return 0

    def limits(cpu, st, key, lo, hi):
        cpu.write(lo, bytes(2))
        cpu.write(hi, bytes([high, 0]))
        return 0

    e.w32(buf, vt)
    e.w32(vt, e.fake_fn(lambda *_: track, 'row'))
    e.w32(stvt+b.STEP_VT_GET_PARAM, e.stub(p.sym['cfw_lfo_where'], parameter))
    e.w32(stvt+b.STEP_VT_SET_PARAM, e.fake_fn(write, 'set'))
    e.w32(stvt+b.STEP_VT_IS_ON, e.fake_fn(lambda *_: 1, 'is_on'))
    e.w32(stvt+b.STEP_VT_RANGE, e.fake_fn(limits, 'bounds'))
    e.w32(rnd+b.RND_SEL, sel)
    e.w32(sel+b.SEL_PVIEW, buf)
    e.w32(sel+b.SEL_PAIRS, pairs)
    e.stub(b.sym('fw_rnd_reroll'), lambda *_: 0)
    e.w8(b.sym('cfw_ram')+0x33, 1)
    e.w32(b.sym('fw_app_obj')+b.APP_PATMGR+b.PM_PROJECT, p.project)
    masks = [e.r16s(b.sym('fw_scale_masks')+2*i) & 4095 for i in range(b.SCALES)]
    shapes = [(masks.index(0xab5), 0), (masks.index(0xfff), 0), (masks.index(0xab5), 7)]
    if exhaustive:
        shapes = [(scale, key) for scale in range(len(masks)) for key in range(12)]
    for bank in (0, 1):
        low, high = (12, 127) if bank else (0, 119)
        t = 8*bank
        e.w8(sel+b.SEL_SYNTH_BANK, bank)
        e.w32(rnd+12, 3 if bank else 9)
        p.call('cfw_rnd_step', rnd, 19 if bank else 17)
        count = changed = 0
        for scale, key in shapes:
            e.w32(p.project+b.PROJ_SCALE, scale)
            e.w32(p.project+b.PROJ_ROOT, key)
            allowed = [v for v in range(low, high+1) if masks[scale] & (1 << ((v-key) % 12))]
            lines = [(60, 62, 67, 64), (None, 0, 61, 60, 61, 67, 59, None, 62, 64, high),
                     (60, 59, 53, 57), (None, 63, 61, 64, 59, 69, 72, None),
                     (high, low, high-1, low+2), (None, None), (64, 64, 64)]
            if exhaustive:
                lines = [(None, 0 if bank else None, 63, 60, 61, 67, 59, None, 62, 64, high, low)]
            for pitches in lines:
                locked = {2} if len(pitches) > 5 else set()
                cols = list(range(len(pitches)-1))+[63]
                first = buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE
                cells = [first+s*b.BUF_STEP_SIZE for s in cols]
                e.write(pairs, bytes(x for i in reversed(cols) for x in (t, i)))
                e.w32(pairs+b.PAIRS_COUNT, len(cols))
                for i, st in enumerate(cells):
                    e.w32(st, stvt)
                    e.w8(st+4, 255 if pitches[i] is None else pitches[i])
                    e.w32(st+b.STEP_MASK, (1 << 31) | ((pitches[i] is not None) << b.SP_NOTE) |
                          (1 << 28 if i in locked else 0))
                def row():
                    return bytes(e.mu.mem_read(first, 64*b.BUF_STEP_SIZE))
                source = row()
                for amount in ((1, 50, 99, 100) if not exhaustive else (100,)):
                    expected = reference(pitches, allowed, amount, locked)
                    target = tuple(255 if v is None else v for v in expected)
                    if bank and pitches == (60, 62, 67, 64) and masks[scale] == 0xab5 and not key and amount == 100:
                        assert expected == (60, 59, 53, 57)
                    for pass_no in (0, 1):
                        e.write(rnd+b.RND_AMOUNT, struct.pack('<f', amount/100))
                        e.w32(rnd+b.RND_SEED, 70*pass_no+amount)
                        if not pass_no:
                            for i, st in enumerate(cells):
                                v = e.r8(st+4)
                                e.w32(out, v)
                                assert p.call('cfw_rnd_live', rnd, st, b.SP_NOTE, out) == (v != 255)
                                assert e.r32(out) == target[i], (bank, scale, key, amount, i, v, target, e.r32(out))
                            assert row() == source
                        p.call('cfw_rnd_apply', rnd, buf)
                        assert not e.r32(rnd+b.RND_AMOUNT)
                        if not pass_no:
                            assert tuple(e.r8(st+4) for st in cells) == target
                            changed += row() != source
                        else:
                            assert row() == source
                    count += 1
        assert changed
        print('PASS', profile, bank, count, 'double saves', changed, 'edits', len(shapes), 'scale and root pairs')
    assert bytes(e.mu.mem_read(p.save, SIZE)) == saved


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--profile', choices=(PLUS, RT, K66))
    parser.add_argument('--all-scales', action='store_true')
    args = parser.parse_args()
    for profile in ([args.profile] if args.profile else [PLUS, RT, K66]):
        check(args.root, profile, args.all_scales)
