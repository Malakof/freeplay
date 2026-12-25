#!/usr/bin/env python3
"""Late ARP releases during an octave echo after Stop (issue #1).

Drive the hooked device methods and the 128-frame callback directly. As in
vdev_midi_soak, return at each stock driver entry (no UART/USB interrupts).
trace_midi_collision.py exercises the actual transport and live pad timing.
"""
import struct

import boards
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_jam import device, link_symbol, main
from vdev_midifx import DEV_VT, K66, MFX_PTR, PLAY, USB_VT

ON, OFF, CC = 4, 5, 6
SCRATCH = 0x0ffe1000  # private virtual page after vplay.ISR_RET
FX = 0x98000a23  # ARP Up, gate 60%, one octave echo after a sixteenth
JACK, USB, OTHER = ('jack', 0), ('usb', 0), ('jack', 1)


class Midi:
    """Direct firmware calls, with the option to exercise a real stock driver."""

    def __init__(self, ppf, work):
        if not __debug__:
            raise SystemExit("Run without -O so probe checks remain enabled")
        v = self.v = device(ppf, work).vp
        v.mu.mem_map(SCRATCH, 4096)
        board = boards.of(v)
        self.mx = v.r32(v.profile['cfw_ram'] + MFX_PTR)
        self.save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
        self.tick_fn = link_symbol(ppf, 'cfw_mfx_tick')
        base = 0x1fff0000 if K66 else 0x20000000
        data = bytes(v.mu.mem_read(base, 0x40000 if K66 else 0x80000))
        self.ports = {name: (v.r32(vt), base + data.index(struct.pack('<I', vt)))
                      for name, vt in [('jack', DEV_VT), ('usb', USB_VT)]}
        if not PLAY:
            self.ports['synth'] = (v.r32(0x200022c4 + 12), 0x20042390)  # vdev_midifx, Synth 1
        self.events = []
        # Snapshots can stop in a masked section. Enter each direct call with
        # IRQs enabled, so the driver check observes the firmware's mask.
        v.mu.reg_write(UC_ARM_REG_CPSR, v.mu.reg_read(UC_ARM_REG_CPSR) & ~0x80)
        v.w32(self.mx + 8, 8192)  # 16 blocks to each repeat, 8 more to its Off
        for name in self.ports:
            fn = 'fw_synth_in' if name == 'synth' else 'fw_midi_' + name
            v.hook_addr(board.code(fn), lambda cpu, p=name: self.hear(cpu, p))

    def hear(self, cpu, port):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        assert not cpu.irq_masked(), ('driver under PRIMASK', port, list(m))
        kind = OFF if m[0] == ON and not m[7] else m[0]
        self.events.append(((port, m[4]), kind, m[6]))
        self.driver(cpu, m)

    def driver(self, cpu, m):
        cpu.mu.reg_write(UC_ARM_REG_R0, 0)
        cpu.mu.reg_write(UC_ARM_REG_PC, cpu.mu.reg_read(UC_ARM_REG_LR))

    def call(self, fn, *args):
        self.v.call_fn(fn, *args, max_insns=150000)
        assert not self.v.stopped, self.v.stopped

    def msg(self, route, kind, pitch, vel=0):
        port, ch = route
        self.v.mu.mem_write(SCRATCH, struct.pack('<IBBBB', kind, ch, 0, pitch, vel))
        self.call(*self.ports[port], SCRATCH)

    def tick(self, n):
        for _ in range(n):
            self.call(self.tick_fn)

    def expect(self, *want):
        assert self.events == list(want), ('expected', want, 'got', self.events)
        self.events.clear()


