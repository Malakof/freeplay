#!/usr/bin/env python3
"""J14. Four phases via Jam, real Jack gates, then independent 15/16 rows."""
from vdev_jam import main, link_symbol
from vdev_length import jack_track, JACK
from vdev_options import open_jam, set_row
from vdev_midifx import PLAY, BTN_PLAY, K66, BTN_BACK
from unicorn.arm_const import UC_ARM_REG_R1
import flows
import hle


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    st = d.step(8, 0)
    for k, value in [(0, 80), (1, 120), (6, 60)]:
        v.call_fn(d.vfn(st, 0x10), st, k, value)
    open_jam(d)
    set_row(s, 7, 9)
    for n in (5, 6, 4, 0):
        s.turn(1, after_ms=150)
        if n:
            s.tap(flows.BTN_ENTER, after_ms=150)
            s.turn(n, after_ms=150)
            s.tap(0, after_ms=150)
    print(d.texts()[-24:])
    s.shot(str(work / 'cycles.png'))
    # Probe the stock heap while all menu objects are live. Disposable instance.
    alloc = 0x30c1 if K66 else 0x60021df5 if PLAY else 0x600aab65
    assert v.call_fn(alloc, 1024) and not v.stopped
    print('PASS 1 KiB extra allocation while Jam is open')
    flows.close_menu(s)
    events = []

    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5) and pkt[4] == 0:
            events.append((pkt[7] if pkt[0] == 4 else 0, cpu.audio_blocks))
    v.hook_addr(JACK, listen)
    hle.enable_audio(v)
    for _ in range(2):
        events.clear()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=360)
        print('Jack', events)
        assert len(events) == 2 and events[0][0] == 56 and abs(events[1][1]-events[0][1]-43) <= 2
        s.tap(BTN_PLAY, hold_ms=40, after_ms=200)
    assert [d.param(8, 0, k) for k in (0, 1)] == [80, 120]
    print('PASS Jack velocity, duration, Stop and intact step')
    if not PLAY:
        v.call_fn(d.vfn(st, 0x10), st, 9, 32)
        v.hook_addr(0x600ddf44, listen)
        events.clear()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=360)
        print('Synth', events)
        assert events and events[0][0] == 56
        s.tap(BTN_PLAY, hold_ms=40, after_ms=200)
        v.call_fn(d.vfn(st, 0x10), st, 9, 0)
    # First step silent. Play five real loops on a two-step track.
    s.pad(0, 19, hold_ms=40, after_ms=150)
    s.touch(10)
    s.run_ms(250)
    s.knob(10, -14, after_ms=250)
    s.tap(BTN_BACK, after_ms=150)
    v.mu.mem_write(d.step(8, 1), bytes(v.mu.mem_read(st, 42)))
    v.call_fn(d.vfn(st, 8), st, 0)
    events.clear()
    s.tap(BTN_PLAY, hold_ms=40, after_ms=1200)
    attacks = [vel for vel, _ in events if vel]
    print('Five passes', attacks)
    assert attacks == [56, 104, 104, 80, 56]
    s.tap(BTN_PLAY, hold_ms=40, after_ms=200)
    assert sum(vel == 0 for vel, _ in events) >= len(attacks)
    # End with synthetic states so they cannot affect subsequent real transport tests.
    state = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    start = v.r32(state)
    step = link_symbol(ppf, 'cfw_cycle_step')
    param = link_symbol(ppf, 'cfw_cycle_param')
    expected = [(56, 60), (104, 240), (104, 120), (80, 120)]
    for tick in range(65):
        for row, size in [(8, 15), (9, 16)]:
            track = start + row * (0xba8 if PLAY else 0xbb4)
            first = track + (0x138 if PLAY else 0x144)
            v.call_fn(step, first + tick % size * 42, track + 0x98)
            v.mu.mem_write(state + 71, bytes([row + 1]))
            result = (v.call_fn(param, 0, 80), v.call_fn(param, 1, 120))
            assert result == expected[(tick // size) % 4], (tick, row, result)
    v.mu.mem_write(state + 71, b'\x01')
    assert v.call_fn(param, 0, 80) == 80
    v.mu.mem_write(state + 71, b'\0')
    assert v.call_fn(param, 1, 120) == 120
    print('PASS four phases, wrap, rests, independent rows, sample and idle')
    print('12/12 passed' if PLAY else '13/13 passed')
    return True


if __name__ == '__main__':
    main(run)
