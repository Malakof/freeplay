#!/usr/bin/env python3
"""The synth patch editor on the 15 knobs (synthed.c, Play+): on the home of a synth track (track 9, Device Synth 1) the
bottom key reads PATCH and opens the editor: TONE first (the oscillator, filter and amp rows), a knob turn changes its
parameter and shows it in the header, the encoder pages (SHAPE, MATRIX), Back goes home.
usage: vdev_synthed.py <patched.ppf> [shot dir]   (exit status 0 = all pass)"""
import hashlib
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'vdev'), HERE]
from vdev_slice import Device, boot_snapshot  # noqa: E402


def main():
    ppf = sys.argv[1]
    shots = sys.argv[2] if len(sys.argv) > 2 else None
    work = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    os.makedirs(work, exist_ok=True)
    snap = os.path.join(work, f'{os.path.basename(ppf)}.{hashlib.sha256(open(ppf, "rb").read()).hexdigest()[:10]}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    res = []

    def check(name, ok, detail=''):
        res.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if not ok else ''))

    def key(b, ms=600):
        del vp.eve.cmd_log[:]
        vp.inputs.button(b, 0)
        s.run_ms(60)
        vp.inputs.button(b, 1)
        s.run_ms(ms)
        return d.texts()

    def shot(n):
        if shots:
            os.makedirs(shots, exist_ok=True)
            s.shot(os.path.join(shots, n + '.png'))

    s.run_ms(300)
    vp.inputs.button(10, 0)  # Shift + key 2: bank 2 (tracks 9 .. 16)
    s.run_ms(50)
    s.tap(2, after_ms=200)
    vp.inputs.button(10, 1)
    s.run_ms(200)
    s.pad(0, 19, hold_ms=40, after_ms=300)  # track 9 (Device Synth 1 by default)
    s.pad(0, 0, hold_ms=40, after_ms=300)
    s.pad(0, 4, hold_ms=40, after_ms=300)
    s.pad(0, 19, hold_ms=40, after_ms=300)
    s.touch(6, hold_ms=60, after_ms=300)    # a knob page, then Back: the home
    t = key(7, 800)
    shot('home')
    check('home: the synth and patch in the sample box, PATCH key', 'Synth 1 (VAP)' in t and 'Init' in t, str(t))
    t = key(3, 800)
    shot('tone')
    check('PATCH opens the editor: TONE, its three rows', 'TONE' in t and 'Cutoff' in t and 'Atk' in t and 'Mix' in t and 'Shape1' in t and not any(x.endswith('.') for x in t), str(t))
    check('the header names the synth and patch', 'Synth 1 (VAP)' in t and 'Init' in t, str(t))
    del vp.eve.cmd_log[:]
    s.knob(5, 12, after_ms=400)              # knob 5 = CUTOFF
    t = d.texts()
    shot('cutoff')
    check('knob 5 turns Cutoff, shown in the header', t.count('Cutoff') >= 2, str(t))
    del vp.eve.cmd_log[:]
    s.turn(1, after_ms=500)
    t = d.texts()
    shot('shape')
    check('the encoder: SHAPE (envelopes, LFOs)', 'SHAPE' in t and 'Atk 1' in t and 'Atk 2' in t and 'Rate 1' in t and not any(x.endswith('.') for x in t), str(t))
    del vp.eve.cmd_log[:]
    s.turn(1, after_ms=500)
    t = d.texts()
    shot('more')
    check('MORE: the rest (the matrix has its own key)', 'MORE' in t and 'Tune 1' in t and 'Src 1' not in t, str(t))
    # the mod matrix (bottom key): knobs = destinations, knob 13 = source, 6 slots handed out
    t = key(3, 800)
    shot('mx')
    check('MATRIX key: the matrix, Amp Env, no slot used', 'MATRIX' in t and 'Amp Env' in t and '0 of 6 slots' in t and
          'Cutoff' in t and 'Pitch1' in t, str(t))
    s.knob(5, 10, after_ms=400)             # Amp Env -> Cutoff
    s.knob(13, 1, after_ms=400)             # source: Env 1
    s.knob(5, -10, after_ms=400)            # Env 1 -> Cutoff (another slot)
    del vp.eve.cmd_log[:]
    s.run_ms(1700)                          # (the header back on the source)
    t = d.texts()
    shot('mx_mapped')
    check('two sources on Cutoff: 2 of 6 slots, Env 1 shown', '2 of 6 slots' in t and 'Env 1' in t and
          not any(x.endswith('.') for x in t), str(t))
    vp.inputs.button(10, 0)                 # Shift + touch: Env 1's mapping off
    s.run_ms(50)
    s.touch(5, hold_ms=60, after_ms=300)
    vp.inputs.button(10, 1)
    del vp.eve.cmd_log[:]
    s.run_ms(1700)
    t = d.texts()
    check('Shift + touch takes it off: 1 of 6 slots', '1 of 6 slots' in t, str(t))
    for sh in (0, 1):                                # (review 2026-12-11) another destination up and back to 0, coarse
        vp.inputs.button(10, 0) if sh else None      # and fine (Shift)
        for dl in (1, 1, 1, 2, 1, 3, 1, -3, -1, -1, -2, -1, -1, -1, -1):
            s.knob(4, dl, after_ms=120)
        vp.inputs.button(10, 1) if sh else None
        s.run_ms(100)
    del vp.eve.cmd_log[:]
    s.run_ms(1700)
    t = d.texts()
    check('a destination turned up and back to 0: its slot free again (1 of 6)', '1 of 6 slots' in t, str(t))
    t = key(7, 800)
    check('Back: the pages again', 'MORE' in t and 'Synth 1 (VAP)' in t, str(t))
    t = key(7, 800)
    check('Back: the home again', 'Synth 1 (VAP)' in t and 'MORE' not in t, str(t))
    for dev, name, n_pages, last in ((40, 'Synth 3 (WTFM)', 3, 'MORE'), (-1, 'Synth 2 (ACD)', 2, 'MOD')):
        for _ in range(2):  # the Device knob page (a Shift tap may have left its bottom row, Program, active)
            del vp.eve.cmd_log[:]
            s.touch(2, hold_ms=60, after_ms=300)
            s.knob(2, dev, after_ms=500)
            if any(name.split(' (')[0] in x for x in d.texts()):
                break
            vp.inputs.button(10, 0)
            s.run_ms(60)
            vp.inputs.button(10, 1)
            s.run_ms(300)
        t = key(7, 800)
        check(f'home: {name}', name in t, str(t))
        t = key(3, 800)
        check(f'{name}: TONE first', 'TONE' in t and 'Cutoff' in t and not any(x.endswith('.') for x in t), str(t))
        shot(name.split()[2].strip('()').lower() + '_tone')
        for _ in range(n_pages - 1):
            del vp.eve.cmd_log[:]
            s.turn(1, after_ms=500)
        t = d.texts()
        shot(name.split()[2].strip('()').lower() + '_last')
        check(f'{name}: {n_pages} pages, {last} last', last in t and not any(x.endswith('.') for x in t), str(t))
        key(7, 800)
    # FAT, PERC, DIRT: Synth 1's model through Menu > Synths > Synth 1 > Model (stock: VAP .. its neighbours), track 9 on
    # Synth 1 again; every page, nothing cut
    import flows
    for _ in range(2):
        del vp.eve.cmd_log[:]
        s.touch(2, hold_ms=60, after_ms=300)
        s.knob(2, -1, after_ms=500)  # Synth 2 -> Synth 1
        if any('Synth 1' in x for x in d.texts()):
            break
        vp.inputs.button(10, 0)
        s.run_ms(60)
        vp.inputs.button(10, 1)
        s.run_ms(300)
    key(7, 800)
    for turn, model, names in ((-1, 'FAT', ['TONE', 'MOD']), (3, 'PERC', ['KICK', 'TOM', 'SNARE', 'HIHAT', 'CYMBAL', 'PERC FX']),
                               (1, 'DIRT', ['TONE', 'SHAPE', 'MORE'])):
        flows.open_menu(s)
        s.run_ms(300)
        flows.enter_item(s, 4)
        flows.enter_item(s, 0)
        flows.enter_item(s, 0)  # Model
        s.turn(turn, after_ms=500)
        s.tap(flows.BTN_ENTER, after_ms=1500)
        flows.close_menu(s)
        s.run_ms(500)
        s.touch(6, hold_ms=60, after_ms=300)  # a knob page, then Back: the home
        t = key(7, 800)
        check(f'home: Synth 1 ({model})', f'Synth 1 ({model})' in t, str(t))
        t = key(3, 800)
        for i, nm in enumerate(names):
            if i:
                del vp.eve.cmd_log[:]
                s.turn(1, after_ms=500)
                t = d.texts()
            shot(f'{model.lower()}_{i}')
            cut = [x for x in t if x.endswith('.')]
            check(f'{model} page {i + 1}: {nm}, nothing cut', nm in t and not cut, str(cut or t))
        key(7, 800)
    print(f'{sum(res)}/{len(res)} passed')
    sys.exit(0 if all(res) else 1)


if __name__ == '__main__':
    main()
