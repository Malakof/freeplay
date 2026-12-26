#!/usr/bin/env python3
"""J42. Distinguish stock gate expiry and direct releases in the linked ARM images.

Run with a build root containing Play+ and Play outputs. No boot or virtual card.
Only the device objects, settings, Jam state and MIDI sinks are fixtures.
"""
from pathlib import Path
import hashlib
import struct
import sys

from test_j23_lfo import A, Emu, PLUS, RT, K66, PPF, boards, read_map

ON, OFF, CC = 4, 5, 6
ECHO, ARP = 0x98000a22, 0x98000a21
# Stock expiry routines and MIDI output vtables from vdev_step_octave.py.
SITES = {
    PLUS: (0x60030000, 'link.map', 0x6010d7c8, 0x60076bf8, 0x60076f18),
    RT: (0x60020000, 'link_rt1062.map', 0x60070e2c, 0x600c1214, 0x600c1534),
    K66: (0, 'link_k66.map', 0x4b21c, 0x9aa8c, 0x9ad40),
}


class Rig:
    def __init__(self, root, profile):
        folder = root / (PLUS if profile == PLUS else K66)
        base, mapname, self.expire, jack, usb = SITES[profile]
        ppf, = folder.glob('*.ppf')
        print(profile, hashlib.sha256(ppf.read_bytes()).hexdigest())
        self.sym = sym = read_map(folder / mapname)[0]
        self.e = e = Emu(PPF(ppf).image(base), base, ram=[(0x1fff0000, 0x70000)],
                         stack_top=0x2005f000, count_instructions=False,
                         cpu=A.UC_CPU_ARM_CORTEX_M4 if profile == K66 else A.UC_CPU_ARM_CORTEX_M7)
        b = boards.Board(profile)
        self.trace = []
        self.table = []
        ram = b.sym('cfw_ram')
        self.save, self.jam, self.msg = e.alloc(2376), e.alloc(4120), e.alloc(64)
        e.w32(self.jam, e.alloc(16 * b.BUF_TRACK_STRIDE))
        self.step = e.r32(self.jam)
        self.step += b.BUF_STEP0 + 8*b.BUF_TRACK_STRIDE
        e.stub(sym['cfw_mod_save_data'], lambda *_: self.save)
        e.stub(sym['cfw_jam_state'], lambda *_: self.jam)
        e.stub(sym['cfw_view_state'], lambda *_: 0)
        if profile != K66:
            e.stub(sym['cfw_state_new'], lambda e, size, *_: e.alloc(size))
        e.call(sym['cfw_ram_check'])
        e.w8(ram + 51, 1)
        e.call(sym['cfw_mfx_main'], e.alloc(0x5000))
        self.mx = e.r32(ram + 156)
        assert self.mx and e.r32(self.mx) == 0x4d465831
        e.w32(self.mx + 8, 8192)  # 16 callbacks to the repeat and 8 to its end.
        for port, vt in enumerate((jack, usb)):
            dev = e.alloc(16)
            e.w32(dev, vt)
            name = 'cfw_midi_' + ('jack', 'usb')[port]
            assert e.r32(vt) == (sym[('cfw_g_' if profile == K66 else '') + name] | 1)
            self.table.append(dev)
            e.stub(b.code(('fw_midi_jack', 'fw_midi_usb')[port]), self.hear)
        if profile == PLUS:
            dev = e.alloc(24) + 8
            e.w32(dev, e.fake_vtable({0: sym['cfw_synth_in8'] | 1}))
            self.table.append(dev)
            e.stub(0x600ddf44, self.hear)

    def hear(self, e, dev, ptr, *_):
        assert not e.mu.reg_read(A.UC_ARM_REG_PRIMASK)
        port = self.table.index(dev) if dev in self.table else 2
        if port == 2:
            assert dev == self.table[2] - 8
        k, ch, pad, n, v = struct.unpack('<IBBBB', e.mu.mem_read(ptr, 8))
        self.trace.append((port, ch, OFF if k == ON and not v else k, n, v))

    def event(self, route, kind, n, velocity=0, *, expiry=False, grid=False, step=True):
        port, ch = route
        e, ptr, dev = self.e, self.msg, self.table[port]
        packet = struct.pack('<IBBBB', kind, ch, 0, n, velocity)
        if expiry:
            gate = ptr + 16
            e.write(ptr, struct.pack('<III', gate, gate + 24, gate + 24))
            e.write(gate, struct.pack('<I', 1) + packet + struct.pack('<III', dev, self.step if step else 0, 0))
            e.call(self.expire, ptr, 1)
            assert e.r32(ptr + 4) == gate
        else:
            e.write(ptr, packet)
            if grid:
                e.w8(self.jam + 71, 9)
                e.w8(self.jam + 1457, 1)
            e.call(e.r32(e.r32(dev)), dev, ptr)
            e.w8(self.jam + 71, 0)
            e.w8(self.jam + 1457, 0)
        assert not e.mu.reg_read(A.UC_ARM_REG_PRIMASK)

    def cfg(self, route, word):
        port, ch = route
        self.e.w32(self.save + (1332 if port == 2 else 588) + ch*4, word)

    def tick(self, times):
        for _ in range(times):
            self.e.call(self.sym['cfw_mfx_tick'])

    def want(self, route, *events):
        expected = [(*route, *evt) for evt in events]
        assert self.trace == expected, (self.trace, expected)
        self.trace.clear()


