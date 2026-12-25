#!/usr/bin/env python3
"""Continuous sequencer playback, real driver entry points, no call_fn clock shortcut.

Run with VPLAY_PROFILE set, a separate VPLAY_DIR and the matching link.map.
Three transports of 24 s each. The two ports deliberately share channel numbers.
"""
from collections import Counter
import boards
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_jam import main, link_symbol
from vdev_length import jack_track
from vdev_midifx import BTN_PLAY, PLAY
import hle


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    # Copy the actual first Jack trig. Set port/channel, velocity, length and
    # pitch through the step setter. Each row has a disjoint note range.
    sample = bytes(v.mu.mem_read(d.step(8, 0), 42))
    defs = [('jack', 0), ('usb', 0), ('jack', 1), ('usb', 1),
            ('jack', 2), ('usb', 2), ('jack', 3), ('usb', 3)]
    if not PLAY:
        defs[-1] = ('synth', 0)
    destinations = {'jack': 0, 'usb': 16, 'synth': 32}
    expected = {}
    for row, (port, channel) in enumerate(defs):
        expected[port, channel] = pitches = [36 + 7 * row + i % 4 for i in range(16)]
        for col, pitch in enumerate(pitches):
            st = d.step(8 + row, col)
            v.mu.mem_write(st, sample)
            for k, x in [(9, destinations[port] + channel), (0, 85), (1, 24), (6, pitch)]:
                v.call_fn(d.vfn(st, 0x10), st, k, x)
    sent, stopped, errors = Counter(), Counter(), []
    held = set()
    seen = Counter()

    def listen(cpu, port):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        route = (port, m[4])
        key = (*route, m[6])
        if m[0] == 6 and m[6] == 123:
            stopped[route] += 1
        if m[0] not in (4, 5):
            return
        if m[0] == 4 and m[7]:
            if key in held or route not in expected or m[6] != expected[route][sent[route] % 16]:
                errors.append(('unexpected attack', key, sent[route]))
            held.add(key)
            sent[route] += 1
        elif key not in held:
            errors.append(('orphan off', key))
        else:
            held.remove(key)
            seen['off'] += 1

    for port in ['jack', 'usb']:
        v.hook_addr(b.code('fw_midi_' + port), lambda cpu, p=port: listen(cpu, p))
    if not PLAY:
        v.hook_addr(b.code('fw_synth_in'), lambda cpu: listen(cpu, 'synth'))
    for name in ('app_update', 'fault', 'boot_display'):
        v.hook_addr(link_symbol(ppf, 'cfw_' + name) & ~1,
                    lambda cpu, k=name: seen.update([k]))
    hle.enable_audio(v)
    total = 0
    for cycle in range(3):
        sent.clear()
        stopped.clear()
        start = v.ms
        s.tap(BTN_PLAY, hold_ms=40, after_ms=60)
        for i in range(24):
            before = seen['app_update']
            s.run_ms(900 if i == 0 else 1000)
            assert not v.stopped and not seen['fault'] and not seen['boot_display'], (seen, v.stopped)
            assert seen['app_update'] > before, (cycle, i, seen)
            assert not errors, errors[:8]
            if i == 0 or i % 4 == 3:
                print(cycle + 1, v.ms - start, 'ms', sum(sent.values()), 'attacks', seen['off'], 'offs')
            assert set(sent) == set(expected), sent
            assert all(abs(n - 8 * (i + 1)) <= 1 for n in sent.values()), sent
        s.tap(BTN_PLAY, hold_ms=40, after_ms=350)
        assert not errors and not held, (errors[:8], held)
        assert all(stopped[r] for r in expected), stopped
        total += sum(sent.values())
        assert total == seen['off'], (total, seen)
        print('Stop', cycle + 1, sent, sum(stopped.values()), 'CC123')
        prior = sent.copy()
        s.run_ms(250)
        assert not v.stopped and not errors and not held and prior == sent, (v.stopped, errors[:8], held)
    print('PASS 72 s, three transports, eight tracks,', total, 'matched pairs', seen)
    return not (seen['fault'] or seen['boot_display'] or v.stopped)


if __name__ == '__main__':
    main(run)
