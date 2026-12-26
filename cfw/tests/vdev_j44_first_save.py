#!/usr/bin/env python3
"""J44. Keep the default name on the first Save after workspace autosave.

  python3 cfw/tests/vdev_j44_first_save.py RELEASE_ROOT

Drive File > Save Project and the name keyboard on a private copy of each
clean boot card. Only the Sustain edit and the two 1.6 s waits are injected.
"""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import sys
import tempfile

import boards
import pyfat
from vdev_j44_file import PLUS, RT, K66
from vdev_j44_new import NAME, PROJECT, WORKSPACE
from vdev_mod import SAVE_SIZE
from vdev_slice import BTN_ENTER, BTN_MENU, Device
from vdev_sliceview import link_symbol


def run(root, profile, tmp):
    os.environ.update(VPLAY_DIR=tmp, VPLAY_PROFILE=profile)
    boot = root / 'boot' / profile
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    snap, = boot.glob(f'*{digest[:10]}*.boot.snap')
    card = Path(tmp) / 'sd.img'
    shutil.copyfile(boot / 'sd.img', card)
    d = Device(str(image), str(snap))
    v, s = d.vp, d.s
    b = boards.of(v)
    app = v.profile['app']
    clock = b.sym('fw_millis')
    tick = link_symbol(str(image), 'cfw_mod_tick')

    def wait_for_save():
        v.w32(clock, v.r32(clock) + 1600)
        v.call_fn(tick, app)
        assert not v.stopped, v.stopped

    def check_project(folder, op):
        project = v.r32(app + b.APP_PATMGR)
        assert v.mu.mem_read(project + b.PROJ_NAME, 8) == b'Project\0'
        assert v.mu.mem_read(project + b.PROJ_DIR, len(folder)) == folder
        assert v.r32(project + 0x18) == op

    try:
        s.run_ms(24)
        check_project(b'/\0', 2)
        mod = v.call_fn(link_symbol(str(image), 'cfw_mod_save_data'))
        assert mod and not v.stopped and not v.mu.mem_read(mod + 4, 1)[0]
        v.mu.mem_write(mod + 4, bytes([28]))
        v.call_fn(link_symbol(str(image), 'cfw_mod_touch'))
        edited = bytes(v.mu.mem_read(mod, SAVE_SIZE))
        assert edited[4] == 28
        wait_for_save()
        with closing(pyfat.Fat32(card)) as fs:
            assert fs.read_file(WORKSPACE) == NAME + edited
            assert fs.read_file(PROJECT) is None

        # No second edit. Confirm the pre-filled name without using Auto Name.
        s.tap(BTN_MENU, hold_ms=30, after_ms=42)
        s.tap(BTN_ENTER, hold_ms=30, after_ms=48)
        assert d.menu_is_open()
        s.turn(2, after_ms=40)
        s.tap(BTN_ENTER, hold_ms=32, after_ms=100)
        v.eve.cmd_log.clear()
        s.tap(9, hold_ms=32, after_ms=95)
        assert {'Project Name', 'Project', 'Auto Name'} <= set(d.texts())
        s.tap(BTN_ENTER, hold_ms=32, after_ms=340)
        check_project(b'/Projects\0', 1)
        wait_for_save()
        with closing(pyfat.Fat32(card)) as fs:
            assert fs.read_file('/Projects/Project/settings')
            assert fs.read_file(PROJECT) == edited
            assert fs.read_file(WORKSPACE) == NAME + edited
        print('PASS', profile, 'first Save, default name, project and workspace match the edit', flush=True)
    finally:
        v.card.f.close()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    for board in (PLUS, RT, K66):
        with tempfile.TemporaryDirectory(prefix='j44-first-save-') as work:
            run(Path(sys.argv[1]), board, work)
