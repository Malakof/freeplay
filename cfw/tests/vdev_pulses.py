#!/usr/bin/env python3
"""J18 and J62. Panel gestures, routing, occupied target, confirm and Undo.

Use --stack to exercise nested density and --repeat for contact rearming.
"""
import sys
from collections import Counter
from vdev_jam import main, link_symbol
import boards
import flows
import hle
import viewer
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_length import jack_track, JACK
from vdev_midifx import BTN_SHIFT, BTN_BACK, BTN_PLAY
from vdev_options import open_jam, set_row


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    st = d.step(8, 0)
    for k, x in [(6, 60), (0, 80), (1, 24)]:
        v.call_fn(d.vfn(st, 0x10), st, k, x)
    source = link_symbol(ppf, 'cfw_pulse_source')
    led = link_symbol(ppf, 'cfw_pulse_led')
    def live():
        return [i for i in range(16) if v.call_fn(source, d.step(8, i)) == st]
    def notes():
        return [i for i in range(64) if d.is_on(8, i)]
    def turn(knob, value, repeat=False):
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(65)
        v.inputs.touch(knob, 0)
        s.run_ms(65)
        s.knob(knob, value, after_ms=130)
        if repeat:
            assert not v.call_fn(led, 8, 0), 'preview still live after save'
            for delta in (1, -1):
                s.knob(knob, delta, after_ms=85)
                assert not v.call_fn(led, 8, 0), 'same contact reopened preview'
        v.inputs.touch(knob, 1)
        s.run_ms(50)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(85)
        print(knob, value, live(), notes(), d.texts()[-4:])
    def var(col):
        s.pad(0, 18, hold_ms=40, after_ms=220)
        s.pad(0, col, hold_ms=40, after_ms=370)
        s.pad(0, 18, hold_ms=40, after_ms=220)
    open_jam(d)
    stack = '--stack' in sys.argv[2:]
    set_row(d, 'Pulse Tools', 5 if stack else 1)
    if stack:
        assert 'Stack' in d.texts()[-16:]
        s.shot(str(work / 'stack-mode.png'))
    print(d.texts()[-8:])
    flows.close_menu(s)
    s.pad(0, 19, hold_ms=40, after_ms=180)
    turn(10, 3)
    assert live() == [0, 4, 8, 12] and notes() == [0]
    assert v.call_fn(led, 8, 0) and not v.call_fn(led, 9, 0)
    s.shot(str(work / 'pulses.png'))
    if stack:
        turn(10, 1)
        assert live() == [0, 2, 4, 8, 12] and notes() == [0]
        s.shot(str(work / 'stack-five.png'))
        turn(10, -1)
        assert live() == [0, 4, 8, 12] and notes() == [0]
    turn(11, 1)
    assert live() == [1, 5, 9, 13]
    events = []
    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5):
            events.append((4 if pkt[0] == 4 and pkt[7] else 5, pkt[6]))
    v.hook_addr(JACK, listen)
    hle.enable_audio(v)
    # The original first attack must stay silent after rotating to the right.
    s.tap(BTN_PLAY, hold_ms=35, after_ms=55)
    assert not events
    s.run_ms(1700)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=160)
    assert Counter(events) == Counter({(4, 60): 4, (5, 60): 4})
    print('PASS silent first slot and four rotated attacks with matching releases')
    turn(14, -1)
    assert live() == [0] and notes() == [0]
    turn(13, 1)
    turn(12, 1)
    turn(13, 1)
    turn(10, 3)
    turn(11, 1)
    chosen = live()
    leds = viewer.leds(v)[:16]
    print('LED', leds)
    added = [3, 6, 10] if stack else [3, 8, 13]
    assert [i for i, (r, g, b) in enumerate(leds) if g > b > r] == added
    assert leds[0][0] > leds[0][2] > leds[0][1]
    s.shot(str(work / 'rotate.png'))
    assert chosen == [0] + added and notes() == [0]
    events.clear()
    s.tap(BTN_PLAY, hold_ms=35, after_ms=180)
    turn(14, 1)
    assert live() == chosen
    s.run_ms(1150)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=160)
    print('Jack', events)
    assert Counter(events) == Counter({(4, 60): 4, (5, 60): 4})
    turn(14, 1)
    assert live() == [0]
    turn(14, 1)
    turn(13, 1)
    assert notes() == [0]
    var(1)
    assert notes() == []
    pushes = []

    def record_push(cpu):
        label = cpu.mu.reg_read(UC_ARM_REG_R1)
        pushes.append(bytes(cpu.mu.mem_read(label, 7)).split(b'\0')[0] if label else b'')

    v.hook_addr(boards.of(v).code('fw_undo_push'), record_push)
    turn(14, 1)
    assert notes() == []
    s.shot(str(work / "pulse-confirm.png"))
    repeat = "--repeat" in sys.argv[2:]
    turn(13, 1, repeat)
    s.shot(str(work / "pulse-saved.png"))
    assert notes() == chosen and all(d.param(8, i, 6) == 60 for i in chosen)
    if repeat:
        turn(13, 1)
        assert v.call_fn(led, 8, 0), 'new contact did not rearm Repeat'
        turn(14, -1)
        assert not v.call_fn(led, 8, 0) and notes() == chosen
        print('PASS one confirmation per contact and rearm')
    # This fixture opens DEVICE while setting up Jack. Back is navigation
    # inside a knob panel. The single stock Undo starts on the home screen.
    assert 'DEVICE' in d.texts()[-12:], d.texts()[-12:]
    v.eve.cmd_log.clear()  # d.texts() also includes the previous display lists
    s.tap(BTN_BACK, hold_ms=45, after_ms=250)
    assert 'NOTE' in d.texts() and 'DEVICE' not in d.texts()[-12:] and notes() == chosen, (notes(), d.texts()[-12:])
    assert pushes == [b'Pulses'], pushes
    v.inputs.button(BTN_SHIFT, 0)
    s.run_ms(70)
    s.tap(BTN_BACK, hold_ms=45, after_ms=180)
    v.inputs.button(BTN_SHIFT, 1)
    s.run_ms(90)
    assert not notes(), notes()
    print('PASS one Pulses snapshot, Back to home, one stock Undo')
    var(0)
    assert notes() == [0] and d.param(8, 0, 6) == 60
    var(1)
    assert not notes(), 'target is still occupied after selecting it again'
    print('PASS original and destination read back independently')
    return not v.stopped


if __name__ == '__main__':
    main(run)
