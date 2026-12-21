#!/usr/bin/env python3
"""Menu > Synths > Synth n > Edit patch in the new look (patchedit.c, canvas 36) on the virtual Play+, real firmware.
  * opens as FreePlay's view (wmode 16) with stock's 3 x 3 cells and title hidden; stock's knobs, pages still work
  * a knob turn changes its parameter and that row lights; the encoder walks the sections (Filter, Amp Envelope)
  * RANDOM: parameters change, slot modified, toast; Shift + Back: the exact values back
  * INIT: stock's Init patch (a new patch object); Shift + Back: the old values in the new patch
  * Back leaves; Synth 2 (another engine) opens too
usage: vdev_patchedit.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, boot_snapshot  # noqa: E402
from vdev_synthrand import Synth  # noqa: E402

WMODE = 0x08 + 0x29
BTN_TOP, BTN_BOT, BTN_BACK, BTN_SHIFT = 0, 3, 7, 10
CELL0, ROW, CELL = 0x34, 0xf0, 0x50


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
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    ram = vp.profile['cfw_ram']
    u8 = lambda ad: vp.mu.mem_read(ad, 1)[0]  # noqa: E731
    syn = Synth(d, 0)

    def scr():
        return vp.r32(flows.ui_manager(vp) + vp.profile['ui_cur'])

    def vals():
        return [x[3] for x in syn.params()]

    def shift(btn):
        vp.inputs.button(BTN_SHIFT, 0)
        s.run_ms(60)
        s.tap(btn, after_ms=300)
        vp.inputs.button(BTN_SHIFT, 1)
        s.run_ms(400)

    def edit(slot):
        flows.open_menu(s)
        flows.enter_item(s, 4)          # Synths
        flows.enter_item(s, slot)
        flows.enter_item(s, 5)          # Edit patch
        s.run_ms(800)

    edit(0)
    sc = scr()
    check('Edit patch: FreePlay view (wmode 16)', u8(ram + WMODE) == 16, str(u8(ram + WMODE)))
    s.shot(os.path.join(out, 'pe_osc.png'))
    syn.clear_modified()
    v0 = vals()
    vp.inputs.touch(1, 0)                            # touched while turned, as on the device
    s.knob(1, 12, after_ms=400)                      # Mix (knobs 1 2 3 / 6 7 8 / 11 12 13 = the 3 x 3 cells)
    v1 = vals()
    check('a knob turn changes its parameter', v1[4] != v0[4], f'{v0[4]:#x} {v1[4]:#x}')
    check('... and that row is the one lit', u8(sc + CELL0 + 0x4e) == 1)
    s.shot(os.path.join(out, 'pe_turn.png'))
    vp.inputs.touch(1, 1)
    s.turn(2, after_ms=500)
    check('encoder: section 2 (Filter)', vp.r32(sc + 0x2c) == 1, f'{vp.r32(sc + 0x2c)} {vp.r32(sc + 0x30)}')
    s.shot(os.path.join(out, 'pe_filter.png'))
    s.turn(1, after_ms=500)
    s.shot(os.path.join(out, 'pe_env.png'))
    check('still ours after paging', u8(ram + WMODE) == 16)

    # RANDOM, undo
    b = vals()
    d.vp.eve.cmd_log.clear()
    s.tap(BTN_TOP, after_ms=600)
    t = d.texts()
    r = vals()
    check('RANDOM: parameters change', sum(x != y for x, y in zip(b, r)) > 5, str(sum(x != y for x, y in zip(b, r))))
    check('RANDOM: slot marked modified', syn.modified() == 1)
    check('RANDOM: toast with the undo hint', any('Shift + Back' in x for x in t), str(t[-4:]))
    s.shot(os.path.join(out, 'pe_random.png'))
    shift(BTN_BACK)
    check('Shift + Back: the exact values back', vals() == b)
    check('... and the editor stays', u8(ram + WMODE) == 16, str(u8(ram + WMODE)))

    # INIT, undo
    p0 = syn.patch()
    s.knob(2, 20, after_ms=300)
    b = vals()
    d.vp.eve.cmd_log.clear()
    s.tap(BTN_BOT, after_ms=600)
    t = d.texts()
    check('INIT: a new patch', syn.patch() != p0)
    check('INIT: toast with the undo hint', any(x.startswith('Init patch.') for x in t), str(t[-4:]))
    check('still ours after INIT', u8(ram + WMODE) == 16, str(u8(ram + WMODE)))
    shift(BTN_BACK)
    check('Shift + Back after INIT: the old values', vals() == b)
    s.tap(BTN_BACK, after_ms=600)
    check('Back: the editor gone', u8(ram + WMODE) != 16, str(u8(ram + WMODE)))
    check('Back: the Menu again', flows.current_screen(s) == 'menu', flows.current_screen(s))
    for _ in range(4):
        s.tap(BTN_BACK, after_ms=300)
    edit(1)
    check('Synth 2: Edit patch ours', u8(ram + WMODE) == 16, str(u8(ram + WMODE)))
    s.shot(os.path.join(out, 'pe_synth2.png'))
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
