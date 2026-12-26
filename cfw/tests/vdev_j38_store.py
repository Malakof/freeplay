#!/usr/bin/env python3
"""Exercise the linked Save Preset action and real FAT operations on disposable virtual cards.

Pass a release root containing a separate boot directory per profile.
Use --control only with the unmodified C05 images, where the read-open fault
is expected to destroy the old slot. No external storage is mounted.
"""
import argparse
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import struct
import tempfile

import boards
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R1, UC_ARM_REG_R2
from vdev_slice import Device
from vdev_sliceview import link_symbol
import pyfat


PROFILES = ('playplus-1.3.0', 'play-1.6.0-rt', 'play-1.6.0-k66')
PATH = '/Projects/cfwCC'
MAGIC = 0x43434631
PREVIOUS = bytes(range(1, 9))
CURRENT = bytes(range(71, 79))
OLD = struct.pack('<II', MAGIC, 1) + PREVIOUS + bytes(56)
TAIL = b'Preserve this unknown tail.'
NEW = struct.pack('<II', MAGIC, 129) + PREVIOUS + bytes(48) + CURRENT
EMPTY = struct.pack('<II', MAGIC, 128) + bytes(56) + CURRENT


def modes(v, b, symbol, card):
    # Check exclusive creation and nontruncating updates through the real
    # firmware wrapper on another path, independently of the action.
    path = '/Projects/cc-mode'
    area = v.call_fn(b.sym('fw_operator_new'), 512)
    name, data = area + 160, area + 224
    v.mu.mem_write(name, path.encode() + b'\0')

    def read():
        with closing(pyfat.Fat32(card)) as fs:
            return fs.read_file(path)

    def put(value):
        v.mu.mem_write(data, value)
        assert v.call_fn(b.sym('fw_file_write'), area, data, len(value)) == len(value)
        assert v.call_fn(b.sym('fw_file_close'), area)

    assert read() is None
    assert v.call_fn(symbol('cfw_fopen'), area, name, 6)
    put(OLD + TAIL)
    assert read() == OLD + TAIL
    assert not v.call_fn(symbol('cfw_fopen'), area, name, 6)
    assert read() == OLD + TAIL
    assert v.call_fn(symbol('cfw_fopen'), area, name, 2)
    put(NEW)
    assert read() == NEW + TAIL
    print('PASS', v.profile['name'], 'real FAT mode 6 creates once, mode 2 preserves tail')


