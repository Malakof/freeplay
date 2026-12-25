#!/usr/bin/env python3
"""Compare the held MIDI trig's Length on Home with stock's Note Length field."""
import os
from pathlib import Path
import sys
from vdev_length import jack_track
from vdev_midifx import BTN_BACK


def run(ppf, work):
    d = jack_track(ppf, work)
    s, vp = d.s, d.vp
    st = d.step(8, 0)
    vp.inputs.pad(0, 0, 0)
    s.run_ms(100)
    expected = {3840: '64.00', 1: '0.02', 2: '0.03', 61: '1.02', 60: '1.00',
                240: '4.00', 458: '7.63', 960: '16.00', 59: '0.98'}
    for raw, value in expected.items():
        vp.call_fn(d.vfn(st, 0x10), st, 1, raw)
        vp.eve.cmd_log.clear()
        s.touch(6, hold_ms=50, after_ms=190)
        edit = d.texts()
        if raw == 458:
            s.shot(str(work / 'note-length-page.png'))
        vp.eve.cmd_log.clear()
        s.tap(BTN_BACK, after_ms=240)
        home = d.texts()
        if raw == 458:
            s.shot(str(work / 'note-length-home.png'))
        assert d.param(8, 0, 1) == raw, raw
        assert 'NOTE LENGTH' in edit and value in edit, (raw, edit[-20:])
        assert 'LENGTH' in home and value in home, (raw, home[-20:])
        print('PASS', raw, 'ticks, both views show', value)
    vp.inputs.pad(0, 0, 1)
    print(f'{len(expected)}/{len(expected)} passed')


if __name__ == '__main__':
    work = Path(os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-note-display'))
    work.mkdir(parents=True, exist_ok=True)
    run(sys.argv[1], work)
