#!/usr/bin/env python3
"""J60a. Verify both sides of a comparison and force a stale dose.

--before records the pre-fix state on isolated c60-p2. The normal case
requires a refusal notice and immediate disarm if the published amount
disagrees with Randomize. Only the two stale-plan probes inject state.
"""
import json
from pathlib import Path
import sys
import viewer
from unicorn.arm_const import UC_ARM_REG_R0
from vdev_j60a_live import Vary, digest
from vdev_jam import main
from vdev_menutree import cstr


def run(ppf, work):
    old = '--before' in sys.argv
    bank = sys.argv[2]
    rig = Vary(ppf, work, bank)
    v, b, s = rig.v, rig.b, rig.s
    state = rig.thin + 2088
    top, bottom = b.BTN_TOP, b.BTN_BOT
    pages, tick = rig.symbol('cfw_pages_input'), rig.symbol('cfw_thin_tick')
    notices, events = [], []
    v.hook_addr(rig.symbol('cfw_toast') & ~1,
                lambda cpu: notices.append(cstr(cpu, cpu.mu.reg_read(UC_ARM_REG_R0))))
    v.mu.ctl_flush_tb()

    def side():
        return rig.read(state + 6, 1)[0]

    def chord(gap, reverse=False):
        for key in (bottom, top):
            v.inputs.button(key, 0)
            if gap:
                s.run_ms(gap)
        v.inputs.encoder(1)
        if gap:
            s.run_ms(gap)
        for key in ((top, bottom) if reverse else (bottom, top)):
            v.inputs.button(key, 1)
            if gap:
                s.run_ms(gap)
        s.run_ms(80)

    def stale():
        pointer = rig.thin + 8 + 1040 * v.r32(rig.thin + 4)
        assert v.r32(pointer + 8) == rig.amount() == 0x3F800000
        v.w32(pointer + 8, 0x3F7FFFFF)
        return pointer

    a = rig.initial
    chord(28)
    assert side() == 3 and rig.check() == a
    ptr = stale()
    v.call_fn(tick, rig.thin, rig.rnd)
    immediate = side()
    s.run_ms(112)
    actual = (immediate, side(), v.r32(ptr + 8), rig.amount())
    print('stale during Run', actual, flush=True)
    assert actual[:2] == ((3, 3) if old else (0, 0)) and actual[3] == 0x3F800000
    if old:
        assert actual[2] == 0x3F7FFFFF
        v.w32(ptr + 8, 0x3F800000)
        chord(24)
    assert side() == 0 and rig.check() == a
    # Synchronous delivery to the real page handler only. Stock and the
    # periodic tick cannot repair the synthetic mismatch before release.
    for event in [(b.IN_KEY, bottom, 0), (b.IN_KEY, top, 0), (b.IN_ENC, 0, 1), (b.IN_KEY, bottom, 1)]:
        assert not v.call_fn(pages, *event)
    ptr = stale()
    assert not v.call_fn(pages, b.IN_KEY, top, 1)
    final = side()
    print('stale before release', final, flush=True)
    assert final == (3 if old else 0)
    v.w32(ptr + 8, 0x3F800000)
    if old:
        chord(24)
    assert not side() and rig.check() == a and len(rig.rerolls) == 1

    # All remaining events run through the panel, including both release
    # orders on each of A and B. The positive control is Previous itself.
    s.tap(bottom, hold_ms=32, after_ms=57)
    s.knob(9, 1, after_ms=84)
    s.tap(top, hold_ms=32, after_ms=63)
    z = rig.check()
    assert z != a and side() == 2
    for letter, plan, index in [('B', z, 2), ('A', a, 1)]:
        for i, gap in enumerate((0, 47)):
            prior = len(notices)
            lights = viewer.leds(v)
            chord(gap, bool(i))
            messages = notices[prior:]
            print('active', letter, gap, side(), rig.seed(), messages, flush=True)
            assert side() == index and rig.check() == plan and viewer.leds(v) == lights
            assert messages == ([] if old else ['Clear A/B at 0%'])
            if not old and not i and index == 2:
                s.shot(str(work / 'clear-pair.png'))
            events.append((letter, gap, side(), rig.seed(), messages))
        v.inputs.button(top, 0)
        s.run_ms(33)
        s.turn(1, after_ms=58)
        v.inputs.button(top, 1)
        s.run_ms(74)
        assert rig.check() == (a if index == 2 else z) and side() == 3 - index
    assert len(rig.rerolls) == 2 and not rig.applies and not rig.pushes and not v.stopped
    data = dict(profile=b.profile, image=digest(Path(ppf).read_bytes()), bank=bank,
                suite=digest(Path(__file__).read_bytes()), before=old, mismatch=actual,
                release=final, events=events, applies=rig.applies, pushes=rig.pushes)
    (work / 'evidence.json').write_text(json.dumps(data, indent=1))
    print('PASS', b.profile, bank)
    return True


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
