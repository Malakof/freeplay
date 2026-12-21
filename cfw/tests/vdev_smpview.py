#!/usr/bin/env python3
"""The home's SAMPLE key and the sample view (home.c, pages.c) on the virtual Play+ / Play RT / K66.

Boots with WAVs on the card, loads break120.wav into a new pool folder and break_st.wav into the same folder, places
four trigs on track 1, then checks:
  * Load Files reopens in the folder of the last Load Wav, on that file,
  * the home (the knob page with no view open) names the track's sample,
  * SAMPLE (the bottom key left of the screen) opens the sample view: its name large, its folder, the waveform,
  * the encoder steps the track's trigs through the folder (the next sample, and back), the view following,
  * playing: the view's playhead (amber) moves,
  * Back: the home again,
  * the home's LFO key (top left), a tap: Menu > LFO (opened by stock's own keys, pages.c open_lfo),
  * the Sample page, Shift + bottom key: Samples > View Sample Pool; leaving the pool, the Sample page again.

usage: vdev_smpview.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
"""
import argparse
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, make_wavs  # noqa: E402

BTN_TOP, BTN_BOT, BTN_BACK, BTN_PLAY, BTN_SHIFT = 0, 3, 7, 8, 10
PAGES_PTR = 0x80                 # cfw_state.pages (slice.h asserts it); struct pg: page at +4
PG_HOME, PG_SMPV, PG_SMPK = 10, 12, 13
WMODE_LFO = 5                    # cfw_view.wmode (cfw_ram + 0x08 + 0x29): Menu > LFO
SP_SAMPLE = 9
UI_AMBER = 0xffb02e
TRIGS = [0, 4, 8, 12]


