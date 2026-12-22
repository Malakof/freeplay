#!/usr/bin/env python3
"""Stock's Master FX menu (Shift + View) under FreePlay's menu look (menu.c): its root rows are values (Reverb / Delay /
Sound / Limiter / Saturation options, then the Custom Parameters submenu), so it is one list across the screen with the
values, not the Menu's categories. 1.0 drew it as categories: a click on Reverb edited the preset unseen (r/Polyend,
2026-12-21: "nothing changes, only the title").
  * open: every row with its value, one column (labels at the left edge), no "Click to open";
  * a click on Reverb edits it in place ("< Big Room >"), a turn changes the project's preset (+0x50) and the row;
    a click leaves the edit, the row keeps the new value; Delay the same way;
  * Custom Parameters opens its list (one column); Back returns, Back again closes;
  * the Menu itself keeps its two columns ("Click to open").
usage: vdev_masterfx.py <patched.ppf>   (exit status 0 = all pass)
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import BTN_MENU, Device, boot_snapshot  # noqa: E402
import boards  # noqa: E402

ROWS = ('Reverb', 'Delay', 'Sound', 'Limiter', 'Saturation', 'Custom Parameters')


def s16(v):
    v &= 0xffff
    return v - 0x10000 if v & 0x8000 else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    a = ap.parse_args()
    work = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    os.makedirs(work, exist_ok=True)
    snap = os.path.join(work, os.path.basename(a.ppf) + '.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(a.ppf, snap)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    s.run_ms(200)
    proj = vp.r32(vp.profile['app'] + boards.of(vp).APP_PATMGR)
    rev = lambda: vp.mu.mem_read(proj + 0x50, 1)[0]

    def frame(fn):  # the texts (x, text) of the frames drawn after fn
        vp.eve.cmd_log.clear()
        fn()
        s.run_ms(400)
        return [(s16(c[1][0]), c[1][2]) for c in vp.eve.cmd_log if c[0] == 'TEXT' and len(c[1]) > 2]

    def key(k):
        return lambda: s.tap(k, after_ms=300)

    def turn(n):
        def f():
            vp.inputs.encoder(n)
            s.run_ms(200)
        return f

    def shift_view():
        vp.inputs.button(10, 0)
        s.run_ms(60)
        vp.inputs.button(10, 2)
        s.run_ms(150)
        s.tap(11, after_ms=200)
        vp.inputs.button(10, 1)

    def editing(t):  # the value between arrows
        return next((x[2:-2] for _, x in t if x.startswith('< ') and x.endswith(' >')), None)

    t = frame(shift_view)
    txt = [x for _, x in t]
    lab = {x: px for px, x in t if x in ROWS}
    vals = [x for px, x in t if x not in ROWS and px > 200]  # (right-aligned values)
    check('Master FX: every row drawn, Custom Parameters too', all(r in lab for r in ROWS), str(txt))
    check('Master FX: one column (labels at the left edge, no categories), no "Click to open"',
          lab and max(lab.values()) < 40 and 'Click to open' not in txt, str(t))
    check('Master FX: the five values shown (and Custom Parameters\' ">")', len(vals) >= 6 and '>' in vals, str(vals))
    r0 = rev()
    t = frame(key(6))
    e0 = editing(t)
    check('click on Reverb: edits it in place ("< preset >")', e0 is not None, str([x for _, x in t]))
    t = frame(turn(1))
    e1 = editing(t)
    check('a turn: the project\'s reverb preset +1, the row shows the new one',
          rev() == r0 + 1 and e1 and e1 != e0, f'{r0}->{rev()} {e0!r}->{e1!r}')
    t = frame(key(6))
    check('click: the edit ends, the row keeps the new preset',
          editing(t) is None and e1 in [x for _, x in t] and rev() == r0 + 1, str([x for _, x in t]))
    frame(turn(1))
    t = frame(key(6))
    d0 = editing(t)
    t = frame(turn(1))
    d1 = editing(t)
    check('Delay: a click edits it, a turn changes it', d0 and d1 and d0 != d1, f'{d0!r}->{d1!r}')
    frame(key(6))
    frame(turn(4))
    t = frame(key(6))
    txt = [x for _, x in t]
    sub = [(px, x) for px, x in t if x in ('Reverb', 'Delay', 'Sound', 'Limiter')]
    check('Custom Parameters: its list opens, one column',
          len(sub) >= 4 and max(px for px, _ in sub) < 40 and 'Saturation' not in txt, str(t))
    t = frame(key(7))
    txt = [x for _, x in t]
    check('Back: the Master FX list again', all(r in txt for r in ROWS), str(txt))
    frame(key(7))
    check('Back again: the menu is closed', not d.menu_is_open())
    t = frame(key(BTN_MENU))
    txt = [x for _, x in t]
    check('the Menu keeps its two columns ("Click to open")', 'Click to open' in txt and 'File' in txt, str(txt))
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