def echo(x, route, pitch=48):
    x.cfg(route, ECHO)
    x.event(route, ON, pitch - 12, 90)
    x.event(route, OFF, pitch - 12, 73)
    x.want(route, (ON, pitch - 12, 90), (OFF, pitch - 12, 73))
    x.tick(16)
    x.want(route, (ON, pitch, 90))


def finish(x, route, count, pitch=48):
    x.tick(7)
    x.want(route)
    x.tick(1)
    x.want(route, *[(OFF, pitch, 0)] * count)


def interrupted(x, route, copies=1):
    x.cfg(route, ARP)
    for _ in range(copies):
        x.event(route, ON, 48, 95, grid=True)
    x.tick(1)
    x.event(route, CC, 123)
    x.want(route, (ON, 48, 95), (OFF, 48, 0), (CC, 123, 0))


def expiry(x, route):
    # A stopped Echo-only channel never held an ARP chord. After a repeat
    # starts, a direct Off and a scheduled gate need different treatment.
    x.cfg(route, ECHO)
    x.event(route, ON, 48, 95, grid=True)
    x.event(route, CC, 123)
    x.want(route, (ON, 48, 95), (CC, 123, 0))
    echo(x, route)
    x.event(route, OFF, 48, 76)
    x.want(route, (OFF, 48, 76))
    x.event(route, OFF, 48, 63, expiry=True, step=False)
    x.want(route, (OFF, 48, 63))
    x.event(route, OFF, 48, 95, expiry=True)
    finish(x, route, 2)
    # A fresh sequencer attack clears only its own channel's stop evidence.
    x.cfg(route, 0)
    x.event(route, ON, 48, 103, grid=True)
    x.want(route, (ON, 48, 103))
    echo(x, route)
    x.event(route, OFF, 48, 93, expiry=True)
    x.want(route, (OFF, 48, 93))
    finish(x, route, 1)
    # An interrupted ARP claim does not survive reattacking that pitch.
    interrupted(x, route, 2)
    x.cfg(route, 0)
    x.event(route, ON, 48, 102)
    x.want(route, (ON, 48, 102))
    echo(x, route)
    x.event(route, OFF, 48, 47)
    x.want(route, (OFF, 48, 47))
    finish(x, route, 1)


