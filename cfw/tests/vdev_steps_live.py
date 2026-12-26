#!/usr/bin/env python3
"""Turn Randomize and press Apply during playback on a disposable Jack phrase."""
from collections import Counter
import os
from pathlib import Path
import sys
import tempfile

from vdev_midifx import BTN_PLAY, STOCK_HANDLER
from vdev_length import jack_track
from vdev_steps import select_step_mode
from vdev_sliceview import link_symbol
from unicorn.arm_const import UC_ARM_REG_R1
import hle


def run(ppf, work):
    d = jack_track(ppf, work)
    s, vp, t = d.s, d.vp, 8
    rnd, pairs = d.ctrl + 0x160, vp.r32(d.sel + 4)
    source = link_symbol(ppf, 'cfw_step_source')
    row = [d.step(t, c) for c in range(8)]
    events = []
    results = []

    def check(title, ok, info=None):
        results.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + title, '' if ok else info, flush=True)

    def jack(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5) and pkt[4] == 0:
            events.append((bool(pkt[0] == 4 and pkt[7]), pkt[6]))

    def data():
        return [bytes(vp.mu.mem_read(st, 42)) for st in row]

    original = bytes(vp.mu.mem_read(row[0] + 4, 38))
    for c, st in enumerate(row):
        if c % 2 == 0:
            vp.mu.mem_write(st + 4, original)
            vp.call_fn(d.vfn(st, 0x10), st, 6, 60 + c)
            vp.call_fn(d.vfn(st, 0x10), st, 1, 36)
    s.pad(0, 19, hold_ms=40, after_ms=240)
    s.touch(9)
    s.run_ms(320)
    s.tap(3, after_ms=200)
    select_step_mode(d, 'Swap Steps')
    vp.hook_addr(STOCK_HANDLER, jack)
    hle.enable_audio(vp)
    for name in ('Swap', 'Scatter'):
        if name == 'Scatter':
            s.tap(3, after_ms=220)
            s.knob(9, 1, after_ms=260)
        s.tap(0, after_ms=180)
        vp.mu.mem_write(pairs, b''.join(bytes([t, c]) for c in range(8)))
        vp.w32(pairs + 0x800, 8)
        before = data()
        events.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=70)
        for turn in (70, -40, 70):
            s.knob(9, turn, after_ms=90)
        order = [row.index(vp.call_fn(source, st)) for st in row]
        check(name + ' live turns keep the original steps', before == data() and
              sum(i != v for i, v in enumerate(order)) == (4 if name == 'Swap' else 8), order)
        s.tap(4, hold_ms=50, after_ms=950)
        check(name + ' live Apply keeps the last preview', data() == [before[i] for i in order]
              and vp.r32(rnd + 0x30) == 0)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
        active = Counter()
        for start, pitch in events:
            active[pitch] += 1 if start else -1
        check(name + ' live changes leave no unmatched Note Ons', len(events) >= 4
              and not any(active.values()) and not vp.stopped, events)
    print(f'{sum(results)}/{len(results)} passed')
    return all(results)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        raise SystemExit(0 if run(sys.argv[1], work) else 1)
