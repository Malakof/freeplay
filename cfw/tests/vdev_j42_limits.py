#!/usr/bin/env python3
"""J42b. Check interrupted groups, Echo-only gate expiry and direct releases.

Run with IMAGE.ppf for direct 128-frame callbacks, or IMAGE.ppf --panel
for actual transport and isometric keyboard. Use a fresh VPLAY_DIR for each.
"""
import sys

import boards
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_iso import BTN_VIEW
from vdev_jam import main, link_symbol
from vdev_length import jack_track
from vdev_midifx import BTN_PLAY, PLAY
from vdev_midi_overlap import Midi, FX, JACK, ON, OFF, CC
import hle


def panel(ppf, work):
    # Same route as trace_midi_collision, including the Play+ synth.
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    driver = 'midi_jack' if PLAY else 'synth_in'
    s.pad(0, 19, hold_ms=40, after_ms=160)
    s.knob(2, -40, after_ms=140)
    for _ in range(2):
        s.tap(BTN_VIEW, after_ms=240)
    events = []

    def capture(cpu, where):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[4] == 0 and (m[0] in (ON, OFF) or (m[0] == CC and m[6] == 123)):
            events.append((cpu.audio_blocks, where, m[0], m[6], m[7]))

    v.hook_addr(link_symbol(ppf, 'cfw_' + driver), lambda cpu: capture(cpu, 'input'))
    v.hook_addr(boards.of(v).code('fw_' + driver), lambda cpu: capture(cpu, 'driver'))
    hle.enable_audio(v)
    s.pad(7, 0, hold_ms=80, after_ms=90)
    st = d.step(8, 0)
    for field, value in [(9, 0 if PLAY else 32), (0, 95), (1, 480), (6, 48)]:
        v.call_fn(d.vfn(st, 0x10), st, field, value)
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    for mode, settings, key, hold in [('Echo only', FX & ~1, 0, 480), ('Same key', FX & ~2, 12, 1050),
                                      ('Two echoes', FX, None, 420)]:
        if key is None:
            v.call_fn(d.vfn(st, 0x10), st, 6, 51)
        v.w32(save + 588, settings)
        if not PLAY:
            v.w32(save + 1332, settings)
        events.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=130)
        delay = (330 if PLAY else 355) + (500 if not key else 0)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=delay - 200)
        pad = v.audio_blocks
        if key is None:
            # Release the channel ARP after Stop, then play two different
            # pads producing 39. The two echoed 51s are identical at the port.
            v.w32(save + 588, FX & ~1)
            if not PLAY:
                v.w32(save + 1332, FX & ~1)
            s.pad(7, 3, hold_ms=18, after_ms=6)
            s.pad(6, 0, hold_ms=hold, after_ms=210)
        else:
            s.pad(7, key, hold_ms=hold, after_ms=210)
        print(mode, driver, 'pad', pad, events, flush=True)
        assert not v.stopped
        pitch = 51 if key is None else 48
        trace = [(b, who, kind, vel) for b, who, kind, n, vel in events if n == pitch and b >= pad]
        old, = [b for b, who, kind, vel in trace if (who, kind, vel) == ('input', OFF, 95)]
        ons = [b for b, who, kind, vel in trace if (who, kind, vel) == ('driver', ON, 100)]
        offs = [(b, vel) for b, who, kind, vel in trace if who == 'driver' and kind == OFF]
        if key == 0:
            attack, = ons
            assert attack < old < attack + 21 and offs == [(attack + 21, 0)] * 2
            print('PASS Echo-only Stop protects the sounding repeat', old, offs)
        elif key == 12:
            assert trace[:3] == [(old, 'input', OFF, 95), (old, 'driver', OFF, 95), (old, 'input', ON, 100)]
            lift, = [b for b, who, kind, vel in trace if (who, kind, vel) == ('input', OFF, 100)]
            assert len(ons) == 9 and offs == [(old, 95)] + [(min(b + 26, lift), 0) for b in ons]
            print('PASS stock releases the old note before retrigger in block', old)
        else:
            first, second = ons
            assert first < second < old < first + 21
            assert offs == [(first + 21, 0)] * 2 + [(second + 21, 0)]
            print('PASS ambiguous echo pair, first end owns the extra release', ons, old, offs)
    return True


class VelocityMidi(Midi):
    """Keep the original driver velocity as well as the normalized event kind."""

    def driver(self, cpu, m):
        self.events[-1] += (m[7],)
        super().driver(cpu, m)


