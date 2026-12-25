#!/usr/bin/env python3
"""J24: change LED palette with a live Pulses preview, then restore Default."""
from vdev_jam import main, link_symbol
from vdev_length import jack_track
from vdev_midifx import BTN_SHIFT
from vdev_options import open_jam, set_row
import flows
import viewer


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    first = d.step(8, 0)
    v.call_fn(d.vfn(first, 0x10), first, 6, 60)

    def state():
        return bytes(v.mu.mem_read(save, 2376)), bytes(v.mu.mem_read(first, 42 * 64))

    open_jam(d)
    set_row(d, 'Pulse Tools', 1)
    flows.close_menu(s)
    s.pad(0, 19, hold_ms=40, after_ms=180)
    before = state()
    v.inputs.button(BTN_SHIFT, 0)
    s.run_ms(75)
    for k, delta in [(13, 1), (12, 1), (13, 1), (12, 1), (10, 3)]:
        v.inputs.touch(k, 0)
        s.run_ms(60)
        s.knob(k, delta, after_ms=140)
        v.inputs.touch(k, 1)
        s.run_ms(60)
    v.inputs.button(BTN_SHIFT, 1)
    s.run_ms(180)
    old = viewer.leds(v)[:16]
    assert list(old[0]) == [255, 32, 115] and list(old[1]) == [50, 5, 24], old
    for name, delta, pin, rest in [('Red-Green', 1, [255,176,0], [51,35,0]),
                                   ('Blue-Yellow', 1, [255,36,0], [51,7,0]),
                                   ('Default', -2, [255,32,115], [50,5,24])]:
        open_jam(d)
        set_row(d, 'LED palette', delta)
        assert name in d.texts(), d.texts()[-10:]
        s.shot(str(work / ('palette-' + name.lower() + '.png')))
        flows.close_menu(s)
        s.run_ms(300)
        pads = viewer.leds(v)[:16]
        assert list(pads[0]) == pin and list(pads[1]) == rest and list(pads[2]) == [255]*3, pads
        assert list(map(any, pads)) == list(map(any, old)) and state() == before
        if name == 'Default':
            assert pads == old
        print('PASS', name, pads)
    return not v.stopped


if __name__ == '__main__':
    main(run)
