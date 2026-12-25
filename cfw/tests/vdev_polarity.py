#!/usr/bin/env python3
"""J23. Check the POL control, the sync divider and the actual scope on the panel."""
from vdev_jam import main, device, link_symbol
from vdev_midifx import BTN_CLICK, BTN_SHIFT, BTN_TOP


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    s.tap(BTN_CLICK, after_ms=500)
    s.turn(-64, after_ms=300)
    s.turn(2, after_ms=200)
    s.tap(BTN_CLICK, after_ms=600)
    assert d.tiles() == ['LFO 1', 'MAP'], d.tiles()
    first = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data')) + 20

    def settings():
        return bytes(v.mu.mem_read(first, 32))

    def edit(delta):
        s.tap(BTN_CLICK, after_ms=120)
        s.turn(delta, after_ms=180)
        s.tap(BTN_CLICK, after_ms=120)

    old = settings()
    assert old[6:8] == bytes(2)
    s.turn(5, after_ms=140)
    edit(1)
    uni = old[:6] + b'\x55\xaa' + old[8:]
    assert settings() == uni, settings().hex()
    assert str(uni[4]) in d.texts(), d.texts()[-14:]
    s.shot(str(work / 'lfo-uni.png'))
    s.tap(BTN_TOP, after_ms=200)
    assert d.tiles() == ['LFO 2', 'MAP'] and settings() == uni
    v.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(BTN_TOP, after_ms=200)
    v.inputs.button(BTN_SHIFT, 1)
    s.run_ms(60)
    s.turn(10, after_ms=150)
    edit(-1)
    assert settings() == old
    s.shot(str(work / 'lfo-bi.png'))
    s.turn(-2, after_ms=150)
    edit(1)
    assert settings()[1] == 1
    s.turn(-3, after_ms=150)
    edit(1 if old[3] < 11 else -1)
    assert settings()[2] == old[2] and settings()[3] != old[3] and settings()[4:] == old[4:]
    print('PASS POL Bi -> Uni -> Bi, independent LFO 2, original sync divider')
    return not v.stopped


if __name__ == '__main__':
    main(run)
