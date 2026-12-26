#!/usr/bin/env python3
"""Check C05 output hook forwarding separately from the host-only input model."""
import hashlib
from pathlib import Path
import struct
import sys
from test_j44_sets import jam_layout
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE

BEAT = 22050
PORTS = ('jack', 'usb')


def run(root, profile, order):
    img, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, order, hashlib.sha256(img.read_bytes()).hexdigest())
    p = Probe(root, profile)
    p.load()
    e, b = p.e, p.b
    j = p.call('cfw_jam_state')
    del e.stubs[p.sym['cfw_jam_stop'] & ~1]
    sel = p.app + b.APP_CTRL + b.CTRL_SEL
    mode = 0x20024000
    e.w32(p.app + b.APP_CTRL + b.CTRL_MODE, mode)
    e.w32(p.app + b.APP_CTRL + b.CTRL_STEP_MODE, 0x20024800)
    e.w32(p.app + b.APP_CTRL + b.CTRL_MODE + 0x24, mode)
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    e.w32(sel + b.SEL_TRACKS, 256)
    saved = bytes(e.mu.mem_read(p.save, SIZE))
    dev = {name: e.alloc(32) for name in PORTS}
    message, mx = e.alloc(8), e.alloc(4096)
    p.call('cfw_ram_check')
    e.w8(b.sym('cfw_ram') + 51, 1)
    e.write(mx, bytes(4096))
    e.w32(mx, 0x4d465831)
    e.w32(mx + 8, BEAT)
    e.w32(b.sym('cfw_ram') + 0x9c, mx)
    log, warnings = [], []
    e.stub(p.sym['cfw_toast'], lambda cpu, ptr, *_: warnings.append(cpu.cstr(ptr)) or 1)

    def stock(port):
        def record(cpu, address, data, *_):
            assert dev[port] == address
            kind, ch, _, setting, value = struct.unpack('<IBBBB', cpu.mu.mem_read(data, 8))
            log.append((cpu.r32(mx + 4), port, kind, ch, setting, value))
            return 0
        return record

    for port in PORTS:
        e.stub(b.sym('fw_midi_' + port), stock(port))

    def msg(port, kind, note, vel=0, row=None, ch=0):
        e.write(message, struct.pack('<IBBBB', kind, ch, 0, note, vel))
        e.w8(j + 71, 0 if row is None else row + 9)
        p.call('cfw_midi_' + port, dev[port], message)
        e.w8(j + 71, 0)

    dest = j + jam_layout(profile)['dest']
    original = bytes(e.mu.mem_read(dest, 8))
    for held in (False, True):
        if held:
            assert p.call('cfw_jam_pad', p.app + b.APP_LISTENER, 10, 0)
        p.call('cfw_mfx_tick')
        log.clear()
        expected = []
        for port in order:
            for k, note, velocity in ((4, 60, 90), (6, 74, 44), (5, 60, 0)):
                expected.append((e.r32(mx + 4), port, k, 0, note, velocity))
                msg(port, k, note, velocity)
                for _ in range(8):
                    p.call('cfw_mfx_tick')
        for _ in range(200):
            p.call('cfw_mfx_tick')
        assert log == expected, log
        assert bytes(e.mu.mem_read(dest, 8)) == original
        assert not any(e.r8(j + 111 + i * 16) or e.r8(j + 112 + i * 16) for i in range(12))
        print(profile, 'scene held', held, 'source zero forwarded', len(log))
        if held:
            assert warnings[-1] == 'Echo 1/16'
            for index, port in enumerate(order):
                if index:
                    assert p.call('cfw_jam_pad', p.app + b.APP_LISTENER, 10, 0)
                    p.call('cfw_mfx_tick')
                log.clear()
                msg(port, 4, 60, 90, row=0)
                msg(port, 5, 60)
                for _ in range(44):
                    p.call('cfw_mfx_tick')
                assert p.call('cfw_jam_pad', p.app + b.APP_LISTENER, 10, 1)
                p.call('cfw_mfx_tick')
                assert [r[1:] for r in log] == [(port, k, 0, 60, value)
                                                 for k, value in ((4, 90), (5, 0), (4, 63), (5, 0))]
                print(profile, 'sequencer control builds one repeat before release', log)
    assert saved == bytes(e.mu.mem_read(p.save, SIZE))


class Route:
    """One explicit model input with two reserved ending records."""
    def __init__(self):
        self.live = False
        self.clock = False
        self.active = {}
        self.log = []

    def press(self, source, channel, pitch):
        key = source, channel, pitch
        if not self.live or not self.clock or key[:2] != ('physical', 1) or not 0 <= pitch <= 115:
            return False
        if key in self.active:
            self.release(*key)
        if len(self.active) == 2:
            return False
        self.active[key] = (2, pitch + 12)
        self.log.append(('on', *self.active[key]))
        return True

    def release(self, source, channel, pitch):
        dest = self.active.pop((source, channel, pitch), None)
        if dest:
            self.log.append(('off', *dest))

    def leave(self):
        for key in list(self.active):
            self.release(*key)
        self.live = self.clock = False


def matrix():
    for pitch in range(115):
        route = Route()
        key = 'physical', 1, pitch
        assert not route.press(*key)
        route.live = route.clock = True
        assert route.press(*key)
        assert not route.press('generated', 1, pitch)
        assert not route.press('physical', 2, pitch)
        assert not route.press('physical', 1, 116)
        assert route.press('physical', 1, pitch + 1)
        assert not route.press('physical', 1, (pitch + 2) % 116)
        assert route.press(*key)
        assert route.log[-2:] == [('off', 2, pitch + 12), ('on', 2, pitch + 12)]
        route.clock = False
        assert not route.press(*key)
        route.release('generated', 1, pitch)
        assert len(route.active) == 2
        route.release(*key)
        assert route.log[-1] == ('off', 2, pitch + 12)
        route.leave()
        assert route.log[-1] == ('off', 2, pitch + 13) and not route.active
        count = len(route.log)
        route.live = route.clock = True
        route.release(*key)
        assert len(route.log) == count
        open_notes = set()
        for kind, ch, note in route.log:
            assert ch == 2 and 0 <= note < 128
            if kind == 'on':
                assert note not in open_notes
                open_notes.add(note)
            else:
                open_notes.remove(note)
        assert not open_notes
        assert route.press(*key) and route.press('physical', 1, pitch + 1)
        route.leave()
        assert route.log[-2:] == [('off', 2, pitch + 12), ('off', 2, pitch + 13)]
        assert not route.active
        count = len(route.log)
        route.live = route.clock = True
        route.release(*key)
        route.release('physical', 1, pitch + 1)
        assert len(route.log) == count
        assert route.press(*key)
        route.release(*key)
        assert route.log[count:] == [('on', 2, pitch + 12), ('off', 2, pitch + 12)]
    print('HOST ONLY 115 pitch pairs, release at capacity, clock loss and reconnect')


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        for order in (PORTS, PORTS[::-1]):
            run(Path(sys.argv[1]), target, order)
    matrix()
