#!/usr/bin/env python3
"""J28a and J79. Check the first turn after leaving a held gate, then compare Vary.

Run in a fresh vplay boot copy. One delayed release exercises the real
listener. A second check injects only its stale ownership bit during Vary.
"""
from hashlib import sha256
import struct
import boards
from vdev_jam import main, link_symbol, device, midi


def run(ppf, work):
    assert __debug__
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    thin = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    saved = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert jam and thin and saved
    rnd = d.ctrl + b.CTRL_RND
    top, bottom = b.BTN_TOP, b.BTN_BOT

    def read(address, n):
        return bytes(v.mu.mem_read(address, n))

    def tap(key):
        s.tap(key, hold_ms=45, after_ms=115)

    def edge(key, state):
        v.inputs.button(key, state)
        s.run_ms(95)

    def image():
        pv = v.r32(d.sel + b.SEL_PVIEW)
        grid = b''.join(read(pv + b.BUF_STEP0 + row*b.BUF_TRACK_STRIDE, 64*b.BUF_STEP_SIZE) for row in range(16))
        return grid, read(saved, 2376)

    def plan():
        index = v.r32(thin + 4)
        assert index in (0, 1)
        p = read(thin + 8 + index * 1040, 1040)
        assert struct.unpack_from('<II', p, 4) == (v.r32(rnd + b.RND_SEED), 0x3f800000)
        assert v.r32(rnd + b.RND_AMOUNT) == 0x3f800000
        return p

    def gate(hold, down):
        assert read(jam + 4056, 2) == bytes([hold, down])

    midi(d)
    s.knob(2, -40, after_ms=110)
    s.pad(0, 0, hold_ms=45, after_ms=105)
    pv = v.r32(d.sel + b.SEL_PVIEW)
    track = v.call_fn(d.vfn(pv, 0), pv, 8)
    v.call_fn(d.vfn(track, 0x28), track, 64)
    for i in range(64):
        st = d.step(8, i)
        v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
        for key, value in ((6, (48, 52, 55, 60)[i % 4]), (0, 80 + i % 4),
                           (20, i % 4), (b.SP_CHORD, 0), (b.SP_DEVICE, 0)):
            v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, key, value)
    tap(b.BTN_BACK)
    tap(b.BTN_PERFORM)
    tap(b.BTN_SHIFT)
    s.pad(0, b.SELECT_COL, hold_ms=45, after_ms=125)
    assert v.r32(d.sel + b.SEL_TRACKS) == 256
    before = image()
    edge(bottom, b.IN_PRESS)
    gate(0x21, 1)
    tap(b.BTN_BACK)
    gate(0, 1)
    if not v.r32(d.sel + b.SEL_TRACKS):
        s.pad(0, b.SELECT_COL, hold_ms=45, after_ms=125)
    assert v.r32(d.sel + b.SEL_TRACKS) == 256
    s.touch(9, hold_ms=55, after_ms=120)
    tap(top)
    value = v.r32(rnd + b.RND_AMOUNT)
    s.turn(1, after_ms=110)
    after = v.r32(rnd + b.RND_AMOUNT)
    print('Randomize after leaving Gate with release pending', hex(value), hex(after))
    assert after != value
    gate(0, 1)
    edge(bottom, b.IN_RELEASE)
    gate(0, 0)
    s.knob(9, -100, after_ms=140)
    tap(bottom)
    s.knob(9, 40, after_ms=140)
    tap(top)
    s.knob(9, 100, after_ms=145)
    first = plan()
    tap(bottom)
    s.knob(9, 1, after_ms=140)
    tap(top)
    second = plan()
    assert first[16:80] != second[16:80] and first[80:] == second[80:]
    # Recreate an orphaned release flag to test the exact comparison input
    # without using the lower key again to select the Randomize Type row.
    v.mu.mem_write(jam + 4057, bytes([1]))
    for side, expected in (('A', first), ('B', second)):
        edge(top, b.IN_PRESS)
        s.turn(1, after_ms=110)
        edge(top, b.IN_RELEASE)
        gate(0, 1)
        assert image() == before and not v.stopped
        assert plan() == expected
        print('Vary', side, sha256(expected).hexdigest())
    edge(bottom, b.IN_RELEASE)
    gate(0, 0)
    print('PASS delayed release, two Vary draws, stale ownership and both comparisons')
    return True


if __name__ == '__main__':
    main(run)
