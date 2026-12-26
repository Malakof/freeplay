#!/usr/bin/env python3
"""J49. Use the actual menu and panel with the USB driver captured."""
from unittest.mock import patch
from vdev_jam import main, device
from vdev_midi_overlap import Midi, USB, ON, OFF
from vdev_j38_send import select
from vdev_midifx import BTN_BACK, BTN_CLICK


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    with patch('vdev_midi_overlap.device', return_value=d):
        m = Midi(ppf, work)
    m.msg(USB, ON, 61, 90)
    m.msg(USB, OFF, 61, 0)
    m.expect((USB, ON, 61), (USB, OFF, 61))

    def tap(key):
        v.eve.cmd_log.clear()
        s.tap(key, hold_ms=35, after_ms=150)

    tap(BTN_CLICK)
    select(d, 'Jam')
    tap(BTN_CLICK)
    select(d, 'USB Grid')
    tap(BTN_CLICK)
    s.turn(1, after_ms=130)
    tap(BTN_CLICK)
    print('Menu', d.texts()[-10:])
    s.run_ms(1800)  # Let the Perform hint clear the selected row.
    assert d.menu_is_open()
    s.shot(str(work / 'j49-grid.png'))
    tap(BTN_BACK)
    tap(BTN_BACK)
    ch = ('usb', 15)
    assert all(ev[0] != ch for ev in m.events)
    tap(9)
    print('Armed', d.texts()[-10:], m.events)
    assert (ch, 6, 118) in m.events
    v.inputs.pad(7, 15, 0)
    s.run_ms(125)
    s.knob(1, 2, after_ms=140)
    tap(9)
    v.inputs.pad(7, 15, 1)
    s.run_ms(150)
    events = [ev for ev in m.events if ev != (ch, 6, 119)]
    print('Exit', d.texts()[-10:], events)
    assert events[:2] == [(ch, 6, 118), (ch, ON, 127)]
    assert events[-2:] == [(ch, OFF, 127), (ch, 6, 118)]
    assert events[2:-2] and set(events[2:-2]) == {(ch, 6, 2)}
    assert (ch, 6, 119) in m.events
    return not v.stopped


if __name__ == '__main__':
    main(run)
