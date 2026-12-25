#!/usr/bin/env python3
"""Exercise Fixed Sample in linked ARM firmware. No device, SD, or audio."""
from pathlib import Path
import sys
from test_j32_cuts import Slicer, PLUS, RT, K66, SHIFT


def check(root, profile):
    d = Slicer(root, profile)
    b, e = d.b, d.e
    view = e.alloc(32)
    e.write(view, bytes(32))
    for k in (1, 2):
        e.write(d.entries + k * b.POOL_ENTRY_SIZE, e.mu.mem_read(d.entries, b.POOL_ENTRY_SIZE))
    d.set_param(32, b.SP_SAMPLE, 1)
    # Legacy ERODE values and chance count must not turn on the extension.
    e.write(d.save + 580, bytes([0, 100, 79, 12, 45, 98, 1, 0]))
    e.w32(d.save + 1324, 128)
    assert not e.call(d.cfw['cfw_fixed_mask'], d.save)
    original = d.image()

    def event(key, turn=0):
        e.w8(d.fw['cfw_ram'] + SHIFT, int(key == b.BTN_TOP))
        assert e.call(d.cfw['cfw_fixed_input'], d.app, view, 0, b.IN_ENC if turn else b.IN_KEY,
                      key, turn or b.IN_PRESS)
        e.w8(d.fw['cfw_ram'] + SHIFT, 0)

    def preview():
        event(b.BTN_TOP)
        event(0, -1)
        assert tuple(e.mu.mem_read(view + 12, 7)) == (1, 0, 2, 0, 3, 1, 0)
        assert d.image() == original and not d.undos()

    preview()
    event(b.BTN_BACK)
    assert d.image() == original and not d.undos()
    preview()
    e.w32(d.pm + b.PM_PLAYING, 1)
    event(b.BTN_CLICK)
    assert d.image() == original and not d.undos()
    e.w32(d.pm + b.PM_PLAYING, 0)
    preview()
    e.w32(d.entries + 2 * b.POOL_ENTRY_SIZE + b.ENT_FRAMES, 0)
    event(b.BTN_CLICK)
    assert d.image() == original and not d.undos()
    e.w32(d.entries + 2 * b.POOL_ENTRY_SIZE + b.ENT_FRAMES, 128)
    preview()
    event(b.BTN_CLICK)
    assert len(d.undos()) == 1, d.undos()
    assert [d.get_param(0, i, b.SP_SAMPLE) for i in [0, 31, 32, 63]] == [2, 2, 1, 2]
    mods, steps = d.image()
    diff = [i for i, (x, y) in enumerate(zip(original[1], steps)) if x != y]
    assert len(diff) == 3, diff
    assert mods[:580] == original[0][:580] and mods[588:] == original[0][588:]
    assert mods[580:588] == bytes([254, 147, 229, 1, 0, 0, 0, 0])
    assert e.call(d.cfw['cfw_fixed_mask'], d.save) == 1
    d.set_trig(0, 4)
    d.set_param(4, b.SP_SAMPLE, 1)
    e.call(d.cfw['cfw_fixed_after'], d.app, 4, d.step(0, 4))
    assert d.get_param(0, 4, b.SP_SAMPLE) == 2
    event(b.BTN_TOP)
    event(b.BTN_BOT)
    assert len(d.undos()) == 1 and d.image()[0] != mods
    assert not d.irq_masked and not d.lock_violations and not e.r32(d.fw['fw_edit_lock_depth'])
    print('PASS', profile, 'cancel, stale, missing, apply, exception, new trig, off')


if __name__ == '__main__':
    for target in PLUS, RT, K66:
        check(Path(sys.argv[1]), target)
