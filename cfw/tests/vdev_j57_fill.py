#!/usr/bin/env python3
"""Fourth-pass Fill: panel, sample gates, Jack, manual override and Hits Mirror.

Run with a clean clone of the matching virtual boot. No card writes outside
VPLAY_DIR. The short fixture deliberately puts every track on a one-step loop.
"""
from collections import Counter
import sys

import boards
import flows
import hle
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_jam import device, jack, link_symbol, main, midi
from vdev_midifx import BTN_PLAY, BTN_SHIFT, PLAY, STOCK_HANDLER
from vdev_options import open_jam, row_index, set_row


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    buf = v.r32(jam)

    def state():
        return bytes(v.mu.mem_read(jam + 1464, 4))

    def gate(t, value):
        # layout.h and jam_chord.c: change only the spare Chance fields.
        st = d.step(t, 0)
        code = 0x1f000 + value
        v.mu.mem_write(st + 37, bytes([code & 255]))
        v.mu.mem_write(st + 40, bytes([(v.mu.mem_read(st + 40, 1)[0] & 31) | ((code >> 3) & 224),
                                      (v.mu.mem_read(st + 41, 1)[0] & 144) | ((code >> 11) & 15) | ((code >> 10) & 96)]))
        assert v.call_fn(link_symbol(ppf, 'cfw_gate_of'), st) == value and d.is_on(t, 0)

    assert v.r32(jam + 4076) == 0 and not state()[1]
    s.pad(0, 0, hold_ms=40, after_ms=150)
    gate(0, 3)
    midi(d)
    for row, note in enumerate((48, 55, 72)):
        jack(d, row, note)
        st = d.step(8 + row, 0)
        v.call_fn(d.vfn(st, 0x10), st, 0, 80)
    gate(8, 3)
    gate(9, 4)
    if '--phrase' in sys.argv:
        # Keep the sample reference at 16, put MIDI 1 on a 15-step cycle.
        # Move its Fill hit to step 13. It lands on rank 57 (zero-based)
        # after the manual release, before the next 16-step boundary.
        track = v.call_fn(d.vfn(buf, 0), buf, 8)
        v.w32(track + (0xc0 if PLAY else 0xcc), 15)
        assert v.call_fn(d.vfn(track, b.TRACK_VT_LEN), track) == 15
        src, dst = d.step(8, 0), d.step(8, 12)
        v.mu.mem_write(dst, bytes(v.mu.mem_read(src, b.BUF_STEP_SIZE)))
        v.call_fn(d.vfn(src, 8), src, 0)
        assert d.is_on(8, 12) and v.call_fn(link_symbol(ppf, 'cfw_gate_of'), dst) == 3
        v.w32(jam + 4076, 1)
        s.run_ms(100)
        assert state()[1] == 255
        held = []

        def observe(cpu):
            pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
            if pkt[0] in (4, 5) and pkt[6] == 48:
                held.append((cpu.audio_blocks, pkt[0], state()))

        v.hook_addr(STOCK_HANDLER, observe)
        hle.enable_audio(v)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=6200)
        assert state()[1:] == bytes([16, 255, 255]), state()
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(65)
        v.inputs.touch(4, 0)
        s.run_ms(140)
        assert state()[0] and 'Fill held' in d.texts()
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(200)
        assert state()[0] and not held
        v.inputs.touch(4, 1)
        s.run_ms(160)
        assert state() == bytes([0, 16, 255, 255]), state()
        s.shot(str(work / 'fill-released-phrase.png'))
        assert 'Fill released' in d.texts() and 'Fill off' not in d.texts()
        released = v.audio_blocks
        s.run_ms(1530)
        assert state() == bytes([0, 16, 0, 0]), state()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
        print('manual ends at', released, 'Jack', held)
        assert [k for _, k, _ in held] == [4, 5] and held[0][0] > released
        assert held[0][2] == bytes([0, 16, 255, 255])
        print('PASS 15 against 16, automatic gate survives the manual release')
        return not v.stopped

    for t in range(16):
        track = v.call_fn(d.vfn(buf, 0), buf, t)
        v.w32(track + (0xc0 if PLAY else 0xcc), 1)
        assert v.call_fn(d.vfn(track, b.TRACK_VT_LEN), track) == 1
    # Hits Mirror on MIDI 3, Push 3 and Rise 5.
    for offset, value in [(1472, 3), (1476, 2), (1480, 1), (1484, 1)]:
        v.w32(jam + offset, value)

    def original():
        return [bytes(v.mu.mem_read(d.step(t, 0), b.BUF_STEP_SIZE)) for t in (0, 8, 9, 10)]

    baseline = original()
    saved = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    settings = bytes(v.mu.mem_read(saved, 2376))
    if '--panel' in sys.argv:
        open_jam(d)
        assert row_index(d, 'Auto Fill') == 18
        set_row(d, 'Auto Fill', 16)
        assert v.r32(jam + 4076) == 16 and 'Fill on turn 4' in d.texts()
        s.shot(str(work / 'auto-fill.png'))
        set_row(d, 'Auto Fill', -16)
        assert not v.r32(jam + 4076) and 'Auto Fill Off' in d.texts()
        set_row(d, 'Auto Fill', 1)
        s.shot(str(work / 'auto-fill-sample.png'))
        flows.close_menu(s)
    else:
        v.w32(jam + 4076, 1)
        s.run_ms(100)

    assert state()[1] == 255 and v.r32(jam + 4076) == 1, state()
    events, samples, turns = [], [], []
    manual = set()
    reverse = '--release' in sys.argv
    gesture = reverse or '--manual' in sys.argv
    ref = d.step(0, 0)

    def before(cpu):
        if cpu.mu.reg_read(UC_ARM_REG_R0) == ref:
            if gesture:
                if state()[0]:
                    manual.add(len(turns))
            else:
                # Inject the momentary contact at a precise grid boundary.
                cpu.mu.mem_write(jam + 1464, bytes([len(turns) in manual]))
            turns.append((cpu.audio_blocks, state()))

    def stock(cpu):
        if cpu.mu.reg_read(UC_ARM_REG_R0) == ref:
            samples.append(len(turns) - 1)

    def hear(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5):
            events.append((4 if pkt[0] == 4 and pkt[7] else 5, pkt[6], pkt[7]))

    v.hook_addr(link_symbol(ppf, 'cfw_trigger_grid'), before)
    v.hook_addr(b.code('fw_trigger_step'), stock)
    v.hook_addr(STOCK_HANDLER, hear)
    hle.enable_audio(v)
    cases = [(True, ())] if gesture else [(True, ()), (True, (1, 2, 6, 7)), (False, (1,))]
    for auto, contact in cases:
        if not auto:
            v.w32(jam + 4076, 0)
            v.mu.mem_write(jam + 1465, b'\0')
        events.clear()
        samples.clear()
        turns.clear()
        manual = set(contact)
        if gesture:
            s.tap(BTN_PLAY, hold_ms=35, after_ms=110)
            v.inputs.button(BTN_SHIFT, 0)
            s.run_ms(65)
            v.inputs.touch(4, 0)
            s.run_ms(110)
            assert state()[0] and 'Fill held' in d.texts()
            s.shot(str(work / 'fill-held.png'))
            # Release Chance inside the automatic fourth pass (375–500 ms).
            # Exercise both contact orders. The manual message must not imply
            # that the automatic gates on all other rows have been disabled.
            if not reverse:
                v.inputs.button(BTN_SHIFT, 1)
            s.run_ms(110)
            assert state()[0] and state()[2:] == b'\xff\xff', state()
            first = len(d.texts())
            v.inputs.touch(4, 1)
            s.run_ms(35)
            assert not state()[0] and state()[2:] == b'\xff\xff', state()
            if reverse:
                v.inputs.button(BTN_SHIFT, 1)
            s.run_ms(125)
            shown = d.texts()[first:]
            print('release messages', [t for t in shown if 'Fill' in t or 'released' in t])
            s.shot(str(work / 'fill-released.png'))
            assert 'Fill released' in shown and 'Fill off' not in shown
            s.run_ms(530)
            assert not state()[0] and 0 not in manual and 7 not in manual
            assert 3 in manual and any(i < 3 for i in manual), manual
            print('PASS physical Shift + Chance over turn 4', sorted(manual))
        else:
            s.tap(BTN_PLAY, hold_ms=35, after_ms=1050)
        print('Running', auto, contact, turns, state(), events, samples, flush=True)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=240)
        assert not v.stopped and len(turns) >= 8
        notes = [(n, v) for k, n, v in events if k == 4]
        want, hits = [], []
        for i in range(len(turns)):
            fill = (auto and i % 4 == 3) or i in manual
            if fill:
                hits.append(i)
            sign = -1 if fill else 1
            want.extend([(48 if fill else 55, 80), (72 + sign * (0, 1, 2, -1, 0)[i % 5],
                                                   80 + sign * (24, -12, 0)[i % 3])])
        assert notes == want and hits == samples, (notes, want, hits, samples)
        assert Counter(n for k, n, _ in events if k == 5) == Counter(n for n, _ in notes)
        assert state()[1] == (255 if auto else 0), state()
        assert original() == baseline
        assert bytes(v.mu.mem_read(saved, 2376)) == settings
        print('PASS sample and MIDI gates, mirror, releases, phase, settings', auto, contact)
    return True


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) < 2 or sys.argv[2:] not in ([], ['--panel'], ['--manual'], ['--release'], ['--phrase']):
        raise SystemExit('Run without -O: vdev_j57_fill.py IMAGE.ppf [--panel|--manual|--release|--phrase]')
    main(run)
