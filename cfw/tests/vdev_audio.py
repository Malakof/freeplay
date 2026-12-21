#!/usr/bin/env python3
"""Audio capture on the virtual Play+ / Play RT / K66: what the real image renders, written to a WAV.

The audio clock (hle.enable_audio) runs the DMA completion routine, which renders 128 stereo frames into one half of
the output buffer (fw_audio_out: Play+ 0x2000281c, RT 0x2000181c, K66 0x1fff0200; two halves of 0x200 bytes, s16
interleaved). This wraps that call and keeps each block. Stock's image works too (the stock-unchanged check, DEBUG_PLAN
step 4: the same trigs render the same samples).

usage: vdev_audio.py <image.ppf> --track N [--step S] [--ms 2500] --out file.wav
  loads break120.wav into the pool, puts one trig on track N step S, plays, records.
"""
import argparse
import os
import struct
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, make_wavs  # noqa: E402

BTN_PLAY = 8


def capture(vp, before=None, keep=None):
    """wrap the audio routine: after each block, keep the half of fw_audio_out it just wrote. The halves alternate
    (Play+ / RT: the routine flips them; K66: hle.py moves the eDMA's source), so a block that left both as they were
    (the same samples again: a silent block after a silent one) wrote the half after the last block's; the one that
    changed alone says which that was. before(vp): run before each block; keep(vp, half): what to keep (its bytes)"""
    import boards
    blocks, base = [], boards.of(vp).sym('fw_audio_out')
    halves = (base, base + 0x200)
    cb = vp.profile['audio_cb'] | 1
    orig = vp.call_fn
    prev, last = [bytes(vp.mu.mem_read(h, 0x200)) for h in halves], [1]

    def call_fn(fn, *args):
        if fn == cb and before:
            before(vp)
        r = orig(fn, *args)
        if fn == cb:
            cur = [bytes(vp.mu.mem_read(h, 0x200)) for h in halves]
            ch = [i for i in (0, 1) if cur[i] != prev[i]]
            last[0] = ch[0] if len(ch) == 1 else 1 - last[0]
            prev[:] = cur
            blocks.append(keep(vp, cur[last[0]]) if keep else cur[last[0]])
        return r
    vp.call_fn = call_fn
    return blocks


def write_wav(path, blocks):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(b''.join(blocks))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--tracks', default='0')
    ap.add_argument('--step', type=int, default=0)
    ap.add_argument('--ms', type=int, default=2500)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'audio')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    snap = os.path.join(work, os.path.basename(a.ppf) + '.wav.boot.snap')
    if not os.path.exists(snap):
        import stage
        files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
        stage.stage(a.ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    import flows
    import hle
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    flows.load_samples(s, [0])
    for t in (int(x) for x in a.tracks.split(',')):
        s.pad(t, a.step, hold_ms=40, after_ms=100)
    hle.enable_audio(vp)
    blocks = capture(vp)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=a.ms)
    write_wav(a.out, blocks)
    print(f'{len(blocks)} blocks -> {a.out}')


if __name__ == '__main__':
    main()
