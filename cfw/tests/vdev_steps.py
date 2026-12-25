#!/usr/bin/env python3
"""J4. Compare the panel, pad colours, Jack packets, applied data and Undo on any profile."""
from collections import Counter
import os
from pathlib import Path
import struct
import sys
import tempfile

from vdev_midifx import BTN_SHIFT, BTN_BACK, BTN_PLAY, STOCK_HANDLER, SCRATCH
from vdev_length import jack_track
from vdev_sliceview import link_symbol
from unicorn.arm_const import UC_ARM_REG_R1
import hle
import viewer


def select_step_mode(d, name):
    """From the first MIDI type, independent of later additions to the list."""
    d.s.knob(9, -40, after_ms=250)
    d.s.knob(9, 3 + {'Swap Steps': 10, 'Scatter Steps': 11}[name], after_ms=320)
    widget = {'playplus-1.3.0': 0x2001dc78, 'play-1.6.0-rt': 0x2000e49c, 'play-1.6.0-k66': 0x20001f30}
    title = bytes(d.vp.mu.mem_read(widget[d.vp.profile['name']] + 33, 33)).split(b'\0')[0]
    assert title == name.encode(), (name, title)
    print('PASS panel selects', name)


def run(ppf, work):
    d = jack_track(ppf, work)
    s, vp, t = d.s, d.vp, 8
    rnd, pv, pairs = d.ctrl + 0x160, vp.r32(d.sel + 0x5c), vp.r32(d.sel + 4)
    source = link_symbol(ppf, 'cfw_step_source')
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    choose = link_symbol(ppf, 'cfw_rnd_step')
    state = vp.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    tick = link_symbol(ppf, 'cfw_thin_tick')
    row = [d.step(t, c) for c in range(16)]
    cols = list(range(16))
    hits = [0, 2, 4, 6]
    checks, on, off = [], [], []

    def check(title, ok, info=None):
        checks.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + title, '' if ok else info, flush=True)

    def put(c, param, value):
        vp.call_fn(d.vfn(row[c], 0x10), row[c], param, value)

    def selection(steps):
        vp.mu.mem_write(pairs, b''.join(bytes([t, c]) for c in steps))
        vp.w32(pairs + 0x800, len(steps))

    def preview():
        return [row.index(vp.call_fn(source, st)) for st in row]

    def read():
        return [bytes(vp.mu.mem_read(st, 42)) for st in row]

    def setup(steps, pct, seed=927):
        selection(steps)
        vp.w32(rnd + 0x10, seed)
        vp.mu.mem_write(rnd + 0x30, struct.pack('<f', pct / 100))
        vp.w32(state, 0)
        vp.call_fn(tick, state, rnd)
        return preview()

    def jack(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5) and pkt[4] == 0:
            (on if pkt[0] == 4 and pkt[7] else off).append(pkt[6])

    def listen(title, expect):
        on.clear()
        off.clear()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=1450)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=200)
        check(title, on == expect and Counter(on) == Counter(off), (on, off, expect))

    # Use Jack channel 1 for every note. Select a subset with gaps in its first 8 steps.
    for c in hits:
        if c:
            s.pad(0, c, hold_ms=40, after_ms=100)
            vp.inputs.pad(0, c, 0)
            s.run_ms(100)
            s.knob(2, -40, after_ms=160)
            vp.inputs.pad(0, c, 1)
            s.run_ms(120)
        put(c, 6, 60 + c)
        put(c, 1, 24 + c)
    s.pad(0, 19, hold_ms=40, after_ms=240)
    s.touch(9)
    s.run_ms(320)
    s.tap(3, after_ms=200)
    select_step_mode(d, 'Swap Steps')
    vp.hook_addr(STOCK_HANDLER, jack)
    hle.enable_audio(vp)
    for name in ('Swap Steps', 'Scatter Steps'):
        if name == 'Scatter Steps':
            s.touch(9)
            s.run_ms(320)
            s.tap(3, after_ms=200)
            select_step_mode(d, name)
        slug = name.lower().replace(' ', '-')
        s.shot(str(work / (slug + '.png')))
        s.tap(0, after_ms=220)
        original = read()
        selection(cols[:8])
        s.knob(9, 100, after_ms=400)
        s.shot(str(work / (slug + '-preview.png')))
        order = preview()
        moved = [i for i in cols if order[i] in hits]
        want = [60 + order[i] for i in moved]
        check(name + ' moves all four notes in the selection', sorted(order) == cols and
              order[8:] == cols[8:] and all(order[i] != i for i in hits)
              and moved == (hits if name == 'Swap Steps' else [1, 3, 5, 7]), order)
        leds = viewer.leds(vp)[:8]
        check(name + ' marks exactly the destination pads', [i for i, (r, g, b) in enumerate(leds)
              if g > b > r] == moved, leds)
        listen(name + ' preview and matching Note Offs', want)
        check(name + ' preview leaves all step bytes intact', read() == original and preview() == order)
        s.tap(4, after_ms=300)
        check(name + ' Apply writes the complete plan once', read() == [original[i] for i in order]
              and preview() == cols and vp.r32(rnd + 0x30) == 0, [d.param(t, c, 6) for c in cols])
        listen(name + ' after Apply', want)
        s.tap(BTN_BACK, after_ms=300)
        vp.inputs.button(BTN_SHIFT, 0)
        s.run_ms(100)
        s.tap(BTN_BACK, after_ms=300)
        vp.inputs.button(BTN_SHIFT, 1)
        s.run_ms(120)
        check(name + ' single Undo restores every byte', read() == original,
              [(c, i) for c in cols for i in range(42) if original[c][i] != read()[c][i]][:10])

    check('no gaps, no scatter', setup(hits, 100) == cols)
    check('zero resets the map', setup(cols, 0) == cols)
    for pct, count in [(1, 1), (50, 2), (100, 4)]:
        order = setup(hits + [1, 1, 16, 64], pct)
        check(f'{pct}% with one gap moves {count} hits', sorted(order) == cols and order[1] in hits and
              sum(order[i] != i for i in hits) == count and order[8:] == cols[8:], order)
    check('same seed reproduces the order', setup(hits + [1], 100) == order)
    check('foreign, unaligned and missing steps pass through',
          all(vp.call_fn(source, a) == a for a in (row[0]+1, 0, SCRATCH)))
    vp.w32(rnd + 0x10, 928)
    check('seed change bypasses old map immediately', preview() == cols)
    vp.call_fn(choose, rnd, -1)
    check('Swap ignores singletons', setup([0, 1], 100) == cols)
    check('positive Swap selects at least two', sum(a != b for a, b in zip(setup(hits, 1), cols)) == 2)
    put(2, 6, 0)
    addr = row[4] + 41
    vp.mu.mem_write(addr, bytes([vp.mu.mem_read(addr, 1)[0] | 16]))
    vp.mu.mem_write(SCRATCH, bytes([0, 0, 0, 0, 1, 2, 0, 0]))
    vp.call_fn(link_symbol(ppf, 'cfw_cx_put'), row[0], SCRATCH)
    put(1, 6, 88)  # hidden parameter of an empty step
    order = setup(cols[:8], 100)
    check('Swap protects No Note and locks', order == [6, 1, 2, 3, 4, 5, 0] + cols[7:], order)
    vp.call_fn(choose, rnd, 1)
    order = setup(hits + [1], 100)
    check('Scatter protects No Note and locks', order[2:6] == cols[2:6] and order[1] in (0, 6), order)
    original = read()
    vp.call_fn(apply, rnd, pv)
    check('extra conditions and hidden data follow their source', read() == [original[i] for i in order])
    print(f'{sum(checks)}/{len(checks)} passed')
    return all(checks)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        raise SystemExit(0 if run(sys.argv[1], work) else 1)
