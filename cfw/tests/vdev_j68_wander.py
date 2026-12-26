#!/usr/bin/env python3
"""J68. Control Wander and reclaim an envelope through a booted Matrix."""
import boards
import hle
import flows
from vdev_jam import main, device, link_symbol
from vdev_midifx import BTN_PLAY, BTN_CLICK
from vdev_options import SUB_CURSOR, _submenu, row_index


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    ui = v.call_fn(link_symbol(ppf, 'cfw_mod_ui'))
    saved = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    s.tap(BTN_CLICK, after_ms=150)
    for name in ('Jam', 'Wander Home'):
        delta = row_index(d, name) - v.r32(_submenu(d) + SUB_CURSOR)
        if delta:
            s.turn(delta, after_ms=100)
        s.tap(BTN_CLICK, after_ms=100)
    s.turn(2, after_ms=100)
    v.eve.cmd_log.clear()
    s.tap(BTN_CLICK, after_ms=180)
    s.shot(str(work/'wander-menu.png'))
    print('Wander Home', d.texts()[-24:])
    flows.close_menu(s)
    s.pad(2, 19, hold_ms=50, after_ms=140)
    s.tap(b.BTN_TOP, after_ms=250)
    s.turn(2, after_ms=100)
    s.tap(BTN_CLICK, after_ms=100)
    s.turn(-100, after_ms=140)
    s.tap(BTN_CLICK, after_ms=100)
    s.tap(b.BTN_BOT, after_ms=200)
    for k, value in ((12, 35), (13, -25)):
        s.knob(k, value, after_ms=130)
    before = bytes(v.mu.mem_read(saved, 2376))
    assert before[24] == 0 and before[92:94] == bytes((35, 231))

    def status(name):
        h = int.from_bytes(v.mu.mem_read(ui+14, 2), 'little')
        print(name, h & 255, hex(h), d.texts()[-20:])
        s.shot(str(work/(name+'.png')))
        assert before == bytes(v.mu.mem_read(saved, 2376))
        return h

    hle.enable_audio(v)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=150)
    v.inputs.button(b.BTN_SHIFT, 0)
    s.run_ms(95)
    s.tap(b.BTN_TOP, after_ms=95)
    v.inputs.button(b.BTN_SHIFT, 1)
    s.run_ms(95)
    s.turn(80, after_ms=155)
    assert status('hand') == 0x8250
    s.tap(BTN_CLICK, hold_ms=35, after_ms=250)
    h = status('wander')
    assert h >> 8 == 0xa2 and 0 < (h & 255) < 80
    s.tap(BTN_CLICK, hold_ms=35, after_ms=250)
    home = status('home')
    assert home >> 8 == 0xc2 and (home & 255) < (h & 255)
    s.turn(10, after_ms=145)
    h = status('takeover')
    assert h >> 8 == 0x82
    s.run_ms(240)
    assert status('taken') == h
    s.tap(BTN_PLAY, hold_ms=35, after_ms=150)
    assert status('stop') == 0
    print('PASS HAND, Wander, Home, manual takeover and Stop')
    return not v.stopped


if __name__ == '__main__':
    main(run)