def check(root, profile, tmp, case, control):
    os.environ.update(VPLAY_DIR=tmp, VPLAY_PROFILE=profile)
    directory = root / 'boot' / profile
    image, = (root / profile.replace('-rt', '-k66')).glob('*.ppf')
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    assert digest == (directory / 'sha256').read_text()
    snap, = directory.glob(f'*{digest[:10]}*.boot.snap')
    card = Path(tmp) / 'sd.img'
    shutil.copyfile(directory / 'sd.img', card)
    original = {'missing': None, 'write-new': None, 'short': OLD[:-1], 'bad': b'bad!' + OLD[4:],
                'tail': OLD + TAIL, 'empty': b''}.get(case, OLD)
    with closing(pyfat.Fat32(card)) as fs:
        assert fs.read_file(PATH) is None
        if original is not None:
            fs.write_file(PATH, original)
    d = Device(str(image), str(snap))
    v = d.vp
    b = boards.of(v)
    assert (b.FA_READ, b.FA_WRITE, b.FA_WRITE | 4, b.FA_WRITE_NEW) == (1, 2, 6, 10)
    calls, messages, faults, back = [], [], [], []

    def fail_read(op, *_):
        if op == 'R':
            faults.append(op)
            v.card_fail = None
            return True

    def fail_write(op, *_):
        if op == 'W':
            faults.append(op)
            v.card_fail = None
            return True

    def trace_write(cpu):
        if case in ('write-new', 'write-existing') and not faults:
            cpu.card_fail = fail_write

    def trace(cpu):
        mode = cpu.mu.reg_read(UC_ARM_REG_R2)
        path = cpu.mu.reg_read(UC_ARM_REG_R1)
        if bytes(cpu.mu.mem_read(path, len(PATH) + 1)) == PATH.encode() + b'\0':
            calls.append(mode)
            if case == 'denied' and mode == 1 and not faults:
                cpu.card_fail = fail_read

    def toast(cpu):
        ptr = cpu.mu.reg_read(UC_ARM_REG_R1)
        messages.append(bytes(cpu.mu.mem_read(ptr, 33)).split(b'\0')[0].decode('ascii'))
        cpu.mu.reg_write(UC_ARM_REG_PC, cpu.mu.reg_read(UC_ARM_REG_LR))

    def leave(cpu):
        back.append(1)
        cpu.mu.reg_write(UC_ARM_REG_PC, cpu.mu.reg_read(UC_ARM_REG_LR))

    def symbol(name):
        return link_symbol(str(image), name)

    def contents():
        with closing(pyfat.Fat32(card)) as fs:
            return fs.read_file(PATH)

    try:
        # Set the selected channel and row as the menu would. Only the two
        # outgoing display calls are skipped. The file wrapper and FAT run.
        slot = v.call_fn(symbol('cfw_pages_slot'), 2, 1)
        assert slot
        ui = v.call_fn(symbol('cfw_state_get'), slot, 160, MAGIC, 1)
        assert ui and v.r32(ui) == MAGIC
        fn = v.call_fn(b.sym('fw_operator_new'), 8)
        app = v.profile['app']
        v.w32(ui + 4, app + b.APP_MENU_CTX)
        v.w32(ui + 8, 0)
        cache = ui + (16 if control else 12)
        # Fill a stale cache as if the file had changed after a previous list.
        v.mu.mem_write(cache, struct.pack('<II', MAGIC, 2) + bytes([17] * 64))
        v.mu.mem_write(cache + 72 + 7 * 8, b'User 8\0')
        v.mu.mem_write(v.r32(app + b.APP_PATMGR) + 0x201, CURRENT)
        v.w32(fn, 7)
        v.hook_addr(b.code('fw_file_open'), trace)
        v.hook_addr(b.code('fw_file_write'), trace_write)
        v.hook_addr(symbol('cfw_menu_toast'), toast)
        v.hook_addr(b.code('fw_menu_back'), leave)
        v.mu.ctl_flush_tb()
        if control:
            # C05 reads when the list opens, and never rechecks at the click.
            v.mu.mem_write(cache, bytes(72))
            v.call_fn(symbol('store_load'), ui)
        v.call_fn(symbol('inv_save'), fn)
        assert not v.stopped and back == [1], (v.stopped, back)
        print(profile, digest, case, 'open', calls, 'toast', messages, 'faults', faults)
        actual = contents()
        if control:
            assert case == 'denied' and faults == ['R'] and calls == [1, 10]
            assert actual == EMPTY and messages == ['Saved as User 8']
            print('CONTROL old slot lost on read-open fault')
            modes(v, b, symbol, card)
            return
        if case in ('write-new', 'write-existing'):
            assert calls == [1, 6 if case == 'write-new' else 2]
            assert faults == ['W'] and messages == ['Card error: check file']
            # This single-sector fault leaves first creation empty. A failed
            # close on the existing file leaves its bytes intact and locks
            # the path against a second read-open in this virtual session.
            creating = case == 'write-new'
            expected = b'' if creating else OLD
            assert actual == expected, (case, actual)
            v.call_fn(symbol('inv_save'), fn)
            assert calls == ([1, 6, 1] if creating else [1, 2, 1, 6]), calls
            assert messages == ['Card error: check file'] * 2 and back == [1, 1]
            assert faults == ['W'] and contents() == expected
            print('First write failed, retry refused', calls, len(expected), 'bytes preserved')
        elif case in ('tail', 'valid', 'missing'):
            expected = EMPTY if case == 'missing' else NEW + (TAIL if case == 'tail' else b'')
            assert actual == expected and calls == [1, 6 if case == 'missing' else 2]
            assert messages == ['Saved as User 8']
            assert bytes(v.mu.mem_read(cache, 72)) == expected[:72]
        else:
            assert actual == original and messages == ['Card error: check file']
            assert calls == ([1, 6] if case == 'denied' else [1])
            if case == 'denied':
                assert faults == ['R']
                v.call_fn(symbol('inv_save'), fn)
                assert calls == [1, 6, 1, 2] and messages[-1] == 'Saved as User 8'
                assert contents() == NEW
        print('PASS', profile, case)
    finally:
        v.card.f.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--profile', choices=PROFILES)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument('--control', action='store_true')
    flags.add_argument('--write-faults', action='store_true')
    args = parser.parse_args()
    cases = ('denied',) if args.control else ('missing', 'valid', 'tail', 'denied', 'short', 'bad', 'empty')
    if args.write_faults:
        cases = ('write-new', 'write-existing')
    for board in ([args.profile] if args.profile else PROFILES):
        for scenario in cases:
            with tempfile.TemporaryDirectory(prefix='cc-store-') as scratch:
                check(args.root, board, scratch, scenario, args.control)
