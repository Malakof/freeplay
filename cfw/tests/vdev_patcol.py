#!/usr/bin/env python3
"""Pattern colours (pages.c, colors.c; user 2026-12-01) on the virtual Play+ / Play, real firmware end to end.
In pattern mode (key 2): hold a pattern pad and turn the encoder = that pattern's colour; stock must see none of it.
  * held + turned: the colour is set (mod_save pcol), the tempo stays, no pattern switch (stopped) / none queued (playing)
  * the pad lights in its colour; the screen shows it (patcol_*.png)
  * a plain tap still switches (stopped) / queues (playing); the encoder alone still turns the tempo
  * a full turn round comes back to None
usage: vdev_patcol.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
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
PM_PLAYING, PM_QUEUED, PROJ_TEMPO = 0x1c, 0x28, 0x1f0
PCOL = 52 + 4 * 8 * 14 + 40 + 16 + 16 + 16 + 64      # offsetof(struct mod_save, pcol)
NPAL = 12
LED_SET = 0x4dc4 if K66 else 0x60023810 if PLAY else 0x600ac580   # stock (leds, led, rgb *, rgb2 *, mode)
BTN_PAT, BTN_PLAY = 2, 8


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
    from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    sym = {}
    mp = os.path.join(os.path.dirname(a.ppf), 'link.map')
    for ln in open(mp if os.path.exists(mp) else os.path.join(os.path.dirname(a.ppf), 'link_k66.map' if K66 else 'link_rt1062.map')):
        p = ln.split()
        if len(p) == 2 and p[0].startswith('0x'):
            sym[p[1]] = int(p[0], 16)
    pm = APP + PATMGR
    lit = {}

    def led_set(vp):                                # the colour each pad gets last (after FreePlay's hook)
        rgb = vp.mu.reg_read(UC_ARM_REG_R2)
        if rgb:
            lit[vp.mu.reg_read(UC_ARM_REG_R1)] = tuple(vp.mu.mem_read(rgb, 3))
    vp.hook_addr(LED_SET, led_set)

    def playing():
        return vp.r32(pm + PM_PLAYING)

    def queued():
        q = vp.r32(pm + PM_QUEUED)
        return q - (1 << 32) if q >= 1 << 31 else q

    def tempo():
        return struct.unpack('<f', bytes(vp.mu.mem_read(vp.r32(pm) + PROJ_TEMPO, 4)))[0]

    def pcol(k):
        ms = vp.call_fn(sym['cfw_mod_save_data'] | 1)
        return vp.mu.mem_read(ms + PCOL + k, 1)[0] if ms else -1

    def colour(p, turn):                            # hold pattern pad p (row 0), turn, let go
        vp.inputs.pad(0, p, 0)
        s.run_ms(200)
        s.turn(turn, after_ms=300)
        s.shot(os.path.join(out, f'patcol_held_{p}.png'))
        vp.inputs.pad(0, p, 1)
        s.run_ms(400)

    hle.enable_audio(vp)
    s.run_ms(300)
    s.pad(0, 0, hold_ms=40, after_ms=200)          # a trig: pattern 1 has content
    s.tap(BTN_PAT, after_ms=500)                    # pattern mode
    t0, p0 = tempo(), playing()
    colour(4, 3)
    check('held pad + encoder: pattern 5 gets colour 3', pcol(4) == 3, str(pcol(4)))
    check('... the tempo stays', tempo() == t0, f'{t0} -> {tempo()}')
    check('... no pattern switch (stopped)', playing() == p0 and queued() < 0, f'{playing()} {queued()}')
    L = lit.get(4, (0, 0, 0))
    check('pattern 5\'s pad lights in its colour (purple: no green, blue over red)', L[1] == 0 and L[2] > L[0] > 0, str(L))
    s.shot(os.path.join(out, 'patcol_view.png'))
    colour(4, NPAL + 1)
    check('a full turn round (13 steps): back to colour 3', pcol(4) == 3, str(pcol(4)))
    colour(4, -3)
    check('down to None', pcol(4) == 0, str(pcol(4)))
    colour(4, 1)
    s.pad(0, 5, hold_ms=60, after_ms=500)           # a plain tap: stock's switch
    check('a tap (no turn) still switches (stopped)', playing() == 5, str(playing()))
    s.turn(2, after_ms=300)
    check('the encoder alone still turns the tempo', tempo() != t0, f'{t0} -> {tempo()}')
    s.tap(BTN_PLAY, hold_ms=40, after_ms=500)
    colour(7, 2)
    check('playing: held pad + encoder colours pattern 8, nothing queued', pcol(7) == 2 and queued() < 0,
          f'{pcol(7)} {queued()}')
    s.pad(0, 8, hold_ms=60, after_ms=300)
    check('playing: a tap still queues', queued() == 8, str(queued()))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
