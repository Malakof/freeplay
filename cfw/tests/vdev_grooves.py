#!/usr/bin/env python3
"""J5. Drive Randomize, compare the live callback with Save, then undo."""
import os
from pathlib import Path
import struct
import sys
import tempfile

from vdev_midifx import BTN_BACK, BTN_SHIFT
from vdev_length import jack_track
from vdev_scale import TSC, NAMES
from vdev_sliceview import link_symbol


def run(ppf, work):
    d = jack_track(ppf, work)
    s, vp = d.s, d.vp
    rnd, pairs = d.ctrl + 0x160, vp.r32(d.sel + 4)
    save = vp.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    major = next(i for i in range(39) if bytes(vp.mu.mem_read(vp.r32(NAMES + 4*i), 5)).lower() == b'major')
    widget = {'playplus-1.3.0': 0x2001dc78, 'play-1.6.0-rt': 0x2000e49c, 'play-1.6.0-k66': 0x20001f30}
    cells = [(t, c) for t in (0, 8) for c in range(16)]
    steps = [d.step(*cell) for cell in cells]
    results = []

    def check(title, ok, info=None):
        results.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + title, '' if ok else info, flush=True)

    def read():
        return [bytes(vp.mu.mem_read(st, 42)) for st in steps]

    for t in (0, 8):
        vp.mu.mem_write(save + TSC + t, bytes([major + 1]))
        vp.mu.mem_write(save + TSC + 16 + t, bytes([1]))
    for c in range(1, 6):
        s.pad(0, c, hold_ms=40, after_ms=90)
    s.pad(0, 19, hold_ms=40, after_ms=240)
    for distance, name, param in [(6, 'Beat Accent', 0), (5, 'Loose Timing', 20), (4, 'Scale Walk', 6)]:
        s.touch(9)
        s.run_ms(320)
        s.tap(3, after_ms=200)
        s.knob(9, 40, after_ms=250)
        s.knob(9, -distance, after_ms=300)
        title = bytes(vp.mu.mem_read(widget[vp.profile['name']] + 0x21, 33)).split(b'\0')[0]
        check('panel selects ' + name, title == name.encode(), title)
        s.shot(str(work / (name.lower().replace(' ', '-') + '.png')))
        s.tap(0, after_ms=180)
        original = read()
        s.knob(9, 100, after_ms=220)
        vp.w32(rnd + 0x10, 7023)
        s.tap(4, after_ms=300)
        check(name + ' panel Save changes the selection', read() != original)
        s.tap(BTN_BACK, after_ms=300)
        vp.inputs.button(BTN_SHIFT, 0)
        s.run_ms(100)
        s.tap(BTN_BACK, after_ms=300)
        vp.inputs.button(BTN_SHIFT, 1)
        s.run_ms(120)
        check(name + ' Undo restores every byte', read() == original)
    for st, (t, c) in zip(steps, cells):
        vp.call_fn(d.vfn(st, 8), st, int(c != 13))
        for param, value in [(0, 80 if t else 6000), (6, 0 if c == 14 and t else 60), (20, 0)]:
            vp.call_fn(d.vfn(st, 0x10), st, param, value)
        if c == 15:
            vp.mu.mem_write(st + 41, bytes([vp.mu.mem_read(st + 41, 1)[0] | 16]))
    choose = link_symbol(ppf, 'cfw_rnd_step')
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    pv = vp.r32(d.sel + 0x5c)
    for distance, name, param in [(6, 'Beat Accent', 0), (5, 'Loose Timing', 20), (4, 'Scale Walk', 6)]:
        vp.call_fn(choose, rnd, 40)
        vp.call_fn(choose, rnd, -distance)
        original = read()
        # Unordered selection. Column 12 is not selected.
        selected = [(t, c) for t, c in reversed(cells) if c != 12]
        vp.mu.mem_write(pairs, b''.join(bytes(cell) for cell in selected))
        vp.w32(pairs + 0x800, len(selected))
        before = [d.param(t, c, param) or 0 for t, c in cells]
        for pct in (0, 25, 50, 100):
            vp.w32(rnd + 0x10, 7023)
            vp.mu.mem_write(rnd + 0x30, struct.pack('<f', pct / 100))
            values = [vp.call_fn(vp.r32(vp.r32(rnd)), rnd, st, param, v) for st, v in zip(steps, before)]
            values = [(v + 32768) % 65536 - 32768 for v in values]
            protected = [12, 13, 15, 28, 29, 30, 31]
            check(f'{name} {pct}%, protected and zero', all(values[i] == before[i] for i in protected)
                  and (pct or values == before), values)
            if pct == 100:
                for t in (0, 8):
                    row = values[t*2:t*2+12]
                    if param == 0:
                        ok = all(v > before[t*2] for v in row[::4]) and min(row) < before[t*2]
                    elif param == 20:
                        ok = -4 <= min(row) < 0 < max(row) <= 4 and 0 not in row
                    else:
                        ok = row[0] == 60 and len(set(row)) > 1 and all(
                            abs(v-60) <= 7 and v % 12 in (0, 2, 4, 5, 7, 9, 11) for v in row)
                    check(f'{name} track {t+1}, musical bounds', ok, row)
        check(name + ' non-destructive preview', read() == original)
        vp.call_fn(apply, rnd, pv)
        actual = [d.param(t, c, param) or 0 for t, c in cells]
        check(name + ' Save matches preview', actual == values and not vp.r32(rnd + 0x30), (actual, values))
    print(f'{sum(results)}/{len(results)} passed')
    return all(results)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        raise SystemExit(0 if run(sys.argv[1], work) else 1)
