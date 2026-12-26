#!/usr/bin/env python3
"""J63 / J75. Compare host experiments with real ARM Pulses and Stack.

python3 cfw/tests/test_j63_j75_masks.py BUILD_ROOT
The fixture supplies occupied steps and, where requested, an Avoid snapshot.
Only the existing distributor runs on the target. No panel or audio here.
"""

from hashlib import sha256
from pathlib import Path
from random import Random
import sys

from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j62_stack import priority


# Four independent study fixtures, in grid order. The 15-step case omits
# the last slot. Values are relative strengths, with earlier slots winning ties.
CORNERS = (
    (96, 12, 35, 18, 83, 24, 29, 5, 92, 14, 53, 9, 80, 31, 45, 28),
    (18, 37, 91, 13, 36, 15, 88, 39, 27, 38, 84, 34, 11, 12, 95, 14),
    (88, 27, 15, 71, 19, 34, 82, 16, 43, 61, 35, 29, 78, 20, 33, 74),
    (44, 71, 8, 79, 10, 85, 15, 47, 42, 75, 35, 87, 11, 64, 21, 95),
)


def rank(weights, slots):
    return tuple(sorted(slots, key=lambda i: (-weights[i], i)))


def blend(x, y, slots):
    # Integer coordinates 0, 1, 2 put the centre halfway along both axes.
    coeff = ((2-x)*(2-y), x*(2-y), (2-x)*y, x*y)
    weights = [sum(k*value for k, value in zip(coeff, row)) for row in zip(*CORNERS)]
    return rank(weights, slots)


def mutate(frozen, free, seed):
    if seed is None:
        return frozen
    mask, density, rotation = frozen
    on, off = sorted(mask & free), sorted(free - mask)
    if not on or not off:
        return frozen
    rng = Random(seed)
    return (mask - {rng.choice(on)}) | {rng.choice(off)}, density, rotation


def run(root, profile):
    image = root / (PLUS if profile == PLUS else K66) / ('PlayPlus_FreePlay.ppf' if profile == PLUS
                                                         else 'PolyendPlay_FreePlay.ppf')
    print(profile, sha256(image.read_bytes()).hexdigest())
    d = Probe(root, profile)
    saved = d.load()
    e, b = d.e, d.b
    jam = d.call('cfw_jam_state')
    assert jam
    plan = jam+1492
    buf = 0x2001c000
    start = buf+b.BUF_STEP0
    e.w32(jam, buf)
    e.stub(d.sym['cfw_toast'], lambda *_: 0)
    vt = e.fake_vtable({b.STEP_VT_IS_ON: (lambda cpu, step, *_: cpu.r32(step+4), 'is_on')})

    def read(address, n):
        return bytes(e.mu.mem_read(address, n))

    def apply(knob, delta):
        d.call('distribute', jam, knob, delta & 0xffffffff)
        assert e.r8(plan) == 1
        return read(plan+16, length)

    digest = sha256()
    results = []
    for length in (15, 16):
        for protected in (False, True):
            hit = {0} if protected else set()
            gap = {length-1} if protected else set()
            avoid = {4, 8} if protected else set()
            free = set(range(length)) - hit - gap - avoid
            slots = sorted(free)
            size = len(slots)
            for i in range(64):
                st = start + i*b.BUF_STEP_SIZE
                e.w32(st, vt)
                e.w32(st+4, int(i in (0, 2)))
            original = read(start, 64*b.BUF_STEP_SIZE)
            # A prevalidated Avoid source on Sample 2, entirely outside the
            # distributor. Source checks are covered by test_j61_avoid.py.
            e.w32(jam+4004, 2 if protected else 0)
            e.write(jam+4008, sum(1 << i for i in avoid).to_bytes(8, 'little'))
            e.w8(jam+4016, 2 if protected else 0)
            reference = read(jam+4004, 16)
            masks = set()
            draft = None
            checks = 0
            for style in (1, 5):
                e.w32(jam+1488, style)
                for rot in range(size):
                    e.write(plan, bytes([0, 0, length, len(hit), 0, 0, 0, 0]))
                    e.write(plan+8, sum(1 << i for i in hit | gap).to_bytes(8, 'little'))
                    apply(10, -64)
                    if rot:
                        apply(11, rot)
                    for count in range(size+1):
                        raw = apply(10, int(count != 0))
                        assert all(x in (0, 1, 3) for x in raw)
                        mask = frozenset(i for i, value in enumerate(raw) if value)
                        active = (priority(size)[:count] if style == 5 else
                                  [i for i in range(size) if i*count % size < count])
                        assert mask == hit | {slots[(i+rot) % size] for i in active}
                        assert e.r8(plan+3) == count+len(hit) and e.r8(plan+4) == rot
                        assert read(jam+4004, 16) == reference
                        assert read(start, len(original)) == original
                        assert read(d.save, SIZE) == saved
                        masks.add(mask)
                        digest.update(raw)
                        checks += 1
                        if style == 5 and rot == 1 and count == 5-len(hit):
                            draft = mask, e.r8(plan+3), e.r8(plan+4)

            # J63 runs entirely on the host. Compare original weights with
            # the incorrect method of interpolating rank positions.
            for x, y, corner in ((0, 0, 0), (2, 0, 1), (0, 2, 2), (2, 2, 3)):
                assert blend(x, y, slots) == rank(CORNERS[corner], slots)
            centre = blend(1, 1, slots)
            assert centre == rank([sum(row) for row in zip(*CORNERS)], slots)
            wrong = sorted(slots, key=lambda i: sum(rank(w, slots).index(i) for w in CORNERS))
            assert centre != tuple(wrong)
            all_counts = [frozenset(hit | set(centre[:i])) for i in range(size+1)]
            assert all(a < b0 for a, b0 in zip(all_counts, all_counts[1:]))
            assert any(row not in masks for row in all_counts)
            # Two independent density choices at the same host coordinates.
            # C05 itself has only one active preview row.
            left, right = 3, 5
            old = all_counts[left], all_counts[right]
            new = all_counts[left+1], all_counts[right]
            assert new[0] > old[0] and new[1] == old[1]
            # J75 changes one free hit and one free rest, always from the
            # original draft. A protected hit and a protected rest stay put.
            assert draft is not None
            entered = {}
            for seed in range(128):
                changed, count, rot = mutate(draft, free, seed)
                assert len(changed ^ draft[0]) == 2 and hit <= changed and not (changed & (gap | avoid))
                assert len(changed) == count == 5 and rot == 1
                entered[seed] = changed
                assert mutate(draft, free, None) == draft
            assert all(mutate(draft, free, seed)[0] == entered[seed] for seed in reversed(range(128)))
            distinct = set(entered.values())
            witness = next(entered[i] for i in range(128) if entered[i] not in masks)
            print('One-based positions', length, 'protected', protected, 'draft',
                  sorted(i+1 for i in draft[0]), 'mutation', sorted(i+1 for i in witness),
                  'centre', sorted(i+1 for i in all_counts[5-len(hit)]))
            assert distinct - masks
            results.append((length, protected, checks, len(masks), sum(row not in masks for row in all_counts),
                            len(distinct), len(distinct-masks)))
    print('PASS', profile, 'length/protected/states/ARM masks/new centre/new trial masks/new beyond ARM', results)
    print('ARM maps', digest.hexdigest())
    return results, digest.digest()


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print('Suite', sha256(Path(__file__).read_bytes()).hexdigest())
    results = [run(Path(sys.argv[1]), target) for target in (PLUS, RT, K66)]
    assert results[0] == results[1] == results[2]
    print('PASS identical ARM maps and comparisons on three profiles')
