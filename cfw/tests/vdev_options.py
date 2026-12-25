#!/usr/bin/env python3
"""Use the Jam menu and verify its header with no audio. jam_meter.py drives the DMA IRQ."""
from vdev_jam import device, main, midi, jack, link_symbol
from vdev_midifx import PLAY, SCRATCH
import flows


def open_jam(d):
    flows.open_menu(d.s)
    flows.enter_item(d.s, 8 if PLAY else 9)


def set_row(s, row, delta):
    flows.enter_item(s, row, after_ms=150)
    s.turn(delta, after_ms=180)
    s.tap(0, after_ms=200)


def run(ppf, work):
    d = device(ppf, work)
    s, vp = d.s, d.vp
    open_jam(d)
    print(d.texts()[-24:])
    s.shot(str(work / 'jam-options.png'))
    set_row(s, 0, 1)
    set_row(s, 1, 1)
    meter = link_symbol(ppf, 'cfw_jam_meter')

    def read():
        vp.mu.mem_write(SCRATCH, b'Pattern 123\0')
        vp.call_fn(meter, SCRATCH)
        return bytes(vp.mu.mem_read(SCRATCH, 12)).split(b'\0')[0]

    assert read() == b'Pattern 123'
    # Regression campaigns also exercise the earlier Off/On header. Only
    # images with the new duration hook offer all four diagnostic views.
    try:
        link_symbol(ppf, 'cfw_meter_start')
    except KeyError:
        print('Legacy header: Off and On only')
    else:
        for label, expected in [('Average', b'CPU --'), ('Peak', b'PK --'), ('Overruns', b'Late --'), ('Echo Loss', b'Echo 0')]:
            set_row(s, 2, 1)
            value = read()
            assert value == expected, (label, value)
            print('PASS', label, value)
        set_row(s, 2, -4)
        assert read() == b'Pattern 123'
    set_row(s, 2, 1)
    flows.close_menu(s)
    s.run_ms(1100)
    assert read() == b'CPU --'
    s.shot(str(work / 'cpu-idle.png'))
    print('PASS Off restores pattern, no fabricated CPU reading while idle')
    midi(d)
    jack(d, 0, 60)
    s.pad(0, 19, hold_ms=40, after_ms=100)
    s.tap(9, after_ms=180)
    assert vp.r32(d.sel + 12) == 0
    print('PASS selection cleared')
    s.pad(0, 19, hold_ms=40, after_ms=100)
    assert vp.r32(d.sel + 12) == 256
    for col in (10, 12, 14):
        assert not vp.call_fn(link_symbol(ppf, 'cfw_jam_pad'), d.listener, col, 0)
    print('PASS Classic passes all three pad groups to stock')
    assert not vp.stopped
    print('PASS Jam options')
    return True


if __name__ == '__main__':
    main(run)
