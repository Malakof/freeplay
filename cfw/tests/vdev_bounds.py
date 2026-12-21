#!/usr/bin/env python3
"""Boundaries (docs/DEBUG_PLAN.md step 3) on the virtual Play+ / Play RT / K66: the 64-step track and its four pages,
the last pattern, FreePlay's step lookups past page 1.
  * Track Length (knob 10) on track 1: up to 64 and no further
  * Shift + a side pad (columns 16..19) picks the track's page; page 4 shows steps 49..64
  * a trig tapped on page 4, column 16: step 64 (the last) on; its pad lit in the track's colour
  * an empty page-4 pad held, a knob turned, the encoder clicked (chance.c pad_step): that page's step becomes a lock
    trig, not page 1's
  * the Chance page, pair 2 on a held page-4 trig: that trig's own condition
  * pattern 128 (the last: pattern mode row 8, column 16): a trig there; pattern 1 and back: kept
  * bank 2, track 9, 64 steps on Jack channel 1, trigs on steps 1, 32, 64: each plays once per 64-step loop
usage: vdev_bounds.py <patched.ppf>   (exit status 0 = all pass)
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
BTN_TOP, BTN_BOT, BTN_PATTERN, BTN_PLAY, BTN_SHIFT, BTN_BACK = 0, 3, 2, 8, 10, 7
CTRL_PAGE = APP + 0x38 + 0x2410                             # layout.h APP_CTRL + CTRL_TRACK_PAGE: u32[16] each track's page


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    a = ap.parse_args()
    work = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    os.makedirs(work, exist_ok=True)
    tag = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:10]
    snap = os.path.join(work, f'{os.path.basename(a.ppf)}.{tag}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(a.ppf, snap)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    import hle
    import viewer
    from unicorn.arm_const import UC_ARM_REG_R1
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    sym = {}
    mp = os.path.join(os.path.dirname(a.ppf), 'link.map')
    for ln in open(mp if os.path.exists(mp) else os.path.join(os.path.dirname(a.ppf), 'link_k66.map' if K66 else 'link_rt1062.map')):
        p = ln.split()
        if len(p) == 2 and p[0].startswith('0x'):
            sym[p[1]] = int(p[0], 16)
    u32 = vp.r32

    def trk(t):
        return vp.call_fn(sym['cfw_app_track'] | 1, APP, t, 0)

    def length(t):
        tr = trk(t)
        return vp.call_fn(u32(u32(tr) + 4), tr) if tr else 0

    def step(t, k):
        tr = trk(t)
        return vp.call_fn(u32(u32(tr)), tr, k) if tr else 0

    def on(st):
        return bool(st) and bool(vp.call_fn(u32(u32(st) + 0x0c), st) & 0xff)

    def cx(st):
        vp.mu.mem_write(SCR, bytes(8))
        vp.call_fn(sym['cfw_cx_get'] | 1, st, SCR)
        return tuple(vp.mu.mem_read(SCR + 1, 5))

    def chance(st):                                  # stock's own Chance (param 18)
        vp.mu.mem_write(SCR, b'\0\0')
        vp.call_fn(u32(u32(st) + 0x18), st, 18, SCR)
        return struct.unpack('<h', bytes(vp.mu.mem_read(SCR, 2)))[0]

    def shift(fn):
        vp.inputs.button(BTN_SHIFT, 0)
        s.run_ms(100)
        vp.inputs.button(BTN_SHIFT, 2)
        s.run_ms(60)
        fn()
        vp.inputs.button(BTN_SHIFT, 1)
        s.run_ms(300)

    hle.enable_audio(vp)
    s.run_ms(300)
    # ---- 64 steps ----
    s.pad(0, 19, hold_ms=40, after_ms=300)          # track 1
    s.touch(10)
    s.run_ms(500)
    l0 = length(0)
    s.knob(10, 80, after_ms=600)
    l1 = length(0)
    s.knob(10, 10, after_ms=400)
    check('Track Length: up to 64, no further', l1 == 64 and length(0) == 64, f'{l0} -> {l1} -> {length(0)}')
    s.tap(BTN_BACK, after_ms=300)
    # ---- the pages: Shift + side pad (cols 16..19) ----
    shift(lambda: s.pad(0, 19, hold_ms=60, after_ms=300))
    pg = u32(CTRL_PAGE)
    check('Shift + side pad 4 on row 1: track 1 shows page 4', pg == 3, str(pg))
    s.pad(0, 15, hold_ms=40, after_ms=300)          # page 4, column 16: step 64
    leds = viewer.leds(vp)
    side = leds[19]
    check('a trig on page 4, column 16: step 64 on, steps 16 / 48 not', on(step(0, 63)) and not on(step(0, 15))
          and not on(step(0, 47)), f'{on(step(0, 63))} {on(step(0, 15))} {on(step(0, 47))}')
    check('its pad lit, the track\'s colour (the select pad\'s hue)', any(leds[15]) and any(side) and
          leds[15] != [85, 119, 85], f'{leds[15]} side {side}')
    vp.inputs.pad(0, 9, 0)                           # an empty page-4 pad held, a knob turned, a click: a lock trig
    s.run_ms(200)
    s.knob(1, 3, after_ms=400)
    s.tap(6, hold_ms=40, after_ms=200)
    vp.inputs.pad(0, 9, 1)
    s.run_ms(400)
    check('hold + knob + click on page 4: step 58 a lock trig, step 10 untouched', cx(step(0, 57))[2] == 1 and
          not on(step(0, 9)) and cx(step(0, 9)) == (0, 0, 0, 0, 0), f'{cx(step(0, 57))} {on(step(0, 9))} {cx(step(0, 9))}')
    # ---- the Chance page on a held page-4 trig ----
    s.touch(4)
    s.run_ms(400)
    shift(lambda: s.tap(BTN_BOT, after_ms=300))     # Shift + NEXT: pair 2
    vp.inputs.pad(0, 15, 0)
    s.run_ms(200)
    s.knob(4, 11, after_ms=400)
    vp.inputs.pad(0, 15, 1)
    s.run_ms(400)
    check('Chance pair 2 on the held page-4 trig (pair 1 empty: moved into stock\'s Chance): step 64 gets it, step 16 not',
          chance(step(0, 63)) == 11 and chance(step(0, 15)) == 0, f'{chance(step(0, 63))} {chance(step(0, 15))}')
    s.tap(BTN_BACK, after_ms=300)
    # ---- pattern 128 ----
    s.tap(BTN_PATTERN, after_ms=400)
    s.pad(7, 15, hold_ms=60, after_ms=800)          # the last pattern
    s.tap(BTN_PATTERN, after_ms=400)
    s.pad(0, 3, hold_ms=40, after_ms=300)
    st128 = on(step(0, 3))
    s.tap(BTN_PATTERN, after_ms=400)
    s.pad(0, 0, hold_ms=60, after_ms=800)
    s.tap(BTN_PATTERN, after_ms=400)
    p1 = on(step(0, 63)) and not on(step(0, 3))
    s.tap(BTN_PATTERN, after_ms=400)
    s.pad(7, 15, hold_ms=60, after_ms=800)
    s.tap(BTN_PATTERN, after_ms=400)
    check('pattern 128: its trig kept after pattern 1 and back (pattern 1 its own)', st128 and p1 and on(step(0, 3)),
          f'{st128} {p1} {on(step(0, 3))}')
    s.tap(BTN_PATTERN, after_ms=400)
    s.pad(0, 0, hold_ms=60, after_ms=800)
    s.tap(BTN_PATTERN, after_ms=400)
    # ---- a 64-step MIDI track playing ----
    notes = []
    vp.hook_addr(JACK, lambda vp: notes.append((vp.ms, bytes(vp.mu.mem_read(vp.mu.reg_read(UC_ARM_REG_R1), 8)))))
    shift(lambda: s.tap(BTN_PATTERN, after_ms=200))  # bank 2
    s.pad(0, 19, hold_ms=40, after_ms=300)          # track 9
    s.touch(10)
    s.run_ms(400)
    s.knob(10, 80, after_ms=600)
    s.tap(BTN_BACK, after_ms=300)
    want = {0: 0, 31: 2, 63: 4}                     # (Note locks relative to the track's note)
    for k, n in want.items():
        shift(lambda k=k: s.pad(0, 16 + k // 16, hold_ms=60, after_ms=300))
        s.pad(0, k % 16, hold_ms=40, after_ms=200)
        vp.inputs.pad(0, k % 16, 0)
        s.run_ms(100)
        s.knob(2, -40, after_ms=200)                 # Device: Jack channel 1
        if n:
            s.knob(1, n, after_ms=200)
        vp.inputs.pad(0, k % 16, 1)
        s.run_ms(300)
    check('track 9: 64 steps, trigs on 1, 32, 64', length(8) == 64 and all(on(step(8, k)) for k in want),
          f'{length(8)} {[on(step(8, k)) for k in want]}')
    del notes[:]
    s.tap(BTN_PLAY, hold_ms=40, after_ms=17000)      # two 64-step loops at 120 BPM (8 s each)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    on_notes = [(ms, m[6]) for ms, m in notes if m[0] == 4 and m[7]]
    got = [n for _, n in on_notes]
    rel = [n - got[0] for n in got] if got else []
    check('playing: each of steps 1, 32, 64 once per loop, in order (two loops)', rel[:6] == [0, 2, 4, 0, 2, 4] and
          len(got) <= 7, str(on_notes[:8]))
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
