#!/usr/bin/env python3
"""Stock unchanged, audio (docs/DEBUG_PLAN.md step 4) on the virtual Play+ / Play RT / K66: the same trigs on the
stock image and on FreePlay's render the same samples, bit for bit, wherever FreePlay is not meant to change the sound
(no LFO, no filter type, no Sustain / Release, no slicing: stock's own engine with FreePlay's hooks in its path).

Cases (break120.wav loaded into the pool, then played 2.5 s from the first block with sound):
  * plain: a trig on tracks 1 and 2, step 1;
  * locks: track 1 trigs on steps 1 and 5, step 5 with a Note lock (+5) and a Volume lock (-12); track 2 a trig on
    step 3 with a Note lock (-7): the locks go through stock's step code, FreePlay's live-parameter and lock hooks.
With VPLAY_DROP_APPENDED=1 (run_all's suite noextaudio) FreePlay's image runs without its appended records, as
stock (vdev_noext.py). Stock's renders are kept (VPLAY_DIR/stockaudio, by the stock image's SHA-256): the stock image never changes.

usage: vdev_stockaudio.py <patched.ppf> [--stock <stock.ppf>]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'vdev')]
from vdev_slice import Device  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, make_wavs  # noqa: E402

PROF = os.environ.get('VPLAY_PROFILE', 'playplus-1.3.0')
TARGET = 'playplus-1.3.0' if PROF.startswith('playplus') else 'play-1.6.0'
BTN_PLAY = 8
MS = 2500
CASES = {
    'plain': [('trig', 0, 0), ('trig', 1, 0)],
    'locks': [('trig', 0, 0), ('trig', 0, 4), ('lock', 0, 4, 1, 5), ('lock', 0, 4, 6, -12),
              ('trig', 1, 2), ('lock', 1, 2, 1, -7)],
}


def render(ppf, case, work):
    """the case on that image: its blocks (bytes) from the first one with sound"""
    import flows
    import hle
    from vdev_audio import capture
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    sha = hashlib.sha256(open(ppf, 'rb').read()).hexdigest()[:10]   # (a snapshot only fits its own build)
    snap = os.path.join(work, f'{os.path.basename(ppf)}.{sha}.wav.boot.snap')
    if not os.path.exists(snap):
        import stage
        files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
        stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    card, boot_card = os.path.join(work, 'sd.img'), snap + '.sd.img'   # (each run from the card as it booted: an
    if not os.path.exists(boot_card):                                  # earlier run's project stays on it)
        shutil.copy(card, boot_card)
    shutil.copy(boot_card, card)
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    s.run_ms(300)
    flows.load_samples(s, [0])
    for a in CASES[case]:
        if a[0] == 'trig':
            s.pad(a[1], a[2], hold_ms=40, after_ms=150)
        else:                                        # the trig held, a knob turned: a lock
            vp.inputs.pad(a[1], a[2], 0)
            s.run_ms(100)
            s.knob(a[3], a[4], after_ms=300)
            vp.inputs.pad(a[1], a[2], 1)
            s.run_ms(300)
    hle.enable_audio(vp)
    blocks = capture(vp)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=MS)
    pcm = b''.join(blocks)
    k = next((i for i in range(0, len(pcm), 2) if abs(int.from_bytes(pcm[i:i + 2], 'little', signed=True)) > 50), None)
    return pcm[k - k % 4:] if k is not None else b''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--stock')
    ap.add_argument('--case')                        # (internal: one case on one image, its render to stdout's file)
    ap.add_argument('--render-to')
    a = ap.parse_args()
    base = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    if a.case:                                       # a child: one render (each image in its own process)
        open(a.render_to, 'wb').write(render(a.ppf, a.case, os.environ['VPLAY_DIR']))
        return 0
    stock = a.stock or os.path.join(TOP, json.load(open(os.path.join(TOP, 'cfw', 'targets', TARGET, 'target.json')))['input'])
    sha = hashlib.sha256(open(stock, 'rb').read()).hexdigest()[:12]
    cache = os.path.join(base, 'stockaudio', f'{PROF}.{sha}')
    sdir = os.path.join(cache, 'image')              # (the stock image alone in its folder: no FreePlay module beside it)
    os.makedirs(sdir, exist_ok=True)
    if not os.path.exists(os.path.join(sdir, os.path.basename(stock))):
        shutil.copy(stock, sdir)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    def child(ppf, case, work, to):
        env = dict(os.environ, VPLAY_DIR=work)
        if ppf.startswith(sdir):
            env.pop('VPLAY_DROP_APPENDED', None)
        subprocess.run([sys.executable, os.path.abspath(__file__), ppf, '--case', case, '--render-to', to], env=env,
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return open(to, 'rb').read()

    for case in CASES:
        ref = os.path.join(cache, f'{case}.pcm')
        if not os.path.exists(ref):
            child(os.path.join(sdir, os.path.basename(stock)), case, os.path.join(cache, 'vp'), ref)
        want = open(ref, 'rb').read()
        got = child(a.ppf, case, os.path.join(base, 'stockaudio_fp' + ('_noext' if os.environ.get('VPLAY_DROP_APPENDED') else '')), os.path.join(base, f'stockaudio_{case}.pcm'))
        n = min(len(want), len(got)) & ~3
        diff = next((i // 4 for i in range(0, n, 4) if want[i:i + 4] != got[i:i + 4]), None)
        check(f'{case}: the same {n // 4} frames as stock\'s render', n >= 44100 * 4 and diff is None,
              f'{n // 4} frames compared, first difference at frame {diff}')
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