def run(ppf, work):
    midi = Midi(ppf, work)
    v, mx, save = midi.v, midi.mx, midi.save
    msg, tick, expect = midi.msg, midi.tick, midi.expect

    def interrupt(route, copies=1):
        for _ in range(copies):
            msg(route, ON, 48, 95)
        tick(1)
        expect((route, ON, 48))
        msg(route, CC, 123)
        expect((route, OFF, 48), (route, CC, 123))

    def queue(route):
        # Release the pad after one block to leave a single scheduled repeat.
        msg(route, ON, 36, 90)
        tick(1)
        msg(route, OFF, 36)
        expect((route, ON, 36), (route, OFF, 36))

    def echo(route):
        queue(route)
        tick(15)
        expect()
        tick(1)
        expect((route, ON, 48))

    def finish(route, deferred):
        tick(7)
        expect()
        tick(1)
        expect(*[(route, OFF, 48)] * (1 + deferred))

    def repeat(pitch):
        msg(JACK, ON, pitch, 80)
        msg(JACK, OFF, pitch)
        expect((JACK, ON, pitch), (JACK, OFF, pitch))

    v.w32(mx + 4, 0xfffff500)  # wrap inside the first echo
    v.w32(save + 588, FX)
    v.w32(save + 592, FX)
    if not PLAY:
        v.w32(save + 1332, FX)
    for port in midi.ports:
        route = (port, 0)
        interrupt(route)
        echo(route)
        msg(route, OFF, 48, 95)
        finish(route, 1)
        print('PASS', port, 'late Off and echo Off at the scheduled end')

    # An Off before the repeat starts passes through and spends the only
    # interrupted note. A later unrelated Off must not be delayed either.
    interrupt(JACK)
    queue(JACK)
    msg(JACK, OFF, 48)
    expect((JACK, OFF, 48))
    tick(16)
    expect((JACK, ON, 48))
    msg(JACK, OFF, 48, 95)
    expect((JACK, OFF, 48))
    finish(JACK, 0)

    # Same pitch on three destinations. Neither a different channel nor a
    # different device may claim the Jack 1 release, despite active echoes.
    interrupt(JACK)
    for route in (JACK, USB, OTHER):
        queue(route)
    tick(14)
    expect((JACK, ON, 48))
    tick(2)
    expect((USB, ON, 48), (OTHER, ON, 48))
    for route in (USB, OTHER):
        msg(route, OFF, 48)
        expect((route, OFF, 48))
    msg(JACK, OFF, 49)
    expect((JACK, OFF, 49))
    msg(JACK, ON, 48, 0)  # a zero-velocity On is a release
    tick(5)
    expect()
    tick(1)
    expect((JACK, OFF, 48), (JACK, OFF, 48))
    tick(2)
    expect((USB, OFF, 48), (OTHER, OFF, 48))

    # Reuse the same ARP slot on five routes. Four interrupted groups fit.
    # Only the oldest must fall back to immediate release.
    routes = (JACK, USB, OTHER, ('usb', 1), ('jack', 2))
    v.w32(save + 596, FX)
    for route in routes:
        interrupt(route)
    for i, route in enumerate(routes):
        echo(route)
        msg(route, OFF, 48)
        if not i:
            expect((route, OFF, 48))
        finish(route, int(i != 0))

    # A fresh matching input invalidates all old unisons, even with FX off.
    interrupt(JACK, 2)
    echo(JACK)
    v.w32(save + 588, 0)
    msg(JACK, ON, 48, 90)
    msg(JACK, OFF, 48, 95)
    expect((JACK, ON, 48), (JACK, OFF, 48))
    finish(JACK, 0)
    v.w32(save + 588, FX)

    for stop in (False, True):
        interrupt(JACK, 8)
        echo(JACK)
        for vel in range(8):
            msg(JACK, OFF, 48, vel)
        expect()
        if stop:
            tick(3)
            msg(JACK, CC, 123)
            expect(*[(JACK, OFF, 48)] * 9, (JACK, CC, 123))
            tick(25)
            expect()
        else:
            finish(JACK, 8)

    # Two sounding repeats leave 30 slots. Fill them with later pairs.
    # Deferring must neither need a spare slot nor evict a pending pair.
    interrupt(JACK)
    v.w32(save + 588, FX & ~1)  # Echo only
    repeat(36)
    repeat(37)
    tick(16)
    expect((JACK, ON, 48), (JACK, ON, 49))
    for pitch in range(60, 75):
        repeat(pitch)
    msg(JACK, OFF, 48)
    tick(7)
    expect()
    tick(1)
    expect((JACK, OFF, 48), (JACK, OFF, 48), (JACK, OFF, 49))
    tick(8)
    expect(*[(JACK, ON, p) for p in range(72, 87)])
    tick(8)
    expect(*[(JACK, OFF, p) for p in range(72, 87)])

    # Earlier release in a later slot. The second echo runs from block
    # 33 to 41 inside the first (32..48), with the clock wrapping at 44.
    v.w32(save + 588, FX)
    interrupt(JACK)
    v.w32(mx + 4, (1 << 32) - 44 * 128)
    v.w32(save + 588, (FX & ~1) | (1 << 16))
    repeat(36)
    tick(17)
    v.w32(save + 588, FX & ~1)
    repeat(36)
    tick(15)
    expect((JACK, ON, 48))
    tick(1)
    expect((JACK, ON, 48))
    msg(JACK, OFF, 48)
    finish(JACK, 1)
    tick(7)
    expect((JACK, OFF, 48))

    # Only the second unison has expired. Crossing the timeout cannot
    # discard the first release once it has been deferred.
    v.w32(save + 588, FX)
    interrupt(JACK, 2)
    tick(2757 - 17 - 1)  # 2757 blocks are just over 8 seconds at 44.1 kHz
    expect()
    echo(JACK)
    msg(JACK, OFF, 48)
    tick(1)
    expect()
    msg(JACK, OFF, 48)
    expect((JACK, OFF, 48))
    tick(6)
    expect()
    tick(1)
    expect((JACK, OFF, 48), (JACK, OFF, 48))
    # A held 36 also produces 48 when the arp spans two octaves with no
    # echo. Check the natural gate, early pad lift and another Stop.
    v.w32(save + 588, 0x98000aa1)
    for end in ('gate', 'lift', 'stop'):
        interrupt(JACK, 2)
        msg(JACK, ON, 36, 90)
        tick(17)
        expect((JACK, ON, 36), (JACK, OFF, 36), (JACK, ON, 48))
        msg(JACK, OFF, 48, 95)
        msg(JACK, OFF, 48, 95)
        tick(9)
        expect()
        if end == 'stop':
            msg(JACK, CC, 123)
            expect(*[(JACK, OFF, 48)] * 3, (JACK, CC, 123))
        else:
            if end == 'gate':
                tick(1)
            msg(JACK, OFF, 36)
            expect(*[(JACK, OFF, 48)] * 3)
        tick(32)
        expect()
    print('PASS transposed arp, gate, pad lift and Stop')
    print('PASS pending echo, route isolation, retrigger, unisons, second Stop, full queue, wrap, expiry')
    return True


if __name__ == '__main__':
    main(run)
