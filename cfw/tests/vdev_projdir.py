#!/usr/bin/env python3
"""Save Project's folder on the virtual Play+ / Play RT / Play K66 (D-R1, hooks.c cfw_proj_dir).

Stock saves a new project into the Open Project list's folder, and the list's "/.." row can move it above /Projects:
a later save went to the card's root. FreePlay keeps a new project under /Projects; the list itself is stock's.
  1. a new project saved (File > Save Project, Auto Name) -> under /Projects
  2. File > Open Project of that project; then the list's "/.." (the list moves to the card's root, as stock), Back;
     an edit and Save Project -> saved in place (its files change, no new folder anywhere)
  2b. an edit in it, Open Project again: the save question (the 2nd time too), No: the list (K66 tester, 2026-12-17)
  3. File > New Project; Open Project (the list still at the root, as stock), Back; Save Project, Auto Name -> under
     /Projects, nothing at the root

usage: vdev_projdir.py <image.ppf> [--snap BOOT.snap] [--out DIR]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))

from vdev_slice import BOOT_MS, Device  # noqa: E402

# the Open Project list's folder (stock's file list object + 0x20; its screen is 0x28 below): RAM per board
FOLDER = {'playplus-1.3.0': 0x2003c1f8, 'play-1.6.0-rt': 0x200289b0, 'play-1.6.0-k66': 0x2001ade0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--snap')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))),
                        'projdir')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work          # own card image
    sha = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:10]
    snap = a.snap or os.path.join(work, f'{os.path.basename(a.ppf)}.{sha}.boot.snap')
    if not os.path.exists(snap):
        import stage
        print(f'booting {os.path.basename(a.ppf)} (one-off, a few minutes) ...', flush=True)
        stage.stage(a.ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files={})
    card, boot_card = os.path.join(work, 'sd.img'), snap + '.sd.img'   # each run from the card as it booted (an
    if not os.path.exists(boot_card):                                  # earlier run's projects stay on it)
        shutil.copy(card, boot_card)
    shutil.copy(boot_card, card)
    out = a.out or os.path.join(work, 'shots')
    os.makedirs(out, exist_ok=True)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    import flows
    import pyfat
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    folder_at = FOLDER[vp.profile['name']]
    scr = folder_at - 0x28                   # stock's Open Project screen: + 4 its list view (+0x34 cursor,
    folder = lambda: bytes(vp.mu.mem_read(folder_at, 64)).split(b'\0')[0].decode('latin1')  # +0x38 rows, +0x58 names)

    def rows():
        q = vp.r32(scr + 4)
        arr = vp.r32(q + 0x58)
        return vp.r32(q + 0x34), [bytes(vp.mu.mem_read(vp.r32(arr + 4 * i), 40)).split(b'\0')[0].decode('latin1')
                                  for i in range(min(vp.r32(q + 0x38), 40))]

    def tree(top):
        """{path: bytes} of every file under top, and the folders right in / and /Projects"""
        fs, files = pyfat.Fat32(vp.card.path), {}

        def walk(dn):
            for n, at, _ in fs.listdir(dn):
                if n not in ('.', '..'):
                    p = dn.rstrip('/') + '/' + n
                    if at & pyfat.ATTR_DIR:
                        walk(p)
                    else:
                        files[p] = fs.read_file(p)
        try:
            dirs = lambda p: {n for n, at, _ in fs.listdir(p) if at & pyfat.ATTR_DIR and n not in ('.', '..')}
            if top:
                walk(top)
            return files, dirs('/'), dirs('/Projects')
        finally:
            fs.close()

    def file_menu(item, after_ms=1500):
        flows.close_menu(s)
        s.run_ms(500)
        flows.open_menu(s)
        flows.enter_item(s, 0, after_ms=600)          # File
        vp.eve.cmd_log.clear()
        flows.enter_item(s, item, after_ms=after_ms)  # 0 New, 1 Open, 2 Save Project

    def save_new(tag):
        file_menu(2)
        for k in (9, 9, 0):                           # (the name screen) Auto Name, again, confirm
            s.tap(k, after_ms=1200)
        s.run_ms(20000)
        s.shot(os.path.join(out, f'projdir_{tag}_saved.png'))

    def back_out():
        for _ in range(3):
            s.tap(flows.BTN_BACK, after_ms=600)
        flows.close_menu(s)
        s.run_ms(800)

    def up_and_back(tag):
        """Open Project, the list's "/.." row (the card's root, as stock), Back out of the menu"""
        file_menu(1)
        cur, names = rows()
        at = folder()
        check(f'{tag}: Open Project lists /Projects with its "/.." row (stock)', at == '/Projects' and names[:1] == ['/..'],
              f'{at} {names[:4]}')
        s.turn(-cur, after_ms=300)
        s.tap(flows.BTN_ENTER, after_ms=1000)
        s.shot(os.path.join(out, f'projdir_{tag}_root.png'))
        cur, names = rows()
        check(f'{tag}: "/.." moves the list to the card\'s root (stock)', folder() == '/' and '/Projects' in names and
              '/Samples' in names, f'{folder()} {names[:6]}')
        back_out()

    s.run_ms(300)
    _, root0, proj0 = tree(None)
    # 1. a new project: under /Projects
    save_new('1')
    _, root1, proj1 = tree(None)
    new1 = proj1 - proj0
    check('1: a new project saves under /Projects', len(new1) == 1 and root1 == root0, f'new {new1}, root {root1 - root0}')
    name = next(iter(new1), None)
    # 2. Open Project of it; "/..", Back; an edit; Save Project: in place
    file_menu(1)
    cur, names = rows()
    k = names.index('/' + name) if name and '/' + name in names else None
    if k is not None:
        s.turn(k - cur, after_ms=400)
        s.tap(9, after_ms=1500)                      # Open (the right soft key)
        s.run_ms(15000)
    check('2: Open Project opens it', k is not None, str(names))
    up_and_back('2')
    files2, _, _ = tree(f'/Projects/{name}' if name else None)
    s.pad(0, 3, hold_ms=40, after_ms=300)            # an edit: a trig on track 1, step 4
    file_menu(2, after_ms=400)                       # Save Project (an existing one: no name screen)
    s.run_ms(20000)
    s.shot(os.path.join(out, 'projdir_2_saved.png'))
    files3, root3, proj3 = tree(f'/Projects/{name}' if name else None)
    changed = sorted(p for p in files3 if files2.get(p) != files3[p])
    check('2: Save Project of the opened project saves in place', changed and root3 == root0 and proj3 == proj1,
          f'changed {changed}, root {root3 - root0}, /Projects {proj3 - proj1}')
    # 2b. an edit in the opened project, Open Project again (K66 tester, 2026-12-17): the save question, as the first
    # time, not the last list drawn over it with the question's Yes / No still waiting; No: the list
    from PIL import Image
    ram = vp.profile['cfw_ram']
    card = lambda: tuple(vp.mu.mem_read(ram + 0x08 + 0x28, 2))  # noqa: E731  (cfw_view: mode, wmode)
    qs = lambda: vp.r32(flows.ui_manager(vp) + 0x14)  # noqa: E731  (the question screen; +0x280 its step)
    s.pad(0, 4, hold_ms=40, after_ms=300)            # an edit: a trig on track 1, step 5
    file_menu(1)
    shot = os.path.join(out, 'projdir_2b_question.png')
    s.shot(shot)
    im = Image.open(shot).convert('L')
    lit = sum(1 for y in range(190, 320, 2) for x in range(60, 580, 2) if im.getpixel((x, y)) > 160)
    step, c = vp.r32(qs() + 0x280) - qs(), card()
    check('2b: an edit, Open Project again: the save question shows (its text drawn, no file list over it)',
          step == 0x218 and c != (1, 9) and lit > 300, f'step {step:#x} card {c} lit {lit}')
    s.tap(3, after_ms=1500)                          # No
    step, c = vp.r32(qs() + 0x280) - qs(), card()
    cur, names = rows()
    check('2b: No: then the file list (/Projects, as stock lists it after the question)', step == 0xe0 and c == (1, 9) and
          names[:1] == ['/..'] and '/' + name in names, f'step {step:#x} card {c} {names[:4]}')
    s.turn(-cur, after_ms=300)                       # "/..": the list back at the root, where 2 left it (for 3)
    s.tap(flows.BTN_ENTER, after_ms=1000)
    back_out()
    file_menu(2, after_ms=400)                       # Save Project (in place): 3's New Project asks nothing, as before
    s.run_ms(20000)
    # 3. New Project; Open Project: the list is still at the root (stock keeps its folder), Back; Save Project: under
    # /Projects
    file_menu(0, after_ms=1000)
    s.tap(3, after_ms=1500)                          # No (if it asks to save first)
    s.run_ms(5000)
    file_menu(1)
    cur, names = rows()
    check('3: Open Project again: the list is where it was left, the root (stock)', folder() == '/' and
          '/Projects' in names, f'{folder()} {names[:6]}')
    back_out()
    save_new('3')
    _, root4, proj4 = tree(None)
    check('3: with the list at the root, a new project saves under /Projects', len(proj4 - proj3) == 1 and root4 == root0,
          f'new {proj4 - proj3}, root {root4 - root0}')
    # 4. Save Project with a card read failing in a file's copy (slice.c cfw_file_copy, after the copy's clusters were
    # taken): that copy is deleted, not left at its full size with the card's old data in it; the other files are saved
    from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
    from vdev_sliceview import link_symbol
    name4 = next(iter(proj4 - proj3), None)
    files4, _, _ = tree(f'/Projects/{name4}' if name4 else None)
    st = {'secs': None, 'dst': None, 'fails': 0}
    cstr = lambda r: bytes(vp.mu.mem_read(vp.mu.reg_read(r), 160)).split(b'\0')[0].decode(errors='replace')  # noqa: E731

    def armed(vp):                                   # the first copy of a file with data: its data sectors
        if st['secs'] is None:
            fs = pyfat.Fat32(vp.card.path)
            try:
                hit = fs._lookup(cstr(UC_ARM_REG_R1))
                if isinstance(hit, tuple) and hit[2] > 0:
                    st['secs'] = {fs._clus_lba(k) + i for k in fs._chain(hit[1]) for i in range(fs.spc)}
                    st['dst'] = '/' + cstr(UC_ARM_REG_R2).lstrip('/')
            finally:
                fs.close()
    vp.hook_addr(link_symbol(a.ppf, 'cfw_file_copy') & ~1, armed)

    def card_fail(kind, sector, count):              # its first data read fails
        bad = kind == 'R' and bool(st['secs']) and not st['fails'] and any(sector + i in st['secs'] for i in range(count))
        st['fails'] += bad
        return bad
    vp.card_fail = card_fail
    s.pad(0, 5, hold_ms=40, after_ms=300)            # an edit: a trig on track 1, step 6
    file_menu(2, after_ms=400)                       # Save Project (in place)
    s.run_ms(20000)
    vp.card_fail = None
    files5, _, _ = tree(f'/Projects/{name4}' if name4 else None)
    check('4: a copy whose card read failed is deleted; the other files are saved', st['fails'] == 1 and st['dst'] and
          st['dst'] not in files5 and set(files5) == set(files4) - {st['dst']},
          f'failed {st["fails"]} in {st["dst"]}; missing {sorted(set(files4) - set(files5))[:4]}, '
          f'new {sorted(set(files5) - set(files4))[:4]}')
    flows.close_menu(s)
    print(f'{sum(results)}/{len(results)} passed; screenshots in {out}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
