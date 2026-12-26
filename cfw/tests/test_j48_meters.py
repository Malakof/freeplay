#!/usr/bin/env python3
"""Check linked USB meters, redraw requests and FX order without a boot or a USB host.

Use --legacy on a control with the original stale meter behaviour.
"""
import argparse
import hashlib
from math import isqrt
from pathlib import Path
import struct
from test_j23_lfo import Probe, PLUS, RT, K66, A, SIZE

OUT, INPUT, REC = range(3)
PEAK, FETCHED, FIRST, COUNT, SHOWN = 796, 829, 831, 832, 836


def level(v, scale):
    return ((isqrt(min(v, 32767) << 17) + 2) * scale) >> 16


def fill(v, width):
    if not width:
        return level(v, 30)
    pixels = level(v, 1000) * width // 1000
    return max(4, pixels) if width in (102, 130) and pixels else pixels


def boundaries(width):
    # Check every level in the reference and replay both sides of each
    # visible transition through the linked frame routine.
    values = {0, 1, 511, 1023, 1024, 2047, 32767, 32768, 65535}
    last = 0
    for v in range(1, 65536):
        current = fill(v, width)
        assert current >= last
        if current != last:
            values.update([v - 1, v])
        last = current
    return sorted(values)


class Meter:
    def __init__(self, root, profile):
        image, = (root / profile.replace('-rt', '-k66')).glob('*.ppf')
        print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
        p = self.p = Probe(root, profile)
        self.saved = p.load()
        e, b = self.e, self.b = p.e, p.b
        self.profile = profile
        self.pairs = 14 if profile == PLUS else 11
        self.outputs = 1 if profile == K66 else self.pairs
        self.ram = b.sym('cfw_ram')
        self.clock, self.frames = 0, []
        self.scr, self.u, self.mix, self.node, self.table, self.fx = [e.alloc(n) for n in (256, 4096, 512, 8, 8, 256)]
        e.write(self.u, bytes(4096))
        e.w32(self.u, 0x55534231)
        e.w32(self.ram + 0x98, self.u)
        e.w8(self.ram + 0x31, 14)  # view.wmode = WMODE_USB
        e.w8(self.scr + 0x28, 1)
        e.w32(self.node, self.table)
        e.write(self.fx, bytes(256))
        e.stub(p.sym['ui_anim'], lambda *_: self.frames.append(self.clock) or 0)
        if profile != K66:
            self.stems = b.sym('fw_usb_stems') if profile == PLUS else b.USBD_STEMS
            if profile == RT and not any(lo <= self.stems <= hi for lo, hi, _ in e.mu.mem_regions()):
                e.mu.mem_map(self.stems, 8192)
            e.write(self.stems, bytes(128 * self.outputs * 4))

    def enter(self, page):
        self.p.call('cfw_usb_enter', self.scr, page)
        assert self.tick() and not self.tick()

    def peak(self, i, v):
        self.e.write(self.u + PEAK + 2 * i, struct.pack('<H', v))

    def shown(self, i):
        return struct.unpack('<H', self.e.mu.mem_read(self.u + SHOWN + 2 * i, 2))[0]

    def tick(self, dt=30):
        self.clock = (self.clock + dt) & 0xffffffff
        self.e.w32(self.b.sym('fw_millis'), self.clock)
        self.frames.clear()
        self.p.call('cfw_usb_tick')
        assert len(self.frames) <= 1
        return bool(self.frames)

    def mix_block(self, host, dry=0, reverse=False):
        e, u, p = self.e, self.u, self.p
        e.w8(u + FETCHED, 1)
        e.w8(u + COUNT, 0)
        e.write(u + 4, struct.pack('<h', host) * 128 + bytes(256))
        e.write(self.mix, struct.pack('<h', dry) * 128 + bytes(256))
        if self.profile != K66:
            e.write(self.stems, struct.pack('<h', dry))
        for reverb in (not reverse, reverse):
            e.w32(self.table, self.b.sym('fw_fx_reverb_entry') if reverb else 0)
            p.call('cfw_usb_fx_in', self.node, self.fx)
        assert e.r8(u + FIRST) == int(not reverse)
        assert p.call('cfw_usb_mix', self.mix, self.mix + 256, 128)


