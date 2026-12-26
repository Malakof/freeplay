#!/usr/bin/env python3
"""J60a, classify a two-row gesture on the J79 firmware before assigning it.

Use --candidate to require the Run indicator on alternate unpaired trials.
The existing Previous and Type gestures below are the positive controls.
"""

import json
from pathlib import Path
import sys
import viewer
from unicorn.arm_const import UC_ARM_REG_R0
from vdev_jam import main
from vdev_j60a_live import Vary, digest
from vdev_menutree import cstr


def run(ppf, work):
    bank = sys.argv[2]
    candidate = '--candidate' in sys.argv
    rig = Vary(ppf, work, bank)
    s, v, b = rig.s, rig.v, rig.b
    bottom, top = b.BTN_BOT, b.BTN_TOP
    seen, notices = [], []
    v.hook_addr(
        rig.symbol('cfw_toast') & ~1, lambda cpu: notices.append(cstr(cpu, cpu.mu.reg_read(UC_ARM_REG_R0)))
    )
    v.mu.ctl_flush_tb()

    def control(name, presses, gap, release, delta=1, extra=None):
        old = rig.check()
        seed = rig.seed()
        lights = viewer.leds(v)
        assert len(lights) == 160
        before = len(rig.rerolls)
        old_notices = len(notices)
        inputs = []

        def edge(key, state):
            inputs.append((v.ms, key, state))
            v.inputs.button(key, state)
            if gap:
                s.run_ms(gap)

        for key in presses:
            edge(key, 0)
        if extra == 'hold':
            edge(top, 2)
        if extra == 'touch':
            v.inputs.touch(9, 0)
            s.run_ms(47)
        if extra == 'early':
            edge(bottom, 1)
        if extra == 'shift':
            edge(b.BTN_SHIFT, 0)
        for _ in range(2 if extra == 'two' else 1):
            inputs.append((v.ms, 'encoder', delta))
            v.inputs.encoder(delta)
        if gap:
            s.run_ms(gap)
        for key in release:
            edge(key, 1)
        if extra == 'touch':
            v.inputs.touch(9, 1)
        if extra == 'shift':
            edge(b.BTN_SHIFT, 1)
        s.run_ms(95)
        assert not v.stopped and not rig.applies
        now = rig.plan()
        calls = len(rig.rerolls) - before
        effect = (
            'reroll'
            if calls
            else 'seed'
            if rig.seed() != seed
            else 'plan'
            if now != old
            else 'message'
            if len(notices) != old_notices
            else 'neutral'
        )
        pairs = v.r32(rig.d.sel + b.SEL_PAIRS)
        state = dict(
            name=name,
            inputs=inputs,
            gap=gap,
            sidebars=lights == viewer.leds(v),
            side=rig.read(rig.thin + 2094, 1)[0],
            prior=seed,
            seed=rig.seed(),
            before=digest(old),
            after=digest(now),
            amount=rig.amount(),
            count=v.r32(pairs + 0x800),
            calls=calls,
            notices=notices[old_notices:],
            effect=effect,
        )
        print(name, effect, calls, seed, rig.seed(), state['count'], state['notices'], flush=True)
        seen.append(state)
        if extra != 'shift':
            assert now == rig.check()
        return effect

    def trials(prefix):
        for gap in (0, 1, 57):
            for i, release in enumerate(((bottom, top), (top, bottom))):
                refusal = prefix == 'paired' and candidate
                action = control(f'{prefix}-{gap}-{i}', (bottom, top), gap, release)
                assert action == ('message' if refusal else 'neutral')
                assert seen[-1]['notices'] == (['Clear A/B at 0%'] if refusal else [])
                expected = 2 if prefix == 'paired' else 3 if candidate and not i else 0
                assert seen[-1]['side'] == expected and seen[-1]['sidebars'], seen[-1]

    trials('single')
    if candidate:
        for extra in ('early', 'touch', 'hold'):
            release = (top,) if extra == 'early' else (bottom, top)
            assert control('unpaired-' + extra, (bottom, top), 22, release, extra=extra) == 'neutral'
            assert not seen[-1]['side'] and seen[-1]['sidebars']
    # Reversed order selects Type. The positive detent must still reroll.
    assert control('reverse', (top, bottom), 57, (bottom, top)) == 'reroll'
    assert seen[-1]['calls'] == 1
    s.tap(top, hold_ms=35, after_ms=75)
    pair = rig.check()
    assert control('previous', (top,), 57, (top,)) == 'seed'
    assert rig.check() == rig.initial
    assert control('return', (top,), 57, (top,)) == 'seed'
    assert rig.check() == pair
    trials('paired')
    for extra in ('two', 'hold', 'early', 'touch'):
        release = (top,) if extra == 'early' else (bottom, top)
        assert control(extra, (bottom, top), 25, release, extra=extra) == 'neutral'
        assert seen[-1]['side'] == 2
    assert control('delta-2', (bottom, top), 25, (top, bottom), delta=2) == 'neutral'
    if candidate:
        # A Shift press outside the pair must also cancel the chord. The
        # stock solo-Shift release still clears the selection.
        s.tap(top, hold_ms=27, after_ms=57)
        s.knob(9, -100, after_ms=70)
        s.knob(9, 100, after_ms=70)
        assert not rig.read(rig.thin + 2094, 1)[0] and rig.check() == pair
    control('shift', (bottom, top), 25, (top, bottom), extra='shift')
    assert not seen[-1]['side']
    assert seen[-1]['count'] == 0 and not rig.amount()
    evidence = dict(
        candidate=candidate,
        profile=b.profile,
        bank=bank,
        image=digest(Path(ppf).read_bytes()),
        suite=digest(Path(__file__).read_bytes()),
        helper=digest(Path(__file__).with_name('vdev_j60a_live.py').read_bytes()),
        grid=digest(rig.original[0]),
        selection=digest(rig.original[1]),
        events=seen,
        rerolls=rig.rerolls,
        applies=rig.applies,
    )
    (work / 'evidence.json').write_text(json.dumps(evidence, indent=1))
    print('PASS', b.profile, bank, 'overlap classified')
    return True


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
