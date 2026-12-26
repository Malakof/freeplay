#!/usr/bin/env python3
"""J44. File > New must not claim a saved project called Project.

  python3 cfw/tests/vdev_j44_new.py RELEASE_ROOT

Use a private copy of each clean boot card, before and after the restore window.
Only the UI performs New. Inject Sustain and a clock advance for the autosave.
"""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import sys
import tempfile

import boards
from vdev_j44_file import PLUS, RT, K66
from vdev_slice import Device
from vdev_sliceview import link_symbol
from vdev_mod import SAVE_SIZE
import pyfat

PROJECT = '/Projects/cfwMod.Project'
WORKSPACE = '/workspace/cfwMod'
NAME = b'Project'.ljust(32, b'\0')


def run(root, profile, tmp, early):
    os.environ.update(VPLAY_DIR=tmp, VPLAY_PROFILE=profile)
    boot = root / 'boot' / profile
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    snap, = boot.glob(f'*{digest[:10]}*.boot.snap')
    card = Path(tmp) / 'sd.img'
    shutil.copyfile(boot / 'sd.img', card)
    saved = (0x4d4f463e).to_bytes(4, 'little') + bytes([33]) + bytes(SAVE_SIZE - 5)
    with closing(pyfat.Fat32(card)) as fs:
        fs.write_file('/Projects/Project/settings', fs.read_file('/workspace/settings'))
        fs.write_file(PROJECT, saved)
        if early:
            # Even a stale workspace matching the default name must not be read
            # again when the user requests New during the first 30 seconds.
            fs.write_file(WORKSPACE, NAME + saved)
    d = Device(str(image), str(snap))
    v, s = d.vp, d.s
    b = boards.of(v)
    app = v.profile['app']
    clock = b.sym('fw_millis')

    def confirm_new():
        project = v.r32(app + b.APP_PATMGR)
        assert v.mu.mem_read(project + b.PROJ_NAME, 8) == b'Project\0'
        assert v.mu.mem_read(project + b.PROJ_DIR, 2) == b'/\0'
        assert v.r32(project + 0x18) == 2

    try:
        if not early:
            v.w32(clock, 34000)
        s.run_ms(24)
        confirm_new()
        mod = v.call_fn(link_symbol(str(image), 'cfw_mod_save_data'))
        assert mod and not v.stopped
        defaults = bytes(v.mu.mem_read(mod, SAVE_SIZE))
        assert not defaults[4]
        v.mu.mem_write(mod + 4, bytes([19]))  # distinguish New from a missed click
        s.tap(6, hold_ms=30, after_ms=42)
        s.tap(0, hold_ms=30, after_ms=48)
        assert d.menu_is_open()
        s.tap(0, hold_ms=32, after_ms=230)
        assert not d.menu_is_open() and (v.r32(clock) < 30000) == early
        confirm_new()
        assert v.mu.mem_read(mod, SAVE_SIZE) == defaults, (profile, early, 'inherited settings')

        v.mu.mem_write(mod + 4, bytes([28]))
        v.call_fn(link_symbol(str(image), 'cfw_mod_touch'))
        v.w32(clock, v.r32(clock) + 1600)
        v.call_fn(link_symbol(str(image), 'cfw_mod_tick'), app)
        assert not v.stopped
        with closing(pyfat.Fat32(card)) as fs:
            assert fs.read_file(PROJECT) == saved
            assert fs.read_file(WORKSPACE) == NAME + bytes(v.mu.mem_read(mod, SAVE_SIZE))
        print('PASS', profile, 'early' if early else 'late', 'New, neutral settings, namesake intact', flush=True)
    finally:
        v.card.f.close()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    for board in (PLUS, RT, K66):
        for first in (True, False):
            with tempfile.TemporaryDirectory(prefix='j44-new-') as work:
                run(Path(sys.argv[1]), board, work, first)
