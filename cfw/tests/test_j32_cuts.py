#!/usr/bin/env python3
"""Exercise the Slicer event handler and the linked stock step methods, without booting.

python3 cfw/tests/test_j32_cuts.py cfw/build/post19/j32
The build directory must contain the Play+ and universal Play images and link maps.
"""
import argparse
from pathlib import Path
import struct
import traceback

import boards
from emu_slice import World

PLUS, RT, K66 = 'playplus-1.3.0', 'play-1.6.0-rt', 'play-1.6.0-k66'
CFW = Path(__file__).resolve().parents[1]
CUT = 1344  # mod_save.cut
SHIFT = 8 + 42  # cfw_state.view.shift
MAX = 32767
# BSS after a full J22 boot with each profile. Unlike World's generic injective
# packing, the exact sample layout matters when restoring unlocked raw fields.
OFFSETS = bytes((0, 2, 4, 6, 26, 8, 27, 10, 12, 24, 14, 16, 18, 20, 22, 28, 29, 25, 30, 31, 32, 33))


class Slicer(World):
    """Real track and step vtables, pool access, cut handling and undo. No hardware or SD."""
    def __init__(self, root, profile):
        folder = PLUS if profile == PLUS else K66
        name = 'PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf'
        super().__init__(root / folder / name, CFW / 'targets' / folder / 'target.json',
                         'k66' if profile == K66 else 'rt1062')
        self.b = b = boards.Board(profile)
        e = self.e
        e.write(self.P['param_offsets'], OFFSETS)
        # The K66 does not consider World's synthetic heap a valid track/pattern address.
        self.app, self.project, pv, pool = 0x20010000, 0x20015000, 0x20016000, 0x20016100
        self.pm = self.app + b.APP_PATMGR
        e.write(self.app + b.APP_CTRL, e.mu.mem_read(self.ctrl, 0x2600))
        e.w32(self.app + b.APP_CTRL + b.CTRL_SEL + b.SEL_PVIEW, pv)
        e.w32(pv, e.r32(self.pv))
        for t in (0, 1):
            tr = 0x20020000 + 0x1000 * t
            e.write(tr, e.mu.mem_read(self.tracks[t], self.P['track_size']))
            self.tracks[t] = tr
        e.w32(self.pm + b.PM_PROJECT, self.project)
        e.w32(self.project + b.PROJ_POOL, pool)
        entries, chans, pcm = e.alloc(b.POOL_ENTRY_SIZE * b.POOL_SLOTS), e.alloc(4), e.alloc(256)
        e.w32(pool + b.POOL_ENTRIES, entries)
        e.w32(chans, pcm)
        e.w32(entries + b.ENT_CH_BEGIN, chans)
        e.w32(entries + b.ENT_CH_END, chans + 4)
        e.w32(entries + b.ENT_FRAMES, 128)
        e.write(entries + b.ENT_RATE, struct.pack('<f', 44100))
        self.entries, self.chans = entries, chans
        self.slots, self.mod = e.alloc(32), e.alloc(16384)
        e.w32(self.slots + 4, self.mod)  # PS_MOD
        e.w32(self.mod, 0x4d4f4432 if 'cfw_lfo_trigger' in self.cfw else 0x4d4f4431)
        e.stub(self.cfw['cfw_pages_slot'], lambda _, k, *_a: self.slots + 4 * k)
        e.stub(self.cfw['cfw_state_make'], self.allocate)
        e.stub(self.cfw['cfw_held_steps'], lambda *_: self.held)
        self.toasts = []
        e.stub(self.cfw['cfw_toast'], lambda cpu, msg, *_: self.toasts.append(cpu.cstr(msg)) or 1)
        e.stub(e.r32(self.P['track_vtable'] + b.TRACK_VT_LEN), lambda *_: self.length)
        self.save = e.call(self.cfw['cfw_mod_save_data'])
        assert self.save == self.mod + 4
        self.dirty = (self.dirty_a + b.DIRTY_A_OFF, self.dirty_b + b.DIRTY_B_OFF)
        e.stub(self.cfw['cfw_seq_playing'], lambda *_: 0)
        self.reset()

    @staticmethod
    def allocate(e, slot, size, magic, *_):
        ptr = e.alloc(size)
        e.w32(ptr, magic)
        e.w32(slot, ptr)
        return ptr

    def reset(self):
        e, b = self.e, self.b
        self.length, self.held = 64, 0
        e.w32(self.slots + 12, 0)  # PS_SLICER
        e.w32(self.pm + b.PM_PLAYING, 0)
        e.write(self.project + b.PROJ_NAME, b'Test'.ljust(b.PROJ_NAME_LEN, b'\0'))
        e.w32(self.fw['fw_millis'], 32000)
        e.write(self.save + CUT, struct.pack('<HH', 2, 16384).ljust(128, b'\0'))
        e.write(self.save + CUT + 128, struct.pack('<HH', 2, 16384).ljust(128, b'\0'))
        e.write(self.save + 532, b'\x02\x02')  # lpon[0:2] = Slice
        for i in range(64):
            e.write(self.step(0, i) + 4, bytes(b.BUF_STEP_SIZE - 4))
        for i, a, z in ((0, 0, 16384), (31, 16384, MAX), (32, 16384, 0), (63, 101, 200)):
            self.set_trig(0, i)
            for k, value in ((b.SP_SAMPLE, 0), (b.SP_START, a), (b.SP_END, z), (b.SP_NOTE, 56 + i % 12)):
                self.set_param(i, k, value)
        assert self.edges(32) == (16384, 0)
        self.calls.clear()
        for addr in self.dirty:
            e.w8(addr, 0)

    def set_param(self, i, param, value):
        self.vcall(self.step(0, i), self.b.STEP_VT_SET_PARAM, param, value)

    def edges(self, i):
        return tuple(self.get_param(0, i, k) for k in (self.b.SP_START, self.b.SP_END))

    def image(self):
        return (bytes(self.e.mu.mem_read(self.save, 2376)),
                bytes(self.e.mu.mem_read(self.step(0, 0), 64 * self.b.BUF_STEP_SIZE)))

    def cuts(self):
        n = self.e.r16s(self.save + CUT)
        return struct.unpack(f'<{n}H', self.e.mu.mem_read(self.save + CUT, 2 * n))

    def undos(self):
        return [c[2] for c in self.calls if c[0] == 'undo']

    def event(self, kind, key, value, shift=False, track=0):
        self.e.w8(self.fw['cfw_ram'] + SHIFT, int(shift))
        result = self.e.call(self.cfw['cfw_slicer_input'], self.app, track, kind, key, value)
        assert not self.irq_masked and not self.lock_violations and not self.e.r32(self.fw['fw_edit_lock_depth'])
        return result

    def tap(self, key, shift=False, track=0):
        b = self.b
        assert self.event(b.IN_KEY, key, b.IN_PRESS, shift, track)
        taken = self.event(b.IN_KEY, key, b.IN_RELEASE, shift, track)
        # A click confirming PLACE can return to SLICES, where stock owns the encoder.
        assert taken or key == b.BTN_CLICK

    def turn(self, delta):
        assert self.event(self.b.IN_ENC, 0, delta)

    def back(self):
        b = self.b
        assert self.event(b.IN_KEY, b.BTN_BACK, b.IN_PRESS, True)
        after = self.image()
        for value in (b.IN_HOLD, b.IN_RELEASE):  # Shift already released
            assert self.event(b.IN_KEY, b.BTN_BACK, value)
            assert self.image() == after
        assert not self.event(b.IN_KEY, b.BTN_BACK, b.IN_PRESS)


