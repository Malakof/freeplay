#!/usr/bin/env python3
"""J75/J63/J37 panel paths on a fresh stopped project. One synthetic resident hit."""
import sys
import boards
from vdev_jam import device, main, link_symbol
from vdev_midifx import BTN_BACK, BTN_CLICK, BTN_SHIFT
from vdev_options import row_index, _submenu, SUB_CURSOR
from vdev_j65_pins import resident_sample


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    source = link_symbol(ppf, 'cfw_pulse_source')
    assert jam and save

    def shot(name):
        s.shot(str(work / (name + '.png')))
        print(name, d.tiles(), d.texts()[-8:], flush=True)

    def tap(key):
        s.tap(key, hold_ms=40, after_ms=130)

    def item(label):
        delta = row_index(d, label) - v.r32(_submenu(d) + SUB_CURSOR)
        if delta:
            s.turn(delta, after_ms=100)
        tap(BTN_CLICK)

    def mode(value, label):
        tap(BTN_CLICK)
        item('Jam')
        item('Pulse Tools')
        s.turn(value - v.r32(jam+1488), after_ms=105)
        tap(BTN_CLICK)
        assert v.r32(jam+1488) == value and label in d.texts()[-64:], d.texts()[-64:]
        shot({7:'j75-menu', 8:'j75-fill-menu', 9:'j63-menu', 10:'j63-fill-menu'}[value])
        tap(BTN_BACK)
        tap(BTN_BACK)
        assert not d.menu_is_open()

    def turn(knob, delta):
        v.inputs.touch(knob, 0)
        s.run_ms(40)
        v.eve.cmd_log.clear()
        s.knob(knob, delta, after_ms=90)
        v.inputs.touch(knob, 1)
        s.run_ms(55)
        assert original == grid()

    def grid():
        return bytes(v.mu.mem_read(d.step(0, 0), b.BUF_STEP_SIZE * 64))

    def hits():
        return {i+1 for i in range(16) if v.call_fn(source, d.step(0, i)) == first}

    def shift(held):
        v.inputs.button(BTN_SHIFT, int(not held))
        s.run_ms(80)

    def chance(held):
        v.eve.cmd_log.clear()
        v.inputs.touch(4, int(not held))
        s.run_ms(110)
        cue = 'Fill held' if held else 'Fill released'
        assert cue in d.texts(), d.texts()[-8:]
        assert grid() == original
        return hits()

    def momentary(label):
        # Enter with Shift held. Exercise both release orders on the same draft.
        assert hits() == {1}
        active = chance(True)
        assert len(active) == 5, active
        shift(False)
        assert hits() == active and grid() == original
        shot(label + '-held')
        assert chance(False) == {1}
        shot(label + '-released')
        shift(True)
        assert chance(True) == active
        assert chance(False) == {1}
        shift(False)
        print('Momentary', label, sorted(active), 'released to step 1')
        return active

    if '--menus' in sys.argv:
        tap(BTN_CLICK)
        item('Jam')
        for value, label in enumerate(('Mutate', 'Fill Mutate', 'Groove XY', 'Fill XY'), 7):
            item('Pulse Tools')
            s.turn(value - v.r32(jam+1488), after_ms=105)
            tap(BTN_CLICK)
            assert v.r32(jam+1488) == value and label in d.texts()[-64:], d.texts()[-64:]
            shot({7:'j75-menu', 8:'j75-fill-menu', 9:'j63-menu', 10:'j63-fill-menu'}[value])
        return not v.stopped

    resident_sample(v, b, ppf)
    s.pad(0, 0, hold_ms=40, after_ms=300)
    first = d.step(0, 0)
    assert d.is_on(0, 0)
    for key, value in ((b.SP_SAMPLE, 0), (b.SP_NOTE, 60)):
        v.call_fn(d.vfn(first, b.STEP_VT_SET_PARAM), first, key, value)
    original = grid()

    s.touch(7)
    s.run_ms(290)
    shift(True)
    tap(0)
    tap(3)
    assert v.mu.mem_read(save+1330, 1)[0] == 1
    shift(False)
    tap(BTN_BACK)
    s.run_ms(100)
    shot('j37-loop')
    assert grid() == original and 'LOOP' in d.texts()
    shift(True)
    tap(0)
    tap(3)
    shift(False)
    tap(BTN_BACK)
    assert not v.mu.mem_read(save+1330, 1)[0]
    tap(BTN_BACK)
    mode(7, 'Mutate')
    s.pad(0, 19, hold_ms=40, after_ms=150)
    assert v.r32(d.sel + b.SEL_TRACKS) == 1
    shift(True)
    turn(10, 4)
    baseline = hits()
    assert len(baseline) == 5, baseline
    turn(11, 1)
    shot('j75-seed')
    assert len(hits() ^ baseline) == 2 and 'Mutate seed 1' in d.texts()
    shift(False)
    mode(8, 'Fill Mutate')
    shift(True)
    turn(11, 1)
    shot('j75-fill-seed')
    assert hits() == {1} and 'Mutate seed 2' in d.texts()
    moved = momentary('j75')
    assert len(moved ^ baseline) == 2, moved
    mode(9, 'Groove XY')
    shift(True)
    turn(11, 1)
    shot('j63-left')
    assert 'XY 0 1' in d.texts() and len(hits()) == 5
    turn(11, -1)
    shot('j63-centre')
    assert 'XY 1 1' in d.texts() and hits() == {1, 7, 9, 11, 16}
    shift(False)
    mode(10, 'Fill XY')
    shift(True)
    turn(11, 4)
    shot('j63-fill-corner')
    assert hits() == {1} and 'XY 2 2' in d.texts()
    assert momentary('j63') == {4, 6, 10, 12, 16}
    shift(True)
    turn(14, -1)
    assert chance(True) == {1}  # Discarded even on the next Fill.
    assert chance(False) == {1}
    shift(False)
    assert grid() == original and hits() == {1}
    print('PASS loop toggle and draft changes, written row intact')
    return not v.stopped


if __name__ == '__main__':
    main(run)
