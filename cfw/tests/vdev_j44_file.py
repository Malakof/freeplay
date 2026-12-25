#!/usr/bin/env python3
"""J44. Real FatFs and CFW saves with an injected card read fault, on a private SD.

  python3 cfw/tests/vdev_j44_file.py RELEASE_ROOT

Use a clean virtual boot for each profile in RELEASE_ROOT/boot/<profile>.
The project transition is injected at the project manager, as in vdev_mod.
"""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import sys
import tempfile

import boards
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
from vdev_slice import Device
from vdev_sliceview import link_symbol
from vdev_mod import SAVE_SIZE
import pyfat

PLUS, RT, K66 = 'playplus-1.3.0', 'play-1.6.0-rt', 'play-1.6.0-k66'
PROBE = '/Projects/cfwMod.Probe'
ALIAS = '/Projects/cfwMod.probe'
FRESH = '/Projects/cfwMod.Fresh'
EXCLUSIVE = 0x06  # FA_CREATE_NEW | FA_WRITE


def run(root, profile, tmp, scenario):
    os.environ.update(VPLAY_DIR=tmp, VPLAY_PROFILE=profile)
    boot = root / 'boot' / profile
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    tag = hashlib.sha256(image.read_bytes()).hexdigest()
    snap, = boot.glob(f'*{tag[:10]}*.boot.snap')
    card = Path(tmp) / 'sd.img'
    shutil.copyfile(boot / 'sd.img', card)
    original = b'Unknown project data, preserve this file.'
    if scenario != 'unknown':
        # Valid current format. The alias test must catch accidental permission
        # to overwrite after a successful second read of the same FAT entry.
        original = (0x4d4f463e).to_bytes(4, 'little') + bytes([13]) + bytes(SAVE_SIZE - 5)
    with closing(pyfat.Fat32(card)) as fs:
        fs.write_file(PROBE, original)
    d = Device(str(image), str(snap))
    v = d.vp
    b = boards.of(v)
    assert b.FA_WRITE_NEW & 8 and (b.FA_WRITE | 4) == EXCLUSIVE
    tick = link_symbol(str(image), 'cfw_mod_tick')
    live = v.call_fn(link_symbol(str(image), 'cfw_mod_save_data'))
    touch = link_symbol(str(image), 'cfw_mod_touch')
    app = v.profile['app']
    p = v.r32(app + b.APP_PATMGR)
    attempts, faults = [], []

    ms = 0

    def advance(delta):
        nonlocal ms
        ms += delta
        v.w32(b.sym('fw_millis'), ms)
        v.call_fn(tick, app)
        assert not v.stopped, v.stopped

    def fail_read(op, *_):
        if op == 'R':
            faults.append(op)
            v.card_fail = None
            return True

    def trace(cpu):
        path = cpu.mu.reg_read(UC_ARM_REG_R1)
        mode = cpu.mu.reg_read(UC_ARM_REG_R2)
        name = bytes(cpu.mu.mem_read(path, 48)).split(b'\0')[0].decode('ascii')
        if name in (PROBE, ALIAS, FRESH):
            attempts.append((name, mode))
            if name == PROBE and mode == b.FA_READ and not faults:
                cpu.card_fail = fail_read

    def switch(name, op):
        v.mu.mem_write(p + b.PROJ_NAME, name.encode().ljust(32, b'\0'))
        v.w32(p + 0x18, op)
        advance(1)

    v.hook_addr(b.code('fw_file_open'), trace)
    v.mu.ctl_flush_tb()
    try:
        # Only the first card read of Open fails. All later transfers work.
        v.mu.mem_write(p + b.PROJ_DIR, b'/Projects\0')
        ms = 30999
        switch('Probe', 0)
        assert faults == ['R'] and live and attempts == [(PROBE, b.FA_READ)]
        v.mu.mem_write(live + 4, b'\x27')
        v.call_fn(touch)
        edited = bytes(v.mu.mem_read(live, SAVE_SIZE))
        assert edited[4] == 39
        if not scenario.startswith('immediate'):
            advance(1600)
            with closing(pyfat.Fat32(card)) as fs:
                assert fs.read_file(PROBE) == original
                assert fs.read_file('/workspace/cfwMod') == b'Probe'.ljust(32, b'\0') + edited
            assert attempts.count((PROBE, EXCLUSIVE)) == 1
        if scenario.endswith('alias'):
            switch('probe', 1)  # a different spelling of the same FAT path
            advance(1600)
            with closing(pyfat.Fat32(card)) as fs:
                assert fs.read_file(PROBE) == original, (profile, scenario, attempts)
                assert fs.read_file('/workspace/cfwMod') == b'probe'.ljust(32, b'\0') + edited
            assert [mode for name, mode in attempts if name == ALIAS] == [EXCLUSIVE]

        # A genuinely new name still works. The second edit updates it in place.
        switch('Fresh', 1)
        advance(1600)
        with closing(pyfat.Fat32(card)) as fs:
            assert fs.read_file(FRESH) == edited and fs.read_file(PROBE) == original
        v.mu.mem_write(live + 4, b'\x28')
        v.call_fn(touch)
        advance(1600)
        with closing(pyfat.Fat32(card)) as fs:
            assert fs.read_file(FRESH)[4] == 40 and fs.read_file(PROBE) == original
        assert [mode for name, mode in attempts if name == PROBE] == [b.FA_READ, EXCLUSIVE]
        assert [mode for name, mode in attempts if name == FRESH] == [EXCLUSIVE, b.FA_WRITE]
        if scenario != 'unknown':
            switch('Probe', 0)
            assert v.mu.mem_read(live, SAVE_SIZE) == original
        print('PASS', profile, scenario, 'read fault, exclusive creation and second edit', flush=True)
    finally:
        v.card.f.close()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    for board in (PLUS, RT, K66):
        for case in ('unknown', 'alias', 'immediate alias', 'immediate fresh'):
            with tempfile.TemporaryDirectory(prefix='j44-file-') as work:
                run(Path(sys.argv[1]), board, work, case)
