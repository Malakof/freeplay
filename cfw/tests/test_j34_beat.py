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
    channels = e.alloc(8)
    e.w32(d.entries + b.ENT_CH_BEGIN, channels)
    e.w32(d.fw['cfw_ram'] + 160, STREAM)
    e.w32(STREAM, 0x5354524D)
    e.w32(STREAM + 4, 17)
    e.w32(STREAM + 8, 41)

    def opened(frames, nch, rate, count, truncated=False):
        d.reset()
        x, y = PCM, PCM + 2 * frames if nch == 2 else PCM
        # Invalid pointers make any read by the refused path a test failure.
        if frames * nch * 2 >= LIMIT or truncated:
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
        e.write(STREAM + 164, struct.pack('<III', frames if truncated else 0, 32768, x))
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
