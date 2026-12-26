#!/usr/bin/env python3
"""Jam Slicer. Check held and latched trigs using linked ARM handlers.

python3 cfw/tests/test_jam_slicer_held.py BUILD_ROOT
Run vdev_slicer.py both with and without --mixed for the panel checks.
"""
import hashlib
from pathlib import Path
import struct
import sys

from test_j32_cuts import Slicer, CUT, MAX, PLUS, RT, K66


def check(root, profile):
    image = root / (PLUS if profile == PLUS else K66) / ('PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf')
    print(profile, root.name, hashlib.sha256(image.read_bytes()).hexdigest())
    d = Slicer(root, profile)
    e, b = d.e, d.b
    ctrl = d.app + b.APP_CTRL
    sel = ctrl + b.CTRL_SEL
    # Leave the synthetic app and project intact. Use valid SRAM on all boards.
    mode, pairs = 0x2001c000, 0x2001d000
    e.w32(ctrl + b.CTRL_MODE, mode)
    e.w32(mode, b.sym('fw_step_mode_vt'))
    e.w32(ctrl + b.CTRL_TRACK_PAGE, 1)
    e.w32(sel + b.SEL_PAIRS, pairs)
    e.w32(sel + b.SEL_TRACKS, 0)
    del e.stubs[d.cfw['cfw_held_steps'] & ~1]  # exercise the actual held_scan
    e.stub(d.cfw['cfw_mod_reader'], lambda *_: 0)  # no voice in this fixture

    def pad(index, shift=False):
        assert d.event(b.IN_PAD, index, b.IN_PRESS, shift)
        assert d.event(b.IN_PAD, index, b.IN_RELEASE)
        assert not e.call(d.cfw['cfw_slicer_state']) & 4

    # A whole-sample trig has the same end as the last slice. When the cut
    # is early it must still get the selected first slice on the first turn.
    e.write(d.save + CUT, struct.pack('<HH', 2, 8000))
    d.set_param(31, b.SP_START, 0)
    e.w32(mode + b.MODE_PRESSED, 1 << 15)
    d.turn(1)
    assert d.edges(31) == (0, 8000) and e.r8(mode + b.MODE_HELD_EDITED)
    assert d.undos() == ['Slice']
    e.w32(d.fw['fw_millis'], 35000)
    e.w8(mode + b.MODE_HELD_EDITED, 0)
    d.turn(-1)
    assert d.edges(31) == (0, 8000) and d.undos() == ['Slice']
    assert e.r8(mode + b.MODE_HELD_EDITED)
    d.turn(1)
    assert d.edges(31) == (8000, MAX) and d.undos() == ['Slice', 'Slice']

    # No placement or cut split during the hold.
    before = d.image(), d.undos()
    d.tap(b.BTN_BOT, True)
    d.tap(b.BTN_CLICK)
    assert d.toasts.pop() == 'Release steps' and (d.image(), d.undos()) == before
    d.tap(b.BTN_BACK)
    d.tap(b.BTN_BOT)
    d.tap(b.BTN_CLICK)
    assert d.toasts.pop() == 'Release steps' and (d.image(), d.undos()) == before
    d.tap(b.BTN_TOP)

    # After releasing the step, latch only step 31. Only an unmodified press
    # assigns. A whole-track selection does not count as a latched step.
    e.w32(mode + b.MODE_PRESSED, 0)
    e.write(pairs, bytes((0, 31)))
    e.w32(pairs + b.PAIRS_COUNT, 1)
    before = d.image()
    pad(0, shift=True)
    assert d.image() == before
    pad(0)
    assert d.edges(31) == (0, 8000)
    e.w32(sel + b.SEL_TRACKS, 1)
    before = d.image()
    pad(1)
    assert d.image() == before
    # No held or latched step. Pad 1 selected the second slice above.
    # A fresh whole-sample trig now follows that selection, not slice 0.
    e.w32(sel + b.SEL_TRACKS, 0)
    e.w32(pairs + b.PAIRS_COUNT, 0)
    pad(1)
    d.set_param(31, b.SP_END, MAX)
    e.w32(mode + b.MODE_PRESSED, 1 << 15)
    d.turn(1)
    assert d.edges(31) == (8000, MAX)
    print(profile, 'PASS held and latched slices, early cut, release flag, no-op Undo, PLACE and split guards')

    # Legacy trigs can already carry a nudged Start on entry.
    failures = []
    for start, direction, expected in ((0, 1, (0, 8000)), (300, 1, (0, 8000)),
                                       (7700, -1, (8000, MAX)), (8300, 1, (8000, MAX))):
        d.reset()
        e.write(d.save + CUT, struct.pack('<HH', 2, 8000))
        d.set_param(31, b.SP_START, start)
        assert d.event(b.IN_KNOB, 7, direction)
        if d.edges(31) != expected:
            failures.append(('knob', start, d.edges(31), expected))
        assert d.undos() == ['Slice'] and d.cuts() == (2, 8000)

    # A nudged whole-sample trig takes the selected middle slice. A genuine
    # middle slice with an early Start can still be recovered by its End.
    for selected, start, end, direction in ((1, 300, MAX, 1), (0, 200, 8000, -1)):
        d.reset()
        e.w32(mode + b.MODE_PRESSED, 0)
        e.write(d.save + CUT, struct.pack('<3H', 3, 500, 8000))
        pad(selected)
        d.set_param(31, b.SP_START, start)
        d.set_param(31, b.SP_END, end)
        e.w32(mode + b.MODE_PRESSED, 1 << 15)
        assert d.event(b.IN_KNOB, 7, direction)
        if d.edges(31) != (500, 8000):
            failures.append(('middle', start, d.edges(31)))
        assert d.undos() == ['Slice'] and d.cuts() == (3, 500, 8000)

    # Keep slice 8 selected. Turn slice 3 into 4 while assigning a whole
    # sample, then use a third unsliced step to read the resulting selection.
    # If both hits start on slice 3, that third step must get slice 4.
    for first, second, whole in ((0, 31, True), (31, 0, True), (0, 31, False)):
        d.reset()
        e.w32(mode + b.MODE_PRESSED, 0)
        e.w32(pairs + b.PAIRS_COUNT, 0)
        cuts = (8, *range(4096, MAX, 4096))
        e.write(d.save + CUT, struct.pack('<8H', *cuts))
        pad(7)
        initial = (0, MAX) if whole else (8192, 12288)
        expected = (28672, MAX) if whole else (12288, 16384)
        for i, a, z in ((0, 8192, 12288), (31, *initial), (32, 0, 0)):
            d.set_param(i, b.SP_START, a)
            d.set_param(i, b.SP_END, z)
        e.write(pairs, bytes((0, first, 0, second)))
        e.w32(pairs + b.PAIRS_COUNT, 2)
        d.turn(1)
        assert d.edges(0) == (12288, 16384) and d.edges(32) == (0, 0)
        assert d.undos() == ['Slice']
        e.write(pairs, bytes((0, 32)))
        e.w32(pairs + b.PAIRS_COUNT, 1)
        d.turn(1)
        if d.edges(31) != expected or d.edges(32) != expected:
            failures.append(('group', first, second, expected, d.edges(31), d.edges(32)))
        assert d.undos() == ['Slice'] and d.cuts() == cuts
    # At the Home handoff the page dispatcher has set in_view. Inject
    # page state as in test_j35_keys and inspect the delta passed to stock.
    ram, g, ui = d.fw['cfw_ram'], 0x20028000, 0x20028700
    assert abs(g - d.P['param_offsets']) >= 4096
    e.write(g, bytes(4096))
    e.w32(g, 0x50414732)
    e.w32(g + 296, d.app)
    e.w8(g + 340, 1)
    e.w32(ram + 128, g)
    e.w32(d.app + b.APP_LISTENER + b.LISTENER_UI, ui)
    e.stub(d.cfw['cfw_view_alive'], lambda *_: 1)
    e.stub(d.cfw['cfw_param_screen'], lambda *_: ui + 256)
    e.stub(d.cfw['cfw_fill_screen'], lambda *_: 0)
    for case in ('held', 'latched', 'shift', 'track', 'none', 'one-shot', 'busy', 'other page', 'other knob'):
        d.reset()
        e.w32(mode + b.MODE_PRESSED, 0)
        e.w32(pairs + b.PAIRS_COUNT, 0)
        e.write(d.save + CUT, struct.pack('<3H', 3, 100, 500))
        pad(1)
        d.set_param(31, b.SP_START, 0)
        e.w8(g + 4, 4 if case == 'other page' else 10)  # PG_FILTER / PG_HOME
        e.w8(ram + 49, 3)  # WMODE_PAGE
        e.w8(ram + 50, int(case == 'shift'))
        e.w8(ram + 46, int(case == 'busy'))
        e.w32(sel + b.SEL_TRACKS, int(case == 'track'))
        if case in ('latched', 'track'):
            e.write(pairs, bytes((0, 31)))
            e.w32(pairs + b.PAIRS_COUNT, 1)
        elif case != 'none':
            e.w32(mode + b.MODE_PRESSED, 1 << 15)
        if case == 'one-shot':
            e.w8(d.save + 532, 0)
        before = d.image()
        delta = e.call(d.cfw['cfw_pages_filter_clamp'], 1, 6 if case == 'other knob' else 7)
        e.w8(ram + 46, 0)
        if case in ('held', 'latched'):
            if delta or d.edges(31) != (100, 500) or d.undos() != ['Slice']:
                failures.append(('Home', case, delta, d.edges(31), d.undos()))
        else:
            assert delta == 1 and d.image() == before and not d.undos(), case

    # Home follows the first held track. A single event advances one slice on
    # that track, independent of direction, stock acceleration or the second track.
    assert not e.call(d.cfw['cfw_slicer_on'], 8)
    for first, movement in ((0, -1), (1, 1), (0, 8), (1, -8)):
        d.reset()
        e.w32(mode + b.MODE_PRESSED, 0)
        e.w32(pairs + b.PAIRS_COUNT, 2)
        e.write(pairs, bytes((first, 31, 1 - first, 31)))
        cuts = struct.pack('<3H', 3, 500, 8000)
        for t in (0, 1):
            e.write(d.save + CUT + 128 * t, cuts)
            d.set_trig(t, 31)
            for k, v in ((b.SP_SAMPLE, 0), (b.SP_START, 500), (b.SP_END, 8000)):
                d.vcall(d.step(t, 31), b.STEP_VT_SET_PARAM, k, v)
        if abs(movement) == 8:  # second track in One Shot
            e.w8(d.save + 532 + 1 - first, 0)
        delta = e.call(d.cfw['cfw_pages_filter_clamp'], movement, 7)
        expected = [(500, 8000), (500, 8000)]
        expected[first] = (8000, MAX) if movement > 0 else (0, 500)
        got = [tuple(d.get_param(t, 31, k) for k in (b.SP_START, b.SP_END)) for t in (0, 1)]
        if delta or got != expected or d.undos() != ['Slice']:
            failures.append(('tracks', first, movement, delta, got, d.undos()))

    # Repeat the mixed case on an untouched turn directly from Home.
    d.reset()
    e.write(d.save + CUT, struct.pack('<3H', 3, 500, 8000))
    e.write(pairs, bytes((0, 0, 0, 31)))
    e.w32(pairs + b.PAIRS_COUNT, 2)
    d.set_param(0, b.SP_END, 500)
    d.set_param(31, b.SP_START, 0)
    delta = e.call(d.cfw['cfw_pages_filter_clamp'], 1, 7)
    if delta or d.edges(0) != (500, 8000) or d.edges(31) != (0, 500) or d.undos() != ['Slice']:
        failures.append(('Home mixed', delta, d.edges(0), d.edges(31), d.undos()))

    assert not failures, failures
    print(profile, 'PASS first knob turn, nudged slice recovery, mixed holds in both orders and grouped Undo')
    print(profile, 'PASS Home handoff, stock guards and accelerated turns across tracks')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
