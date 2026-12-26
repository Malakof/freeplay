#!/usr/bin/env python3
"""Plain chord release during a two-octave Step ARP. No transport restart.

Run against each board image and its own link map. Direct MIDI calls use
the same input methods as instrument tracks, with an explicit track only
while sending attacks. A final panel run exercises the actual scheduler.
"""
import struct

import boards
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_chord import setup
from vdev_jam import device, link_symbol, main
from vdev_midifx import BTN_PLAY, DEV_VT, USB_VT, K66, MFX_PTR, PROF

EXPIRY = {
    'playplus-1.3.0': (0x6010d7c8, 0x6010d7f2),
    'play-1.6.0-rt': (0x60070e2c, 0x60070e56),
    'play-1.6.0-k66': (0x4b21c, 0x4b244),
}[PROF]
ON, OFF, CC = 4, 5, 6
SCRATCH = 0x0ffe1000  # private virtual page beyond vplay.ISR_RET


def direct(ppf, work):
    d = device(ppf, work)
    v = d.vp
    board = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    mx = v.r32(v.profile['cfw_ram'] + MFX_PTR)
    cfg = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data')) + 588
    tick_fn = link_symbol(ppf, 'cfw_mfx_tick')
    v.mu.mem_map(SCRATCH, 4096)
    v.mu.reg_write(UC_ARM_REG_CPSR, v.mu.reg_read(UC_ARM_REG_CPSR) & ~128)
    v.w32(mx + 8, 8192)  # 16 blocks per sixteenth, 10 blocks for the gate
    v.w32(mx + 4, (1 << 32) - 25 * 128)
    base = 0x1fff0000 if K66 else 0x20000000
    data = bytes(v.mu.mem_read(base, 0x40000 if K66 else 0x80000))
    ports = [(v.r32(vt), base + data.index(struct.pack('<I', vt))) for vt in (DEV_VT, USB_VT)]
    events, velocities = [], []

    def hear(cpu, port):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        assert not cpu.irq_masked(), ('driver under PRIMASK', list(m))
        kind = OFF if m[0] == ON and not m[7] else m[0]
        events.append((kind, m[6], port, m[4]))
        velocities.append(m[7])
        cpu.mu.reg_write(UC_ARM_REG_R0, 0)
        cpu.mu.reg_write(UC_ARM_REG_PC, cpu.mu.reg_read(UC_ARM_REG_LR))

    for p, name in enumerate(('jack', 'usb')):
        v.hook_addr(board.code('fw_midi_' + name), lambda cpu, port=p: hear(cpu, port))

        assert ports[p][0] == (link_symbol(ppf, ('cfw_g_' if K66 else '') + 'cfw_midi_' + name) | 1)
    if PROF.startswith('playplus'):
        ports.append((v.r32(0x200022e0), 0x20042398))
        assert ports[2][0] == (link_symbol(ppf, 'cfw_synth_in8') | 1)
        v.hook_addr(0x600ddf44, lambda cpu: hear(cpu, 2))

    def msg(kind, note, vel=0, port=0, ch=0):
        v.mu.mem_write(SCRATCH, struct.pack('<IBBBB', kind, ch, 0, note, vel))
        v.call_fn(*ports[port], SCRATCH, max_insns=100000)
        assert not v.stopped, v.stopped

    # Exercise stock expiration, including the actual indirect call. Arbitrary
    # input messages have only eight bytes and must never be treated as gates.
    expire, ret = EXPIRY
    assert v.mu.mem_read(ret - 8, 8) == bytes.fromhex('a86803681b689847')
    v.w32(jam, v.r32(d.sel + 0x5c))
    steps = [d.step(8 + row, 0) for row in (0, 1)]

    def release(note=72, row=0, port=0, ch=0, zero=False, offset=0):
        record = SCRATCH + 128
        v.mu.mem_write(SCRATCH, struct.pack('<III', record, record + 24, record + 24))
        v.mu.mem_write(record, struct.pack('<IIBBBBIII', 1, ON if zero else OFF, ch, 0, note,
                                          0 if zero else 95, ports[port][1], steps[row] + offset, 0))
        v.call_fn(expire, SCRATCH, 1, max_insns=100000)
        assert not v.stopped and v.r32(SCRATCH + 4) == record, v.stopped

    def chord(notes, style=0, row=0, port=0):
        # jam.h, just the transient source, art and first set by cfw_jam_trigger.
        v.mu.mem_write(jam + 71, bytes([9 + row]))
        v.mu.mem_write(jam + 465, bytes([style, 1]))
        for note in notes:
            msg(ON, note, 90, port=port)
        v.mu.mem_write(jam + 71, b'\0')
        v.mu.mem_write(jam + 465, b'\0')

    def tick(n):
        for _ in range(n):
            v.call_fn(tick_fn, max_insns=100000)
            assert not v.stopped, v.stopped

    def expect(*want):
        assert events == list(want), ('expected', want, 'got', events)
        events.clear()
        velocities.clear()

    def gate(style=15, notes=(60, 64, 67), pitch=72):
        tick(2)
        chord(notes, style)
        tick(16 * len(notes) + 1)
        expect(*[(kind, p, 0, 0) for p in notes for kind in (ON, OFF)], (ON, pitch, 0, 0))

    def stop():
        msg(CC, 123)
        tick(1)
        expect((CC, 123, 0, 0))

    tick(1)  # settle the reset left by the boot snapshot
    off = (OFF, 72, 0, 0)
    for style in (15, 16, 1):
        for copies in (1, 2, 4):
            chord([72] * copies)
            expect(*[(ON, 72, 0, 0)] * copies)
            gate(style, (60,) if style == 1 else (60, 64, 67))
            for i in range(copies):
                release(zero=not i)
            tick(9)
            # Three extra releases per gate, then fall back to stock.
            expect(*[off] * max(0, copies - 3))
            tick(1)
            expect(*[off] * (1 + min(copies, 3)))
            stop()
    print('PASS both octave styles, single note, clock wrap, zero-velocity Off, unisons and fourth-Off fallback')

    for port in range(1, len(ports)):
        chord([72], port=port)
        expect((ON, 72, port, 0))
        chord([60], style=15, port=port)
        tick(17)
        expect((ON, 60, port, 0), (OFF, 60, port, 0), (ON, 72, port, 0))
        msg(OFF, 72, port=port)
        expect((OFF, 72, port, 0))
        if port == 2:
            v.call_fn(v.r32(0x200022c4 + 12), 0x20042390, SCRATCH)
            expect((OFF, 72, port, 0))
        release(port=port)
        expect()
        tick(10)
        expect(*[(OFF, 72, port, 0)] * 2)
        stop()
    print('PASS scheduled and live releases on all available device slots')

    for port in range(len(ports)):
        for style in range(29, 33):
            pitch, voiced = (72, (64, 67, 72)) if style & 1 else (55, (55, 60, 64))
            chord([pitch], port=port)
            expect((ON, pitch, port, 0))
            chord([60, 64, 67], style=style, port=port)
            tick(5)
            expect(*[(ON, key, port, 0) for key in voiced])
            release(pitch, port=port, zero=style >= 31)
            expect()
            for row, offset in ((1, 0), (0, 1), (0, 64 * 42)):
                release(pitch, row=row, port=port, offset=offset)
                assert velocities == [95], (row, port, offset, velocities)
                expect((OFF, pitch, port, 0))
            msg(CC, 123, port=port)
            tick(1)
            expect((CC, 123, port, 0), (OFF, pitch, port, 0), *[(OFF, key, port, 0) for key in voiced])
    if len(ports) == 2:
        assert v.r32(mx + 20) == 0  # no synth device on Play
    print('PASS scheduled inversion expiry, all four styles and all physical handlers')

    keys = [60, 61, 62, 63, 64, 65, 66, 67]
    chord(keys + [72], style=29)
    expect((ON, 72, 0, 0))
    tick(1)
    expect(*[(ON, key, 0, 0) for key in keys[1:] + [72]])
    release()
    expect(off)
    msg(CC, 123)
    tick(1)
    expect((CC, 123, 0, 0), *[(OFF, key, 0, 0) for key in keys[1:] + [72]])
    print('PASS untracked ninth input keeps its release through inversion')

    chord([60] * 8 + [72], style=15)
    expect((ON, 72, 0, 0))
    tick(16 * 8 + 1)
    expect(*[(kind, 60, 0, 0) for i in range(8) for kind in (ON, OFF)], (ON, 72, 0, 0))
    release()
    expect(off)  # a ninth input could not be tracked
    tick(10)
    expect(off)
    stop()

    for row in (0, 1):
        chord([72], row=row)
        expect((ON, 72, 0, 0))
        gate()
        release(port=1)
        release(ch=1)
        expect((OFF, 72, 1, 0), (OFF, 72, 0, 1))
        release(row=row)
        expect(*[off] * row)
        msg(CC, 123)
        tick(1)
        expect((CC, 123, 0, 0), *[off] * (2 - row))
        tick(20)
        expect()
    for early in (False, True):
        if early:
            msg(ON, 72, 90)
            expect((ON, 72, 0, 0))
        chord([72])
        expect((ON, 72, 0, 0))
        gate()
        if not early:
            msg(ON, 72, 90)
            expect((ON, 72, 0, 0))
        msg(OFF, 72)  # real-time release, same pitch, channel and device
        release(offset=1)  # unaligned
        release(offset=64 * 42)  # past the last step
        expect(off, off, off)
        chord([72], row=1)
        release(row=1)
        release(offset=63 * 42)
        expect((ON, 72, 0, 0), off)
        chord([65])  # replacement drains both releases before the attack
        expect(off, off, (ON, 65, 0, 0))
        msg(OFF, 65)
        expect((OFF, 65, 0, 0))
        stop()
    print('PASS Stop, route, playing row, real-time Off, step alignment, replacement')

    for style, notes, pitch in [(15, [60, 72], 72), (16, [116], 116)]:
        chord([pitch])
        expect((ON, pitch, 0, 0))
        gate(style, notes, pitch)
        release(pitch)
        expect((OFF, pitch, 0, 0))
        tick(10)
        expect((OFF, pitch, 0, 0))
        stop()
    print('PASS original inputs, MIDI limit')

    # Expiration is independent of the shared Loop history.
    for frozen in (False, True):
        chord([72])
        expect((ON, 72, 0, 0))
        gate()
        if frozen:
            v.w32(jam + 84, 33)  # Loop 1/4 request, no selected rows
            tick(1)
            assert v.mu.mem_read(jam + 859, 1)[0] == 1
        else:
            for pitch in range(24, 56):
                chord([pitch], row=1)
                msg(OFF, pitch)
                expect((ON, pitch, 0, 0), (OFF, pitch, 0, 0))
        release()
        expect()
        tick(10 - int(frozen))
        expect(off, off)
        stop()
    print('PASS 32 attacks on another track and frozen Loop preserve the scheduled release')

    # A previous channel ARP gate has been stopped. Its Off may coincide
    # with a current Step ARP octave and a sounding Echo on the same pitch.
    # A scheduled release from the same row follows the sounding Step
    # octave. Otherwise the earlier echo end keeps the extra J19 release.
    for origin in (None, 0, 1):
        v.w32(cfg, 0x98000a23)
        msg(ON, 72, 95)
        tick(1)
        expect((ON, 72, 0, 0))
        msg(CC, 123)
        tick(1)
        expect(off, (CC, 123, 0, 0))
        v.w32(cfg, 0x98000a22)
        chord([60, 64, 67], 15)
        tick(33)
        expect((ON, 60, 0, 0), (OFF, 60, 0, 0), (ON, 64, 0, 0), (OFF, 64, 0, 0), (ON, 67, 0, 0))
        msg(ON, 60, 95)
        msg(OFF, 60)
        expect((ON, 60, 0, 0), (OFF, 60, 0, 0))
        tick(16)
        expect((OFF, 67, 0, 0), (ON, 72, 0, 0), (ON, 72, 0, 0))
        if origin is None:
            msg(OFF, 72, 95)
        else:
            release(row=origin)
        tick(7)
        expect()
        tick(1)
        expect(*[off] * (1 if origin == 0 else 2))
        tick(2)
        expect(*[off] * (2 if origin == 0 else 1))
        stop()
    print('PASS post-Stop echo plus Step ARP, standalone and both scheduled rows')

    # Repeat the J19 collision with each inversion. The displaced voice
    # sounds until Stop. Only an expiry from its own row follows it there.
    for style in range(29, 33):
        notes, voiced = ((60, 64, 67), (64, 67, 72)) if style & 1 else ((76, 79, 84), (72, 76, 79))
        for origin in (None, 0, 1):
            v.w32(cfg, 0x98000a23)
            msg(ON, 72, 95)
            tick(1)
            expect((ON, 72, 0, 0))
            msg(CC, 123)
            tick(1)
            expect(off, (CC, 123, 0, 0))
            v.w32(cfg, 0x98000a22)
            msg(ON, 60, 95)
            msg(OFF, 60)
            expect((ON, 60, 0, 0), (OFF, 60, 0, 0))
            chord(notes, style)
            tick(16)
            expect(*[(ON, key, 0, 0) for key in voiced], (ON, 72, 0, 0))
            if origin is None:
                msg(OFF, 72, 95)
            else:
                release(row=origin)
            tick(7)
            expect()
            tick(1)
            expect(*[off] * (1 if origin == 0 else 2))
            msg(CC, 123)
            tick(1)
            expect((CC, 123, 0, 0), *[off] * int(origin == 0), *[(OFF, key, 0, 0) for key in voiced])
    print('PASS post-Stop echo plus inversion, standalone and both scheduled rows')


