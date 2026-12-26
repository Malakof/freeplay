#!/usr/bin/env python3
"""J73. Verify a stopped isometric keyboard phrase and its last-note reply."""

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
from vdev_jam import main, link_symbol
from vdev_jam import device, midi
from vdev_menutree import cstr
from vdev_midifx import BTN_BACK, BTN_CLICK
from vdev_options import row_index, _submenu, SUB_CURSOR


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert jam and save

    def tap(key):
        v.eve.cmd_log.clear()
        s.tap(key, hold_ms=35, after_ms=120)

    def goto(label):
        wanted = row_index(d, label)
        diff = wanted - v.r32(_submenu(d) + SUB_CURSOR)
        if diff:
            s.turn(diff, after_ms=120)
        assert v.r32(_submenu(d) + SUB_CURSOR) == wanted

    option = []

    def observe(cpu):
        if cstr(cpu, cpu.mu.reg_read(UC_ARM_REG_R2)) == 'Key Reply':
            option.append(cpu.mu.reg_read(UC_ARM_REG_R3))

    v.hook_addr(b.code('fw_menu_option_init'), observe)
    tap(BTN_CLICK)
    goto('Jam')
    tap(BTN_CLICK)
    goto('Key Reply')
    tap(BTN_CLICK)
    s.turn(1, after_ms=150)
    tap(BTN_CLICK)
    print('Menu', d.texts()[-10:])
    s.shot(str(work / 'j73-menu.png'))
    tap(BTN_BACK)
    tap(BTN_BACK)
    assert option and v.r32(option[-1]) == 1
    settings = option[-1]
    midi(d)
    s.knob(2, -40, after_ms=140)  # free keyboard device, before selecting the MIDI row
    s.pad(0, 19, hold_ms=40, after_ms=160)
    tap(11)
    tap(11)
    print('Keyboard', d.texts()[-10:], 'track', v.call_fn(link_symbol(ppf, 'cfw_pages_track')))
    s.shot(str(work / 'j73-keys.png'))
    events = []
    saved = bytes(v.mu.mem_read(save, 2376))
    clock = b.sym('fw_millis')

    def phase():
        return v.mu.mem_read(settings+8, 1)[0]

    def keyboard(cpu):
        print('Keyboard input', cpu.r32(clock), cpu.mu.reg_read(UC_ARM_REG_R1),
              cpu.mu.reg_read(UC_ARM_REG_R3), 'phase', phase())

    v.hook_addr(b.code('fw_kb_note'), keyboard)

    def midi_input(cpu):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5):
            print('MFX', cpu.r32(clock), m[0], m[4], m[6], m[7], 'phase', phase(),
                  'source', cpu.mu.mem_read(jam+71, 1)[0], 'grid', cpu.mu.mem_read(jam+1457, 1)[0],
                  'route', cpu.mu.mem_read(settings+9, 1)[0])

    v.hook_addr(link_symbol(ppf, 'cfw_mfx_msg') & ~1, midi_input)

    def hear(cpu, port):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5):
            print('Driver', cpu.r32(clock), port, m[4], m[6], m[0], m[7], 'phase', phase())
            events.append((cpu.r32(clock), port, m[4], m[6], m[7] if m[0] == 4 else 0))

    for port, driver in enumerate(('fw_midi_jack', 'fw_midi_usb')):
        v.hook_addr(b.sym(driver) & ~1, lambda cpu, p=port: hear(cpu, p))
    hle.enable_audio(v)
    s.run_ms(100)

    def pad(col, lift=False, after=55):
        v.inputs.pad(7, col, int(lift))
        s.run_ms(after)
        print('Key', col, int(lift), v.r32(clock), list(v.mu.mem_read(settings, 12)), events[-3:])

    pad(0)
    pad(3)
    pad(0, True, 400)
    assert len(events) == 3, events
    pad(3, True)
    assert len(events) == 4 and phase() == 2, events
    s.run_ms(400)
    print('Phrase', events)
    assert len(events) == 6 and all(p == ch == 0 for _, p, ch, _, _ in events)
    first, last, lift1, lift2, reply, end = events
    assert first[3] == lift1[3] != last[3] and last[3] == lift2[3] == reply[3] == end[3]
    assert [event[4] for event in events] == [100, 100, 0, 0, 76, 0]
    assert 245 <= reply[0] - lift2[0] <= 280 and 100 <= end[0] - reply[0] <= 150

    events.clear()
    pad(1)
    pad(1, True, 150)
    pad(2, after=175)
    assert len(events) == 3 and not any(ev[-1] == 76 for ev in events)
    pad(2, True, 300)
    assert events[-1][-1] == 76
    pad(4)
    assert events[-2][-1] == 0 and events[-2][3] == events[-3][3] and events[-1][-1] == 100
    pad(4, True)
    tap(11)
    s.run_ms(400)
    assert [ev[-1] for ev in events] == [100, 0, 100, 0, 76, 0, 100, 0]
    assert bytes(v.mu.mem_read(save, 2376)) == saved
    print('PASS last release, 250 ms quiet, 125 ms gate, pending and sounding cancellation, keyboard exit')
    return not v.stopped


if __name__ == '__main__':
    main(run)
