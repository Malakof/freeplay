#!/usr/bin/env python3
"""J35b. Mono Beat through the booted front panel, with a resident calibration sample.

Use the emulator's VPLAY_PROFILE and a fresh VPLAY_DIR for each image.
No SD import is exercised. Run with the matching Play+ or universal Play PPF.
"""

import hashlib
import sys
import hle
from vdev_midifx import BTN_PLAY
from trace_fill_order import hook_triggers
import struct
import boards
import viewer
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
from vdev_jam import main, device, link_symbol
from vdev_j65_pins import resident_sample, SLC6
from vdev_beat import FRAMES, HITS
from vdev_slicer import BTN_TOP, BTN_BOT, BTN_SHIFT, BTN_BACK, O_CUT, SE_KNOB, MAX, equal


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    plus = 'plus' in v.profile['name']
    allocations = []

    def make(cpu):
        if cpu.mu.reg_read(UC_ARM_REG_R2) == SLC6:
            allocations.append((cpu.mu.reg_read(UC_ARM_REG_R0), cpu.mu.reg_read(UC_ARM_REG_R1)))

    def sym(name):
        return link_symbol(ppf, name)

    def mem(ptr, n):
        return bytes(v.mu.mem_read(ptr, n))

    def shift(on):
        v.inputs.button(BTN_SHIFT, int(not on))
        s.run_ms(80)

    def row():
        return mem(d.step(0, 0), 64 * b.BUF_STEP_SIZE)

    def settings():
        return mem(saved, 2376)

    def slices():
        c = struct.unpack_from('<64H', settings(), O_CUT)
        return list(c[1:c[0]])

    def lit():
        return [i for i, rgb in enumerate(viewer.leds(v)[:16]) if sum(rgb)]

    def show(name):
        print(name, d.tiles(), d.texts()[-10:], lit(),
              hashlib.sha256(row() + settings()).hexdigest(), flush=True)
        s.shot(str(work / (name + '.png')))

    v.hook_addr(sym('cfw_state_make'), make)
    entry = resident_sample(v, b, ppf)
    saved = v.call_fn(sym('cfw_mod_save_data'))
    assert saved
    for i in (0, 4, 8, 12):
        s.pad(0, i, hold_ms=35, after_ms=70)
        st = d.step(0, i)
        v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, b.SP_SAMPLE, 0)
    s.touch(SE_KNOB, after_ms=220)
    assert d.tiles() == ['START', 'END']
    shift(True)
    s.tap(BTN_TOP, after_ms=100)
    s.turn(1, after_ms=145)
    shift(False)
    s.tap(BTN_BACK, after_ms=200)
    show('slices')
    assert d.tiles() == ['SLICES', 'CUT'] and slices() == equal(16)
    assert len(allocations) == 1
    slot, size = allocations[0]
    assert size == (912 if plus else 664) and v.r32(v.r32(slot)) == SLC6
    if not plus:
        stream = v.r32(v.profile['cfw_ram'] + 160)
        tail = v.call_fn(sym('cfw_st_beat'))
        assert stream and tail == stream + 0xC0000 - 256
        voices = v.r32(stream + 64)
        end = v.r32(voices + 7 * 32 + 28) + 16384 * 2
        assert tail - end == 23352
        print('Mono streaming reserve', hex(stream), hex(end), hex(tail), flush=True)
    before = row(), settings()

    def untouched():
        assert (row(), settings()) == before and not v.stopped and len(allocations) == 1

    if '--clock' in sys.argv:
        # Keep the real sequencer and audio ISR running while a synthetic
        # busy flag models a reload. Pool replacement itself is exercised
        # by test_j35_preview through the linked stock-facing wrapper.
        grid = []
        scans = []
        first = d.step(0, 0)
        def incoming(cpu, site, caller):
            i, rem = divmod(cpu.mu.reg_read(UC_ARM_REG_R0) - first, b.BUF_STEP_SIZE)
            if site == 'grid' and not rem and 0 <= i < 16:
                grid.append((i, cpu.audio_blocks))

        hook_triggers(v, ppf, incoming, require_split=True)
        v.hook_addr(sym('beat_scan_tick') & ~1, lambda cpu: scans.append(cpu.audio_blocks))
        v.audio_lost = 0  # hle creates this counter on the first missed block
        hle.enable_audio(v)
        audio_tick = v.periodic[-1]
        busy = v.profile['cfw_ram'] + 46
        s.tap(BTN_PLAY, hold_ms=35, after_ms=365)
        assert not scans and len(grid) >= 3
        s.tap(BTN_TOP, hold_ms=25, after_ms=45)
        assert 0 < len(scans) < 26 and d.tiles() == ['CANCEL'], (len(scans), d.tiles())
        at_load = len(scans)
        assert not mem(busy, 1)[0]
        v.mu.mem_write(busy, bytes([1]))
        s.run_ms(215)
        assert len(scans) == at_load
        v.mu.mem_write(busy, bytes(1))
        s.run_ms(150)
        assert d.tiles() == ['SLICES', 'CUT']
        s.tap(BTN_TOP, after_ms=950)
        assert d.tiles() == ['APPLY', 'CANCEL']
        assert len(scans) == at_load + 26
        s.shot(str(work / 'beat-clock.png'))
        s.run_ms(2350)
        s.tap(BTN_BOT, after_ms=140)
        s.tap(BTN_PLAY, after_ms=145)
        print('grid', grid, 'scan calls', len(scans), 'lost blocks', v.audio_lost, flush=True)
        assert len(grid) >= 32 and [i for i, block in grid] == [i % 16 for i in range(len(grid))]
        periods = [b[1] - a[1] for a, b in zip(grid, grid[1:])]
        # On the default 120 BPM project, sixteenths take 43.066 blocks.
        # Play+ starts mid-block group. Check its first partial interval
        # separately, before the scan begins, then require 43/44 throughout.
        assert 40 <= periods[0] <= 44 and grid[2][1] < scans[0]
        assert set(periods[1:]) <= {43, 44}, periods
        assert v.audio_lost == 0
        untouched()
        # Positive control after playback. Make the next block due with an
        # undelivered IRQ already pending, and require exactly one loss.
        v.raise_irq(v.profile.get('audio_irq', 0))
        v._audio_acc = 1.0
        audio_tick(v)
        assert v.audio_lost == 1
        print('PASS one deliberately lost block detected after Stop')
        return True

    s.tap(BTN_TOP, after_ms=125)
    s.tap(BTN_TOP, after_ms=90)
    assert d.tiles() == ['CANCEL']
    untouched()
    s.run_ms(720)
    show('beat')
    assert d.tiles() == ['APPLY', 'CANCEL'] and lit() == list(range(8))
    untouched()
    s.turn(-7, after_ms=180)
    assert d.tiles() == ['CANCEL'] and not lit()
    s.turn(7, after_ms=180)
    assert d.tiles() == ['APPLY', 'CANCEL'] and lit() == list(range(8))
    s.tap(BTN_BOT, after_ms=145)
    assert d.tiles() == ['SLICES', 'CUT']
    untouched()
    s.tap(BTN_TOP, after_ms=800)
    assert d.tiles() == ['APPLY', 'CANCEL']
    s.pad(0, 7, hold_ms=35, after_ms=45)
    rd = v.call_fn(sym('cfw_mod_reader'), 0)
    assert rd
    start, end = v.r32(rd + b.RD_START), v.r32(rd + b.RD_END)
    print('Pad 8', start, end, mem(rd + b.RD_ACTIVE, 1)[0], flush=True)
    assert mem(rd + b.RD_ACTIVE, 1)[0] and 0 <= HITS[-1] - start < 60 and end == FRAMES
    assert v.r32(rd + b.RD_DATA) == v.r32(v.r32(entry + b.ENT_CH_BEGIN))
    untouched()
    s.tap(BTN_TOP, after_ms=160)
    assert d.tiles() == ['SLICES', 'CUT']
    hits = slices()
    assert len(hits) == 7 and all(0 <= y - x * FRAMES // MAX < 60 for x, y in zip(hits, HITS[1:]))
    edited = settings()
    assert row() == before[0] and edited[:O_CUT] == before[1][:O_CUT]
    assert edited[O_CUT + 128:] == before[1][O_CUT + 128:]
    shift(True)
    s.tap(BTN_BACK, after_ms=190)
    shift(False)
    untouched()
    print('PASS double tap, sensitivity, Cancel, pad 8 before Play, Apply, Undo, allocation', size, flush=True)
    return True


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) < 2 or sys.argv[2:] not in ([], ['--clock']):
        raise SystemExit('Run without -O: vdev_j35_beat.py IMAGE.ppf [--clock]')
    main(run)
