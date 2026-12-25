#!/usr/bin/env python3
"""J17. Grid, attacks, rests, full cycle, Stop and intact step data."""
from vdev_jam import main, link_symbol
from vdev_length import jack_track, JACK
from vdev_options import open_jam, set_row
from vdev_midifx import BTN_PLAY, PLAY
from collections import Counter
from unicorn.arm_const import UC_ARM_REG_R1
import flows
import hle


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    st = d.step(8, 0)
    for k, x in [(6, 60), (0, 80), (1, 24)]:
        v.call_fn(d.vfn(st, 0x10), st, k, x)
    for i in range(2, 16):
        v.mu.mem_write(d.step(8, i), bytes(v.mu.mem_read(st, 42)))
    before = bytes(v.mu.mem_read(st, 42 * 16))
    open_jam(d)
    set_row(s, 12, 1)
    for n in (0, 1, 1):
        s.turn(1, after_ms=150)
        if n:
            s.tap(flows.BTN_ENTER, after_ms=150)
            s.turn(n, after_ms=150)
            s.tap(0, after_ms=150)
    print(d.texts()[-24:])
    s.shot(str(work / 'line.png'))
    flows.close_menu(s)
    led = link_symbol(ppf, 'cfw_line_led')
    assert v.call_fn(led, 0, 0) and not v.call_fn(led, 1, 0)
    events, offs = [], []
    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] == 4 and pkt[7]:
            events.append((pkt[6], pkt[7]))
        elif pkt[0] in (4, 5):
            offs.append(pkt[6])
    v.hook_addr(JACK, listen)
    hle.enable_audio(v)
    def play(ms, phases):
        events.clear()
        offs.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=ms)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=130)
        print('MIDI', events, offs)
        assert Counter(n for n, _ in events) == Counter(offs)
        assert events == [(60+[0, 1, 2, -1, 0][i%5], 80+[24, -12, 0][i%3]) for i in phases]
    play(520, [0, 2, 3, 4])
    open_jam(d)
    set_row(s, 13, 1)
    flows.close_menu(s)
    assert not v.call_fn(led, 0, 0)
    play(2020, range(16))
    play(520, range(4))
    assert bytes(v.mu.mem_read(st, 42 * 16)) == before
    if not PLAY:
        v.hook_addr(0x600ddf44, listen)
        for i in [0, 2, 3, 4]:
            step = d.step(8, i)
            v.call_fn(d.vfn(step, 0x10), step, 9, 32)
        play(520, range(4))
    print('9/9 passed' if PLAY else '11/11 passed')
    return not v.stopped


if __name__ == '__main__':
    main(run)