def panel(ppf, work):
    d, st, art, results, events, check, put, edit = setup(ppf, work)
    s, v = d.s, d.vp
    edit(15, 'j42-step-arp.png')
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    _, ret = EXPIRY
    sources = []

    def trace(cpu):
        m = cpu.mu.reg_read(UC_ARM_REG_R1)
        if (cpu.mu.reg_read(UC_ARM_REG_LR) & ~1) == ret and cpu.r32(m) == OFF and cpu.mu.mem_read(m + 6, 1)[0] == 72:
            assert cpu.r32(m + 8) == cpu.mu.reg_read(UC_ARM_REG_R0)
            sources.append(cpu.r32(m + 12))
            print('Expiry buffer', hex(cpu.r32(jam)), hex(sources[-1]), 'grid step', hex(st))

    v.hook_addr(link_symbol(ppf, 'cfw_midi_jack') & ~1, trace)
    second = d.step(8, 1)
    v.mu.mem_write(second, bytes(v.mu.mem_read(st, 42)))
    v.call_fn(d.vfn(second, 0x10), second, 1, 480)
    put(6, 72)
    put(1, 270)
    v.mu.mem_write(st + 20, bytes(2))
    v.mu.mem_write(st + 39, bytes([v.mu.mem_read(st + 39, 1)[0] & ~8]))
    assert v.call_fn(art, st) == 0 and v.call_fn(art, second) == 15
    for case in ('one track', 'two tracks', 'MIDI 2 steps 2 and 3'):
        if case == 'two tracks':
            # Same Jack channel and same pitch, now on independent tracks.
            other = d.step(9, 1)
            v.mu.mem_write(other, bytes(v.mu.mem_read(second, 42)))
            v.call_fn(d.vfn(second, 8), second, 0)
            assert v.call_fn(art, other) == 15
        elif case == 'MIDI 2 steps 2 and 3':
            # Exercise the row stride and a nonzero step offset together.
            third = d.step(9, 2)
            v.mu.mem_write(third, bytes(v.mu.mem_read(other, 42)))
            v.mu.mem_write(other, bytes(v.mu.mem_read(st, 42)))
            v.call_fn(d.vfn(st, 8), st, 0)
            st = other
            assert v.call_fn(art, st) == 0 and v.call_fn(art, third) == 15
        events.clear()
        sources.clear()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=900)
        high = [(k, b) for dev, k, n, b in events if dev == 'Jack' and n == 72]
        print('Jack 72 through the scheduler', case, high)
        assert sources == [st], sources
        assert [k for k, b in high] == [ON, ON, OFF, OFF]
        assert high[3][1] == high[1][1] + 26
        if case == 'two tracks':
            assert high[1][1] < high[2][1] < high[3][1]
        else:
            assert high[2][1] == high[3][1]
        s.tap(BTN_PLAY, hold_ms=40, after_ms=350)
    assert not v.stopped and all(results), v.stopped


def run(ppf, work):
    if not __debug__:
        raise SystemExit('Run without -O')
    direct(ppf, work)
    panel(ppf, work)
    return True


if __name__ == '__main__':
    main(run)
