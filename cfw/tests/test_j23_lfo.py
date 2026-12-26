#!/usr/bin/env python3
"""Exercise the linked LFO engine and project reader, without booting or mounting an SD.

python3 cfw/tests/test_j23_lfo.py cfw/build/post19/j19 cfw/build/post19/j23
Each build root contains playplus-1.3.0/ and play-1.6.0-k66/ with images and maps.
"""
import argparse
from itertools import product
from pathlib import Path
import struct
import sys

import boards

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from emu import A, Emu  # noqa: E402
from ppf import PPF  # noqa: E402
from verify import read_map  # noqa: E402

PLUS, RT, K66 = 'playplus-1.3.0', 'play-1.6.0-rt', 'play-1.6.0-k66'
PROJECT, WORKSPACE = '/Projects/cfwMod.Probe', '/workspace/cfwMod'
NAME = b'Probe'.ljust(32, b'\0')
LFO, AMOUNT, FILTER = 20, 52, 4
BI, UNI = b'\0\0', b'\x55\xaa'
# Historical file sizes in order of magic, from the two-LFO format to J19.
SIZES = (260, 500, 540, 556, 572, 588, 652, 1332, 1344, 2368, 2376)
SIZE = SIZES[-1]
MASK = 0xffffffff


class Probe:
    """Real mod.c, project open/save, LFO input and stock target setter. In-memory files and voice."""
    def __init__(self, root, profile):
        self.b = b = boards.Board(profile)
        folder = root / (PLUS if profile == PLUS else K66)
        image = PPF(folder / ('PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf'))
        self.sym = read_map(folder / {PLUS: 'link.map', RT: 'link_rt1062.map', K66: 'link_k66.map'}[profile])[0]
        base = {PLUS: 0x60030000, RT: 0x60020000, K66: 0}[profile]
        self.e = e = Emu(image.image(base), base, ram=[(0x1fff0000, 0x40000)], stack_top=0x2002f000,
                         cpu=A.UC_CPU_ARM_CORTEX_M4 if profile == K66 else A.UC_CPU_ARM_CORTEX_M7,
                         count_instructions=False)
        self.version = e.cstr(self.sym['cfw_version'])
        self.app, self.project, seq, vt = 0x20010000, 0x20018000, 0x20018400, 0x20018500
        e.w32(self.app + b.APP_PATMGR + b.PM_PROJECT, self.project)
        e.write(self.project + b.PROJ_DIR, b'/Projects\0')
        e.w32(self.app + b.APP_SEQ_PTR, seq)
        e.w32(seq, vt)
        e.w32(vt + b.SEQ_VT_PLAY_BUF, e.fake_fn(lambda *_: 0, 'play_buf'))
        e.w32(vt + b.SEQ_VT_PLAYING, e.fake_fn(lambda *_: self.playing, 'playing'))
        self.mod, slot = e.alloc(16384), e.alloc(4)
        e.w32(slot, self.mod)
        e.stub(self.sym['cfw_pages_slot'], lambda *_: slot)
        for name in ('cfw_thin_tick', 'cfw_jam_main', 'cfw_jam_stop', 'cfw_lfo_blink'):
            e.stub(self.sym[name], lambda *_: 0)
        e.stub(self.sym['cfw_view_alive'], lambda *_: 1)
        for name in ('fw_audio_irq_off', 'fw_audio_irq_on'):
            e.stub(b.sym(name), lambda *_: 1)
        e.stub(b.sym('fw_file_open'), self.open_file)
        e.stub(b.sym('fw_file_read'), self.read_file)
        e.stub(b.sym('fw_file_write'), self.write_file)
        e.stub(b.sym('fw_file_close'), self.close_file)
        self.inst, self.target, self.where = e.alloc(1024), e.alloc(16), e.alloc(8)
        e.w32(self.inst, e.fake_vtable({0x18: (lambda _, inst, i, *_args: self.target if i == 1 else 0, 'filter')}))

    def open_file(self, e, obj, path, mode, _):
        self.path = e.cstr(path)
        if mode == 0x06:  # FA_WRITE | FA_CREATE_NEW
            if self.path in self.files:
                return False
            self.files[self.path] = b''
        elif mode == self.b.FA_WRITE_NEW:
            self.files[self.path] = b''
        self.cursor = 0
        return self.path in self.files

    def read_file(self, e, obj, buf, size, _):
        data = self.files[self.path][self.cursor:self.cursor + size]
        e.write(buf, data)
        self.cursor += len(data)
        return len(data)

    def write_file(self, e, obj, buf, size, _):
        data = self.files[self.path]
        self.files[self.path] = data[:self.cursor] + bytes(e.mu.mem_read(buf, size)) + data[self.cursor + size:]
        self.cursor += size
        return size

    def close_file(self, *_):
        return True

    def call(self, name, *args):
        return self.e.call(self.sym[name], *args)

    def signed(self, name, *args):
        v = self.call(name, *args)
        return v - (1 << 32) if v >> 31 else v

    def load(self, data=None, workspace=False):
        e, b = self.e, self.b
        self.playing = False
        self.files = {} if data is None else {WORKSPACE: NAME + data} if workspace else {PROJECT: data}
        e.write(self.mod, bytes(16384))
        e.w32(self.mod, 0x4d4f4432 if 'cfw_lfo_trigger' in self.sym else 0x4d4f4431)
        e.write(self.project + b.PROJ_NAME, NAME)
        now = 1000 if workspace else 31000  # only the first 30 s look for /workspace
        for ms in (now, now + 1600):  # open, then allow the delayed save
            e.w32(b.sym('fw_millis'), ms)
            self.call('cfw_mod_tick', self.app)
        self.save = self.call('cfw_mod_save_data')
        assert self.save == self.mod + 4
        return bytes(e.mu.mem_read(self.save, SIZE))

    def position(self, index):
        self.call('cfw_lfo_where', index, self.where, self.where + 4)
        return self.e.r32(self.where), self.e.r32(self.where + 4)


