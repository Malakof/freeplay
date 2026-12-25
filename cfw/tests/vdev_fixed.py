#!/usr/bin/env python3
"""J26 Fixed Sample on an emulated Play. Use one VPLAY_DIR per image and profile."""
import argparse
import hashlib
import os
import tempfile
from pathlib import Path

from vdev_slicer import BTN_BACK, BTN_CLICK, BTN_PERFORM, BTN_SHIFT, BTN_TOP, TRIGS
from vdev_slice import Device
from vdev_sliceview import BOOT_MS, WAVES, make_wavs
from vdev_chance import BTN_COPY
import flows
import hle
import stage


def boot(ppf):
    digest = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    profile = os.environ.get('VPLAY_PROFILE') or hle.detect_profile(ppf)
    work = Path(os.environ.get('VPLAY_DIR', '/tmp/vplay-fixed')) / 'fixed' / profile / digest[:12]
    work.mkdir(parents=True, exist_ok=True)
    os.environ['VPLAY_DIR'] = str(work)
    snap = work / 'wav.boot.snap'
    print(profile, digest, work, flush=True)
    if not snap.exists():
        make_wavs(work / 'wavs')
        files = {f'/Samples/{n}': (work / 'wavs' / n).read_bytes() for n in WAVES}
        _, reason = stage.stage(ppf, None, str(snap), insns=BOOT_MS * 100_000, seconds=3600,
                                quiet=True, sd_files=files)
        if reason:
            snap.unlink(missing_ok=True)
            raise RuntimeError(reason)
    return work, str(snap)


def load_pool(ppf, work, snap):
    d = Device(ppf, snap)
    d.s.run_ms(200)
    flows.load_samples(d.s, [0, 1, 2])
    d.s.shot(str(work / 'pool.png'))
    print('Loaded', WAVES, d.texts()[-10:], flush=True)
    return d


