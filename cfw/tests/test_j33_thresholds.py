#!/usr/bin/env python3
"""Exercise Beat preview with linked ARM input, scan and cut handlers.

    python3 cfw/tests/test_j33_thresholds.py BUILD_ROOT

Use prebuilt Play+ and universal Play images. No boot, hardware or card.
The fixture supplies resident PCM and a clock. No waveform drawing or audition.
"""
from functools import partial
from hashlib import sha256
from pathlib import Path
import struct
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_PROT_ALL, UC_PROT_NONE
from emu_slice import Emu
from test_j32_cuts import Slicer, PLUS, RT, K66, CUT

FRAMES = 32768
PLANE = FRAMES * 2
# Four interior attacks separated by 7168 frames at 44.1 kHz. The detector
# leaves 42 frames of lead-in, then scales to 0..32767. Use fixed expected
# positions and level groups, independent of the firmware threshold table.
AT = (4160, 11328, 18496, 25664)
CUTS = (4117, 11285, 18453, 25621)
FOUR = tuple(zip(AT, (30000, 29000, 12000, 2500)))
CASES = (
    ('four', FOUR, (CUTS[:2],) * 6 + (CUTS[:3],) * 6 + (CUTS,) * 4),
    ('one layout', FOUR[:1], (CUTS[:1],) * 16),
    ('silence', (), ((),) * 16),
    # A peak at the very start sets the maximum but cannot become a cut.
    ('empty to usable', ((0, 30000), FOUR[2]), ((),) * 6 + (CUTS[2:3],) * 10),
)


