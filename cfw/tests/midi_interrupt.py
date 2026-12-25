#!/usr/bin/env python3
"""Play+ MIDI FX on the linked Cortex-M7 image, with deterministic audio/UI interleaving.

Usage: python3 cfw/tests/midi_interrupt.py <PlayPlus_FreePlay.ppf>  (link.map beside it).
This tests the effect itself. vdev_midifx.py and vdev_stockmidi.py exercise the transport.
"""
import argparse
from pathlib import Path
import struct
import sys
import unittest

from capstone import Cs, CS_ARCH_ARM, CS_MODE_MCLASS, CS_MODE_THUMB
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_READ, UC_MEM_WRITE, arm_const as arm

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from emu import Emu  # noqa: E402
from ppf import PPF  # noqa: E402

BASE = 0x60030000
MFX = 588  # mod_save.mfx, channel 1
ON, OFF, CC = 4, 5, 6
ARP = 1 << 31 | 1
ECHO = 1 << 31 | 2 | 7 << 13 | 12 << 24  # 8 repeats, 1/16, no fade or pitch shift


class MidiInterrupt(unittest.TestCase):
    def setUp(self):
        # Only the allocator, settings pointer, drawing primitive and MIDI sink are substitutes.
        e = self.e = Emu(self.image, BASE, ram=[(0x20000000, 0x60000)])
        self.save, self.msg, self.dev = e.alloc(4096), e.alloc(8), e.alloc(4)
        self.sent = []
        self.send_masks = []

        def alloc(emu, size, *_):
            self.mx = emu.alloc(size)
            return self.mx

        def send(emu, dev, msg, *_):
            self.assertEqual(dev, self.dev)
            kind, ch, _, pitch, velocity = struct.unpack('<IBBBB', emu.mu.mem_read(msg, 8))
            self.assertEqual(ch, 0)
            self.sent.append((kind, pitch, velocity))
            self.send_masks.append(emu.mu.reg_read(arm.UC_ARM_REG_PRIMASK))

        self.sink = e.fake_fn(send, 'output')
        e.stub(self.sym['cfw_state_new'], alloc)
        e.stub(self.sym['cfw_mod_save_data'], lambda *_: self.save)
        e.stub(self.sym['ui_rect'], lambda *_: 0)
        e.call(self.sym['cfw_mfx_main'], e.alloc(0x5000))  # initialises struct mfx
        e.w32(self.mx + 8, 8192)  # beat in frames, so each 1/16 is exactly 16 audio blocks

    def event(self, kind, pitch, velocity=0):
        self.e.write(self.msg, struct.pack('<IBBBB', kind, 0, 0, pitch, velocity))
        taken = self.e.call(self.sym['cfw_mfx_msg'], self.dev, self.msg, self.sink, 0)
        self.assertEqual(taken, int(kind == ON))  # CC123 still goes to stock

    def tick(self, blocks):
        for _ in range(blocks):
            self.e.call(self.sym['cfw_mfx_tick'])

    def test_release_during_roll(self):
        """Remove the last arp note after lookup and before the renderer reads the count."""
        e = self.e
        e.w32(self.save + MFX, ARP)
        self.event(ON, 60, 100)
        lookup = self.sym['arp_of'] & ~1
        decoder = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
        decoder.detail = True
        resume = None
        released = False
        divisions = 0

        def interrupt(mu, pc, size, _):
            nonlocal resume, released, divisions
            if pc == lookup and not released:
                resume = mu.reg_read(arm.UC_ARM_REG_LR) & ~1
            if pc == resume:
                arp = mu.reg_read(arm.UC_ARM_REG_R0)
                self.assertTrue(arp)
                self.assertEqual(e.r8(arp + 1), 1)
                e.w8(arp + 1, 0)  # arp.n after Note Off, before its first audio block
                released = True
                resume = None
            if size == 4:
                op = next(decoder.disasm(mu.mem_read(pc, size), pc))
                if op.mnemonic in ('udiv', 'sdiv'):
                    divisions += 1
                    reg = op.reg_name(op.operands[-1].reg)
                    divisor = mu.reg_read(getattr(arm, 'UC_ARM_REG_' + reg.upper()))
                    self.assertNotEqual(divisor, 0, f'{op.mnemonic} at {pc:#x} after release')

        def draw():
            e.call(self.sym['roll'], self.mx, 0, ARP, 0, 10, 20, 310, 180)

        hook = e.mu.hook_add(UC_HOOK_CODE, interrupt)
        draw()
        self.assertTrue(released, 'interleaving never exercised')
        draw()  # empty slot now uses the three demo notes
        self.assertGreater(divisions, 0, 'division monitor never exercised')
        e.mu.hook_del(hook)

    def test_wrap_and_immediate_restart(self):
        self.e.w32(self.save + MFX, ECHO)
        self.e.w32(self.mx + 4, 0xfffffc00)  # now wraps before the first repeat
        self.event(ON, 60, 90)
        self.tick(15)
        self.assertEqual(self.sent, [(ON, 60, 90)])
        self.tick(1)
        self.event(CC, 123)
        self.assertEqual(self.sent[1:], [(ON, 60, 90), (OFF, 60, 0)])
        self.sent.clear()
        self.event(ON, 60, 80)
        self.tick(15)  # the previous repeat's stale Off would cut this note in half
        self.assertEqual(self.sent, [(ON, 60, 80)])
        self.tick(1)
        self.event(CC, 123)
        self.event(CC, 123)
        self.tick(136)
        self.assertEqual(self.sent[1:], [(ON, 60, 80), (OFF, 60, 0)])

    def test_combined_arp_echo(self):
        self.e.w32(self.save + MFX, ARP | ECHO)
        self.event(ON, 60, 100)
        self.tick(17)  # first delayed repeat overlaps the third arp note on the same pitch
        self.assertEqual(self.sent[-2:], [(ON, 60, 100)] * 2)
        self.sent.clear()
        self.event(CC, 123)
        self.assertEqual(self.sent, [(OFF, 60, 0)] * 2)
        self.tick(136)
        self.assertEqual(len(self.sent), 2)

    def test_stop_masks_shared_state_only(self):
        # Cortex-M7 struct mfx: 4 arp slots (36 bytes each), then 32 echo events (8 bytes each).
        first = self.mx + 28
        queue = first + 4 * 36
        seen, masks = set(), set()

        def watch(mu, access, addr, size, value, _):
            seen.add((access, 'arp' if addr < queue else 'echo'))
            masks.add(mu.reg_read(arm.UC_ARM_REG_PRIMASK))

        mu = self.e.mu
        self.e.w32(self.save + MFX, ARP | ECHO)
        for mask in (0, 1):
            with self.subTest(initial_primask=mask):
                self.event(ON, 60, 100)
                self.tick(17)  # two releases to send, with pending repeats to cancel
                self.send_masks.clear()
                seen.clear()
                masks.clear()
                mu.reg_write(arm.UC_ARM_REG_PRIMASK, mask)
                hook = mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, watch, begin=first, end=queue + 32 * 8 - 1)
                try:
                    self.event(CC, 123)
                    self.assertEqual(masks, {1}, 'unprotected Stop access')
                    self.assertEqual(mu.reg_read(arm.UC_ARM_REG_PRIMASK), mask)
                    self.assertEqual(self.send_masks, [mask, mask], 'restore PRIMASK before the stock sends')
                    self.assertEqual(seen, {(op, part) for op in (UC_MEM_READ, UC_MEM_WRITE) for part in ('arp', 'echo')})
                finally:
                    mu.hook_del(hook)
                    mu.reg_write(arm.UC_ARM_REG_PRIMASK, 0)

    def test_fragmented_full_queue(self):
        self.e.w32(self.save + MFX, ECHO)
        for note in (60, 62, 64):
            self.event(ON, note, 100)  # two times 8 pairs fill 32 slots, no room for 64's repeats
        self.assertEqual(self.sent, [(ON, note, 100) for note in (60, 62, 64)])
        self.sent.clear()
        self.tick(16)
        self.assertEqual(self.sent, [(ON, 60, 100), (ON, 62, 100)])
        self.event(ON, 65, 100)  # reuse both On slots as a pair, with active Offs in between
        self.sent.clear()
        self.event(CC, 123)
        self.assertEqual(self.sent, [(OFF, 60, 0), (OFF, 62, 0)])
        self.tick(136)
        self.assertEqual(len(self.sent), 2)
        for note in (60, 62):
            self.event(ON, note, 100)
        self.sent.clear()
        self.tick(136)
        self.assertEqual(self.sent, [(ON, 60, 100), (ON, 62, 100), (OFF, 60, 0), (OFF, 62, 0)] * 8)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ppf', type=Path)
    ppf = parser.parse_args().ppf
    MidiInterrupt.image = PPF(str(ppf)).image(BASE)
    rows = (line.split() for line in ppf.with_name('link.map').read_text().splitlines())
    MidiInterrupt.sym = {p[1]: int(p[0], 16) for p in rows if len(p) == 2 and p[0].startswith('0x')}
    unittest.main(argv=[sys.argv[0]], verbosity=2)