def run(d, work):
    s, v = d.s, d.vp

    def assign(row, i, param, value):
        st = d.step(row, i)
        v.call_fn(d.vfn(st, 0x10), st, param, value)  # STEP_VT_SET_PARAM

    def grid():
        # A step includes the parameter locks, attack, pitch and microtiming.
        return tuple(bytes(v.mu.mem_read(d.step(t, 0), 42 * 64)) for t in (0, 1))

    def hits():
        return [(i, *(d.param(0, i, k) for k in (9, 0, 20))) for i in range(16) if d.is_on(0, i)]

    def check(label, expected):
        got = hits()
        print(label, got, d.tiles(), d.texts()[-10:], flush=True)
        assert not v.stopped and grid() == expected, label

    def shift(on):
        v.inputs.button(BTN_SHIFT, int(not on))
        s.run_ms(100)

    def chord(key):
        shift(True)
        s.tap(key, after_ms=250)
        shift(False)
        s.run_ms(200)

    def preview(label):
        if d.tiles() != ['SAMPLE', 'FOLDER']:
            s.touch(2)
        assert d.tiles() == ['SAMPLE', 'FOLDER'], (d.tiles(), d.texts()[-12:])
        shift(True)
        s.run_ms(150)
        assert d.tiles() == ['FIXED', 'BROWSER'], d.tiles()
        s.shot(str(work / 'fixed-shift.png'))
        s.tap(BTN_TOP, after_ms=250)
        shift(False)
        s.run_ms(180)
        assert d.tiles() == ['CANCEL', 'OFF'], (d.tiles(), d.texts()[-12:])
        v.eve.cmd_log.clear()
        s.turn(-1, after_ms=350)
        s.shot(str(work / f'fixed-{label}.png'))
        check(label, before)
        words = d.texts()
        assert any(words[i:i + 6] == ['SAMPLE', '3', 'CHANGE', '3', 'KEEP', '1']
                   for i in range(len(words) - 5)), words[-20:]

    # A hit with the same sample on another track is outside the operation.
    s.pad(1, 0, hold_ms=40, after_ms=120)
    assign(1, 0, 9, 0)
    for k, i in enumerate(TRIGS):
        s.pad(0, i, hold_ms=40, after_ms=120)
        assign(0, i, 9, int(k == 2))
        assign(0, i, 0, 4400 + 600 * k)  # sample-track levels, not MIDI velocities
        assign(0, i, 20, 1 + k)
    print('Fixture', hits(), flush=True)
    assert hits() == [(i, int(k == 2), 4400 + 600 * k, 1 + k) for k, i in enumerate(TRIGS)]
    before = grid()
    # Build the byte-for-byte reference through the stock sample setter alone.
    for i in (0, 4, 12):
        assign(0, i, 9, 2)
    after = grid()
    for i in (0, 4, 12):
        assign(0, i, 9, 0)
    assert before == grid() and before != after

    preview('cancel')
    s.tap(BTN_BACK, after_ms=300)
    check('Back leaves trigs untouched', before)
    preview('cancel-key')
    s.tap(BTN_TOP, after_ms=300)
    check('Cancel key leaves trigs untouched', before)
    preview('preview')
    s.tap(BTN_CLICK, after_ms=350)
    s.shot(str(work / 'fixed-applied.png'))
    check('Click replaces three samples and preserves the exception', after)
    assert d.tiles() == ['FIXED', 'FOLDER'], (d.tiles(), d.texts()[-10:])
    assert [h[1] for h in hits()] == [2, 2, 1, 2] and not d.menu_is_open()
    s.tap(BTN_BACK, after_ms=350)
    check('Home', after)
    chord(BTN_BACK)
    check('One Undo from home', before)
    chord(BTN_PERFORM)
    check('Redo from home', after)
    s.pad(0, 14, hold_ms=40, after_ms=300)
    print('New hit', hits(), flush=True)
    s.shot(str(work / 'fixed-new-pad.png'))
    assert d.is_on(0, 14) and d.param(0, 14, 9) == 2
    new_hit = grid()
    chord(BTN_BACK)
    check('Undo new hit alone', after)
    chord(BTN_PERFORM)
    check('Redo new hit with fixed sample', new_hit)

    # Stock Copy on an existing hit toggles its trig bit off on release.
    # Check all bytes while held, and the parameters after release as well.
    # Pasting into an empty pad must also leave its new trig switched on.
    def raw(i):
        return bytes(v.mu.mem_read(d.step(0, i), 42))

    exception = raw(8)

    def clipboard(i, paste=False):
        v.inputs.pad(0, i, 0)
        s.run_ms(150)
        if paste:
            chord(BTN_COPY)
        else:
            s.tap(BTN_COPY, after_ms=300)
        held = raw(i)
        v.inputs.pad(0, i, 1)
        s.run_ms(300)
        released = raw(i)
        print('Paste' if paste else 'Copy', i, 'held', held.hex(), 'released', released.hex(), hits(), flush=True)
        assert held == exception
        assert released[:-1] == exception[:-1] and (released[-1] ^ exception[-1]) in (0, 0x80)

    clipboard(8)
    clipboard(15, paste=True)
    assert d.is_on(0, 15) and raw(15) == exception
    clipboard(14, paste=True)
    assert raw(15) == exception
    s.shot(str(work / 'fixed-paste.png'))
    print('PASS Fixed Sample: cancel, replace, exception, levels, timing, Undo, Redo, new hit, paste')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ppf')
    args = parser.parse_args()
    if not __debug__:
        parser.error('assertions require Python without -O')
    # Always start the CLI with a fresh virtual card. Loading a new pool
    # against an older card would make sample slot numbers unreliable.
    root = os.environ.get('VPLAY_DIR')
    if root:
        Path(root).mkdir(parents=True, exist_ok=True)
    os.environ['VPLAY_DIR'] = tempfile.mkdtemp(prefix='vplay-fixed-', dir=root)
    folder, snapshot = boot(args.ppf)
    run(load_pool(args.ppf, folder, snapshot), folder)