def check_formats(old, new):
    defaults = old.load()
    assert new.load() == defaults and all(defaults[LFO + 8 * i + 6:LFO + 8 * i + 8] == BI for i in range(4))
    fixture = bytearray(defaults)
    fixture[4:20] = bytes(range(1, 17))
    fixture[LFO:LFO + 16] = bytes([6, 1, 22, 7, 81, 1, 0, 0, 0, 0, 33, 5, 50, 0, 0, 0])
    fixture[AMOUNT:AMOUNT + 448] = bytes((i % 201 - 100) & 255 for i in range(448))
    fixture[541] = 0xd8  # LFO 1 to LFO 2 rate, -40
    fixture[1344:1350] = struct.pack('<3H', 3, 1000, 20000)
    fixture[-1] = 4
    for magic, size in enumerate(SIZES, 0x4d4f4634):
        # The two-LFO file has its signed amounts at 36, all others at 52.
        data = fixture[:36] + fixture[AMOUNT:AMOUNT + 224] if size == 260 else fixture[:size]
        struct.pack_into('<I', data, 0, magic)
        expected = bytearray(defaults)
        end = 36 if size == 260 else size
        expected[4:end] = data[4:end]
        if size == 260:
            expected[AMOUNT:AMOUNT + 224] = data[36:]
        for probe in (old, new):
            assert probe.load(bytes(data)) == expected, (probe.version, size, 'load')
            assert probe.files[PROJECT] == expected, (probe.version, size, 'project save')
            assert probe.files[WORKSPACE] == NAME + expected, (probe.version, size, 'workspace save')
            if size != 260:  # no two-LFO reader for /workspace in J19
                assert probe.load(bytes(data), workspace=True) == expected, (probe.version, size, 'workspace')
    # Noncanonical bytes must not switch polarity. J19 ignores and preserves both bytes.
    for i, marker in enumerate((UNI, b'\x55\0', b'\0\xaa', b'\xaa\x55')):
        fixture[LFO + 8 * i + 6:LFO + 8 * i + 8] = marker
    data = bytes(fixture)
    for probe in (new, old, new):
        assert probe.load(data) == fixture
        assert probe.files[PROJECT] == fixture and probe.files[WORKSPACE] == NAME + fixture
        data = probe.files[PROJECT]
        assert probe.load(data, workspace=True) == fixture
        for i in range(4):
            start = LFO + 8 * i
            marker = BI if probe is old else data[start + 6:start + 8]
            assert probe.signed('cfw_lfo_out', i) == expected_sample(old, data[start], 0, 0, marker)
    fixture[LFO + 4] = 101  # invalid depth
    for invalid in (data[:-1], bytes(fixture)):
        assert new.load(invalid) == defaults and new.files[PROJECT] == invalid