def amber_x(dl):
    """x of the amber vertical lines (the playhead) in a display list"""
    out, on, line = [], False, False
    for i in range(len(dl) // 4):
        w = struct.unpack_from('<I', dl, 4 * i)[0]
        if w >> 24 == 0x04:
            on = (w & 0xffffff) == UI_AMBER
        elif w >> 24 == 0x1f:
            line = (w & 15) == 3
        elif w >> 30 == 1 and on and line:
            out.append(((w >> 15) & 0x7fff) / 16)
    return sorted(set(round(x) for x in out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'smpview')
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
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    import flows
    import hle
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    ram = vp.profile['cfw_ram']
    s.run_ms(200)

    def page():
        g = vp.r32(ram + PAGES_PTR)
        return vp.mu.mem_read(g + 4, 1)[0] if g else None

    def after(act):                                  # the texts drawn while act() runs (a view draws only on a change)
        vp.eve.cmd_log.clear()
        act()
        return d.texts()

    def name(t):                                     # the newest sample name drawn
        return ([x for x in t if x.startswith('break')] or [None])[-1]

    def samples():
        return [d.param(0, c, SP_SAMPLE) for c in TRIGS]

    # break120.wav into a new folder, break_st.wav into that folder too (Select Sample Folder: the first row)
    flows.load_samples(s, [0])
    # Load Files reopens in the folder of the last Load Wav, on that file (user, 2026-12-02: Back walks up on the way out)
    flows.open_menu(s)
    flows.enter_item(s, flows.MENU_SAMPLES)
    flows.enter_item(s, flows.SAMPLES_LOAD_FILES, after_ms=1000)
    br = vp.r32(vp.r32(d.listener + 8) + 0x08)                     # the browser screen (BR_PATH +0x6c, cursor +0x5c, names +0x68)
    cstr = lambda a: bytes(vp.mu.mem_read(a, 40)).split(bytes(1))[0].decode('latin1') if a else None   # noqa: E731
    path, row = cstr(vp.r32(br + 0x6c)), cstr(vp.r32(vp.r32(br + 0x68) + 4 * vp.r32(br + 0x5c)))
    check('Load Files reopens in the last Load Wav\'s folder, on its file', path == 'Samples' and row == 'break120.wav',
          f'{path!r} {row!r}')
    flows.close_menu(s)
    flows.load_into_folder(s, 2, 0)                  # break_st.wav (row 2) into the first folder
    s.run_ms(500)
    t = after(lambda: [s.pad(0, c, hold_ms=40, after_ms=60) for c in TRIGS] + [s.run_ms(500)])
    s0 = samples()
    check('home: the track\'s sample named', page() == PG_HOME and s0[0] is not None and s0.count(s0[0]) == 4
          and any(x.startswith('break') for x in t), f'page {page()} samples {s0} {t[-8:]}')
    s.shot(os.path.join(out, 'smpview_0_home.png'))
    # the screensaver over the home (its picture kept in the panel's slot cache, the saver's blank written there):
    # after the wake the home as it was, not the blank mixed into the kept picture
    import boards
    from PIL import Image
    ram, B = vp.profile['cfw_ram'], boards.of(vp)
    crop = lambda p: Image.open(p).convert('RGB').crop((0, 50, 640, 430)).tobytes()   # noqa: E731
    pre = crop(os.path.join(out, 'smpview_0_home.png'))
    vp.w32(ram + 0x50, vp.r32(B.sym('fw_millis')) - 125000)   # cfw_ram.screen last input: 125 s ago (Life after 2 min)
    s.run_ms(1500)
    up = vp.r32(ram + 0x5c) >> 31                              # kt_dropped SAVER_ON
    s.tap(8, after_ms=600)                                     # Play: only wakes it
    ws = [w for (w,) in struct.iter_unpack('<I', vp.eve.last_dl[:vp.eve.dl_ptr or 8192])]
    post = crop(s.shot(os.path.join(out, 'smpview_0_home_wake.png')))
    check('home: the screensaver, then a key: the home as before (not the saver\'s blank in its kept picture), '
          'contexts balanced', up and not vp.r32(ram + 0x5c) >> 31 and page() == PG_HOME and post == pre and
          ws.count(0x23000000) <= ws.count(0x22000000),
          f'up {up} page {page()} same {post == pre} save {ws.count(0x22000000)} restore {ws.count(0x23000000)}')

    t = after(lambda: s.tap(BTN_BOT, after_ms=400))  # SAMPLE
    name0 = name(t)
    check('SAMPLE: the sample view, its name and folder', page() == PG_SMPV and name0 is not None and len(t) >= 2,
          f'page {page()} {t[-8:]}')
    s.shot(os.path.join(out, 'smpview_1_view.png'))

    t = after(lambda: s.turn(1, after_ms=500))       # the folder's next sample
    s1 = samples()
    name1 = name(t)
    check('encoder: the trigs step to the folder\'s other sample, the view follows',
          s1[0] is not None and s1[0] != s0[0] and s1.count(s1[0]) == 4 and name1 and name1 != name0,
          f'{s0} -> {s1} {name0} -> {name1}')
    s.turn(-1, after_ms=500)
    check('encoder back: the first sample again', samples() == s0, f'{samples()} vs {s0}')

    hle.enable_audio(vp)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    ax = amber_x(vp.eve.last_dl or b'')
    s.run_ms(200)
    ax2 = amber_x(vp.eve.last_dl or b'')
    check('playing: the view\'s playhead moves', len(ax) >= 1 and len(ax2) >= 1 and ax2[0] != ax[0], f'{ax} {ax2}')
    s.shot(os.path.join(out, 'smpview_2_playing.png'))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=2300)

    s.tap(BTN_BACK, after_ms=400)
    check('Back: the home again', page() == PG_HOME, f'page {page()}')

    wmode = lambda: vp.mu.mem_read(ram + 0x08 + 0x29, 1)[0]   # noqa: E731
    s.tap(BTN_TOP, after_ms=1500)                    # LFO
    check('home LFO key: Menu > LFO opens', wmode() == WMODE_LFO, f'wmode {wmode()} page {page()}')
    flows.close_menu(s)
    s.run_ms(500)
    ui = vp.r32(d.listener + 8)
    cur = lambda: vp.r32(ui + (0x300 if vp.profile['name'].startswith('playplus') else 0x2fc))   # noqa: E731 UI_CUR_SCREEN
    s.touch(2)                                       # the Sample page (SAMPLE_KNOB)
    s.run_ms(500)
    p_smpk = page()
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(BTN_BOT, after_ms=300)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(1500)
    in_pool = cur() == vp.r32(ui + 0x08)             # UI_BROWSER_SCREEN: View Sample Pool uses it
    check('Sample page: Shift + bottom key opens View Sample Pool', p_smpk == PG_SMPK and in_pool,
          f'page {p_smpk} pool {in_pool}')
    s.tap(BTN_BACK, after_ms=2500)                   # out of the pool: FreePlay backs out of the menu, the Sample page again
    check('... leaving the pool: the Sample page again', page() == PG_SMPK and cur() != vp.r32(ui + 0x08),
          f'page {page()}')
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
