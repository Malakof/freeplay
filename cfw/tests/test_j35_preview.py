#!/usr/bin/env python3
"""Resident mono Beat through real Slicer input, detector, pool and voice helpers.

Run with a candidate build directory. No boot, hardware or SD. The stream
reserve and the sample planes are supplied directly by the ARM fixture.
"""

from functools import partial
import hashlib
from pathlib import Path
import struct
import sys
from unittest.mock import patch

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ
from emu import Emu
from vdev_stream import ENT0
from test_j32_cuts import Slicer, PLUS, RT, K66
from test_j34_beat import impulses

ROOM = 0xC0000
TAIL = 256
FRAMES = 124518  # Two bars at 170 BPM, 44.1 kHz.


def check(root, profile):
    with patch('emu_slice.Emu', partial(Emu, count_instructions=False)):
        d = Slicer(root, profile)
    b, e = d.b, d.e
    ram = d.fw['cfw_ram']
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, image.name, hashlib.sha256(image.read_bytes()).hexdigest(), flush=True)
    e.call(d.cfw['cfw_ram_check'])
    plus = profile == PLUS
    pcm = 0x71400000 if profile == K66 else 0x81800000
    e.mu.mem_map(pcm, 0x80000)
    st = 0x71F3EE80 if profile == K66 else 0x81900000
    e.mu.mem_map(st & ~4095, ROOM + 4096)
    table = e.alloc(8)
    e.w32(d.entries + b.ENT_CH_BEGIN, table)
    inst = 0x20024800
    rd, pitch = inst + b.INST_READER, inst + b.INST_PITCH
    e.w32(inst, d.fw['fw_inst_vt_sample'])
    e.w32(pitch + 12, rd)
    e.w32(d.save + 2376, inst)
    assert e.call(d.cfw['cfw_mod_reader'], 0) == rd
    initial = bytes(e.mu.mem_read(inst, 512))

    def load(n=FRAMES, channels=1, rate=44100, invalid=False):
        d.reset()
        e.write(inst, initial)
        e.w8(ram + 45, 0)
        e.write(d.entries + b.ENT_NAME, b'Mono\0')
        e.w32(d.entries + b.ENT_CH_END, table + 4 * channels)
        e.w32(d.entries + b.ENT_FRAMES, n)
        e.write(d.entries + b.ENT_RATE, struct.pack('<f', rate))
        x = 0x90000000 if invalid else pcm
        e.w32(table, x)
        e.w32(table + 4, x + n * 2)
        if not invalid:
            left, right = impulses(n, 32, channels)
            e.write(x, left)
            if channels == 2:
                e.write(x + n * 2, right)
        return d.image()

    def tick(n=1):
        for _ in range(n):
            e.call(d.cfw['cfw_slicer_key'], d.app, 0)
        assert not d.irq_masked and not d.lock_violations

    def preview():
        return bool(e.call(d.cfw['cfw_slicer_state']) & 1)

    def pad(k):
        key = k // 16 * 20 + k % 16
        for event in (b.IN_PRESS, b.IN_RELEASE):
            assert d.event(b.IN_PAD, key, event)
        assert not e.r32(d.fw['fw_edit_lock_depth'])

    def activated():
        return e.r8(rd + b.RD_ACTIVE)

    def edges():
        return e.r32(rd + b.RD_START), e.r32(rd + b.RD_END)

    if not plus:
        # With no usable stream allocation Beat must leave SLICES available.
        before = load()
        d.tap(b.BTN_TOP)
        assert not preview() and d.image() == before
        d.turn(1)
        assert d.cuts()[0] > 2
        d.back()
        assert d.image() == before
        print(profile, 'manual and Undo without reserve PASS', flush=True)
        e.write(st, bytes([0xA7]) * ROOM)
        if profile == K66:
            e.stub(d.cfw['cfw_res_take'], lambda *_: 1)
        else:
            e.stub(d.cfw['cfw_ext_ok'], lambda *_: 1)
            e.stub(d.cfw['cfw_state_new'], lambda _, size, *_a: 0 if size else st)
        e.w8(d.fw['fw_fatfs'], 0)
        e.call(d.cfw['cfw_st_tick'])
        assert e.r32(ram + 160) == st
        tail = e.call(d.cfw['cfw_st_beat'])
        assert tail == st + ROOM - TAIL and not any(e.mu.mem_read(tail, TAIL))
        voices = e.r32(st + 64)
        end = e.r32(voices + 7 * 32 + 28) + 16384 * 2
        # C24 includes the 144-byte workspace paths and a 256-byte source path.
        assert end - st == 779336 and end < tail
        guard = bytes(e.mu.mem_read(end - 64, tail - end + 64))
        print(profile, 'stream end', end - st, 'Beat', tail - st, 'gap', tail - end, flush=True)
    else:
        e.w32(ram + 160, st)
        e.w32(st, 0x5354524D)

    before = load()
    d.tap(b.BTN_TOP)
    assert preview()
    tick(3)
    d.tap(b.BTN_TOP)
    assert preview() and d.image() == before
    for side in range(16, 20):
        assert not d.event(b.IN_PAD, side, b.IN_PRESS)
        assert not d.event(b.IN_PAD, side, b.IN_RELEASE)
    assert d.image() == before and not activated()
    tick(58)
    bp = e.r32(d.slots + 12) + 104 if plus else tail
    assert e.r8(bp + 179) == 1 and e.r16s(bp + 182) == 32
    pad(31)
    expected = edges()
    assert activated() and expected[0] > 120000 and expected[1] == FRAMES, expected
    assert e.r32(rd + b.RD_POS) == expected[0] and e.r32(rd + b.RD_DATA) == pcm
    assert e.r32(pitch) == 0 and e.r32(rd + b.RD_STEP) == 0x3F800000
    # Obtain the real stock reader output. Use the same gain table and
    # allocator fixture as slicer_audition.py, on the proposed final region.
    table_ptr = {PLUS: 0x20037EAC, RT: 0x2002793C, K66: 0x20001C28}[profile]
    lut = e.alloc(20002)
    e.write(lut, struct.pack('<10001H', *(8192 * i // 7600 for i in range(10001))))
    e.w32(table_ptr, lut)
    e.w32(rd + (0x54 if plus else 0x50), 7600)
    e.w32(rd + (0x6C if plus else 0x64), 0xFFFF)
    block = e.alloc(0x208)

    def allocate(cpu, channels, *_):
        cpu.write(block, bytes(0x208))
        cpu.w32(block + 4, channels)
        return block

    e.stub(d.fw['fw_audio_alloc'], allocate, 'Audio block')
    rendered = []
    for _ in range(40):
        result = e.call(d.fw['fw_reader_render'], rd)
        if not result:
            assert not activated()
            break
        assert result == block and e.r32(block + 4) == 1
        rendered.extend(struct.unpack('<128h', e.mu.mem_read(result + 8, 256)))
    else:
        raise AssertionError('The last slice did not stop')
    peak = max(map(abs, rendered))
    first = next(i for i, sample in enumerate(rendered) if sample)
    last = max(i for i, sample in enumerate(rendered) if sample)
    digest = hashlib.sha256(struct.pack(f'<{len(rendered)}h', *rendered)).hexdigest()
    print(profile, 'resident preview before Play', len(rendered), first, last, peak, digest, flush=True)
    assert 0 < peak < 32767 and first < 64 and 70 <= last <= 160
    assert (len(rendered) - 128) < FRAMES - expected[0] <= len(rendered)
    assert d.image() == before
    pad(31)
    pad(30)
    assert activated() and edges()[1] == expected[0]
    e.w32(rd + b.RD_DATA, pcm + 64)
    foreign = bytes(e.mu.mem_read(inst, 512))
    pad(31)
    assert bytes(e.mu.mem_read(inst, 512)) == foreign
    e.w8(rd + b.RD_ACTIVE, 0)
    pad(31)
    assert activated() and edges() == expected and e.r32(rd + b.RD_DATA) == pcm
    assert d.image() == before
    e.w32(d.fw['fw_millis'], 33000)
    d.tap(b.BTN_TOP)
    assert d.cuts()[0] == 32 and not preview()
    d.back()
    assert d.image() == before
    print(profile, 'side columns, double tap, cold, warm, foreign, idle, last slice', expected, 'Apply and Undo PASS', flush=True)

    for channels, rate, frames, truncated in (
        (1, 7999, FRAMES, False),
        (1, 192001, FRAMES, False),
        (1, 44100, 131072, False),
        (1, 44100, FRAMES, True),
        (2, 44100, 62259, False),
    ):
        before = load(frames, channels, rate, invalid=True)
        if channels == 2 and plus:
            e.w32(table + 4, 0)
        e.w32(st + 20, 0)
        e.write(st + ENT0, struct.pack('<III', frames if truncated else 0, 32768, 0x90000000))
        d.tap(b.BTN_TOP)
        tick()
        bp = e.r32(d.slots + 12) + 104 if plus else tail
        assert not preview() or e.r8(bp + 179) == 2, (frames, rate, channels, truncated)
        pad(0)
        assert not activated() and d.image() == before
        if preview():
            d.tap(b.BTN_BOT)
    e.w32(st + ENT0, 0)
    for reason in ('rename', 'busy', 'other plane', 'cancel'):
        before = load()
        d.tap(b.BTN_TOP)
        tick(2)
        assert preview()
        if reason == 'busy':
            e.w8(ram + 46, 1)
            e.w32(d.entries + b.ENT_CH_BEGIN, 0x91000000)
            tick()
            e.w32(d.entries + b.ENT_CH_BEGIN, table)
            e.w8(ram + 46, 0)
        elif reason == 'cancel':
            d.tap(b.BTN_BOT)
        else:
            if reason == 'rename':
                e.write(d.entries + b.ENT_NAME, b'New\0')
            else:
                e.w32(table, pcm + 64)
            pad(0)
        assert not preview() and d.image() == before and not activated(), reason
    # During a pool change the channel vector may already be detached.
    # A held pad must still have a matching release and the previous cut
    # must remain undoable, even across several complete update cycles.
    for heads in (False, True):
        before = load()
        d.turn(1)
        assert d.cuts()[0] > 2
        d.tap(b.BTN_TOP)
        tick()
        assert preview() and d.event(b.IN_PAD, 2, b.IN_PRESS)
        e.w8(ram + 46, 1)
        e.w32(d.entries + b.ENT_CH_BEGIN, 0x91000000)
        e.w32(d.entries + b.ENT_CH_END, 0x91000004)
        if heads:
            for draw in (0, 1):
                assert not e.call(d.cfw['cfw_slicer_heads'], d.app, 0, draw)
        else:
            for _ in range(3):
                tick()
                e.call(d.cfw['cfw_slicer_tick'], d.app)
        e.w32(d.entries + b.ENT_CH_BEGIN, table)
        e.w32(d.entries + b.ENT_CH_END, table + 4)
        e.w8(ram + 46, 0)
        if heads:
            tick()
        assert not preview() and not activated()
        assert d.event(b.IN_PAD, 2, b.IN_RELEASE)
        d.back()
        assert d.image() == before and not d.irq_masked and not d.lock_violations
    print(profile, 'busy across three ticks, both playhead paths, paired release and Undo PASS', flush=True)
    # The entire visit may occur within one pool operation. A pad left
    # down on page exit must not disable knob edits on the next visit.
    def leave():
        for _ in range(2):
            e.call(d.cfw['cfw_slicer_tick'], d.app)
        assert not e.call(d.cfw['cfw_slicer_rgb'], 0)

    def led():
        p = e.call(d.cfw['cfw_slicer_rgb'], 0)
        assert p
        return bytes(e.mu.mem_read(p, 3))

    for already_visible in (True, False):
        before = load()
        if already_visible:
            tick()
        e.w8(ram + 46, 1)
        tick()
        assert d.event(b.IN_PAD, 0, b.IN_PRESS)
        tick()
        leave()
        e.w8(ram + 46, 0)
        tick()
        assert not e.call(d.cfw['cfw_slicer_state']) & 4
        assert not d.event(b.IN_PAD, 0, b.IN_RELEASE)
        assert not activated() and d.image() == before

    # Re-enter the previous page with the same cuts. The old LEDs must
    # disappear while busy and a single refresh must redraw them afterwards.
    lit = led()
    assert any(lit)
    leave()
    e.w8(ram + 46, 1)
    tick()
    assert d.event(b.IN_PAD, 0, b.IN_PRESS)
    assert led() == bytes(3)
    e.w8(ram + 46, 0)
    refresh = []
    addr = d.cfw['cfw_refresh_pads'] & ~1
    hook = e.mu.hook_add(UC_HOOK_CODE, lambda *_: refresh.append(1), begin=addr, end=addr)
    tick(2)
    e.mu.hook_del(hook)
    assert len(refresh) == 1 and led() == lit
    assert d.event(b.IN_PAD, 0, b.IN_RELEASE)
    assert d.image() == before and not activated()
    print(profile, 'busy page entry, exit and return, LED clearing and refresh PASS', flush=True)
    if plus:
        before = load(62259, 2)
        d.tap(b.BTN_TOP)
        tick(31)
        assert e.r16s(e.r32(d.slots + 12) + 286) == 32
        pad(31)
        assert activated() and e.r32(rd + b.RD_DATA + 4) == pcm + 2 * 62259 and edges()[0] > 59000
        assert d.image() == before
    else:
        assert bytes(e.mu.mem_read(end - 64, len(guard))) == guard
    print(profile, 'rate, channels, length, truncation, busy, rename, cancellation PASS', flush=True)
    # No UI refresh between pool replacement and APPLY. The reader and the
    # cancelled plan must both let go even when every metadata field matches.
    pool = e.r32(d.project + b.PROJ_POOL)
    e.w32(d.fw['fw_app_obj'] + 0x2544, inst)  # pool_begin uses the stock engine table
    swaps = []

    def replace(cpu, obj, slot, *_):
        assert obj == pool and not slot and cpu.r8(ram + 46)
        assert not activated()
        swaps.append(slot)
        cpu.write(pcm, bytes(FRAMES * 2))
        return 0

    e.stub(d.cfw['ext_st_delete'], replace)
    e.w8(ram + 51, 1)
    e.stub(d.cfw['ext_st_insert'], replace)
    if plus:
        e.stub(d.cfw['cfw_psw_room'], lambda *_: 0)
    for complete, insert, key in ((False, False, b.BTN_TOP), (True, False, b.BTN_TOP),
                                  (True, True, b.BTN_TOP), (True, True, b.BTN_PLAY),
                                  (True, False, b.BTN_SHIFT)):
        before = load()
        d.tap(b.BTN_TOP)
        tick(61 if complete else 2)
        assert preview()
        if complete:
            pad(31)
            assert activated()
        e.w32(d.fw['fw_millis'], 33000)
        if insert:
            e.call(d.cfw['cfw_st_insert'], pool, 0, 0, 0, 0)
        else:
            e.call(d.cfw['cfw_st_delete'], pool, 0)
        assert swaps.pop() == 0 and not e.r8(ram + 46) and not activated()
        if key == b.BTN_TOP:
            d.tap(key)
        else:
            assert not d.event(b.IN_KEY, key, b.IN_PRESS)
            assert not d.event(b.IN_KEY, key, b.IN_RELEASE)
        assert not preview() and d.image() == before and not d.lock_violations
    print(profile, 'PASS same address and name, mid-scan and APPLY, active audition retired', flush=True)

    # Real Slicer entry and ticks. Compare every cut, not only the final
    # slice audio. Run the exact same mono input on all three profiles.
    cuts = e.alloc(64)
    results = []
    for rate in (8000, 44100, 48000, 96000, 192000):
        frames = 131071
        before = load(frames, rate=rate)
        hop = max(64, rate // 172)
        windows = 8 if rate < 49152 else 4 if rate < 98304 else 2
        budget = hop * windows
        # The previous window ends in a sparse, louder peak. A dense attack
        # late in the current window must not move back to that peak.
        start = (frames // 2 // hop) * hop
        pos = start + hop // 2
        data = bytearray(frames * 2)
        for k in range(0, start, hop):
            struct.pack_into('<h', data, 2 * k, 29000)
        for k in range(pos, start + hop):
            struct.pack_into('<h', data, 2 * k, 18000 if k & 1 else -18000)
        e.write(pcm, data)
        d.tap(b.BTN_TOP)
        bp = e.r32(d.slots + 12) + 104 if plus else tail
        assert preview() and not e.r32(bp)
        peak_reads = 0

        def watch(mu, access, addr, size, value, user):
            nonlocal reads
            assert pcm <= addr and addr + size <= pcm + frames * 2
            reads += size // 2

        hook = e.mu.hook_add(UC_HOOK_MEM_READ, watch, begin=pcm, end=pcm + 2 * frames + 1)
        e.mu.ctl_flush_tb()
        try:
            for offset in range(0, frames, budget):
                reads = 0
                tick()
                assert e.r32(bp) == min(offset + budget, frames)
                assert 0 < reads <= 4 * budget <= 4 * 2284, (rate, offset, reads)
                peak_reads = max(peak_reads, reads)
        finally:
            e.mu.hook_del(hook)
        assert e.r8(bp + 179) == 1 and d.image() == before
        # Steady peaks establish a constant envelope from frame zero.
        # Only the later dense attack is a new onset.
        expected = (pos - hop // 6) * 32767 // frames
        for level in range(1, 17):
            e.write(cuts, bytes(64))
            e.call(d.cfw['beat_pick'], bp, level, cuts)
            results.append(bytes(e.mu.mem_read(cuts, 64)))
            # 18,000 / 29,000 first clears level 4 (60%).
            assert e.r16s(cuts) == (0 if level < 4 else 2), (rate, level, e.r16s(cuts))
            if level >= 4:
                assert abs(e.r16s(cuts + 2) - expected) <= 1, (rate, level, e.r16s(cuts + 2), expected)
        print(profile, rate, 'frames/tick', budget, 'peak reads', peak_reads,
              'cuts', struct.unpack('<32H', results[-1])[:5], flush=True)
        d.tap(b.BTN_BOT)
        assert not preview() and d.image() == before
    return digest, tuple(results)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Supply one build root and keep assertions enabled')
    assert len({check(Path(sys.argv[1]), board) for board in (PLUS, RT, K66)}) == 1
