#!/usr/bin/env python3
"""Compare the Randomize callback and Save on locked and sparse MIDI steps.

Uses actual step methods and the panel on a matching private boot snapshot.
Pass --before on C13 to reproduce changes to a missing field in preview.
This checks the parameter callback with an injected input, not playback.
"""
import sys

import boards
from unicorn.arm_const import UC_ARM_REG_SP
from vdev_jam import main, device, midi
from vdev_midifx import BTN_BOT


def run(ppf, work):
    before = '--before' in sys.argv
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    rnd = d.ctrl+0x160
    midi(d)
    cells = [d.step(8, col) for col in range(4)]
    for i, st in enumerate(cells):
        v.call_fn(d.vfn(st, 8), st, 1)
        for key, value in [(6, 60+i), (9, 0), (10, 0), (0, 83), (1, 120)]:
            if key != i-1:
                v.call_fn(d.vfn(st, 16), st, key, value)
    s.pad(0, 19, hold_ms=35, after_ms=85)

    def values():
        return tuple(tuple(d.param(8, i, field) for field in (0, 1, 6, 9, 10)) for i in range(4))

    def preview(key, fallback):
        # The fifth argument to the stock Randomize method is a stack word.
        v.w32((v.mu.reg_read(UC_ARM_REG_SP)-0x80) & ~7, 0)
        return tuple(v.call_fn(v.r32(v.r32(rnd)), rnd, st, key, fallback) for st in cells)

    original = values()
    print('MIDI steps', original)
    assert original[1][0] is None and original[2][1] is None
    s.touch(9)
    s.run_ms(150)
    for name, pos, key, default in [('Accent', 5, 0, 83), ('Note Length', 19, 1, 120)]:
        s.tap(BTN_BOT, after_ms=115)
        s.knob(9, -40, after_ms=120)
        s.knob(9, 3+pos, after_ms=180)
        print(name, d.texts()[-10:])
        assert any(name in text for text in d.texts())
        s.tap(0, after_ms=120)
        s.knob(9, 100, after_ms=190)
        start = values()
        for seed in range(32):
            v.w32(rnd+b.RND_SEED, seed)
            heard = preview(key, default)
            if heard[0] != default and (not before or heard[key+1] != default):
                break
        assert heard[0] != default and (heard[key+1] != default) == before, heard
        assert values() == start
        s.tap(4, hold_ms=35, after_ms=190)
        saved = values()
        print(name, 'seed', seed, 'callback', heard, 'saved', saved)
        assert not v.r32(rnd+b.RND_AMOUNT)
        for i, row in enumerate(saved):
            other = tuple(x for j, x in enumerate(start[i]) if j != key)
            assert tuple(x for j, x in enumerate(row) if j != key) == other
            assert row[key] == (None if i == key+1 else heard[i])
    assert v.r32(d.sel+b.SEL_TRACKS) == 1 << 8
    print('PASS Accent and Note Length, sparse MIDI steps,', 'before' if before else 'candidate')
    return not v.stopped


if __name__ == '__main__':
    main(run)
