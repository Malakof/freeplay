#!/usr/bin/env python3
"""Slicer pads on the linked Play+, Play RT and Play K66 images.

Run with <Play+ build dir> <universal Play build dir>. Emulate the stock track
and its actual trigs, pool lookup, CFW pad handler, edit lock and voice helpers.
The runtime objects, stream registry, IRQ switches, audio block allocator and
gain table are substitutes. Add --pool-sites to audit the original pool calls
against local stock files in addition to exercising the linked firmware.
The virtual panel test checks the full mixer.
"""
import argparse
import json
import math
from pathlib import Path
import struct

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, arm_const as arm
from emu_slice import World
from link import decode_bl
from ppf import PPF

TARGETS = Path(__file__).resolve().parents[1] / 'targets'


class Audition(World):
    def _objects(self):
        if 'flash_end' in self.P:  # K66 heap addresses must lie in its own SDRAM.
            self.e.mu.mem_map(0x71000000, 0x100000)
            self.e.heap = 0x71000000
        super()._objects()

    def __init__(self, build, target, image):
        config = TARGETS / target / 'target.json'
        super().__init__(build / json.loads(config.read_text())['output'], config, image)
        self.name = f'{target}/{image}'
        self.plus = 'plus' in target
        e = self.e
        self.save, self.inst = e.alloc(2376), e.alloc(512)
        self.rd = self.inst + 0xd8
        self.pitch = self.inst + (0x1b0 if self.plus else 0x198)
        self.start = self.rd + (0x2c if self.plus else 0x28)
        self.pos = self.start + 0x1c
        self.rate = self.start + 0x14
        e.w32(self.inst, self.fw['fw_inst_vt_sample'])
        e.w32(self.pitch + 12, self.rd)
        self.slot, self.points = e.alloc(4), e.alloc(512)
        e.w32(self.slot, e.alloc(4096))
        e.w32(e.r32(self.slot), 0x534c4335)  # SLC5, page already open
        e.write(self.save + 1344, struct.pack('<4H', 4, 8192, 16384, 24575))
        self.pool, entries, self.channels = e.alloc(32), e.alloc(0x38 * 256), e.alloc(8)
        self.left, self.right = e.alloc(0xa000), e.alloc(0xa000)  # 16384 frames, then 8 KiB monitored during render
        e.w32(self.pool + 4, entries)
        self.sample = entries + 2 * 0x38
        self.set_trig(0, 3)
        self.vcall(self.step(0, 3), 0x10, 9, 2)
        assert self.get_param(0, 3, 9) == 2
        self.messages = []
        e.stub(self.cfw['cfw_toast'], lambda emu, msg, *_: self.messages.append(bytes(emu.mu.mem_read(msg, 22)).split(b'\0')[0]) or 1)
        self.resident = None
        self.reader = self.rd
        self.race = None
        self.masked_counts = []
        self.writes, self.helpers = [], []
        self.expected = ('fw_reader_sample', 'fw_pitch_rate', 'fw_pitch_note', 'fw_pitch_apply')
        self.mod_slot = e.alloc(4)
        e.stub(self.cfw['cfw_pages_slot'], lambda emu, k, *_: self.mod_slot if k == 1 else self.slot)
        for symbol, address in [('cfw_pts', self.points),
                                ('cfw_mod_save_data', self.save), ('cfw_app_pool', self.pool)]:
            e.stub(self.cfw[symbol], lambda *_, a=address: a, symbol)
        e.stub(self.cfw['cfw_mod_reader'], lambda *_: self.reader)
        e.stub(self.cfw['cfw_st_in_ram'], lambda emu, left, n, *_: n if self.resident is None else self.resident,
               'resident')

        def watch(mu, access, addr, size, value, user):
            if not self.in_pad:
                return
            if self.inst <= addr < self.inst + 512:
                self.writes.append((addr, size, value))
                assert self.irq_masked, (self.name, 'unprotected voice write', hex(addr - self.inst))
            elif self.irq_masked:
                assert (addr in (self.fw['fw_edit_lock_depth'], self.fw['cfw_ram'] + 45) or
                        e.stack_top - 2048 <= addr < e.stack_top), hex(addr)

        self.watch = watch
        self.in_pad = False

        def entry(mu, pc, size, symbol):
            if not self.in_pad:
                return
            assert self.irq_masked and e.r32(self.fw['fw_edit_lock_depth']) > 0
            self.helpers.append(symbol)
            if symbol == 'fw_reader_sample':
                descriptor = mu.reg_read(arm.UC_ARM_REG_R1)
                n = (e.r32(self.sample + 4) - self.channels) // 4
                fields = [self.left] + ([self.right if n == 2 else 0] if self.plus else [])
                fields.extend((n, e.r32(self.sample + 12)))
                assert list(struct.unpack(f'<{len(fields)}I', mu.mem_read(descriptor, 4 * len(fields)))) == fields
            elif symbol == 'fw_pitch_rate':
                assert mu.reg_read(arm.UC_ARM_REG_S0) == e.r32(self.sample + 16)
            elif symbol == 'fw_pitch_note':
                assert mu.reg_read(arm.UC_ARM_REG_R1) == 60

        for symbol in self.expected:
            pc = self.fw[symbol] & ~1
            e.mu.hook_add(UC_HOOK_CODE, entry, symbol, begin=pc, end=pc)

    def _irq_off(self, e, *_):
        if self.race:
            self.race()
            self.race = None
        self.begin = e.icount
        super()._irq_off(e)

    def _irq_on(self, e, *_):
        self.masked_counts.append(e.icount - self.begin)
        super()._irq_on(e)

    def load(self, channels=1, frames=16384, rate=48000):
        e = self.e
        e.write(self.channels, struct.pack('<II', self.left, self.right))
        end = self.channels + channels * 4
        e.write(self.sample, struct.pack('<IIIIf', self.channels, end, end, frames, rate))

    def pad(self, k):
        e = self.e

        def state():
            return [bytes(e.mu.mem_read(a, n)) for a, n in [(self.ctrl, 0x2600), (self.pairs, 0x804),
                    (self.tracks[0], self.P['track_size']), (self.save, 2376), (self.sample, 0x38)]]

        before = state()
        self.reset_calls()
        e.trace.clear()
        self.writes.clear()
        self.helpers.clear()
        # A global write hook during render can change Unicorn's execution after an IT store.
        # Audit writes only while handling the pad. Render has its own read guards below.
        hook = e.mu.hook_add(UC_HOOK_MEM_WRITE, self.watch)
        self.in_pad = True
        for event in (0, 1):
            assert e.call(self.cfw['cfw_slicer_input'], self.ctrl - 0x38, 0, 0, k, event) == 1
        self.in_pad = False
        e.mu.hook_del(hook)
        for address, size, _ in self.writes:
            assert (self.rd + 0x18 <= address < self.rd + (0x70 if self.plus else 0x68) or
                    self.pitch <= address < self.pitch + 20)
        if self.writes:
            assert self.writes[-1] == (self.rd + 0x18, 1, 1), self.writes
        assert state() == before and not self.lock_violations and not self.irq_masked
        assert all(call[0] in ('irq_off', 'irq_on') for call in self.calls), self.calls
        assert not any(name == 'operator new' for name, _ in e.trace)
        assert e.r32(self.fw['fw_edit_lock_depth']) == 0

    def reject(self, k=1):
        before = self.e.mu.mem_read(self.inst, 512)
        self.pad(k)
        assert not self.writes and before == self.e.mu.mem_read(self.inst, 512), (self.name, 'unexpected voice mutation')

    def check_voice(self, k, channels=1, frames=16384, rate=48000):
        e = self.e
        assert e.r8(self.rd + 0x18) == 1, (self.name, 'silent reader')
        assert e.r32(self.rd + 0x1c) == self.left
        if self.plus:
            assert e.r32(self.rd + 0x20) == (self.right if channels == 2 else 0)
        assert (e.r32(self.start - 8), e.r32(self.start - 4)) == (channels, frames)
        assert e.r32(self.pos) == e.r32(self.start) and e.r32(self.pos - 4) == 0
        assert not e.r8(self.start + 0x11)
        assert abs(e.r32(self.start) - frames * k / 4) <= 1
        assert abs(e.r32(self.start + 4) - frames * (k + 1) / 4) <= 1
        assert struct.unpack('<f', e.mu.mem_read(self.pitch + 16, 4))[0] == rate
        step, = struct.unpack('<f', e.mu.mem_read(self.rate, 4))
        assert math.isclose(step, rate / 44100, rel_tol=1e-5), (self.name, rate, step)

    def render_test(self, pool_lookup, gain_table):
        """Use the stock note-on, pool method, pitch and reader. Supply the audio allocator and a synthetic gain LUT."""
        e = self.e
        count = 2 if self.plus else 1
        self.load(channels=count)
        e.w32(self.pool, e.fake_vtable({0: pool_lookup}))
        e.w32(self.pitch + 20, self.pool)
        e.w32(self.pitch - 4, self.rd)  # reference used by the stock Start/End object
        planes = e.alloc(8)
        e.write(self.pitch + 24, struct.pack('<III', planes, planes, planes + 8))
        targets = [self.vcall(self.inst, 0x18, i) for i in range(12)]
        for idx, value in [(0, 7600), (7, 2), (9, 32767)]:
            e.write(targets[idx], struct.pack('<4h2h4B', 0, value, 0, 0, 0, 32767, 2, 0, 0, 0))
        e.w32(self.rd + (0x54 if self.plus else 0x50), 7600)  # volume, adjacent ramp starts at zero
        e.w32(self.rd + (0x6c if self.plus else 0x64), 0xffff)
        lut = e.alloc(20002)
        e.write(lut, struct.pack('<10001H', *(8192 * i // 7600 for i in range(10001))))
        e.w32(gain_table, lut)
        block = e.alloc(0x208)

        def audio_block(emu, channels, *_):
            emu.write(block, bytes(0x208))
            emu.w32(block + 4, channels)
            return block

        e.stub(self.fw['fw_audio_alloc'], audio_block, 'audio block')
        y, plane = e.alloc(32768), e.alloc(4)
        e.w32(plane, y)
        e.write(self.sample - 0x38, struct.pack('<IIIIf', plane, plane + 4, plane + 4, 16384, 22050))
        for address, period in ((self.left, 15621), (self.right, 12345), (y, 11119)):
            e.write(address, struct.pack('<16384h', *((i * 97 % period - period // 2) * 2 for i in range(16384))))

        def render(limit=150):
            pcm = bytearray()
            for i in range(limit):
                result = e.call(self.fw['fw_reader_render'], self.rd)
                if not result:
                    assert not e.r8(self.rd + 0x18)
                    return pcm, i + 1
                assert result == block and 1 <= e.r32(block + 4) <= count
                pcm.extend(e.mu.mem_read(block + 8, 256 * e.r32(block + 4)))
            assert limit == 4 and e.r8(self.rd + 0x18)
            return pcm, limit

        def rms(pcm):
            return math.sqrt(sum(x * x for x, in struct.iter_unpack('<h', pcm)) / (len(pcm) // 2))

        self.pad(1)
        self.check_voice(1, count)
        descriptor = e.mu.mem_read(self.rd + 0x1c, self.start - self.rd - 0x1c)
        cold, delay = render()
        self.vcall(self.inst, 0x10, 60)
        assert e.mu.mem_read(self.rd + 0x1c, len(descriptor)) == descriptor
        render()
        self.pad(1)
        assert not self.helpers
        warm, _ = render()
        db = 20 * math.log10(rms(cold) / rms(warm))
        assert rms(cold) > 1000 and abs(db) <= 1

        # X, the first trig, is slot 2 at 48 kHz. Y, the next, is slot 1 at 22.05 kHz and one octave up.
        self.set_trig(0, 4)
        self.vcall(self.step(0, 4), 0x10, 9, 1)
        self.vcall(self.step(0, 4), 0x10, 6, 72)
        e.write(targets[7] + 2, struct.pack('<h', self.get_param(0, 4, 9)))
        note = self.get_param(0, 4, 6)

        def play_y():
            self.vcall(self.inst, 0x10, note)
            assert e.r32(self.rd + 0x1c) == y and e.r32(self.pitch) == 1200
            assert e.r32(self.rate) == 0x3f800000
            # Stock Y is mono even immediately after stereo X on Play+. The Play stores the channel count here.
            assert e.r32(self.rd + 0x20) == (0 if self.plus else 1)

        for stop in (False, True):
            results = []
            for audition in (False, True):
                play_y()
                if stop:
                    render(4)
                    self.vcall(self.inst, 0x14)  # stock stop
                else:
                    render()
                assert not e.r8(self.rd + 0x18)
                if audition:
                    self.pad(1)
                    self.check_voice(1, count)
                    x, n = render()
                    assert n == delay and rms(x) > 1000
                else:
                    # Equal elapsed blocks. An inactive render clears the previous block's anti-click history.
                    for _ in range(delay):
                        assert not e.call(self.fw['fw_reader_render'], self.rd)
                play_y()
                results.append(render()[0])
            assert results[0] == results[1] and rms(results[0]) > 1000

        # Real pool compaction. Slot 2 plays through a deletion above it, never through a move or removal.
        self.engine()
        original = self.left
        for slot in (3, 1, 2):
            self.left = original
            data = self.three_samples()
            reads = []
            hook = e.mu.hook_add(UC_HOOK_MEM_READ, lambda *args: reads.append(1),
                                 begin=self.left, end=self.left + 32767)
            e.mu.ctl_flush_tb()
            self.pad(1)
            assert rms(render(4)[0]) > 1000 and reads
            e.call(self.cfw['cfw_st_delete'], self.pool, slot)
            assert not e.r32(self.sample + (slot - 2) * 0x38 + 12)
            if slot != 2:
                assert e.r32(e.r32(self.sample)) == (self.left if slot == 3 else data)
            reads.clear()
            for _ in range(3):
                e.call(self.fw['fw_reader_render'], self.rd)
            assert bool(reads) == bool(e.r8(self.rd + 24)) == (slot == 3), (slot, len(reads))
            e.mu.hook_del(hook)
            self.vcall(self.inst, 0x14)
        self.left = original

        # Check actual reads at the final slice. The end position can overshoot when playing fast.
        def last_frames(mu, access, addr, size, value, ch):
            assert ch != y, (self.name, 'stale PCM after rebinding X', hex(addr))
            assert addr + size <= ch + 0x8000, (self.name, 'PCM past end', hex(addr))
            last[ch] += 1

        for ch in (self.left, self.right):
            e.mu.hook_add(UC_HOOK_MEM_READ, last_frames, ch, begin=ch + 0x7c00, end=ch + 0x9fff)
        e.mu.hook_add(UC_HOOK_MEM_READ, last_frames, y, begin=y, end=y + 0x7fff)
        e.mu.ctl_flush_tb()  # force read hooks into previously translated renderer blocks

        def final_slice(step):
            assert e.r32(self.start + 4) == 16384
            actual, = struct.unpack('<f', e.mu.mem_read(self.rate, 4))
            assert math.isclose(actual, step, rel_tol=1e-5), (actual, step)
            last[self.left] = last[self.right] = 0
            assert render()[0] and not e.r8(self.rd + 0x18)
            # Even at the fastest step each live channel must reach the monitored final 512 frames.
            assert last[self.left] >= int(512 / actual), (last, actual)
            assert last[self.right] == (last[self.left] if count == 2 else 0)

        last = {self.left: 0, self.right: 0}
        for interpolate in (0, 1):
            e.w8(self.start + 16, interpolate)
            for hz in (44100, 48000, 192000):
                self.load(channels=count, rate=hz)
                self.pad(3)
                self.check_voice(3, count, rate=hz)
                final_slice(hz / 44100)
            # Highest live pitch offset, then the fastest accepted warm step (the float just below 256).
            e.w32(self.rd + 0x1c, 0)
            e.w32(self.pitch + 4, 5900)
            self.pad(3)
            assert tuple(self.helpers) == self.expected
            final_slice(2 ** (5900 / 1200) * 192000 / 44100)
            e.w32(self.pitch + 4, 0)
            e.w32(self.rate, 0x437fffff)
            self.pad(3)
            assert not self.helpers and e.r32(self.rate) == 0x437fffff
            final_slice(256 - 1 / 65536)
            e.w32(self.rate, 0x43800000)
            self.reject(3)
        # Negative control. Deliberately move the first read to the first byte past this simulated plane.
        e.w32(self.rate, 0x3f800000)
        self.pad(3)
        e.w32(self.rd + 0x1c, self.left + 0x8000 - 2 * e.r32(self.pos))
        try:
            e.call(self.fw['fw_reader_render'], self.rd)
        except AssertionError as exc:
            assert exc.args[0] == (self.name, 'PCM past end', hex(self.left + 0x8000)), exc
        else:
            raise AssertionError((self.name, 'missing PCM read guard'))
        print('PASS', self.name, 'cold/warm %.3f dB, identical next note after natural end and Stop' % db)

    def pool_sites(self, target):
        """Scan stock Thumb BL and tail B.W calls independently of the hook manifest."""
        config = json.loads((TARGETS / target / 'target.json').read_text())
        stock = PPF(TARGETS.parents[1] / config['input'])
        assert stock.sha256() == config['input_sha256']
        base = self.P['image_base']
        buf = stock.image(base)
        targets = {self.fw['fw_pool_' + name] & ~1: name for name in ('insert', 'delete')}

        def linked(pc, kind):
            data = self.e.mu.mem_read(pc, 4)
            assert data[1] & 0xf8 == 0xf0 and data[3] & 0xd0 == kind, (self.name, hex(pc))
            return pc + 4 + decode_bl(data, 0)

        sites = []
        for off in range(0, len(buf) - 3, 2):
            if buf[off + 1] & 0xf8 != 0xf0 or buf[off + 3] & 0x90 != 0x90:
                continue
            pc = base + off
            dest = pc + 4 + decode_bl(buf, off)
            if dest not in targets:
                continue
            name, kind = targets[dest], buf[off + 3] & 0xd0
            symbol = 'cfw_st_' + name
            actual = linked(pc, kind)
            if 'flash_end' in self.P:
                # The K66 guard selects the wrapper if present, stock otherwise.
                assert actual == self.cfw['cfw_g_' + symbol] & ~1, (self.name, hex(pc))
                assert linked(actual + 2, 0xd0) == self.cfw['cfw_guard_common'] & ~1
                assert linked(actual + 10, 0x90) == dest
                actual = linked(actual + 6, 0x90)
            assert actual == self.cfw[symbol] & ~1, (self.name, hex(pc), hex(actual), symbol)
            sites.append((name, kind))
        assert sorted(sites) == [('delete', 0x90)] + [('delete', 0xd0)] * 2 + [('insert', 0xd0)] * 2, sites
        print('PASS', self.name, 'all 5 direct stock pool calls routed, including tail branch')

    def boot_flags(self):
        """Retained RAM must survive an ordinary check, but not a warm reset."""
        e, ram = self.e, self.fw['cfw_ram']
        e.stub(self.fw['fw_display_start'], lambda *_: 0)
        e.call(self.cfw['cfw_ram_check'])
        e.write(ram + 45, b'\xff\x01')
        e.call(self.cfw['cfw_ram_check'])
        assert e.r8(ram + 45) == 255 and e.r8(ram + 46) == 1
        e.call(self.cfw['cfw_boot_display'], 0, 0, 0, 0, 0)
        assert not e.r8(ram + 45) and not e.r8(ram + 46)
        e.write(ram + 45, b'\xff\x01')
        e.w32(ram + 4, e.r32(self.fw['fw_millis']) + 1000)
        e.call(self.cfw['cfw_ram_check'])
        assert not e.r8(ram + 45) and not e.r8(ram + 46)
        print('PASS', self.name, 'warm reset and clock rollback clear pad ownership and pool_busy')

    def engine(self):
        """The app's first instrument, checked CFW state and a pool running without the stream registry."""
        e = self.e
        app, ram = self.fw['fw_app_obj'], self.fw['cfw_ram']
        e.call(self.cfw['cfw_ram_check'])
        e.w8(ram + 51, 1)  # cached successful extension check
        if not self.plus and 'flash_end' in self.P:
            assert e.call(self.cfw['cfw_guard_ok']) == 1
        e.w32(app + 0x2544, self.inst)
        off = e.alloc(4)
        e.w32(off, 0x2d4f4646)  # force stream.c's no-state path to the stock pool operation
        e.w32(ram + 160, off)
        if self.plus:
            e.stub(self.cfw['cfw_psw_room'], lambda *_: 0)
        return app, ram

    def three_samples(self):
        e = self.e
        entries, data = e.r32(self.pool + 4), e.alloc(3 * 32768)
        e.write(self.pool + 8, struct.pack('<IIII', e.alloc(4096), data, 3 * 16384, data + 3 * 32768))
        e.write(data, bytes(e.mu.mem_read(self.left, 32768)) * 3)
        self.left = data + 32768
        self.load()
        for i in (1, 3):
            p = e.alloc(4)
            e.w32(p, data + 32768 * (i - 1))
            e.write(entries + i * 0x38, struct.pack('<IIIIf', p, p + 4, p + 4, 16384, 48000))
        return data

    def lifecycle(self, pool_lookup):
        """Keep stock notes. A pool operation retires just the pad voices whose PCM may move."""
        e = self.e
        app, ram = self.engine()
        data = self.three_samples()
        observed = []

        def mutation(emu, pool, slot, *_):
            assert not self.irq_masked and not e.r32(self.fw['fw_edit_lock_depth'])
            assert pool == self.pool
            observed.append((slot, e.r8(self.rd + 24), e.r8(ram + 46)))
            return 1  # insertion failure must also restore the busy flag

        for name in ('fw_pool_insert', 'fw_pool_delete'):
            e.stub(self.fw[name], mutation)
        e.mu.ctl_flush_tb()

        def change(slot, active, insert=False):
            if insert:
                assert e.call(self.cfw['cfw_st_insert'], self.pool, slot, 0, 0, 0) == 1
            else:
                e.call(self.cfw['cfw_st_delete'], self.pool, slot)
            assert observed.pop() == (slot, active, 1), (self.name, slot, active)
            assert not e.r8(ram + 46) and not self.irq_masked and not self.lock_violations

        self.pad(1)
        change(2, 0)
        self.pad(1)
        change(3, 1)  # above our slot
        change(0, 1)  # empty
        change(255, 1)  # invalid
        change(1, 0)  # deleting a lower slot moves our planes
        self.pad(1)
        change(4, 1, True)  # appending
        change(0, 0, True)  # filling a hole before us
        e.w8(ram + 46, 1)
        self.reject()  # progress callbacks cannot arm a pad mid-operation
        e.call(self.cfw['cfw_st_delete'], self.pool, 2)
        assert observed.pop() == (2, 0, 1) and e.r8(ram + 46) == 1  # nested operation
        e.w8(ram + 46, 0)
        if 'flash_end' not in self.P:
            self.pad(1)
            e.w8(ram + 51, 2)  # resident wrapper still protects the reader without the extension
            change(2, 0)
            e.w8(ram + 51, 1)

        # A note started by the IRQ just before masking now uses a lower address.
        self.pad(1)
        other = e.alloc(512)
        e.w32(other, self.fw['fw_inst_vt_sample'])
        e.w32(app + 0x2548, other)
        e.w8(other + 0xd8 + 24, 1)
        e.w32(other + 0xd8 + 28, data + 2 * 32768)
        e.w8(ram + 45, 3)  # another preview is playing slot 3
        self.race = lambda: e.w32(self.rd + 28, data)
        change(2, 1)
        assert not self.race and not e.r8(other + 0xd8 + 24) and e.r8(ram + 45) == 1
        e.w8(self.rd + 24, 0)
        self.pad(1)
        e.call(self.cfw['cfw_slicer_unlatch'])
        assert not e.r8(self.rd + 24)

        # A true stock note reusing this sample takes the reader back, even without any LFO mapping.
        e.w32(self.pool, e.fake_vtable({0: pool_lookup}))
        e.w32(self.pitch + 20, self.pool)
        e.w32(self.pitch - 4, self.rd)
        planes = e.alloc(8)
        e.write(self.pitch + 24, struct.pack('<III', planes, planes, planes + 8))
        for idx, value in [(0, 7600), (7, 2), (9, 32767)]:
            target = self.vcall(self.inst, 0x18, idx)
            e.write(target, struct.pack('<4h2h4B', 0, value, 0, 0, 0, 32767, 2, 0, 0, 0))
        # A stock note that finds no sample must not release the active pad.
        lookups = []
        addr = pool_lookup & ~1
        e.mu.hook_add(UC_HOOK_CODE, lambda *_: lookups.append(1), begin=addr, end=addr)
        sample_target = self.vcall(self.inst, 0x18, 7)
        for slot in (0, 4, 255):
            self.pad(1)
            assert e.r8(ram + 45) == 1
            e.write(sample_target + 2, struct.pack('<h', slot))
            self.vcall(self.inst, 0x10, 72)
            assert len(lookups) == 1 and e.r8(ram + 45) == 1, (self.name, slot)
            lookups.clear()
            self.check_voice(1)
            change(2, 0)
            assert not e.r8(ram + 45)
        print('PASS', self.name, 'empty stock slots leave pad owned until pool deletion')
        e.write(sample_target + 2, struct.pack('<h', 2))
        self.pad(1)
        assert e.r8(ram + 45) == 1
        self.vcall(self.inst, 0x10, 72)
        assert e.r32(self.pitch) == 1200 and not e.r8(ram + 45)
        change(2, 1)
        e.call(self.cfw['cfw_slicer_unlatch'])
        assert e.r8(self.rd + 24)
        self.vcall(self.inst, 0x14)

        # Reopening the same project overwrites stock's whole name buffer, including the CFW mark.
        mod, project = e.alloc(16384), e.alloc(2048)
        e.w32(self.mod_slot, mod)
        e.w32(mod, 0x4d4f4432 if 'cfw_lfo_trigger' in self.cfw else 0x4d4f4431)
        for fn in ('cfw_thin_tick', 'cfw_jam_main', 'cfw_lfo_blink'):
            e.stub(self.cfw[fn], lambda *_: 0)
        e.stub(self.fw['fw_file_open'], lambda *_: 0)
        e.w32(self.fw['fw_millis'], 31000)
        e.w32(app + (0x4430 if self.plus else 0x2e60), project)
        e.write(project + 0xe4, b'/Projects\0')
        e.mu.ctl_flush_tb()

        def reopen():
            e.write(project + 0x2c, b'Loop'.ljust(32, b'\0'))
            e.call(self.cfw['cfw_mod_tick'], app)
            assert e.r8(project + 0x2c + 31) == 0xa5

        reopen()
        self.pad(1)
        assert e.r8(self.rd + 24)
        e.call(self.cfw['cfw_mod_tick'], app)
        assert e.r8(self.rd + 24)  # ordinary tick on the same project
        reopen()
        assert not e.r8(self.rd + 24)
        print('PASS', self.name, 'delete, insert, release, stock note, project reload')

    def test(self):
        e = self.e
        self.load()
        self.set_trig(0, 3, False)
        self.reject()
        self.set_trig(0, 3)
        self.vcall(self.step(0, 3), 0x10, 9, 2)
        self.pad(1)
        self.check_voice(1)
        assert tuple(self.helpers) == self.expected
        cold = self.masked_counts[-1]
        # An active voice on this sample keeps its existing pitch and output level.
        e.w32(self.pitch, 1200)
        e.write(self.rate, struct.pack('<f', 96000 / 44100))
        e.w32(self.pos - 4, 0x3f000000)
        e.w8(self.start + 0x11, 1)
        level = self.rd + (0x54 if self.plus else 0x50)
        e.w32(level, 0x2a001aaa)
        self.pad(3)
        assert not self.helpers and e.r32(self.pitch) == 1200 and e.r32(level) == 0x2a001aaa
        assert e.r32(self.pos) == 12287 and not e.r32(self.pos - 4) and not e.r8(self.start + 0x11)
        assert bytes(e.mu.mem_read(self.rate, 4)) == struct.pack('<f', 96000 / 44100)
        warm = self.masked_counts[-1]
        # Same first PCM address, but different metadata or stereo plane. Never steal the active voice.
        self.load(rate=22050)
        self.reject()
        self.load(frames=8192)
        self.reject()
        self.load(channels=2)
        self.reject()
        self.load()
        e.w32(self.channels, self.right)
        self.reject()
        self.load()
        e.w8(self.rd + 0x18, 0)
        for rate in (0, -1, 1e-10, float('nan'), float('inf')):
            e.write(self.rate, struct.pack('<f', rate))
            self.reject()
        e.write(self.rate, struct.pack('<f', 1.0))
        e.w32(self.pitch + 12, 0)
        self.reject()
        e.w32(self.pitch + 12, self.rd)
        self.reader = 0
        self.reject()
        self.reader = self.rd
        for rate in (0, -1, 7999, 192001, float('nan'), float('inf')):
            self.load(rate=rate)
            self.reject()
        self.load(frames=0)
        self.reject()
        self.load(frames=1)
        self.reject()
        self.load(channels=2)
        e.w32(self.channels + 4, 0)
        self.reject()
        self.load()
        self.resident = 1024
        self.reject()
        # A note started by the IRQ just before masking must survive.
        self.resident = None
        self.load(rate=22050)
        self.race = lambda: e.w8(self.rd + 0x18, 1)
        self.pad(1)
        assert not self.race and not self.writes and e.r8(self.rd + 0x18)
        # Now stopped. Rebind the reader even if only the rate has changed.
        e.w8(self.rd + 0x18, 0)
        self.pad(0)
        self.check_voice(0, rate=22050)
        assert e.r32(self.pitch) == 0
        if self.plus:
            self.load(channels=2)
            e.w8(self.rd + 0x18, 0)
            self.pad(2)
            self.check_voice(2, channels=2)
            e.w32(self.channels + 4, self.right + 64)
            self.reject()
        # Nonzero live pitch offsets take the slower stock exponentiation path under the lock.
        for offset in (-6000, -1, 811, 5900):
            e.w8(self.rd + 0x18, 0)
            e.w32(self.rd + 0x1c, 0)
            e.w32(self.pitch + 4, offset)
            self.load()
            self.pad(1)
            assert e.r8(self.rd + 0x18) and e.r32(self.pitch + 4) == offset & 0xffffffff
        e.w32(self.pitch + 4, 0)
        # Regression budgets in emulated instructions between IRQ switches, not hardware timings.
        assert cold < 200 and warm < 100 and max(self.masked_counts) < 420, self.masked_counts
        # The pool metadata is synthetic here. Exercise the exact 256 KiB boundary without rendering.
        for channels in (1, 2):
            limit = 262144 // (2 * channels)
            e.w8(self.rd + 0x18, 0)
            self.load(channels=channels, frames=limit - 1)
            if channels == 1 or self.plus:
                self.pad(0)
                self.check_voice(0, channels, limit - 1)
            else:
                self.reject(0)  # both Play profiles are mono only
            e.w8(self.rd + 0x18, 0)
            self.load(channels=channels, frames=limit)
            self.reject(0)
        # The stream registry may be missing. A large sample never binds a cold voice.
        e.w8(self.rd + 0x18, 0)
        self.load(frames=131072)
        self.messages.clear()
        self.reject(0)
        assert self.messages == [b'Short samples only'], self.messages
        self.resident = 32768
        self.reject(0)
        # Even a previously bound stream must not play until streaming audition is validated.
        e.w32(self.start - 4, 131072)
        e.w32(self.start - 8, 1)
        if self.plus:
            e.w32(self.rd + 0x20, 0)
        e.write(self.pitch + 16, struct.pack('<f', 48000))
        e.write(self.rate, struct.pack('<f', 48000 / 44100))
        self.reject(0)
        self.reject(1)
        e.write(self.save + 1344 + 2, struct.pack('<H', 4096))
        self.reject(0)  # even inside the resident prefix

        # Bypass the pool's usual validation to exercise the local guards before any division or lookup.
        def malformed(emu, pool, slot, out, *_):
            emu.write(out, struct.pack('<IIIIfI', left, right, channels, 16384, 48000, 0))
            return 1

        self.resident = None
        e.stub(self.cfw['cfw_pool_sample'], malformed, 'bad sample')
        e.mu.ctl_flush_tb()
        for channels, left, right in [(0, self.left, self.right), (1, 0, 0), (2, self.left, 0),
                                      (2, self.left, self.left)]:
            self.reject()
            names = [name for name, _ in e.trace]
            assert 'bad sample' in names and 'resident' not in names
        print('PASS', self.name, 'cold, warm, guards, restart, stream. Instructions between IRQ switches',
              cold, warm, max(self.masked_counts))


def main():
    if not __debug__:
        raise SystemExit('Run without -O so assertions are enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plus', type=Path)
    parser.add_argument('play', type=Path)
    parser.add_argument('--pool-sites', action='store_true', help='check the calls in both stock PPF files')
    args = parser.parse_args()
    # Stock pool vtable method and the slot holding the gain table pointer on each board.
    for build, target, image, lookup, gain in [
        (args.plus, 'playplus-1.3.0', 'rt1062', 0x600cad3d, 0x20037eac),
        (args.play, 'play-1.6.0-k66', 'rt1062', 0x600418b1, 0x2002793c),
        (args.play, 'play-1.6.0-k66', 'k66', 0x0001bb95, 0x20001c28),
    ]:
        Audition(build, target, image).test()
        lifecycle = Audition(build, target, image)
        if args.pool_sites:
            lifecycle.pool_sites(target)
        lifecycle.boot_flags()
        lifecycle.lifecycle(lookup)
        Audition(build, target, image).render_test(lookup, gain)


if __name__ == '__main__':
    main()
