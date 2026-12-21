#!/usr/bin/env python3
"""Stock unchanged, pad LEDs and screens (docs/DEBUG_PLAN.md step 4, "screens and LEDs outside FreePlay's views") on
the virtual Play+ / Play RT / K66: the same input on stock's image and on FreePlay's; at each checkpoint the frame of
all 160 pad LEDs (viewer.leds: after brightness and blink) and the screen's texts are compared.

Checkpoints: boot; trigs on track 1 (steps 1, 5, 9, 13) and track 2 (step 3); a step held; track 2 muted; track 1
soloed; track 2 selected; bank 2; the pattern view; Perform; the Menu; playing (1 s in). The one intended difference
(all boards, reviewed 2026-12-05 with --show): FreePlay's track colours (tcol.c, colors.c) on the step grid: a select
pad (column 19) lit in its track's colour, the eight apart; a trig pad lit in its track's colour: one per row, the hue
of that row's select pad. Every other pad as stock's, every checkpoint. The screens' texts are not compared (FreePlay
redraws most screens); --show prints them with each checkpoint's pad differences.
Stock's record is kept (VPLAY_DIR/stockleds, by the stock image's SHA-256).

usage: vdev_stockleds.py <patched.ppf> [--stock <stock.ppf>] [--show]   (exit status 0 = all pass)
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
from vdev_slice import boot_snapshot, Device  # noqa: E402

PROF = os.environ.get('VPLAY_PROFILE', 'playplus-1.3.0')
TARGET = 'playplus-1.3.0' if PROF.startswith('playplus') else 'play-1.6.0'
BTN_PLAY, BTN_SHIFT, BTN_PATTERN, BTN_PERFORM = 8, 10, 2, 9
TRIGS = [(0, 0), (0, 4), (0, 8), (0, 12), (1, 2)]


def track_colours(wl, gl, diff):
    """the differing pads that are FreePlay's track colours (see above)"""
    def hue(x):
        n = sum(v * v for v in x) ** 0.5
        return [v / n for v in x]

    def near(x, y):
        return sum(a * b for a, b in zip(hue(x), hue(y))) > 0.98
    lit = [i for i in diff if any(wl[i]) and any(gl[i])]
    sel = {i // 20: gl[i] for i in lit if i % 20 == 19}
    ok = set()
    if len({tuple(x) for x in sel.values()}) == len(sel):   # (the tracks' colours apart)
        ok.update(r * 20 + 19 for r in sel)
    for r in range(8):
        trig = [i for i in lit if i // 20 == r and i % 20 < 16]
        side = sel.get(r) or gl[r * 20 + 19]
        if trig and len({tuple(gl[i]) for i in trig}) == 1 and any(side) and near(gl[trig[0]], side):
            ok.update(trig)
    return ok


def record(ppf, work):
    """the checkpoints on that image: [(name, [[r, g, b]] * 160, [texts])]"""
    import flows
    import hle
    import viewer
    os.environ['VPLAY_DIR'] = work
    os.makedirs(work, exist_ok=True)
    sha = hashlib.sha256(open(ppf, 'rb').read()).hexdigest()[:10]
    snap = os.path.join(work, f'{os.path.basename(ppf)}.{sha}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    card, boot_card = os.path.join(work, 'sd.img'), snap + '.sd.img'
    if not os.path.exists(boot_card):
        shutil.copy(card, boot_card)
    shutil.copy(boot_card, card)
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    out = []

    def cp(name, ms=600):
        vp.eve.cmd_log.clear()
        s.run_ms(ms)
        out.append((name, viewer.leds(vp), sorted(set(d.texts()))))

    def shift_key(b):
        vp.inputs.button(BTN_SHIFT, 0)
        s.run_ms(60)
        s.tap(b, after_ms=200)
        vp.inputs.button(BTN_SHIFT, 1)
        s.run_ms(200)
    hle.enable_audio(vp)
    cp('boot', 1000)
    for r, c in TRIGS:
        s.pad(r, c, hold_ms=40, after_ms=150)
    cp('trigs')
    vp.inputs.pad(0, 4, 0)
    cp('step held', 500)
    vp.inputs.pad(0, 4, 1)
    s.run_ms(300)
    s.pad(1, 16, hold_ms=40, after_ms=100)
    cp('track 2 muted')
    s.pad(1, 16, hold_ms=40, after_ms=200)
    s.pad(0, 17, hold_ms=40, after_ms=100)
    cp('track 1 soloed')
    s.pad(0, 17, hold_ms=40, after_ms=200)
    s.pad(1, 19, hold_ms=40, after_ms=100)
    cp('track 2 selected')
    s.pad(0, 19, hold_ms=40, after_ms=200)
    shift_key(BTN_PATTERN)
    cp('bank 2')
    shift_key(BTN_PATTERN)
    s.tap(BTN_PATTERN, after_ms=100)
    cp('pattern view')
    s.tap(BTN_PATTERN, after_ms=300)
    s.tap(BTN_PERFORM, after_ms=100)
    cp('perform')
    s.tap(BTN_PERFORM, after_ms=300)
    flows.open_menu(s)
    cp('menu')
    flows.close_menu(s)
    s.run_ms(300)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=0)
    cp('playing', 1000)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--stock')
    ap.add_argument('--show', action='store_true')
    ap.add_argument('--record-to')
    a = ap.parse_args()
    base = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    if a.record_to:
        json.dump(record(a.ppf, os.environ['VPLAY_DIR']), open(a.record_to, 'w'))
        return 0
    stock = a.stock or os.path.join(TOP, json.load(open(os.path.join(TOP, 'cfw', 'targets', TARGET, 'target.json')))['input'])
    sha = hashlib.sha256(open(stock, 'rb').read()).hexdigest()[:12]
    cache = os.path.join(base, 'stockleds', f'{PROF}.{sha}')
    sdir = os.path.join(cache, 'image')
    os.makedirs(sdir, exist_ok=True)
    if not os.path.exists(os.path.join(sdir, os.path.basename(stock))):
        shutil.copy(stock, sdir)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    def child(ppf, work, to):
        env = dict(os.environ, VPLAY_DIR=work)
        subprocess.run([sys.executable, os.path.abspath(__file__), ppf, '--record-to', to], env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return json.load(open(to))
    ref = os.path.join(cache, 'leds.json')
    want = json.load(open(ref)) if os.path.exists(ref) else \
        child(os.path.join(sdir, os.path.basename(stock)), os.path.join(cache, 'vp'), ref)
    got = child(a.ppf, os.path.join(base, 'stockleds_fp'), os.path.join(base, 'stockleds_fp.json'))
    check('the same checkpoints on both images', [w[0] for w in want] == [g[0] for g in got],
          f'{[w[0] for w in want]} vs {[g[0] for g in got]}')
    for (name, wl, wt), (_, gl, gt) in zip(want, got):
        lit = sum(1 for x in wl if any(x))
        diff = [i for i, (x, y) in enumerate(zip(wl, gl)) if x != y]
        ok = track_colours(wl, gl, diff)
        bad = [i for i in diff if i not in ok]
        if a.show and diff:
            print(f'     {name}: {len(diff)} pads differ: ' + ', '.join(f'r{i // 20}c{i % 20} {wl[i]}->{gl[i]}' for i in diff[:24]))
        check(f'{name}: the pad LEDs as stock\'s ({lit} lit; track colours: {len(ok)})', not bad,
              ', '.join(f'r{i // 20}c{i % 20} {wl[i]}->{gl[i]}' for i in bad[:8]))
        tw, tg = set(wt), set(gt)
        if a.show and tw != tg:
            print(f'     {name}: texts only stock {sorted(tw - tg)[:12]}; only FreePlay {sorted(tg - tw)[:12]}')
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
