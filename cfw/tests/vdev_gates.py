#!/usr/bin/env python3
"""J16. Real panel gates, independent rows, transport and Jack."""
from collections import Counter
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_jam import main, device, midi, jack
from vdev_midifx import BTN_SHIFT, BTN_PLAY, STOCK_HANDLER
from vdev_sliceview import link_symbol
import hle


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    gate = link_symbol(ppf, 'cfw_gate_of')
    def edit(row, amount, want, bank=8):
        v.inputs.pad(row, 0, 0)
        s.run_ms(80)
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(80)
        v.inputs.touch(4, 0)
        s.run_ms(75)
        if amount:
            s.knob(4, amount, after_ms=150)
        v.inputs.touch(4, 1)
        s.run_ms(75)
        if want == 1:
            s.shot(str(work / 'nei.png'))
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(70)
        v.inputs.pad(row, 0, 1)
        s.run_ms(110)
        st = d.step(bank + row, 0)
        got = v.call_fn(gate, st)
        print('Gate', bank, row, got, d.texts()[-3:])
        assert got == want and d.is_on(bank + row, 0)
    s.pad(0, 0, hold_ms=40, after_ms=120)
    edit(0, 1, 3, 0)
    midi(d)
    for row in range(3):
        jack(d, row, 60 + row)
    edit(0, 1, 3)
    edit(1, 1, 1)
    edit(2, 2, 2)
    edit(1, 0, 1)
    events = []
    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5):
            events.append((4 if pkt[0] == 4 and pkt[7] else 5, pkt[6]))
    v.hook_addr(STOCK_HANDLER, listen)
    hle.enable_audio(v)
    def play(expected):
        events.clear()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=340)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=150)
        print('Jack', events)
        assert [n for k,n in events if k == 4] == expected
        assert not (Counter(expected) - Counter(n for k,n in events if k == 5))
    play([62])
    v.inputs.button(BTN_SHIFT, 0)
    s.run_ms(80)
    v.inputs.touch(4, 0)
    s.run_ms(120)
    s.shot(str(work / 'fill-held.png'))
    v.inputs.button(BTN_SHIFT, 1)
    s.run_ms(80)
    play([60, 61])
    v.inputs.touch(4, 1)
    s.run_ms(130)
    play([62])
    edit(0, 1, 4)
    play([60, 61])
    st = d.step(8, 0)
    v.call_fn(d.vfn(st, 0x10), st, 18, 27)
    play([62])
    v.call_fn(d.vfn(st, 8), st, 0)
    play([62])
    print('18/18 passed')
    return not v.stopped


if __name__ == '__main__':
    main(run)
