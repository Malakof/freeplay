#!/usr/bin/env python3
"""Slice Shuffle against the linked ARM images, with no boot or SD.

python3 cfw/tests/test_j25_shuffle.py cfw/build/post19/j25
Uses the Slicer test's stock step vtables, simulated controller and Undo recorder.
"""
import argparse
from collections import Counter
from pathlib import Path
import struct
import traceback

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2

from test_j32_cuts import CUT, K66, MAX, PLUS, RT, Slicer

# Uneven boundaries make it impossible to pass by regenerating equal slices.
POINTS = (0, 3200, 11500, 23100, MAX)
SPARSE = {0: 1, 4: 2, 15: 1, 31: 3, 32: 4, 44: 4, 63: 2}


class Shuffle(Slicer):
    def __init__(self, root, profile):
        super().__init__(root, profile)
        b, e = self.b, self.e
        # A second valid pool entry with its own PCM. Its first slice shares
        # exactly the same edges as the first slice on the selected sample.
        second = self.entries + b.POOL_ENTRY_SIZE
        e.write(second, e.mu.mem_read(self.entries, b.POOL_ENTRY_SIZE))
        chan = e.alloc(4)
        e.w32(chan, e.alloc(256))
        e.w32(second + b.ENT_CH_BEGIN, chan)
        e.w32(second + b.ENT_CH_END, chan + 4)
        # Observe the actual tile array, without stubbing the plan or view.
        fnv = self.cfw['ui_fnv'] & ~1
        e.mu.hook_add(UC_HOOK_CODE, self.observe_tiles, begin=fnv, end=fnv)
        e.stub(self.fw['fw_step_toggle'], self.toggle)
        self.tiles = []
        self.levels = []
        # Warm reader bound to the fixture. Verify only the pad-to-slice
        # assignment and frame limits, not the PCM, gain or transport.
        self.reader = e.alloc(512)
        pitch = self.reader + b.INST_PITCH - b.INST_READER
        e.w32(pitch + 12, self.reader)
        e.write(pitch + 16, struct.pack('<f', 44100))
        e.w32(self.reader + b.RD_START - 8, 1)
        e.w32(self.reader + b.RD_START - 4, 128)
        e.write(self.reader + b.RD_STEP, struct.pack('<f', 1))
        e.w32(self.reader + b.RD_DATA, e.r32(self.chans))
        e.stub(self.cfw['cfw_mod_reader'], lambda *_: self.reader)

    @staticmethod
    def toggle(_e, _sel, track, step, *_):
        raise AssertionError(f'Shuffle tried to toggle step {track}/{step}')

    def observe_tiles(self, mu, *_):
        # cfw_slicer_key hashes the LED levels on the heap, then the 64
        # one-based step tiles from view() on the stack.
        ptr = mu.reg_read(UC_ARM_REG_R1)
        if mu.reg_read(UC_ARM_REG_R2) == 64:
            stack = self.e.stack_top - 2048 <= ptr < self.e.stack_top
            target = self.tiles if stack else self.levels
            target.append(bytes(mu.mem_read(ptr, 64)))

    def tick(self, dt=37):
        timer = self.fw['fw_millis']
        self.e.w32(timer, self.e.r32(timer) + dt)
        self.tiles.clear()
        self.levels.clear()
        self.e.call(self.cfw['cfw_slicer_key'], self.app, 0)
        assert len(self.tiles) == 1, f'expected one 64-step plan, saw {len(self.tiles)}'
        return self.tiles[0]

    def pattern(self, slices, length=64, extras=False):
        self.reset()
        b, e = self.b, self.e
        self.length = length
        self.excluded = {2, 5} if extras else set()
        e.write(self.save + CUT, struct.pack('<4H', 4, *POINTS[1:-1]))
        for i in range(64):
            e.write(self.step(0, i) + 4, bytes(b.BUF_STEP_SIZE - 4))
        for i, index in slices.items():
            a, z = POINTS[index - 1:index + 1]
            self.trig(i, 0, a, 0 if index == 4 and i % 2 == 0 else z)
            # An unchanged first or last slice must retain absent edge locks.
            if index == 1 or (index == 4 and i % 2 == 0):
                mask = self.step(0, i) + b.STEP_MASK
                param = b.SP_START if index == 1 else b.SP_END
                e.w32(mask, e.r32(mask) & ~(1 << param))
        if extras:
            self.trig(2, 1, *POINTS[:2])  # other sample, recognised boundaries
            self.trig(5, 0, 99, 185)     # manual edges, no slice
            if length < 64:
                self.trig(62, 0, *POINTS[1:3])  # beyond the active length
        self.before = self.image()

    def trig(self, i, sample, a, z):
        b = self.b
        self.set_trig(0, i)
        for k, value in ((b.SP_SAMPLE, sample), (b.SP_START, a), (b.SP_END, z),
                         (b.SP_VOLUME, 4900 + i * 10), (b.SP_NOTE, 48 + i % 24),
                         (b.SP_MICROMOVE, i % 21 - 10), (b.SP_CHANCE, i % 4)):
            self.set_param(i, k, value)

    def untouched(self):
        assert self.image() == self.before, 'preview, cancellation or rejection changed data'
        assert not self.undos(), self.undos()
        assert not any(self.e.r8(a) for a in self.dirty), 'unexpected dirty flag'

    def open(self):
        self.tap(self.b.BTN_BOT, True)
        assert self.e.call(self.cfw['cfw_slicer_state']) & 1
        self.turn(3)
        self.untouched()

    def preview(self, slices):
        plan = self.tick()
        assert self.tick(731) == plan == self.tick(5), 'preview changed between refreshes'
        self.untouched()
        chosen = {i: plan[i] for i in slices}
        assert Counter(chosen.values()) == Counter(slices.values()), chosen
        assert chosen != slices, 'identity shuffle'
        expected = bytes(3 if i in self.excluded else 2 if i in slices else 0 for i in range(64))
        assert self.levels == [expected], self.levels
        for i in set(range(64)) - slices.keys():
            assert plan[i] == (255 if i in self.excluded else 0), (i, plan[i])
        return chosen

    def click(self):
        b = self.b
        taken = [self.event(b.IN_KEY, b.BTN_CLICK, value) for value in (b.IN_PRESS, b.IN_HOLD, b.IN_RELEASE)]
        assert all(taken), ('leaked PLACE key', taken)

    def confirm(self, slices, chosen):
        self.click()
        assert self.undos() == ['Shuffle'], self.undos()
        assert all(self.e.r8(a) for a in self.dirty)
        assert not self.e.call(self.cfw['cfw_slicer_state']) & 1
        # Exact byte comparison includes dormant steps, other samples, notes,
        # accents, microtiming, chance, all 64 lock masks and the entire mod_save.
        size = self.b.BUF_STEP_SIZE
        expected = bytearray(self.before[1])
        for i, index in chosen.items():
            if index == slices[i]:
                continue
            struct.pack_into('<HH', expected, i * size + 0x12, *POINTS[index - 1:index + 1])
            expected[i * size + self.b.STEP_MASK + 1] |= 0x0c
        saved, after = self.image()
        assert saved == self.before[0], 'the cut list or project settings changed'
        assert after == expected, [(j // size, j % size, x, y)
                                   for j, (x, y) in enumerate(zip(expected, after)) if x != y][:12]


def check_cancel(d):
    d.pattern(SPARSE, extras=True)
    d.open()
    first = d.preview(SPARSE)
    for _ in range(5):
        d.tap(d.b.BTN_TOP)
        if d.preview(SPARSE) != first:
            break
    else:
        raise AssertionError('five REROLL presses left the same preview')
    for value in (d.b.IN_PRESS, d.b.IN_HOLD, d.b.IN_RELEASE):
        assert d.event(d.b.IN_KEY, d.b.BTN_BACK, value)
        d.untouched()
    assert not d.e.call(d.cfw['cfw_slicer_state']) & 1


def check_pads(d):
    b, e = d.b, d.e
    d.pattern(SPARSE, extras=True)
    d.open()
    chosen = d.preview(SPARSE)
    for i in (*chosen.keys(), 2, 5, 6):
        e.w8(d.reader + b.RD_ACTIVE, 0)
        pad = (i // b.PAD_COLS) * b.LED_COLS + i % b.PAD_COLS
        for val in (b.IN_PRESS, b.IN_HOLD, b.IN_RELEASE):
            assert d.event(b.IN_PAD, pad, val)
        assert e.r8(d.reader + b.RD_ACTIVE) == int(i in chosen)
        if i in chosen:
            k = chosen[i]
            expected = tuple(x * 128 // MAX for x in POINTS[k - 1:k + 1])
            actual = e.r32(d.reader + b.RD_START), e.r32(d.reader + b.RD_END)
            assert actual == expected, (i, k, actual, expected)
    assert d.preview(SPARSE) == chosen


def check_confirm(d):
    short = {i: k for i, k in SPARSE.items() if i < 16}
    dense = {i: (i * 3) % 4 + 1 for i in range(64)}
    for slices, length, extras in ((SPARSE, 64, True), (short, 16, True), (dense, 64, False),
                                   ({0: 1, 63: 4}, 64, False)):
        d.pattern(slices, length, extras)
        d.open()
        d.preview(slices)
        d.tap(d.b.BTN_TOP)
        d.confirm(slices, d.preview(slices))


def check_stale(d):
    for reason in ('sample', 'other_sample', 'pattern', 'length', 'cut', 'held', 'edges', 'trig_off', 'trig_on'):
        d.pattern(SPARSE, extras=True)
        d.open()
        d.preview(SPARSE)
        if reason == 'held':
            d.held = 1
        elif reason == 'edges':
            d.set_param(0, d.b.SP_END, 2000)
        elif reason in ('trig_off', 'trig_on'):
            d.set_trig(0, 0 if reason == 'trig_off' else 1, reason == 'trig_on')
        elif reason == 'cut':
            d.e.write(d.save + CUT + 2, struct.pack('<H', POINTS[1] + 1))
        elif reason == 'pattern':
            d.e.w32(d.pm + d.b.PM_PLAYING, 1)
        elif reason == 'length':
            d.length = 48
        else:
            d.set_param(0 if reason == 'sample' else 31, d.b.SP_SAMPLE, 1)
        d.before = d.image()
        if reason != 'held':  # held_steps here only answers the click's yes/no question
            d.tick()
        d.toasts.clear()
        d.click()
        d.untouched()
        if reason == 'held':
            assert d.toasts == ['Release steps'], d.toasts
            d.held = 0
            d.click()
            assert d.undos() == ['Shuffle']


def check_reroll(d):
    # With one outlier there are exactly two non-identity outcomes at length three.
    for original in ((1, 2, 2), (2, 1, 2), (2, 2, 1), (2, 1, 2, 1), (4, 2, 1, 3)):
        d.pattern(dict(enumerate(original)))
        d.open()
        last = None
        for _ in range(8):
            drawn = tuple(d.tick()[:len(original)])
            assert Counter(drawn) == Counter(original)
            assert drawn not in (original, last), (original, last, drawn)
            last = drawn
            d.tap(d.b.BTN_TOP)
        d.untouched()


def check_release(d):
    b = d.b
    d.pattern(SPARSE)
    d.tap(b.BTN_BOT, True)
    assert d.event(b.IN_KEY, b.BTN_CLICK, b.IN_PRESS)
    assert not d.event(b.IN_KEY, b.BTN_PLAY, b.IN_PRESS)
    assert d.event(b.IN_KEY, b.BTN_CLICK, b.IN_RELEASE)
    assert not d.event(b.IN_KEY, b.BTN_CLICK, b.IN_PRESS)
    assert not d.event(b.IN_KEY, b.BTN_CLICK, b.IN_RELEASE)
    assert d.event(b.IN_KEY, b.BTN_CLICK, b.IN_PRESS, True)
    d.e.call(d.cfw['cfw_slicer_unlatch'])
    assert d.e.call(d.cfw['cfw_slicer_tail'], b.BTN_CLICK, b.IN_RELEASE)
    assert not d.e.call(d.cfw['cfw_slicer_tail'], b.BTN_CLICK, b.IN_RELEASE)
    d.pattern(SPARSE)

    d.open()
    assert d.event(b.IN_KEY, b.BTN_BACK, b.IN_PRESS)
    d.e.call(d.cfw['cfw_slicer_unlatch'])
    assert d.e.call(d.cfw['cfw_slicer_tail'], b.BTN_BACK, b.IN_HOLD)
    assert d.e.call(d.cfw['cfw_slicer_tail'], b.BTN_BACK, b.IN_RELEASE)
    assert not d.e.call(d.cfw['cfw_slicer_state']) & 1
    assert not d.event(b.IN_KEY, b.BTN_BACK, b.IN_PRESS)
    d.open()
    for value in (b.IN_HOLD, b.IN_RELEASE):
        assert not d.event(b.IN_KEY, b.BTN_BACK, value, True)
        assert d.e.call(d.cfw['cfw_slicer_state']) & 1
    d.tap(b.BTN_BACK)


def check_missing(d):
    b = d.b
    for gesture in (b.BTN_CLICK, b.BTN_TOP, b.BTN_BOT, b.BTN_PLAY, None):
        d.pattern(SPARSE)
        d.tap(b.BTN_BOT, True)
        assert d.e.call(d.cfw['cfw_slicer_state']) & 1
        d.e.w32(d.entries + b.ENT_FRAMES, 0)
        d.toasts.clear()
        try:
            if gesture is None:
                d.turn(3)
            else:
                for value in (b.IN_PRESS, b.IN_HOLD, b.IN_RELEASE):
                    assert bool(d.event(b.IN_KEY, gesture, value)) == (gesture != b.BTN_PLAY), (gesture, value)
            d.untouched()
            assert d.toasts == ['Sample missing'], d.toasts
            assert not d.e.call(d.cfw['cfw_slicer_state']) & 1
        finally:
            d.e.w32(d.entries + b.ENT_FRAMES, 128)


def check_inert(d):
    for slices in ({0: 1}, {0: 2, 4: 2, 63: 2}):
        d.pattern(slices, extras=True)
        d.open()
        d.tick()
        d.tap(d.b.BTN_TOP)
        d.click()
        d.untouched()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('images', type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('run without -O so the assertions and gestures execute')
    failures = 0
    for profile in (PLUS, RT, K66):
        d = Shuffle(args.images, profile)
        for check in (check_cancel, check_pads, check_confirm, check_stale, check_inert, check_reroll, check_missing, check_release):
            try:
                check(d)
            except AssertionError as error:
                failures += 1
                failure = traceback.extract_tb(error.__traceback__)[-1]
                print('FAIL', profile, check.__name__, f'line {failure.lineno}', failure.line, error)
            else:
                print('PASS', profile, check.__name__)
    if failures:
        raise SystemExit(f'{failures} failed checks')


if __name__ == '__main__':
    main()
