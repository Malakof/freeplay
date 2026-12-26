#!/usr/bin/env python3
"""Scale fills (fill.c, pages.c; user 2026-12-01) on the virtual Play+ / Play, real firmware end to end.
Track 9 (bank 2) gets its own scale, C Major (mod_save tsc, Scale Filter on); the Fill screen's TYPE is turned past
Random+ and each scale fill applied with the second Fill press; the trigs are read back through stock's step objects.
  * Scale Run (Up): every step on, C D E F G A B C ...
  * Harmonize (Triads): the trigs keep their notes, chords Major Minor Minor Major Major Minor Dim Major; on trigs
    tapped in on another track with the default (Chromatic) scale: the knob pages' track, the root's Major
  * Bassline (pattern 1): C an octave down on steps 1 5 9 13, the rest off
  * Melodic Walk (100 %): every step on, every note in C Major, at most 2 scale steps apart
  * past the last one TYPE stays on Melodic Walk; back down past Scale Run = stock's Random+ (stock fills again)
usage: vdev_fill.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import os
import struct
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, boot_snapshot  # noqa: E402

PROF = os.environ.get('VPLAY_PROFILE', 'playplus-1.3.0')
PLAY = 'play-1.6.0' in PROF
K66 = PROF.endswith('k66')
APP = 0x1fff44a8 if K66 else 0x2000aa68 if PLAY else 0x20018c18
PATMGR = 0x2e60 if PLAY else 0x4430
NAMES = 0x9f704 if K66 else 0x600c4df0 if PLAY else 0x6007a828
SCR = 0x1fff8800 if K66 else 0x81fff000
TSC = 52 + 4 * 8 * 14 + 40 + 16 + 16 + 16 + 64 + 128
BTN_TOP, BTN_BOT, BTN_FILL, BTN_SHIFT = 0, 3, 1, 10
MAJOR = [0, 2, 4, 5, 7, 9, 11]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    os.makedirs(work, exist_ok=True)
    tag = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:10]
    snap = os.path.join(work, f'{os.path.basename(a.ppf)}.{tag}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(a.ppf, snap)
    out = a.out or os.path.join(work, 'shots')
    os.makedirs(out, exist_ok=True)
    results = []

    def check(name, ok, detail=''):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    import hle
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    sym = {}
    mp = os.path.join(os.path.dirname(a.ppf), 'link.map')
    for ln in open(mp if os.path.exists(mp) else os.path.join(os.path.dirname(a.ppf), 'link_k66.map' if K66 else 'link_rt1062.map')):
        p = ln.split()
        if len(p) == 2 and p[0].startswith('0x'):
            sym[p[1]] = int(p[0], 16)
    hle.enable_audio(vp)

    def step(t, k):
        trk = vp.call_fn(sym['cfw_app_track'] | 1, APP, t, 0)
        return vp.call_fn(vp.r32(vp.r32(trk)), trk, k) if trk else 0

    def trig(k, t=8):                               # (on, note, chord)
        st = step(t, k)
        if not st:
            return None
        on = vp.call_fn(vp.r32(vp.r32(st) + 0x0c), st) & 0xff
        o = []
        for i in (6, 10):
            vp.mu.mem_write(SCR, b'\0\0')
            vp.call_fn(vp.r32(vp.r32(st) + 0x18), st, i, SCR)
            o.append(struct.unpack('<h', bytes(vp.mu.mem_read(SCR, 2)))[0])
        return (on, o[0], o[1])

    def trigs(n=16):
        return [trig(k) for k in range(n)]

    def turn(n):
        s.turn(n, after_ms=300)

    def apply(name):
        s.tap(BTN_FILL, hold_ms=60, after_ms=600)
        s.shot(os.path.join(out, f'fill_{name}.png'))

    names = [bytes(vp.mu.mem_read(vp.r32(NAMES + 4 * i), 24)).split(b'\0')[0].decode('latin1') for i in range(39)]
    major = next((i for i, n in enumerate(names) if n.lower().startswith('major')), -1)
    s.run_ms(300)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(2, after_ms=200)                           # bank 2
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(200)
    s.pad(0, 19, hold_ms=40, after_ms=300)           # track 9 selected
    ms = vp.call_fn(sym['cfw_mod_save_data'] | 1)
    vp.mu.mem_write(ms + TSC + 8, bytes([major + 1]))           # its own scale: Major (root C)
    proj = vp.r32(APP + PATMGR)
    vp.mu.mem_write(proj + 0x1f8, b'\x01')                       # Scale Filter on

    before = trigs()
    s.tap(BTN_FILL, hold_ms=60, after_ms=600)       # the Fill screen
    turn(20)                                         # stock's types up to Random+ (it stops there)
    turn(1)                                          # Scale Run
    s.shot(os.path.join(out, 'fill_type.png'))
    check('Opening Fill and selecting a type leaves the row alone', trigs() == before)
    apply('run')
    r = trigs()
    want = [60 + MAJOR[i % 8 % 7] + (12 if i % 8 == 7 else 0) for i in range(16)]
    check('Scale Run Up: every step on', r and all(x and x[0] for x in r), str(r[:4]))
    check('Scale Run Up: C D E F G A B C ...', [x[1] for x in r if x] == want, f'{[x[1] for x in r if x]} want {want}')

    s.tap(BTN_FILL, hold_ms=60, after_ms=600)       # (the screen again, if the press closed it)
    turn(1)                                          # Harmonize
    s.shot(os.path.join(out, 'fill_harmonize.png'))
    apply('harm')
    r = trigs(8)
    check('Harmonize Triads: I ii iii IV V vi vii° I = Major Minor Minor Major Major Minor Dim Major',
          [x[2] for x in r if x] == [3, 4, 4, 3, 3, 4, 5, 3], str([x[2] for x in r if x]))
    check('Harmonize: the notes stay', [x[1] for x in r if x] == want[:8], str([x[1] for x in r if x]))

    s.tap(BTN_FILL, hold_ms=60, after_ms=600)
    turn(1)                                          # Bassline
    s.shot(os.path.join(out, 'fill_bassline.png'))
    apply('bass')
    r = trigs()
    check('Bassline 1: C an octave down on steps 1 5 9 13, the rest off',
          [k for k, x in enumerate(r) if x and x[0]] == [0, 4, 8, 12] and all(r[k][1] == 48 for k in (0, 4, 8, 12)),
          str([(k, x[1]) for k, x in enumerate(r) if x and x[0]]))

    s.tap(BTN_FILL, hold_ms=60, after_ms=600)
    turn(1)                                          # Melodic Walk
    s.tap(BTN_BOT, after_ms=200)                     # its DENSITY row
    turn(20)                                         # 100 %
    s.tap(BTN_TOP, after_ms=200)
    s.shot(os.path.join(out, 'fill_walk_set.png'))
    apply('walk')
    r = trigs()
    notes = [x[1] for x in r if x and x[0]]
    deg = [n for n in range(24, 108) if (n % 12) in MAJOR]
    check('Melodic Walk 100 %: every step on', len(notes) == 16, str(notes))
    check('Melodic Walk: every note in C Major', all(n % 12 in MAJOR for n in notes), str(notes))
    check('Melodic Walk: at most 2 scale steps apart',
          all(abs(deg.index(b) - deg.index(c)) <= 2 for b, c in zip(notes, notes[1:]) if b in deg and c in deg), str(notes))

    s.tap(BTN_FILL, hold_ms=60, after_ms=600)
    turn(3)                                          # past the last: stays
    turn(-5)                                         # down past Scale Run: stock's Random+
    s.shot(os.path.join(out, 'fill_back.png'))
    v = sym.get('cfw_pages_fillx')
    if v:
        e = vp.call_fn(v | 1, SCR)
        check('turned back below Scale Run: stock\'s type again', e == 0, str(e))

    # (hardware 2026-12-04) trigs tapped in (stock clears the selection) on track 10, the default (Chromatic) scale:
    # Harmonize works on the knob pages' track, and a scale with no triad takes the root's Major (C: Major)
    s.tap(7, after_ms=300)                           # Back: the Fill screen closed
    written = trigs()
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(65)
    s.tap(BTN_FILL, hold_ms=60, after_ms=350)
    cleared = trigs()
    check('Shift + Fill clears the selected track',
          all(x and x[0] for x in written) and all(x and not x[0] for x in cleared), str(cleared))
    s.tap(7, hold_ms=60, after_ms=400)               # Shift + Back undoes the deletion
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(160)
    check('Undo restores the written notes', trigs() == written)
    # The delete and Undo sequence leaves no track selected.
    rows = vp.r32(d.sel + 12)
    print('Selection after Undo', hex(rows))
    check('No track selected after Delete and Undo', rows == 0, hex(rows))
    s.pad(1, 19, hold_ms=40, after_ms=300)
    check('Only track 10 selected before tapping its notes', vp.r32(d.sel + 12) == 1 << 9)
    for k in (0, 2, 4):
        s.pad(1, k, hold_ms=40, after_ms=300)
    pt = vp.call_fn(sym['cfw_pages_track'] | 1) if 'cfw_pages_track' in sym else -1
    s.tap(BTN_FILL, hold_ms=60, after_ms=600)
    turn(2)                                          # Random+ -> Scale Run -> Harmonize
    apply('harm_tapped')
    r = [trig(k, 9) for k in (0, 2, 4)]
    check('Harmonize on tapped trigs, Chromatic: a chord on each (the root\'s Major: C Major)',
          all(x and x[0] for x in r) and [x[2] for x in r] == [3, 3, 3], f'{r} knob pages\' track {pt}')
    # (review 2026-12-11) a scale fill kept past the Fill screen: the other two-row pages keep their top picture
    def top_row():                                   # Track Length (knob 10): its step-row picture, top row
        s.touch(10)
        s.run_ms(400)
        return vp.eve.renderer.img[30:130].copy()
    s.tap(7, after_ms=300)                           # Back: Fill closed, Harmonize kept
    s.pad(1, 19, hold_ms=40, after_ms=300)           # track 10 off
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(2, after_ms=200)                           # bank 1
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(200)
    s.pad(0, 19, hold_ms=40, after_ms=300)           # track 1 alone: Track Length "16"
    kept = top_row()
    s.tap(7, after_ms=300)
    s.tap(BTN_FILL, hold_ms=60, after_ms=600)
    turn(-5)                                         # stock's Random+: no scale fill
    s.tap(7, after_ms=300)
    stock = top_row()
    s.shot(os.path.join(out, 'fill_after_length.png'))
    check('a scale fill kept: Track Length still draws its picture', (kept == stock).all(),
          f'{int((kept != stock).any(axis=2).sum())} pixels differ')
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
