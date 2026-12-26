#!/usr/bin/env python3
"""J76. Exercise the Accent Reply option, Perform pad and Jack output."""

from vdev_jam import device, link_symbol, main, midi
from vdev_midifx import BTN_CLICK, BTN_PLAY, BTN_BACK
from vdev_j38_send import select, record, step_on


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    saved = bytes(v.mu.mem_read(save, 2376))
    step_on(d, 0, 95, 55)
    step_on(d, 4, 100, 60)

    def tap(key):
        v.eve.cmd_log.clear()
        s.tap(key, hold_ms=35, after_ms=130)

    tap(BTN_CLICK)
    select(d, 'Jam')
    tap(BTN_CLICK)
    select(d, 'Accent Reply')
    tap(BTN_CLICK)
    s.turn(1, after_ms=150)
    tap(BTN_CLICK)
    s.run_ms(1000)
    print('Menu', d.texts()[-10:])
    s.shot(str(work / 'j76-reply.png'))
    assert 'Ch 16' in d.texts()
    tap(BTN_BACK)
    tap(BTN_BACK)
    midi(d)
    s.pad(0, 19, hold_ms=40, after_ms=140)
    tap(9)
    sent = record(d)
    v.inputs.pad(0, 11, 0)
    s.run_ms(110)
    print('Pad', d.texts()[-10:])
    s.shot(str(work / 'j76-pad.png'))
    tap(BTN_PLAY)
    s.run_ms(1180)
    v.inputs.pad(0, 11, 1)
    s.run_ms(100)
    tap(BTN_PLAY)
    notes = [m for m in sent if m[0] in (4, 5)]
    print('Jack', notes)
    assert [m for m in notes if m[0] == 4 and m[3]] == [(4, 0, 55, 95), (4, 0, 60, 100), (4, 15, 72, 70)]
    assert [m[:3] for m in notes if m[0] == 5] == [(5, 0, 55), (5, 0, 60), (5, 15, 72)]
    assert bytes(v.mu.mem_read(save, 2376)) == saved
    print('PASS one accent reply, balanced Jack notes, settings')
    return not v.stopped


if __name__ == '__main__':
    main(run)
