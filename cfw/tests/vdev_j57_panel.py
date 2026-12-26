#!/usr/bin/env python3
"""J57a. Edit the reference during playback, stop to arm, disable without stopping."""
import flows
import hle
from vdev_jam import device, link_symbol, main
from vdev_midifx import BTN_PLAY
from vdev_options import open_jam, set_row


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))

    def status():
        return v.r32(jam + 4076), v.mu.mem_read(jam + 1465, 1)[0]

    assert status() == (0, 0)
    open_jam(d)
    set_row(d, 'Auto Fill', 1)
    assert status() == (1, 255)
    s.run_ms(1700)
    s.shot(str(work / 'reference.png'))
    hle.enable_audio(v)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=320)
    assert status() == (1, 16), status()
    set_row(d, 'Auto Fill', 8)
    assert status() == (9, 0) and 'Stop to arm' in d.texts(), status()
    s.shot(str(work / 'stop-to-arm.png'))
    s.run_ms(480)
    assert status() == (9, 0)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=240)
    assert status() == (9, 255), status()
    s.tap(BTN_PLAY, hold_ms=35, after_ms=360)
    assert status() == (9, 16), status()
    s.shot(str(work / 'armed-midi.png'))
    set_row(d, 'Auto Fill', -9)
    assert status() == (0, 0) and 'Auto Fill Off' in d.texts(), status()
    s.shot(str(work / 'disabled.png'))
    flows.close_menu(s)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=250)
    assert status() == (0, 0) and not v.stopped
    print('PASS sample armed, change during playback, Stop to arm, MIDI restart and Off')
    return True


if __name__ == '__main__':
    main(run)