def expected_sample(old, shape, phase, cycle, marker):
    if marker == UNI and shape in (0, 1):
        phase = (phase + 0xc0000000) & MASK
    w = old.signed('cfw_lfo_eval', shape, phase, cycle)
    return max(0, min(32767, (w + 32768) >> 1)) if marker == UNI else w


def check_samples(old, new):
    f = new.e.alloc(8)
    phases = sorted({((i << 28) + delta) & MASK for i in range(16) for delta in (-1, 0, 1, 0x1234567)})
    cycles = (0, 1, 15875, 91654, MASK)  # includes the positive and negative random extremes
    count = 0
    for shape, marker in product(range(7), (BI, UNI, b'\x55\0', b'\0\xaa', b'\xaa\x55', b'\xff\xff')):
        raw = bytes([shape, 0, 40, 5, 100, 1]) + marker
        new.e.write(f, raw)
        for phase, cycle in product(phases, cycles):
            got = new.signed('cfw_lfo_sample', f, phase, cycle)
            want = expected_sample(old, shape, phase, cycle, marker)
            assert got == want, (shape, marker, hex(phase), cycle, got, want)
            count += 1
        assert new.e.mu.mem_read(f, 8) == raw
    return count


def check_selector(probe):
    """Edit POL through the input handler and compare the entire saved file after each change."""
    e, b = probe.e, probe.b
    expected = bytearray(probe.load())
    expected[LFO + 1] = 1  # Sync on. Rate must still edit Div, not POL.
    expected[AMOUNT + FILTER] = 0xce  # a pre-existing -50 route
    assert probe.load(bytes(expected)) == expected
    wmode = b.sym('cfw_ram') + 0x31
    e.w8(wmode, 5)
    probe.call('cfw_lfo_enter', 0)

    def turn(delta):
        assert probe.call('cfw_lfo_input', b.IN_ENC, 0, delta) == 1

    def press(key):
        for value in (b.IN_PRESS, b.IN_RELEASE):
            assert probe.call('cfw_lfo_input', b.IN_KEY, key, value) == 1

    press(b.BTN_CLICK)
    turn(1)
    expected[LFO + 3] += 1
    assert e.mu.mem_read(probe.save, SIZE) == expected
    press(b.BTN_CLICK)
    turn(5)
    for i in range(4):
        start = LFO + 8 * i + 6
        press(b.BTN_CLICK)
        for delta, marker in ((1, UNI), (0, UNI), (-1, BI), (1, UNI)):
            turn(delta)
            expected[start:start + 2] = marker
            assert e.mu.mem_read(probe.save, SIZE) == expected, (i, delta)
        press(b.BTN_CLICK)
        press(b.BTN_TOP)
    e.w8(wmode, 0)
    e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis')) + 1600)
    probe.call('cfw_mod_tick', probe.app)
    assert probe.files[PROJECT] == expected and probe.files[WORKSPACE] == NAME + expected
    assert probe.load(probe.files[PROJECT]) == expected


