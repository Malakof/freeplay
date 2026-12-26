#!/usr/bin/env python3
"""Replay linked Save Preset actions with isolated open, read, write and close faults.

Usage: python3 cfw/tests/test_j38_store.py <candidate release root>
The separate virtual-device check runs the real firmware file layer.
"""
import hashlib
from pathlib import Path
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66
from vdev_j38_store import PATH, MAGIC, OLD, TAIL, NEW, EMPTY, CURRENT


class Files(Probe):
    fault = None

    def open_file(self, e, obj, path, mode, unused):
        name = e.cstr(path)
        if name == PATH:
            self.mode = mode
            self.opens.append(mode)
            if (self.fault == 'denied' and mode == 1) or (self.fault == 'deny-write' and mode != 1):
                return False
            if self.fault == 'removed' and mode == 2:
                del self.files[name]
        return super().open_file(e, obj, path, mode, unused)

    def read_file(self, *args):
        if self.fault == 'failed-read':
            return 0xffffffff
        return super().read_file(*args)

    def write_file(self, e, obj, buf, size, unused):
        if self.fault == 'failed-write':
            return 0xffffffff
        if self.fault == 'short-write':
            size -= 1
        return super().write_file(e, obj, buf, size, unused)

    def close_file(self, *args):
        if self.fault == 'read-close' and self.mode == 1:
            return False
        if self.fault == 'write-close' and self.mode != 1:
            return False
        return super().close_file(*args)


def run(root, profile):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Files(root, profile)
    p.load()
    e, b = p.e, p.b
    slot, ui, ctx, menu, fn = [e.alloc(n) for n in (4, 160, 64, 64, 8)]
    e.w32(slot, ui)
    e.stub(p.sym['cfw_pages_slot'], lambda *_: slot)
    e.w32(ctx + b.MENU_CTX_PROJ, p.project)
    e.w32(ctx + b.MENU_CTX_UI, e.alloc(2048))
    e.write(p.project + 0x201, CURRENT)
    captions, rows, toasts, back = [], [], [], []
    e.stub(p.sym['cfw_add_submenu'], lambda cpu, m, title, action, *_:
           captions.append((cpu.cstr(title, 24), action)) or 0)
    e.stub(p.sym['cfw_add_action'], lambda cpu, value, m, label, action:
           rows.append((cpu.cstr(label, 32), value, action)) or 0)
    e.stub(p.sym['cfw_menu_toast'], lambda cpu, context, text, *_: toasts.append(cpu.cstr(text, 33)) or 0)
    e.stub(b.sym('fw_menu_back'), lambda *_: back.append(1) or 0)
    for case in ('missing', 'valid', 'tail', 'short', 'bad', 'empty', 'denied', 'deny-write',
                 'failed-read', 'read-close', 'failed-write', 'short-write', 'write-close', 'removed'):
        p.fault = None
        p.opens = []
        captions.clear()
        e.write(ui, bytes(160))
        e.w32(ui, MAGIC)
        p.call('cfw_cc_append', ctx, menu, 0)
        assert [x[0] for x in captions[:2]] == ['Load Preset', 'Save Preset']
        # A previous list cached User 2. At the Save click the file is different.
        stale = struct.pack('<II', MAGIC, 2) + bytes([17] * 64)
        p.files[PATH] = stale
        rows.clear()
        e.call(captions[0][1], ctx, menu)
        assert rows[0][0] == 'User 2'
        p.opens.clear()
        rows.clear()
        e.call(captions[1][1], ctx, menu)
        assert len(rows) == 8 and rows[-1][:2] == ('User 8', 7) and not p.opens
        original = {'missing': None, 'short': OLD[:-1], 'bad': b'bad!' + OLD[4:],
                    'empty': b'', 'tail': OLD + TAIL}.get(case, OLD)
        if original is None:
            del p.files[PATH]
        else:
            p.files[PATH] = original
        p.fault = case
        e.w32(fn, 7)
        back.clear()
        toasts.clear()
        e.call(rows[-1][2], fn)
        assert back == [1]
        assert bytes(e.mu.mem_read(p.project + 0x201, 8)) == CURRENT
        if case in ('valid', 'tail', 'missing'):
            expected = EMPTY if case == 'missing' else NEW + (TAIL if case == 'tail' else b'')
            assert p.opens == [1, 6 if case == 'missing' else 2]
            assert p.files[PATH] == expected
            assert toasts == ['Saved as User 8']
        else:
            assert toasts == ['Card error: check file']
            if case in ('short', 'bad', 'empty', 'failed-read', 'read-close'):
                assert p.opens == [1]
            elif case == 'denied':
                assert p.opens == [1, 6]
            else:
                assert p.opens == [1, 2]
            if case == 'removed':
                assert PATH not in p.files
            elif case not in ('short-write', 'write-close'):
                assert p.files[PATH] == original
            # A failed write or close may have changed the file. The action
            # must never claim success or commit the staged copy to the cache.
            assert bytes(e.mu.mem_read(ui + 12, 72)) == stale
        print('PASS', profile, case, p.opens, toasts)
        if case == 'denied':
            rows.clear()
            e.call(captions[0][1], ctx, menu)
            assert not any(name.startswith('User ') for name, *_ in rows)
            p.fault = None
            rows.clear()
            e.call(captions[0][1], ctx, menu)
            assert rows[0][0] == 'User 1'


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        run(Path(sys.argv[1]), target)
