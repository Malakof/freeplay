#!/usr/bin/env python3
"""FreePlay's fonts on the display chip (ui.c, bmp.c, inflate.c) and the start-up check (debug.c) on the virtual Play+ /
Play RT / K66. Everything is in the image: the card needs no files (2026-12-15).

Boots twice (one-off snapshots):
  * an empty card: Inter (cfw/fonts/fonts.bin's image, from its compressed copy in flash) at RAM_G 0xE0000.., handles
    2..5 registered, stock's five fonts at their RAM_G blocks byte for byte as stock's own upload puts them (their
    bodies sent from compressed copies, the flash holding FreePlay code), the kit state 1, copied once; no
    /FreePlay/status.txt (nothing to report); a lost RAM_G (a chip reset) copies Inter again; bad data in its copy:
    state 2, stock fonts stand in and the page still draws
  * a card from an earlier install (fonts.bin, the SD modules, an earlier report): the files are not read, the report is
    brought up to date ("fonts: on the display (copies: 1)", no other line)
Screenshots: <out>/uikit_{empty,old,bad}.png

usage: vdev_uikit.py <patched.ppf> [--out DIR]   (exit status 0 = all pass)
"""
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, HERE)
from vdev_sliceview import BOOT_MS, link_symbol  # noqa: E402
import boards  # noqa: E402

FONTS_BIN = os.path.join(TOP, 'cfw', 'fonts', 'fonts.bin')  # (mkfont.py; build.py puts its compressed copy in the image)
FONT_BASE = 0xE0000
UI_FONTS, UI_LOADS = 12, 14  # struct cfw_ui: fonts (0 / 1 there / 2 bad data), font_loads
OLD = {'/FreePlay/fonts.bin': open(FONTS_BIN, 'rb').read(), '/FreePlay/rt.mod': b'\xa5' * 4096,
       '/FreePlay/rt2.mod': b'\x5a' * 4096, '/FreePlay/k66.mod': b'\x3c' * 4096,
       '/FreePlay/status.txt': b'FreePlay card check, build 31234567\nfonts.bin: not loaded (no file)\n'}
TARGET = {'play-1.6.0-rt': ('play-1.6.0', 'rt1062'), 'play-1.6.0-k66': ('play-1.6.0-k66', 'k66')}


def stock_fonts(profile):
    """[(handle, RAM_G block, stock bytes)] x 5: the font table of the board's stock image (target.json fonts.table)"""
    from ppf import PPF
    tname, iname = TARGET.get(profile, ('playplus-1.3.0', None))
    t = json.load(open(os.path.join(TOP, 'cfw', 'targets', tname, 'target.json')))
    img = next(i for i in t['images'] if i['name'] == iname) if iname else t['images'][0]
    stock, tab = PPF(os.path.join(TOP, t['input'])), int(img['fonts']['table'], 16)
    out = []
    for i in range(5):
        src, ln, handle, metric = struct.unpack('<4I', bytes(stock.read(tab + 0x1c * i, 16)))
        out.append((handle, metric, bytes(stock.read(src, ln))))
    return out


def boot(ppf, work, tag):
    import stage
    snap = os.path.join(work, os.path.basename(ppf) + f'.{tag}.snap')
    if not os.path.exists(snap):
        print(f'booting ({tag} card, one-off) ...', flush=True)
        stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True,
                    sd_files=dict(OLD) if tag == 'old' else None)
    return snap


