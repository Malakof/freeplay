#!/usr/bin/env python3
"""Scale per track (scale.c, pages.c; user 2026-12-01) on the virtual Play+ / Play, real firmware end to end.
Two MIDI tracks (9 and 10, Jack channels 1 and 2), a trig each on step 1 set to C#; notes are read at the Jack output.
  * no scale: both play C# (61)
  * track 9 gets its own scale (the Note page, Shift + SCALE, turned to Major): the Scale Filter goes on, track 9 plays D
    (forced up into C Major), track 10 (the project's scale, Chromatic) still C#
  * entry on track 9: turning its trig's Note up from D lands on E (C Major's next), the Note page shows TR SCL
  * mod_save: tsc[8] = Major + 1, tsc[9] = 0
  * the Chord page, a trig held (Chord Major): stock's chord-in-scale check (its out-of-scale mark) gets the held
    trig's track's scale: track 9's Major (D# major is out: the mark), track 10's the project's (no mark)
  * the Note page, a trig held just after selecting the other track: its own track's scale at once (track 9's D# in
    C Major: "D#>E4", the note > the note it plays; track 10's C#: "C#4"); bank-2 notes named as stock does (60 = C4)
  * the home on track 9: its trig's note "D#4" (stock's octaves for bank 2, not the sample tracks' 48 = C4)
usage: vdev_scale.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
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
JACK = 0x42e0 if K66 else 0x6002290c if PLAY else 0x600ab67c          # stock Jack output handler
NAMES = 0x9f704 if K66 else 0x600c4df0 if PLAY else 0x6007a828          # fw_scale_names
SC_CHK = 0x4aae8 if K66 else 0x600706f4 if PLAY else 0x6010d07c         # fw_sc_chk: a chord's notes all in the scale
MASKS = 0xac838 if K66 else 0x600d1f24 if PLAY else 0x6008890c          # fw_scale_masks
APP = 0x1fff44a8 if K66 else 0x2000aa68 if PLAY else 0x20018c18
PATMGR = 0x2e60 if PLAY else 0x4430
TSC = 52 + 4 * 8 * 14 + 40 + 16 + 16 + 16 + 64 + 128                   # offsetof(struct mod_save, tsc)
BTN_TOP, BTN_BOT, BTN_PLAY, BTN_SHIFT, BTN_BACK = 0, 3, 8, 10, 7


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
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    sym = {}
    mp = os.path.join(os.path.dirname(a.ppf), 'link.map')
    for ln in open(mp if os.path.exists(mp) else os.path.join(os.path.dirname(a.ppf), 'link_k66.map' if K66 else 'link_rt1062.map')):
        p = ln.split()
        if len(p) == 2 and p[0].startswith('0x'):
            sym[p[1]] = int(p[0], 16)
    notes = []

    def jack(vp):
        m = bytes(vp.mu.mem_read(vp.mu.reg_read(UC_ARM_REG_R1), 8))
        if m[0] == 4 and m[7]:
            notes.append((m[4], m[6]))
    vp.hook_addr(JACK, jack)
    hle.enable_audio(vp)

    def shift(on):
        vp.inputs.button(BTN_SHIFT, 0 if on else 1)
        s.run_ms(60)

    def held(row, col, knob, delta):               # the trig held, a knob turned
        vp.inputs.pad(row, col, 0)
        s.run_ms(100)
        s.knob(knob, delta, after_ms=300)
        vp.inputs.pad(row, col, 1)
        s.run_ms(300)

    def play():
        del notes[:]
        s.tap(BTN_PLAY, hold_ms=40, after_ms=700)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
        return {ch: n for ch, n in notes}

    def tsc(t):
        ms = vp.call_fn(sym['cfw_mod_save_data'] | 1)
        return vp.mu.mem_read(ms + TSC + t, 1)[0] if ms else -1

    names = []
    for i in range(39):
        p = vp.r32(NAMES + 4 * i)
        names.append(bytes(vp.mu.mem_read(p, 24)).split(b'\0')[0].decode('latin1'))
    major = next((i for i, n in enumerate(names) if n.lower().startswith('major')), -1)
    check('stock scale names read, Major found', major > 0, str(names[:6]))

    s.run_ms(300)
    shift(1)
    s.tap(2, after_ms=200)                           # bank 2
    shift(0)
    s.run_ms(200)
    for row in (0, 1):                               # tracks 9 / 10: a trig, Jack channel 1 / 2, C#
        s.pad(row, 19, hold_ms=40, after_ms=200)
        s.pad(row, 0, hold_ms=40, after_ms=200)
        held(row, 0, 2, -40)                         # Device: Jack Channel 1
        if row:
            held(row, 0, 2, 1)                       # ... 2
        held(row, 0, 1, 1)                           # Note +1 (C -> C#)
    n0 = play()
    check('no scale: both tracks play the same note', len(n0) == 2 and n0.get(0) == n0.get(1), str(n0))
    base = n0.get(0, 0)
    check('... a C# (scale-free note)', base % 12 == 1, str(base))

    s.pad(0, 19, hold_ms=40, after_ms=200)           # track 9 selected (the knob pages' track)
    s.touch(1)                                       # the Note page
    s.run_ms(500)
    shift(1)
    s.tap(BTN_BOT, after_ms=200)                     # SCALE picked
    s.turn(major + 1, after_ms=300)                  # Project (0) -> Major (its index + 1)
    s.shot(os.path.join(out, 'scale_pick.png'))
    shift(0)
    s.run_ms(400)
    s.shot(os.path.join(out, 'scale_track.png'))
    check('track 9 has its own scale: Major', tsc(8) == major + 1 and tsc(9) == 0, f'{tsc(8)} {tsc(9)}')
    proj = vp.r32(APP + PATMGR)
    ptype, proot = vp.r32(proj + 0x1e4), vp.r32(proj + 0x1e8)
    mask = struct.unpack('<H', bytes(vp.mu.mem_read(MASKS + 2 * ptype, 2)))[0]
    want10 = base                                   # the project's scale: up to its next note (stock's rule)
    while not (mask >> (((want10 - proot) & 0xff) % 12)) & 1:
        want10 += 1
    n1 = play()
    check('playback: track 9 forced into C Major (C# -> D)', n1.get(0) == base + 1, str(n1))
    check(f'playback: track 10 follows the project\'s scale ({names[ptype]}, root {proot})', n1.get(1) == want10,
          f'{n1} want {want10}')
    s.tap(BTN_BACK, after_ms=300)
    held(0, 0, 1, 2)                                 # Note up two (C# -> D#): snapped up to the scale's next (E)
    n2 = play()
    check('entry on track 9: Note up D# snaps up to E', n2.get(0) == base + 3, str(n2))

    chk = []                                         # stock's chord check: (scale type, root, note, chord)
    vp.hook_addr(SC_CHK, lambda *_: chk.append(tuple(vp.r32(vp.mu.reg_read(UC_ARM_REG_R0) + 4 * i) for i in (0, 1))
                                                    + (vp.mu.reg_read(UC_ARM_REG_R1), vp.mu.reg_read(UC_ARM_REG_R2))))

    def in_scale(ty, root, note, iv=(0, 4, 7)):      # Major's notes
        m = struct.unpack('<H', bytes(vp.mu.mem_read(MASKS + 2 * ty, 2)))[0]
        return all((m >> ((note + k - root) % 12)) & 1 for k in iv)
    s.touch(7)                                       # the Chord page
    s.run_ms(300)
    shown = {}
    for row, want in ((0, (major, proot)), (1, (ptype, proot))):
        vp.inputs.pad(row, 0, 0)                     # the trig held, Chord -> Major (3)
        s.run_ms(150)
        del chk[:]
        vp.eve.cmd_log.clear()
        s.knob(7, 3, after_ms=400)
        shown[row] = [t for t in d.texts() if t.startswith('Major')]
        vp.inputs.pad(row, 0, 1)
        s.run_ms(300)
        mine = [c for c in chk if c[3] == 3]          # the held trig's (Chord Major); its raw Note, as stock passes it
        check(f'Chord page, track {9 + row} trig held: the chord check gets its scale {names[want[0]]}',
              mine and {c[:2] for c in mine} == {want}, f'{chk[-4:]} want {want}')
        shown[row] = (shown[row][-1] if shown[row] else None, in_scale(*want, mine[-1][2]) if mine else None)
    (t9, in9), (t10, in10) = shown[0], shown[1]
    check('... the out-of-scale mark follows it (track 9 D# Major out of C Major, track 10 in Chromatic)',
          in9 is False and t9 and t10 and (t9 == t10) == (in9 == in10), f'{shown}')

    nn = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    name = lambda n: nn[n % 12] + str(n // 12 - 1)  # noqa: E731 bank 2 (stock's 0x600da6e8): 60 = C4
    s.touch(1)                                       # the Note page
    s.run_ms(300)
    for sel, row, want in ((1, 0, nn[(base + 2) % 12] + '>' + name(base + 3)), (0, 1, name(base))):
        s.pad(sel, 19, hold_ms=40, after_ms=60)      # the other track selected, its trig held at once
        vp.eve.cmd_log.clear()
        vp.inputs.pad(row, 0, 0)
        s.run_ms(400)
        got = [t for t in d.texts() if t[:1] in 'CDEFGAB' and t[1:2] in '#-0123456789>']
        s.shot(os.path.join(out, f'scale_note_held_{row}.png'))
        s.knob(1, 1, after_ms=300)                   # (an edit: the release keeps the trig)
        s.knob(1, -1, after_ms=300)
        vp.inputs.pad(row, 0, 1)
        s.run_ms(300)
        check(f'Note page, track {9 + row}\'s trig held after selecting track {9 + sel}: "{want}" from the first frame',
              got and all(t == want for t in got if t != 'C'), str(got))
    vp.eve.cmd_log.clear()
    s.pad(0, 19, hold_ms=40, after_ms=60)
    s.tap(BTN_BACK, after_ms=800)                    # the home, track 9
    t = d.texts()
    s.shot(os.path.join(out, 'scale_home.png'))
    check(f'home on bank 2: the trig\'s note in stock\'s octaves ({name(base + 2)})', name(base + 2) in t
          and name(base + 2 + 12) not in t, str(t[:16]))
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
