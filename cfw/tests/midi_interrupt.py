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

    def event(self, kind, pitch, velocity=0, *, taken=None):
        self.e.write(self.msg, struct.pack('<IBBBB', kind, 0, 0, pitch, velocity))
        result = self.e.call(self.sym['cfw_mfx_msg'], self.dev, self.msg, self.sink, 0)
        self.assertEqual(result, int(kind == ON) if taken is None else taken)  # CC123 still goes to stock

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

    def test_mode_edit_preserves_every_other_field(self):
        # Exercise the actual editor encoding as well as reading a saved word.
        e = self.e
        e.stub(self.sym['cfw_mod_touch'], lambda *_: 0)
        edit = self.sym['cfw_mfx_input']
        e.call(edit, 0, 1, 0, 0)  # top key, ARP
        e.call(edit, 0, 4, 0, 1)  # select Mode
        e.call(edit, 0, 1, 6, 0)  # click to edit
        for rate in range(7):
            fields = ARP | 2 | rate << 4 | 3 << 7 | 9 << 9 | 7 << 13 | 15 << 16 | 9 << 20 | 24 << 24
            for old in range(7):
                for new in range(7):
                    word = fields | (old & 3) << 2 | (old >> 2) << 29
                    e.w32(self.save + MFX, word)
                    e.call(edit, 0, 4, 0, (new - old) & 0xffffffff)
                    saved = e.r32(self.save + MFX)
                    self.assertEqual(saved, fields | (new & 3) << 2 | (new >> 2) << 29)
                    self.assertEqual(e.call(self.sym['fld'], saved, 0), new)
                    self.assertEqual(e.call(self.sym['fld'], saved, 1), rate)
        # Legacy firmware might choose Random without clearing the high bit.
        self.assertEqual(e.call(self.sym['fld'], ARP | 1 << 29 | 3 << 2, 0), 3)

    def test_mode_orders(self):
        for size in (1, 2, 3, 4, 5, 7, 8, 16, 32):
            up = list(range(size))
            lo, hi = 0, size - 1
            conv = []
            while lo <= hi:
                conv.append(lo)
                if lo != hi:
                    conv.append(hi)
                lo, hi = lo + 1, hi - 1
            div = sorted(up, key=lambda x: abs(x - (size - 1) / 2))
            if size % 2:
                div = sorted(up, key=lambda x: (abs(x - size // 2), -x))
            pinky = [note for i in range(size - 1) for note in (i, size - 1)] or [0]
            for mode, cycle in enumerate((up, up[::-1], up + up[-2:0:-1], None, conv, div, pinky)):
                for pos in (*range(size * 2 + 1), 255, 0xffffffff):
                    got = self.e.call(self.sym.get('cfw_arp_at') or self.sym['arp_at'], mode, pos, size, 13)
                    want = cycle[pos % len(cycle)] if cycle else 13 % size
                    self.assertEqual(got, want, (mode, size, pos))

    def test_new_modes_gate_and_stop(self):
        for count, notes in ((4, (60, 64, 67, 71)), (1, (60,))):
            for mode, seq in [(4, [60, 71, 64, 67]), (5, [64, 67, 60, 71]), (6, [60, 71, 64, 71, 67, 71])]:
                self.sent.clear()
                self.e.w32(self.save + MFX, ARP | 1 << 29 | (mode & 3) << 2 | 5 << 9)
                for n in reversed(notes):
                    self.event(ON, n, 90)
                self.tick(8 * len(seq))  # 1/32
                self.event(CC, 123)
                self.tick(32)
                self.assertEqual([pitch for kind, pitch, _ in self.sent if kind == ON], seq if count > 1 else [60] * len(seq))
                self.assertEqual([(k, n) for k, n, _ in self.sent],
                                 [(k, n) for n in (seq if count > 1 else [60] * len(seq)) for k in (ON, OFF)])

    def test_rates_and_legacy_settings(self):
        for rate, ticks in enumerate((3, 4, 6, 8, 12, 24, 48)):
            self.sent.clear()
            self.e.w32(self.save + MFX, ARP | rate << 4 | 5 << 9)
            self.event(ON, 60, 100)
            self.event(ON, 64, 100)
            blocks = (64 * ticks + 23) // 24  # 8192 frames per beat
            self.tick(blocks)
            self.assertEqual(self.sent, [(ON, 60, 100), (OFF, 60, 0)], rate)
            self.tick(1)
            self.assertEqual(self.sent[-1], (ON, 64, 100))
            self.event(CC, 123)
            self.assertEqual(self.sent[-1], (OFF, 64, 0))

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
            part = 'arp' if addr < queue else 'echo' if addr < self.mx + 428 else 'interrupted'
            seen.add((access, part))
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
                claims = mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, watch,
                                     begin=self.mx + 444, end=self.mx + 511)
                try:
                    self.event(CC, 123)
                    self.assertEqual(masks, {1}, 'unprotected Stop access')
                    self.assertEqual(mu.reg_read(arm.UC_ARM_REG_PRIMASK), mask)
                    self.assertEqual(self.send_masks, [mask, mask], 'restore PRIMASK before the stock sends')
                    self.assertEqual(seen, {(op, part) for op in (UC_MEM_READ, UC_MEM_WRITE) for part in ('arp', 'echo', 'interrupted')})
                finally:
                    mu.hook_del(claims)
                    mu.hook_del(hook)
                    mu.reg_write(arm.UC_ARM_REG_PRIMASK, 0)

    def test_echo_pair_publication(self):
        # The free-slot search may be interrupted. Both slots must be
        # rechecked with interrupts masked before either one is written.
        mu = self.e.mu
        queue = self.mx + 28 + 4 * 36
        reads, writes = set(), set()

        def watch(mu, access, addr, size, value, _):
            slot = (addr - queue) // 8
            mask = mu.reg_read(arm.UC_ARM_REG_PRIMASK)
            if access == UC_MEM_READ and mask:
                reads.add(slot)
            elif access == UC_MEM_WRITE:
                self.assertEqual(mask, 1)
                self.assertTrue({slot & ~1, slot | 1} <= reads)
                writes.add(slot)

        self.e.w32(self.save + MFX, ECHO)
        hook = mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, watch, begin=queue, end=queue + 255)
        try:
            self.event(ON, 60, 110)
        finally:
            mu.hook_del(hook)
        self.assertEqual(writes, set(range(16)))
        self.assertEqual(self.send_masks, [0])
        self.assertEqual(mu.reg_read(arm.UC_ARM_REG_PRIMASK), 0)

    def test_echo_slot_claimed_before_publish(self):
        # Mimic an audio producer taking slot 1 after the foreground search
        # picked slots 0 and 1. Neither a partial pair nor an overwrite is OK.
        e = self.e
        queue = self.mx + 28 + 4 * 36
        e.w32(self.save + MFX, 0x98000a22)  # echo only, one pair
        claim = struct.pack('<IBBBBIBBBB', 128, 1, 67, 87, 3, 256, 1, 67, 0, 0)
        reads = set()
        injected = False

        def search(mu, access, addr, size, value, _):
            if not mu.reg_read(arm.UC_ARM_REG_PRIMASK):
                reads.add((addr - queue) // 8)

        def preempt(mu, pc, size, _):
            nonlocal injected
            # Thumb CPSID i. Both free-slot reads must have happened.
            if not injected and {0, 1} <= reads and mu.mem_read(pc, 2) == b'\x72\xb6':
                self.assertEqual(mu.reg_read(arm.UC_ARM_REG_PRIMASK), 0)
                e.write(queue + 8, claim)
                injected = True

        reader = e.mu.hook_add(UC_HOOK_MEM_READ, search, begin=queue, end=queue + 255)
        writer = e.mu.hook_add(UC_HOOK_CODE, preempt)
        try:
            self.event(ON, 60, 110)
        finally:
            e.mu.hook_del(writer)
            e.mu.hook_del(reader)
        self.assertTrue(injected)
        self.assertEqual(e.mu.mem_read(queue, 24), bytes(8) + claim)
        self.tick(32)
        self.assertEqual(self.sent, [(ON, 60, 110), (ON, 67, 87), (OFF, 67, 0)])
        self.assertEqual(self.send_masks, [0] * 3)

    def test_late_off_during_echo(self):
        self.e.w32(self.save + MFX, 0x98000a23)
        for flush in (False, True):
            with self.subTest(second_stop=flush):
                self.event(ON, 48, 95)
                self.event(ON, 48, 95)
                self.tick(1)
                self.event(CC, 123)
                self.event(ON, 36, 100)
                self.tick(1)
                self.event(OFF, 36, taken=1)
                self.tick(16)
                self.assertEqual(self.sent[-1], (ON, 48, 100))
                self.sent.clear()
                self.send_masks.clear()
                masks, writes = set(), []
                queue = self.mx + 28 + 4 * 36

                def watch(mu, access, addr, size, value, _):
                    masks.add(mu.reg_read(arm.UC_ARM_REG_PRIMASK))
                    if access == UC_MEM_WRITE:
                        writes.append(addr)

                mu = self.e.mu
                hook = mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, watch, begin=queue, end=queue + 255)
                try:
                    self.event(OFF, 48, 95, taken=1)
                    self.event(ON, 48, 0, taken=1)
                finally:
                    mu.hook_del(hook)
                self.assertEqual(masks, {1})
                self.assertEqual(len(writes), 2)
                self.assertEqual(len(set(writes)), 1)
                self.assertEqual(mu.reg_read(arm.UC_ARM_REG_PRIMASK), 0)
                self.tick(7)
                self.assertEqual(self.sent, [])
                if flush:
                    self.event(CC, 123)
                else:
                    self.tick(1)
                self.assertEqual(self.sent, [(OFF, 48, 0)] * 3)
                self.assertEqual(self.send_masks, [0] * 3)
                self.tick(32)
                self.assertEqual(len(self.sent), 3)

    def test_echo_bounds_and_legacy_words(self):
        # The first out-of-range repeat ends the chain, never wrapping a MIDI pitch.
        self.e.w32(self.save + MFX, 1 << 31 | 2 | 3 << 13 | 2 << 20 | 25 << 24)
        self.event(ON, 116, 100)
        self.tick(80)
        self.assertEqual(self.sent, [(ON, 116, 100)])
        self.sent.clear()
        self.event(ON, 115, 1)
        self.tick(80)
        self.assertEqual(self.sent, [(ON, 115, 1)] +
                         [(k, p, int(k == ON)) for p in (127, 115, 127, 115) for k in (ON, OFF)])
        self.assertEqual(self.e.call(self.sym['fld'], 15 << 20, 6), 9)
        self.assertEqual(self.e.call(self.sym['fld'], 31 << 24, 7), 24)
        self.sent.clear()
        self.e.w32(self.save + MFX, ECHO | 9 << 20)
        self.event(ON, 60, 1)
        self.tick(145)
        self.assertEqual(self.sent, [(ON, 60, 1)])  # classic decay still reaches zero

    def test_echo_fields_and_custom_preset(self):
        e = self.e
        edit = self.sym['cfw_mfx_input']
        e.stub(self.sym['cfw_mod_touch'], lambda *_: 0)
        base = ARP | 2 | 1 << 29 | 6 << 4 | 9 << 9 | 4 << 13 | 3 << 16 | 24 << 24
        e.w32(self.save + MFX, base)
        e.call(edit, 0, 1, 3, 0)  # bottom key, Echo
        e.call(edit, 0, 4, 0, 3)  # Fade
        e.call(edit, 0, 1, 6, 0)
        e.call(edit, 0, 4, 0, 0xffffffff)  # below 0%
        self.assertEqual(e.r32(self.save + MFX), base | 10 << 20)
        e.call(edit, 0, 4, 0, 1)
        self.assertEqual(e.r32(self.save + MFX), base)
        e.call(edit, 0, 1, 6, 0)
        e.call(edit, 0, 4, 0, 1)  # Pitch
        e.call(edit, 0, 1, 6, 0)
        e.call(edit, 0, 4, 0, 1)
        custom = base | 1 << 24
        self.assertEqual(e.r32(self.save + MFX), custom)
        e.call(edit, 0, 1, 6, 0)
        e.call(edit, 0, 4, 0, 8)  # last row
        for key in (7, 6):  # Back cancels, Click commits
            e.call(edit, 0, 1, 6, 0)
            e.call(edit, 0, 4, 0, 2)
            self.assertEqual(e.r32(self.save + MFX), custom)
            e.call(edit, 0, 1, key, 0)
        self.assertEqual(e.r32(self.save + MFX), (base & ~0x1fffe000) | 3 << 13 | 1 << 16 | 10 << 20 | 12 << 24)

    def test_confirm_unchanged_preset_does_not_dirty_project(self):
        e = self.e
        edit = self.sym['cfw_mfx_input']
        changes = []
        e.stub(self.sym['cfw_mod_touch'], lambda *_: changes.append(True) or 0)
        e.call(edit, 0, 1, 3, 0)
        e.call(edit, 0, 4, 0, 5)
        for word in (0x8c326a22, 0xb9206a63, 0xaca16a6b):
            e.w32(self.save + MFX, word)
            e.call(edit, 0, 1, 6, 0)
            e.call(edit, 0, 1, 6, 0)
            self.assertEqual(e.r32(self.save + MFX), word)
        self.assertEqual(changes, [])
        e.call(edit, 0, 1, 6, 0)
        e.call(edit, 0, 4, 0, 0xffffffff)
        e.call(edit, 0, 1, 6, 0)
        self.assertEqual(changes, [True])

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
