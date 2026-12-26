#!/usr/bin/env python3
"""Check Preview CC registrations, resolved values, save isolation and read failures."""
import csv
import hashlib
from pathlib import Path
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


class FileProbe(Probe):
    fail_read = False
    read_errors = 0
    writes = 0
    lookups = 0

    def open_file(self, e, obj, path, mode, unused):
        if e.cstr(path) == '/Projects/cfwCC' and mode == 1:
            self.lookups += 1
        return super().open_file(e, obj, path, mode, unused)

    def read_file(self, *args):
        if self.fail_read:
            self.read_errors += 1
            return 0xffffffff
        return super().read_file(*args)

    def write_file(self, *args):
        self.writes += 1
        return super().write_file(*args)


def presets():
    path = Path(__file__).resolve().parents[1] / 'presets' / 'cc_presets.csv'
    with path.open() as f:
        for cells in csv.reader((s for s in f if not s.startswith('#') and s.strip()), delimiter=';'):
            assert len(cells) == 10, cells
            yield cells[0], bytes(255 if v == '-' else int(v.split('=')[0]) for v in cells[2:])


def run(root, profile):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    p = FileProbe(root, profile)
    saved = p.load()
    p.writes = 0  # start counting after project setup
    e, b = p.e, p.b
    slot, ui, ctx, menu, fn = [e.alloc(n) for n in (4, 160, 64, 64, 8)]
    e.w32(slot, ui)
    e.write(ui, bytes(160))
    e.w32(ui, 0x43434631)
    e.stub(p.sym['cfw_pages_slot'], lambda *_: slot)
    e.w32(ctx + b.MENU_CTX_PROJ, p.project)
    e.w32(ctx + b.MENU_CTX_CTRL, p.app + b.APP_CTRL)
    ctrl = p.app + b.APP_CTRL
    dirty_a, dirty_b = e.alloc(512), e.alloc(512)
    e.w32(ctrl + b.CTRL_DIRTY_A, dirty_a)
    e.w32(ctrl + b.CTRL_DIRTY_B, dirty_b)
    base = p.project + 0x201
    original = bytes((i % 128) for i in range(32 * 8))
    e.write(base, original)
    captions, rows, calls, toasts = [], [], [], []
    e.stub(p.sym['cfw_add_submenu'], lambda cpu, m, title, action, *_:
           captions.append((cpu.cstr(title, 24), action)) or 0)
    e.stub(p.sym['cfw_add_action'], lambda cpu, value, m, label, action:
           rows.append((cpu.cstr(label, 32), value, action)) or 0)
    e.stub(p.sym['cfw_menu_toast'], lambda cpu, context, text, *_: toasts.append(cpu.cstr(text, 33)) or 0)
    for name in ('fw_midi_jack', 'fw_midi_usb', 'fw_menu_back'):
        e.stub(b.sym(name), lambda *_, n=name: calls.append(n) or 0)

    def open_list(channel):
        captions.clear()
        rows.clear()
        p.call('cfw_cc_append', ctx, menu, channel)
        assert [c for c, _ in captions] == ['Load Preset', 'Save Preset', 'Preview CC', 'Send CC']
        count = p.lookups
        e.call(captions[2][1], ctx, menu)
        assert p.lookups == count + 1

    def preview(index, current):
        name, value, action = rows[index]
        e.w32(fn, value)
        toasts.clear()
        e.call(action, fn)
        preset = values[index]
        expected = [n if n < 128 else old for n, old in zip(preset, current)]
        expected = ' '.join(str(v) if v < 128 else '-' for v in expected)
        assert toasts == [expected] and len(toasts[0]) <= 31, (name, toasts, expected)

    if profile != K66:
        # Keep the existing menu guard even when the preview module shares
        # the Play+ font region with Jam. Only the stock builder may run.
        calls_stock = []
        e.stub(b.sym('fw_menu_build_cc'), lambda *_: calls_stock.append(1) or 0)
        p.call('cfw_view_state')
        e.w8(b.sym('cfw_ram') + 51, 2)
        p.call('cfw_menu_build_cc', ctx, menu, 0)
        assert calls_stock == [1] and not captions
        e.w8(b.sym('cfw_ram') + 51, 1)
        p.call('cfw_menu_build_cc', ctx, menu, 0)
        assert calls_stock == [1, 1] and len(captions) == 4
        captions.clear()
        print(profile, 'PASS rejected-extension marker keeps the original channel menu')
    p.call('cfw_cc_append', ctx, menu, 32)
    assert not captions
    factory = list(presets())
    assert len(factory) == 43
    user = bytes([0, 1, 2, 127, 255, 74, 91, 123])
    filename = '/Projects/cfwCC'
    open_list(0)
    assert len(rows) == 44 and not e.r32(ui + 16)
    users = [user] + [bytes(range(n, n + 8)) for n in range(8, 64, 8)]
    p.files[filename] = struct.pack('<II', 0x43434631, 255) + b''.join(users)
    before = p.files.copy()
    values = [bytes([255] * 8)] + users + [v for _, v in factory]
    for ch in range(32):
        open_list(ch)
        names = ['Current'] + [f'User {n}' for n in range(1, 9)] + [s for s, _ in factory]
        assert len(rows) == 52 and [r[0] for r in rows] == names
        assert e.r32(ui + 16) == 255
        current = original[8 * ch:8 * ch + 8]
        for index in range(len(rows)):
            preview(index, current)
        assert bytes(e.mu.mem_read(base, 256)) == original
    for current in (bytes([127] * 8), bytes([255] * 8)):
        e.write(base + 31 * 8, current)
        preview(0, current)
        print(profile, 'extreme', toasts[0])
        preview(1, current)
    e.write(base, original)
    e.w32(fn, 0xffffffff)
    toasts.clear()
    e.call(rows[0][2], fn)
    assert not toasts
    assert not calls and not p.writes and p.files == before
    assert not e.r8(dirty_a + b.DIRTY_A_OFF) and not e.r8(dirty_b + b.DIRTY_B_OFF)
    assert bytes(e.mu.mem_read(p.save, SIZE)) == saved
    # Positive control. Only the original Load action changes the mapping.
    e.w32(ctx + b.MENU_CTX_UI, e.alloc(2048))
    rows.clear()
    e.call(captions[0][1], ctx, menu)
    assert rows[0][0] == 'User 1'
    e.w32(fn, rows[0][1])
    e.call(rows[0][2], fn)
    expected = bytes(v if v < 128 else original[31 * 8 + i] for i, v in enumerate(user))
    assert bytes(e.mu.mem_read(base, 256)) == original[:-8] + expected
    assert e.r8(dirty_a + b.DIRTY_A_OFF) and e.r8(dirty_b + b.DIRTY_B_OFF)
    print(profile, 'PASS 32 channels x 52 previews, empty then present store, no MIDI/write/dirty, Load control')

    # Forget stale rows after removal or a failed read, then retry on Save.
    del p.files[filename]
    open_list(31)
    assert len(rows) == 44 and not e.r32(ui + 16)
    p.files[filename] = struct.pack('<II', 0x43434631, 1) + user + bytes(56)
    before = p.files.copy()
    open_list(31)
    assert len(rows) == 45 and rows[1][0] == 'User 1'
    p.fail_read = True
    open_list(31)
    assert p.read_errors == 1 and len(rows) == 44 and not e.r32(ui + 16)
    assert p.files == before
    p.fail_read = False
    count = p.lookups
    rows.clear()
    e.call(captions[1][1], ctx, menu)
    assert len(rows) == 8 and p.lookups == count
    assert rows[-1][:2] == ('User 8', 7)
    e.w32(fn, 7)
    e.call(rows[-1][2], fn)
    assert toasts[-1] == 'Saved as User 8' and p.writes == 1 and p.lookups == count + 1
    assert p.files[filename] == struct.pack('<II', 0x43434631, 129) + user + bytes(48) + expected
    print(profile, 'PASS failed read then Save retries, keeps User 1 and adds User 8 in memory')


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        run(Path(sys.argv[1]), target)
