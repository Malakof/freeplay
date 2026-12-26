#!/usr/bin/env python3
"""J58. Real Jack attacks and Save on a running transport, then Undo and Redo."""
from collections import Counter
import struct
import sys
import hle
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_jam import main
from vdev_length import jack_track, JACK
from vdev_scale import TSC, NAMES
from vdev_jam import link_symbol
from vdev_midifx import PLAY, BTN_SHIFT, BTN_BACK, BTN_BOT, BTN_PLAY


def run(ppf, work):
    d = jack_track(ppf, work)
    v, s = d.vp, d.s
    rnd, pairs = d.ctrl + 0x160, v.r32(d.sel + 4)
    # Set the free entry device too. The held edit in jack_track only sets
    # step one. Drain manual auditions before listening to the transport.
    s.knob(2, -40, after_ms=150)
    hle.enable_audio(v)
    for i in [1, 2, 3]:
        s.knob(1, 2, after_ms=100)
        s.pad(0, i, hold_ms=45, after_ms=110)
    sustained = '--long' in sys.argv
    size = 16 if sustained else 4
    if sustained:
        # Same Jack route and explicit no-chord lock on all sixteen steps.
        for i in range(size):
            st = d.step(8, i)
            v.call_fn(d.vfn(st, 8), st, 1)
            for field, value in ((6, 48+i), (1, 240), (9, 0), (10, 0), (0, 96)):
                v.call_fn(d.vfn(st, 16), st, field, value)
        assert all(d.param(8, i, 1) == 240 for i in range(size))
    filtered = '--filter' in sys.argv
    chromatic = (61, 63, 66, 68)  # all one semitone below a C major scale tone
    if filtered:
        assert not sustained
        for i, n in enumerate(chromatic):
            st = d.step(8, i)
            v.call_fn(d.vfn(st, 16), st, 6, n)
        ms = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
        major = next(i for i in range(39) if bytes(v.mu.mem_read(v.r32(NAMES + 4*i), 5)).lower() == b'major')
        v.mu.mem_write(ms + TSC + 8, bytes([major + 1]))
        v.mu.mem_write(ms + TSC + 16 + 8, bytes([1]))
        filt = v.r32(v.profile['app'] + (0x2e60 if PLAY else 0x4430)) + 0x1f8
        v.mu.mem_write(filt, bytes([1]))
    s.pad(0, 19, hold_ms=40, after_ms=200)

    def stored():
        return tuple(d.param(8, i, 6) for i in range(size))

    def preview():
        return tuple(v.call_fn(v.r32(v.r32(rnd)), rnd, d.step(8, i), 6, n)
                     for i, n in enumerate(stored()))

    def shifted(button):
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(90)
        s.tap(button, hold_ms=55, after_ms=160)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(145)

    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5) and not pkt[4]:
            events.append((pkt[6], 1 if pkt[0] == 4 and pkt[7] else -1))

    events = []
    original = stored()
    routes = [d.param(8, i, 9) for i in range(size)]
    print('Jack routes', routes, 'notes', original)
    assert routes == [0] * size
    expected = tuple(range(48, 64)) if sustained else (60, 62, 64, 66)
    assert original == (chromatic if filtered else expected)
    assert all(d.param(8, i, 10) == 0 for i in range(size))
    s.touch(9)
    s.run_ms(240)
    s.tap(BTN_BOT, after_ms=120)
    s.knob(9, 40, after_ms=260)
    s.tap(0, after_ms=120)
    s.knob(9, 100, after_ms=260)
    a = preview()
    assert a != original and stored() == original
    if '--reroll' in sys.argv:
        before = v.r32(rnd+16)
        shifted(4)
        after = v.r32(rnd+16)
        print('Shift + Save', before, after, 'selection', v.r32(pairs+0x800),
              'amount', v.r32(rnd+48), 'before', a, 'after', preview(), 'stored', stored())
        s.shot(str(work / 'shift-save.png'))
        assert stored() == original and before != after and a != preview()
        assert v.r32(pairs+0x800) == 64 and v.r32(rnd+48) == 0x3f800000
        a = preview()
    s.run_ms(480)
    v.hook_addr(JACK, listen)
    if sustained:
        def playing(label):
            active = sum(delta for _, delta in events)
            print(label, 'held', active, 'total', len(events))
            assert active > 0
        s.tap(BTN_PLAY, hold_ms=35, after_ms=205)
        early = tuple(n for n, delta in events if delta > 0)
        assert early and early == a[:len(early)]
        playing('reroll')
        seed = v.r32(rnd + 16)
        shifted(4)
        assert seed != v.r32(rnd + 16) and preview() != a and stored() == original
        playing('zero')
        s.knob(9, -100, after_ms=210)
        # The stock float can retain a small rounding residual at 0%.
        dose = struct.unpack('<f', v.mu.mem_read(rnd + 48, 4))[0]
        print('zero amount', dose, 'plan', preview(), 'stored', stored())
        assert 0 <= dose < 0.005 and preview() == stored() == original
        s.knob(9, 100, after_ms=220)
        heard = preview()
        assert heard != original
        playing('Save')
    else:
        s.tap(BTN_PLAY, hold_ms=35, after_ms=540)
        heard = tuple(n for n, delta in events if delta > 0)
        print('Jack', heard, 'plan', a, 'stored', stored())
        assert stored() == original
        if filtered:
            assert set(a) <= set(chromatic)
            assert heard == tuple(n + 1 for n in a), (heard, a)
            assert heard != tuple(n + 1 for n in original)
        else:
            assert heard == a
        s.shot(str(work / 'vary-live.png'))
    s.tap(4, hold_ms=45, after_ms=180)
    committed = a if filtered else heard
    assert stored() == committed and not v.r32(rnd+48), (committed, stored())
    if sustained:
        s.run_ms(2150)
        print('attacks and releases before Stop', len(events))
        assert sum(delta > 0 for _, delta in events) >= 24
    s.tap(BTN_PLAY, hold_ms=35, after_ms=650)
    counts = Counter()
    for note, delta in events:
        counts[note] += delta
        assert counts[note] >= 0
    assert not any(counts.values()), counts
    if filtered:
        events.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=540)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=260)
        assert tuple(n for n, delta in events if delta > 0) == heard
        assert Counter(n for n, delta in events if delta < 0) == Counter(heard)
        print('PASS C major after Vary, written before filter, identical Jack replay', stored(), heard)
    s.tap(BTN_BACK, after_ms=190)
    shifted(BTN_BACK)
    assert stored() == original
    shifted(9)
    assert stored() == committed
    print('PASS Jack preview, Save during playback, matched releases, Undo and Redo')
    return not v.stopped


if __name__ == '__main__':
    main(run)
