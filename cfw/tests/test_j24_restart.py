#!/usr/bin/env python3
"""J24, linked menu binding, LED commands and retained RAM at the display boot hook.

Run with a build directory containing both packages and all three link maps.
Uses synthetic tracks, file I/O and allocations. No reset vector or physical LEDs.
"""
import hashlib
from pathlib import Path
import sys

from test_j23_lfo import Probe, PLUS, RT, K66, NAME, PROJECT, WORKSPACE, SIZE
from emu import A

# Sample, MIDI, muted sample, muted MIDI, Groove up/down, Phrase, free, pin, rest, moved, lock.
EXPECTED = (
    '6aff5d ffb9ff 1a4017 402e40 ff1880 48085a 00af90 00af91 ff2073 320518 00cbad 002923',
    'ffb000 50d2ff 332300 102a33 ffb000 332300 00c4ff 00c4ff ffb000 332300 00c4ff 002733',
    '00ff20 ff6464 003306 331414 ff2400 330700 00e618 00e618 ff2400 330700 00e618 002e04',
)
LABELS = ('Default', 'Red-Green', 'Blue-Yellow')
PALETTE, PULSE = 4072, 1492
DIRTY = 4 + SIZE + 64 + 8 + 4  # cfw_mod.magic, s, inst and mix pointers, slots, flags
PAGE, GRID, PERFORM, COLOURS = 0x2001c000, 0x20008000, 0x20008300, 0x20009000
BUFFER = 0x2001e000


