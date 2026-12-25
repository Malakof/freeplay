#!/usr/bin/env python3
"""J11. Use actual menu rows and deterministic profiler samples."""
import flows
from vdev_jam import device, main, midi, jack, link_symbol
from vdev_midifx import PLAY, K66, SCRATCH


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
    set_row(s, 2, 1)
    print(d.texts()[-24:])
    flows.close_menu(s)
    prof = 0x1fff43b8 if K66 else 0x20002cd8 if PLAY else 0x200058d8
    meter = link_symbol(ppf, 'cfw_jam_meter')
    def read():
        vp.mu.mem_write(SCRATCH, b'Pattern 123\0')
        vp.call_fn(meter, SCRATCH)
        return bytes(vp.mu.mem_read(SCRATCH, 12)).split(b'\0')[0]
    print('load', read())
    s.run_ms(1100)
    # Only the test writes to the counters. Simulate 50% audio occupancy.
    vp.w32(prof + 12, vp.r32(prof + 12) + 344)
    vp.w32(prof + 8, (vp.r32(prof + 8) + 344*1451) & 0xffffffff)
    s.run_ms(1100)
    value = read()
    print('meter', value)
    assert value == b'CPU 50%'
    s.shot(str(work / 'cpu-sim.png'))
    s.run_ms(1100)
    assert read() == b'CPU --'
    print('PASS CPU calculation and stale display')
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
    print('6/6 passed')
    return True


if __name__ == '__main__':
    main(run)
