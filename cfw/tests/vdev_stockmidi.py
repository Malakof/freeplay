#!/usr/bin/env python3
"""Stock unchanged, MIDI out (docs/DEBUG_PLAN.md step 4) on the virtual Play+ / Play RT / K66: the same bank-2 trigs on
stock's image and on FreePlay's send the same messages to the Jack output, in the same audio blocks (MIDI FX off: the
default; FreePlay's per-port output, note pairs, chance and lock hooks in the path).

Bank 2 (Shift + Pattern): track 9 on Jack channel 1, trigs on steps 1, 5 and 9 (step 5 with a Note lock +5 and a
Velocity lock -20, step 9 with Chord Major), track 10 on Jack channel 2, trigs on steps 3 and 7 (step 7 Note -7); played
two seconds, stopped. Every call of stock's Jack output handler is recorded: its 8-byte message and the audio block it
came in. The notes: the same messages in the same blocks. The stop's all notes off (CC 123 on every channel) come when
the main loop takes the Play key, a pass later or sooner where FreePlay's pass is longer or shorter: the same messages,
the same blocks apart, the first at most two blocks (5.8 ms) from stock's.
Stock's record is kept (VPLAY_DIR/stockmidi, by the stock image's SHA-256).

usage: vdev_stockmidi.py <patched.ppf> [--stock <stock.ppf>]   (exit status 0 = all pass)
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
K66, PLAY = PROF.endswith('k66'), 'play-1.6.0' in PROF
JACK = 0x42e0 if K66 else 0x6002290c if PLAY else 0x600ab67c          # stock's Jack output handler (vdev_scale)
BTN_PLAY, BTN_SHIFT = 8, 10
# (track row, step, knob, delta): a trig held, a knob turned; knob 2 Device (-40: Jack channel 1, then + n), 1 Note,
# 6 Velocity, 7 Chord
TRIGS = [(0, 0), (0, 4), (0, 8), (1, 2), (1, 6)]
EDITS = [(0, 0, 2, -40), (0, 4, 2, -40), (0, 8, 2, -40), (1, 2, 2, -40), (1, 2, 2, 1), (1, 6, 2, -40), (1, 6, 2, 1),
         (0, 4, 1, 5), (0, 4, 6, -20), (0, 8, 7, 3), (1, 6, 1, -7)]


def record(ppf, work):
    """the case on that image: [(audio block, message hex)] of every Jack output call while playing"""
    import hle
    from unicorn.arm_const import UC_ARM_REG_R1
    os.environ['VPLAY_DIR'] = work
    os.makedirs(work, exist_ok=True)
    sha = hashlib.sha256(open(ppf, 'rb').read()).hexdigest()[:10]
    snap = os.path.join(work, f'{os.path.basename(ppf)}.{sha}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    card, boot_card = os.path.join(work, 'sd.img'), snap + '.sd.img'   # (each run from the card as it booted: an
    if not os.path.exists(boot_card):                                  # earlier run's project stays on it)
        shutil.copy(card, boot_card)
    shutil.copy(boot_card, card)
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    s.run_ms(300)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(2, after_ms=200)                           # bank 2
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(200)
    for row in (0, 1):
        s.pad(row, 19, hold_ms=40, after_ms=200)     # the track selected
        for r, c in TRIGS:
            if r == row:
                s.pad(r, c, hold_ms=40, after_ms=200)
    for r, c, k, dlt in EDITS:
        vp.inputs.pad(r, c, 0)
        s.run_ms(100)
        s.knob(k, dlt, after_ms=300)
        vp.inputs.pad(r, c, 1)
        s.run_ms(300)
    hle.enable_audio(vp)
    msgs = []
    vp.hook_addr(JACK, lambda *_: msgs.append((getattr(vp, 'audio_blocks', 0),
                                               bytes(vp.mu.mem_read(vp.mu.reg_read(UC_ARM_REG_R1), 8)).hex())))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=2000)
    stop = len(msgs)                                 # (the messages from here on are the stop's)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=500)
    b0 = msgs[0][0] if msgs else 0
    return [(b - b0, m, i >= stop) for i, (b, m) in enumerate(msgs)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--stock')
    ap.add_argument('--record-to')                   # (internal: one image's record, in its own process)
    a = ap.parse_args()
    base = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    if a.record_to:
        json.dump(record(a.ppf, os.environ['VPLAY_DIR']), open(a.record_to, 'w'))
        return 0
    stock = a.stock or os.path.join(TOP, json.load(open(os.path.join(TOP, 'cfw', 'targets', TARGET, 'target.json')))['input'])
    sha = hashlib.sha256(open(stock, 'rb').read()).hexdigest()[:12]
    cache = os.path.join(base, 'stockmidi', f'{PROF}.{sha}')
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
        subprocess.run([sys.executable, os.path.abspath(__file__), ppf, '--record-to', to], env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return [tuple(x) for x in json.load(open(to))]

    def split(r):                                    # (the rest, the stop's all notes off relative to its first, its block)
        off = lambda x: x[2] and x[1][:2] == '06' and x[1][12:14] == '7b'   # noqa: E731 CC 123 (byte 6) after the stop
        rest, stop = [x[:2] for x in r if not off(x)], [x[:2] for x in r if off(x)]
        return rest, [(b - stop[0][0], m) for b, m in stop], stop[0][0] if stop else None

    def first_diff(x, y):
        return next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), None if len(x) == len(y) else min(len(x), len(y)))
    ref = os.path.join(cache, 'jack.json')
    want = [tuple(x) for x in json.load(open(ref))] if os.path.exists(ref) else \
        child(os.path.join(sdir, os.path.basename(stock)), os.path.join(cache, 'vp'), ref)
    got = child(a.ppf, os.path.join(base, 'stockmidi_fp'), os.path.join(base, 'stockmidi_fp.json'))
    (wp, ws, wb), (gp, gs, gb) = split(want), split(got)
    ons = sum(1 for _, m in wp if m[:2] == '04' and m[14:16] != '00')
    k = first_diff(wp, gp)
    check(f'notes: stock\'s {len(wp)} Jack messages ({ons} note ons), same bytes, same blocks', ons >= 6 and k is None,
          f'{len(wp)} vs {len(gp)}; first difference #{k}: {wp[k] if k is not None and k < len(wp) else None} vs '
          f'{gp[k] if k is not None and k < len(gp) else None}')
    k = first_diff(ws, gs)
    check(f'the stop: stock\'s {len(ws)} all notes off, the same blocks apart, '
          f'{None if gb is None or wb is None else gb - wb} block(s) after stock\'s', len(ws) >= 16 and k is None and gb is not None
          and -2 <= gb - wb <= 2,  # (Play+ since e917d31: a block before stock's, its main-loop pass shorter at the key)
          f'{len(ws)} vs {len(gs)}, first difference #{k}, stop at block {gb} vs {wb}')
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
