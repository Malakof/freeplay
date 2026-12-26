#!/usr/bin/env python3
"""J34a. Exercise 170 BPM fixtures through the linked Play+ Beat handlers.

Use python3 cfw/tests/test_j34_beat.py BUILD_ROOT. No boot, device or SD needed.
The separate manual-path check runs on the two original Play profiles.
"""

from functools import partial
import math
import struct
import sys
from pathlib import Path
from unittest.mock import patch
from emu import Emu
from vdev_stream import ENT0
from test_j32_cuts import Slicer, PLUS, RT, K66

LIMIT = 256 * 1024
PCM = 0x81800000
STREAM = PCM + 0xA0000


def impulses(n, count, channels):
    """Short, equally strong calibration impulses, alternating channel polarity."""
    left, right = bytearray(n * 2), bytearray(n * 2)
    for k in range(count):
        start = round(n * k / count)
        for t in range(84):
            value = 22000 if t % 2 else -22000
            struct.pack_into('<h', left, 2 * (start + t), value if channels == 1 or k % 3 != 1 else 0)
            struct.pack_into('<h', right, 2 * (start + t), -value if k % 3 else 0)
    return left, right


def check(root):
    with patch('emu_slice.Emu', partial(Emu, count_instructions=False)):
        d = Slicer(root, PLUS)
    b, e = d.b, d.e
    e.mu.mem_map(PCM, 0x100000)
    e.stub(d.cfw['cfw_ext_ok'], lambda *_: 1)
    channels = e.alloc(8)
    e.w32(d.entries + b.ENT_CH_BEGIN, channels)
    e.w32(d.fw['cfw_ram'] + 160, STREAM)
    e.w32(STREAM, 0x5354524D)
    e.w32(STREAM + 4, 17)
    e.w32(STREAM + 8, 41)

    def opened(frames, nch, rate, count, truncated=False, whole=False):
        d.reset()
        x, y = PCM, PCM + 2 * frames if nch == 2 else PCM
        # Invalid pointers make any read by the refused path a test failure.
        if (frames * nch * 2 >= LIMIT and not whole) or truncated:
            x, y = 0x90000000, 0x91000000 if nch == 2 else 0x90000000
        else:
            left, right = impulses(frames, count, nch)
            e.write(x, left)
            if nch == 2:
                e.write(y, right)
        e.w32(channels, x)
        e.w32(channels + 4, y)
        e.w32(d.entries + b.ENT_CH_END, channels + 4 * nch)
        e.w32(d.entries + b.ENT_FRAMES, frames)
        e.write(d.entries + b.ENT_RATE, struct.pack('<f', rate))
        e.w32(STREAM + 20, 0)
        e.write(STREAM + ENT0, struct.pack('<III', frames if truncated else 0, 32768, x))
        before = d.image()
        d.tap(b.BTN_TOP)
        layer = e.r32(d.slots + 12)
        assert layer and e.r8(layer + 282) == 8 and e.r8(layer + 284) == nch
        assert d.image() == before
        return layer, before

    def tick(layer):
        x = e.r32(layer + 104)
        e.call(d.cfw['cfw_slicer_key'], d.app, 0)
        advance = e.r32(layer + 104) - x
        assert advance <= 2284 and not d.irq_masked and not d.lock_violations
        return advance

    def verify(before):
        assert d.image() == before
        assert (e.r32(STREAM + 4), e.r32(STREAM + 8)) == (17, 41)

    for rate in (44100, 48000):
        for bars, nch in ((1, 2), (2, 1), (2, 2)):
            frames = round(rate * 240 * bars / 170)
            count = 16 * bars
            layer, before = opened(frames, nch, rate, count)
            size = 2 * nch * frames
            passes = math.ceil(frames / (8 * (rate // 172)))
            if size >= LIMIT:
                assert tick(layer) == 0 and e.r8(layer + 283) == 2 and not e.r16s(layer + 286)
                e.w32(d.fw['fw_millis'], 33000)
                d.tap(b.BTN_TOP)
                assert e.r8(layer + 282) == 8
                d.tap(b.BTN_BOT)
                verify(before)
                print('REFUSE', rate, bars, nch, frames, size, flush=True)
                continue
            for i in range(passes):
                assert tick(layer) > 0
                assert (e.r8(layer + 283) == 1) == (i + 1 == passes)
            num = e.r16s(layer + 286)
            cuts = struct.unpack(f'<{num}H', e.mu.mem_read(layer + 286, 2 * num))
            assert num == count and cuts[-1] > 32767 * (count - 1.1) / count, cuts
            assert list(cuts[1:]) == sorted(set(cuts[1:]))
            verify(before)
            e.w32(d.fw['fw_millis'], 33000)
            d.tap(b.BTN_TOP)
            assert d.cuts() == cuts
            d.back()
            verify(before)
            print('APPLY+UNDO', rate, bars, nch, frames, size, passes, cuts, flush=True)
    for nch in (1, 2):
        limit = LIMIT // (nch * 2)
        for n in (limit - 1, limit):
            layer, before = opened(n, nch, 44100, 16)
            assert bool(tick(layer)) == (n < limit)
            assert e.r8(layer + 283) == (0 if n < limit else 2)
            d.tap(b.BTN_BOT)
            verify(before)
    layer, before = opened(62259, 2, 44100, 16, True)
    assert tick(layer) == 0 and e.r8(layer + 283) == 2
    d.tap(b.BTN_BOT)
    verify(before)
    print('PASS exact mono and stereo limits and a truncated short entry', flush=True)
    # Exercise the actual insertion, header, loader and panel code separately.
    # Stock file calls are stubbed. State offsets are checked by stream.c.
    name, nout, cout, rout = (e.alloc(n) for n in (257, 4, 4, 4))
    pool = e.r32(d.project + b.PROJ_POOL)
    pending = STREAM + 40
    modes = []

    def insert(cpu, *_):
        modes.append(cpu.r32(pending))
        return 0

    e.w32(STREAM + 64, e.alloc(16384))
    e.mu.mem_map(0x82000000, 0x80000)
    e.w32(STREAM + 72, 0x82000000)
    e.stub(d.fw['fw_pool_insert'], insert)
    e.stub(d.fw['fw_wav_hdr'], lambda *_: 1)
    result = [0]
    e.stub(d.fw['fw_wav_load'], lambda *_: result[0])
    # Exercise exact byte limits before stock touches a card. A fresh import
    # gains "NNN " on copying. A workspace or project file already has it.
    for path, want in (
        ('/workspace/BeatRAM_Test.wav', 1),
        ('/Projects/BeatRAM_Test.wav', 1),
        ('/Samples/' + 'a' * 117 + '.wav', 1),
        ('/Samples/' + 'a' * 118 + '.wav', 0),
        ('workspace/samples/' + 'a' * 121 + '.wav', 1),
        ('workspace/samples/' + 'a' * 122 + '.wav', 0),
        ('/Projects/Test/samples/' + 'a' * 121 + '.wav', 1),
        ('/Projects/Test/samples/' + 'a' * 122 + '.wav', 0),
        ('/Samples/' + 'a' * 240 + '/x.wav', 1),
        ('/Samples/' + 'a' * 241 + '/x.wav', 0),
        ('/Samples/' + 'a' * 60 + '/BeatRAM_Test.wav', 2),
        ('/Samples/BeatRAM_Test.wav', 2),
    ):
        e.write(name, path.encode() + b'\0')
        e.call(d.cfw['ext_st_insert'], pool, 0, name, 0, 0)
        assert modes[-1] == want, (path, want, modes[-1])
    print('PASS stream path boundaries and long explicit BeatRAM import')

    def load(n, cap, fail=0):
        result[0] = fail
        e.w32(pending, 2)
        e.w32(nout, n)
        e.w32(cout, 2)
        assert e.call(d.cfw['ext_st_hdr'], 0, name, nout, cout)
        if n >= 131072:
            assert e.r32(nout) == 32768 and e.r32(pending) == 1
        else:
            assert e.r32(nout) == n
            rc = e.call(d.cfw['ext_st_load'], 0, name, PCM, cap, rout, nout, cout, 0)
            assert rc == fail
        e.w32(pending, 0)

    load(131073, 262146)
    load(131072, 262144)
    for cap, fail in ((1, 0), (192000, 1)):
        load(96000, cap, fail)
        layer, before = opened(96000, 2, 48000, 16, whole=True)
        assert not tick(layer) and e.r8(layer + 283) == 2
        d.tap(b.BTN_BOT)
        verify(before)
    for rate in (44100, 48000):
        frames = rate * 2
        load(frames, frames * 2)
        layer, before = opened(frames, 2, rate, 16, whole=True)
        for _ in range(60):
            tick(layer)
            if e.r8(layer + 283):
                break
        assert e.r8(layer + 283) == 1 and e.r16s(layer + 286) > 1
        e.w32(d.fw['fw_millis'], 33000)
        d.tap(b.BTN_TOP)
        assert d.image() != before
        d.back()
        verify(before)
        print('PASS two-second resident stereo Apply and Undo', rate)
    layer, before = opened(96000, 2, 48000, 16, whole=True)
    e.w32(channels + 4, PCM + 192002)
    assert not tick(layer)
    d.tap(b.BTN_BOT)
    verify(before)
    print('PASS explicit import, ordinary reload, failed load, size and rebind guards')
    # Chain the three actual hooks in their stock order. A Thumb fixture
    # supplies the two nested calls of the card-backed pool function.
    e.stub(d.cfw['cfw_psw_room'], lambda *_: 0)
    e.stub(d.fw['fw_pool_delete'], lambda *_: 0)
    base = d.fw['fw_pool_insert'] & ~1
    del e.stubs[base]
    code, data = [0xb510, 0xb084], []  # push r4,lr and make space for 4 stack args

    def literal(reg, value):
        data.append((len(code), reg, value))
        code.append(0)

    literal(0, 0)
    literal(1, name)
    literal(2, nout)
    literal(3, cout)
    literal(4, d.cfw['cfw_st_hdr'] | 1)
    code.append(0x47a0)  # blx r4
    for i, v in enumerate([rout, nout, cout, 0]):
        literal(0, v)
        code.append(0x9000 | i)  # str r0,[sp,#4*i]
    for i, v in enumerate([0, name, PCM, 192000, d.cfw['cfw_st_load'] | 1]):
        literal(i, v)
    code += [0x47a0, 0xb004, 0xbd10]  # blx r4, restore SP, pop r4,pc
    if (base + len(code) * 2) % 4:
        code.append(0xbf00)
    for i, reg, value in data:
        offset = base + len(code) * 2 - ((base + 2 * i + 4) & ~3)
        code[i] = 0x4800 | (reg << 8) | (offset // 4)
        code.extend([value & 65535, value >> 16])
    e.write(base, struct.pack('<%dH' % len(code), *code))
    e.mu.ctl_remove_cache(base, base + len(code) * 2)
    e.w32(nout, 96000)
    e.w32(cout, 2)
    assert e.call(d.cfw['cfw_st_insert'], pool, 0, name, 0, 0) == 0
    layer, before = opened(96000, 2, 48000, 16, whole=True)
    assert tick(layer) > 0
    e.call(d.cfw['cfw_st_delete'], pool, 1)
    assert not tick(layer) and not e.r8(layer + 282)  # beat_cancel clears level on identity change
    d.tap(b.BTN_BOT)
    verify(before)
    layer, before = opened(96000, 2, 48000, 16, whole=True)
    assert not tick(layer) and e.r8(layer + 283) == 2
    d.tap(b.BTN_BOT)
    verify(before)
    print('PASS chained insertion, Beat admission and pool edit mid-scan at stable address')

    for fraction in (0.25, 0.50, 0.75):
        for action in ('cancel', 'back', 'sample'):
            layer, before = opened(124518, 1, 44100, 32)
            for _ in range(round(61 * fraction)):
                assert tick(layer) > 0 and not e.r8(layer + 283)
            if action == 'sample':
                e.w32(channels, PCM + 2)
                assert tick(layer) == 0
            else:
                d.tap(b.BTN_BOT if action == 'cancel' else b.BTN_BACK)
            assert not e.r8(layer + 282)
            verify(before)
    print('PASS early, mid and late cancellation, Back and changed channel identity', flush=True)


def manual(root, profile):
    d = Slicer(root, profile)
    if 'cfw_st_beat' in d.cfw:
        assert 'beat_scan_tick' in d.cfw and not d.e.call(d.cfw['cfw_st_beat'])
    else:
        assert 'beat_list' not in d.cfw and 'beat_scan_tick' not in d.cfw
    before = d.image()
    d.tap(d.b.BTN_TOP)
    assert d.image() == before
    d.turn(1)
    assert d.cuts()[0] > 2
    d.back()
    assert d.image() == before
    print('PASS manual count and undo', profile, flush=True)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Supply one build root and keep assertions enabled')
    root = Path(sys.argv[1])
    check(root)
    for profile in (RT, K66):
        manual(root, profile)
