#!/usr/bin/env python3
"""J8. CC destinations and restoration with the actual Jack handler."""
from vdev_scene_echo import Scene, main

import hle


def run(ppf, work):
    x = Scene(ppf, work)
    s, vp = x.s, x.vp
    hle.enable_audio(vp)
    vp.w32(x.mx + 8, 1536)
    # A refused hold stays silent when the first sequencer message
    # supplies a route. The next press can use that route normally.
    vp.inputs.pad(0, 12, 0)
    s.run_ms(110)
    s.shot(str(work / 'j29-no-route.png'))
    labels = ' '.join(x.d.texts())
    x.check('refusal visible on first press', 'No MIDI route' in labels, labels)
    x.sent.clear()
    x.msg(4, 60, 90, 0)
    x.msg(5, 60)
    s.run_ms(170)
    vp.inputs.pad(0, 12, 1)
    s.run_ms(90)
    x.check('refused hold keeps dry notes and sends no CC',
            x.notes(4) == x.notes(5) == [60] and not x.notes(6), x.sent)
    x.msg(6, 74, 34)
    vp.inputs.pad(0, 12, 0)
    s.run_ms(170)
    s.shot(str(work / 'perform-motion.png'))
    vp.inputs.pad(0, 12, 1)
    s.run_ms(90)
    values = [v for typ, n, v, ch, _ in x.sent if typ == 6 and n == 74]
    x.check('panel moves cutoff and restores its previous value', len(set(values)) >= 3 and values[-1] == 34, values)
    vp.w32(x.mx + 8, 1536)
    x.capture_only = True
    x.sent.clear()
    x.pad(24)
    x.tick(10)
    x.pad(26)
    x.tick(10)
    x.pad(26, 1)
    x.pad(24, 1)
    x.check('switch pads, neutral mod wheel and pan',
            [v for _, n, v, _, _ in x.sent if n == 1][-1:] == [0] and x.sent[-1][1:3] == (10, 64), x.sent)
    for k, cc in enumerate([74]*8 + [1, 1, 10, 10, 71, 74, 7, 71]):
        x.sent.clear()
        x.msg(6, cc, 0 if k % 2 else 127)
        x.pad(16 + k)
        x.msg(4, 60, 90, 0)
        x.msg(5, 60)
        # struct jam.voice starts at +100, stride 16, left/on at +11/+12.
        x.check(f'pad {k+1} never arms an echo', not any(
            any(vp.mu.mem_read(x.state + 111 + i * 16, 2)) for i in range(12)))
        x.tick(45)
        x.check(f'pad {k+1} dry notes', x.notes(4) == x.notes(5) == [60])
        x.sent[:] = [ev for ev in x.sent if ev[0] == 6]
        x.msg(6, cc, 29)
        x.tick(20)
        x.pad(16 + k, 1)
        x.check(f'pad {k+1} CC{cc}, restore latest value', len(x.sent) >= 4
                and all(ev[:2] == (6, cc) and ev[2] <= 127 and not ev[3] for ev in x.sent)
                and x.sent[-1][2] == 29, x.sent)
    x.msg(4, 70, 90, 1)
    x.msg(5, 70)
    x.sent.clear()
    x.pad(16)
    x.tick(30)
    x.pad(16, 1)
    x.check('unselected row sharing destination blocks modulation', not x.sent, x.sent)
    x.msg(4, 70, 90, 1, 1)
    x.msg(5, 70, ch=1)
    for end in ('release', 'stop', 'selection', 'pattern'):
        x.sent.clear()
        x.pad(0)
        for n in range(34, 48):
            x.msg(4, n, 90, 0)
            x.msg(5, n)
        x.tick(3)
        x.msg(6, 74, 42)
        x.pad(16)
        x.tick(7)
        if end == 'stop':
            x.msg(6, 123)
        elif end == 'selection':
            vp.w32(x.d.sel + 12, 768)
        elif end == 'pattern':
            vp.w32(x.state, 0)
        if end in ('pattern', 'selection'):
            vp.call_fn(x.fn('mod_tick'), vp.profile['app'])
            vp.w32(x.d.sel + 12, 256)
        if end == 'release':
            x.pad(16, 1)
        x.tick()
        values = [ev[2] for ev in x.sent if ev[:2] == (6, 74)]
        x.check('full echo queue then ' + end, x.balanced() and len(values) >= 3 and values[-1] == 42, values)
        x.pad(16, 1)
        x.pad(0, 1)
    return x.result()


if __name__ == '__main__':
    main(run)
