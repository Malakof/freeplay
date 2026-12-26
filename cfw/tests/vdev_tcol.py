#!/usr/bin/env python3
"""Settings > Track Colors (tcol.c) on the virtual Play+ / Play, real firmware end to end.

  * the row opens the picker panel (view wmode 10)
  * encoder: track 1's colour moves through the palette (the nibble in cfw_screen.tcol)
  * Shift + encoder: track 2; a select pad: track 4
  * top key DEFAULT: track 4 back to its own colour; bottom key STOCK POLYEND on / off
  * Back: the colours as on entry, panel gone; click: kept and written to the settings file
  * left another way (key 1 closes the menu): the change written all the same as the screen closes

usage: vdev_tcol.py <patched.ppf> [--snap BOOT.snap] [--out DIR]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, boot_snapshot  # noqa: E402

WMODE = 0x08 + 0x29          # cfw_state.view.wmode
TCOL = 0x40 + 0x20           # cfw_state.screen.tcol
STOCK = 0x40 + 0x1b          # cfw_state.screen.tcol_stock
BTN_TOP, BTN_BOT, BTN_CLICK, BTN_BACK, BTN_SHIFT, BTN_MODE1 = 0, 3, 6, 7, 10, 1
DEFAULT = 0x76543210


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--snap')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    os.makedirs(work, exist_ok=True)
    # A release and a trial can share the same package name. Use the same
    # per-image snapshot as the Jam panel tests unless explicitly overridden.
    with open(a.ppf, 'rb') as image:
        tag = hashlib.sha256(image.read()).hexdigest()[:10]
    snap = a.snap or os.path.join(work, f'{os.path.basename(a.ppf)}.{tag}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(a.ppf, snap)
    out = a.out or os.path.join(work, 'shots')
    os.makedirs(out, exist_ok=True)
    results = []

    def check(name, ok, detail=''):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    import flows
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    ram = vp.profile['cfw_ram']
    wmode = lambda: vp.mu.mem_read(ram + WMODE, 1)[0]  # noqa: E731
    tcol = lambda: vp.r32(ram + TCOL)  # noqa: E731
    stock = lambda: vp.mu.mem_read(ram + STOCK, 1)[0]  # noqa: E731
    settings = 7 if vp.profile['name'].startswith('playplus') else 6
    s.run_ms(300)
    check('default colours', tcol() == DEFAULT, hex(tcol()))

    def open_picker():
        flows.open_menu(s)
        flows.enter_item(s, settings)
        scr = vp.r32(vp.r32(d.listener + 8) + 0x10)
        sub = vp.r32(scr + 0x2c)
        n, lab = vp.r32(sub + 0x0c), vp.r32(sub + 0x34)
        names = [bytes(vp.mu.mem_read(vp.r32(lab + 4 * i), 24)).split(b'\0')[0].decode('latin1') for i in range(n)]
        check('Settings has a Track Colours row', 'Track Colours' in names, str(names))
        flows.enter_item(s, names.index('Track Colours') if 'Track Colours' in names else 0)
        s.run_ms(300)

    open_picker()
    s.run_ms(1500)
    check('the picker panel is up', wmode() == 10 and 'Track 8' in d.texts(), str(wmode()))
    s.shot(os.path.join(out, 'tcol_open.png'))
    s.turn(1, after_ms=300)
    check('encoder: track 1 -> palette 1', tcol() & 15 == 1, hex(tcol()))
    s.turn(-2, after_ms=300)
    check('encoder back past 0 wraps to 11', tcol() & 15 == 11, hex(tcol()))
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.turn(1, after_ms=200)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(100)
    s.turn(1, after_ms=300)
    check('Shift + encoder: track 2 edited next', tcol() >> 4 & 15 == 2, hex(tcol()))
    s.pad(3, 19, after_ms=300)                    # track 4's select pad
    s.turn(3, after_ms=300)
    check('select pad: track 4 edited next', tcol() >> 12 & 15 == 6, hex(tcol()))
    s.run_ms(1500)
    s.shot(os.path.join(out, 'tcol_edit.png'))
    s.tap(BTN_TOP, after_ms=300)
    check('DEFAULT: track 4 back to colour 3', tcol() >> 12 & 15 == 3, hex(tcol()))
    s.tap(BTN_BOT, after_ms=300)
    check('STOCK POLYEND on', stock() == 1)
    s.shot(os.path.join(out, 'tcol_stock.png'))
    s.tap(BTN_BOT, after_ms=300)
    check('STOCK POLYEND off', stock() == 0)
    s.tap(BTN_BACK, after_ms=500)
    check('Back: colours as on entry', tcol() == DEFAULT and stock() == 0, hex(tcol()))
    check('Back: panel gone, Settings again', wmode() != 10 and d.menu_is_open(), str(wmode()))
    s.tap(BTN_BACK, after_ms=300)
    flows.close_menu(s)
    open_picker()
    s.turn(5, after_ms=300)
    s.tap(BTN_CLICK, after_ms=600)
    check('click: kept', tcol() & 15 == 5 and wmode() != 10, hex(tcol()))
    flows.close_menu(s)
    open_picker()
    s.turn(2, after_ms=300)
    s.tap(BTN_MODE1, after_ms=800)                   # key 1 closes the menu: left without click / Back
    import sdcard
    cfg = sdcard.read_file(vp.card.path, '/Projects/cfwSettings')
    check('left by key 1: saved as the screen closed', wmode() != 10 and cfg is not None and len(cfg) >= 12 and
          int.from_bytes(cfg[8:12], 'little') == tcol() and tcol() & 15 == 7, f'{wmode()} {hex(tcol())} {cfg!r}')
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
