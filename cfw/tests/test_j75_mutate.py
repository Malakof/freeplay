#!/usr/bin/env python3
"""Verify the linked Pulse Tools menu, deterministic one-hit move and reset.

python3 cfw/tests/test_j75_mutate.py BUILD_ROOT
The fixture supplies synthetic Sample rows. It calls the ARM knob handler and
the real interrupt-side source lookup, with no board, card or audio output.
"""
from pathlib import Path
import sys

from test_j23_lfo import PLUS, RT, K66, SIZE
from test_j61_publication import Fixture, OLD
from test_j61_avoid import AVOID


def run(root, profile):
    f = Fixture(root, profile)
    p, e, d = f.p, f.e, f.probe
    assert f.modes[:9] == OLD + ('Mutate', 'Fill Mutate')

    def check(count, mask):
        assert f.rows() == f.original and f.read(d.save, SIZE) == f.saved
        assert e.r8(p) == 1 and e.r8(p+3) == count
        assert f.read(p+8, 8) == f.pins and f.read(f.j + AVOID, 16) == f.protection
        assert f.read(p+16+n, 64-n) == f.outside
        plan = f.read(p+16, n)
        assert plan == bytes(int(i in mask) for i in range(n)), (plan, mask)
        return plan

    for n in (15, 16):
        for protected in (False, True):
            f.select(5)
            f.prepare(n, protected, 5, 1)
            original = f.read(p+16, n)
            base = {i for i, v in enumerate(original) if v}
            assert len(base) == 5
            blocked = {0, 4, 8, n-1} if protected else set()
            free = set(range(n)) - blocked
            f.select(7)
            check(5, base)
            draws = [original]
            for _ in range(128):
                f.knob(11, 1)
                mask = {i for i, v in enumerate(f.read(p+16, n)) if v}
                assert len(mask) == 5 and len(mask ^ base) == 2 and (mask ^ base) <= free
                draws.append(check(5, mask))
            assert len(set(draws)) == 1 + len(free & base)*len(free - base)
            for draw in reversed(draws[:-1]):
                f.knob(11, -1)
                assert f.read(p+16, n) == draw
            check(5, base)
            f.knob(11, 1)
            f.select(8)
            assert f.read(p+16, n) == draws[1]
            for fill in (0, 1):
                e.w8(f.j+1464, fill)
                for i in range(n):
                    step = f.step(0, i)
                    actual = d.call('cfw_pulse_source', step)
                    wanted = f.step(0, 0) if draws[1][i] else (step if i else 0)
                    assert actual == (wanted if fill else step)
            e.w8(f.j+1464, 0)
            f.select(5)
            check(5, base)
            f.knob(14, -1)
            assert e.r8(p) == 0
            f.select(7)
            f.knob(11, 1)
            assert e.r8(p+81) == 0 and e.r8(p+4) == 0  # fresh draft establishes the base
            f.knob(14, -1)
            f.prepare(n, protected, 5, 0)
            assert e.r8(p+4) == 0
            f.knob(10, -64)
            f.knob(11, 1)
            check(int(protected), {0} if protected else set())
            f.knob(10, 64)
            f.knob(11, 1)
            check(len(free)+int(protected), free | ({0} if protected else set()))
            f.knob(14, -1)
    # When a hit moves onto a displaced written step, the chosen source
    # follows it. A naïve implementation could reuse the first template.
    for n in (16, 64):
        e.w32(f.step(0, n//2)+4, 1)
        e.w32(f.step(0, 6)+4, 1)
        f.select(7)
        f.prepare(n, False, 5, 0)
        base = f.read(p+16, n)
        assert base[n//2] == n//2+1 and not base[6]
        destinations = set()
        for _ in range(128):
            f.knob(11, 1)
            plan = f.read(p+16, n)
            lost, = [i for i in range(n) if base[i] and not plan[i]]
            added, = [i for i in range(n) if plan[i] and not base[i]]
            assert plan[added] == base[lost] and all(plan[i] == base[i] for i in range(n) if i not in (lost, added))
            destinations.add((lost, added))
        if n == 16:
            assert (8, 6) in destinations
        f.knob(14, -1)
        e.w32(f.step(0, n//2)+4, 0)
        e.w32(f.step(0, 6)+4, 0)
    print('PASS', profile, '128 seeds in both directions, 15/16, pins, Avoid, reset, Fill, extremes and 16/64 source carry')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply one build root')
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
