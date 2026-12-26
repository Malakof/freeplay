#!/usr/bin/env python3
"""J55. Run in a fresh virtual boot copy. Drive only real panel events."""

import hashlib
import boards
from vdev_jam import main, device, link_symbol


def run(ppf, work):
    d = device(ppf, work)
    v, s = d.vp, d.s
    b = boards.of(v)

    def read(address, size):
        return bytes(v.mu.mem_read(address, size))

    s.pad(2, 19, hold_ms=50, after_ms=140)
    s.tap(b.BTN_TOP, after_ms=250)
    ui = v.call_fn(link_symbol(ppf, 'cfw_mod_ui'))
    saved = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert read(ui, 3) == bytes((0, 0, 0))
    s.turn(2, after_ms=120)
    s.tap(b.BTN_CLICK, after_ms=120)
    s.turn(-100, after_ms=160)
    s.tap(b.BTN_CLICK, after_ms=120)
    print('Depth', read(saved + 24, 1)[0], flush=True)
    assert read(saved + 24, 1) == bytes(1)
    s.tap(b.BTN_BOT, after_ms=220)
    for k, value in ((1, 50), (12, 35), (13, -25)):
        s.knob(k, value, after_ms=130)
    assert read(saved + 52 + 28 + 2, 1) == bytes((50,))
    assert read(saved + 52 + 28 + 12, 2) == bytes((35, 231))

    def fingerprint():
        assert not v.stopped
        pv = v.r32(d.sel + b.SEL_PVIEW)
        a = v.r32(d.sel + b.SEL_PAIRS)
        assert v.r32(a + b.PAIRS_COUNT) == 64 and v.r32(d.sel + b.SEL_TRACKS) & 65535 == 4
        pairs = read(a, 128)
        assert set(zip(pairs[::2], pairs[1::2])) == {(2, i) for i in range(64)}
        grid = b''.join(read(pv + b.BUF_STEP0 + t * b.BUF_TRACK_STRIDE, b.BUF_STEP_SIZE * 64) for t in range(16))
        panel = read(ui, 64)
        assert panel[0] == 1 and panel[1] == 0 and panel[9] == 4 and not panel[3]
        return hashlib.sha256(grid + pairs + read(saved, 2376)).hexdigest()

    baseline = fingerprint()

    def check(value):
        observed = int.from_bytes(read(ui + 14, 2), 'little')
        assert observed == (0 if value is None else 0x8200 + value), hex(observed)
        assert fingerprint() == baseline

    def button(k, edge):
        v.inputs.button(k, edge)
        s.run_ms(115)

    print('READY', baseline, flush=True)
    for first in (b.BTN_SHIFT, b.BTN_TOP):
        button(b.BTN_SHIFT, 0)
        button(b.BTN_TOP, 0)
        check(0)
        button(first, 1)
        check(0)
        button(b.BTN_TOP if first == b.BTN_SHIFT else b.BTN_SHIFT, 1)
        check(0)
        s.turn(47, after_ms=230)
        check(47)
        if first == b.BTN_SHIFT:
            s.shot(str(work / 'hand-47.png'))
        s.turn(80, after_ms=190)
        check(100)
        s.tap(b.BTN_CLICK, after_ms=100)
        check(100)
        if first == b.BTN_SHIFT:
            s.tap(b.BTN_BACK, after_ms=150)
        else:
            button(b.BTN_SHIFT, 0)
            s.tap(b.BTN_TOP, after_ms=140)
            button(b.BTN_SHIFT, 1)
        check(None)
        print('WITHDRAW', first, baseline, flush=True)
    button(b.BTN_SHIFT, 0)
    s.tap(b.BTN_TOP, after_ms=110)
    button(b.BTN_SHIFT, 1)
    check(0)
    s.turn(26, after_ms=140)
    check(26)
    s.knob(1, -1, after_ms=140)
    check_route = read(saved + 52 + 28 + 2, 1)[0]
    assert check_route == 49 and not any(read(ui + 14, 2))
    print('PASS both releases, Click, Back, Shift-held return, route handover', check_route, flush=True)
    return True


if __name__ == '__main__':
    main(run)
