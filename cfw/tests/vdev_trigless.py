#!/usr/bin/env python3
"""Lock-only (trigless) trigs on a sample track (chance.c, mod.c, screen.c; user 2026-12-01), end to end.
Track 1 plays break120.wav from step 1; step 9 made a lock trig as the user does (2026-12-07): the empty step held,
Volume turned lower and Note up (stock: a trig with those locks), the encoder clicked while it is held (chance.c
hold_input: trig -> lock trig). Playing one loop:
  * the voice is never restarted at step 9 (its reader's position keeps growing past the 1 s mark)
  * from step 9 on the voice's live Volume is the locked value (before: the track's)
  * a Note locked on it leaves the voice's pitch (a lock-only trig plays no note)
  * the lock-only trig's pad lights dimmer than the normal one
  * hold + knob alone (step 13, empty) makes a playing trig with the lock (stock); hold + click: a lock trig; again: a
    trig; the Menu stays shut
usage: vdev_trigless.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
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
SCR = 0x1fff8800 if K66 else 0x81fff000  # (a scratch buffer for the API calls)
LED_SET = 0x4dc4 if K66 else 0x60023810 if PLAY else 0x600ac580
RD_POS = 0x44 if PLAY else 0x48
NOTE_LR = 0x489c0 if K66 else 0x6006e64c if PLAY else 0x6010afb8   # return of the sample tracks' Note read (a trig playing)
JACK = 0x42e0 if K66 else 0x6002290c if PLAY else 0x600ab67c          # stock MIDI out, Jack
SYNTH_IN = None if PLAY else 0x600ddf44                                  # the Play+'s synths' input
BUF_CTX = 0x98
BTN_TOP, BTN_CLICK, BTN_PLAY, BTN_SHIFT, BTN_BACK = 0, 6, 8, 10, 7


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

    import flows
    import hle
    from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    lit = {}

    def led_set(vp):
        rgb = vp.mu.reg_read(UC_ARM_REG_R2)
        if rgb:
            lit[vp.mu.reg_read(UC_ARM_REG_R1)] = tuple(vp.mu.mem_read(rgb, 3))
    vp.hook_addr(LED_SET, led_set)

    flows.load_samples(s, [0])                       # break120.wav -> pool slot 0
    hle.enable_audio(vp)
    s.run_ms(300)
    s.pad(0, 19, hold_ms=40, after_ms=200)           # track 1
    s.pad(0, 0, hold_ms=40, after_ms=200)
    vp.inputs.pad(0, 8, 0)                           # step 9, empty, held: Volume turned lower, Note up, click -> lock trig
    s.run_ms(100)
    s.knob(6, -30, after_ms=300)
    s.knob(1, 7, after_ms=300)
    s.tap(6, hold_ms=40, after_ms=200)
    s.shot(os.path.join(out, 'trigless_hold.png'))
    vp.inputs.pad(0, 8, 1)
    s.run_ms(500)

    seq = vp.r32(APP + 0x10)

    def voice():
        buf = vp.call_fn(vp.r32(vp.r32(seq) + 8), seq)
        inst = vp.r32(buf + BUF_CTX)
        return inst

    def vol(inst, tid=0):                            # an instrument target's current value (0 Volume, 5 Note)
        g = vp.call_fn(vp.r32(vp.r32(inst) + 0x18), inst, tid)
        return struct.unpack('<h', bytes(vp.mu.mem_read(g + 2, 2)))[0] if g else None

    from unicorn.arm_const import UC_ARM_REG_LR
    sym = {}
    mp = os.path.join(os.path.dirname(a.ppf), 'link.map')
    for ln in open(mp if os.path.exists(mp) else os.path.join(os.path.dirname(a.ppf), 'link_k66.map' if K66 else 'link_rt1062.map')):
        q = ln.split()
        if len(q) == 2 and q[0].startswith('0x'):
            sym[q[1]] = int(q[0], 16)
    plays = []
    vp.hook_addr(sym['cfw_seq_param'] & ~1, lambda vp: plays.append(1) if vp.mu.reg_read(UC_ARM_REG_LR) & ~1 == NOTE_LR & ~1 else None)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=200)
    trace = []
    for i in range(30):                              # 1.7 s: past step 9 (1 s at 120 BPM), before the loop's end
        s.run_ms(50)
        inst = voice()
        trace.append((vp.r32(inst + 0xd8 + RD_POS) if inst else 0, vol(inst) if inst else None,
                      vol(inst, 5) if inst else None))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    check('one sample trig played in the loop (the lock-only one started no voice)', len(plays) == 1, str(len(plays)))
    v_before, v_after = trace[8][1], trace[24][1]   # 0.65 s (before step 9 at 1 s), 1.45 s (after it, before the loop)
    check('from step 9 the voice\'s Volume is the locked one (lower)', v_before is not None and v_after is not None and
          v_after < v_before, f'{v_before} -> {v_after}')
    check('the lock-only trig leaves the voice\'s pitch (a Note lock plays no note)',
          trace[8][2] is not None and trace[24][2] == trace[8][2], f'{trace[8][2]} -> {trace[24][2]}')
    n, t = lit.get(0, (0, 0, 0)), lit.get(8, (0, 0, 0))
    check('the lock-only trig\'s pad is dimmer than the normal one', sum(t) < sum(n) and sum(t) > 0, f'{n} {t}')
    trk1 = vp.call_fn(sym['cfw_app_track'] | 1, APP, 0, 0)
    st13 = vp.call_fn(vp.r32(vp.r32(trk1)), trk1, 12)

    def st13_state():                                # (on, lock-only)
        vp.mu.mem_write(SCR + 0x40, bytes(8))
        vp.call_fn(sym['cfw_cx_get'] | 1, st13, SCR + 0x40)
        return bool(vp.call_fn(vp.r32(vp.r32(st13) + 0x0c), st13) & 0xff), vp.mu.mem_read(SCR + 0x43, 1)[0]
    vp.inputs.pad(0, 12, 0)                          # step 13, empty: held + Volume turned only (stock)
    s.run_ms(100)
    s.knob(6, -20, after_ms=300)
    vp.inputs.pad(0, 12, 1)
    s.run_ms(300)
    knob_only = st13_state()
    states = []
    for _ in range(2):                               # held + click: lock trig; again: a trig
        vp.inputs.pad(0, 12, 0)
        s.run_ms(100)
        s.tap(6, hold_ms=40, after_ms=200)
        vp.inputs.pad(0, 12, 1)
        s.run_ms(300)
        states.append(st13_state())
    check('hold + knob on an empty step: a playing trig with the lock (stock)', knob_only == (True, 0), str(knob_only))
    check('hold + encoder click: a lock trig, again: a trig; the trig kept, the Menu shut', states == [(True, 1), (True, 0)]
          and flows.current_screen(s) == 'other', f'{states} {flows.current_screen(s)}')
    # bank 2: a MIDI track (10, Jack channel 1) and, on the Play+, a synth track (9, Synth 1): step 1 a normal trig,
    # step 9 Lock only with knob 11's top (CC 74 / the filter cutoff macro) locked
    msgs = []

    def tap_msg(tag):
        def h(vp):
            m = bytes(vp.mu.mem_read(vp.mu.reg_read(UC_ARM_REG_R1), 8))
            if m[0] in (4, 6) and (m[0] != 4 or m[7]):
                msgs.append((tag, m[0], m[4], m[6], m[7], vp.r32(vp.r32(APP + 0x10) + 0)))
        return h
    vp.hook_addr(JACK, tap_msg('jack'))
    if SYNTH_IN:
        vp.hook_addr(SYNTH_IN, tap_msg('synth'))
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(2, after_ms=200)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(200)
    rows = (0, 1) if SYNTH_IN else (1,)
    for row in rows:
        s.pad(row, 19, hold_ms=40, after_ms=200)
        for k in (0, 8):
            s.pad(row, k, hold_ms=40, after_ms=150)
            if row == 1:                             # track 10: Jack Channel 1
                vp.inputs.pad(row, k, 0)
                s.run_ms(80)
                s.knob(2, -40, after_ms=150)
                vp.inputs.pad(row, k, 1)
                s.run_ms(80)
        vp.inputs.pad(row, 8, 0)                     # step 9: knob 11 top locked
        s.run_ms(80)
        s.knob(11, 20, after_ms=200)
        vp.inputs.pad(row, 8, 1)
        s.run_ms(200)
        trk = vp.call_fn(sym['cfw_app_track'] | 1, APP, 8 + row, 0)  # (a trig already: Lock only through the API; the
        st9 = vp.call_fn(vp.r32(vp.r32(trk)), trk, 8)                 # direct way, an empty step held, is above)
        vp.mu.mem_write(SCR + 0x40, bytes([0, 0, 0, 1, 0, 0, 0, 0]))
        vp.call_fn(sym['cfw_cx_put'] | 1, st9, SCR + 0x40)
        s.run_ms(200)
    del msgs[:]
    s.tap(BTN_PLAY, hold_ms=40, after_ms=1800)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    jn = [m for m in msgs if m[0] == 'jack' and m[1] == 4]
    jc = [m for m in msgs if m[0] == 'jack' and m[1] == 6]
    check('MIDI track: one note in the loop (the lock-only trig plays none)', len(jn) == 1, str(jn))
    check('MIDI track: the lock-only trig sends its locked CC (CC 74 by default)', any(m[3] == 74 for m in jc),
          str(jc[:6]))
    if SYNTH_IN:
        sy = [m for m in msgs if m[0] == 'synth']
        check('synth track: one note, and the lock-only trig\'s macro reaches the synth', sum(1 for m in sy if m[1] == 4) == 1
              and any(m[1] == 6 for m in sy), str(sy[:8]))
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
