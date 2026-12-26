#!/usr/bin/env python3
"""J61a. Menu and real Shift controls, with a prepared S1 and MIDI 1 fixture.

One fresh virtual boot. No card export. Use the ARM suite for all six modes.
"""
from pathlib import Path
import hashlib
import struct
import boards
import flows
from vdev_jam import main, link_symbol
from vdev_length import jack_track
from vdev_options import open_jam, set_row


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    p = jam + 1492
    read = lambda addr, n: bytes(v.mu.mem_read(addr, n))
    buf = v.r32(jam)

    def grid():
        return b''.join(read(buf + b.BUF_STEP0 + row*b.BUF_TRACK_STRIDE,
                             64*b.BUF_STEP_SIZE) for row in range(16))

    def screen():
        text = []
        for (u,) in struct.iter_unpack('<I', v.eve.last_dl):
            if not u >> 24:
                break
            if u >> 30 == 2:
                text.append(chr(u & 127))
        return ''.join(text)

    def turn(knob, delta, label, shot=None, reverse=False):
        v.inputs.button(b.BTN_SHIFT, 0)
        s.run_ms(65)
        v.inputs.touch(knob, 0)
        s.run_ms(65)
        s.knob(knob, delta, after_ms=165)
        if reverse:
            v.inputs.button(b.BTN_SHIFT, 1)
            s.run_ms(50)
            v.inputs.touch(knob, 1)
        else:
            v.inputs.touch(knob, 1)
            s.run_ms(50)
            v.inputs.button(b.BTN_SHIFT, 1)
        s.run_ms(85)
        msg = screen()
        print(knob, delta, msg, list(read(p + 16, 16)), flush=True)
        if shot:
            s.shot(str(work / (shot + '.png')))
        assert label in msg and grid() == before and not v.stopped
        assert v.r32(d.sel + b.SEL_TRACKS) & 0xffff == 1 << 8
        assert read(pairs, 128) == selection and v.r32(pairs + 0x800) == 64

    assert not v.r32(jam + 4004) and not v.r32(jam + 1488)
    for i in [0, 4, 8, 12]:
        st = d.step(0, i)
        v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
    st = d.step(8, 0)
    for k, x in [(6, 60), (0, 80), (1, 24)]:
        v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, k, x)
    before = grid()
    print('original', hashlib.sha256(before).hexdigest())
    open_jam(d)
    set_row(d, 'Pulse Tools', 1)
    set_row(d, 'Pulse Avoid', 1)
    assert v.r32(jam + 4004) == v.r32(jam + 1488) == 1
    s.run_ms(1620)
    print('options', screen(), flush=True)
    s.shot(str(work / 'avoid-menu.png'))
    assert 'Pulse Avoid' in screen() and 'Sample 1' in screen()
    flows.close_menu(s)
    s.pad(0, 19, hold_ms=45, after_ms=135)
    pairs = v.r32(d.sel + b.SEL_PAIRS)
    selection = read(pairs, 128)
    assert set(zip(selection[::2], selection[1::2])) == {(8, i) for i in range(64)}
    turn(10, 3, 'M1 Pulses 4 Avoid S1', 'avoid')
    expected = bytes([0, 1, 0, 0] * 4)
    assert read(p, 1) == b'\1' and read(p + 16, 16) == expected
    turn(13, 1, 'Pinned conflict', 'avoid-conflict', True)
    assert read(p + 8, 8) == bytes(8) and read(p + 16, 16) == expected
    turn(14, 1, 'M1 Preview only / S1', 'avoid-preview')
    assert read(p, 1) == b'\1' and read(p + 16, 16) == expected
    turn(14, -1, 'Pulses off', reverse=True)
    assert not read(p, 1)[0]
    print('PASS menu, row selection, snapshot, same-position conflict, preview-only, cancel')
    return True


if __name__ == '__main__':
    main(run)
