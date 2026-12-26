#!/usr/bin/env python3
"""Check all nine linked Groove XY positions against the J63 study and test
every Pulse Tools mode transition with both manual Fill states.

python3 cfw/tests/test_j63_xy.py BUILD_ROOT
"""
from pathlib import Path
import sys

from test_j23_lfo import PLUS, RT, K66, SIZE
from test_j61_publication import Fixture, OLD, publication, cost
from test_j61_avoid import AVOID
from test_j63_j75_masks import CORNERS, blend

PATH = [(x, y) for y in range(3) for x in (range(3) if y != 1 else (2, 1, 0))]


def expected(n, index, slots, count, rotation):
    x, y = PATH[index]
    if n <= 16:
        order = blend(x, y, slots)
    else:
        def score(i):
            a, b, c, d = (values[i % 16] for values in CORNERS)
            return (a*(2-x) + b*x)*(2-y) + (c*(2-x) + d*x)*y
        order = sorted(slots, key=lambda i: -score(i))
    return {slots[(slots.index(i)+rotation) % len(slots)] for i in order[:count]}


def run(root, profile):
    f = Fixture(root, profile)
    p, e, d = f.p, f.e, f.probe
    assert f.modes == OLD + ('Mutate', 'Fill Mutate', 'Groove XY', 'Fill XY')
    seen = 0
    for n in (*range(1, 18), 64):
        for protected, rotation in [(False, 0)] + ([(True, 1)] if n >= 15 else []):
            pins = {0} if protected else set()
            blocked = pins | {4, 8, n-1} if protected else set()
            slots = sorted(set(range(n)) - blocked)
            f.select(5)
            f.prepare(n, protected, min(5, n), rotation)
            f.select(9)
            assert e.r8(p+82) == 4
            if n == 16 and not protected:
                assert {i+1 for i, v in enumerate(f.read(p+16, 16)) if v} == {1, 7, 9, 11, 16}
            f.knob(11, -64)
            for index in range(9):
                if index:
                    f.knob(11, 1)
                f.knob(10, -64)
                last = pins
                for k in range(len(slots)+1):
                    if k:
                        f.knob(10, 1)
                    mask = pins | expected(n, index, slots, k, rotation)
                    assert mask >= last and len(mask) == k+len(pins)
                    last = mask
                    assert f.read(p+16, n) == bytes(int(i in mask) for i in range(n)), (profile, n, index, k)
                    assert f.read(p+16+n, 64-n) == f.outside
                    assert f.read(p+8, 8) == f.pins and f.read(f.j + AVOID, 16) == f.protection
                    assert e.r8(p+3) == len(mask) and e.r8(p+4) == rotation
                    seen += 1
            f.knob(11, 64)
            assert e.r8(p+82) == 8
            f.knob(14, -1)
            assert f.rows() == f.original and f.read(d.save, SIZE) == f.saved
    # Cover all other lengths with a single five-hit pattern at every
    # position. The full density sweep runs above at both boundary lengths.
    for n in range(18, 64):
        f.select(9)
        f.prepare(n, False, 5, 0)
        f.knob(11, -64)
        for index in range(9):
            if index:
                f.knob(11, 1)
            mask = expected(n, index, list(range(n)), 5, 0)
            assert f.read(p+16, n) == bytes(int(i in mask) for i in range(n))
            seen += 1
        f.knob(14, -1)

    f.select(9)
    f.knob(11, 1)
    assert e.r8(p+82) == 4  # fresh rotation begins at centre
    f.knob(14, -1)
    f.prepare(16, False, 5, 0)
    centre = f.read(p+16, 16)
    f.select(7)
    f.knob(11, 7)
    mutation = f.read(p+16, 16)
    assert mutation != centre
    f.select(9)
    assert f.read(p+16, 16) == centre
    f.knob(11, 1)
    moved = f.read(p+16, 16)
    assert moved not in (centre, mutation)
    f.select(8)
    assert f.read(p+16, 16) == mutation
    f.select(10)
    assert f.read(p+16, 16) == moved
    f.knob(14, -1)
    f.select(9)
    f.prepare(64, True, 50, 0)
    print('PASS', profile, seen, 'plans, density, lengths, protected rotation,',
          '64-step knob instructions / peak stack / lock', cost(f, lambda: f.knob(11, 1)), flush=True)
    publication(Fixture(root, profile), False)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply one build root')
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
