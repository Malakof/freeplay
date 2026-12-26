#!/usr/bin/env python3
"""Compare C13 Loop with the bounded rotation trial. No panel or physical MIDI.

Run with two build roots. All channel groups are logical dispatch calls,
including the third group on boards without internal synth voices.
"""
from collections import Counter
import hashlib
from pathlib import Path
import struct
import sys
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PRIMASK
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j39_priority import offsets


class Loop:
    def __init__(self, root, profile, fair):
        self.fair = fair
        self.profile = profile
        image, = (root / profile.replace('-rt', '-k66')).glob('*.ppf')
        print(profile, root.name, hashlib.sha256(image.read_bytes()).hexdigest())
        p = self.p = Probe(root, profile)
        self.saved = p.load()
        e, b = self.e, self.b = p.e, p.b
        self.j = p.call('cfw_jam_state')
        self.at = {key: self.j + value for key, value in offsets(profile).items()}
        del e.stubs[p.sym['cfw_jam_stop'] & ~1]
        e.stub(p.sym['cfw_jam_send'], lambda cpu, ch, k, n, v: self.sent.append((ch, k, n, v)) or 0)
        if 'cfw_state_new' in p.sym:
            e.stub(p.sym['cfw_state_new'], lambda cpu, n, *_: cpu.alloc(n))
        # Declare a remote input at the menu interface. The effect clock
        # consumes project BPM, which the stock code may update separately.
        ctrl = p.app + b.APP_CTRL
        clock, dirty = e.alloc(64), e.alloc(512)
        self.clock_queries = []
        vt = e.fake_vtable({b.CLOCK_VT_TEMPO: (lambda *_: self.clock_queries.append(1) or 0, 'clock')},
                           size=0x100)
        e.w32(clock, vt)
        e.w32(ctrl + b.CTRL_CLOCK, clock)
        e.w32(ctrl + b.CTRL_DIRTY_A, dirty)
        e.w8(dirty + b.CTRL_EXT_TEMPO, 1)
        self.project_tempo(120, 22050)
        self.reset()

    def project_tempo(self, bpm, expected):
        self.e.write(self.p.project + self.b.PROJ_TEMPO, struct.pack('<f', bpm))
        self.p.call('cfw_mfx_main', self.p.app)
        self.mx = self.e.r32(self.b.sym('cfw_ram') + 0x9c)
        assert self.mx and self.e.r32(self.mx + 8) == expected

    def reset(self):
        e, a = self.e, self.at
        self.sent, self.held, self.by_velocity = [], Counter(), Counter()
        self.now, self.wait, self.longest = 512, [0] * 32, 0
        self.p.call('cfw_jam_stop')
        self.tick(22050)
        e.w8(a['write'], 0)
        e.w8(a['mute'], 0)
        e.w8(a['loop_priority'], 1)

    def fill(self, ports, beat, duplicate=False, stagger=False):
        for i, port in enumerate(ports):
            self.e.w8(self.at['source'], 9)
            pitch = 60 if duplicate else 36 + i
            at = 128 + (i // 11) * 128 if stagger else 128
            self.p.call('cfw_jam_route', port * 16, pitch, 40 + i, at, beat)
        self.e.w8(self.at['source'], 0)
        for i, port in enumerate(ports):
            pitch = 60 if duplicate else 36 + i
            at = 256 + (i // 11) * 128 if stagger else 256
            self.p.call('cfw_loop_off', self.j, port * 16, pitch, at)
        self.now = 512

    def start(self, pad=40, rows=1, serial=1):
        self.e.w32(self.at['request'], (serial << 16) | (rows << 8) | pad)

    def tick(self, beat, engine=False):
        self.sent.clear()
        if engine:
            self.e.w32(self.mx + 4, self.now - 128)
            self.p.call('cfw_mfx_tick')
        else:
            self.p.call('cfw_jam_audio', self.now, beat)
        self.now = (self.now + 128) & 0xffffffff
        counts = [0, 0, 0]
        for ch, kind, n, v in self.sent:
            if kind == 4:
                counts[ch >> 4] += 1
                self.held[ch, n] += 1
                self.by_velocity[v] += 1
            else:
                assert kind == 5 and self.held[ch, n] > 0
                self.held[ch, n] -= 1
        assert all(got <= cap for got, cap in zip(counts, (2, 2, 4)))
        states = bytes(self.e.mu.mem_read(self.at['hist'], 32 * 16))[15::16]
        assert states.count(3) <= int(self.fair) and max(states) <= (3 if self.fair else 2)
        assert sum(self.held.values()) == states.count(1)
        for i, state in enumerate(states):
            if state < 2:
                self.wait[i] = 0
            elif beat:
                self.wait[i] += 1
        self.longest = max(self.longest, max(self.wait))
        if self.fair:
            assert self.longest <= 15, (counts, states, self.longest)
        return tuple(self.sent)

    def stop(self, via_stop=False):
        if via_stop:
            self.p.call('cfw_jam_stop')
        else:
            self.e.w32(self.at['request'], 0)
        self.tick(22050)
        assert not self.e.r8(self.at['frozen']) and not any(self.held.values()) and not any(self.wait)
        assert not self.tick(22050)
        assert self.saved == bytes(self.e.mu.mem_read(self.p.save, SIZE))

    def measure(self, beat):
        counts = [0, 0]

        def count(mu, address, size, data):
            counts[0] += 1
            counts[1] += int(mu.reg_read(UC_ARM_REG_PRIMASK) != 0)

        hook = self.e.mu.hook_add(UC_HOOK_CODE, count)
        try:
            self.tick(beat)
        finally:
            self.e.mu.hook_del(hook)
        return tuple(counts)


def run(root, profile, fair):
    x = Loop(root, profile, fair)
    ordinary = []
    for pad in range(33, 49):
        x.reset()
        x.fill([0, 1, 2, 0, 1, 2, 2, 2], 12288)
        x.start(pad)
        trace = tuple(x.tick(12288) for _ in range(110))
        assert x.longest == 0 and len(x.by_velocity) == 8
        ordinary.append(trace)
        x.stop()
    print(profile, 'PASS all 16 cuts under budget')
    for port in range(3):
        for beat in (4095, 12288, 22050):
            x.reset()
            x.fill([port] * 32, beat)
            x.start()
            for _ in range(96):
                x.tick(beat)
            x.stop(via_stop=True)
            sizes = [x.by_velocity[v] for v in range(40, 72)]
            assert (len(x.by_velocity) == 32) == fair
            assert sum(sizes) == (190 if beat == 22050 else 192) * (2 if port == 2 else 1)
            if fair:
                assert max(sizes) - min(sizes) <= 1
            print(profile, 'group, beat, reached, min, max, total, longest wait',
                  port, beat, len(x.by_velocity), min(sizes), max(sizes), sum(sizes), x.longest)
    # A deferred slot must get a turn within 15 further active blocks,
    # including when new attacks compete at different rates on each bus.
    for ports in ([0, 1, 2, 0] * 8, [0] * 19 + [1] * 10 + [2] * 3, [0] * 30 + [1, 2]):
        x.reset()
        x.fill(ports, 12288)
        x.start()
        for i in range(100):
            x.tick((22050, 12288, 6616, 4095)[i % 4])
        x.stop()
        if fair:
            assert len(x.by_velocity) == 32
        print(profile, 'mix, reached, longest wait', list(Counter(ports).values()), len(x.by_velocity), x.longest)
    for pad in (40, 48):
        x.reset()
        x.fill([0] * 32, 12288, stagger=True)
        x.start(pad)
        for _ in range(300):  # more than one 288-tick phase wrap
            x.tick(12288)
        x.stop()
        if fair:
            assert len(x.by_velocity) == 32
        print(profile, 'staggered cut, reached, longest wait', pad, len(x.by_velocity), x.longest)
    for duplicate in (True, False):
        x.reset()
        x.fill([0] * 32, 12288, duplicate)
        x.start()
        for i in range(96):
            if i == 19:
                x.start(48, serial=2)
            if i in (38, 42):
                x.e.w8(x.at['mute'], int(i == 38))
            if i in (64, 69):
                x.start(40, 2 if i == 64 else 1, i)
            events = x.tick(12288)
            if 38 <= i < 42 or 64 <= i < 69:
                assert all(k == 5 for _, k, _, _ in events)
                assert not any(x.held.values()) and not any(x.wait)
        x.stop(via_stop=duplicate)
        if fair:
            assert len(x.by_velocity) == 32
    print(profile, 'PASS attack counts balanced by channel and pitch, unison, mute, selection, reverse, Stop')
    x.reset()
    x.fill([0] * 32, 22050)
    x.start()
    for bpm, beat in ((120, 22050), (90, 29400), (180, 14700), (0, 22050)):
        x.project_tempo(bpm, beat)
        for _ in range(24):
            x.tick(beat, engine=True)
    assert not x.clock_queries
    events = x.tick(0)
    assert not any(x.held.values()) and all(k == 5 for _, k, _, _ in events)
    assert not x.tick(0)
    for _ in range(32):
        x.tick(22050)
    x.stop()
    print(profile, 'PASS project 120/90/180/invalid, remote callback unqueried, synthetic zero and resume')
    x.reset()
    x.fill([0] * 32, 12288)
    x.start()
    print(profile, 'instructions and masked, first and next three', [x.measure(12288) for _ in range(4)])
    x.stop()
    return ordinary


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        before = run(Path(sys.argv[1]), target, False)
        after = run(Path(sys.argv[2]), target, True)
        assert before == after
        print(target, 'PASS stable dispatch sequence without overload')
