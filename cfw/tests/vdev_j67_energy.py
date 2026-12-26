#!/usr/bin/env python3
"""J67. Verify the Energy option and manual mutes during virtual Jack playback."""

import boards
from vdev_jam import device, link_symbol, main, midi
from vdev_line_periods import Trace, SAVE_SIZE, BTN_PLAY
from vdev_midifx import BTN_BACK, BTN_CLICK
from vdev_options import _submenu, SUB_CURSOR, row_index


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    mode = v.r32(d.ctrl + b.CTRL_STEP_MODE)
    assert mode and jam and save
    saved = bytes(v.mu.mem_read(save, SAVE_SIZE))
    for ch in range(3):
        for col in range(16):
            step = d.step(8+ch, col)
            v.call_fn(d.vfn(step, b.STEP_VT_SET_ON), step, 1)
            for key, x in [(9, ch), (10, 0), (0, 82+10*ch), (1, 24), (6, 60+ch)]:
                v.call_fn(d.vfn(step, b.STEP_VT_SET_PARAM), step, key, x)

    def goto(label):
        wanted = row_index(d, label)
        diff = wanted - v.r32(_submenu(d) + SUB_CURSOR)
        if diff:
            s.turn(diff, after_ms=85)
        assert v.r32(_submenu(d) + SUB_CURSOR) == wanted

    def tap(key):
        s.tap(key, hold_ms=35, after_ms=85)

    midi(d)
    s.pad(1, 16, hold_ms=40, after_ms=110)
    assert v.r32(mode + b.MODE_MUTE) == 1 << 9
    trace = Trace(d, ppf, jam)

    def window(name, channels):
        start = len(trace.events)
        s.run_ms(300)
        notes = {ch for _, ch, _, vel in trace.events[start:] if vel}
        print(name, sorted(notes))
        assert notes == channels
        assert v.r32(mode + b.MODE_MUTE) == 1 << 9

    tap(BTN_PLAY)
    window('MIDI 2 muted', {0, 2})
    tap(BTN_CLICK)
    goto('Jam')
    tap(BTN_CLICK)
    goto('Energy')
    tap(BTN_CLICK)
    s.turn(1, after_ms=150)
    tap(BTN_CLICK)
    window('Row 1', {0})
    s.shot(str(work / 'energy.png'))
    tap(BTN_CLICK)
    s.turn(2, after_ms=150)
    tap(BTN_CLICK)
    window('Rows 1-3', {0, 2})
    tap(BTN_CLICK)
    s.turn(-3, after_ms=150)
    tap(BTN_CLICK)
    window('Off', {0, 2})
    tap(BTN_BACK)
    tap(BTN_BACK)
    tap(BTN_PLAY)
    trace.finish(work, 'energy')
    assert bytes(v.mu.mem_read(save, SAVE_SIZE)) == saved
    print('PASS manual mute across Energy levels, paired Jack notes, settings')
    return not v.stopped


if __name__ == '__main__':
    main(run)
