#!/usr/bin/env python3
"""Check a live octave echo or arpeggio following Stop on all three profiles.

The default fixture must reproduce the overlap and preserve every release.
Set ARP_OCTAVE=1 for the two-octave arpeggio without Echo, or PAD_MS for other timings. Exit 1 for a bad release, 2 for
an inconclusive trace and 3 for a harness error.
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
    arp = os.environ.get('ARP_OCTAVE') == '1'
    settings = 0x98000aa1 if arp else 0x98000a23  # Up, 1/16, 60% gate, two octaves or one echo at +12
    default_ms = 330 if PLAY else 355
    pad_ms = int(os.environ.get('PAD_MS', default_ms))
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
    v.w32(save + 588, settings)
    if not PLAY:
        v.w32(save + 1332, settings)
    events.clear()
    s.tap(BTN_PLAY, hold_ms=35, after_ms=130)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=pad_ms - 200)
    pad = v.audio_blocks
    s.pad(7, 0, hold_ms=1050, after_ms=210)
    if v.stopped:
        raise RuntimeError(v.stopped)
    print(driver, 'pad down at', pad, 'blocks')
    attacks, releases, old = [], [], []
    for block, where, kind, pitch, velocity in events:
        if pitch != 48 or block < pad:
            continue
        print(block, where, kind, pitch, velocity)
        # Velocity 95 distinguishes the original step only in this fixture.
        if where == 'input' and kind == 5 and velocity == 95:
            old.append(block)
        if where == 'driver':
            if kind == 4 and velocity:
                attacks.append(block)
            else:
                releases.append((block, velocity))

    # Measured 120 BPM fixture. The second octave uses a 60% gate,
    # while the echo lasts half a period. Check every generated Off.
    length, count = (26, 4) if arp else (21, 9)
    # Require the old Off to arrive *inside* the repeat in the default case.
    if len(old) != 1 or not attacks or (pad_ms == default_ms and len(attacks) != count):
        print('Inconclusive, check the device profile and trace')
        raise SystemExit(2)
    overlap = [on for on in attacks if on < old[0] < on + length]
    if pad_ms == default_ms and len(overlap) != 1:
        print('Inconclusive, no overlap at the default offset')
        raise SystemExit(2)
    expected = [(on + length, 0) for on in attacks]
    if overlap:
        end = overlap[0] + length
        if any(overlap[0] < block < end for block, _ in releases):
            print('EARLY RELEASE', end - old[0], 'blocks before generated Off')
            return False
        expected.append((end, 0))
    else:
        expected.append((old[0], 95))
    if releases != sorted(expected):
        print('Wrong release count, timing or velocity, expected', sorted(expected))
        return False
    print('PASS', len(attacks), 'octaves,' if arp else 'echoes,', len(releases), 'releases, overlap', bool(overlap))
    return True


if __name__ == '__main__':
    try:
        main(run)
    except Exception:
        # Keep a broken harness, emulator stop or bad input distinct from the regression.
        traceback.print_exc()
        raise SystemExit(3)
