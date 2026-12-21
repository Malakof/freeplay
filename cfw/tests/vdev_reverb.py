#!/usr/bin/env python3
"""The reverb without clicks (reverb.c; stock's Elements port wrapped its outputs to s16): a loud sample (a band-limited
55 Hz square at full scale, 1 s) on track 1 step 1, its reverb send locked at the top; for each of the 11 presets, set
in the FX editor (Shift + top key, PRESET row), 2 bars played and 1.5 s of tail captured.
  * every preset set (project +0x50) and the reverb heard (tail RMS);
  * no full-scale jump in the output (a wrapped sample steps by ~65536; the dry signal's steps stay below 2000).
Stock's core (e0b2f94) here: Drone 232 jumps on Play+, 46 on RT and K66, steps up to ~55.7k.
usage: vdev_reverb.py <image.ppf>"""
import os
import shutil
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'vdev')]
from vdev_slice import Device  # noqa: E402
from vdev_sliceview import BOOT_MS  # noqa: E402

PRESETS, SR, JUMP = 11, 44100, 16384


def main():
    ppf = sys.argv[1]
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'reverb')
    os.makedirs(work, exist_ok=True); os.environ['VPLAY_DIR'] = work
    import boards, flows, hle  # noqa: E401 (after VPLAY_DIR)
    from vdev_audio import capture
    t = np.arange(SR) / SR
    x = sum(np.sin(2 * np.pi * 55 * k * t) / k for k in range(1, 16, 2))
    wp = os.path.join(work, 'loud.wav')
    with wave.open(wp, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.round(x / np.abs(x).max() * 32767).astype('<i2').tobytes())
    snap = os.path.join(work, 'boot.snap')
    if not os.path.exists(snap):
        import stage
        stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True,
                    sd_files={'/Samples/loud.wav': open(wp, 'rb').read()})
        shutil.copy(os.path.join(work, 'sd.img'), snap + '.sd.img')
    shutil.copy(snap + '.sd.img', os.path.join(work, 'sd.img'))   # (each run from the card as it booted)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    s.run_ms(300)
    flows.load_samples(s, [0])
    proj = vp.r32(vp.profile['app'] + boards.of(vp).APP_PATMGR)
    s.pad(0, 0, hold_ms=40, after_ms=150)
    vp.inputs.pad(0, 0, 0); s.run_ms(100)
    for _ in range(3):
        s.knob(3, 100, after_ms=200)                 # the trig held + knob 3: a Reverb send lock at its top
    vp.inputs.pad(0, 0, 1); s.run_ms(300)

    def shift(down):
        vp.inputs.button(10, 0 if down else 1); s.run_ms(60)
        if down:
            vp.inputs.button(10, 2); s.run_ms(200)

    hle.enable_audio(vp)
    blocks = capture(vp)
    got, jumps, steps, tails, peaks = [], [], [], [], []
    for p in range(PRESETS):
        s.touch(3); s.run_ms(400)
        shift(True); s.tap(0, after_ms=300); shift(False)          # the reverb editor, PRESET highlighted
        s.tap(6, after_ms=300); s.turn(p - vp.r32(proj + 0x50), after_ms=300); s.tap(6, after_ms=300)
        s.tap(7, after_ms=300)                                     # Back
        got.append(vp.r32(proj + 0x50))
        k = len(blocks)
        s.tap(8, hold_ms=40, after_ms=4000)                        # Play: 2 bars
        s.tap(8, hold_ms=40, after_ms=1500)                        # Stop: the tail
        a = np.frombuffer(b''.join(blocks[k:]), '<i2').astype(np.int32).reshape(-1, 2)
        st = np.abs(np.diff(a, axis=0))
        jumps.append(int((st > JUMP).sum())); steps.append(int(st.max()))
        peaks.append(int(np.abs(a).max()))
        tails.append(int(np.sqrt((a[-2 * SR:].astype(float) ** 2).mean())))   # (the last 2 s: the sample ended at 3 s)
    check('every preset set in the FX editor (project +0x50)', got == list(range(PRESETS)), str(got))
    check('the sample loud on every preset (peak > 16000)', min(peaks) > 16000, str(peaks))
    check('the reverb heard on every preset (tail RMS > 3000)', min(tails) > 3000, str(tails))
    check('no full-scale jump on any preset', not any(jumps), f'jumps {jumps}, largest steps {steps}')
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
