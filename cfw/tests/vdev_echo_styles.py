#!/usr/bin/env python3
"""Echo presets on a virtual Play. Exercise the panel, then measure the real Jack driver's messages."""
import os
from pathlib import Path
import struct
import sys
import tempfile

from vdev_midifx import (BTN_BACK, BTN_BOT, BTN_CLICK, BTN_SHIFT, DEV_VT, K66, MFX_PTR,
                         SCRATCH, STOCK_HANDLER)
from vdev_length import jack_track
from vdev_sliceview import link_symbol
from unicorn.arm_const import UC_ARM_REG_R1
import hle


def run(ppf, work):
    d = jack_track(ppf, work)
    s, vp = d.s, d.vp
    ram = 0x1fff0000 if K66 else 0x20000000
    region = bytes(vp.mu.mem_read(ram, 0x40000 if K66 else 0x80000))
    dev = ram + next(i for i in range(0, len(region) - 3, 4) if struct.unpack_from('<I', region, i)[0] == DEV_VT)
    cfg = vp.call_fn(link_symbol(ppf, 'cfw_mod_save_data')) + 588
    mx = vp.r32(vp.profile['cfw_ram'] + MFX_PTR)
    send = link_symbol(ppf, 'cfw_midi_jack')
    events = []
    results = []

    def check(title, condition, detail=None):
        results.append(bool(condition))
        print(('PASS ' if condition else 'FAIL ') + title, '' if condition else detail, flush=True)

    def wire(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[4] == 0 and pkt[0] in (4, 5, 6):
            events.append((cpu.r32(mx + 4), pkt[0], pkt[6], pkt[7]))

    def emit(kind, pitch, velocity=0):
        vp.mu.mem_write(SCRATCH, struct.pack('<IBBBB', kind, 0, 0, pitch, velocity))
        vp.call_fn(send, dev, SCRATCH)

    def try_style(name, pitch, velocity, notes, velocities, subdivision):
        events.clear()
        emit(4, pitch, velocity)
        s.run_ms(40)
        emit(5, pitch)
        s.run_ms(125 * subdivision * 5)
        ons = [m for m in events if m[1] == 4]
        offs = [m for m in events if m[1] == 5]
        print(name, events)
        check(name + ' pitches and velocities', [m[2:] for m in ons] == list(zip(notes, velocities)), ons)
        check(name + ' delay', len(ons) == 5 and all(abs(b[0]-a[0]-5512.5*subdivision) <= 128 for a, b in zip(ons, ons[1:])), ons)
        check(name + ' every repeat ends after half the delay',
              len(offs) == len(ons) == 5 and [m[2] for m in offs] == notes and
              all(abs(b[0]-a[0]-2756.25*subdivision) <= 128 for a, b in zip(ons[1:], offs[1:])), events)

    s.pad(0, 19, hold_ms=50, after_ms=180)
    s.touch(13)
    s.run_ms(300)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(90)
    s.tap(BTN_BOT, after_ms=230)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(90)
    s.tap(BTN_CLICK, after_ms=200)
    old = vp.r32(cfg)
    mask = 0x1fffe000
    check('Echo on, old defaults retained', old & 3 == 2 and old & mask == 0xc326000, hex(old))
    s.turn(5, after_ms=200)
    s.tap(BTN_CLICK)
    s.turn(1)
    s.tap(BTN_BACK)
    check('Back cancels browsing without changing any settings', vp.r32(cfg) == old)
    vp.hook_addr(STOCK_HANDLER, wire)
    hle.enable_audio(vp)
    for name, fields, vel, notes, velocities, subdivision in [
            ('Oct PingPong', 25 << 24 | 2 << 20 | 3 << 13, 100,
             [60, 72, 60, 72, 60], [100, 80, 64, 51, 40], 1),
            ('Swell', 12 << 24 | 10 << 20 | 1 << 16 | 3 << 13, 64,
             [60]*5, [64, 80, 100, 125, 127], 2)]:
        s.tap(BTN_CLICK)
        previous = vp.r32(cfg)
        vp.eve.cmd_log.clear()
        s.turn(1, after_ms=320)
        check(name + ' staged until click', vp.r32(cfg) == previous and 'Click to load' in d.texts())
        if name == 'Oct PingPong':
            s.shot(str(work / 'echo-load.png'))
        vp.eve.cmd_log.clear()
        s.tap(BTN_CLICK, after_ms=200)
        check(name + ' via encoder, ARP and switches unchanged', vp.r32(cfg) == (old & ~mask) | fields, hex(vp.r32(cfg)))
        check(name + ' shown on the panel', d.texts().count(name) >= (2 if name == 'Swell' else 1), d.texts()[-16:])
        s.shot(str(work / (name.lower().replace(' ', '-') + '.png')))
        try_style(name, 60, vel, notes, velocities, subdivision)
        events.clear()
        emit(4, 65, 60)
        emit(5, 65)
        emit(6, 123)
        s.run_ms(300)
        check(name + ' CC123 cancels pending repeats', [m[1] for m in events] == [4, 5, 6], events)
    s.tap(BTN_CLICK)
    s.turn(-2, after_ms=250)
    s.tap(BTN_CLICK)
    check('Default restores the original settings', vp.r32(cfg) == old, hex(vp.r32(cfg)))
    print(f'{sum(results)}/{len(results)} passed')
    return all(results)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        raise SystemExit(0 if run(sys.argv[1], work) else 1)
