#!/usr/bin/env python3
"""C06. A Save freezes Vary Run. Only the next full Save may write a draw.

Use sample or midi and, optionally, --lost to omit the first release.
Observe entry to the original button handler as well as Undo and the grid.
"""
import sys

from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
from vdev_jam import main
from vdev_j60a_live import Vary


def run(ppf, work):
    rig = Vary(ppf, work, sys.argv[2])
    s, b, v = rig.s, rig.b, rig.v
    save = 4
    lost = '--lost' in sys.argv
    stock = []

    def observe(cpu):
        if cpu.mu.reg_read(UC_ARM_REG_R1) == save:
            stock.append(cpu.mu.reg_read(UC_ARM_REG_R2))

    v.hook_addr(b.code('fw_in_button'), observe)
    v.mu.ctl_flush_tb()

    def edge(key, state, gap=33):
        v.inputs.button(key, state)
        s.run_ms(gap)

    def grid():
        return b''.join(rig.read(rig.pv + b.BUF_STEP0 + row * b.BUF_TRACK_STRIDE,
                                 64 * b.BUF_STEP_SIZE) for row in range(16))

    def status():
        return rig.read(rig.thin + 2094, 1)[0]

    top, bottom, shift = b.BTN_TOP, b.BTN_BOT, b.BTN_SHIFT
    for long_press in (False, True):
        edge(bottom, 0)
        edge(top, 0)
        v.inputs.encoder(1)
        s.run_ms(27)
        edge(top, 1)
        edge(bottom, 1, 103)
        assert status() == 3 and rig.check() == rig.initial
        edge(save, 0)
        assert status() == 0
        if long_press:
            edge(save, 2)
            edge(shift, 0)
            edge(shift, 1)
        if not (long_press and lost):
            edge(save, 1, 98)
        assert stock == [] and status() == 0 and rig.check() == rig.initial, stock
        print('Frozen without stock edges, grid, selection or history change', long_press, lost, flush=True)

    s.shot(str(work / 'frozen.png'))
    expected = [n - 128 for n in rig.initial[16:20]]
    s.tap(save, hold_ms=54, after_ms=192)
    printed = grid()
    stored = [rig.d.param(rig.t, i, b.SP_NOTE) for i in range(4)]
    print('Save edges', stock, 'pitches', expected, stored, 'writes', rig.applies, rig.pushes, flush=True)
    assert stock == [0, 1] and len(rig.applies) == len(rig.pushes) == 1
    assert rig.amount() == 0 and stored == expected
    original = rig.original[0]
    assert printed != original
    s.shot(str(work / 'written.png'))
    s.tap(b.BTN_BACK, after_ms=179)
    for key, target in ((b.BTN_BACK, original), (b.BTN_PERFORM, printed)):
        edge(shift, 0, 81)
        s.tap(key, hold_ms=41, after_ms=123)
        edge(shift, 1, 151)
        assert grid() == target
    assert stock == [0, 1] and len(rig.applies) == 1
    print('Undo and Redo restored all sixteen rows')
    return not v.stopped


if __name__ == '__main__':
    main(run)
