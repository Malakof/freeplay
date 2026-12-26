#!/usr/bin/env python3
"""C24 Slicer. Check held and latched trigs using linked ARM handlers.

python3 cfw/tests/test_jam_slicer_held.py BUILD_ROOT
The panel complement is vdev_slicer.py with no optional mode switches.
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


if __name__ == '__main__':
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
