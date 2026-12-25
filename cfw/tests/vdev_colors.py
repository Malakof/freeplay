#!/usr/bin/env python3
"""Folder colours (colors.c) on the virtual Play+ / Play RT.

Boots with WAVs on the card, loads break120.wav into a new pool folder, places trigs on track 1,
then checks:
  * plain trig pads get the stock trig colour (55 77 55) while the folder is White (default),
  * View Sample Pool shows our panel (stripes left of the folder rows),
  * on the folder row the top key opens the palette, encoder +1 = Red (pads follow live), the
    encoder click sets it: /Projects/cfwColors on the card names the folder,
  * back on the grid the trig pads light red (a0 08 04); empty steps stay stock,
  * the palette again, encoder +2 then Back: the colour stays Red (cancel); so too when the screen is left by another
    key with the palette open (Perform: stock's Rename keyboard; the pads still Red)

usage: vdev_colors.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
"""
import argparse
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, make_wavs, link_symbol  # noqa: E402
import boards  # noqa: E402

VIEW = 0x08


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'colors')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    snap = os.path.join(work, os.path.basename(a.ppf) + '.wav.boot.snap')
    if not os.path.exists(snap):
        import stage
        print('booting with WAVs on the card (one-off) ...', flush=True)
        files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
        stage.stage(a.ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    out = a.out or os.path.join(work, 'shots')
    os.makedirs(out, exist_ok=True)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    import flows
    import sdcard
    import unicorn
    from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    ram = vp.profile['cfw_ram']
    s.run_ms(200)
    leds = {}

    def hook(mu, addr, size, ud):
        idx = mu.reg_read(UC_ARM_REG_R1)
        p = mu.reg_read(UC_ARM_REG_R2)
        leds[idx] = bytes(mu.mem_read(p, 3)).hex() if p else None
    fn = boards.of(vp).code('fw_led_set')
    vp.mu.hook_add(unicorn.UC_HOOK_CODE, hook, begin=fn, end=fn)

    flows.load_samples(s, [0])                       # break120.wav -> a new pool folder
    for c in (0, 2, 4):
        s.pad(0, c, hold_ms=40, after_ms=150)
    s.run_ms(300)
    # (since the pad colours, canvas step 42, 2026-11-20: a White folder's trigs light in their track's colour; track 1 blue)
    check('White folder (default): trig pads in the track colour', leds.get(0) == 'ff3000' and leds.get(2) == 'ff3000',
          f'{leds.get(0)} {leds.get(2)}')

    flows.open_menu(s)
    flows.enter_item(s, flows.MENU_SAMPLES)
    flows.enter_item(s, 0, after_ms=800)             # View Sample Pool
    s.turn(-8, after_ms=200)                          # the first folder row
    s.run_ms(300)
    check('pool view: our panel is up', vp.mu.mem_read(ram + VIEW + 0x29, 1)[0] == 4)
    s.shot(os.path.join(out, 'colors_1_pool.png'))
    s.tap(0, after_ms=300)                            # top key: palette
    s.turn(1, after_ms=300)                           # Red
    shot2 = s.shot(os.path.join(out, 'colors_2_palette.png'))
    from PIL import Image
    im2 = Image.open(shot2).convert('RGB')
    sw = im2.getpixel((93 * im2.width // 320, 167 * im2.height // 240))  # swatch 3, yellow ffd23f (pool.c picker)
    check('palette: the colour swatches are drawn (swatch 3 yellow)', sw[0] > 200 and sw[1] > 170 and sw[2] < 120, str(sw))
    s.tap(6, after_ms=500)                            # set
    f = sdcard.read_file(vp.card.path, '/Projects/cfwColors')
    check('click sets the colour: /Projects/cfwColors names the folder with Red (1)',
          f is not None and len(f) >= 8 + 20 and f[:4] == b'1LOC' and f[8 + 17] == 1, repr(f[:32]) if f else 'no file')
    s.tap(0, after_ms=300)                            # palette again
    s.turn(2, after_ms=300)                           # Yellow (live)
    s.tap(7, after_ms=300)                            # Back: cancel
    f2 = sdcard.read_file(vp.card.path, '/Projects/cfwColors')
    check('Back cancels: still Red in the file', f2 is not None and f2[8 + 17] == 1)
    s.tap(3, after_ms=800)                            # ADD NEW: stock's Add New Folder -> the name keyboard
    vp.eve.cmd_log.clear()
    s.run_ms(300)
    wm = vp.mu.mem_read(ram + VIEW + 0x29, 1)[0]
    s.shot(os.path.join(out, 'colors_4_addnew.png'))
    check('ADD NEW: our keyboard alone (view 12, no pool rows under it)', wm == 12 and 'FOLDERS' not in d.texts(),
          f'{wm} {d.texts()[-8:]}')
    s.tap(7, after_ms=500)                            # Back: no folder
    s.turn(-8, after_ms=300)                          # the folder row, its palette, Yellow (live), then the screen left
    s.tap(0, after_ms=300)                            # by another key (Perform here: stock's Rename keyboard): the trial
    s.turn(2, after_ms=300)                           # colour taken back as Back does (the pads below stay Red)
    s.tap(9, after_ms=800)
    check('Perform leaves the pool screen for the name keyboard (the picker left by another key)',
          vp.mu.mem_read(ram + VIEW + 0x29, 1)[0] == 12, str(vp.mu.mem_read(ram + VIEW + 0x29, 1)[0]))
    s.tap(7, after_ms=500)                            # Back: no new name
    flows.close_menu(s)
    leds.clear()
    for c in (0, 2):                                  # refresh the pads: trigs off and on again
        s.pad(0, c, hold_ms=40, after_ms=150)
        s.pad(0, c, hold_ms=40, after_ms=150)
    s.pad(0, 4, hold_ms=40, after_ms=150)             # step 5 off -> empty
    s.run_ms(300)
    check('trig pads now red (a0 08 04)', leds.get(0) == 'a00804' and leds.get(2) == 'a00804', f'{leds.get(0)} {leds.get(2)}')
    check('an empty step stays stock (000000)', leds.get(4) == '000000', str(leds.get(4)))
    # Randomize must override a folder colour for the preview only.
    rnd = d.ctrl + 0x160
    choose = link_symbol(a.ppf, 'cfw_rnd_step')
    vp.call_fn(choose, rnd, -40)
    vp.call_fn(choose, rnd, 9 + 10)
    pairs = vp.r32(d.sel + 4)
    vp.mu.mem_write(pairs, bytes([0, 0, 0, 1, 0, 2, 0, 3]))
    vp.w32(pairs + 0x800, 4)
    # Query the same two hooks as cfw_led_set for ordinary (unselected)
    # cells. Selected cells use the blue selection palette instead of red.
    folder = link_symbol(a.ppf, 'cfw_colors_pad')
    track = link_symbol(a.ppf, 'cfw_track_pad')
    tick = link_symbol(a.ppf, 'cfw_thin_tick')
    state = vp.call_fn(link_symbol(a.ppf, 'cfw_thin_state'))
    trig = {'playplus-1.3.0': 0x60078dac, 'play-1.6.0-rt': 0x600c3394, 'play-1.6.0-k66': 0x9dca4}[vp.profile['name']]
    dark = d.out_word
    vp.w32(dark, 0)
    def plain_row():
        vp.call_fn(tick, state, rnd)
        result = []
        for i in range(4):
            rgb = (vp.call_fn(folder, i) or trig) if d.is_on(0, i) else dark
            col = vp.call_fn(track, i, rgb) or rgb
            result.append(bytes(vp.mu.mem_read(col, 3)).hex())
        return result

    for name, want in [('Swap', ['00cbad', '000000'] * 2), ('Scatter', ['000000', '00cbad'] * 2)]:
        if name == 'Scatter':
            vp.call_fn(choose, rnd, 1)
        vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 1))
        actual = plain_row()
        check(name + ' overrides red only on the moved sample steps', actual == want, actual)
    vp.w32(rnd + 0x30, 0)
    actual = plain_row()
    check('zero restores the red sample pads and gaps', actual == ['a00804', '000000'] * 2, actual)
    vp.w32(pairs + 0x800, 0)
    # the top bar (chrome.c): a held trig's sample chip in its folder colour (Red = ff4a3d on screen)
    vp.inputs.pad(0, 0, 0)
    s.run_ms(400)
    shot = s.shot(os.path.join(out, 'colors_3_chip.png'))
    vp.inputs.pad(0, 0, 1)
    s.run_ms(200)
    from PIL import Image
    im = Image.open(shot).convert('RGB')
    px = im.getpixel((11 * im.width // 320, 11 * im.height // 240))
    check('top bar: the held trig\'s sample chip is its folder\'s Red', px[0] > 200 and px[1] < 110 and px[2] < 110, str(px))
    print(f'{sum(results)}/{len(results)} passed; screenshots in {out}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
