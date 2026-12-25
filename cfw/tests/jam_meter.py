#!/usr/bin/env python3
"""Exercise the linked audio callback and header on all three profiles, with a synthetic clock.

Usage: python3 cfw/tests/jam_meter.py <Play+ build dir> <universal Play build dir>
No SD, boot or hardware timing. The stock DMA handler runs the actual patched
callback. Only the render vtable and Play+ USB sinks are substituted. Never
write sums, block counts or durations into the profiler.
"""
import argparse
import json
from pathlib import Path
import struct
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, arm_const as arm

CFW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CFW / 'tools'))
from emu import Emu, RET  # noqa: E402
from link import load_symbols  # noqa: E402
from ppf import PPF  # noqa: E402

MASK = 0xffffffff
DWT = 0xe0001004
PATTERN = 0x20016000
CANARY = b'?' * 8
LEFT, RIGHT = b'\x61\x10', b'\x87\xdc'


class Callback:
    def __init__(self, build, target, config, img, mhz=None):
        plus, k66 = 'plus' in target.name, img['name'] == 'k66'
        self.k66, self.plus = k66, plus
        self.name = f"{target.name}/{img['name']}"
        mp = build / ('link.map' if plus else f"link_{img['name']}.map")
        self.sym = sym = {row[1]: int(row[0], 16) for line in mp.read_text().splitlines()
                          if len(row := line.split()) == 2 and row[0].startswith('0x')}
        for ld in img['symbols']:
            sym.update(load_symbols(str(target / ld)))
        base = int(img['base'], 0)
        image = PPF(str(build / config['output'])).image(base)
        stack, = struct.unpack_from('<I', image)
        mem = [(0x1fff0000, 0x40000)] if k66 else [(0x20000000, 0x70000)]
        mirrors = []
        if plus:
            mem.append((0, 0x20000))
            mirrors.append((8, 0x6017625c, 0x144f0))
        if not k66:
            mirrors.append((0x20000000, 0x6018a74c if plus else 0x600d3be4, 0x22e8 if plus else 0x1478))
        self.e = e = Emu(image, base, mirrors=mirrors, ram=mem, stack_top=stack,
                         cpu=arm.UC_CPU_ARM_CORTEX_M4 if k66 else arm.UC_CPU_ARM_CORTEX_M7, count_instructions=False)
        e.mu.mem_map(0xe0000000, 0x100000)
        e.mu.mem_map(0x40000000, 0x100000)
        self.mhz = 180
        if not k66:
            # Stock calibrates its timebase from the system clock at boot.
            self.cal = 0x20005a10 if plus else 0x20002e10
            assert e.r32(0x200000c4) == 528000000
            if mhz:
                e.w32(0x200000c4, mhz * 1000000)
            e.call(0x600b12c4 if plus else 0x600283ac, self.cal)
            self.mhz = e.r32(self.cal + 4)
            assert e.r32(0xe000edfc) & 0x01000000 and e.r32(0xe0001000) & 1
            assert self.mhz == (mhz or 528) and e.r32(self.cal) == MASK // self.mhz
        self.ram = ram = sym['cfw_ram']
        e.call(sym['cfw_ram_check'])
        e.w8(ram + 51, 1)  # cached successful ext check
        if k66:
            assert e.call(sym['cfw_guard_ok']) == 1
        self.prof = sym['fw_jam_prof']
        self.dma = 0x13a18 if plus else 0x232c if k66 else 0x60021240
        callback = 0x600ad378 if plus else 0xba18 if k66 else 0x600245f8
        e.w32(0x2000301c if plus else 0x20000434 if k66 else 0x2000201c, callback | 1)
        if k66:
            e.w32(0x20000438, 0x40009000)
        self.events = []
        self.driver = 0x20018000
        e.w32(self.driver, e.fake_vtable({12 if plus else 8: (self.render, 'render')}))
        e.w32(sym['fw_audio_obj'], self.driver)
        if plus:
            e.stub(sym['fw_usb_push'], lambda *_: self.advance(0), 'USB push')
            e.stub(sym['fw_usb_in_mix'], lambda *_: self.advance(2), 'USB mix')
        else:
            for index, name in [(0, 'cfw_usb_fetch'), (2, 'cfw_usbk_post' if k66 else 'cfw_usbd_post')]:
                pc = sym[name] & ~1
                e.mu.hook_add(UC_HOOK_CODE, lambda *_, i=index: self.advance(i), begin=pc, end=pc)
        pages, self.mod = 0x20010000, 0x20011000
        e.w32(ram + 0x80, pages)
        e.w32(pages, 0x50414732)  # PAG2, includes the Fixed Sample preview
        e.w32(pages + 268 + 4, self.mod)
        e.w32(self.mod, 0x4d4f4432 if 'cfw_lfo_trigger' in sym else 0x4d4f4431)
        self.jam = e.call(sym['cfw_jam_state'])
        assert self.mod < self.jam < self.mod + 16384
        rows = {}

        def bind(emu, obj, menu, label, value):
            rows[emu.cstr(label)] = value
            return obj

        e.stub(sym['fw_operator_new'], lambda emu, size, *_: emu.alloc(size))
        e.stub(sym['fw_menu_option_init'], bind)
        e.call(sym['cfw_jam_menu'], e.alloc(64), e.alloc(64))
        self.option = rows['Audio CPU']
        assert self.jam <= self.option < self.jam + 4120

    def clock(self, us):
        self.now = us
        e, mhz, addr = self.e, self.mhz, self.sym['fw_millis']
        millis, remainder = divmod(us, 1000)
        e.w32(addr, millis)
        e.w32(DWT, us * mhz + mhz // 2)
        if self.k66:
            e.w32(0xe000e018, 179999 - remainder * mhz)  # SysTick counts down
        else:
            e.w32(addr - 4, millis * 1000 * mhz)

    def advance(self, stage):
        self.events.append(stage)
        self.clock(self.now + self.parts[stage])
        if stage == 2 and self.fraction:
            self.e.w32(DWT, self.e.r32(DWT) + self.fraction)

    def render(self, emu, driver, left, right, count):
        assert driver == self.driver
        if self.plus:
            assert left == self.sym['fw_usb_stems'] and (right, count) == (128, 28)
            emu.write(left, (LEFT + RIGHT + bytes(52)) * 128)
        else:
            assert count == 128
            emu.write(left, LEFT * 128)
            emu.write(right, RIGHT * 128)
            if self.no_left:
                # The RT USB postprocessor's saved L pointer is unavailable.
                emu.w32(self.sym['cfw_usbd_lptr'], 0)
        self.advance(1)

    def block(self, us=1451, fraction=0, *, no_left=False):
        e = self.e
        before, count = e.r32(self.prof + 8), e.r32(self.prof + 12)
        self.events.clear()
        self.fraction = fraction
        self.no_left = no_left
        self.parts = (201, us - 451, 250) if us >= 451 else (0, us, 0)
        if no_left:
            self.parts = (201, us - 201, 0)
        start = self.now
        dma_in = self.sym['fw_audio_out'] + 512 * (count & 1)
        dma_out = self.sym['fw_audio_out'] + 512 * ((count + 1) & 1)
        e.w32(0x40009000 if self.k66 else 0x400e9000, dma_in)
        e.write(dma_out, b'?' * 512)
        e.call(self.dma)
        assert self.events == ([0, 1] if no_left else [0, 1, 2]) and self.now == start + us, (self.name, self.events)
        assert e.mu.mem_read(dma_out, 512) == (LEFT + RIGHT) * 128
        # Preserve stock profiler behaviour, including the M7 defect.
        delta = (us if self.k66 else start) & MASK
        assert e.r32(self.prof + 4) == delta, (start, delta, e.r32(self.prof + 4))
        assert e.r32(self.prof + 8) == (before + delta) & MASK
        assert e.r32(self.prof + 12) == (count + 1) & MASK
        assert e.mu.reg_read(arm.UC_ARM_REG_PRIMASK) == 0

    def read(self, mode=1):
        e = self.e
        e.w32(self.option, mode)
        e.write(PATTERN - 8, CANARY + b'Pattern 123\0' + CANARY)
        e.call(self.sym['cfw_jam_meter'], PATTERN)
        assert e.mu.mem_read(PATTERN - 8, 8) == e.mu.mem_read(PATTERN + 12, 8) == CANARY
        assert 0 in e.mu.mem_read(PATTERN, 12)
        return e.cstr(PATTERN, 12)

    def begin(self, start):
        self.clock(start)
        self.e.w32(self.ram + 4, start // 1000)
        assert self.read(0) == 'Pattern 123'
        assert self.read() == 'CPU --'

    def regression(self, start):
        self.begin(start)
        for i in range(344):
            self.clock(start + i * 128000000 // 44100)
            self.block()
        self.clock(start + 999000)
        assert self.read() == 'CPU --'
        self.clock(start + 1000000)
        result = self.read()
        assert result == 'CPU 50%', (self.name, self.mhz, start, '344 × 1451 µs', result)
        self.clock(start + 2000000)
        assert self.read() == 'CPU --'

    def views(self):
        return tuple(self.read(mode) for mode in range(1, 5))

    def timing(self):
        start = 10000000
        for duration, expected in [(0, '--'), (1, '0%'), (1000, '34%'), (2902, '100%'),
                                   (2903, '100%'), (7200, '248%'), (32100, '999+%')]:
            self.begin(start)
            self.clock(start + 500000)
            self.block(duration)
            self.clock(start + 1000000)
            late = '--' if not duration else str(int(duration > 2902))
            assert self.views() == ('CPU ' + expected, 'PK ' + expected, 'Late ' + late, 'Echo 0'), self.views()
        if not self.k66:
            # Test the two adjacent cycles that straddle the precise 128 / 44100 boundary.
            frac = 1280000 * self.mhz // 441 - 2902 * self.mhz
            for extra in [0, 1]:
                self.begin(start)
                self.block(2902, frac + extra)
                self.clock(start + 1000000)
                assert self.read(3) == 'Late ' + str(extra)
        # One spike can disappear in the mean. Hold the peak and cumulative
        # overrun count until Off. An idle window must never reuse the mean.
        self.begin(start)
        for i in range(344):
            self.clock(start + i * 128000000 // 44100)
            self.block(7200 if i == 343 else 1451)
        assert self.views() == ('CPU 51%', 'PK 248%', 'Late 1', 'Echo 0'), self.views()
        self.clock(start + 1500000)
        self.block(1000)
        self.clock(start + 2003000)
        assert self.views() == ('CPU 34%', 'PK 248%', 'Late 1', 'Echo 0')
        self.clock(start + 3003000)
        assert self.views() == ('CPU --', 'PK --', 'Late --', 'Echo 0')

    def pairing(self):
        e = self.e
        self.clock(10000000)
        e.w32(self.ram + 4, 10000)
        assert self.read(0) == 'Pattern 123'
        writes = []
        hook = e.mu.hook_add(UC_HOOK_MEM_WRITE, lambda mu, op, addr, *_: writes.append(addr),
                             begin=self.ram + 168, end=self.ram + 251)
        self.block()
        e.mu.hook_del(hook)
        assert not writes, writes
        self.begin(10000000)
        e.w32(self.sym['fw_audio_obj'], 0)
        e.call(self.dma)
        e.w32(self.sym['fw_audio_obj'], self.driver)
        e.call(self.sym['cfw_meter_end'])  # no matching start
        self.clock(11000000)
        assert self.read() == 'CPU --'
        self.block()
        e.call(self.sym['cfw_meter_end'])  # duplicate
        self.clock(12000000)
        assert self.read() == 'CPU 50%'
        if not self.k66:
            e.w8(self.ram + 51, 2)  # missing/invalid ext region
            before = bytes(e.mu.mem_read(self.ram + 168, 64))
            e.call(self.dma)
            assert e.mu.mem_read(self.ram + 168, 64) == before
            e.w8(self.ram + 51, 1)
            self.clock(13000000)
            assert self.read() == 'CPU --'

    def missing_left(self):
        if not self.k66 and not self.plus:
            self.begin(10000000)
            self.block(no_left=True)
            self.clock(11000000)
            view = self.views()
            assert view == ('CPU 50%', 'PK 50%', 'Late 0', 'Echo 0'), ('RT without USB L', view)

    def disarm(self):
        self.begin(10000000)
        e = self.e
        e.call(self.sym['cfw_meter_start'])
        assert self.read(0) == 'Pattern 123'
        e.call(self.sym['cfw_meter_end'])  # obsolete epoch
        calls = []
        pc = self.sym['cfw_meter_end'] & ~1
        hook = e.mu.hook_add(UC_HOOK_CODE, lambda *_: calls.append(pc), begin=pc, end=pc)
        e.mu.ctl_flush_tb()
        self.block()
        e.mu.hook_del(hook)
        assert not calls, (self.name, 'still armed after Off')

    def saturation(self):
        self.begin(10000000)
        # 29 windows cross the accumulator's u32 wrap on M7. Count 10,005
        # actual late blocks to check the saturated label at the threshold.
        for n in range(1, 10006):
            self.block(2903)
            if n % 345 == 0:
                late = str(n) if n < 10000 else '9999+'
                assert self.views() == ('CPU 100%', 'PK 100%', 'Late ' + late, 'Echo 0'), (n, self.views())

    def echo(self, saturate):
        self.begin(10000000)
        e = self.e
        mx = 0x1fff8e00 if self.k66 else 0x20017000
        e.w32(self.ram + 156, mx)
        e.w32(mx, 0x4d465831)
        e.w32(mx + 8, 22050)
        assert e.call(self.sym['cfw_mod_save_data']) == self.mod + 4
        e.w32(self.mod + 4 + 588, 1 << 31 | 2 | 7 << 13 | 12 << 24)  # 8 repeats
        dev, msg = 0x20016100, 0x20016200
        sent = []

        def record(emu, device, packet, *_):
            assert device == dev and not emu.mu.reg_read(arm.UC_ARM_REG_PRIMASK)
            sent.append(tuple(emu.mu.mem_read(packet, 8)))

        sink = e.fake_fn(record, 'MIDI output')

        def attack(pitch):
            for kind, velocity in [(4, 100), (5, 0)]:
                e.write(msg, struct.pack('<IBBBB', kind, 0, 0, pitch, velocity))
                assert e.call(self.sym['cfw_mfx_msg'], dev, msg, sink, 0) == (kind == 4)

        for pitch in (60, 62, 64):
            attack(pitch)
        # Sixteen pairs fit. Reject the remaining eight, preserve all original attacks.
        assert [(m[0], m[6], m[7]) for m in sent] == [(4, n, 100) for n in (60, 62, 64)]
        self.clock(11000000)
        assert self.read(4) == 'Echo 8'
        if saturate:
            for _ in range(1250):
                attack(64)
            self.clock(12000000)
            assert self.read(4) == 'Echo 9999+'
        self.begin(13000000)
        assert self.read(4) == 'Echo 0'

    def preemption(self):
        """Insert a complete DMA interrupt at each instruction boundary of one refresh."""
        self.begin(10000000)
        self.clock(10500000)
        self.block()
        e, mu = self.e, self.e.mu
        before = bytes(mu.mem_read(self.ram, 252)), bytes(mu.mem_read(self.jam, 4120))
        first = ('CPU 50%', 'PK 50%', 'Late 0', 'Echo 0')
        both = ('CPU 75%', 'PK 100%', 'Late 1', 'Echo 0')
        observed = set()
        for prefix in range(1000):
            self.clock(11000000)
            e.write(self.ram, before[0])
            e.write(self.jam, before[1])
            e.write(PATTERN, b'Pattern 123\0')
            pc = self.sym['cfw_jam_meter']
            mu.reg_write(arm.UC_ARM_REG_SP, e.stack_top)
            mu.reg_write(arm.UC_ARM_REG_LR, RET | 1)
            mu.reg_write(arm.UC_ARM_REG_R0, PATTERN)
            if prefix:
                mu.emu_start(pc | 1, RET, count=prefix)
                pc = mu.reg_read(arm.UC_ARM_REG_PC)
                if pc == RET:
                    break
            regs = mu.context_save()
            e.stack_top -= 1024  # keep the interrupted UI frame intact
            self.block(2903)
            e.stack_top += 1024
            mu.context_restore(regs)
            mu.emu_start(pc | 1, RET, count=2000)
            assert mu.reg_read(arm.UC_ARM_REG_PC) == RET
            header, views = e.cstr(PATTERN, 12), self.views()
            assert views in (first, both), (prefix, header, views)
            observed.add((header, views[0]))
        else:
            raise AssertionError('header never returned')
        # A concurrent publication may defer the snapshot by one frame.
        assert observed == {(first[0], first[0]), (both[0], both[0]), ('CPU --', both[0])}, observed
        print('PASS', self.name, prefix, 'interrupt positions')


def main():
    if not __debug__:
        raise SystemExit('Run without -O so checks remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plus', type=Path)
    parser.add_argument('play', type=Path)
    args = parser.parse_args()
    for folder, build in [('playplus-1.3.0', args.plus), ('play-1.6.0-k66', args.play)]:
        target = CFW / 'targets' / folder
        config = json.loads((target / 'target.json').read_text())
        for img in config['images']:
            for mhz in ([None] if img['name'] == 'k66' else [None, 600, 720]):
                cb = Callback(build, target, config, img, mhz)
                for start in [11989915, 10000125, (1 << 32) - 512, (1 << 32) // cb.mhz - 480,
                              (1 << 32) * 1000 - 499000]:
                    cb.regression(start)
                cb.timing()
                cb.pairing()
                cb.missing_left()
                cb.disarm()
                if not mhz:
                    cb.preemption()
                    cb.saturation()
                cb.echo(saturate=not mhz)
                print('PASS', cb.name, cb.mhz, 'MHz synthetic clock')


if __name__ == '__main__':
    main()
