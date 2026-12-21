#!/usr/bin/env python3
"""Knob-page Shift (pages.c) on the virtual Play+ / Play RT. Batch 39: the new kind of Shift page (only the keys change;
Shift + key does its job), checks rewritten for it; the control rules (2026-12-05; latched since 2026-12-07: Shift +
key picks an extra value and it stays picked after Shift is let go, the encoder / the page's knob turn it both ways,
the key tapped again or Back lets go): Overdrive TYPE / BITS, Note ROOT / SCALE, Attack / Decay SUSTAIN / RELEASE,
Master without a Shift layer. The old list notes below are history.

  * Reverb / Delay (knob 3): holding Shift shows tiles Reverb / Delay; Shift + top key opens the
    reverb list, encoder +1 = preset 1 (the stock page title then reads "Reverb (Small Room)"),
    click keeps it; Shift + bottom key, encoder +2, Back: the delay preset is back to 0,
  * Overdrive (knob 8): Shift + top = Saturation list, +1 -> type 2,
  * Master / Limiter (knob 0): Shift + bottom = Limiter list, +1 -> preset 1,
  * Note (knob 1): Shift + encoder = octaves; Shift + ROOT / SCALE (the track's, Project first), then the encoder; again = octaves,
  * releasing Shift gives the stock Reverb page back (no panel, its widgets visible),
  * Tempo (knob 5) with Shift: tiles Tap / -, Sample Attack / Decay (knob 12): the envelope panel,
  * encoder steps: Attack 100 per click (stock 10); Note + Shift = octaves, the page shows
    for a second, then the Shift layer again; Tempo faster with Shift; Menu rows x5.

usage: vdev_shift.py <patched.ppf>   (exit status 0 = all pass)
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, boot_snapshot  # noqa: E402
import boards  # noqa: E402

VIEW = 0x08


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
    ram = vp.profile['cfw_ram']
    s.run_ms(200)
    proj = vp.r32(vp.profile['app'] + boards.of(vp).APP_PATMGR)
    ui = vp.r32(d.listener + 8)

    def wmode():
        return vp.mu.mem_read(ram + VIEW + 0x29, 1)[0]

    def shift(down):
        vp.inputs.button(10, 0 if down else 1)
        s.run_ms(60)
        if down:
            vp.inputs.button(10, 2)
            s.run_ms(200)

    def title():
        cur = vp.r32(ui + vp.profile['ui_cur'])
        tab = vp.r32(vp.r32(vp.r32(ui + 0x10) + 4) + 8)
        w = vp.r32(tab + 4 * vp.r32(cur + 0xdc))
        return bytes(vp.mu.mem_read(vp.r32(w + 0x10), 40)).split(b'\0')[0].decode('latin1')

    def stock_visible():
        cur = vp.r32(ui + vp.profile['ui_cur'])
        tab = vp.r32(vp.r32(vp.r32(ui + 0x10) + 4) + 8)
        return [vp.r32(vp.r32(tab + 4 * vp.r32(cur + 0xdc + 4 * k)) + 0xc) & 1 for k in range(6)]

    def page(knob):
        s.touch(knob)
        s.run_ms(400)

    def after(fn):  # the text of the frames drawn after fn, the key tiles' turned labels included (fonts.bin glyphs)
        vp.eve.cmd_log.clear()
        fn()
        s.run_ms(400)
        return d.texts() + d.tiles()

    # Reverb / Delay (batch 39: the new kind of Shift page; Shift + key = that effect's editor, picture + 4 boxes)
    page(3)
    t = after(lambda: shift(True))
    check('Reverb page, Shift held: the keys say EDIT, the page stays', t.count('EDIT') == 2 and 'REVERB' in t, str(t))
    t = after(lambda: s.tap(0, after_ms=300))
    check('Shift + top key: the reverb editor (PRESET, SIZE, DIFFUSE .. PRE-DLY)', 'PRESET' in t and 'DIFFUSE' in t and 'PRE-DLY' in t, str(t))
    shift(False)
    s.turn(1, after_ms=300)
    check('encoder alone moves the highlight (preset unchanged)', vp.r32(proj + 0x50) == 0, str(vp.r32(proj + 0x50)))
    s.turn(-1, after_ms=300)
    s.tap(6, after_ms=300)                      # click: edit the preset row
    s.turn(1, after_ms=300)
    check('click, then +1 = reverb preset 1 (project +0x50)', vp.r32(proj + 0x50) == 1, str(vp.r32(proj + 0x50)))
    s.tap(6, after_ms=300)                      # done
    s.turn(1, after_ms=300)                     # -> SIZE
    s.tap(6, after_ms=300)
    s.turn(5, after_ms=300)
    check('SIZE edited -> the custom slot (index 11)', vp.r32(proj + 0x50) == 11, str(vp.r32(proj + 0x50)))
    s.tap(6, after_ms=300)
    shift(True)
    t = after(lambda: s.tap(3, after_ms=300))
    shift(False)
    check('Shift + bottom key: the delay editor (FDBK, P-PONG)', 'FDBK' in t and 'P-PONG' in t, str(t))
    t = after(lambda: s.tap(7, after_ms=300))
    check('Back: the Reverb / Delay page again', 'PRESET' not in t and wmode() == 3, str(t))

    # Overdrive / Bit Depth (the control rules): boxes DRIVE / RATE / TYPE / BITS (user, 2026-12-07); Shift + TYPE / BITS picks,
    # the encoder / knob 8 turn it both ways; no hidden mode (ERODE dropped)
    t = after(lambda: page(8))
    check('Overdrive page: four boxes, Bit Depth Off at 16 bits (stock bar 12), BITS Off',
          'TYPE' in t and 'BITS' in t and t.count('Off') >= 2 and 'ERODE' not in t and 'DECIMATE' not in t, str(t))
    master = vp.mu.mem_read(proj + 0x1fc, 1)[0]
    sat_box = lambda t: next((x for x in t if x in ('Hard', 'Soft', 'Sat', 'Drive', 'Drive+')), None)
    t = after(lambda: shift(True))
    check('Overdrive page, Shift: keys TYPE / BITS', 'TYPE' in t and 'BITS' in t, str(t))
    s.tap(0, after_ms=300)
    t1 = after(lambda: s.turn(-1, after_ms=300))
    t2 = after(lambda: s.turn(1, after_ms=300))
    check("Shift + TYPE, encoder one way and back: the track's drive type Drive+ -> Drive -> Drive+ (svf.c), the master's "
          "saturation (stock's Master FX) untouched", sat_box(t1) == 'Drive' and sat_box(t2) == 'Drive+' and
          vp.mu.mem_read(proj + 0x1fc, 1)[0] == master, f'{sat_box(t1)} {sat_box(t2)} {master}')
    s.tap(3, after_ms=300)
    s.knob(8, 1, after_ms=200)
    s.knob(8, 8, after_ms=200)  # (a fast click: one step, as the stock row's)
    t = after(lambda: s.knob(8, 1, after_ms=300))
    check('Shift + BITS, knob 8 three clicks (1, 8, 1) = 13 bits (ours, not stock Bit Depth)', '13 bits' in ' '.join(t),
          str(t))
    shift(False)
    t = after(lambda: s.knob(8, 1, after_ms=300))
    check('Shift let go: BITS stays latched, knob 8 +1 = 12 bits', '12 bits' in ' '.join(t), str(t))
    s.tap(3, after_ms=300)                      # the key again: BITS let go, the bottom row (stock's Bit Depth, the decimator)
    t = after(lambda: s.knob(8, 2, after_ms=300))
    check('its key again, RATE: knob 8 to the right = decimating (a rate, its unit Hz / kHz), BITS kept at 12',
          ('kHz' in t or 'Hz' in t) and '12 bits' in ' '.join(t), str(t))

    # Master / Limiter: no Shift layer (stock's LIMITER row is the preset; NEXT was the same thing)
    page(0)
    t = after(lambda: shift(True))
    check('Master page, Shift: the keys stay VOLUME / LIMITER (no NEXT)', 'VOLUME' in t and 'LIMITER' in t and 'NEXT' not in t,
          str(t))
    shift(False)

    def bar(k=0):
        cur = vp.r32(ui + vp.profile['ui_cur'])
        tab = vp.r32(vp.r32(vp.r32(ui + 0x10) + 4) + 8)
        return vp.r32(vp.r32(tab + 4 * vp.r32(cur + 0xdc + 4 * (k + 4))) + 0x18)

    def value(k=0):
        cur = vp.r32(ui + vp.profile['ui_cur'])
        tab = vp.r32(vp.r32(vp.r32(ui + 0x10) + 4) + 8)
        w = vp.r32(tab + 4 * vp.r32(cur + 0xdc + 4 * (k + 2)))
        return bytes(vp.mu.mem_read(vp.r32(w + 0x10), 12)).split(b'\0')[0].decode('latin1')

    # Note: Shift + encoder = octaves; Shift + ROOT / SCALE picks what the encoder turns (again: octaves)
    page(1)
    t = after(lambda: shift(True))
    check('Note page, Shift: keys ROOT / SCALE', 'ROOT' in t and 'SCALE' in t, str(t))
    n0 = value()
    s.turn(1, after_ms=300)
    n1 = value()
    check(f'Shift + one click = one octave up ({n0} -> {n1})',
          n0[:-1] == n1[:-1] and n1[-1:].isdigit() and int(n1[-1]) == int(n0[-1]) + 1, f'{n0} -> {n1}')
    s.turn(-1, after_ms=300)
    s.tap(0, after_ms=300)                          # (scale per track, 2026-12-01: Project first, then C, C# ...)
    t = after(lambda: s.turn(2, after_ms=300))
    check('Shift + ROOT, encoder +2: the track\'s own root C#, TR ROOT', 'C#' in t and 'TR ROOT' in t and value() == n0,
          f'{t} {value()}')
    s.turn(-2, after_ms=300)                        # back to the project's
    ptype = vp.r32(proj + 0x1e4)
    s.tap(3, after_ms=300)
    t = after(lambda: s.turn(3, after_ms=300))      # Project -> Chromatic -> ... -> Major (stock index 2)
    check('Shift + SCALE, encoder +3: the track\'s own Major, TR SCL, scale filter on, the project\'s unchanged',
          'Major' in t and 'TR SCL' in t and vp.mu.mem_read(proj + 0x1f8, 1)[0] == 1 and vp.r32(proj + 0x1e4) == ptype,
          f'{t} {vp.mu.mem_read(proj + 0x1f8, 1)[0]} {vp.r32(proj + 0x1e4)}')
    shift(False)                                    # let go: SCALE stays latched (the encoder turns it on)
    t = after(lambda: s.turn(1, after_ms=300))
    latched = 'TR SCL' in t and 'Major' not in t and value() == n0
    s.turn(-1, after_ms=300)
    s.tap(0, after_ms=300)                          # the top key: SCALE let go, NOTE the active row (stock's)
    shift(True)
    s.turn(1, after_ms=300)
    check('Shift let go: SCALE stays latched; the top key lets go, then Shift + encoder = octaves again',
          latched and vp.r32(proj + 0x1e4) == ptype and value() != n0, f'{latched} {vp.r32(proj + 0x1e4)} {value()}')
    s.turn(-1, after_ms=300)
    shift(False)

    # Tempo and Attack / Decay
    page(5)
    t = after(lambda: shift(True))
    check('Tempo page, Shift: key TAP TEMPO', 'TAP TEMPO' in t, str(t))
    shift(False)
    page(12)
    check('Sample Attack / Decay: the envelope panel', wmode() == 3, str(wmode()))

    # Encoder steps: Attack / Decay 100 per click (stock 10)
    a0 = bar()
    s.turn(1, after_ms=300)
    a1 = bar()
    check('Attack: one encoder click = 100', a1 - a0 == 100, f'{a0} -> {a1}')
    shift(True)
    s.turn(1, after_ms=300)
    a2 = bar()
    check('Attack page: Shift + encoder, nothing picked = bigger Attack steps (Sustain needs Shift + SUSTAIN: vdev_mod)',
          a2 - a1 > 100, f'{a1} -> {a2}')
    shift(False)

    # Tempo: Shift moves further than a plain click
    page(5)
    t0 = value()
    s.turn(1, after_ms=300)
    t1 = value()
    shift(True)
    s.turn(1, after_ms=300)
    t2 = value()
    shift(False)
    check(f'Tempo: Shift + click moves more ({t0}, {t1}, {t2})',
          abs(float(t2.split()[0]) - float(t1.split()[0])) > abs(float(t1.split()[0]) - float(t0.split()[0])), f'{t0} {t1} {t2}')

    # Menus and lists: Shift + click moves 5 rows
    s.tap(6, after_ms=500)
    s.turn(-64, after_ms=200)
    shift(True)
    s.turn(1, after_ms=300)
    shift(False)
    d.s.shot(os.path.join(work, 'shift_menu.png'))
    # row 5 = Scales on the Play+ (File Samples LFO Matrix Synths Scales MIDI Settings), MIDI on the Play: Enter opens
    # CC Mapping's menu on one and not on the other (one click alone = Samples)
    vp.eve.cmd_log.clear()
    s.tap(6, after_ms=500)
    in_midi = 'CC Mapping' in d.texts()
    check('Menu: Shift + one click lands on row 5', in_midi == (vp.profile['name'] != 'playplus-1.3.0') and 'View Sample Pool' not in d.texts(), str(d.texts()[-6:]))
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