def direct(ppf, work):
    midi = VelocityMidi(ppf, work)
    msg, tick, expect = midi.msg, midi.tick, midi.expect
    arp, echo = FX & ~2, FX & ~1

    def cfg(route, value):
        offset = 1332 if route[0] == 'synth' else 588
        midi.v.w32(midi.save + offset + 4 * route[1], value)

    def repeat(route, pitch):
        cfg(route, echo)
        msg(route, ON, pitch - 12, 93)
        msg(route, OFF, pitch - 12, 62)
        expect((route, ON, pitch - 12, 93), (route, OFF, pitch - 12, 62))
        tick(16)
        expect((route, ON, pitch, 93))

    def stop(route, pitch):
        msg(route, CC, 123)
        expect((route, OFF, pitch, 0), (route, CC, 123, 0))

    def gate(route, pitch, count):
        # A surplus release must retain its own velocity immediately.
        msg(route, OFF, pitch, 127)
        expect((route, OFF, pitch, 127))
        tick(7)
        expect()
        tick(1)
        expect(*[(route, OFF, pitch, 0)] * (1 + count))

    # Four simultaneously held chords, each with two sets of four unisons.
    # A sixth chord after Stop must evict the entire oldest group and no more.
    groups = [JACK, ('usb', 0), ('jack', 1), ('usb', 1), ('jack', 2), ('usb', 2)]
    for routes in (groups[:4], groups[4:]):
        for route in routes:
            cfg(route, arp)
            for pitch in (48, 52):
                for _ in range(4):
                    msg(route, ON, pitch, 95)
        tick(1)
        expect(*[(r, ON, 48, 95) for r in routes])
        for route in routes:
            stop(route, 48)
    for i, route in enumerate(groups):
        for pitch in (48, 52):
            repeat(route, pitch)
            for vel in (1, 21, 64, 126):
                msg(route, OFF, pitch, vel)
                if i == 0:
                    expect((route, OFF, pitch, vel))
                else:
                    expect()
            gate(route, pitch, 4 if i else 0)
        print('PASS group', i + 1, route, 'evicted' if not i else '8 deferred, 2 surplus immediate')

    for port in midi.ports:
        route = (port, 0)
        for blocks in (2756, 2880):
            cfg(route, arp)
            msg(route, ON, 48, 95)
            tick(1)
            expect((route, ON, 48, 95))
            stop(route, 48)
            tick(blocks - 16)
            repeat(route, 48)
            msg(route, OFF, 48, 91)
            if blocks == 2880:
                expect((route, OFF, 48, 91))
            else:
                expect()
            gate(route, 48, int(blocks == 2756))
            print('PASS', port, blocks, 'blocks from Stop, release 91', 'immediate' if blocks == 2880 else 'deferred at 0')

        # One fresh ARP input cancels every old 48, but no old 52,
        # even though its own release never reaches the driver.
        cfg(route, arp)
        for pitch in (48, 48, 52):
            msg(route, ON, pitch, 95)
        tick(1)
        expect((route, ON, 48, 95))
        stop(route, 48)
        msg(route, ON, 48, 78)
        msg(route, OFF, 48, 15)
        expect()
        repeat(route, 48)
        for vel in (23, 24):
            msg(route, OFF, 48, vel)
            expect((route, OFF, 48, vel))
        gate(route, 48, 0)
        repeat(route, 52)
        msg(route, ON, 52, 0)
        expect()
        gate(route, 52, 1)
        print('PASS', port, 'silent retrigger cancels only its own unisons')
    # Inversions must pass a live pad release immediately with its original
    # velocity. Only a scheduled expiration on this row can be deferred.
    jam = midi.v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    for port in midi.ports:
        route = (port, 0)
        cfg(route, 0)
        for style in (29, 30, 31, 32):
            pitch, voiced = (72, (64, 67, 72)) if style & 1 else (55, (55, 60, 64))
            # The live attack is outside the sequencer's source context.
            msg(route, ON, pitch, 83)
            expect((route, ON, pitch, 83))
            # Same transient source and articulation as vdev_step_octave.py.
            midi.v.mu.mem_write(jam + 71, bytes([9]))
            midi.v.mu.mem_write(jam + 465, bytes([style, 1]))
            for note in (60, 64, 67):
                msg(route, ON, note, 90)
            midi.v.mu.mem_write(jam + 71, bytes([0]))
            midi.v.mu.mem_write(jam + 465, bytes([0]))
            tick(5)
            expect(*[(route, ON, n, 90) for n in voiced])
            msg(route, OFF, pitch, 77)
            expect((route, OFF, pitch, 77))
            tick(14)
            expect()
            if style < 31:
                for note in (60, 64, 67):
                    msg(route, OFF, note, 95)
                expect(*[(route, OFF, n, 95) for n in (60, 64, 67)])
            else:
                msg(route, CC, 123)
                expect((route, CC, 123, 0))
            tick(1)
            expect(*[(route, OFF, n, 0) for n in voiced])
            msg(route, ON, pitch, 83)
            msg(route, OFF, pitch, 77)
            expect((route, ON, pitch, 83), (route, OFF, pitch, 77))
            print('PASS inversion', port, style, pitch, 'live Off 77 preserved')
    return True


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) < 2 or sys.argv[2:] not in ([], ['--panel']):
        raise SystemExit('Run without -O: vdev_j42_limits.py IMAGE.ppf [--panel]')
    main(panel if '--panel' in sys.argv else direct)