def check_offsets(d):
    # Prove the linked setter encodes both raw values and locks where we expect.
    d.reset()
    b = d.b
    st = d.step(0, 3)
    for param, offset, bit in ((b.SP_START, 0x12, 4), (b.SP_END, 0x14, 8)):
        expected = d.e.mu.mem_read(st, b.BUF_STEP_SIZE)
        struct.pack_into('<H', expected, offset, 0x1234)
        expected[0x27] |= bit
        d.set_param(3, param, 0x1234)
        assert d.e.mu.mem_read(st, b.BUF_STEP_SIZE) == expected


def check_edits(d):
    b = d.b
    for op in ('move', 'merge', 'split', 'count', 'default'):
        d.reset()
        before = d.image()
        if op in ('move', 'merge', 'split'):
            d.tap(b.BTN_BOT)
            if op == 'move':
                d.turn(1)
                d.turn(1)
                n, cut = d.cuts()
                assert n == 2 and cut > 16384
                assert d.edges(0) == (0, cut) and d.edges(31) == d.edges(32) == (cut, MAX)
            elif op == 'merge':
                d.tap(b.BTN_CLICK, True)
                assert d.cuts() == (1,)
                assert d.edges(0) == d.edges(31) == d.edges(32) == (0, MAX)
            else:
                d.tap(b.BTN_CLICK)
                assert d.cuts() == (3, 8192, 16384) and d.edges(0) == (0, 8192)
            assert d.edges(63) == (101, 200)
            assert d.undos() == ['Slice']
        else:
            if op == 'count':
                d.turn(1)
                d.turn(1)
                assert d.cuts()[0] == 4
            else:
                d.tap(b.BTN_CLICK, True)
                assert d.cuts()[0] == 16
            assert d.image()[1] == before[1] and not d.undos()
        calls = d.undos()
        for addr in d.dirty:
            d.e.w8(addr, 0)
        d.back()
        assert d.image() == before, op
        assert all(d.e.r8(a) == bool(calls) for a in d.dirty), op
        d.back()
        assert d.image() == before and d.undos() == calls, op