def run(root, profile, legacy):
    m = Meter(root, profile)
    e, p = m.e, m.p
    m.mix_block(0)
    # Observe the actual drawing calls. ui_bar is linked and runs its
    # final pixel rounding. Panel transport, fonts and furniture are out.
    rects, labels = [], []

    def rect(cpu, c, x, y, x1):
        rects.append((c, x, y, x1 - x))
        return 0

    def text(cpu, x, y, font, colour):
        labels.append(cpu.cstr(cpu.r32(cpu.mu.reg_read(A.UC_ARM_REG_SP) + 4)))
        return 0

    for symbol in ('ui_begin', 'ui_end', 'ui_leftkeys', 'ui_chip'):
        e.stub(p.sym[symbol], lambda *_: 0)
    e.stub(p.sym['ui_rect'], rect)
    e.stub(p.sym['ui_text'], text)

    def draw():
        rects.clear()
        labels.clear()
        p.call('cfw_usb_render', 0)
        return [s for s in labels if s in ('Reverb', 'Delay')]

    for page in (OUT, INPUT, REC):
        m.enter(page)
        m.mix_block(511, 511)
        assert not m.tick(29)
        assert m.tick(1) != legacy
        assert m.shown(m.pairs) == 511
        draw()
        if page == OUT:
            assert (0x3fcf6e, 38, 204, fill(511, 102)) in rects
        else:
            assert sum(c == 0x3fcf6e and y == (46 if page == INPUT else 152) for c, x, y, w in rects) == 3
        m.mix_block(511, 511)
        assert not m.tick(37)
        m.mix_block(0)
        assert m.tick() != legacy
        assert not m.tick()
        m.peak(m.pairs, 2047)
        assert m.tick()
        assert m.tick() and m.shown(m.pairs) == 847
        draw()
        if page != OUT:
            assert sum(c == 0x3fcf6e and y == (46 if page == INPUT else 152) for c, x, y, w in rects) == 4
        assert m.tick() != legacy and m.shown(m.pairs) == 0
        print(profile, 'page', page, 'quiet 511, fall 2047 to 847 to zero', 'stale' if legacy else 'redrawn')

        visible = page == OUT and profile != K66
        for reverse in (True, False):
            m.mix_block(0, reverse=reverse)
            assert m.tick() == (visible and not legacy)
            expected = ['Delay', 'Reverb'] if reverse else ['Reverb', 'Delay']
            assert draw() == (expected if visible else [])
            assert not m.tick()
        print(profile, 'page', page, 'FX order, two visible labels' if visible else 'no FX labels')
        if not legacy:
            tests = [(m.pairs, 0), (m.pairs + 1, 0)]
            if page == OUT:
                tests = [(0, 114), (m.pairs, 102), (m.pairs + 1, 130)]
                if profile != K66:
                    tests.append((m.outputs - 1, 142))
            for index, width in tests:
                previous = 0
                changes = 0
                for value in boundaries(width):
                    m.peak(index, value)
                    current = fill(value, width)
                    assert m.tick() == (current != previous), (page, index, width, value, previous, current)
                    assert m.shown(index) == value
                    if current != previous:
                        changes += 1
                    previous = current
                assert m.tick(1800) and m.shown(index) == 0
                print(profile, 'page', page, 'index, width, transitions', index, width, changes)
            if page != OUT or profile == K66:
                m.peak(1, 16384)
                assert not m.tick() and not m.tick(1800)
    assert bytes(e.mu.mem_read(p.save, SIZE)) == m.saved
    print(profile, 'PASS quiet USB frame, pages, FX order and unchanged settings')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--legacy', action='store_true')
    args = parser.parse_args()
    for target in (PLUS, RT, K66):
        run(args.root, target, args.legacy)
