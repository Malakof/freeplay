#!/usr/bin/env python3
"""J27. Trigger a single track and a mixed selection in the LFO panel."""
from vdev_jam import main, device, link_symbol
from vdev_midifx import BTN_CLICK, BTN_SHIFT
import boards


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    s.tap(BTN_CLICK, after_ms=500)
    s.turn(-64, after_ms=300)
    s.turn(2, after_ms=200)
    s.tap(BTN_CLICK, after_ms=600)
    assert d.tiles() == ['LFO 1', 'MAP'], d.tiles()
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert save
    s.pad(0, boards.of(v).SELECT_COL, hold_ms=60, after_ms=180)
    s.turn(4, after_ms=200)
    old = bytes(v.mu.mem_read(save, 2376))

    def toggle():
        v.eve.cmd_log.clear()
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(80)
        s.tap(BTN_CLICK, after_ms=160)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(300)
        assert not d.menu_is_open() or d.tiles() == ['LFO 1', 'MAP']

    toggle()
    label = 'P+T' if old[25] else 'TRG'
    assert label in d.texts(), d.texts()[-16:]
    assert bytes(v.mu.mem_read(save + 580, 8)) == bytes([254, 147, 229, 0, 1, 0, 0, 0])
    s.shot(str(work / 'lfo-trg.png'))
    s.pad(1, boards.of(v).SELECT_COL, hold_ms=60, after_ms=200)
    toggle()
    assert v.mu.mem_read(save + 584, 1)[0] == 3
    toggle()
    s.pad(0, boards.of(v).SELECT_COL, hold_ms=60, after_ms=200)
    toggle()
    after = bytes(v.mu.mem_read(save, 2376))
    assert after[:580] == old[:580] and after[583:] == old[583:]
    print('PASS two independent TRG assignments, restoring Off/Play, no other project edits')
    return not v.stopped


if __name__ == '__main__':
    main(run)
