#!/usr/bin/env python3
"""Measure actual Vary draws, not a second implementation of the algorithm."""
from collections import Counter
import struct
from vdev_jam import device, link_symbol, main


def run(ppf, work):
    d = device(ppf, work)
    v = d.vp
    rnd = d.ctrl + 0x160
    sel = v.r32(rnd + 4)
    pairs = v.r32(sel + 4)
    state = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    tick = link_symbol(ppf, 'cfw_thin_tick')
    v.call_fn(link_symbol(ppf, 'cfw_rnd_step'), rnd, 60)
    steps = [d.step(0, i) for i in range(16)]

    def trials(notes, amount):
        v.w32(rnd + 0x30, 0)
        v.call_fn(tick, state, rnd)
        for i, n in enumerate(notes):
            st = steps[i]
            v.call_fn(d.vfn(st, 8), st, 1)
            v.call_fn(d.vfn(st, 16), st, 6, n)
        v.mu.mem_write(pairs, bytes(b for i in range(len(notes)) for b in (0, i)))
        v.w32(pairs + 0x800, len(notes))
        v.mu.mem_write(rnd + 0x30, struct.pack('<f', amount))
        histogram = Counter()
        identical = 0
        for i in range(1024):
            seed = (i * 2654435761 + 31337) & 0xffffffff
            v.w32(rnd + 0x10, seed)
            v.call_fn(tick, state, rnd)
            # thin_state and thin_plan, slice.h
            bank = v.r32(state + 4)
            assert bank <= 1
            base = state + 8 + bank * (16 + 1024)
            assert v.r32(base + 4) == seed
            values = v.mu.mem_read(base + 16, 16)
            assert sum(bool(a) for a in values) == round(len(notes) * amount)
            if all(not x or x - 128 == notes[j] for j, x in enumerate(values)):
                identical += 1
            histogram.update((j, a - 128) for j, a in enumerate(values) if a)
        if len(notes) == 2:
            print('two pitches, fraction unchanged', amount, identical, '/ 1024')
            if amount == 1:
                assert 185 <= identical <= 330
            else:
                assert identical == 1024
        return histogram

    result = trials([48, 48, 55, 60] * 4, 1)
    out = Counter()
    for (_, n), count in result.items():
        out[n] += count
    print('1024 seeds, weighted 50/25/25', out)
    assert set(out) == {48, 55, 60}
    for key, share in [(48, .50), (55, .25), (60, .25)]:
        assert abs(out[key] / sum(out.values()) - share) < .02
    result = trials([48, 52, 55, 60], .25)
    print('1024 seeds, one site, four pitches', sorted(result.items()))
    # With one proposal, the first step must sometimes use another pitch.
    for j in range(4):
        for note in (48, 52, 55, 60):
            assert 25 <= result[j, note] <= 110, (j, note, result[j, note])
    trials([48, 55], 1)
    trials([48, 55], .12)
    print('PASS proposed position does not dictate pitch')
    return not v.stopped


if __name__ == '__main__':
    main(run)
