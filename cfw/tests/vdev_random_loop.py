#!/usr/bin/env python3
"""J12. MIDI Loop Gate and Loop Velocity on an actual 16-step track."""
from vdev_jam import main, midi
from vdev_length import jack_track
from vdev_options import open_jam, set_row
from vdev_midifx import BTN_SHIFT, BTN_BACK
import flows
import struct


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    rnd = d.ctrl + 0x160
    open_jam(d)
    set_row(d, 'Random Steps', 5)
    print(d.texts()[-24:])
    flows.close_menu(s)
    cells = [d.step(8, i) for i in range(16)]
    for st in cells:
        v.call_fn(d.vfn(st, 8), st, 1)
        for k, val in [(6, 60), (0, 76), (1, 120)]:
            v.call_fn(d.vfn(st, 16), st, k, val)
    s.pad(0, 19, hold_ms=40, after_ms=150)
    assert v.r32(d.sel + 12) == 256

    # Count back from Vary using the visible MIDI types. Invert moved both
    # loops one position. Verify the panel before exercising either contour.
    midi_types = ('Vary', 'Call & Response', 'Note Length', 'Invert', 'In Scale',
                  'In Scale+', 'Scale Walk', 'Loose Timing', 'Beat Accent',
                  'Loop Velocity', 'Loop Gate')

    def choose(name):
        distance = midi_types.index(name)
        s.touch(9)
        s.run_ms(200)
        s.tap(3, after_ms=120)
        s.knob(9, 40, after_ms=150)
        s.knob(9, -distance, after_ms=220)
        labels = d.texts()
        print(labels[-12:])
        # A previous Undo toast can follow the latest type on the display.
        shown = [value for label, value in zip(labels, labels[1:]) if label == 'RANDOMIZE TYPE']
        assert shown and shown[-1] == name, labels[-12:]
        s.shot(str(work / f'loop-type-{distance}.png'))
        s.tap(0, after_ms=120)

    def preview(k, base, pct):
        v.mu.mem_write(rnd + 0x30, struct.pack('<f', pct))
        return [v.call_fn(v.r32(v.r32(rnd)), rnd, st, k, base) for st in cells]

    def read():
        return [bytes(v.mu.mem_read(st, 42)) for st in cells]

    for name, k, base in [('Loop Gate', 1, 120), ('Loop Velocity', 0, 76)]:
        choose(name)
        before = read()
        assert preview(k, base, 0) == [base]*16
        s.knob(9, 100, after_ms=200)
        values = preview(k, base, 1)
        print('contour', values)
        assert values[:11] == values[5:] and len(set(values)) >= 3 and min(values) >= 1
        for seed in range(10):
            v.w32(rnd + 16, seed)
            assert preview(k, base, 1) == values
        assert read() == before
        s.tap(4, after_ms=250)
        assert [d.param(8, i, k) for i in range(16)] == values
        s.tap(BTN_BACK, after_ms=160)
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(100)
        s.tap(BTN_BACK, after_ms=250)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(120)
        assert read() == before
        print('PASS zero, five steps, ten passes, preview, Save and Undo', k)
    open_jam(d)
    set_row(d, 'Vel Pattern', 1)
    flows.close_menu(s)
    choose('Loop Velocity')
    assert preview(0, 76, 1) != values
    v.w32(rnd + 0x30, 0)
    s.tap(BTN_BACK, after_ms=150)
    midi(d)
    s.pad(0, 19, hold_ms=40, after_ms=120)
    widget = {'playplus-1.3.0': 0x2001dc78, 'play-1.6.0-rt': 0x2000e49c, 'play-1.6.0-k66': 0x20001f30}
    s.touch(9)
    s.run_ms(240)
    s.tap(3, after_ms=160)
    for delta, name in [(40, b'Vary'), (-1, b'Start Scatter'), (-7, b'Beat Accent')]:
        s.knob(9, delta, after_ms=240)
        title = bytes(v.mu.mem_read(widget[v.profile['name']] + 33,33)).split(b'\0')[0]
        print('sample',title)
        assert title == name
    print('PASS new letter and both sample positions')
    print('15/15 passed')
    return True


if __name__ == '__main__':
    main(run)
