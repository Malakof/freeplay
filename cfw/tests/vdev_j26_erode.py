#!/usr/bin/env python3
"""J26. Open populated historical ERODE, edit, Undo, Save As, reopen.

Run python3 cfw/tests/vdev_j26_erode.py RELEASE_ROOT [PROFILE] on clean
boot snapshots. Only private virtual SD copies are changed. The initial
project name and settings file, test WAVs and step locks are fixtures.
"""
from contextlib import closing
import hashlib
import io
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import wave

import boards
import flows
import pyfat
from vdev_factory_pack import pool
from vdev_j44_file import PLUS, RT, K66, PROBE
from vdev_mod import SAVE_SIZE
from vdev_projdir import FOLDER
from vdev_slice import Device
from vdev_slicer import BTN_SHIFT, BTN_BACK, BTN_TOP, BTN_CLICK, BTN_PERFORM, TRIGS
from vdev_sliceview import link_symbol

ERODE = slice(580, 588)
FIXED = bytes.fromhex('fe 93 e5 01 00 00 00 00')


def historical():
    # SAVE_MAGIC_11, the last layout with the 128-entry chance table
    # before synth effects. CRUSH and ERODE were eight bytes each.
    raw = bytearray(1332)
    struct.pack_into('<I', raw, 0, 0x4d4f463b)
    raw[4] = 37
    raw[572:580] = bytes(range(1, 9))
    raw[ERODE] = bytes([1, 100, 79, 12, 45, 98, 1, 7])
    struct.pack_into('<I', raw, 1324, 128)
    return bytes(raw)


def silence(frames):
    f = io.BytesIO()
    with wave.open(f, 'wb') as w:
        w.setparams((1, 2, 44100, frames, 'NONE', ''))
        w.writeframes(bytes(2 * frames))
    return f.getvalue()


def mirror(src, dst, path):
    dst.mkdir(path)
    for name, attr, _ in src.listdir(path):
        child = path + '/' + name
        if attr & pyfat.ATTR_DIR:
            mirror(src, dst, child)
        else:
            dst.write_file(child, src.read_file(child))