def check_filter(old, probe, shape, marker, amount):
    """Use MAP, then advance the real audio block and inspect the stock Filter target."""
    e, b = probe.e, probe.b
    fixture = bytearray(old.load())
    fixture[LFO:LFO + 8] = bytes([shape, 0, 72, 5, 100, 1]) + marker
    assert probe.load(bytes(fixture)) == fixture
    wmode = b.sym('cfw_ram') + 0x31
    e.w8(wmode, 5)  # cfw_ram.view.wmode = WMODE_LFO
    probe.call('cfw_lfo_enter', 0)

    def toggle_map(delta=0):
        events = [(b.IN_PAD, b.SELECT_COL, b.IN_PRESS), (b.IN_PAD, b.SELECT_COL, b.IN_RELEASE),
                  (b.IN_KEY, b.BTN_BOT, b.IN_PRESS), (b.IN_TOUCH, 11, b.IN_PRESS)]
        if delta:
            events.append((b.IN_KNOB, 11, delta))
        events += [(b.IN_TOUCH, 11, b.IN_RELEASE), (b.IN_KEY, b.BTN_BOT, b.IN_RELEASE)]
        for event in events:
            assert probe.call('cfw_lfo_input', *event) == 1, event

    toggle_map(amount - 50)  # first touch maps at +50
    assert e.r8(probe.save + AMOUNT + FILTER) == amount & 255
    assert e.mu.mem_read(probe.save + LFO, 8) == fixture[LFO:LFO + 8]
    e.w32(probe.save + SIZE, probe.inst)  # cfw_mod.inst[0], immediately after mod_save
    e.write(probe.target, struct.pack('<6h', 0, 500, 0, 0, 0, 1000))  # current, min and max

    def block():
        e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis')) + 3)
        probe.call('cfw_mod_block', probe.inst + b.INST_READER)
        return e.r16s(probe.target + 2)

    values = []
    for _ in range(64):
        v = block()
        phase, cycle = probe.position(0)
        wave = expected_sample(old, shape, phase, cycle, marker)
        assert probe.signed('cfw_lfo_out', 0) == wave
        # Depth 100. C integer division truncates toward zero before the arithmetic shift.
        scaled = (wave >> 1) * amount
        scaled = (abs(scaled) // 100) * (-1 if scaled < 0 else 1)
        want = max(0, min(1000, 500 + ((scaled * 1000) >> 14)))
        assert v == want, (shape, marker, amount, phase, cycle, v, want)
        values.append(v)
    assert min(values) < max(values)
    if marker == UNI:
        assert all((v - 500) * amount >= 0 for v in values)
    else:
        assert min(values) < 500 < max(values)
    toggle_map()
    assert block() == 500 and e.r8(probe.save + AMOUNT + FILTER) == 0
    e.w8(wmode, 0)
    # Only the first oscillator has Retrig. The other must keep running.
    other = probe.position(1)
    assert probe.position(0)[1] > 0 and other != (0, 0)
    probe.playing = True
    probe.call('cfw_mod_tick', probe.app)
    assert probe.position(0) == (0, 0) and probe.position(1) == other
    return values


def main():
    if not __debug__:
        raise SystemExit('Run without -O so comparison checks remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('j19', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    for profile in (PLUS, RT, K66):
        old, new = Probe(args.j19, profile), Probe(args.candidate, profile)
        assert old.version.endswith('-J19') and 'cfw_lfo_sample' in new.sym, (old.version, new.version)
        check_formats(old, new)
        count = check_samples(old, new)
        check_selector(new)
        for shape, amount in product((0, 6), (-50, 50)):
            assert check_filter(old, old, shape, BI, amount) == check_filter(old, new, shape, BI, amount)
            check_filter(old, new, shape, UNI, amount)
        print('PASS', profile, new.version, count, 'samples, 11 project formats, 10 workspace formats,',
              'POL on 4 LFOs, Sync, Sine/Drift Filter +/-50, MAP, unmap and Retrig')


if __name__ == '__main__':
    main()
