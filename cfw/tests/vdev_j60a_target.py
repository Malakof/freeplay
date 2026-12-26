#!/usr/bin/env python3
"""C06. Change selection or open Patterns before the fifth downbeat, then Save.

Run with sample or midi, and optionally --pattern. The pattern branch asks
for a change during playback. Its commit time is up to the sequencer.
"""
import sys

import hle
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_jam import main
from vdev_j60a_live import Vary


def run(ppf, work):
    rig = Vary(ppf, work, sys.argv[2], repeat=True)
    pattern = '--pattern' in sys.argv
    b, v, s = rig.b, rig.v, rig.s
    visits = []

    def step(cpu):
        if cpu.mu.reg_read(UC_ARM_REG_R0) == rig.track:
            visits.append((cpu.mu.reg_read(UC_ARM_REG_R1), rig.seed()))

    def running():
        return rig.read(rig.thin + 2094, 1)[0] == 3

    v.hook_addr(b.code('fw_grid_visit'), step)
    hle.enable_audio(v)
    v.mu.ctl_flush_tb()
    for key in (b.BTN_BOT, b.BTN_TOP):
        v.inputs.button(key, 0)
        s.run_ms(24)
    s.turn(1, after_ms=23)
    for key in (b.BTN_TOP, b.BTN_BOT):
        v.inputs.button(key, 1)
        s.run_ms(24)
    assert running() and rig.check() == rig.initial
    s.tap(b.BTN_PLAY, hold_ms=18, after_ms=24)
    for _ in range(260):
        if len(visits) >= 15:
            break
        s.run_ms(8)
    assert [n for n, _ in visits] == list(range(4)) * 3 + [0, 1, 2]
    assert running() and rig.check() == rig.initial
    if pattern:
        s.tap(2, hold_ms=26, after_ms=25)
        s.pad(0, 1, hold_ms=32, after_ms=110)
    else:
        s.pad(1, b.SELECT_COL, hold_ms=31, after_ms=145)
        assert v.r32(rig.d.sel + b.SEL_TRACKS) & 0xFFFF != 1 << rig.t
    print('Request', 'pattern' if pattern else 'selection', 'visits', visits, 'Run', running(),
          'amount', rig.amount(), 'apply', rig.applies, flush=True)
    assert not running() and not rig.applies
    # Compare the grid at the new target. Pattern switches may replace the view.
    def grid():
        pv = v.r32(rig.d.sel + b.SEL_PVIEW)
        return b''.join(rig.read(pv + b.BUF_STEP0 + row * b.BUF_TRACK_STRIDE,
                                 64 * b.BUF_STEP_SIZE) for row in range(16))

    s.shot(str(work / 'changed.png'))
    before = grid()
    s.tap(4, hold_ms=31, after_ms=135)
    assert not running() and not rig.applies
    assert grid() == before
    if v.call_fn(rig.symbol('cfw_seq_playing'), v.profile['app']):
        s.tap(b.BTN_PLAY, hold_ms=29, after_ms=146)
    print('PASS no application after exit', len(visits), 'visits')
    return not v.stopped


if __name__ == '__main__':
    main(run)
