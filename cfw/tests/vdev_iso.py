#!/usr/bin/env python3
"""The isometric keyboard (iso.c; user 2026-12-01) on the virtual Play+ / Play, end to end.
A sample track (track 1), then track 9 selected; short View presses: stock's small keyboard, then the isometric one; the notes read where they enter
stock's keyboard (it plays them on the track: live play, Live Rec):
  * stock's small keyboard hidden when the isometric one comes up (the side columns are mute / solo / variation /
    select again: hardware 2026-12-04)
  * always In Key: the default (Chromatic) scale: the bottom-left pad = 36 (C), right +1, a row up +3 (3 scale steps);
    the toast names the bottom-left pad as a trig holds notes (60 = C4: "from C2"), on a sample track too
  * the encoder moves the whole range a scale step
  * the track's own scale C Major: the next pad right = the next note of the scale, a row up a fourth
  * a third short press: the plain grid; a long press: stock's piano roll (also with the small keyboard up)
  * with junk in RAM at power-on (VPLAY_JUNK, as the hardware): the first View press counts
usage: vdev_iso.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, boot_snapshot  # noqa: E402

PROF = os.environ.get('VPLAY_PROFILE', 'playplus-1.3.0')
PLAY = 'play-1.6.0' in PROF
K66 = PROF.endswith('k66')
APP = 0x1fff44a8 if K66 else 0x2000aa68 if PLAY else 0x20018c18
KB_NOTE = 0x23334 if K66 else 0x60049018 if PLAY else 0x600d2394   # stock keyboard (kb, note, vel, on): live play
NAMES = 0x9f704 if K66 else 0x600c4df0 if PLAY else 0x6007a828
CTRL_MODE = 0x38 + 0x24b4
TSC = 52 + 4 * 8 * 14 + 40 + 16 + 16 + 16 + 64 + 128
BTN_TOP, BTN_VIEW, BTN_SHIFT = 0, 11, 10


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    os.makedirs(work, exist_ok=True)
    tag = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:10]
    junk = os.environ.setdefault('VPLAY_JUNK', '7')  # junk RAM at power-on, as the hardware's: stock left the step grid's
    # skip-the-View-release flag unset and junk there ate the first View press (hooks.c SM_VIEW_SKIP, 2026-12-13)
    snap = os.path.join(work, f'{os.path.basename(a.ppf)}.{tag}.j{junk}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(a.ppf, snap)
    out = a.out or os.path.join(work, 'shots')
    os.makedirs(out, exist_ok=True)
    results = []

    def check(name, ok, detail=''):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    import hle
    from unicorn.arm_const import UC_ARM_REG_R1
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    sym = {}
    mp = os.path.join(os.path.dirname(a.ppf), 'link.map')
    for ln in open(mp if os.path.exists(mp) else os.path.join(os.path.dirname(a.ppf), 'link_k66.map' if K66 else 'link_rt1062.map')):
        p = ln.split()
        if len(p) == 2 and p[0].startswith('0x'):
            sym[p[1]] = int(p[0], 16)
    notes = []

    from unicorn.arm_const import UC_ARM_REG_R3

    def kb(vp):                                     # the notes the keyboard plays (stock routes them to the track)
        notes.append((4 if vp.mu.reg_read(UC_ARM_REG_R3) else 5, vp.mu.reg_read(UC_ARM_REG_R1)))
    vp.hook_addr(KB_NOTE, kb)
    hle.enable_audio(vp)

    def shift(on):
        vp.inputs.button(BTN_SHIFT, 0 if on else 1)
        s.run_ms(60)

    def play(row, col):
        del notes[:]
        vp.inputs.pad(row, col, 0)
        s.run_ms(150)
        vp.inputs.pad(row, col, 1)
        s.run_ms(150)
        on = [n for t, n in notes if t == 4]
        return on[0] if on else None

    def in_notes():
        c = APP + 0x38
        return vp.r32(APP + CTRL_MODE) == vp.r32(c + 0x24d0)

    s.run_ms(300)
    s.pad(0, 19, hold_ms=40, after_ms=200)           # a sample track first (track 1): two short View presses
    s.tap(BTN_VIEW, after_ms=400)
    s.tap(BTN_VIEW, after_ms=400)
    t = ' '.join(d.texts())
    n0 = play(7, 0)
    check('sample track: the bottom-left pad = 36, the toast names it as a trig would (60 = C4): "from C2"',
          n0 == 36 and 'Isometric keyboard from C2' in t, f'{n0} {t[-80:]}')
    s.tap(BTN_VIEW, after_ms=400)                    # (the third: plain again)
    shift(True)
    s.tap(2, after_ms=200)                           # bank 2
    shift(False)
    s.run_ms(200)
    s.pad(0, 19, hold_ms=40, after_ms=200)           # track 9
    s.pad(0, 0, hold_ms=40, after_ms=200)
    vp.inputs.pad(0, 0, 0)                           # its Device: Jack Channel 1
    s.run_ms(80)
    s.knob(2, -40, after_ms=200)
    vp.inputs.pad(0, 0, 1)
    s.run_ms(200)
    s.pad(0, 19, hold_ms=40, after_ms=200)           # selected again (tapping steps clears it)
    sm = vp.r32(APP + 0x38 + 0x24cc)                 # the step mode: +0x18 its small keyboard shown

    def small_kb():
        return vp.mu.mem_read(sm + 0x18, 1)[0]
    s.tap(BTN_VIEW, after_ms=400)                    # a short press: stock's small keyboard
    check('a short View press: stock\'s small keyboard on the right columns', small_kb() == 1 and not in_notes(),
          f'{small_kb()} {in_notes()}')
    s.tap(BTN_VIEW, after_ms=400)                    # again: the isometric keyboard
    t = ' '.join(d.texts())
    s.shot(os.path.join(out, 'iso_on.png'))
    check('the isometric keyboard: stock\'s small keyboard hidden (the side columns stock\'s again)', small_kb() == 0,
          str(small_kb()))
    n0, n1, n8 = play(7, 0), play(7, 1), play(6, 0)
    check('Chromatic, In Key: bottom-left pad = 36, right +1, a row up +3; the toast "from C2"',
          (n0, n1, n8) == (36, 37, 39) and 'Isometric keyboard from C2' in t, f'{(n0, n1, n8)} {t[-80:]}')
    s.tap(7, after_ms=400)                           # Back: the Device page (opened above) closed, the home
    s.turn(1, after_ms=300)
    check('the encoder: a semitone up', play(7, 0) == 37, str(play(7, 0)))
    s.turn(-1, after_ms=300)
    names = [bytes(vp.mu.mem_read(vp.r32(NAMES + 4 * i), 24)).split(b'\0')[0].decode('latin1') for i in range(39)]
    major = next((i for i, n in enumerate(names) if n.lower().startswith('major')), 2)
    ms = vp.call_fn(sym['cfw_mod_save_data'] | 1)
    vp.mu.mem_write(ms + TSC + 8, bytes([major + 1]))  # track 9's own scale: C Major
    s.run_ms(200)
    k0, k1, k2, k8 = play(7, 0), play(7, 1), play(7, 2), play(6, 0)
    check('C Major: C D E along the bottom row, a row up F (a fourth)', (k0, k1, k2, k8) == (36, 38, 40, 41),
          str((k0, k1, k2, k8)))
    # a knob's page open: the encoder is the page's (GitHub issue 2: no patch could be picked while playing), on the home
    # it moves the keyboard again
    s.touch(2, after_ms=400)
    v0, n0 = d.param(8, 0, 9), play(7, 0)            # (its trig, step 1)
    s.turn(1, after_ms=300)
    v1, n1 = d.param(8, 0, 9), play(7, 0)
    check("the Device page open: the encoder changes the device, not the keyboard's range",
          v1 == v0 + 1 and (n0, n1) == (36, 36), f'device {v0} -> {v1}, {n0} -> {n1}')
    if not PLAY and not K66:                         # the Play+: on to Synth 1, its PATCH row
        s.turn(40, after_ms=300)
        s.turn(-2, after_ms=600)
        dev = d.param(8, 0, 9)
        s.tap(3, after_ms=600)
        p0 = d.param(8, 0, 15) or 0
        s.turn(3, after_ms=600)
        p1, n1 = d.param(8, 0, 15), play(7, 0)
        check('... its PATCH row: the encoder steps through the patches, the keyboard stays',
              dev == 32 and p1 == p0 + 3 and n1 == 36, f'device {dev}, patch {p0} -> {p1}, {n1}')
    s.tap(7, after_ms=400)                           # Back: the home
    s.turn(1, after_ms=300)
    check('Back on the home: the encoder moves the keyboard (D)', play(7, 0) == 38, str(play(7, 0)))
    s.turn(-1, after_ms=300)
    s.tap(BTN_VIEW, after_ms=400)                    # again: plain
    check('a third short press: the plain grid (no small keyboard, the pad plays no isometric note)',
          small_kb() == 0 and play(7, 0) != 36, f'{small_kb()} {play(7, 0)}')
    s.pad(0, 19, hold_ms=40, after_ms=200)           # (tapping a step cleared the selection: stock needs one)
    vp.inputs.button(BTN_VIEW, 0)                    # a long press: the piano roll, as stock
    s.run_ms(400)
    vp.inputs.button(BTN_VIEW, 2)
    s.run_ms(100)
    vp.inputs.button(BTN_VIEW, 1)
    s.run_ms(400)
    check('a long View press: the piano roll (stock)', in_notes())
    s.tap(BTN_VIEW, after_ms=400)                    # (stock: a press leaves it)
    s.tap(BTN_VIEW, after_ms=400)                    # the small keyboard on (the track is still selected), then a long press
    vp.inputs.button(BTN_VIEW, 0)
    s.run_ms(400)
    vp.inputs.button(BTN_VIEW, 2)
    s.run_ms(100)
    vp.inputs.button(BTN_VIEW, 1)
    s.run_ms(400)
    check('with the small keyboard up, a long View press still opens the piano roll', in_notes())
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
