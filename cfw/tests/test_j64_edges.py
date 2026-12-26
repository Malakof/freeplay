#!/usr/bin/env python3
"""J64. Compare linked Vary plans with a host-only transition experiment.

python3 cfw/tests/test_j64_edges.py BUILD_ROOT [DRAWS]
This calls the ARM plan builder with synthetic tracks. The alternative
is a study of maximum fidelity, with no panel, firmware or listening claim.
"""

from hashlib import sha256
from itertools import groupby
from pathlib import Path
from random import Random
import sys

from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def paths(notes):
    """Count complete paths to the fixed end, using observed internal edges."""
    following = {pitch: set() for pitch in notes}
    for x, y in zip(notes, notes[1:]):
        following[x].add(y)
    counts = [{x: int(x == notes[-1]) for x in following}]
    for _ in notes[1:]:
        counts.append({x: sum(counts[-1][y] for y in following[x]) for x in following})
    total = counts[-1][notes[0]]
    assert total >= 1  # At least the original line can reach its ending.

    def draw(seed):
        ticket = Random(seed).randrange(total)
        out = [notes[0]]
        for layer in reversed(counts[:-1]):
            for pitch in sorted(following[out[-1]]):
                if ticket < layer[pitch]:
                    out.append(pitch)
                    break
                ticket -= layer[pitch]
            else:
                raise AssertionError('no path to ending')
        assert len(out) == len(notes) and out[-1] == notes[-1]
        return tuple(out)
    return total, draw


def summarize(source, draws):
    allowed = set(zip(source, source[1:]))
    novel = broken = repeats = unchanged = longest = 0
    cyclic = allowed | {(source[-1], source[0])}
    unique = set()
    for row in draws:
        assert len(row) == len(source) and set(row) <= set(source)
        unique.add(row)
        unchanged += row == source
        novel += sum((x, y) not in cyclic for x, y in zip(row, row[1:]+row[:1]))
        # The wrap must stay the original last-to-first pair.
        broken += sum((x, y) not in allowed for x, y in zip(row, row[1:]))
        broken += (row[-1], row[0]) != (source[-1], source[0])
        repeats += sum(x == y for x, y in zip(row, row[1:]+row[:1]))
        longest = max(longest, max(len(list(g)) for _, g in groupby(row)))
    return dict(lines=len(unique), unchanged=unchanged, novel=novel, broken=broken, repeats=repeats, longest=longest)


def run(root, profile, seeds, cases):
    image = root / (PLUS if profile == PLUS else K66) / ('PlayPlus_FreePlay.ppf' if profile == PLUS
                                                         else 'PolyendPlay_FreePlay.ppf')
    print(profile, image.name, sha256(image.read_bytes()).hexdigest())
    d = Probe(root, profile)
    saved = d.load()
    e, b = d.e, d.b
    buf = 0x2001e000
    track, vt, trvt, stvt = 0x20008800, 0x20008c00, 0x20008d00, 0x20008e00
    sel, rnd, pairs, plan = 0x20009000, 0x20009200, 0x20009400, 0x2000a000
    def read(st, length):
        return bytes(e.mu.mem_read(st, length))

    def parameter(cpu, st, key, out, _):
        assert key in (b.SP_NOTE, b.SP_CHORD)
        cpu.write(out, bytes([cpu.r8(st+4) if key == b.SP_NOTE else 0, 0]))
        return 1

    # As in test_j61_avoid, the object checks require a method in a real
    # code range. Only the fixture's vtables use these two spare addresses.
    e.w32(buf, vt)
    e.w32(vt, e.fake_fn(lambda *_: track, 'row'))
    e.w32(track, trvt)
    e.w32(trvt+b.TRACK_VT_LEN, e.fake_fn(lambda *_: e.r32(track+4), 'length'))
    e.w32(trvt+b.TRACK_VT_SPEED_NUM, e.stub(d.sym['cfw_jam_cc'], lambda *_: 1))
    e.w32(stvt+b.STEP_VT_GET_PARAM, e.stub(d.sym['cfw_lfo_where'], parameter))
    e.w32(stvt+b.STEP_VT_IS_ON, e.fake_fn(lambda *_: 1, 'is_on'))
    e.w32(rnd+b.RND_SEL, sel)
    e.w32(sel+b.SEL_PVIEW, buf)
    e.w32(sel+b.SEL_PAIRS, pairs)
    e.w32(rnd+b.RND_AMOUNT, 0x3f800000)
    e.stub(b.sym('fw_rnd_reroll'), lambda *_: 0)
    hashes = {}
    for bank in (0, 1):
        t = 8*bank
        e.w8(sel+b.SEL_SYNTH_BANK, bank)
        e.w32(rnd+12, 3 if bank else 9)
        d.call('cfw_rnd_step', rnd, 60)
        first = buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE
        for label, notes in cases.items():
            n = len(notes)
            e.w32(track+4, n)
            e.write(pairs, bytes(x for i in range(n) for x in (t, i)))
            e.w32(pairs+b.PAIRS_COUNT, n)
            for i, pitch in enumerate(notes):
                st = first+i*b.BUF_STEP_SIZE
                e.w32(st, stvt)
                e.w8(st+4, pitch)
                e.w32(st+b.STEP_MASK, (1 << 31) | (1 << b.SP_NOTE))
            source = read(first, n*b.BUF_STEP_SIZE)
            draws = []
            for seed in seeds:
                d.call('prepare', plan, rnd, 100, seed)
                assert e.r32(plan+4) == seed and e.r32(plan+12) > 11
                assert read(plan+80, n) == bytes(p+128 for p in notes)
                assert read(plan+144, 2) == bytes([t+1, n])
                assert e.r8(plan+154) == (len(set(notes)) > 1)
                row = tuple(p-128 for p in read(plan+16, n))
                draws.append(row)
            assert read(first, len(source)) == source
            assert read(d.save, SIZE) == saved
            hashes[bank, label] = sha256(b''.join(bytes(r) for r in draws)).hexdigest()
            if label == 'branch16':
                print('Vary example, bank', bank, 'seed', seeds[0], draws[0])
            stats = summarize(notes, draws)
            if n == 1:
                assert stats['unchanged'] == len(seeds)
            if n >= 2 and len(seeds) >= 64:
                assert stats['broken'] > 0
            print('ARM', profile, bank, label, stats, hashes[bank, label], flush=True)
    return hashes


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    draws = int(sys.argv[2]) if len(sys.argv) == 3 else 1024
    assert 1 <= draws <= 4096
    seeds = tuple((i*2654435761+31337) & 0xffffffff for i in range(draws))
    cases = {'one': (48,), 'two': (48, 55), 'linear15': tuple(range(48, 63)),
             'branch16': (48, 48, 55, 60)*4, 'branch64': (48, 48, 55, 60)*16}
    print('Suite', sha256(Path(__file__).read_bytes()).hexdigest())
    print('Draws per row', draws)
    for name, notes in cases.items():
        total, model = paths(notes)
        if name == 'branch16':
            assert total == 88
            print('Computer example, seed', seeds[0], model(seeds[0]))
        stats = summarize(notes, [model(seed) for seed in seeds])
        assert stats['broken'] == stats['novel'] == 0
        if total == 1:
            assert stats['unchanged'] == draws
        elif draws >= 64:
            assert stats['lines'] > 1
        print('HOST', name, 'paths', total, stats)
    result = [run(Path(sys.argv[1]), target, seeds, cases) for target in (PLUS, RT, K66)]
    assert result[0] == result[1] == result[2]
    print('PASS identical ARM plans on all profiles')
