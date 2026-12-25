#!/usr/bin/env python3
"""J10. Capture one beat, resize, reverse, test release and immediate restart."""
from vdev_scene_echo import Scene, main
from vdev_midifx import BTN_PLAY
import hle


def run(ppf, work):
    x = Scene(ppf, work)
    s, vp = x.s, x.vp
    hle.enable_audio(vp)
    vp.inputs.button(BTN_PLAY, 0)
    s.run_ms(50)
    vp.inputs.button(BTN_PLAY, 1)
    s.run_ms(220)
    vp.inputs.pad(0, 14, 0)
    s.run_ms(190)
    s.shot(str(work / 'perform-loop.png'))
    s.run_ms(450)
    vp.inputs.pad(0, 14, 1)
    s.run_ms(100)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=150)
    x.check('panel loops only the selected sequencer row', x.notes(4).count(60) >= 2
            and x.notes(4).count(67) == 1 and x.balanced(), (x.notes(4), x.notes(5)))

    x.capture_only = True
    vp.w32(x.mx + 8, 12288)  # one block per 96 PPQN tick
    pitches = [56, 61, 65, 72]

    def phrase():
        x.msg(6, 123)
        x.tick()
        for i, n in enumerate(pitches):
            x.msg(4, n, 91, 0)
            x.msg(4, 83, 91, 1)
            x.tick(2)
            x.msg(5, n)
            x.msg(5, 83)
            x.tick(22 if i < 3 else 21)
        x.sent.clear()

    phrase()
    x.pad(32)
    x.tick(95)
    x.check('long original', x.notes(4) == pitches and x.balanced(), x.sent)
    x.sent.clear()
    x.pad(35)
    x.pad(32, 1)
    x.tick(46)
    x.check('short twice, stale release ignored', x.notes(4) == [72, 72] and x.balanced(), x.sent)
    x.tick(48)  # reverse at the next full-beat boundary
    x.sent.clear()
    x.pad(40)
    x.pad(35, 1)
    x.tick(94)
    x.check('reverse recovers all four original notes', x.notes(4) == pitches[::-1], x.sent)
    x.msg(6, 123)
    x.tick(120)
    x.check('Stop releases the last note and prevents restart', x.balanced() and len(x.notes(4)) == 4, x.sent)
    x.pad(40, 1)
    x.sent.clear()
    x.pad(32)
    x.tick(102)
    x.pad(32, 1)
    x.check('empty after Stop', not x.notes(4), x.sent)
    phrase()
    x.pad(32)
    x.tick(12)
    x.sent.clear()
    clock = vp.r32(x.mx + 4)
    x.pad(35)
    x.tick(12)
    x.check('off-grid resize preserves the original phase',
            x.notes(4) == [72] and x.sent[0][-1] - clock == 12 * 128, x.sent)
    x.pad(35, 1)
    x.pad(32, 1)
    for n in (54, 59, 66):
        x.msg(4, n, 80, 0)
        x.msg(5, n)
    x.tick(17)
    x.sent.clear()
    x.pad(38)
    x.tick(5)
    x.pad(38, 1)
    x.check('short pad between steps retains the latest triad', sorted(x.notes(4)) == [54, 59, 66]
            and x.balanced(), x.sent)
    # With irregular spacing, reversing mirrors onsets as well as pitch order.
    for n, wait in [(56, 10), (63, 33), (59, 52)]:
        x.msg(4, n, 91, 0)
        x.tick()
        x.msg(5, n)
        x.tick(wait - 1)
    x.sent.clear()
    x.pad(40)
    x.tick(95)
    x.pad(40, 1)
    times = [ev[-1] for ev in x.sent if ev[0] == 4]
    x.check('reverse mirrors unequal intervals', x.notes(4) == [59, 63, 56] and x.balanced()
            and [(b-a)//128 for a,b in zip(times, times[1:])] == [33, 10], x.sent)
    for n in range(40):
        x.msg(4, n, 91, 0)
        x.tick()
        x.msg(5, n)
    x.sent.clear()
    x.pad(32)
    x.tick(95)
    x.pad(32, 1)
    x.check('a full buffer keeps the last 32 attacks', x.notes(4) == list(range(8,40))
            and x.balanced(), x.sent)
    s.pad(1, 16, hold_ms=40, after_ms=150)
    vp.w32(x.mx + 8, 12288)
    x.msg(4, 57, 91, 0)
    x.tick()
    x.msg(5, 57)
    for n in range(36):
        x.msg(4, n, 91, 1)
        x.msg(5, n)
    x.sent.clear()
    x.pad(32)
    x.tick(95)
    x.pad(32, 1)
    x.check('muted row cannot evict an audible row', x.notes(4) == [57] and x.balanced(), x.sent)
    for k, length in enumerate([96, 72, 48, 24, 12, 8, 6, 3] * 2):
        x.msg(4, 62, 100, 0)
        x.msg(5, 62)
        x.sent.clear()
        x.pad(32+k)
        x.tick(2 * length - 1)
        x.pad(32+k, 1)
        x.tick(4)
        x.check(f'pad {k+1} period {length}, two attacks and releases', x.notes(4) == [62, 62]
                and x.balanced(), x.sent)
    return x.result()


if __name__ == '__main__':
    main(run)
