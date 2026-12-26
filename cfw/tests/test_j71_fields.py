"""J71. Check Randomize against independent step fields on linked ARM builds.

python3 cfw/tests/test_j71_fields.py BUILD_ROOT [--before]
Use --before on C13 to reproduce absent Volume and Note Length previews.
The seven pitch types are covered separately by test_j80_presence --all-notes.
The synthetic setters record writes. They do not model the audio driver.
"""
import argparse
import hashlib
from pathlib import Path
import struct

from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def check(root, profile, before, seeds):
    folder = root / (PLUS if profile == PLUS else K66)
    image, = folder.glob('*.ppf')
    print(profile, image.name, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    saved = p.load()
    e, b = p.e, p.b
    buf = 0x2001e000
    track, vt, stvt = 0x20008800, 0x20008c00, 0x20008e00
    sel, rnd, pairs, out = 0x20009000, 0x20009200, 0x20009400, 0x20009f00
    note, vol, length, micro = b.SP_NOTE, b.SP_VOLUME, b.SP_PAN, b.SP_MICROMOVE
    repeat, chance, action = b.SP_REPEAT_TYPE, b.SP_CHANCE, b.SP_ACTION

    def signed(cpu, addr, value):
        cpu.write(addr, struct.pack('<h', value))

    def parameter(cpu, st, key, ptr, _):
        if key not in fields[st]:
            return 0
        signed(cpu, ptr, fields[st][key])
        return 1

    def write(cpu, st, key, value, _):
        assert st in cells[:2] and key in targets, (name, st, key)
        value = (value + 32768) % 65536 - 32768
        assert bounds[key][0] <= value <= bounds[key][1]
        fields[st][key] = value
        writes.add((st, key))
        return 0

    def limits(cpu, st, key, lo, hi):
        signed(cpu, lo, bounds[key][0])
        signed(cpu, hi, bounds[key][1])
        return 0

    e.w32(buf, vt)
    e.w32(vt, e.fake_fn(lambda *_: track, 'row'))
    e.w32(stvt+b.STEP_VT_GET_PARAM, e.stub(p.sym['cfw_lfo_where'], parameter))
    e.w32(stvt+b.STEP_VT_SET_PARAM, e.fake_fn(write, 'set'))
    e.w32(stvt+b.STEP_VT_IS_ON, e.fake_fn(lambda cpu, st, *_: int(st != cells[2]), 'on'))
    e.w32(stvt+b.STEP_VT_RANGE, e.fake_fn(limits, 'bounds'))
    e.w32(rnd+b.RND_SEL, sel)
    e.w32(sel+b.SEL_PVIEW, buf)
    e.w32(sel+b.SEL_PAIRS, pairs)
    e.stub(b.sym('fw_rnd_reroll'), lambda *_: 0)
    for bank in (0, 1):
        t = 8*bank
        e.w8(sel+b.SEL_SYNTH_BANK, bank)
        e.w32(rnd+12, 3 if bank else 9)
        e.write(pairs, bytes(x for i in range(3) for x in (t, i)))
        e.w32(pairs+b.PAIRS_COUNT, 3)
        first = buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE
        cells = [first+i*b.BUF_STEP_SIZE for i in range(4)]
        bounds = {note: (0, 127), vol: (0, 127 if bank else 8000), length: (0, 960),
                  micro: (-11, 11), repeat: (0, 4), chance: (0, 12), action: (0, 6),
                  b.SP_START: (0, b.SP_POS_MAX), b.SP_END: (0, b.SP_POS_MAX)}
        original = {note: 64, vol: 84 if bank else 6400, length: 60, micro: -2,
                    repeat: 2, chance: 4, action: 3, b.SP_START: 100, b.SP_END: 24000}
        modes = [(4, 'Humanize', (micro, vol)), (5, 'Accent', (vol,)),
                 (6, 'Ratchet', (repeat,)), (7, 'Chance', (chance,)), (8, 'Action', (action,))]
        if bank:
            modes += [(12, 'Loop Gate', (length,)), (13, 'Loop Velocity', (vol,)),
                      (14, 'Beat Accent', (vol,)), (15, 'Loose Timing', (micro,)),
                      (20, 'Note Length', (length,))]
        else:
            modes += [(12, 'Beat Accent', (vol,)), (13, 'Loose Timing', (micro,)),
                      (19, 'Start Scatter', (b.SP_START, b.SP_END))]
        current = 0
        for pos, name, targets in modes:
            p.call('cfw_rnd_step', rnd, pos-current)
            current = pos
            changed, missing, refused, saves = set(), 0, 0, 0
            for seed in range(seeds):
                for amount in (0, 0x3f000000, 0x3f800000):
                    e.w32(rnd+b.RND_AMOUNT, amount)
                    e.w32(rnd+b.RND_SEED, seed)
                    fields = {st: original.copy() for st in cells}
                    silent = bank and seed % 2
                    if silent:
                        fields[cells[0]][note] = 0
                    for key in targets:
                        del fields[cells[1]][key]
                    for st in cells:
                        e.w32(st, stvt)
                        e.w32(st+b.STEP_MASK, ((st != cells[2]) << 31) | sum(1 << k for k in fields[st]))
                    snapshot = bytes(e.mu.mem_read(first, 4*b.BUF_STEP_SIZE))
                    expect = {st: row.copy() for st, row in fields.items()}
                    writes = set()
                    assert bool(p.call('cfw_rnd_own', rnd)) == bool(amount)
                    if amount:
                        for i, st in enumerate(cells):
                            for key in bounds:
                                skipped = i == 1 and key in targets and key in (vol, length)
                                active = i < 2 and key in targets and (before or not skipped)
                                value = fields[st].get(key, original[key] if skipped else 0)
                                e.w32(out, value & 0xffffffff)
                                for ptr in (0, out):
                                    answer = p.call('cfw_rnd_live', rnd, st, key, ptr)
                                    assert answer == active, (name, i, key, answer, active)
                                result, = struct.unpack('<i', bytes(e.mu.mem_read(out, 4)))
                                if not active:
                                    assert value == result
                                if skipped:
                                    missing += int(value != result)
                                    refused += int(not active)
                                elif active and result != value:
                                    expect[st][key] = result
                    if silent and name in ('Loop Gate', 'Loop Velocity', 'Beat Accent', 'Loose Timing', 'Note Length'):
                        assert expect[cells[0]] == fields[cells[0]]
                    assert not writes
                    p.call('cfw_rnd_apply', rnd, buf)
                    assert not e.r32(rnd+b.RND_AMOUNT)
                    assert fields == expect, (name, bank, seed, amount, fields, expect)
                    assert not writes or amount
                    assert bytes(e.mu.mem_read(first, len(snapshot))) == snapshot
                    changed.update(key for st, key in writes)
                    saves += 1
            assert changed == set(targets), (name, changed, targets)
            if set(targets) & {vol, length}:
                assert (missing > 0 and not refused) if before else (not missing and refused == 2*seeds)
            print('PASS', profile, bank, name, saves, 'saves', sorted(changed), 'phantoms', missing, 'refusals', refused)
    assert bytes(e.mu.mem_read(p.save, SIZE)) == saved


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--before', action='store_true')
    parser.add_argument('--seeds', type=int, default=8)
    parser.add_argument('--profile', choices=(PLUS, RT, K66))
    args = parser.parse_args()
    for profile in ([args.profile] if args.profile else [PLUS, RT, K66]):
        check(args.root, profile, args.before, args.seeds)