def groups(x):
    routes = [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)]
    for route in routes:
        interrupted(x, route, 8)
    for route in routes:
        echo(x, route)
        # Existing ARP claims are independent of stock gate identity.
        for velocity in range(1, 9):
            x.event(route, OFF, 48, velocity)
        x.event(route, OFF, 48, 91)
        x.want(route, (OFF, 48, 91))
        finish(x, route, 9)
    # Even eviction by a sixth group cannot remove the stock return site.
    for route in routes + [(1, 2)]:
        interrupted(x, route)
    r = routes[0]
    echo(x, r)
    x.event(r, OFF, 48, 50)
    x.want(r, (OFF, 48, 50))
    x.event(r, ON, 48, 0, expiry=True)
    finish(x, r, 2)


def timeout(x):
    r = (0, 4)
    interrupted(x, r)
    x.tick(2758)
    echo(x, r)
    # The unlabelled claim has expired. The physical gate still proves
    # a sequencer release until the same channel resumes on the grid.
    x.event(r, OFF, 48, 92)
    x.want(r, (OFF, 48, 92))
    x.event(r, OFF, 48, 95, expiry=True)
    finish(x, r, 2)


def capacity(x, stop):
    # Two sounding repeats keep two release slots. Fifteen queued pairs
    # fill the remaining thirty slots. The sixteenth pair must be dropped.
    r = (0, 15)
    x.cfg(r, ECHO)
    x.event(r, CC, 123)
    x.want(r, (CC, 123, 0))
    x.e.w32(x.mx + 4, (1 << 32) - 20*128)
    for note in (36, 37):
        x.event(r, ON, note, 85)
        x.event(r, OFF, note)
        x.want(r, (ON, note, 85), (OFF, note, 0))
    x.tick(16)
    x.want(r, (ON, 48, 85), (ON, 49, 85))
    for note in range(60, 76):
        x.event(r, ON, note, 85)
        x.event(r, OFF, note)
        x.want(r, (ON, note, 85), (OFF, note, 0))
    for velocity in range(1, 9):
        x.event(r, OFF, 48, velocity, expiry=True)
    x.event(r, OFF, 48, 123, expiry=True)
    x.want(r, (OFF, 48, 123))
    burst = [(OFF, 48, 0)] * 9 + [(OFF, 49, 0)]
    if stop:
        x.event(r, CC, 123)
        x.want(r, *burst, (CC, 123, 0))
        x.event(r, CC, 123)
        x.want(r, (CC, 123, 0))
    else:
        x.tick(8)
        x.want(r, *burst)
        x.tick(8)
        x.want(r, *[(ON, p, 85) for p in range(72, 87)])
        x.tick(8)
        x.want(r, *[(OFF, p, 0) for p in range(72, 87)])
    x.tick(32)
    x.want(r)


def routes(x):
    # Same pitch on three routes. Only Jack channel 16 has received Stop.
    stopped, other, usb = (0, 15), (0, 14), (1, 15)
    x.cfg(stopped, ECHO)
    x.event(stopped, ON, 48, 93, grid=True)
    x.event(stopped, CC, 123)
    x.want(stopped, (ON, 48, 93), (CC, 123, 0))
    for route in (other, usb):
        x.cfg(route, 0)
        x.event(route, ON, 48, 93, grid=True)
        x.want(route, (ON, 48, 93))
        echo(x, route)
        x.event(route, OFF, 48, 92, expiry=True)
        x.want(route, (OFF, 48, 92))
        finish(x, route, 1)
    echo(x, stopped)
    x.event(stopped, OFF, 48, 95, expiry=True)
    finish(x, stopped, 2)


def run(root, profile):
    x = Rig(root, profile)
    for port in range(len(x.table)):
        expiry(x, (port, 0))
    print('PASS Echo-only stock expiry, direct release, restart and retrigger on', len(x.table), 'ports')
    groups(x)
    print('PASS five stopped groups of eight, eviction and zero-velocity stock release')
    routes(x)
    timeout(x)
    for stop in (False, True):
        capacity(x, stop)
    print('PASS timeout, route isolation, 32 slots, eight deferred, ninth immediate, clock wrap and second Stop')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O: test_j42_voices.py BUILD_ROOT')
    for profile in (PLUS, RT, K66):
        run(Path(sys.argv[1]), profile)
