#!/usr/bin/env python3
"""J9/J10. Save a tagged step, change RAM, then reload the saved pattern."""
from vdev_jam import main
from vdev_length import jack_track
from vdev_midifx import BTN_SHIFT
import flows
import sdcard


def run(ppf, work):
    d = jack_track(ppf, work)
    vp, s, st = d.vp, d.s, d.step(8, 0)
    vp.call_fn(d.vfn(st, 0x10), st, 10, 3)
    vp.call_fn(d.vfn(st, 0x10), st, 1, 240)
    s.pad(0, 3, hold_ms=30, after_ms=100)
    vp.inputs.pad(0, 0, 0)
    s.run_ms(100)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(70)
    s.knob(7, 32, after_ms=120)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(100)
    vp.inputs.pad(0, 0, 1)
    s.run_ms(350)
    assert d.param(8, 0, 11) == 0x4a20
    print('PASS tagged Inv Down Strum on the old MIDI step')

    def file_menu(index):
        flows.close_menu(s)
        s.run_ms(300)
        flows.open_menu(s)
        flows.enter_item(s, 0, after_ms=500)
        flows.enter_item(s, index, after_ms=1000)

    file_menu(2)
    s.tap(9, after_ms=450)
    s.tap(0, after_ms=1500)
    project = None
    for _ in range(10):
        names = sdcard.ls(vp.card.path, '/Projects')
        project = next((ln.split()[0].rstrip('/') for ln in names.splitlines() if ln.startswith('Project')), None)
        if project:
            break
        s.run_ms(850)
    assert project, names
    s.run_ms(1100)
    pattern = sdcard.read_file(vp.card.path, f'/Projects/{project}/PATTERNS/0.pattern')
    assert pattern and b'\x20\x4a' in pattern
    print('PASS Inv Down Strum field in saved pattern')

    def rows():
        q = vp.r32(vp.profile['cfw_ram'] + 0x18)
        n, arr = (vp.r32(q + 0x38), vp.r32(q + 0x58)) if q else (0, 0)
        names = [bytes(vp.mu.mem_read(vp.r32(arr + 4*i), 40)).split(b'\0')[0].decode('latin1')
                 for i in range(min(n, 40))]
        return (vp.r32(q + 0x34) if q else 0), names

    vp.mu.mem_write(st + 20, bytes([1, 0x4a]))
    assert d.param(8, 0, 11) == 0x4a01
    file_menu(1)
    cur, names = rows()
    if '/Projects' in names:
        s.turn(names.index('/Projects') - cur, after_ms=300)
        s.tap(6, after_ms=1000)
        cur, names = rows()
    s.turn(names.index('/' + project) - cur, after_ms=300)
    s.tap(9, after_ms=1500)
    for _ in range(12):
        s.run_ms(650)
        if d.param(8, 0, 11) == 0x4a20:
            break
    assert not vp.stopped and d.is_on(8, 0) and d.param(8, 0, 11) == 0x4a20 and d.param(8, 0, 10) == 3
    print('PASS Open Project restores Inv Down Strum and the major chord')
    print('3/3 passed')
    return True


if __name__ == '__main__':
    main(run)
