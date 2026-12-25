#!/usr/bin/env python3
"""Diagnostic for a short live octave echo following Stop (known limitation).

Exit 1 when an old step release reaches the driver before the scheduled echo
release, 0 when it does not, 2 for an inconclusive trace, and 3 for a test error.
The real receiver determines whether the extra release actually shortens a voice.
"""
import os
import traceback

import boards
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_iso import BTN_VIEW
from vdev_jam import main, link_symbol
from vdev_length import jack_track
from vdev_midifx import BTN_PLAY, PLAY
import hle


def run(ppf, work):
    pad_ms = int(os.environ.get('PAD_MS', '330' if PLAY else '355'))
    if not 200 <= pad_ms <= 900:
        raise ValueError('PAD_MS must be between 200 and 900')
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
        if m[4] == 0 and (m[0] in (4, 5) or (m[0] == 6 and m[6] == 123)):
            events.append((cpu.audio_blocks, where, m[0], m[6], m[7]))

    v.hook_addr(link_symbol(ppf, 'cfw_' + driver) & ~1, lambda cpu: capture(cpu, 'input'))
    v.hook_addr(boards.of(v).code('fw_' + driver), lambda cpu: capture(cpu, 'driver'))
    hle.enable_audio(v)
    s.pad(7, 0, hold_ms=80, after_ms=90)
    if not any(where == 'input' and kind == 4 and pitch == 36 for _, where, kind, pitch, _ in events):
        raise SystemExit(2)
    st = d.step(8, 0)
    for field, value in [(9, 0 if PLAY else 32), (0, 95), (1, 480), (6, 48)]:
        v.call_fn(d.vfn(st, 0x10), st, field, value)
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    v.w32(save + 588, 0x98000a23)  # Up, 1/16, 60% gate, one echo at +12
    if not PLAY:
        v.w32(save + 1332, 0x98000a23)
    events.clear()
    s.tap(BTN_PLAY, hold_ms=35, after_ms=130)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=pad_ms - 200)
    pad = v.audio_blocks
    s.pad(7, 0, hold_ms=1050, after_ms=210)
    if v.stopped:
        raise RuntimeError(v.stopped)
    print(driver, 'pad down at', pad, 'blocks')
    echo = old = None
    repeats = 0
    collision = False
    for block, where, kind, pitch, velocity in events:
        if pitch != 48 or block < pad:
            continue
        print(block, where, kind, pitch, velocity)
        # Velocity 95 distinguishes the original step in this specific fixture.
        # It is not a suitable filter for the firmware.
        if where == 'input' and kind == 5 and velocity == 95:
            old = block
        if where != 'driver':
            continue
        if kind == 4 and velocity:
            echo = block
        elif kind == 5 and velocity == 95 and block == old and echo is not None:
            collision = True
        elif kind == 5 and velocity == 0 and echo is not None:
            if collision:
                print('EARLY RELEASE', block - old, 'blocks before echo Off')
                return False
            repeats += 1
            echo = None
    if not repeats or old is None or echo is not None:
        print('Inconclusive, check the device profile and trace')
        raise SystemExit(2)
    print('No early release at this pad offset')
    return True


if __name__ == '__main__':
    try:
        main(run)
    except Exception:
        # Keep a broken harness, emulator stop or bad input distinct from the known collision.
        traceback.print_exc()
        raise SystemExit(3)