def run(root, profile, tmp):
    os.environ.update(VPLAY_DIR=tmp, VPLAY_PROFILE=profile)
    boot = root / 'boot' / profile
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    assert (boot / 'sha256').read_text().strip() == digest
    snap, = boot.glob(f'*{digest[:10]}*.boot.snap')
    card = Path(tmp) / 'sd.img'
    shutil.copyfile(boot / 'sd.img', card)
    old = historical()
    with closing(pyfat.Fat32(card)) as fs:
        fs.write_file(PROBE, old)
        for i in range(3):
            fs.write_file(f'/Sample Packs/Fixture/Kit/Silence{i}.wav', silence(4096 + 128 * i))
    print(profile, digest, 'fixture', len(old), hashlib.sha256(old).hexdigest(), flush=True)
    d = Device(str(image), str(snap))
    v, s = d.vp, d.s
    b = boards.of(v)
    app = v.profile['app']
    tick = link_symbol(str(image), 'cfw_mod_tick')
    live = v.call_fn(link_symbol(str(image), 'cfw_mod_save_data'))
    mask = link_symbol(str(image), 'cfw_fixed_mask')

    def name():
        ptr = v.r32(app + b.APP_PATMGR) + b.PROJ_NAME
        return bytes(v.mu.mem_read(ptr, 32)).split(b'\0')[0].decode('ascii')

    def settings():
        return bytes(v.mu.mem_read(live, SAVE_SIZE))

    def grid():
        return tuple(bytes(v.mu.mem_read(d.step(t, 0), 42 * 64)) for t in (0, 1))

    def assign(row, i, param, value):
        step = d.step(row, i)
        v.call_fn(d.vfn(step, 0x10), step, param, value)

    def shift(pressed):
        v.inputs.button(BTN_SHIFT, int(not pressed))
        s.run_ms(100)

    def chord(key):
        shift(True)
        s.tap(key, hold_ms=45, after_ms=150)
        shift(False)
        s.run_ms(100)

    def file_menu(i):
        s.tap(6, hold_ms=40, after_ms=80)
        s.turn(-64, after_ms=80)
        s.tap(0, hold_ms=40, after_ms=80)
        s.turn(-64, after_ms=80)
        s.turn(i, after_ms=80)
        s.tap(0, hold_ms=40, after_ms=150)

    try:
        # Import three distinct silent WAVs with the stock pack browser.
        s.run_ms(180)
        flows.open_menu(s)
        s.turn(-64, after_ms=80)
        s.turn(1, after_ms=80)
        s.tap(6, hold_ms=40, after_ms=100)
        s.turn(1, after_ms=100)
        s.tap(6, hold_ms=40, after_ms=300)
        s.tap(9, hold_ms=50, after_ms=640)
        flows.close_menu(s)
        print('Pool', list(pool(v)), d.texts()[-10:], flush=True)
        assert sorted(pool(v)) == [(4096, 1), (4224, 1), (4352, 1)]

        # Open at the same project-manager boundary as vdev_j44_file.
        project = v.r32(app + b.APP_PATMGR)
        v.mu.mem_write(project + b.PROJ_DIR, b'/Projects\0')
        v.mu.mem_write(project + b.PROJ_NAME, b'Probe'.ljust(32, b'\0'))
        v.w32(project + 0x18, 0)
        v.call_fn(tick, app)
        widened = (b'>FOM' + old[4:]).ljust(SAVE_SIZE, b'\0')
        assert settings() == widened and v.call_fn(mask, live) == 0
        with closing(pyfat.Fat32(card)) as fs:
            assert fs.read_file(PROBE) == old
        s.pad(1, 0, hold_ms=40, after_ms=100)
        assign(1, 0, 9, 0)
        for k, i in enumerate(TRIGS):
            s.pad(0, i, hold_ms=40, after_ms=100)
            assign(0, i, 9, int(k == 2))
            assign(0, i, 0, 4400 + 600 * k)
            assign(0, i, 20, 1 + k)
        before = grid()
        for i in (0, 4, 12):
            assign(0, i, 9, 2)
        after = grid()
        for i in (0, 4, 12):
            assign(0, i, 9, 0)
        assert grid() == before and before != after
        print('Opened ERODE', settings()[ERODE].hex(), flush=True)

        for accept in (False, True):
            if d.tiles() != ['SAMPLE', 'FOLDER']:
                s.touch(2)
            assert d.tiles() == ['SAMPLE', 'FOLDER'], d.tiles()
            chord(BTN_TOP)
            assert d.tiles() == ['CANCEL', 'OFF'], d.tiles()
            s.turn(-1, after_ms=230)
            assert grid() == before and settings() == widened
            s.tap(BTN_CLICK if accept else BTN_BACK, after_ms=240)
            if not accept:
                assert settings() == widened and grid() == before

        expected = bytearray(widened)
        expected[ERODE] = FIXED
        assert settings() == expected and v.call_fn(mask, live) == 1
        assert grid() == after and d.tiles() == ['FIXED', 'FOLDER']
        s.tap(BTN_BACK, after_ms=240)
        for key, want in ((BTN_BACK, before), (BTN_PERFORM, after), (BTN_BACK, before)):
            chord(key)
            assert grid() == want and settings() == expected and v.call_fn(mask, live) == 1
        print('Cancel, apply, Undo, Redo, Undo', settings()[ERODE].hex(), flush=True)
        file_menu(3)
        s.tap(9, hold_ms=40, after_ms=120)
        assert 'Auto Name' in d.texts()
        s.tap(9, hold_ms=40, after_ms=120)
        s.tap(0, hold_ms=40, after_ms=650)
        saved = name()
        print('Save Project As', saved, flush=True)
        assert saved and saved != 'Probe' and grid() == before
        # Advance only the delayed settings writer.
        clock = b.sym('fw_millis')
        v.w32(clock, v.r32(clock) + 1600)
        v.call_fn(tick, app)
        assert not v.stopped and settings() == expected
    finally:
        v.card.f.close()

    # Start a separate clean session with just the exported project.
    # A cached copy must not be able to make an absent sidecar pass.
    exported = Path(tmp) / 'export.img'
    shutil.copyfile(boot / 'sd.img', exported)
    path = '/Projects/cfwMod.' + saved
    folder = '/Projects/' + saved
    with closing(pyfat.Fat32(card)) as source, closing(pyfat.Fat32(exported)) as dest:
        assert source.read_file(folder + '/settings')
        assert source.read_file(path) == expected
        assert source.read_file('/workspace/cfwMod') == saved.encode().ljust(32, b'\0') + expected
        assert source.read_file(PROBE) == expected  # autosave upgrades the original
        mirror(source, dest, folder)
        dest.write_file(path, source.read_file(path))
        assert not dest.read_file('/workspace/cfwMod')
    exported.replace(card)
    d = Device(str(image), str(snap))
    v, s = d.vp, d.s
    try:
        live = v.call_fn(link_symbol(str(image), 'cfw_mod_save_data'))
        assert live and not v.call_fn(mask, live) and not list(pool(v))
        s.run_ms(100)
        file_menu(1)
        view = v.r32(FOLDER[profile] - 0x28 + 4)
        count, array = v.r32(view + 0x38), v.r32(view + 0x58)
        assert 0 < count <= 40
        rows = [bytes(v.mu.mem_read(v.r32(array + 4 * i), 40)).split(b'\0')[0].decode('ascii')
                for i in range(count)]
        s.turn(rows.index('/' + saved) - v.r32(view + 0x34), after_ms=80)
        s.tap(9, hold_ms=40, after_ms=450)
        for _ in range(24):
            if name() == saved and not d.menu_is_open():
                break
            s.run_ms(100)
        print('Open Project', name(), list(pool(v)), settings()[ERODE].hex(), flush=True)
        assert name() == saved and not d.menu_is_open() and not v.stopped
        assert sorted(pool(v)) == [(4096, 1), (4224, 1), (4352, 1)]
        assert settings() == expected and v.call_fn(mask, live) == 1
        assert grid() == before
        print('PASS', profile, 'ERODE, Fixed, Undo, Save As, clean reopen, 2 x 64 steps, 2376 bytes', flush=True)
    finally:
        v.card.f.close()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    for board in (sys.argv[2:] or (PLUS, RT, K66)):
        with tempfile.TemporaryDirectory(prefix='j26-erode-') as work:
            run(Path(sys.argv[1]), board, work)
