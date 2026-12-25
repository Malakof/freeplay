#!/usr/bin/env python3
"""Play+ VAP. Drive the patch LFOs and verify matrix slot assignment."""
from vdev_jam import main, device
from vdev_midifx import BTN_SHIFT, BTN_BACK


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    v.inputs.button(BTN_SHIFT, 0)
    s.run_ms(50)
    s.tap(2, after_ms=200)
    v.inputs.button(BTN_SHIFT, 1)
    s.run_ms(200)
    for col in (19, 0, 4, 19):
        s.pad(0, col, hold_ms=40, after_ms=260)
    s.touch(6, hold_ms=60, after_ms=260)
    s.tap(BTN_BACK, after_ms=650)
    s.tap(3, after_ms=650)
    s.turn(1, after_ms=480)
    print('SHAPE', d.texts()[-40:])
    assert {'SHAPE', 'Rate 1', 'Rate 2'} <= set(d.texts())
    s.shot(str(work / 'synth-shape.png'))
    s.tap(3, after_ms=680)
    for i, delta in [(1, 3), (2, 1)]:
        for _ in range(delta):
            s.knob(13, 1, after_ms=200)
        s.knob(5, 10 if i == 1 else -10, after_ms=380)
        del v.eve.cmd_log[:]
        s.run_ms(1700)
        t = d.texts()
        print('MATRIX', t[-30:])
        assert {'MATRIX', f'LFO {i}', f'{i} of 6 slots', 'Cutoff'} <= set(t)
        s.shot(str(work / f'synth-lfo{i}.png'))
    v.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.touch(5, hold_ms=60, after_ms=320)
    v.inputs.button(BTN_SHIFT, 1)
    del v.eve.cmd_log[:]
    s.run_ms(1700)
    assert '1 of 6 slots' in d.texts() and not v.stopped
    print('4/4 passed')
    return True


if __name__ == '__main__':
    main(run)
