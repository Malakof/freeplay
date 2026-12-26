#!/usr/bin/env python3
"""J58. Real knob, Randomize Save and Shift + Back / Perform on one track."""
import struct
import sys
from unicorn.arm_const import UC_ARM_REG_SP
from vdev_jam import device, main
from vdev_length import jack_track
from vdev_midifx import BTN_SHIFT, BTN_BACK


def run(ppf, work):
    midi = '--midi' in sys.argv
    d = jack_track(ppf, work) if midi else device(ppf, work)
    s, v = d.s, d.vp
    rnd = d.ctrl + 0x160
    t = 8 if midi else 0
    if not midi:
        s.pad(0, 0, hold_ms=40, after_ms=150)
    cells = [d.step(t, i) for i in range(16)]
    notes = tuple([48, 48, 55, 60] * 4)
    for i, st in enumerate(cells):
        v.call_fn(d.vfn(st, 8), st, 1)
        for k, value in [(6, notes[i]), (0, 80 if midi else 6400), (20, i % 4)]:
            v.call_fn(d.vfn(st, 16), st, k, value)
        if midi:
            v.call_fn(d.vfn(st, 16), st, 10, 0)
    s.pad(0, 19, hold_ms=40, after_ms=150)
    pairs = v.r32(d.sel + 4)
    count = v.r32(pairs + 0x800)
    print('selection', t, count, sorted(set(v.mu.mem_read(pairs, count * 2)[::2])))
    widget = {'playplus-1.3.0': 0x2001dc78, 'play-1.6.0-rt': 0x2000e49c, 'play-1.6.0-k66': 0x20001f30}

    def stored():
        return tuple(d.param(t, i, 6) for i in range(16))

    def preview():
        v.w32((v.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        row = tuple(v.call_fn(v.r32(v.r32(rnd)), rnd, st, 6, old) for old, st in zip(notes, cells))
        print('preview', v.r32(rnd + 16), struct.unpack('<f', v.mu.mem_read(rnd + 48, 4))[0], row)
        return row

    def shifted(button):
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(90)
        s.tap(button, after_ms=230)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(140)

    s.touch(9)
    s.run_ms(200)
    s.tap(3, after_ms=120)
    s.knob(9, 40, after_ms=260)
    name = bytes(v.mu.mem_read(widget[v.profile['name']] + 33, 33)).split(b'\0')[0]
    print('name', name, d.texts()[-10:])
    s.shot(str(work / 'vary-type.png'))
    assert name == b'Vary' and preview() == notes
    s.tap(0, after_ms=120)
    s.knob(9, 100, after_ms=240)
    first = preview()
    s.shot(str(work / 'vary-a.png'))
    assert first != notes and stored() == notes
    s.tap(3, after_ms=140)
    s.knob(9, 1, after_ms=230)
    second = preview()
    assert second not in (first, notes) and stored() == notes
    s.tap(0, after_ms=140)
    s.knob(9, -100, after_ms=230)
    assert preview() == notes and stored() == notes
    s.knob(9, 100, after_ms=260)
    proposal = preview()
    print('same draw after 0', proposal == second)
    assert proposal == second and proposal != notes and stored() == notes
    s.tap(4, after_ms=310)
    print('stored', stored())
    assert stored() == proposal
    s.tap(BTN_BACK, after_ms=180)
    shifted(BTN_BACK)
    assert stored() == notes, stored()
    shifted(9)
    assert stored() == proposal, stored()
    print('PASS knob, next draw, zero, Save, Undo, Redo', t)
    return not v.stopped


if __name__ == '__main__':
    main(run)