def check_whole(d):
    # A single slice and both raw edges set to zero mean the entire sample.
    b = d.b
    d.reset()
    d.e.write(d.save + CUT, struct.pack('<H', 1))
    d.set_param(0, b.SP_END, 0)
    before = d.image()
    d.tap(b.BTN_BOT)
    d.tap(b.BTN_CLICK)
    assert d.cuts() == (2, MAX // 2)
    assert d.edges(0) == (0, MAX // 2)
    d.back()
    assert d.image() == before and d.edges(0) == (0, 0)


def check_unequal(d):
    d.reset()
    b = d.b
    d.tap(b.BTN_BOT)
    d.turn(2)
    moved = d.image()
    assert d.cuts()[1] > 16384
    d.tap(b.BTN_TOP)
    d.turn(1)
    assert d.cuts()[0] == 3 and d.image()[1] == moved[1]
    d.back()
    assert d.image() == moved and d.undos() == ['Slice']


def check_noop(d):
    d.reset()
    before = d.image()
    d.tap(d.b.BTN_CLICK, True)
    default = d.image()
    assert d.cuts()[0] == 16
    d.tap(d.b.BTN_CLICK, True)
    assert d.image() == default
    d.back()
    assert d.image() == before and not d.undos()


def check_wrap(d):
    # A clock near zero is valid after wrap. A real user gesture can also
    # span the zero timestamp, which must not split the stock Undo group.
    for timestamps in ((100,), (0xfffffff0, 0, 100)):
        d.reset()
        before = d.image()
        d.tap(d.b.BTN_BOT)
        for t in timestamps:
            d.e.w32(d.fw['fw_millis'], t)
            d.turn(1)
        assert d.undos() == ['Slice'], (timestamps, d.undos())
        assert all(d.e.r8(addr) for addr in d.dirty)
        d.back()
        assert d.image() == before


def check_apply(d):
    # Four short impulses in a resident mono sample. Tick Beat via the actual
    # Slicer preview with no injected result, then restore a custom manual cut.
    b, e = d.b, d.e
    d.reset()
    d.tap(b.BTN_BOT)
    d.turn(1)
    d.tap(b.BTN_TOP)
    before = d.image()
    assert d.event(b.IN_ENC, 0, 1, True)
    pts = e.call(d.cfw['cfw_pts'])
    initial_view = bytes(e.mu.mem_read(pts + 4, 5))
    assert e.r8(pts + 8) == 1
    frames = 8192
    pcm = e.alloc(2 * frames)
    for i in (0, 2048, 4096, 6144):
        e.write(pcm + 2 * i, struct.pack('<h', 26000))
    e.w32(d.chans, pcm)
    e.w32(d.entries + b.ENT_FRAMES, frames)
    d.tap(b.BTN_TOP)
    for tick in range(6):
        e.w32(d.fw['fw_millis'], 32000 + 24 * tick)
        e.call(d.cfw['cfw_slicer_key'], d.app, 0)
    d.tap(b.BTN_TOP)  # early APPLY is ignored
    assert e.call(d.cfw['cfw_slicer_state']) & 1 and d.image() == before
    e.w32(d.fw['fw_millis'], 32600)
    d.tap(b.BTN_TOP)
    assert d.cuts()[0] == 4 and d.image()[1] == before[1], d.cuts()
    d.tap(b.BTN_TOP)  # CUT -> SLICES
    d.tap(b.BTN_TOP)  # a second scan proposes exactly the same cuts
    for _ in range(6):
        e.call(d.cfw['cfw_slicer_key'], d.app, 0)
    e.w32(d.fw['fw_millis'], 33300)
    d.tap(b.BTN_TOP)
    assert d.event(b.IN_ENC, 0, 1, True)
    assert e.r8(pts + 8) == 2
    d.back()
    assert d.image() == before and d.undos() == ['Slice']
    assert bytes(e.mu.mem_read(pts + 4, 5)) == initial_view
    d.tap(b.BTN_TOP)  # restoring SLICES makes the first top press open Beat
    assert e.call(d.cfw['cfw_slicer_state']) & 1


def check_unlocked(d):
    """The getter returns false for a missing lock, even with nonzero bytes underneath it."""
    b, e = d.b, d.e
    d.reset()
    for i, param, value in ((0, b.SP_START, 100), (31, b.SP_END, 5678), (32, b.SP_END, 0)):
        d.set_param(i, param, value)
        mask = d.step(0, i) + b.STEP_MASK
        e.w32(mask, e.r32(mask) & ~(1 << param))
        assert d.get_param(0, i, param) is None
    before = d.image()
    d.tap(b.BTN_BOT)
    d.turn(1)
    assert d.edges(0)[1] > 16384 and d.edges(31)[0] == d.edges(32)[0] == d.edges(0)[1]
    d.back()
    assert d.image() == before, [(i, d.edges(i)) for i in (0, 31, 32)]


def check_stale(d):
    b, e = d.b, d.e
    for reason in ('pattern', 'project', 'length', 'note', 'delete', 'cuts', 'track', 'page'):
        d.reset()
        d.tap(b.BTN_BOT)
        d.turn(1)
        if reason == 'pattern':
            e.w32(d.pm + b.PM_PLAYING, 1)
        elif reason == 'project':
            e.write(d.project + b.PROJ_NAME, b'Other\0')
        elif reason == 'length':
            d.length = 63
        elif reason == 'note':
            d.set_param(63, b.SP_NOTE, 67)  # unrelated step
        elif reason == 'delete':
            d.set_trig(0, 31, False)
        elif reason == 'cuts':
            e.write(d.save + CUT + 2, struct.pack('<H', 16380))
        elif reason == 'track':
            d.tap(b.BTN_BOT, track=1)
            d.tap(b.BTN_BOT)
        else:
            e.call(d.cfw['cfw_slicer_unlatch'])
        before = d.image()
        for addr in d.dirty:
            e.w8(addr, 0)
        d.toasts.clear()
        d.back()
        expected = 'No cut undo' if reason in ('track', 'page') else 'Source changed'
        assert d.toasts == [expected], (reason, d.toasts)
        assert d.image() == before and not any(e.r8(a) for a in d.dirty), reason
        assert d.undos() == ['Slice'], reason


def check_gestures(d):
    b, e = d.b, d.e
    d.reset()
    d.tap(b.BTN_BOT)
    d.turn(1)
    first = d.image()
    e.w32(d.fw['fw_millis'], 34500)
    d.turn(1)
    second = d.image()
    assert first != second and d.undos() == ['Slice', 'Slice']
    d.held = 1
    d.toasts.clear()
    d.back()
    assert d.toasts == ['Release steps'], d.toasts
    assert d.image() == second
    d.held = 0
    d.back()
    assert d.image() == first
    d.toasts.clear()
    d.back()
    assert d.toasts == ['No cut undo'] and d.image() == first
    d.turn(1)
    assert d.undos() == ['Slice'] * 3  # a fresh gesture even with the same timestamp
    d.back()
    assert d.image() == first


def check_place(d):
    b = d.b
    d.reset()
    before = d.image()
    d.turn(1)
    after = d.image()
    d.tap(b.BTN_BOT, True)
    d.back()  # close PLACE before undoing cuts
    assert d.image() == after and not d.undos()
    d.back()
    assert d.image() == before
    d.turn(1)
    d.tap(b.BTN_BOT, True)
    d.tap(b.BTN_CLICK)
    assert d.undos() == ['Place']
    placed = d.image()
    assert placed[1] != before[1]
    d.back()
    assert d.image() == placed and d.undos() == ['Place']


def check_empty(d):
    d.reset()
    b = d.b
    d.length = 16
    d.set_trig(0, 0, False)  # the only active trigs, 31, 32 and 63, are outside the track length
    before = d.image()
    d.tap(b.BTN_BOT, True)
    assert d.e.call(d.cfw['cfw_slicer_state']) & 1
    d.turn(-1)  # Like the sample -> On my trigs
    d.tap(b.BTN_CLICK)
    assert d.image() == before
    assert not d.undos() and not any(d.e.r8(a) for a in d.dirty), d.undos()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('images', type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('run without -O so the assertions and gestures execute')
    failures = 0
    for profile in (PLUS, RT, K66):
        d = Slicer(args.images, profile)
        checks = [check_offsets, check_edits, check_whole, check_unequal, check_stale, check_gestures,
                  check_place, check_unlocked, check_empty, check_noop, check_wrap]
        if profile == PLUS:
            checks.append(check_apply)
        for check in checks:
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
