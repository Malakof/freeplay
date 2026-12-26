#!/usr/bin/env python3
"""J65a on the linked ARM images. Pass the pre-pin (SLC5) directory, then the candidate."""
import argparse
from collections import Counter
from pathlib import Path
import struct

from unicorn import UC_HOOK_MEM_READ

from test_j44_sets import Sets
from test_j32_cuts import SHIFT
from test_j25_shuffle import K66, PLUS, RT, CUT, MAX, SPARSE, POINTS, Shuffle


class Pins(Shuffle):
    def allocate(self, e, slot, size, magic, *args):
        if slot == self.slots + 12:
            self.slicer_size = size
        return super().allocate(e, slot, size, magic, *args)

    def button(self, val, shift=False):
        assert self.event(self.b.IN_KEY, self.b.BTN_BOT, val, shift)

    def pad(self, i, *values, shift=False):
        b = self.b
        pad = (i // b.PAD_COLS) * b.LED_COLS + i % b.PAD_COLS
        for val in values or (b.IN_PRESS, b.IN_HOLD, b.IN_RELEASE):
            assert self.event(b.IN_PAD, pad, val, shift), (pad, val)

    def toggle_pin(self, i):
        self.button(self.b.IN_PRESS)
        self.pad(i)
        self.button(self.b.IN_RELEASE)

    def heard(self, index, cuts=POINTS):
        b, e = self.b, self.e
        got = e.r32(self.reader + b.RD_START), e.r32(self.reader + b.RD_END)
        assert e.r8(self.reader + b.RD_ACTIVE) == 1
        assert got == tuple(x * 128 // MAX for x in cuts[index - 1:index + 1]), (got, index)

    def plan(self, source, pins=(), original=False):
        preview = self.tick()
        chosen = {i: preview[i] for i in source}
        levels = bytes(3 if i in self.excluded else 1 if source.get(i) in pins else 2 if i in source else 0
                       for i in range(64))
        assert self.levels == [levels], self.levels
        assert all(preview[i] == (255 if i in self.excluded else 0) for i in range(64) if i not in source)
        assert Counter(chosen.values()) == Counter(source.values())
        assert all(chosen[i] == k for i, k in source.items() if k in pins)
        assert (chosen == source) == (original or len(set(source.values()).difference(pins)) < 2)
        self.untouched()
        return chosen


def check_identical(d, old):
    for obj in (old, d):
        obj.pattern(SPARSE, extras=True)
        obj.open()
    for _ in range(50):
        for obj in (old, d):
            obj.tap(obj.b.BTN_TOP)
        assert d.tick() == old.tick() and d.levels == old.levels
        assert d.toasts == old.toasts
    # J25 allows a reroll while a stock step is held, and accepts a
    # click with a preview pad down. Keep both when no pins are involved.
    for obj in (old, d):
        obj.held = 1
        obj.tap(obj.b.BTN_TOP)
        obj.held = 0
        assert obj.event(obj.b.IN_PAD, 4, obj.b.IN_PRESS)
        obj.tap(obj.b.BTN_TOP)
    assert d.tick() == old.tick() and d.levels == old.levels and d.toasts == old.toasts
    d.untouched()
    old.untouched()
    for obj in (old, d):
        obj.click()
        assert obj.event(obj.b.IN_PAD, 4, obj.b.IN_RELEASE)
        assert obj.undos() == ['Shuffle']
    assert d.image() == old.image()

    # Simulate the old, shorter allocation surviving a warm restart. Even
    # state(0) must reject it, then allocate a fresh Slicer on first input.
    e, size = d.e, d.slicer_size
    d.pattern(SPARSE)
    previous = e.alloc(size)
    data = bytes(old.e.mu.mem_read(old.e.r32(old.slots + 12), size - 8)) + bytes([0xff] * 8)
    assert data[:4] == struct.pack('<I', 0x534c4335)  # SLC5
    e.write(previous, data)
    e.w32(d.slots + 12, previous)
    assert not e.call(d.cfw['cfw_slicer_state'])
    d.open()
    d.plan(SPARSE)
    assert e.r32(d.slots + 12) != previous and e.mu.mem_read(previous, size) == data


def check_repeats(d):
    b = d.b
    d.pattern(SPARSE, extras=True)
    d.open()
    next_plan = d.plan(SPARSE)
    changed = next(i for i, k in SPARSE.items() if next_plan[i] != k and k != 3)
    d.pad(changed)
    d.heard(next_plan[changed])
    d.button(b.IN_PRESS)
    d.plan(SPARSE, original=True)
    d.pad(changed, b.IN_PRESS, b.IN_HOLD, b.IN_PRESS)
    key = SPARSE[changed]
    d.heard(key)
    d.plan(SPARSE, {key}, original=True)
    d.click()
    d.button(b.IN_RELEASE)
    d.click()
    d.untouched()
    d.pad(changed, b.IN_RELEASE)
    previous = d.plan(SPARSE, {key})
    for _ in range(50):
        d.tap(b.BTN_TOP)
        plan = d.plan(SPARSE, {key})
        assert previous != plan
        previous = plan
    for i, k in plan.items():
        d.pad(i)
        d.heard(k)
    d.confirm(SPARSE, plan)


def check_saturated(d):
    b = d.b
    d.pattern(SPARSE)
    d.open()
    for i in (0, 4, 31, 32):
        d.toggle_pin(i)
    for i, k in ((32, 4), (31, 3)):
        d.plan(SPARSE, range(1, k + 1))
        d.toasts.clear()
        d.tap(b.BTN_TOP)
        d.click()
        assert not d.toasts, 'a stale toast would hide the next valid proposal'
        d.untouched()
        d.toggle_pin(i)
    d.plan(SPARSE, {1, 2})
    d.toggle_pin(63)  # second occurrence of slice 2
    d.confirm(SPARSE, d.plan(SPARSE, {1}))


def check_single(d):
    d.pattern({0: 1}, length=1)
    d.open()
    d.toggle_pin(0)
    d.tap(d.b.BTN_TOP)
    d.click()
    assert d.tick()[0] == 255 and d.toasts[-1] == 'Need two slices'
    d.untouched()


def check_edges(d):
    # 64 cuts and 64 active steps. Exercise both ends of each mask word.
    cuts = tuple(i * MAX // 64 for i in range(65))
    source = {i: i + 1 for i in range(64)}
    d.pattern({})
    d.e.write(d.save + CUT, struct.pack('<64H', 64, *cuts[1:-1]))
    for i in source:
        d.trig(i, 0, *cuts[i:i + 2])
    d.before = d.image()
    d.open()
    b, e = d.b, d.e
    # A raw assignment with bit 7 set would index a later track's cut list.
    reads = []
    end = d.save + CUT + 128
    guard = e.mu.hook_add(UC_HOOK_MEM_READ, lambda _mu, _a, addr, *_: reads.append(addr),
                          begin=end, end=end + 383)
    measured = []
    for i in (0, 31, 32, 63):
        d.button(b.IN_PRESS)
        start = e.icount
        d.pad(i, b.IN_PRESS)
        measured.append(e.icount - start)
        d.pad(i, b.IN_RELEASE)
        d.button(b.IN_RELEASE)
        d.heard(i + 1, cuts)
    d.plan(source, {1, 32, 33, 64})
    d.tap(b.BTN_TOP)
    plan = d.plan(source, {1, 32, 33, 64})
    d.click()
    assert d.undos() == ['Shuffle'] and d.image()[0] == d.before[0]
    assert all(d.edges(i) == cuts[k - 1:k + 1] for i, k in plan.items())
    e.mu.hook_del(guard)
    assert not reads, [hex(a) for a in reads[:5]]
    print('64x64 pin press instructions (fixture)', measured)
    # 73–78k on the initial three builds. This is a regression bound, not a time estimate.
    assert max(measured) < 100_000, 'unexpected growth in the bounded 64-step fixture'


def check_interleaving(d):
    b, e = d.b, d.e
    d.pattern(SPARSE, extras=True)
    d.button(b.IN_PRESS, True)
    d.turn(3)
    first = d.plan(SPARSE)
    d.pad(4)
    d.heard(first[4])
    d.button(b.IN_RELEASE)
    for _ in range(2):
        d.tap(b.BTN_BOT)
    d.button(b.IN_PRESS, True)
    d.pad(4)
    d.button(b.IN_RELEASE)
    d.pad(0, b.IN_PRESS)
    d.button(b.IN_PRESS)
    d.turn(-1)
    assert d.event(b.IN_KNOB, b.SE_KNOB, -1)
    d.pad(4)
    d.tap(b.BTN_TOP)
    d.pad(0, b.IN_RELEASE)
    d.pad(4, shift=True)
    d.held = 1
    d.pad(4)
    d.held = 0
    d.pad(2)
    d.pad(5)
    d.pad(64)
    for row in range(b.PAD_ROWS):
        for col in range(b.PAD_COLS, b.LED_COLS):
            pad = row * b.LED_COLS + col
            for event in (b.IN_PRESS, b.IN_HOLD, b.IN_RELEASE):
                assert not d.event(b.IN_PAD, pad, event)
            assert not e.call(d.cfw['cfw_slicer_rgb'], pad)
    d.button(b.IN_RELEASE)
    assert d.plan(SPARSE) == first
    d.toggle_pin(4)
    d.plan(SPARSE, {2})
    d.toggle_pin(4)
    d.plan(SPARSE)
    d.pad(4, b.IN_PRESS)
    # pool_busy can span an input release during a progress callback.
    busy = d.fw['cfw_ram'] + 46  # slice.h asserts __builtin_offsetof(struct cfw_state, view.pool_busy)
    e.w8(busy, 1)
    d.pad(4, b.IN_RELEASE)
    e.w8(busy, 0)
    assert not d.event(b.IN_PAD, 4, b.IN_RELEASE)
    before = d.plan(SPARSE)
    d.button(b.IN_PRESS)
    e.w8(busy, 1)
    d.pad(4, b.IN_PRESS)
    e.w8(busy, 0)
    d.pad(4, b.IN_HOLD, b.IN_RELEASE)
    assert not d.event(b.IN_PAD, 4, b.IN_RELEASE)
    d.button(b.IN_RELEASE)
    assert d.plan(SPARSE) == before
    d.confirm(SPARSE, d.plan(SPARSE))


def check_key_tails(d):
    # Both orders of release after a refused click or REROLL. The bottom
    # key is still down after a pad lets go and vice versa.
    b, e = d.b, d.e
    d.pattern(SPARSE)
    d.open()
    d.toggle_pin(4)
    previous = d.plan(SPARSE, {2})
    for key in (b.BTN_TOP, b.BTN_CLICK):
        for first in ('bot', 'pad'):
            d.button(b.IN_PRESS)
            d.button(b.IN_HOLD)
            d.pad(4, b.IN_PRESS, b.IN_HOLD)
            if first == 'bot':
                d.button(b.IN_RELEASE)
            else:
                d.pad(4, b.IN_RELEASE)
            held = d.plan(SPARSE, original=first == 'pad')
            for val in (b.IN_PRESS, b.IN_HOLD, b.IN_RELEASE):
                assert d.event(b.IN_KEY, key, val)
            assert not e.call(d.cfw['cfw_slicer_tail'], key, b.IN_RELEASE)
            assert d.toasts[-1] == 'Release pads'
            assert d.plan(SPARSE, original=first == 'pad') == held
            if first == 'bot':
                d.pad(4, b.IN_RELEASE)
            else:
                d.button(b.IN_RELEASE)
            assert not e.call(d.cfw['cfw_slicer_tail'], b.BTN_BOT, b.IN_RELEASE)
            d.plan(SPARSE)
            d.toggle_pin(63)
            previous = d.plan(SPARSE, {2})
    d.confirm(SPARSE, previous)


def check_unavailable(d):
    # A progress callback may handle only the press of a key. Neither
    # edge may access the moving sample vector or commit the plan.
    b, e = d.b, d.e
    d.pattern(SPARSE)
    d.open()
    d.toggle_pin(4)
    previous = d.plan(SPARSE, {2})
    busy = d.fw['cfw_ram'] + 46
    reads = []
    guard = e.mu.hook_add(UC_HOOK_MEM_READ, lambda _mu, _a, addr, *_: reads.append(addr),
                          begin=d.entries, end=d.entries + b.POOL_ENTRY_SIZE - 1)
    for key in (b.BTN_TOP, b.BTN_BOT, b.BTN_CLICK, b.BTN_BACK):
        e.w8(busy, 1)
        assert d.event(b.IN_KEY, key, b.IN_PRESS)
        e.w8(busy, 0)
        for value in (b.IN_HOLD, b.IN_RELEASE):
            assert d.event(b.IN_KEY, key, value)
        assert not e.call(d.cfw['cfw_slicer_tail'], key, b.IN_RELEASE)
    e.mu.hook_del(guard)
    assert not reads
    assert d.plan(SPARSE, {2}) == previous
    # Lose the waveform allocation after the Slicer has claimed a pad.
    # Run last because the allocation stub stays installed.
    e.stub(d.cfw['cfw_pts'], lambda *_: 0)
    e.mu.ctl_flush_tb()
    d.pad(4)
    assert not d.event(b.IN_PAD, 4, b.IN_RELEASE)
    d.untouched()


def check_engine(d):
    # pages.c routes Shift + top to ENGINE before Slicer even during
    # Shuffle. Bottom must release that latch without arming a pin.
    b, e = d.b, d.e
    d.pattern(SPARSE)
    d.open()
    d.toggle_pin(4)
    plan = d.plan(SPARSE, {2})
    engine = d.cfw['cfw_slicer_engine']
    e.w8(d.fw['cfw_ram'] + SHIFT, 1)
    for value in (b.IN_PRESS, b.IN_RELEASE):
        assert e.call(engine, d.app, 0, b.IN_KEY, b.BTN_TOP, value)
    assert e.call(d.cfw['cfw_slicer_state']) & 2
    e.w8(d.fw['cfw_ram'] + SHIFT, 0)
    assert e.call(engine, d.app, 0, b.IN_KEY, b.BTN_BOT, b.IN_PRESS)
    assert not e.call(d.cfw['cfw_slicer_state']) & 2
    d.pad(4)
    d.heard(2)
    d.button(b.IN_RELEASE)
    assert d.plan(SPARSE, {2}) == plan
    d.toggle_pin(4)
    d.plan(SPARSE)


def check_stale(d):
    b, e = d.b, d.e
    for reason in ('sample', 'cut', 'pattern', 'length', 'set', 'pool', 'missing', 'name'):
        d.pattern(SPARSE, extras=True)
        d.open()
        d.toggle_pin(0)
        d.button(b.IN_PRESS)
        if reason == 'sample':
            d.set_param(0, b.SP_SAMPLE, 1)
        elif reason == 'cut':
            e.write(d.save + CUT + 2, struct.pack('<H', POINTS[1] + 1))
        elif reason == 'pattern':
            e.w32(d.pm + b.PM_PLAYING, 1)
        elif reason == 'length':
            d.length = 48
        elif reason == 'set':
            e.write(d.project + b.PROJ_NAME, b'New')
        elif reason == 'name':
            e.write(d.entries + b.ENT_NAME, b'Other')
        else:
            e.w32(d.entries + b.ENT_FRAMES, 0 if reason == 'missing' else 120)
        d.before = d.image()
        e.w8(d.reader + b.RD_ACTIVE, 0)
        d.pad(4)
        d.button(b.IN_RELEASE)
        assert not e.r8(d.reader + b.RD_ACTIVE)
        assert not e.call(d.cfw['cfw_slicer_state']) & 1
        assert d.toasts[-1] == 'Source changed', reason
        d.untouched()
        e.w32(d.entries + b.ENT_FRAMES, 128)


def check_exit(d):
    b, e = d.b, d.e
    for way in ('Back', 'track', 'mode', 'tick', 'unlatch'):
        d.pattern(SPARSE)
        d.open()
        d.toggle_pin(4)
        d.plan(SPARSE, {2})
        d.button(b.IN_PRESS)
        if way == 'Back':
            d.tap(b.BTN_BACK)
        elif way == 'track':
            e.call(d.cfw['cfw_slicer_key'], d.app, 1)
        elif way == 'mode':
            d.button(b.IN_RELEASE)
            d.turn(-1)
            d.turn(1)
            d.plan(SPARSE)
            continue
        elif way == 'tick':
            for _ in range(2):
                e.call(d.cfw['cfw_slicer_tick'], d.app)
        else:
            e.call(d.cfw['cfw_slicer_unlatch'])
        assert not e.call(d.cfw['cfw_slicer_state']) & 1
        assert e.call(d.cfw['cfw_slicer_tail'], b.BTN_BOT, b.IN_RELEASE)
        assert not e.call(d.cfw['cfw_slicer_tail'], b.BTN_BOT, b.IN_RELEASE)
        d.open()
        d.pad(0)
        d.plan(SPARSE)


def check_open(d, root):
    # The settings bench supplies a real in-memory project switch. Give its
    # Slicer slot a copy of the active, pointer-free Shuffle plan from this CPU.
    d.pattern(SPARSE)
    d.open()
    d.toggle_pin(0)
    d.plan(SPARSE, {1})
    source = d.e.r32(d.slots + 12)
    size = d.slicer_size
    p = Sets(root, d.b.profile)
    p.start({}, False)
    defaults = p.live()
    e = p.e
    slots, slicer = e.alloc(32), e.alloc(size)
    e.w32(slots + 4, p.mod)
    e.w32(slots + 12, slicer)
    e.write(slicer, d.e.mu.mem_read(source, size))
    e.stubs[p.sym['cfw_pages_slot'] & ~1] = (lambda _, k, *_a: slots + 4 * k, 'slot')
    assert p.call('cfw_slicer_state') & 1
    p.switch('Factory')
    assert not p.call('cfw_slicer_state') & 1 and p.live() == defaults
    d.e.write(source, e.mu.mem_read(slicer, size))
    d.open()
    d.plan(SPARSE)


def check_reference(d):
    b, e = d.b, d.e
    # The first sample is eligible even when the majority is a different one.
    d.pattern(SPARSE)
    for i in range(5, 14):
        d.trig(i, 1, *POINTS[:2])
    d.excluded = set(range(5, 14))
    d.before = d.image()
    d.open()
    e.stub(d.cfw['cfw_st_in_ram'], lambda *_: 32)
    e.w8(d.reader + b.RD_ACTIVE, 0)
    d.toggle_pin(0)
    assert d.toasts[-1] == 'Short samples only' and not e.r8(d.reader + b.RD_ACTIVE)
    d.confirm(SPARSE, d.plan(SPARSE, {1}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('assertions are required')
    for profile in (PLUS, RT, K66):
        d = Pins(args.candidate, profile)
        check_identical(d, Shuffle(args.baseline, profile))
        print('PASS', profile, 'baseline 50 rerolls, no pins, SLC5 slot replaced')
        check_open(d, args.candidate)
        print('PASS', profile, 'factory after active Shuffle')
        for check in (check_repeats, check_saturated, check_single, check_edges, check_interleaving,
                      check_key_tails, check_engine, check_stale, check_exit, check_reference, check_unavailable):
            check(d)
            print('PASS', profile, check.__name__)


if __name__ == '__main__':
    main()
