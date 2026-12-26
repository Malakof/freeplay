#!/usr/bin/env python3
"""J58. Measure actual Jack gates and the order of note ends under Vary.

One fresh snapshot per case. Grid notes, routes and the Cycles menu values
are fixtures. Add P-Lock, select Vary and start and stop using the panel.
Use --base, --cycles, --vary, --locked (default) or --unison. The first
four cases cover Base alone, styles, styles with Vary at 100%, then the
same with a locked Rnd Note. --unison compares a Vary collision with
programmed and distinct pairs on two other channels.

Use VPLAY_DIR, VPLAY_PROFILE and a matching release build with link map.
Capture only the virtual driver events. No MIDI file or physical output.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP
from trace_fill_order import SITES, hook_triggers
from vdev_cycles_grid import CYCLES, STYLES, TURNS
from vdev_j57_order import AUTO_REF
from vdev_jam import main, device, midi, link_symbol
from vdev_slice import BTN_MENU


# 120 BPM. One 16th is 60 ticks, one audio block is 128 frames.
BLOCKS_PER_TICK = 44100 / (2 * 240 * 128)


def check(record):
    mode, preview = record['mode'], record['preview']
    unison, locked = mode == '--unison', mode == '--locked'
    if unison:
        assert preview[2:] == [49, 49], ('no consecutive unison in this draw', preview)
    stop, messages = record['stop'], record['jack']
    onsets = []
    active = {}
    seen = Counter()
    assert not any(e[2:4] == [6, 123] and e[0] < stop for e in messages)
    # Check all events, including releases just before a same-block attack.
    for block, ch, kind, pitch, velocity in messages:
        if kind == 6:
            if pitch == 74:
                assert block < stop
                seen['cc'] += 1
            continue
        key = ch, pitch
        assert block < stop, ('release relied on Stop', key, block, stop)
        if kind == 4 and velocity:
            assert key not in active, ('overlap', active, block, key)
            active[key] = [block, ch, pitch, velocity]
            onsets.append(active[key])
        else:
            assert key in active, ('orphan release', block, key)
            attack = active.pop(key)
            assert block > attack[0], ('zero duration', attack)
            attack.append(block)
    assert not active and seen['cc'] == (4 if locked else 0), (active, seen)
    # Derive turns from the expected physical grid, independently per row.
    expected = []
    assert len(record['calls']) == (24 if unison else 58)
    assert record['styles'] == ([2]*4 if unison else [0]*4 if mode == '--base' else [0, 1, 6, 8])
    levels = {0: (80, 1), 1: (80, .5), 2: (80, 2), 6: (104, 2), 8: (56, 2)}
    for ch, length in enumerate(record['lengths']):
        plan = ([preview, [None, None, 50, 51], [None, None, 49, 49]] if unison else
                [preview, [77, None, 78]])[ch]
        rows = [r for r in record['calls'] if r[1] == ch]
        seq = []
        for rank in range(8 if unison else 20):
            col, turn = rank % length, rank // length + 1
            seq.append(('grid', col, turn))
            if not col and not unison:
                seq.extend([('repeat', col, turn)] * 2)
        assert len(rows) == len(seq), (ch, rows)
        for (block, _, col, site, sent, phase), required in zip(rows, seq):
            kind, step, turn = required
            assert (site, col, phase) == (kind, step, (turn-1) % 4 + 1)
            if site == 'grid':
                grid, repeat = block, 0
            else:
                repeat += 1
                assert abs(block - grid - 20 * repeat * BLOCKS_PER_TICK) <= 2, (ch, grid, block)
            note = plan[col] if col < len(plan) else None
            if note is None:
                assert sent == ([[0, 6, 74, 14]] if locked and ch == 0 and col == 4 else []), (block, sent)
                continue
            velocity, factor = levels[record['styles'][phase-1]]
            assert sent == [[ch, 4, note, velocity]], (block, ch, col, site, sent)
            gate = ((100 if col >= 2 else 24) if unison else (8 if col == 0 else 24)) * factor
            if unison and col == 2 and ch in (0, 2):
                gate = 60
            expected.append([block, ch, note, velocity, gate])
    assert len(expected) == len(onsets), (len(expected), len(onsets))
    for want, got in zip(sorted(expected), sorted(onsets)):
        assert want[:4] == got[:4]
        duration = got[4] - got[0]
        assert abs(duration - want[4] * BLOCKS_PER_TICK) <= 2, (want, got)
        # Repeated Short and Base gates differ by only 2.87 blocks.
        # Keep their allowed ranges disjoint even with block quantization.
        if want[4] == 4:
            assert duration <= 3, (want, got)
        if want[4] == 8:
            assert duration >= 4, (want, got)
    if unison:
        for ch in (0, 2):
            pair = [e for e in onsets if e[1:3] == [ch, 49]]
            assert pair[-2][4] == pair[-1][0], pair
    print('PASS', mode, len(onsets), 'Jack pairs, CC 74 count', seen['cc'])


def run(ppf, work):
    mode = sys.argv[2] if len(sys.argv) > 2 else '--locked'
    assert mode in ('--base', '--cycles', '--vary', '--locked', '--unison')
    locked = mode == '--locked'
    varying = mode in ('--vary', '--locked', '--unison')
    unison = mode == '--unison'
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    buf = v.r32(jam)
    rnd = d.ctrl + 0x160
    assert buf == v.r32(d.sel + b.SEL_PVIEW)
    assert v.r32(jam + AUTO_REF) == 0
    hle.enable_audio(v)
    midi(d)
    s.knob(2, -40, after_ms=78)
    s.pad(0, 0, hold_ms=27, after_ms=61)
    s.tap(b.BTN_BACK, hold_ms=27, after_ms=48)
    if locked:
        v.inputs.pad(0, 4, 0)
        s.run_ms(40)
        s.knob(1, 6, after_ms=56)
        s.knob(11, 14, after_ms=48)
        s.touch(4, hold_ms=27, after_ms=64)
        s.tap(b.BTN_BOT, hold_ms=27, after_ms=48)
        s.knob(4, 1, after_ms=84)
        s.tap(BTN_MENU, hold_ms=27, after_ms=48)
        v.inputs.pad(0, 4, 1)
        s.run_ms(62)
        s.tap(b.BTN_BACK, hold_ms=27, after_ms=48)
        s.shot(str(work / 'lock.png'))
        mask = v.r32(d.step(8, 4) + b.STEP_MASK)
        data = [d.param(8, 4, k) for k in (6, 9, 18, 19, 2)]
        print('P-Lock', hex(mask), data)
        assert d.is_on(8, 4) and mask & b.MASK_CXTL and data == [66, 0, 0, 1, 14]
    # Long overlaps the next step only in the dedicated unison experiment.
    lengths = [8, 8, 8] if unison else [5, 4]
    styles = [2]*4 if unison else [0]*4 if mode == '--base' else [0, 1, 6, 8]
    v.w32(jam + CYCLES, 9)
    for i, style in enumerate(styles):
        v.w32(jam + STYLES + 4*i, style)
    for ch, length in enumerate(lengths):
        row = v.call_fn(d.vfn(buf, 0), buf, 8 + ch)
        v.call_fn(d.vfn(row, 0x28), row, length)
        assert v.call_fn(d.vfn(row, b.TRACK_VT_LEN), row) == length

    def note(ch, col, pitch, ticks, repeat=False):
        st = d.step(8 + ch, col)
        v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
        fields = [(0, 80), (1, ticks), (6, pitch), (9, ch), (10, 0), (18, 0), (19, 0)]
        if repeat:
            fields += [(16, 1), (17, 1)]
        for k, val in fields:
            v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, k, val)
            assert d.param(8 + ch, col, k) == val
        return st

    source = [48, 49, 50, 51]
    gates = [24, 24, 100, 100] if unison else [8, 24, 24, 24]
    steps = [note(0, i, p, gates[i], i == 0 and not unison) for i, p in enumerate(source)]
    if not unison:
        note(1, 0, 77, 8, True)
        note(1, 2, 78, 24)
    else:
        for i in (2, 3):
            note(1, i, source[i], 100)
            note(2, i, 49, 100)
    s.pad(0, 19, hold_ms=50, after_ms=160)
    assert v.r32(v.r32(d.sel + b.SEL_PAIRS) + 0x800) == 64
    preview = source
    if varying:
        s.touch(9, after_ms=150)
        s.tap(b.BTN_BOT, after_ms=100)
        s.knob(9, 40, after_ms=230)
        s.tap(0, after_ms=120)
        s.knob(9, 100, after_ms=230)
        assert v.r32(rnd + 48) == 0x3f800000
        v.w32((v.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        preview = [v.call_fn(v.r32(v.r32(rnd)), rnd, st, 6, pitch)
                   for st, pitch in zip(steps, source)]
        print('preview', v.r32(rnd + 16), source, preview)
        assert preview != source and set(preview) <= set(source)

    def snapshot():
        return [bytes(v.mu.mem_read(d.step(8 + ch, 0), 64*b.BUF_STEP_SIZE)) for ch in range(len(lengths))]

    before = snapshot()
    calls, events, pending = [], [], []

    def trigger(cpu, site, _caller):
        assert not pending and site in ('grid', 'repeat'), (pending, site)
        q = cpu.mu.reg_read(UC_ARM_REG_R0)
        t, rest = divmod(q - buf - b.BUF_STEP0, b.BUF_TRACK_STRIDE)
        col, rem = divmod(rest, b.BUF_STEP_SIZE)
        assert not rem and t < 16 and col < 64
        pending.append([cpu.audio_blocks, t-8, col, site, []])

    def returned(cpu):
        c = pending.pop()
        if 0 <= c[1] < len(lengths):
            c.append(cpu.mu.mem_read(jam + TURNS + c[1], 1)[0])
            calls.append(c)

    def jack(cpu):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5, 6):
            e = [cpu.audio_blocks, m[4], m[0], m[6], m[7]]
            events.append(e)
            if pending and (m[0] == 4 and m[7] or m[0] == 6 and m[6] == 74):
                pending[0][4].append(e[1:])

    hook_triggers(v, ppf, trigger, require_split=True)
    for pc in SITES[b.profile]:
        v.hook_addr(pc + 4, returned)
    v.hook_addr(b.code('fw_midi_jack'), jack)
    v.mu.ctl_flush_tb()
    s.run_ms(130)
    print('drained', len(calls), events)
    assert not calls and not pending and not events
    s.tap(b.BTN_PLAY, hold_ms=35, after_ms=300)
    s.shot(str(work / 'playing.png'))
    s.run_ms(620 if unison else 2110)
    stop = v.audio_blocks
    s.tap(b.BTN_PLAY, hold_ms=35, after_ms=220)
    print('Stop', stop, 'calls', len(calls), 'Jack', len(events), 'audio loss', getattr(v, 'audio_lost', 0))
    record = dict(mode=mode, profile=b.profile, image=hashlib.sha256(Path(ppf).read_bytes()).hexdigest(),
                  suite=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  source=source, preview=preview, styles=styles, lengths=lengths, stop=stop,
                  calls=calls, jack=events)
    (work / 'gates.json').write_text(json.dumps(record))
    assert not v.stopped and not pending and snapshot() == before
    assert v.r32(jam + AUTO_REF) == 0
    check(record)
    return True


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