def check(root, profile):
    folder = root / (PLUS if profile == PLUS else K66)
    image = folder / ('PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf')
    link = folder / ('link.map' if profile == PLUS else 'link_k66.map' if profile == K66 else 'link_rt1062.map')
    print(profile, image.name, sha256(image.read_bytes()).hexdigest(),
          link.name, sha256(link.read_bytes()).hexdigest(), flush=True)
    with patch('emu_slice.Emu', partial(Emu, count_instructions=False)):
        d = Slicer(root, profile)
    b, e = d.b, d.e
    pcm = 0x71400000 if profile == K66 else 0x81800000
    reserve = 0x71F3EE80 if profile == K66 else 0x81900000
    e.mu.mem_map(pcm, 2 * PLANE)
    e.mu.mem_map(reserve & ~4095, 0xC1000)
    e.w32(d.fw['cfw_ram'] + 160, reserve)
    e.w32(reserve, 0x5354524D)
    table = e.alloc(8)
    e.w32(table, pcm)
    e.w32(table + 4, pcm + PLANE)
    e.w32(d.entries + b.ENT_CH_BEGIN, table)
    e.w32(d.entries + b.ENT_FRAMES, FRAMES)
    e.write(d.entries + b.ENT_RATE, struct.pack('<f', 44100))
    e.write(d.entries + b.ENT_NAME, b'J33\0')

    reads = [0, 0]
    calls = {'beat_scan_tick': 0, 'beat_distinct': 0}

    def watch(mu, access, addr, size, value, user):
        reads[(addr - pcm) // PLANE] += 1

    def count(mu, address, size, name):
        calls[name] += 1

    e.mu.hook_add(UC_HOOK_MEM_READ, watch, begin=pcm, end=pcm + 2 * PLANE - 1)
    for name in calls:
        addr = d.cfw[name] & ~1
        e.mu.hook_add(UC_HOOK_CODE, count, user_data=name, begin=addr, end=addr)

    def active():
        return bool(e.call(d.cfw['cfw_slicer_state']) & 1)

    def tick():
        key = e.call(d.cfw['cfw_slicer_key'], d.app, 0)
        assert not d.irq_masked and not d.lock_violations and not e.r32(d.fw['fw_edit_lock_depth'])
        return key

    def trial(label, peaks, layouts, channels):
        d.reset()
        original = d.image()
        assert d.cuts() == (2, 16384)
        opened = 0xffffff00 if label == 'empty to usable' else 32000
        clock = d.fw['fw_millis']
        e.w32(clock, opened)
        planes = bytearray(2 * PLANE)
        for i, (frame, peak) in enumerate(peaks):
            struct.pack_into('<h', planes, (i % channels) * PLANE + 2 * frame, peak)
        e.mu.mem_protect(pcm, 2 * PLANE, UC_PROT_ALL)
        e.write(pcm, planes)
        e.w32(d.entries + b.ENT_CH_END, table + 4 * channels)
        reads[:] = [0, 0]
        start = calls['beat_scan_tick']
        d.tap(b.BTN_TOP)
        # Play+ uses the inline preview. Both mono Plays use the reserve tail.
        bp = e.r32(d.slots + 12) + 104 if profile == PLUS else e.call(d.cfw['cfw_st_beat'])
        assert bp and active() and e.r32(bp+172) == opened
        assert e.r8(bp+178) == 8 and e.r8(bp+179) == 0 and e.r8(bp+180) == channels
        assert d.event(b.IN_KNOB, b.SE_KNOB, 8)
        assert e.r8(bp+178) == 8 and d.image() == original
        for i in range(1, 17):
            e.w32(clock, opened + i * 10)
            tick()
            assert e.r32(bp) == i * 2048 and e.r8(bp+179) == int(i == 16)
        scanned = calls['beat_scan_tick']
        assert scanned - start == 16 and reads[0] and bool(reads[1]) == (channels == 2)
        scan = bytes(e.mu.mem_read(bp, 156))
        initial_reads = tuple(reads)
        # Fail on a guest read of either plane, even if it would not change
        # the cut list. Pool metadata and the detected peaks remain available.
        e.mu.mem_protect(pcm, 2 * PLANE, UC_PROT_NONE)

        def expect(level):
            cuts = layouts[level-1]
            n = len(cuts) + 1 if cuts else 0
            assert active() and e.r8(bp+178) == level, (label, level, e.r8(bp+178))
            assert e.r16s(bp+182) == n, (label, level, n, e.r16s(bp+182))
            assert tuple(e.r16s(bp+184+2*i) for i in range(len(cuts))) == cuts
            assert bytes(e.mu.mem_read(bp, 156)) == scan and d.image() == original

        def encoder(level):
            delta = level - e.r8(bp+178)
            if delta:
                d.turn(delta)
            expect(level)

        def knob(delta):
            level = e.r8(bp+178)
            order = range(1, 16) if delta > 0 else range(-1, -16, -1) if delta < 0 else ()
            options = ((level - 1 + i) % 16 + 1 for i in order)
            want = next((k for k in options if layouts[k-1] != layouts[level-1]), level)
            old = calls['beat_distinct']
            assert d.event(b.IN_KNOB, b.SE_KNOB, delta)
            assert calls['beat_distinct'] == old + 1
            expect(want)
            return want

        expect(8)
        pts = e.call(d.cfw['cfw_pts'])
        for delta, zoom in ((1, 1), (-1, 0)):
            assert d.event(b.IN_ENC, 0, delta, True)
            assert e.r8(pts+8) == zoom
            expect(8)
        d.turn(-27)
        expect(1)
        d.turn(-1)
        expect(1)
        d.turn(27)
        expect(16)
        d.turn(1)
        expect(16)
        if label == 'four':
            route = [knob(delta) for delta in (1, -1, -1, -1, 1, 1, 1)]
            assert route == [1, 16, 12, 6, 7, 13, 1]
            print('Sample Start from 16', route, flush=True)
        for level in range(1, 17):
            for delta in (-27, -8, -1, 0, 1, 8, 27):
                encoder(level)
                knob(delta)
            tick()
        encoder(8)
        if label in ('four', 'empty to usable'):
            if label == 'four':
                encoder(7)
                assert knob(1) == 13
                final = 13
            else:
                encoder(1)
                final = knob(1)
                assert final == 7
            e.w32(clock, opened + 499)
            key = tick()
            assert d.event(b.IN_KEY, b.BTN_TOP, b.IN_PRESS)
            expect(final)
            e.w32(clock, opened + 500)
            for event in (b.IN_HOLD, b.IN_RELEASE):
                assert d.event(b.IN_KEY, b.BTN_TOP, event)
                expect(final)
            assert tick() != key
            d.tap(b.BTN_TOP)
            cuts = layouts[final-1]
            saved, steps = d.image()
            assert not active() and d.cuts() == (1+len(cuts), *cuts)
            assert saved[:CUT] == original[0][:CUT] and saved[CUT+128:] == original[0][CUT+128:]
            assert steps == original[1]
            d.back()
            outcome = '499 blocked, held through 500, fresh Apply at 500, Undo'
        else:
            e.w32(clock, opened + 1000)
            if label == 'silence':
                d.tap(b.BTN_TOP)
                expect(8)
                d.tap(b.BTN_BOT)
                outcome = 'silent Apply blocked at 1000, Cancel'
            else:
                d.tap(b.BTN_BACK)
                outcome = 'Back'
        assert not active() and d.image() == original
        assert calls['beat_scan_tick'] == scanned and tuple(reads) == initial_reads
        print('PASS', profile, channels, 'channel(s)', label, '112 level/delta pairs, reads during scan',
              initial_reads, 'after scan 0, zoom in/out,', outcome, flush=True)

    for case in CASES:
        trial(*case, 1)
    if profile == PLUS:
        trial(*CASES[0], 2)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
