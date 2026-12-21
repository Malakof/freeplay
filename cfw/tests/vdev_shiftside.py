#!/usr/bin/env python3
"""The side columns after a FreePlay Shift combo (hardware bug 2026-11-26, Play+): Shift held draws stock's Shift view
of the 4 side columns (each track's 16-step pages: the current one bright); FreePlay hides that Shift release from
stock after a combo, so stock never redrew them: they stayed green. The vdev's buttons skip the hardware scan stock's
"Shift held?" reads, so this sets its bit (scan mask, Play+) around the press / release.
usage: vdev_shiftside.py <patched.ppf>   (exit status 0 = all pass)"""
import hashlib
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'vdev'), HERE]
from vdev_slice import Device, boot_snapshot  # noqa: E402
from viewer import leds  # noqa: E402

SCAN_MASK = 0x20004d80 + 0x4e4  # button scanner: held bits (FUN_600aec04), Play+


def main():
    ppf = sys.argv[1]
    work = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    os.makedirs(work, exist_ok=True)
    snap = os.path.join(work, f'{os.path.basename(ppf)}.{hashlib.sha256(open(ppf, "rb").read()).hexdigest()[:10]}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    res = []

    def side():
        L = leds(vp)
        return [''.join('B' if max(L[r * 20 + c]) > 0x40 else 'd' if max(L[r * 20 + c]) else '.' for c in range(16, 20))
                for r in range(8)]

    def check(name, ok, detail=''):
        res.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if not ok else ''))

    def shift(on):
        m = vp.r32(SCAN_MASK)
        vp.w32(SCAN_MASK, m | 1 << 10 if on else m & ~(1 << 10))
        vp.inputs.button(10, 0 if on else 1)
        s.run_ms(400)

    s.run_ms(400)
    s.touch(12, hold_ms=100, after_ms=600)  # a knob page: its top key is FreePlay's
    normal = side()
    shift(1)
    check('Shift held: stock\'s Shift view (Mute column bright)', side() == ['B...'] * 8, str(side()))
    s.tap(0, after_ms=300)                  # Shift + top key: a FreePlay combo
    shift(0)
    check('released after a FreePlay combo: the side columns as before', side() == normal, f'{side()} want {normal}')
    print(f'{sum(res)}/{len(res)} passed')
    sys.exit(0 if all(res) else 1)


if __name__ == '__main__':
    main()
