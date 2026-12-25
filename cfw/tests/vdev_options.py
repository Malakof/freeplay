#!/usr/bin/env python3
"""Use the Jam menu and verify its header with no audio. jam_meter.py drives the DMA IRQ."""
from vdev_jam import device, main, midi, jack, link_symbol
from vdev_midifx import SCRATCH
from vdev_menutree import ITEM_TYPE, SCR_SUBMENU, SUB_COUNT, SUB_LABELS, TYPE_SUBMENU, cstr
import flows

SUB_CURSOR = 0x54  # layout.h


def _submenu(d):
    # layout.h. While editing a value the current item is the option, not the list.
    assert d.menu_is_open(), 'expected an open menu'
    v = d.vp
    screen = v.r32(v.r32(d.listener + 8) + 0x10)
    sub = v.r32(screen + SCR_SUBMENU)
    assert v.mu.mem_read(sub + ITEM_TYPE, 1)[0] == TYPE_SUBMENU, 'expected a menu list'
    return sub


def row_index(d, label):
    """Read the current firmware labels afresh, including on earlier menu layouts."""
    v, sub = d.vp, _submenu(d)
    count, labels = v.r32(sub + SUB_COUNT), v.r32(sub + SUB_LABELS)
    assert 0 < count < 64 and labels, (label, count, labels)
    names = [cstr(v, v.r32(labels + 4 * i)) for i in range(count)]
    assert names.count(label) == 1, (label, names)
    return names.index(label)


def open_jam(d):
    flows.open_menu(d.s)
    flows.enter_item(d.s, row_index(d, 'Jam'))


def select_row(d, label):
    """Move the encoder from the remembered cursor without opening the option."""
    target = row_index(d, label)
    sub = _submenu(d)
    current = d.vp.r32(sub + SUB_CURSOR)
    assert current < d.vp.r32(sub + SUB_COUNT), (label, current)
    distance = target - current
    for _ in range(abs(distance)):
        d.s.turn(1 if distance > 0 else -1, after_ms=150)
    current = d.vp.r32(_submenu(d) + SUB_CURSOR)
    assert current == target, (label, target, current)


def set_row(d, label, delta):
    """Enter a named option, turn by delta detents and confirm on the panel."""
    select_row(d, label)
    d.s.tap(flows.BTN_ENTER, after_ms=150)
    d.s.turn(delta, after_ms=180)
    d.s.tap(flows.BTN_ENTER, after_ms=200)


def run(ppf, work):
    d = device(ppf, work)
    s, vp = d.s, d.vp
    open_jam(d)
    print(d.texts()[-24:])
    s.shot(str(work / 'jam-options.png'))
    set_row(d, 'Perform FX', 1)
    set_row(d, 'Keep Selection', 1)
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
            set_row(d, 'Audio CPU', 1)
            value = read()
            assert value == expected, (label, value)
            print('PASS', label, value)
        set_row(d, 'Audio CPU', -4)
        assert read() == b'Pattern 123'
    set_row(d, 'Audio CPU', 1)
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
