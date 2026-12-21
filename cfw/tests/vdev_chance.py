#!/usr/bin/env python3
"""Chance pairs (chance.c, pages.c, hooks.c; user 2026-12-01, redesigned 2026-12-05) on the virtual Play+ / Play, end to end.
A MIDI track (9, Jack channel 1) with a trig on each of its 16 steps; notes read at the Jack output.
  * the Chance page, Shift + NEXT (bottom key): its boxes show pair 2 (CHANCE 2 / ACTION 2)
  * pair 2's chance = Skip 1 | Play 1 with pair 1 empty: compacted into stock's Chance (27), pair 2 empty again
  * pair 2 = Play 1 | Skip 1 (11) next to it: each rolls on its own: the two alternate, so every loop plays
  * pair 2's action Rnd Note: the trig always plays (as stock), its note random only on the loops pair 2 passes
  * pairs 2 / 3 follow stock's copy / paste, undo / redo (pattern load: the 18th bit, param 21's row) and variations
usage: vdev_chance.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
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
JACK = 0x42e0 if K66 else 0x6002290c if PLAY else 0x600ab67c
SCR = 0x1fff8800 if K66 else 0x81fff000
STEP_CX2 = 0x25                                                   # layout.h: condition 2 in the step's own byte
BTN_TOP, BTN_BOT, BTN_CLICK, BTN_PLAY, BTN_SHIFT, BTN_BACK, BTN_COPY, BTN_PERFORM = 0, 3, 6, 8, 10, 7, 5, 9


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

    def jack(vp):
        m = bytes(vp.mu.mem_read(vp.mu.reg_read(UC_ARM_REG_R1), 8))
        if m[0] == 4 and m[7]:
            notes.append(m[6])
    vp.hook_addr(JACK, jack)
    hle.enable_audio(vp)

    def step(k):
        trk = vp.call_fn(sym['cfw_app_track'] | 1, APP, 8, 0)
        return vp.call_fn(vp.r32(vp.r32(trk)), trk, k) if trk else 0

    def cond2(k):
        st = step(k)
        return vp.mu.mem_read(st + STEP_CX2, 1)[0] if st else None

    def chance(k):
        st = step(k)
        if not st:
            return None
        vp.mu.mem_write(SCR, b'\0\0')
        vp.call_fn(vp.r32(vp.r32(st) + 0x18), st, 18, SCR)
        return struct.unpack('<h', bytes(vp.mu.mem_read(SCR, 2)))[0]

    def play(ms=4300):
        del notes[:]
        s.tap(BTN_PLAY, hold_ms=40, after_ms=ms)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
        return len(notes)

    s.run_ms(300)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(2, after_ms=200)                           # bank 2
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(200)
    s.pad(0, 19, hold_ms=40, after_ms=200)           # track 9
    for k in range(16):                              # a trig, its Device Jack Channel 1
        s.pad(0, k, hold_ms=30, after_ms=60)
        vp.inputs.pad(0, k, 0)
        s.run_ms(60)
        s.knob(2, -40, after_ms=120)
        vp.inputs.pad(0, k, 1)
        s.run_ms(60)
    n0 = play()
    check('16 trigs, no condition: they play', n0 >= 16, str(n0))

    SCRP = SCR + 0x40

    def pairs(k):                                    # cfw_cx_get: (c2, c3, lock-only, a2, a3)
        st = step(k)
        vp.mu.mem_write(SCRP, bytes(8))
        vp.call_fn(sym['cfw_cx_get'] | 1, st, SCRP)
        return tuple(vp.mu.mem_read(SCRP + 1, 5))

    def put(k, c2, c3, a2=0, a3=0, tl=0):
        vp.mu.mem_write(SCRP, bytes([0, c2, c3, tl, a2, a3, 0, 0]))
        vp.call_fn(sym['cfw_cx_put'] | 1, step(k), SCRP)
    def next_pair():                                 # Shift + bottom key (NEXT)
        vp.inputs.button(BTN_SHIFT, 0)
        s.run_ms(100)
        vp.inputs.button(BTN_SHIFT, 2)
        s.run_ms(60)
        s.tap(BTN_BOT, after_ms=300)                 # (user, 2026-12-07: Shift + the side keys = PREV / NEXT)
        vp.inputs.button(BTN_SHIFT, 1)
        s.run_ms(400)
    s.touch(4)                                       # the Chance page, Shift + NEXT: pair 2
    s.run_ms(500)
    next_pair()
    s.shot(os.path.join(out, 'chance_pair2.png'))
    t = ' '.join(d.texts())
    check('Shift + NEXT: the boxes show pair 2', 'CHANCE 2' in t and 'ACTION 2' in t, t[:160])
    s.knob(4, 27, after_ms=500)                      # pair 2's chance: Skip 1 | Play 1 -> compacted into pair 1
    t = ' '.join(d.texts())
    check('pair 1 empty: pair 2\'s chance moves into stock\'s Chance (27), pair 2 empty, the boxes with it (pair 1)',
          all(chance(k) == 27 for k in range(16)) and pairs(0)[0] == 0 and 'CHANCE 1' in t,
          f'{[chance(k) for k in range(3)]} {pairs(0)} {t[:120]}')
    next_pair()
    s.knob(4, 11, after_ms=500)                      # pair 2: Play 1 | Skip 1 (pair 1 stays)
    check('pair 2 = Play 1 | Skip 1 in each trig\'s step, stock\'s Chance still 27',
          all(pairs(k)[0] == 11 for k in range(16)) and chance(0) == 27, f'{[pairs(k) for k in range(2)]} {chance(0)}')
    n1 = play()
    check('each on its own: Skip 1 | Play 1 or Play 1 | Skip 1 -> every loop plays', n1 >= n0 - 2, f'{n1} (all: {n0})')
    s.tap(BTN_BOT, after_ms=300)                     # the ACTION row
    s.knob(4, 1, after_ms=500)                       # pair 2's action: index 1 (bank 2: Rnd Note)
    t = ' '.join(d.texts())
    check('pair 2\'s action Rnd Note on each trig, its box says so', all(pairs(k)[3] == 1 for k in range(16)) and
          'Rnd Note' in t, f'{pairs(0)} {t[:120]}')
    del notes[:]
    s.tap(BTN_PLAY, hold_ms=40, after_ms=4300)       # two loops: pair 2 (Play 1 | Skip 1) passes on the first only
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    first, second = notes[:16], notes[16:32]
    check('a Rnd action: the trig always plays (as stock)', len(notes) >= n0 - 2, str(len(notes)))
    check('its note random only on the loop pair 2 passes (the first), plain on the second',
          len(set(first)) > 1 and len(set(second)) == 1, f'{first[:8]} | {second[:8]}')
    s.tap(BTN_TOP, after_ms=200)
    s.tap(BTN_BACK, after_ms=300)

    # conditions 2 / 3 live in the step: stock's copy / paste (clipboard: hooks.c), undo and redo carry them
    def cond23(k):
        p = pairs(k)
        return (p[0], p[1])

    def key(b, shift=False):
        if shift:
            vp.inputs.button(BTN_SHIFT, 0)
            s.run_ms(60)
        s.tap(b, after_ms=300)
        if shift:
            vp.inputs.button(BTN_SHIFT, 1)
            s.run_ms(100)

    def on_pad(k, act):                              # act with step k's pad held
        vp.inputs.pad(0, k, 0)
        s.run_ms(150)
        act()
        vp.inputs.pad(0, k, 1)
        s.run_ms(300)
    put(1, 0, 0)                                     # steps 2 and 9 clean (pair 2 above went on every trig)
    put(8, 0, 0)
    put(0, 27, 5)                                    # step 1: pair 2 Skip 1 | Play 1, pair 3 50% (X 242: the byte's bit 7)
    st0 = step(0)
    vp.call_fn(vp.r32(vp.r32(st0) + 0x10), st0, 6, 72)    # and its Note 72 (stock's own: undo must revert it too)

    def note(k):
        st = step(k)
        vp.mu.mem_write(SCR, b'\0\0')
        ok = vp.call_fn(vp.r32(vp.r32(st) + 0x18), st, 6, SCR) & 0xff
        return struct.unpack('<h', bytes(vp.mu.mem_read(SCR, 2)))[0] if ok else None
    note8 = note(8)
    on_pad(0, lambda: key(BTN_COPY))
    on_pad(8, lambda: key(BTN_COPY, True))           # Paste onto step 9
    check('copy / paste: step 9 gets step 1\'s conditions 2 and 3', cond23(8) == (27, 5),
          f'{cond23(8)} (step 1 {cond23(0)})')
    presses = 0
    while presses < 4 and note(8) != note8:          # Undo (Shift + Back; the first ones leave the knob screen: one on the
                                                     # old vdev, two on the cycle model), stopping once it took
        key(BTN_BACK, True)
        presses += 1
    check('undo: step 9 without them again (and its own Note back)', cond23(8) + (note(8),) == (0, 0, note8),
          str(cond23(8) + (note(8), note8, presses)))
    key(BTN_PERFORM, True)                           # Redo
    check('redo: step 9 with them again', cond23(8) == (27, 5), str(cond23(8)))
    on_pad(1, lambda: key(BTN_COPY))                 # step 2 (none) over step 9
    on_pad(8, lambda: key(BTN_COPY, True))
    check('pasting a trig without conditions clears them', cond23(8) == (0, 0), str(cond23(8)))
    # variations: each keeps its own steps' conditions (stock swaps the raw steps; .track files keep the byte and mask).
    # Step 3 (its pad never touched: holding a trig's pad for Copy and letting go deletes it, stock's tap)
    put(2, 27, 5)
    s.pad(0, 18, hold_ms=40, after_ms=300)           # track 9's variation row
    s.pad(0, 1, hold_ms=40, after_ms=500)            # variation 2 (stopped: at once)
    v2 = cond23(2)
    s.pad(0, 0, hold_ms=40, after_ms=500)            # variation 1
    s.pad(0, 18, hold_ms=40, after_ms=300)           # the steps again
    check('variations: variation 2 its own (none), variation 1 its conditions back', v2 == (0, 0) and
          cond23(2) == (27, 5), f'{v2} -> {cond23(2)}')
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
