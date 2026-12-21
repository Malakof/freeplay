#!/usr/bin/env python3
"""The file browser in the new look (browser.c): Menu > Samples > Load Files shows our list (view mode 11) with the
folder's rows (".." and the WAVs), the cursor follows the encoder, Back gives the stock screen back.
Boots once with the test WAVs on the virtual card (snapshot under $VPLAY_DIR/browser).

usage: vdev_browser.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)"""
import argparse
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(TOP, 'cfw', 'vdev')]
from vdev_sliceview import BOOT_MS, WAVES, make_wavs  # noqa: E402
import sdcard  # noqa: E402

VIEW = 0x08
WMODE_BROWSER = 11


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-' + str(os.getuid())), 'browser')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    out = a.out or os.path.join(work, 'shots')
    os.makedirs(out, exist_ok=True)
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    h = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:12]
    snap = os.path.join(work, f'{h}.browser.snap')  # per image: a rebuilt one needs its own boot
    if not os.path.exists(snap):
        import stage
        print('booting with WAVs and fonts (one-off) ...', flush=True)
        files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
        files['/Samples/Drums/kick.wav'] = open(os.path.join(wavdir, WAVES[0]), 'rb').read()  # a subfolder
        files['/.Trashes/._kick.wav'] = b'\0' * 64  # a hidden folder on top of the card's root (a Mac's): not ".."
        stage.stage(a.ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    from vdev_slice import Device
    import flows
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    ram = vp.profile['cfw_ram']
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    def wmode():
        return vp.mu.mem_read(ram + VIEW + 0x29, 1)[0]

    def texts():
        t = d.texts()
        return [x for i, x in enumerate(t) if x not in t[:i]]

    s.run_ms(200)
    flows.open_menu(s)
    flows.enter_item(s, flows.MENU_SAMPLES)
    img, mp = 'k66' if os.environ.get('VPLAY_PROFILE') == 'play-1.6.0-k66' else 'rt1062', {}
    for n in ('link.map', f'link_{img}.map'):
        f = os.path.join(os.path.dirname(os.path.abspath(a.ppf)), n)
        for ln in open(f) if os.path.exists(f) else ():
            p = ln.split()
            if len(p) == 2 and p[0].startswith('0x'):
                mp[p[1]] = int(p[0], 16)
    fr, bad = mp['cfw_first_row'] | 1, []
    for rows_ in (5, 7, 8):
        for n in range(0, 21):
            for cur in range(0, n + 1):
                f = vp.call_fn(fr, n, cur, rows_)
                if f > max(0, n - rows_) or (cur < n and not f <= cur < f + rows_) or (cur >= n and f):
                    bad.append((rows_, n, cur, f))
    check('list scrolling (cfw_first_row): the cursor row shown, no row past the end (5, 7 and 8 rows)', not bad,
          str(bad[:6]))
    vp.eve.cmd_log.clear()
    flows.enter_item(s, flows.SAMPLES_LOAD_FILES, after_ms=1500)
    t = texts()
    check('Load Files: our list is up', wmode() == WMODE_BROWSER, f'wmode {wmode()}')
    check('rows: "..", the three WAVs, the path', all(x in t for x in ('..', *WAVES)) and any('Samples' in x for x in t),
          str(t[:12]))
    s.shot(os.path.join(out, 'browser_1_samples.png'))
    vp.eve.cmd_log.clear()
    s.turn(2, after_ms=500)
    check('the cursor moves (encoder +2): still our list', wmode() == WMODE_BROWSER)
    s.shot(os.path.join(out, 'browser_2_cursor.png'))
    br = vp.r32(vp.r32(d.listener + 8) + 8)

    def rows():
        nm, n = vp.r32(br + 0x68), vp.r32(br + 0x60)
        return [bytes(vp.mu.mem_read(vp.r32(nm + 4 * i), 32)).split(b'\0')[0].decode('latin-1') for i in range(min(n, 16))]

    def cursor():
        return vp.r32(br + 0x5c)
    r = rows()
    check('the subfolder is listed', '/Drums' in r, str(r))
    if '/Drums' in r:
        s.turn(r.index('/Drums') - cursor(), after_ms=300)
        s.tap(0, after_ms=1200)                       # top key on a folder: open it
        r2 = rows()
        check('top key on a folder opens it', 'kick.wav' in r2, str(r2))
        s.tap(3, after_ms=1200)                       # bottom key: up, landing on Drums
        r3 = rows()
        check('bottom key: up a folder, the cursor on the folder left', '/Drums' in r3 and cursor() == r3.index('/Drums'),
              f'{r3} cursor {cursor()}')
        s.turn(r3.index('/Drums') - cursor(), after_ms=300)
        s.tap(0, after_ms=1200)
        s.tap(7, after_ms=1200)                       # Back inside a folder: up, not out
        check('Back inside a folder goes up, the browser stays', wmode() == WMODE_BROWSER and '/Drums' in rows(), str(rows()))
        s.shot(os.path.join(out, 'browser_3_up.png'))
        # favourites (batch 37): Shift + top key stars the row; listed again, it comes right after ".."
        rf = rows()
        fv = WAVES[-1]
        s.turn(rf.index(fv) - cursor(), after_ms=300)
        vp.inputs.button(10, 0), s.run_ms(150)
        s.tap(0, after_ms=500)
        vp.inputs.button(10, 1), s.run_ms(400)
        same = rows() == rf and cursor() == rf.index(fv)
        s.turn(rows().index('/Drums') - cursor(), after_ms=300)
        s.tap(0, after_ms=1200)
        s.tap(3, after_ms=1200)                       # listed again
        rg = rows()
        check('favourite: Shift + top key stars it, listed again it is right after ".." (the cursor on Drums)',
              same and len(rg) > 1 and rg[1] == fv and rg[cursor()] == '/Drums', f'{same} {rg} cursor {cursor()}')
        s.shot(os.path.join(out, 'browser_4_favourite.png'))
        # the Favourites folder (batch 43): the first list's own row above stock's, its list, a click goes to the row
        for _ in range(4):
            if rows() and rows()[0] == '/..':
                s.tap(3, after_ms=1200)                # up to the first list
        top_path = bytes(vp.mu.mem_read(vp.r32(br + 0x6c), 40)).split(b'\0')[0]
        vp.eve.cmd_log.clear()
        s.turn(-cursor() - 1, after_ms=400)            # past the first row: our Favourites row
        t = texts()
        check('first list: a Favourites row on top (turned up onto it)', 'Favourites' in t, str(t))
        vp.eve.cmd_log.clear()
        s.tap(6, after_ms=400)                         # click: its list
        t = texts()
        check('click: the Favourites list with the starred row', fv in t and '..' in t, str(t))
        check('its path in the top bar', 'SD/Favourites' in t, str(t))
        amber = [w for (w,) in struct.iter_unpack('<I', vp.eve.last_dl[:vp.eve.dl_ptr or 8192])
                 if w == (0x04 << 24 | 0xffb02e)]   # COLOR_RGB(UI_AMBER): the star of a row the cursor is not on
        check('the Favourites list: its row starred (the list at its top too)', len(amber) > 0, str(len(amber)))
        s.shot(os.path.join(out, 'browser_4_favlist.png'))
        s.turn(1, after_ms=300)
        s.tap(6, after_ms=1500)                        # click the favourite: the browser goes there
        rh = rows()
        check('a click on a favourite: its folder, the cursor on it', rh and rh[0] == '/..' and rh[cursor()] == fv,
              f'{rh} cursor {cursor()} top path {top_path} favs {sdcard.read_file(vp.card.path, "/FreePlay/favorites")}')
        s.shot(os.path.join(out, 'browser_5_favfolder.png'))
        # the name keyboard: a file, Load Wav, <Add New Folder> -> our keyboard (view mode 12)
        r4 = rows()
        s.turn(r4.index(WAVES[0]) - cursor(), after_ms=300)
        vp.eve.cmd_log.clear()
        s.tap(9, after_ms=900)                        # Load Wav -> Select Sample Folder (the sub-list)
        t = texts()
        check('Select Sample Folder: in the new look, the file rows gone', wmode() == WMODE_BROWSER and '+ New Folder' in t and WAVES[0] not in t,
              f'wmode {wmode()} {t[:14]}')
        s.shot(os.path.join(out, 'browser_4_folder.png'))
        vp.eve.cmd_log.clear()
        s.tap(0, after_ms=1200)
        t = texts()
        check('Add New Folder: our keyboard is up with the name', wmode() == 12 and 'New Folder' in t and 'space' in t,
              f'wmode {wmode()} {t[:14]}')
        s.turn(3, after_ms=400)
        s.shot(os.path.join(out, 'keyboard_1.png'))
        s.tap(3, after_ms=400)                        # Caps Lock (stock): the letters in capitals
        s.shot(os.path.join(out, 'keyboard_2_caps.png'))
        s.tap(7, after_ms=800)                        # cancel: the folder list
        s.tap(7, after_ms=800)                        # the browser again
    for _ in range(3):                                # Back: up to the card's root, then stock leaves
        if wmode() != WMODE_BROWSER:
            break
        s.tap(7, after_ms=1200)
    check('Back at the top folder leaves the browser (its first row the hidden "/.Trashes")', wmode() != WMODE_BROWSER,
          f'wmode {wmode()}')
    flows.close_menu(s)
    s.run_ms(500)
    # File > Open Project (hardware 2026-11-23: after the save question the project list never came)
    flows.close_menu(s) if hasattr(flows, 'close_menu') else None
    s.run_ms(500)
    flows.open_menu(s)
    flows.enter_item(s, 0, after_ms=600)              # File
    vp.eve.cmd_log.clear()
    flows.enter_item(s, 1, after_ms=1500)             # Open Project
    t1 = texts()
    s.shot(os.path.join(out, 'open_1.png'))
    vp.eve.cmd_log.clear()
    s.tap(3, after_ms=1500)                           # No (if asked)
    t2 = texts()
    s.shot(os.path.join(out, 'open_2_list.png'))
    check('Open Project: the list in the new look (dialog view, our rows)', wmode() == 9 and 'Projects' in t2 and 'Samples' in t2,
          f'wmode {wmode()} {t2[:8]}')
    vp.eve.cmd_log.clear()
    s.turn(1, after_ms=400)
    check('Open Project: the cursor moves, the list stays ours', wmode() == 9 and 'Projects' in texts(), f'wmode {wmode()}')
    s.shot(os.path.join(out, 'open_3_cursor.png'))
    print(f'{sum(results)}/{len(results)} passed; screenshots in {out}')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
