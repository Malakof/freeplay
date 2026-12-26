#!/usr/bin/env python3
"""J75. Verify two Stack pin recipes through the stopped Sample panel.

Use an existing virtual boot and a private VPLAY_DIR. The fixture supplies
track lengths and one written hit. The remaining controls use panel inputs.
"""
from hashlib import sha256
from pathlib import Path

import boards
from test_j75_pins import CASES
from vdev_jam import device, link_symbol, main
from vdev_midifx import BTN_BACK, BTN_CLICK, BTN_SHIFT
from vdev_options import SUB_CURSOR, _submenu, row_index


def run(ppf, work):
    sha = sha256(Path(ppf).read_bytes()).hexdigest()
    assert (work / f'{Path(ppf).name}.{sha[:10]}.boot.snap').is_file()
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    source = link_symbol(ppf, 'cfw_pulse_source')
    assert jam and save
    p, buf = jam+1492, v.r32(jam)
    track = v.call_fn(d.vfn(buf, 0), buf, 0)
    first = d.step(0, 0)
    v.call_fn(d.vfn(first, b.STEP_VT_SET_ON), first, 1)
    assert [i for i in range(64) if d.is_on(0, i)] == [0]

    def read(address, n):
        return bytes(v.mu.mem_read(address, n))

    def snapshot():
        return read(save, 2376) + b''.join(read(d.step(t, 0), 64*b.BUF_STEP_SIZE) for t in range(16))

    def item(label):
        target = row_index(d, label)
        s.turn(target - v.r32(_submenu(d) + SUB_CURSOR), after_ms=85)
        assert v.r32(_submenu(d) + SUB_CURSOR) == target
        s.tap(BTN_CLICK, hold_ms=35, after_ms=85)

    before = snapshot()
    print('Fixture', sha256(before).hexdigest(), flush=True)
    s.tap(BTN_CLICK, hold_ms=35, after_ms=85)
    item('Jam')
    item('Pulse Tools')
    s.turn(5, after_ms=85)
    s.tap(BTN_CLICK, hold_ms=35, after_ms=125)
    assert v.r32(jam+1488) == 5 and 'Stack' in d.texts()[-24:]
    for _ in range(2):
        s.tap(BTN_BACK, hold_ms=35, after_ms=95)
    assert not d.menu_is_open()
    s.pad(0, 19, hold_ms=40, after_ms=120)
    assert v.r32(d.sel + b.SEL_TRACKS) == 1
    pairs = v.r32(d.sel + b.SEL_PAIRS)
    selection = read(pairs, 128)
    assert set(zip(selection[::2], selection[1::2])) == {(0, i) for i in range(64)}

    def turn(knob, delta):
        v.inputs.touch(knob, 0)
        s.run_ms(40)
        s.knob(knob, delta, after_ms=75)
        v.inputs.touch(knob, 1)
        s.run_ms(45)
        assert not v.stopped and snapshot() == before
        assert v.r32(d.sel + b.SEL_TRACKS) == 1 and read(pairs, 128) == selection
        assert read(p+16+length, 64-length) == outside

    def check(label, hits, pins):
        assert read(p, 5) == bytes([1, 0, length, 5, 1])
        assert read(p+8, 8) == sum(1 << (i-1) for i in pins).to_bytes(8, 'little')
        assert read(p+16, length) == bytes(i in hits for i in range(1, length+1))
        actual = {i+1 for i in range(64) if v.call_fn(source, d.step(0, i)) == first}
        assert actual == hits, (label, actual)
        print(length, label, 'positions', sorted(actual), 'pins', sorted(pins), flush=True)

    for length, protect, prep, old, new, baseline in CASES[:2]:
        assert not protect
        v.call_fn(d.vfn(track, 0x28), track, length)
        assert v.call_fn(d.vfn(track, b.TRACK_VT_LEN), track) == length
        outside = read(p+16+length, 64-length)
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(60)
        turn(10, 4)
        turn(11, 1)
        hits = set(baseline)
        check('Stack', hits, set())
        seed = read(p, 80)
        if prep:
            turn(12, prep-1)
            turn(13, 1)
            check('Prepare', hits, {prep})
        turn(12, old - (prep or 1))
        pins = {prep} if prep else set()
        turn(13, 1)
        check('Moved', hits - {old} | {new}, pins | {old})
        turn(13, -1)
        check('Returned', hits, pins)
        if prep:
            turn(12, prep-old)
            turn(13, -1)
        turn(12, 1 - (prep or old))
        assert read(p, 80) == seed
        turn(14, -1)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(75)
        assert not read(p, 1)[0] and snapshot() == before
        assert all(v.call_fn(source, d.step(0, i)) == d.step(0, i) for i in range(64))
    print('PASS 15 and 16 steps, Shift controls, selection, return and discard')
    return not v.stopped


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
