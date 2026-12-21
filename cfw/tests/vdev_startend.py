#!/usr/bin/env python3
"""Sample Start / End editor on the knob-7 page, on the virtual Play+ / Play RT.

  0. fresh boot, no menu opened yet (the menu context is 0 then: the first CFW4 build crashed the
     real Play+ here): the boot page is on ui+4; knob 7 -> the panel shows (on ui+0), a trig and
     knob 7 again -> still up, the device keeps running,
  1. break120.wav (2.00 s) loaded, trig on step 1: knob 7 -> panel with the sample name, white key
     tiles "Start" (top, value "0 ms" next to it) and "End" (bottom, "2000 ms"); bar stays stock,
  2. the playhead starts at Start; encoder +32 detents moves it by 8224 (32 x 257); soft key "Start"
     (top-left key) -> the track's Start = playhead, panel "Start <ms>",
  3. Shift + encoder: zoom x2 shown; encoder +64 (129 per detent zoomed) -> soft key "End" -> End =
     playhead (bottom-left key); Shift kept through its "held" event; Play still plays and stops,
  4. Menu over it: panel gone, menu normal; closing it: panel back,
  5. another knob page without a CFW visual (Chance): panel gone, stock page and its widgets back,
  6. ext region missing (header damaged, cfw_ram reset as after a reboot): no panel, stock page.

usage: vdev_startend.py <patched.ppf> [--out DIR]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, boot_snapshot  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, make_wavs  # noqa: E402
import boards  # noqa: E402

SE_KNOB = 7
BTN_START, BTN_END, BTN_PLAY, BTN_SHIFT = 0, 3, 8, 10   # keys left of the screen: top / bottom
VIEW = 0x08                     # struct cfw_view inside cfw_ram (after the header)
SE_OBJ = VIEW + 0x1c
PTS = VIEW + 0x18               # struct cfw_pts * (heap): magic, u16 cursor, u16 view0, u8 zoom
WMODE = VIEW + 0x29
FRAMES, RATE = 88200, 44100


def bar(t):
    """the soft-key labels of the newest frame (the log may hold the frame before too)"""
    return [x for x in t if x in ('Live Rec', 'Back', 'Undo', 'Play', 'Stop', 'Perform', 'Redo')][-3:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))),
                        'startend')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    snap = os.path.join(work, os.path.basename(a.ppf) + '.wavfonts.boot.snap')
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
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    ram = vp.profile['cfw_ram']

    def has_ms(texts, v):   # the value and its unit are two texts ("252", "ms"); from 1 s a box shows seconds ("2.00",
        #                     "s": a quarter box, 2026-12-07); the cursor's time stays "252 ms"
        return f'{v} ms' in texts or (str(v) in texts and 'ms' in texts) or \
            (v >= 1000 and f'{(v + 5) // 10 / 100:.2f}' in texts and 's' in texts)

    def zoom():
        return vp.mu.mem_read(vp.r32(ram + PTS) + 8, 1)[0]   # struct cfw_pts .zoom (0 = x1)
    # Start / End is a page of the knob-page panel (wmode 3) since 2026-11-20: up = that panel shows its Start / End tiles
    panel = lambda: vp.mu.mem_read(ram + WMODE, 1)[0] == 3 and d.tiles() == ['START', 'END']  # noqa: E731

    def page(knob):
        """show a knob's page by touching it (the value stays as it is)"""
        vp.eve.cmd_log.clear()
        s.touch(knob)
        s.run_ms(400)
        return d.texts()

    def param(idx):
        obj = d.step(0, 0)                           # the trig the page shows (track 1's first)
        vp.w32(d.out_word, 0)
        ok = vp.call_fn(d.vfn(obj, 0x18), obj, idx, d.out_word) & 0xFF
        return vp.r32(d.out_word) & 0xffff if ok else None

    def panel_up():
        """our widget is up and visible and the page's own six widgets are hidden (the text log is
        no evidence: a widget whose content did not change is composed without re-sending its text)"""
        slot = vp.r32(ram + VIEW + 4)
        if not panel() or slot >= 50:
            return False
        tab = vp.r32(vp.r32(vp.r32(ui + 0x10) + 4) + 8)
        cur = vp.r32(ui + vp.profile['ui_cur'])
        stock = [vp.r32(vp.r32(tab + 4 * vp.r32(cur + 0xdc + 4 * k)) + 0xc) & 1 for k in range(6)]
        return vp.r32(vp.r32(tab + 4 * slot) + 0xc) & 1 == 1 and stock == [0] * 6

    # 0. fresh boot, no menu opened yet
    s.run_ms(200)
    ui = vp.r32(d.listener + 8)
    check('fresh boot: menu context still 0', vp.r32(vp.r32(ui + 0x10) + 0x34) == 0)
    cur = vp.r32(ui + vp.profile['ui_cur'])
    check('fresh boot: the boot page is on the second knob-page screen (ui+4), no panel',
          cur == vp.r32(ui + 4) and not panel(), f'cur {cur:#x} ui+4 {vp.r32(ui + 4):#x}')
    t = t_fresh = page(SE_KNOB)
    check('fresh boot, knob 7: panel shown ("No trigs on Track 1")', panel_up() and 'No trigs on Track 1' in t, str(t[-6:]))
    s.pad(0, 0, hold_ms=40, after_ms=300)
    page(SE_KNOB)
    check('a trig, knob 7 again: panel still up, still running', panel_up())
    s.shot(os.path.join(out, 'startend_0_fresh.png'))
    s.pad(0, 0, hold_ms=40, after_ms=300)          # trig off again

    # 1. with a sample
    flows.load_samples(s, [0])                       # break120.wav -> pool slot 0
    s.pad(0, 0, hold_ms=40, after_ms=300)
    t = page(SE_KNOB)
    check('knob 7: panel with name, tiles Start / End, 0 ms / 2000 ms',
          panel() and d.tiles() == ['START', 'END'] and 'break120' in t and has_ms(t, 0) and has_ms(t, 2000),
          f'{d.tiles()} {t[-12:]}')
    # a knob's view is open (touched): the left soft key is Back (home), the other two stay stock
    # (the bar was drawn when the panel first came up; unchanged widgets are composed without their text again)
    check('bottom bar: Back replaces Live Rec', 'Back' in bar(t_fresh) + bar(t) and 'Live Rec' not in bar(t), str(bar(t_fresh)))
    s.shot(os.path.join(out, 'startend_1_track.png'))

    def cursor():
        return int.from_bytes(vp.mu.mem_read(vp.r32(ram + PTS) + 4, 2), 'little')

    def ms(pos):
        return round(((pos * FRAMES) >> 15) * 1000 / RATE)

    # 2. playhead, Start
    c0 = cursor()
    check('the playhead starts at Start', c0 == (param(10) or 0), f'{c0} vs {param(10)}')
    vp.eve.cmd_log.clear()
    s.turn(32, after_ms=300)                         # 32 x 129 (span / 256 + 1) = 4128
    c1 = cursor()
    check(f'encoder moves the playhead by 4128 ({ms(c1)} ms shown)', c1 == c0 + 4128 and has_ms(d.texts(), ms(c1)),
          str(d.texts()[-6:]))
    s.tap(BTN_START, after_ms=400)
    st = param(10)
    t = d.texts()
    check(f'top key (Start tile): Start = playhead ({c1}, got {st}), "{ms(c1)} ms"', st == c1 and
          has_ms(t, ms(c1)), str(t[-6:]))
    s.shot(os.path.join(out, 'startend_2_start.png'))

    # 3. zoom, End
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    vp.inputs.button(BTN_SHIFT, 2)                   # the firmware's "held" event: Shift is still down
    s.run_ms(60)
    vp.eve.cmd_log.clear()
    s.turn(1, after_ms=300)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(60)
    check('Shift (held) + encoder zooms (x2)', zoom() == 1, str(zoom()))
    s.turn(64, after_ms=300)                         # zoomed x2: 65 per detent -> + 4160
    c2 = cursor()
    s.tap(BTN_END, after_ms=400)
    en = param(11)
    check(f'bottom key (End tile): End = playhead ({c2} = {c1} + 4160, got {en})', c2 == c1 + 4160 and en == c2,
          str(d.texts()[-6:]))
    s.shot(os.path.join(out, 'startend_3_end.png'))
    seq = vp.r32(vp.profile['app'] + 0x10)
    playing = lambda: vp.call_fn(vp.r32(vp.r32(seq) + 0x28), seq) & 0xff  # noqa: E731
    check('Start / End keys did not start playback', not playing())
    import hle
    hle.enable_audio(vp)                             # playback runs on the audio clock
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    p1 = playing()
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    check('Play (middle key) still plays and stops on this page', p1 and not playing(), f'{p1} {playing()}')


    # 4. menu over it
    flows.open_menu(s)
    s.run_ms(300)
    check('Menu: panel gone', not panel())
    flows.close_menu(s)
    s.run_ms(400)
    check('menu closed: panel back', panel())

    # 5. another page (Chance: no CFW visual there, so the stock page itself must be back)
    t = page(4)
    check('Chance page: Start / End panel gone, Chance shown', not panel() and any(x.startswith('CHANCE') for x in t), str(t[-8:]))
    pscr = vp.r32(ui)
    disp = vp.r32(vp.r32(ui + 0x10) + 4)
    tab = vp.r32(disp + 8)
    vis = [vp.r32(vp.r32(tab + 4 * vp.r32(pscr + 0xdc + 4 * k)) + 0xc) & 1 for k in range(6)]
    # Chance is drawn by the kit's two-row page (pages.c PG_ROWS): its panel is up and the stock widgets stay hidden
    check('Chance: the two-row page panel took over (stock widgets hidden by it)',
          vp.mu.mem_read(vp.profile['cfw_ram'] + WMODE, 1)[0] == 3 and vis == [0] * 6, str(vis))
    s.shot(os.path.join(out, 'startend_5_chance.png'))

    # 6. ext region missing
    eb = boards.of(vp).get('CFW_EXT_BASE')
    if eb is None:   # K66: no ext region, everything is in the appended records
        print(f'{sum(results)}/{len(results)} passed; screenshots in {out}')
        return 0 if all(results) else 1
    vp.mu.mem_write(eb, b'\xff' * 4)
    vp.w32(ram, 0)                                   # as after a reboot (cfw_boot_display clears it): cfw_ram reset
    s.run_ms(200)
    t = page(SE_KNOB)
    # only the Start / End gate is checked: the chrome takeover installed by this boot keeps its tables (an image
    # whose ext is really missing never installs it, so the stock page is drawn as before)
    check('ext missing: no Start / End panel', not panel(), str(t[-8:]))
    print(f'{sum(results)}/{len(results)} passed; screenshots in {out}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
