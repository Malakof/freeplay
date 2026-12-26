#!/usr/bin/env python3
"""A01. Context hints on the actual Jam panel while a MIDI track plays."""
from collections import Counter
import re

import flows
import hle
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_jam import main, link_symbol
from vdev_menutree import SUB_COUNT, cstr
from vdev_length import jack_track, JACK
from vdev_midifx import BTN_PLAY
from vdev_options import _submenu, open_jam, row_index, set_row


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    st = d.step(8, 0)
    for k, value in [(0, 80), (1, 60), (6, 60)]:
        v.call_fn(d.vfn(st, 0x10), st, k, value)

    reported = []
    v.hook_addr(link_symbol(ppf, 'cfw_toast'),
                lambda cpu: reported.append(cstr(cpu, cpu.mu.reg_read(UC_ARM_REG_R0))))

    def adjust(name, delta, pattern, image=None):
        reported.clear()
        first = len(d.texts())
        set_row(d, name, delta)
        drawn = d.texts()[first:]
        matches = [t for t in drawn if re.fullmatch(pattern, t)]
        assert matches and matches[-1] in reported, (name, pattern, reported, drawn[-35:])
        print('PASS', name, matches[-1])
        if image:
            s.shot(str(work / (image + '.png')))

    open_jam(d)
    labels = ['Perform FX', 'Keep Selection', 'ARP Latch', 'Random Steps', 'Gate Pattern', 'Vel Pattern',
              'Cycles', 'Cycle 1', 'Cycle 2', 'Cycle 3', 'Cycle 4', 'Line', 'Advance', 'Groove', 'Phrase',
              'Pulse Tools', 'Audio CPU', 'LED palette', 'Auto Fill', 'Pulse Avoid', 'Vary Links',
              'Chain', 'Energy', 'Accent Reply', 'TRG Half', 'Wander Home', 'Key Reply', 'USB Grid']
    count = v.r32(_submenu(d) + SUB_COUNT)
    assert count == len(labels), (count, len(labels))
    assert [row_index(d, label) for label in labels] == list(range(len(labels)))
    s.shot(str(work / 'jam.png'))
    adjust('Cycles', 1, 'M1 No effect --')
    adjust('Cycle 1', 1, 'M1 (Restart|Wait) --')
    adjust('Line', 1, 'M1 No effect --')
    adjust('Advance', 1, 'M1 No effect --')
    adjust('Groove', 1, 'M1 (Restart|Hit 1) --')
    flows.close_menu(s)
    events = []

    def hear(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5) and pkt[4] == 0:
            events.append((4 if pkt[0] == 4 and pkt[7] else 5, pkt[6]))

    v.hook_addr(JACK, hear)
    hle.enable_audio(v)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=500)
    assert events[:2] == [(4, 60), (5, 60)], events
    open_jam(d)
    adjust('Cycle 2', 1, 'M1 Turn [1-4] Jack 1', 'turn')
    adjust('Phrase', 1, 'M1 Hit [1-9][0-9]* Jack 1', 'hit')
    adjust('Line', -1, 'Line Off')
    adjust('Cycles', 8, 'All MIDI / per track|All M[1-8] (Restart|Wait|Turn 1) .*')
    adjust('Cycles', -9, 'Cycles Off')
    # A grid tick may already have consumed the reset by the time the
    # foreground reports it. Only the first turn can have started.
    adjust('Cycles', 1, 'M1 (Restart|Wait|Turn 1) Jack 1')
    flows.close_menu(s)
    assert not d.menu_is_open()
    before = len(events)
    s.run_ms(2400)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=600)
    print('Jack', events)
    assert len(events) > before
    held = Counter()
    for kind, note in events:
        held[note] += 1 if kind == 4 else -1
        assert held[note] >= 0, events
    assert not any(held.values()), events
    return not v.stopped


if __name__ == '__main__':
    main(run)