def run(ppf, snap, tag, out, check):
    import flows
    import sdcard
    from session import Session
    s = Session(snap, ppf=ppf)
    vp, e = s.vp, s.vp.eve
    b = boards.of(vp)
    ui_ram = b.sym('cfw_ui_ram')
    texts = []
    orig = e.text
    e.text = lambda x, y, font, opts, t: (texts.append((y, x, font, t)), orig(x, y, font, opts, t))[1]
    setfont, memwrites, memcpy_dst = [], [], []
    orig_log = e.log

    def log(name, args):
        if name == 'SETFONT2':
            setfont.append(tuple(args[:3]))
        elif name == 'MEMWRITE':
            memwrites.append(args[0])
        elif name == 'MEMCPY':
            memcpy_dst.append(args[0])
        return orig_log(name, args)
    e.log = log
    e.max_log = 10 ** 7
    s.run_ms(300)
    texts.clear()
    s.touch(6, after_ms=500)                    # a knob page: drawn by the kit (ui_begin)
    s.shot(os.path.join(out, f'uikit_{tag}.png'))
    kit = lambda: vp.mu.mem_read(ui_ram, 16)  # noqa: E731
    st = sdcard.read_file(vp.card.path, '/FreePlay/status.txt')
    st = st.decode('latin-1') if st else ''
    blob = open(FONTS_BIN, 'rb').read()
    size, count = struct.unpack_from('<2I', blob, 8)
    hdr = 16 + 16 * count
    check(f'{tag}: kit state = on the display (1), copied once', kit()[UI_FONTS] == 1 and kit()[UI_LOADS] == 1,
          f'state {kit()[UI_FONTS]}, copies {kit()[UI_LOADS]}')
    check(f'{tag}: RAM_G 0xE0000.. holds fonts.bin\'s image byte for byte',
          bytes(e.mem[FONT_BASE:FONT_BASE + size]) == blob[hdr:hdr + size])
    handles = sorted({a[0] for a in setfont})
    check(f'{tag}: handles 2..5 registered with CMD_SETFONT2', handles == [2, 3, 4, 5], str(handles))
    bad = [h for h, m, raw in stock_fonts(vp.profile['name']) if bytes(e.mem[m:m + len(raw)]) != raw]
    check(f'{tag}: stock\'s five fonts in RAM_G byte for byte as stock uploads them', not bad, f'differ: {bad}')
    if tag == 'empty':
        check('empty: no /FreePlay/status.txt (nothing to report)', not st, st)
    else:
        check('old: the earlier report brought up to date: "fonts: on the display (copies: 1)", nothing else',
              st.startswith('FreePlay start-up check, build ') and st.split('\n', 1)[1] == 'fonts: on the display (copies: 1)\n',
              repr(st))
        same = [n for n, d in OLD.items() if n != '/FreePlay/status.txt' and sdcard.read_file(vp.card.path, n) != d]
        check('old: the earlier install\'s files left as they were (never read)', not same, str(same))
    check(f'{tag}: the knob page draws', texts, '')
    # copied once per chip reset; redraws never copy them again (the board's EVE read finds them)
    loads = len(memwrites)
    for k in (1, 11, 6):                        # knob pages, then the menu: their widget caches
        s.touch(k, after_ms=300)
    flows.open_menu(s)
    s.tap(7, after_ms=300)
    check(f'{tag}: never copied again on redraws (the board\'s EVE read works)',
          len(memwrites) == loads, f'{loads} MEMWRITEs after the first page, {len(memwrites)} after 4 redraws')
    bad = sorted({hex(a) for a in memcpy_dst if FONT_BASE <= a < 0x100000})
    check(f'{tag}: no display-list cache copied into the font area 0xE0000.. ({len(memcpy_dst)} copies, '
          f'highest {max(memcpy_dst):#x})' if memcpy_dst else f'{tag}: display-list caches', not bad and memcpy_dst, str(bad))
    if tag != 'empty':
        return
    metric = struct.unpack_from('<I', blob, 16 + 4)[0]  # (entry 0's metric block: ui.c chip_has_fonts reads its word 36)
    flows.close_menu(s)
    e.mem[metric + 144:metric + 148] = b'\0' * 4  # the chip lost RAM_G (a reset): the next page copies Inter again
    s.touch(1, after_ms=500)
    check('empty: a lost RAM_G: Inter copied again (copies 2), byte for byte',
          kit()[UI_FONTS] == 1 and kit()[UI_LOADS] == 2 and
          bytes(e.mem[FONT_BASE:FONT_BASE + size]) == blob[hdr:hdr + size], f'state {kit()[UI_FONTS]}, copies {kit()[UI_LOADS]}')
    z = link_symbol(ppf, 'cfw_inter_z')
    vp.mu.mem_write(z, b'\xff' * 16)            # bad data (a reserved block type first): inflate.c gives up
    e.mem[metric + 144:metric + 148] = b'\0' * 4
    texts.clear()
    s.touch(6, after_ms=500)
    s.shot(os.path.join(out, 'uikit_bad.png'))
    fonts = sorted({f for _, _, f, _ in texts})
    check('empty: bad data in Inter\'s copy: kit state 2, copies still 2, the page draws in stock fonts',
          kit()[UI_FONTS] == 2 and kit()[UI_LOADS] == 2 and texts and all(f < 2 or f > 5 for f in fonts),
          f'state {kit()[UI_FONTS]}, copies {kit()[UI_LOADS]}, fonts {fonts}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    a = ap.parse_args()
    base = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    out = a.out or os.path.join(base, 'uikit', 'shots')
    os.makedirs(out, exist_ok=True)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    for tag in ('empty', 'old'):
        work = os.path.join(base, 'uikit', tag)   # its own card image
        os.makedirs(work, exist_ok=True)
        os.environ['VPLAY_DIR'] = work
        run(a.ppf, boot(a.ppf, work, tag), tag, out, check)
    print(f'{sum(results)}/{len(results)} passed; screenshots in {out}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