def run(root, profile):
    d = Probe(root, profile)
    e, b = d.e, d.b
    ram, clock = b.sym('cfw_ram'), b.sym('fw_millis')
    ctrl = b.sym('fw_app_obj') + b.APP_CTRL
    sel = ctrl + b.CTRL_SEL
    assert BUFFER + 16 * b.BUF_TRACK_STRIDE < 0x2002a000
    folder = root / (PLUS if profile == PLUS else K66)
    image, = folder.glob('*.ppf')
    print(profile, d.version, hashlib.sha256(image.read_bytes()).hexdigest(), flush=True)

    def data(ptr, size):
        return bytes(e.mu.mem_read(ptr, size))

    # Obtain a valid serialized project only. Never use Probe.load to reset the palette.
    saved = bytearray(d.load())
    saved[4] = 37
    d.files = {PROJECT: bytes(saved), WORKSPACE: NAME + saved}
    del e.stubs[d.sym['cfw_pages_slot'] & ~1]
    e.stub(b.sym('fw_display_start'), lambda *_: 0)
    e.stub(d.sym['cfw_refresh_pads'], lambda *_: 0)
    e.stub(d.sym['cfw_toast'], lambda *_: 0)
    allocations, sent, writes, rows = [], [], [], {}
    seen = [[None] * 12 for _ in LABELS]

    def allocate(cpu, size, *_):
        if size in (856, 9980):
            allocations.append(size)
            return PAGE if size == 856 else d.mod
        return cpu.alloc(size)

    def bind(cpu, obj, menu, name, value):
        sp = cpu.mu.reg_read(A.UC_ARM_REG_SP)
        limit, labels, fn = (cpu.r32(sp + k) for k in (0, 4, 8))
        if cpu.cstr(name) == 'LED palette':
            assert limit == 2 and 'palette' not in rows
            assert tuple(cpu.cstr(cpu.r32(labels + 4*i)) for i in range(3)) == LABELS
            copy = cpu.alloc(16)
            cpu.write(copy, data(fn, 16))
            rows['palette'] = value, copy
        return obj

    def write(cpu, *args):
        writes.append((d.path, args[2]))
        return d.write_file(cpu, *args)

    e.stub(b.sym('fw_operator_new'), allocate)
    if 'cfw_state_new' in d.sym:
        e.stub(d.sym['cfw_state_new'], allocate)
    e.stub(b.sym('fw_menu_option_init'), bind)
    # Probe already installed the hook. Replace its callback without adding a second hook.
    e.stubs[b.sym('fw_file_write') & ~1] = (write, 'file write')
    e.stub(b.sym('fw_led_set'), lambda cpu, leds, index, rgb, alt: sent.append((index, data(rgb, 3).hex())))

    def tick(ms):
        e.w32(clock, ms)
        d.call('cfw_mod_tick', d.app)

    def restart(old):
        # Keep the clock moving forward to exclude the independent clock rollback reset.
        if old is not None:
            assert e.r32(ram + 128) == PAGE and e.r32(d.mod + 5184 + PALETTE) == old
            d.call('cfw_ram_check')
            assert d.call('cfw_jam_state') == d.mod + 5184
        d.call('cfw_boot_display', 0, 0, 0, 0, 0)
        assert not e.r32(ram + 128) and not d.call('cfw_jam_state')
        if old is not None:
            assert e.r32(d.mod + 5184 + PALETTE) == old
        # The allocator returns the exact same uncleared blocks, including the old valid index.
        e.write(d.mod + 5184 + 4116, bytes([0xa5]) * 80)
        allocations.clear()
        e.w8(ram + 51, 1)  # cached successful extension check
        e.write(d.project + b.PROJ_NAME, NAME)
        tick(e.r32(clock) + 1)
        j = d.call('cfw_jam_state')
        assert allocations == [856, 9980] and j == d.mod + 5184, (allocations, hex(j))
        expected = bytearray(80)
        expected[47] = expected[78] = 1  # key_abort and usb_abort revoke old gestures
        assert data(j + 4116, 80) == expected, "stale session controls"
        assert not e.r32(j + PALETTE) and data(d.call('cfw_mod_save_data'), SIZE) == saved
        writes.clear()
        tick(e.r32(clock) + 1601)  # service the normal post-load workspace write first
        assert (WORKSPACE, SIZE) in writes and d.files[WORKSPACE] == NAME + saved, writes
        assert not e.r8(d.mod + DIRTY)
        rows.clear()
        d.call('cfw_jam_menu', e.alloc(64), e.alloc(64))
        address, fn = rows['palette']
        assert address == j + PALETTE and e.r32(fn) == PALETTE and e.r32(fn + 12)
        # Bind a synthetic colour context to the real page slots.
        e.w32(d.call('cfw_pages_slot', 0, 0), COLOURS)
        e.w32(COLOURS, 0x434f4c31)
        e.w32(COLOURS + 4, b.sym('fw_app_obj'))
        return j

    def choose(n):
        address, fn = rows['palette']
        e.w32(address, n)  # emulate the stock row storing the chosen index
        e.call(e.r32(fn + 12), fn)
        assert e.r32(address) == n and not e.r8(d.mod + DIRTY)

    def led(row, col, source):
        index = 20 * row + col
        sent.clear()
        d.call('cfw_led_set', 0, index, b.sym('fw_led_' + source), 0, 0)
        assert len(sent) == 1 and sent[0][0] == index, sent
        return sent[0][1]

    def step(track, col):
        return BUFFER + b.BUF_STEP0 + track * b.BUF_TRACK_STRIDE + col * b.BUF_STEP_SIZE

    def setup(j):
        # Synthetic pattern/track/step accessors, as in test_j61_avoid.
        track, vt, trvt, stvt = 0x20008800, 0x20008c00, 0x20008d00, 0x20008e00
        e.w32(BUFFER, vt)
        e.w32(vt + b.PV_VT_TRACK, e.fake_fn(lambda *_: track, 'row'))
        e.w32(track, trvt)
        e.w32(trvt + b.TRACK_VT_LEN, e.fake_fn(lambda *_: 16, 'length'))
        e.w32(trvt + b.TRACK_VT_SPEED_NUM, e.stub(d.sym['cfw_jam_cc'], lambda *_: 1))
        e.w32(stvt + b.STEP_VT_IS_ON, e.fake_fn(lambda cpu, st, *_: cpu.r8(st + b.STEP_MASK + 3) >> 7, 'on'))
        e.w32(j, BUFFER)
        e.w32(sel + b.SEL_PVIEW, BUFFER)
        e.w32(sel + b.SEL_TRACKS, 1 << 2)
        e.w32(ctrl + b.CTRL_MODE, GRID)
        e.w32(ctrl + b.CTRL_STEP_MODE, GRID)
        e.w32(ctrl + b.CTRL_MODE + 0x24, PERFORM)
        e.w32(GRID, b.sym('fw_step_mode_vt'))
        e.w8(GRID + b.MODE_BANK, 0)
        for i in range(64):
            e.w32(step(2, i), stvt)
        for t in range(16):
            e.w8(step(t, 0) + b.STEP_MASK + 3, 0x80)
            if t != 2:
                e.w8(step(t, 15) + b.STEP_MASK + 3, 0x90)
        e.w32(j + PULSE - 4, 1)

    def controls(j, which):
        expected = EXPECTED[which].split()
        e.w32(ctrl + b.CTRL_MODE, GRID)
        e.w8(GRID + b.MODE_BANK, 0)
        # Neighbours using the stock track palette, selected blue and dim lock-only steps.
        for row, hit, lock in ((0, 'ff3000', '330a00'), (1, 'ffc000', '332600'),
                               (4, 'ff0060', '330013'), (5, '00e0ff', '002d33')):
            got = (led(row, 0, 'trig_color'), led(row, 15, 'trig_color'),
                   led(row, 15, 'sel_trig'), led(row, 19, 'side_sel'))
            assert got == (hit, lock, '000f33', '004bff'), (row, got)
            for col in (16, 17, 18):
                assert led(row, col, 'side_dim') == '0a1909'
            sentinel = e.alloc(3)
            e.write(sentinel, b'\xf1\x83\x14')  # a non-standard incoming colour must pass through
            assert not d.call('cfw_track_pad', row * 20, sentinel)
        e.w8(GRID + b.MODE_BANK, 1)
        e.w32(j + 1472, 1)
        e.w32(j + 1480, 1)
        e.w32(j + 1484, 1)
        line = [led(0, i, 'trig_color') for i in range(3)]
        assert line == expected[4:7], line
        seen[which][4:7] = line
        assert led(1, 0, 'trig_color') == data(b.sym('fw_led_trig_color'), 3).hex()
        e.write(j + 1472, bytes(16))
        preview = [data(d.call('cfw_preview_led', i), 3).hex() for i in (0, 1)]
        assert preview == expected[10:], preview
        seen[which][10:] = preview
        e.w32(ctrl + b.CTRL_MODE, PERFORM)
        for bank in (0, 1):
            e.write(j + 68, bytes([3, 0, bank]))
            for mute in (0, 1, 2, 0x100, 0x200):
                e.w32(GRID + b.MODE_MUTE, mute)
                for row in (0, 1):
                    colour = led(row, 16, 'side_dim')
                    dim = bool(mute & (1 << (8 * bank + row)))
                    assert colour == expected[bank + 2 * dim], (bank, row, mute, colour)
                    seen[which][bank + 2 * dim] = colour
                assert led(2, 16, 'side_dim') == '0a1909'
        e.write(j + 68, bytes(3))
        e.w32(ctrl + b.CTRL_MODE, GRID)
        e.w8(GRID + b.MODE_BANK, 0)
        e.w32(GRID + b.MODE_MUTE, 0)

    def turn(knob, delta):
        e.w8(ram + 50, 1)
        assert d.call('cfw_pulse_input', b.IN_KNOB, knob, delta & 0xffffffff) == 1
        e.w8(ram + 50, 0)

    e.w32(clock, 1000)
    j = restart(None)
    for old in (1, 2):
        setup(j)
        snapshot = data(BUFFER, 16 * b.BUF_TRACK_STRIDE), data(d.save, SIZE), dict(d.files)
        writes.clear()
        for which in (0, 1, 2, 0):
            choose(which)
            controls(j, which)
        # Pin the first hit and a rest. The white cursor masks one of three new hits.
        for knob, delta in ((13, 1), (12, 1), (13, 1), (12, 1), (10, 3)):
            turn(knob, delta)
        before = data(j + PULSE, 2512)
        assert before[0] == 1 and before[5] == 2 and before[8] == 3, before[:32]
        for which in (0, 1, 2, 0, old):
            choose(which)
            assert data(j + PULSE, 2512) == before
            pads = [led(2, col, 'sel_trig' if col == 0 else 'sel_empty') for col in range(16)]
            hit, pin, rest = EXPECTED[which].split()[7:10]
            assert pads[:3] == [pin, rest, 'ffffff'] and pads.count(hit) == 2, pads
            assert pads.count('000000') == 11, pads
            seen[which][7:10] = [next(x for x in pads[3:] if x != '000000'), pads[0], pads[1]]
            assert led(1, 0, 'trig_color') == 'ffc000'
        turn(14, -1)
        assert not e.r8(j + PULSE)
        tick(e.r32(clock) + 1601)
        after = (data(BUFFER, 16 * b.BUF_TRACK_STRIDE), data(d.save, SIZE), d.files)
        assert snapshot == after, 'steps, settings or files changed'
        assert not writes and not e.r8(d.mod + DIRTY), writes
        # Opening a different saved set retains the palette, unlike a restart.
        other = bytearray(saved)
        other[4] = 62
        d.files['/Projects/cfwMod.Other'] = bytes(other)
        e.write(d.project + b.PROJ_NAME, b'Other'.ljust(32, b'\0'))
        tick(e.r32(clock) + 1)
        assert e.r32(j + PALETTE) == old and data(d.save, SIZE) == other
        tick(e.r32(clock) + 1601)
        assert d.files[PROJECT] == saved
        d.files[WORKSPACE] = NAME + saved  # next boot reopens the original fixture
        if old == 2:
            e.w32(clock, 31000)  # exercise the project file outside the workspace interval too
        j = restart(old)
        setup(j)
        controls(j, 0)
        print(profile, 'PASS', LABELS[old], 'to Default at boot hook, menu callback, Pulses, Grid, locks, mute and both banks')
    for label, colours in zip(LABELS, seen):
        print(profile, label, ' '.join(colours), flush=True)


if __name__ == '__main__':
    if len(sys.argv) != 2 or not __debug__:
        raise SystemExit('Pass a build root and keep assertions enabled')
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
