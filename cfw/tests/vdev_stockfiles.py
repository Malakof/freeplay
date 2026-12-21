#!/usr/bin/env python3
"""Stock unchanged, saved files (docs/DEBUG_PLAN.md step 4) on the virtual Play+ / Play RT / K66: the same edits and
File > Save Project on stock's image and on FreePlay's write the same stock files, byte for byte.

The edits: break120.wav into a new pool folder (Load Wav, Auto Name), trigs on track 1 steps 1 and 5 and track 2 step
3, step 5 with a Note lock (+5); then File > Save Project (a new project: Auto Name, confirm). Every file under
/Projects and /workspace is compared. The intended differences: FreePlay's own files (cfwMod.<project>, cfwMod), and
the pool folder's Auto Name in samplesMetadata (FreePlay's shortened word lists pick another name: masked; stock's
FUN_600e2d04 makes "Adjective noun", one in ten "Noun-noun", seeded by the time).
Stock's files are kept (VPLAY_DIR/stockfiles, by the stock image's SHA-256).

usage: vdev_stockfiles.py <patched.ppf> [--stock <stock.ppf>]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'vdev')]

PROF = os.environ.get('VPLAY_PROFILE', 'playplus-1.3.0')
TARGET = 'playplus-1.3.0' if PROF.startswith('playplus') else 'play-1.6.0'
OURS = re.compile(r'(^|/)cfwMod(\..*)?$')
AUTO_NAME = re.compile(rb'\x1a([\x02-\x40])')     # samplesMetadata: a length-delimited field (tag 3), its name


def save(ppf, work):
    """the edits and the save on that image: {path: hex} of every file under /Projects and /workspace"""
    from vdev_slice import Device
    from vdev_sliceview import BOOT_MS, WAVES, make_wavs
    import flows
    import pyfat
    import stage
    os.environ['VPLAY_DIR'] = work
    os.makedirs(work, exist_ok=True)
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    sha = hashlib.sha256(open(ppf, 'rb').read()).hexdigest()[:10]
    snap = os.path.join(work, f'{os.path.basename(ppf)}.{sha}.wav.boot.snap')
    if not os.path.exists(snap):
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
    for t, c in ((0, 0), (0, 4), (1, 2)):
        s.pad(t, c, hold_ms=40, after_ms=150)
    vp.inputs.pad(0, 4, 0)
    s.run_ms(100)
    s.knob(1, 5, after_ms=300)
    vp.inputs.pad(0, 4, 1)
    s.run_ms(300)
    flows.close_menu(s)
    s.run_ms(500)
    flows.open_menu(s)
    flows.enter_item(s, 0, after_ms=600)
    flows.enter_item(s, 2, after_ms=1500)            # File > Save Project (a new project: Auto Name, confirm)
    s.tap(9, after_ms=500)
    s.tap(0, after_ms=20000)
    s.run_ms(3000)
    fs, out = pyfat.Fat32(vp.card.path), {}

    def walk(dn):
        for n, a, _ in fs.listdir(dn):
            if n not in ('.', '..'):
                p = dn.rstrip('/') + '/' + n
                if a & pyfat.ATTR_DIR:
                    walk(p)
                else:
                    out[p] = fs.read_file(p).hex()
    try:
        for top in ('/Projects', '/workspace'):
            walk(top)
    finally:
        fs.close()
    return out


def norm(path, b):
    """the bytes compared: samplesMetadata with its names' text taken out (the Auto Name'd folder)"""
    if not path.endswith('samplesMetadata'):
        return b
    out, i = bytearray(), 0
    for m in AUTO_NAME.finditer(b):
        if m.start() < i:
            continue
        n = m.group(1)[0]
        name = b[m.end():m.end() + n]
        if re.fullmatch(rb'[A-Z][a-z-]+[ -][a-z-]+', name):   # Auto Name: "Adjective noun" / "Noun-noun"
            out += b[i:m.start()] + b'\x1a<name>'
            i = m.end() + n
    return bytes(out + b[i:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--stock')
    ap.add_argument('--save-to')                     # (internal: one image's files, in its own process)
    a = ap.parse_args()
    base = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    if a.save_to:
        json.dump(save(a.ppf, os.environ['VPLAY_DIR']), open(a.save_to, 'w'))
        return 0
    stock = a.stock or os.path.join(TOP, json.load(open(os.path.join(TOP, 'cfw', 'targets', TARGET, 'target.json')))['input'])
    sha = hashlib.sha256(open(stock, 'rb').read()).hexdigest()[:12]
    cache = os.path.join(base, 'stockfiles', f'{PROF}.{sha}')
    sdir = os.path.join(cache, 'image')              # (the stock image alone in its folder: no FreePlay module beside it)
    os.makedirs(sdir, exist_ok=True)
    if not os.path.exists(os.path.join(sdir, os.path.basename(stock))):
        shutil.copy(stock, sdir)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    def child(ppf, work, to):
        env = dict(os.environ, VPLAY_DIR=work)
        subprocess.run([sys.executable, os.path.abspath(__file__), ppf, '--save-to', to], env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {k: bytes.fromhex(v) for k, v in json.load(open(to)).items()}

    ref = os.path.join(cache, 'files.json')
    want = {k: bytes.fromhex(v) for k, v in json.load(open(ref)).items()} if os.path.exists(ref) else \
        child(os.path.join(sdir, os.path.basename(stock)), os.path.join(cache, 'vp'), ref)
    got = child(a.ppf, os.path.join(base, 'stockfiles_fp'), os.path.join(base, 'stockfiles_fp.json'))
    theirs = {k for k in got if not OURS.search(k)}
    proj = [k for k in want if k.startswith('/Projects/') and k.count('/') >= 3]   # (the Play's: no synth patches)
    check(f'the saved project: stock\'s {len(want)} files, no others but FreePlay\'s own', len(proj) >= 4 and theirs == set(want),
          f'missing {sorted(set(want) - theirs)}, extra {sorted(theirs - set(want))}')
    diff = sorted(k for k in set(want) & theirs if norm(k, want[k]) != norm(k, got[k]))
    check('every stock file byte for byte the same (the Auto Name\'d folder aside)', not diff,
          ', '.join(f'{k} ({len(want[k])} vs {len(got[k])} bytes)' for k in diff))
    check('FreePlay\'s settings beside them (cfwMod.<project>, the workspace\'s cfwMod)',
          any(k.startswith('/Projects/cfwMod.') for k in got) and '/workspace/cfwMod' in got, str(sorted(set(got) - theirs)))
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
