#!/usr/bin/env python3
"""J13. Actual isometric grid through ARP, including replacement and exit."""
from vdev_jam import main, link_symbol
from vdev_length import jack_track
from vdev_options import open_jam, set_row
from vdev_midifx import PLAY, STOCK_HANDLER, BTN_PLAY, K66
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R3
from collections import Counter
import flows
import hle


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    open_jam(d)
    set_row(d, 'ARP Latch', 1)
    print(d.texts()[-24:])
    s.shot(str(work / 'latch-menu.png'))
    flows.close_menu(s)
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    for offset in ([588] if PLAY else [588, 1332]):
        v.w32(save + offset, 0x80000a21)
    s.pad(0,19,hold_ms=40,after_ms=160)
    s.knob(2,-40,after_ms=140)
    s.tap(11,after_ms=240)
    s.tap(11,after_ms=240)
    route = v.call_fn(link_symbol(ppf, 'cfw_latch_route'))
    print('route', route, d.texts()[-9:])
    assert route in (0,32)
    events = []
    def listen(cpu):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4,5):
            events.append((4 if m[0]==4 and m[7] else 5, m[6]))
    v.hook_addr(STOCK_HANDLER, listen)
    if not PLAY:
        v.hook_addr(0x600ddf44, listen)
    hle.enable_audio(v)
    def chord(notes):
        for i in notes:
            v.inputs.pad(7,i,0)
            s.run_ms(50)
        for i in notes:
            v.inputs.pad(7,i,1)
            s.run_ms(50)
    def listen_after():
        s.run_ms(160)
        start = len(events)
        s.run_ms(560)
        return [n for k,n in events[start:] if k==4]
    chord([0,2,4])
    a = listen_after()
    print('latched', a, events[:12])
    assert len(set(a))==3
    v.inputs.pad(7, 0, 0)
    s.run_ms(50)
    for _ in range(10):
        chord([2])
    chord([4])
    v.inputs.pad(7, 0, 1)
    assert set(listen_after()) == set(a)
    print('PASS ten re-strikes under a held key')
    chord([6])
    b = listen_after()
    print('replacement', b)
    assert len(b)>=3 and len(set(b))==1 and b[0] not in a
    s.tap(11,after_ms=210)
    assert not listen_after()
    assert not (Counter(n for k,n in events if k==4)-Counter(n for k,n in events if k==5))
    print('PASS chord held, replaced and released')
    s.tap(11,after_ms=180)
    s.tap(11,after_ms=180)
    chord([1])
    assert listen_after()
    v.call_fn(link_symbol(ppf, 'cfw_jam_stop'))
    assert not listen_after() and not v.stopped
    print('PASS stop')
    v.inputs.pad(7, 1, 0)
    s.run_ms(160)
    v.call_fn(link_symbol(ppf, 'cfw_jam_stop'))
    s.run_ms(100)
    v.inputs.pad(7, 1, 1)
    assert not listen_after()
    print('PASS stop with a held key')
    # Two pads a fourth apart on adjacent rows give one pitch.
    for r, c in ((7, 3), (6, 0), (7, 5)):
        v.inputs.pad(r, c, 0)
        s.run_ms(50)
    both = listen_after()
    print('unison', both)
    assert len(set(both)) == 2 and all(x != y for x, y in zip(both, both[1:]))
    for r, c in ((7, 3), (6, 0), (7, 5)):
        v.inputs.pad(r, c, 1)
        s.run_ms(50)
    assert set(listen_after()) == set(both)
    st = d.step(8, 0)
    v.call_fn(d.vfn(st, 8), st, 0)
    s.tap(BTN_PLAY, after_ms=150)
    played = listen_after()
    print('Play', played)
    assert set(played) == set(both)
    v.inputs.pad(7, 1, 0)
    s.run_ms(150)
    s.tap(BTN_PLAY, after_ms=150)
    v.inputs.pad(7, 1, 1)
    assert not listen_after()
    print('PASS unison, Play and Stop with a held key')
    assert not (Counter(n for k,n in events if k==4)-Counter(n for k,n in events if k==5))
    # Leaving View while both fingers are still down must send exactly one Off.
    keys = []
    addr = 0x23334 if K66 else 0x60049018 if PLAY else 0x600d2394
    v.hook_addr(addr, lambda cpu: keys.append((cpu.mu.reg_read(UC_ARM_REG_R1),
                                              cpu.mu.reg_read(UC_ARM_REG_R3))))
    for r, c in ((7, 3), (6, 0)):
        v.inputs.pad(r, c, 0)
        s.run_ms(65)
    s.tap(11, after_ms=190)
    print('keyboard', keys)
    assert len(keys) == 2 and keys[0][1] == 1 and keys[1] == (keys[0][0], 0)
    print('15/15 passed')
    return True


if __name__ == '__main__':
    main(run)
