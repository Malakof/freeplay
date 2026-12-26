#!/usr/bin/env python3
"""J4 quick start with a real track selection, no injected pair list."""
import os
from pathlib import Path
import sys
import tempfile

from vdev_midifx import BTN_SHIFT, BTN_BACK
from vdev_length import jack_track
from vdev_steps import select_step_mode
import viewer


def run(ppf, work):
    d = jack_track(ppf, work)
    s, vp, t = d.s, d.vp, 8
    odds, evens = list(range(0, 16, 2)), list(range(1, 16, 2))

    def notes():
        return [i for i in range(16) if d.is_on(t, i)]

    for c in odds[1:]:
        s.pad(0, c, hold_ms=50, after_ms=110)
    assert notes() == odds
    s.pad(0, 19, hold_ms=50, after_ms=200)
    s.touch(9)
    s.run_ms(300)
    pairs = vp.r32(d.sel + 4)
    count = vp.r32(pairs + 0x800)
    selected = [tuple(vp.mu.mem_read(pairs + 2*i, 2)) for i in range(min(count, 64))]
    print('Selection', count, selected[:16])
    assert count in (16, 64) and sorted(selected) == [(t, c) for c in range(count)]
    print('PASS the rightmost select pad includes all hits and gaps on the track')
    s.tap(3, after_ms=180)
    select_step_mode(d, 'Scatter Steps')
    s.tap(0, after_ms=180)
    s.knob(9, 100, after_ms=300)
    leds = viewer.leds(vp)[:16]
    print('Pad RGB', leds)
    assert [c for c, (r, g, b) in enumerate(leds) if g > b > r] == evens
    print('PASS Scatter shows all eight even steps on the panel')
    s.tap(4, after_ms=300)  # physical Save key on the Randomize page
    assert notes() == evens
    print('PASS Save commits the eight new positions')
    s.tap(BTN_BACK, after_ms=300)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(90)
    s.tap(BTN_BACK, after_ms=300)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(100)
    assert notes() == odds
    print('PASS Back followed by Shift + Back restores the eight original positions')
    print('4/4 passed')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        run(sys.argv[1], work)
