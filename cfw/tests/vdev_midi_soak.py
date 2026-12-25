#!/usr/bin/env python3
"""Exercise the actual MIDI engine for one hour of its 44.1 kHz clock.

Advance the 128-frame callback directly. Record and return at the stock
driver entries because call_fn cannot service UART or USB interrupts.
This complements vdev_midi_live.py, which runs the panel and transport.
"""
from collections import Counter
import os
import struct
import boards
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_jam import device, link_symbol, main
from vdev_midifx import DEV_VT, USB_VT, K66, MFX_PTR, SCRATCH

BLOCK = 128
RATE = 44100
MASK = (1 << 32) - 1
ON, OFF, CC = 4, 5, 6


def run(ppf, work):
    d = device(ppf, work)
    v = d.vp
    board = boards.of(v)
    mx = v.r32(v.profile['cfw_ram'] + MFX_PTR)
    settings = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data')) + 588
    tick_fn = link_symbol(ppf, 'cfw_mfx_tick')
    base = 0x1fff0000 if K66 else 0x20000000
    data = bytes(v.mu.mem_read(base, 0x40000 if K66 else 0x80000))
    ports = [(v.r32(vt), base + data.index(struct.pack('<I', vt))) for vt in (DEV_VT, USB_VT)]
    held, stats = Counter(), Counter()
    errors = []

    def output(cpu, port):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        route = port, m[4]
        key = (*route, m[6])
        if m[4] > 15 or m[6] > 127 or m[7] > 127:
            errors.append(('invalid data', list(m)))
        if m[0] == ON and m[7]:
            stats[port, ON] += 1
            if held[key]:
                errors.append(('duplicate attack', key))
            held[key] += 1
            by_channel[route] += 1
        elif m[0] in (ON, OFF):
            stats[port, OFF] += 1
            held[key] -= 1
            if held[key] < 0:
                errors.append(('unpaired off', key))
        elif m[0] == CC:
            stats[port, CC] += 1
            if m[6] == 123 and any(n for k, n in held.items() if k[:2] == route):
                errors.append(('still sounding at CC123', route))
        else:
            errors.append(('unexpected message', list(m)))
        cpu.mu.reg_write(UC_ARM_REG_R0, 0)
        cpu.mu.reg_write(UC_ARM_REG_PC, cpu.mu.reg_read(UC_ARM_REG_LR))

    for port, name in enumerate(('jack', 'usb')):
        v.hook_addr(board.code('fw_midi_' + name), lambda cpu, p=port: output(cpu, p))
    for name in ('cfw_fault', 'cfw_boot_display'):
        v.hook_addr(link_symbol(ppf, name) & ~1, lambda cpu, k=name: errors.append(k))

    def msg(port, kind, ch, note, velocity=0):
        v.mu.mem_write(SCRATCH, struct.pack('<IBBBB', kind, ch, 0, note, velocity))
        v.call_fn(*ports[port], SCRATCH, max_insns=100000)
        assert not errors and not v.stopped, (cycle, errors[:4], v.stopped)

    def advance(count):
        for _ in range(count):
            v.call_fn(tick_fn, max_insns=100000)
            assert not v.stopped and not errors, (cycle, v.stopped, errors[:4])

    seconds = int(os.environ.get('SOAK_SECONDS', '3600'))
    assert seconds >= 2
    # Start near the unsigned sample-clock wrap, with no pending voices.
    start = (1 << 32) - 16384
    v.w32(mx + 4, start)
    # One cycle is 640 audio blocks. Each port plays the same channels and pitches.
    cycles = (seconds * RATE + 640 * BLOCK - 1) // (640 * BLOCK)
    for cycle in range(cycles):
        tempo = (90, 120, 144, 174)[cycle % 4]
        v.w32(mx + 8, 60 * RATE // tempo)
        # Half the cycles fill all 32 queue slots. In the rest each port
        # gets both repeats, unless explicitly cancelled mid-repeat.
        saturated = bool(cycle & 2)
        by_channel = Counter()
        repeats = 8 if saturated else 2
        mode = cycle % 7
        v.w32(settings, 0x80000a21 | ((mode & 3) << 2) | ((mode >> 2) << 29))
        v.w32(settings + 4, 0x80000002 | ((repeats - 1) << 13) | (25 << 24))
        v.w32(settings + 8, 0)
        pitch = 40 + cycle % 23
        first = (cycle ^ (cycle >> 2)) % 2
        before = stats.copy()
        for p in (first, 1-first):
            for interval in (0, 3, 7, 12):
                msg(p, ON, 0, pitch + interval, 100)
            msg(p, CC, 2, 74, cycle % 128)
            for i in range(3 if saturated else 1):
                msg(p, ON, 1, pitch + 2*i, 80)
                msg(p, OFF, 1, pitch + 2*i)
        delay = (60 * RATE // tempo) // 4
        cut = (delay + BLOCK - 1) // BLOCK + 2
        advance(cut)
        if not saturated:
            assert all(held[p, 1, pitch + 12] == 1 for p in (0, 1))
        if cycle & 1:
            for interval in (0, 3, 7, 12):
                msg(first, OFF, 0, pitch + interval)
            assert not any(n for k, n in held.items() if k[:2] == (first, 0))
        # Cancel one destination during a repeat. The other arp must continue.
        for ch in (0, 1):
            msg(first, CC, ch, 123)
        partial = stats.copy()
        advance(160)
        assert stats[first, ON] == partial[first, ON]
        assert stats[1-first, ON] > partial[1-first, ON]
        if not saturated:
            assert by_channel[first, 1] == 2 and by_channel[1-first, 1] == 3, by_channel
        else:
            assert by_channel[first, 1] == 5 and by_channel[1-first, 1] == 3, by_channel
        for ch in (0, 1):
            msg(1-first, CC, ch, 123)
        # Restart on exactly the old pitch. Note On with velocity 0 is also an Off.
        v.w32(settings + 4, 0)
        for p in (0, 1):
            msg(p, ON, 1, pitch, 72)
        quiet = stats.copy()
        advance(470 - cut)
        assert stats == quiet, (cycle, 'stale event after restart', stats, quiet)
        for p in (0, 1):
            msg(p, ON if cycle % 2 else OFF, 1, pitch)
            assert stats[p, ON] - before[p, ON] >= 4
        advance(10)
        assert not any(held.values()), (cycle, +held)
        assert v.r32(mx + 4) == (start + (cycle + 1) * 640 * BLOCK) & MASK
        if not cycle or (cycle + 1) % 100 == 0:
            print(cycle + 1, 'cycles', round((cycle + 1) * 640 * BLOCK / RATE, 2), 's', dict(stats))
    for p in (0, 1):
        assert stats[p, ON] == stats[p, OFF] and stats[p, CC] == 3 * cycles
    print('PASS', cycles, 'cycles', cycles * 640, 'audio blocks', dict(stats))
    return True


if __name__ == '__main__':
    main(run)
