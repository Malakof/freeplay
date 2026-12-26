#!/usr/bin/env python3
"""J70. Host-only variation scheduling experiment. No firmware or project edits.

Run without arguments for exhaustive small fixtures. With one or more
vdev_j56_manual evidence.json paths, replay the recorded manual choices
in time order as a second check. A boundary is supplied by the caller.
"""

from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random
import sys


class Sequence:
    def __init__(self, source=0):
        self.current, self.turns, self.manual = source, 0, None

    def choose(self, target):
        self.manual = target

    def boundary(self, eligible, weights, ticket):
        if self.manual is not None:
            self.current, self.turns, self.manual = self.manual, 0, None
            return self.current
        self.turns += 1
        if self.turns < 4:
            return self.current
        self.turns = 0
        total = sum(w for w, ok in zip(weights, eligible, strict=True) if ok)
        if not total:
            return self.current
        hit = ticket(total)
        assert 0 <= hit < total
        for i, (w, valid) in enumerate(zip(weights, eligible, strict=True)):
            if valid:
                hit -= w
                if hit < 0:
                    self.current = i
                    return i
        raise AssertionError('unreachable')


def forbidden(_):
    raise AssertionError('unexpected random draw')


def exhaustive():
    tickets = choices = 0
    for valid in product((False, True), repeat=3):
        for weights in product(range(4), repeat=3):
            options = [i for i in range(3) if valid[i] for _ in range(weights[i])]
            for src in range(3):
                tally = Counter()
                for pos in range(max(1, len(options))):
                    plan = Sequence(src)
                    for _ in range(3):
                        assert plan.boundary(valid, weights, forbidden) == src
                    def draw(n):
                        assert n == len(options)
                        return pos
                    nxt = plan.boundary(valid, weights, draw if options else forbidden)
                    assert nxt == (options[pos] if options else src) and plan.turns == 0
                    tally[nxt] += 1
                    tickets += 1
                    for _ in range(3):
                        assert plan.boundary(valid, weights, forbidden) == nxt
                    plan.choose((src+1) % 3)
                    plan.choose(src)
                    assert plan.boundary(valid, weights, forbidden) == src and plan.turns == 0
                assert tally == Counter(options or [src])
                choices += 1
    print('PASS occupancy, weights, source', choices, 'ticket or fallback cases', tickets)
    samples = []
    for _ in range(2):
        rng = Random(6470)
        plan = Sequence()
        samples.append(bytes(plan.boundary((1, 1, 0), (3, 1, 100), rng.randrange) for _ in range(4096)))
    assert samples[0] == samples[1]
    counts = Counter(samples[0][3::4])
    assert set(counts) == {0, 1}
    print('Reproducible example, 1024 decisions', counts, sha256(samples[0]).hexdigest())


def manual(path):
    data = json.loads(path.read_text())
    # Record the stock counterexample separately. A tap on the currently
    # playing V1 did not cancel pending V2 in this sequence.
    assert data['suite'] == sha256(Path(__file__).with_name('vdev_j56_manual.py').read_bytes()).hexdigest()
    result = json.loads(path.with_name('result.json').read_text())
    assert result['rc'] == 0 and result['sha256'] == data['image']
    trace = json.loads(path.with_name('variation.json').read_text())
    presses = [frame for frame in data['changes'] if frame['action'].endswith(' press')]
    assert all(f['index'] == f['steps'] == [0, 0] for f in presses)
    assert data['changes'][-2]['index'] == data['changes'][-2]['steps'] == [1, 1]
    assert data['changes'][-1]['index'] == data['changes'][-1]['steps'] == [1, 1]
    assert 2*data['pairs'] == len(trace['midi'])
    for row, n in enumerate((15, 16)):
        ch = [e for e in trace['midi'] if e[1] == row and e[3]]
        assert n < len(ch) < n*2
        for i, (_, _, pitch, velocity) in enumerate(ch):
            assert (pitch, velocity) == ((60 if i < n else 67)+row, 80+i % n)
        last = [p for p in presses if p['action'].startswith(str(row+1)+'/')][-1]
        assert last['action'].endswith('/V1 press') and last['block'] < ch[n][0]
        print('Actual', data['profile'], n, 'V1 pressed', last['block'], 'V2 played', ch[n][0])
    plans = [Sequence(), Sequence()]
    count = 0
    for entry in data['changes']:
        if not entry['action'].endswith(' press'):
            continue
        row, target = entry['action'].split()[0].split('/V')
        plan = plans[int(row)-1]
        plan.turns = 3
        plan.choose(int(target)-1)
        assert plan.boundary((1, 1, 0), (3, 1, 100), forbidden) == int(target)-1
        assert plan.turns == 0
        count += 1
    assert count == 7 and all(p.current == 0 for p in plans)
    print('Offline priority on recorded presses', data['profile'], count, sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    print('Suite', sha256(Path(__file__).read_bytes()).hexdigest())
    exhaustive()
    for item in sys.argv[1:]:
        manual(Path(item))
