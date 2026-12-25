#!/usr/bin/env python3
"""Play+ Beat preview through the firmware's event listener. Usage: vdev_beat.py <patched.ppf>."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import struct
import sys
import wave

from vdev_slicer import (BOOT_MS, BTN_BACK, BTN_BOT, BTN_CLICK, BTN_PLAY, BTN_SHIFT, BTN_TOP,
                         Device, MAX, O_CUT, RD_ACTIVE, RD_END, RD_START, SE_KNOB, TRIGS,
                         edges, equal, link_symbol)
import flows
import stage
import viewer

RATE = 44100
FRAMES = RATE * 6 // 5
HITS = [0, 6120, 14300, 20200, 26300, 35200, 40000, 47200]


def fixture(frames, hits, mono=False):
    """Irregular decaying test transients. The third is right-only, the fifth in antiphase."""
    pcm = bytearray(frames * 4)
    for k, start in enumerate(hits):
        peak = [26000, 13000, 9000, 11000, 16000, 10000, 18000, 12000][k]
        for j in range(2400):
            x = peak * (2400 - j) // 2400
            x = -x if (j // 33) % 2 else x
            struct.pack_into('<hh', pcm, (start + j) * 4, x if k != 2 else 0, -x if k == 4 else x)
    out = io.BytesIO()
    with wave.open(out, 'wb') as w:
        w.setparams((1 if mono else 2, 2, RATE, 0, 'NONE', ''))
        if mono:
            # One mono channel containing every impulse, including the right-only stereo test hit.
            w.writeframes(b''.join(struct.pack('<h', a or b) for a, b in struct.iter_unpack('<hh', pcm)))
        else:
            w.writeframes(pcm)
    return out.getvalue()


def main(ppf, mono, cut_undo):
    files = {'/Samples/Attacks.wav': fixture(FRAMES, HITS, mono),
             '/Samples/Silent.wav': fixture(FRAMES, []),
             '/Samples/Stream.wav': fixture(10 * RATE, HITS)}
    if mono:
        files = {'/Samples/Attacks.wav': files['/Samples/Attacks.wav']}
    digest = hashlib.sha256(Path(ppf).read_bytes())
    for name, wav in files.items():
        digest.update(name.encode())
        digest.update(wav)
    work = Path(os.environ.get('VPLAY_DIR', f'/tmp/vplay-{os.getuid()}')) / 'beat' / digest.hexdigest()[:16]
    out = work / 'shots'
    out.mkdir(parents=True, exist_ok=True)
    os.environ['VPLAY_DIR'] = str(work)
    snap = str(work / 'boot.snap')
    if not os.path.exists(snap):
        print('Booting Play+ with test samples ...', flush=True)
        _, reason = stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
        if reason:
            os.remove(snap)
            raise RuntimeError(reason)
    exercise(ppf, snap, out, mono, cut_undo)


def exercise(ppf, snap, out, mono, cut_undo):
    sym_save = link_symbol(ppf, 'cfw_mod_save_data')
    sym_rd = link_symbol(ppf, 'cfw_mod_reader')
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + name, '' if ok else detail, flush=True)

    def shift(on):
        vp.inputs.button(BTN_SHIFT, 0 if on else 1)
        s.run_ms(80)

    def cuts():
        p = vp.call_fn(sym_save) + O_CUT
        data = struct.unpack('<64H', vp.mu.mem_read(p, 128))
        return list(data[1:data[0]])

    def trigs():
        return [(i, d.param(0, i, 10), d.param(0, i, 11)) for i in range(16) if d.is_on(0, i)]

    def lit():
        return [i for i, rgb in enumerate(viewer.leds(vp)[:16]) if sum(rgb)]

    def shot(name):
        s.shot(str(out / (name + '.png')))
        print(name, d.tiles(), d.texts()[-12:], lit(), flush=True)

    cases = ('mono',) if mono else ('attacks', 'silent', 'stream')
    for idx, name in enumerate(cases):
        d = Device(ppf, snap)
        s, vp = d.s, d.vp
        s.run_ms(200)
        flows.load_samples(s, [idx])
        for c in TRIGS:
            s.pad(0, c, hold_ms=40, after_ms=60)
        before = trigs()
        s.touch(SE_KNOB)
        shift(True)
        s.tap(BTN_TOP, after_ms=300)
        s.turn(1)
        shift(False)
        s.tap(BTN_BACK, after_ms=300)
        if not idx:
            shot('slices')
        check(name + ' starts with 16 slices', cuts() == equal(16) and d.tiles() == ['SLICES', 'CUT'])
        s.tap(BTN_TOP, after_ms=200)
        if not idx:
            s.tap(BTN_TOP, after_ms=100)  # double tap while APPLY is still disarmed
            check('a quick double tap keeps the manual cuts', cuts() == equal(16) and d.tiles() == ['CANCEL'])
        s.run_ms(900)
        shot(name)
        check(name + ' preview leaves steps and cuts intact', cuts() == equal(16) and trigs() == before)
        if idx:
            check(name + ' offers only Cancel and no pads', d.tiles() == ['CANCEL'] and not lit())
            s.tap(BTN_TOP)
            s.tap(BTN_BOT)
            check(name + ' cannot be applied', cuts() == equal(16) and trigs() == before and d.tiles() == ['SLICES', 'CUT'])
            continue
        check('eight preview pads', d.tiles() == ['APPLY', 'CANCEL'] and lit() == list(range(8)))
        shift(True)
        s.tap(BTN_TOP, after_ms=150)
        s.tap(BTN_BOT, after_ms=150)
        shift(False)
        s.tap(BTN_CLICK, after_ms=150)
        check('Shift keys and click cannot enter ENGINE, PLACE or Menu during preview',
              d.tiles() == ['APPLY', 'CANCEL'] and not d.menu_is_open() and trigs() == before)
        s.turn(-7)
        shot('low')
        check('minimum sensitivity hides weaker hits', not lit() and d.tiles() == ['CANCEL'])
        for direction in (1, -1):
            vp.inputs.touch(SE_KNOB, 0)
            s.run_ms(80)
            s.knob(SE_KNOB, direction, after_ms=180)
            vp.inputs.touch(SE_KNOB, 1)
            s.run_ms(180)
            check('Sample Start visits a distinct result', bool(lit()) == (direction == 1) and
                  cuts() == equal(16) and trigs() == before and 'CANCEL' in d.tiles())
            if direction == 1:
                shot('distinct')
        s.turn(-16)
        s.turn(7)
        check('sensitivity restores preview without touching cuts', lit() == list(range(8)) and cuts() == equal(16))
        s.tap(BTN_BOT)
        check('Cancel discards preview', cuts() == equal(16) and trigs() == before and d.tiles() == ['SLICES', 'CUT'])
        s.tap(BTN_TOP, after_ms=1000)
        s.tap(BTN_BACK)
        check('Back discards preview and stays on Slices', cuts() == equal(16) and trigs() == before and d.tiles() == ['SLICES', 'CUT'])
        import hle
        hle.enable_audio(vp)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=1400)
        s.tap(BTN_TOP, after_ms=1000)
        s.turn(1)
        s.pad(0, 3, hold_ms=35, after_ms=35)
        rd = vp.call_fn(sym_rd, 0)
        got = (vp.r32(rd + RD_START), vp.r32(rd + RD_END), vp.mu.mem_read(rd + RD_ACTIVE, 1)[0]) if rd else None
        check('pad 4 auditions proposed boundaries', got and got[2] == 1 and
              all(0 <= hit - x < 60 for hit, x in zip(HITS[3:5], got)), got)
        s.tap(BTN_TOP)
        cl = cuts()
        shot('applied')
        check('apply finds all seven internal attacks within 60 frames', len(cl) == 7 and
              all(0 <= hit - x * FRAMES // MAX < 60 for hit, x in zip(HITS[1:], cl)), cl)
        check('apply changes only the cut list', trigs() == before and d.tiles() == ['SLICES', 'CUT'], trigs())
        check('APPLY lands on CUT rather than exposing the equal-grid encoder',
              'Tap SLICES for Beat' not in d.texts()[-12:])
        if cut_undo:
            shift(True)
            s.tap(BTN_BACK, after_ms=220)
            shift(False)
            check('Undo APPLY restores manual cuts and trigs',
                  cuts() == equal(16) and trigs() == before and d.tiles() == ['SLICES', 'CUT'])
            shot('undo-apply')
            s.tap(BTN_TOP, after_ms=250)
            s.tap(BTN_TOP, after_ms=1000)
            s.turn(1)
            s.tap(BTN_TOP)
            check('same sensitivity restores the same cuts', cuts() == cl and trigs() == before)
        s.tap(BTN_TOP, after_ms=250)
        check('top key returns from CUT to SLICES without rescanning',
              d.tiles() == ['SLICES', 'CUT'] and 'Tap SLICES for Beat' in d.texts()[-12:] and cuts() == cl)
        shift(True)
        s.tap(BTN_BOT)
        shift(False)
        s.tap(BTN_CLICK)
        check('PLACE writes the proposed slices to the four trigs',
              trigs() == [(i, *edges(cl, k)) for k, i in enumerate(TRIGS)], trigs())
        s.run_ms(2500)
        import sdcard
        data = sdcard.read_file(vp.card.path, '/workspace/cfwMod')
        saved = struct.pack('<8H', 8, *cl) if len(cl) == 7 else None
        check('workspace holds the applied cuts', data and data[32 + O_CUT:48 + O_CUT] == saved)
    print(f'{sum(results)}/{len(results)} passed. Screenshots in {out}')
    if not all(results):
        sys.exit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ppf')
    parser.add_argument('--mono', action='store_true', help='run the full cuts and audition workflow on a mono file')
    parser.add_argument('--cut-undo', action='store_true', help='undo and repeat APPLY before PLACE')
    args = parser.parse_args()
    main(args.ppf, args.mono, args.cut_undo)
