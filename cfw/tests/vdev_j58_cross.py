#!/usr/bin/env python3
"""Real transport with Cycles, Auto Fill and Vary. One fresh boot per case."""
from collections import Counter
import sys
import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5, UC_ARM_REG_SP
from trace_fill_order import hook_triggers
from vdev_cycles_grid import CYCLES, STYLES, TURNS, VISIT
from vdev_jam import link_symbol, main
from vdev_j57_order import AUTO_LEN, AUTO_REF
from vdev_length import jack_track, JACK
from vdev_midifx import BTN_BOT, BTN_PLAY, BTN_SHIFT


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    rnd = d.ctrl + 0x160
    pairs = v.r32(d.sel + b.SEL_PAIRS)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    buf = v.r32(jam)
    manual = '--manual' in sys.argv or '--reverse' in sys.argv
    offset = '--offset' in sys.argv
    length = 16 if offset or '--long' in sys.argv else 4
    ref = 9  # MIDI 1
    v.w32(jam + AUTO_REF, ref)
    v.w32(jam + CYCLES, 9)
    for i, style in enumerate([0, 3, 4, 8]):
        v.w32(jam + STYLES + 4*i, style)
    sizes = [length] * 16
    if offset:
        sizes[9] = 15
    for t, n in enumerate(sizes):
        track = v.call_fn(d.vfn(buf, 0), buf, t)
        v.call_fn(d.vfn(track, 0x28), track, n)
        assert v.call_fn(d.vfn(track, b.TRACK_VT_LEN), track) == n
    steps = [d.step(8, i) for i in range(length)]
    for i, step in enumerate(steps):
        v.call_fn(d.vfn(step, 8), step, 1)
        for k, x in [(0, 80), (1, 24), (6, 48+i), (9, 0), (10, 0)]:
            v.call_fn(d.vfn(step, 16), step, k, x)
    if offset:
        # Repeat belongs to MIDI 2. Keep its notes distinct from Vary.
        extra = d.step(9, 0)
        v.call_fn(d.vfn(extra, 8), extra, 1)
        for k, x in [(0, 80), (1, 24), (6, 77), (9, 0), (10, 0), (16, 1), (17, 1)]:
            v.call_fn(d.vfn(extra, 16), extra, k, x)
    original = tuple(d.param(8, i, 6) for i in range(length))
    assert original == tuple(range(48, 48 + length))
    s.pad(0, 19, hold_ms=50, after_ms=160)
    assert v.r32(pairs + 0x800) == 64
    s.touch(9, after_ms=150)
    s.tap(BTN_BOT, after_ms=100)
    s.knob(9, 40, after_ms=230)
    s.tap(0, after_ms=120)
    s.knob(9, 100, after_ms=230)
    v.w32((v.mu.reg_read(UC_ARM_REG_SP)-0x80) & ~7, 0)
    heard = tuple(v.call_fn(v.r32(v.r32(rnd)), rnd, st, 6, pitch)
                  for st, pitch in zip(steps, original))
    print('original', original, 'audition', heard)
    assert heard != original and set(heard) <= set(original)
    assert v.mu.mem_read(jam + AUTO_LEN, 1)[0] == 255
    seen, grid, pending, notes = [], [], [], []
    counts = Counter()

    def visit(cpu):
        tr, index, st = (cpu.mu.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5))
        t, rest = divmod(tr - buf - 0x10, b.BUF_TRACK_STRIDE)
        assert not rest and 0 <= t < 16
        assert st == buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE + index*b.BUF_STEP_SIZE
        seen.append((cpu.audio_blocks, t, index))

    def trigger(cpu, site, _caller):
        assert not pending
        if site == 'grid':
            st = cpu.mu.reg_read(UC_ARM_REG_R0)
            t, off = divmod(st - buf - b.BUF_STEP0, b.BUF_TRACK_STRIDE)
            index, rem = divmod(off, b.BUF_STEP_SIZE)
            assert not rem and (cpu.audio_blocks, t, index) == seen[-1]
            grid.append(seen[-1])
            pending.append(t)
        else:
            assert offset and site == 'repeat', site
            counts['repeat'] += 1
            pending.append(None)

    def verify(cpu):
        t = pending.pop()
        if t is None:
            return
        rank = counts[t]
        counts[t] += 1
        assert grid[-1][2] == rank % sizes[t]
        assert cpu.mu.mem_read(jam + AUTO_LEN, 1)[0] == length
        auto = (cpu.r32(jam + 1464) >> (16+t)) & 1
        assert auto == (rank // length % 4 == 3), (t, rank, auto)
        if t >= 8:
            turn = cpu.mu.mem_read(jam + TURNS + t - 8, 1)[0]
            assert turn == rank // sizes[t] % 4 + 1, (t, rank, turn)
            counts['different'] += auto != (turn == 4)

    def listen(cpu):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5) and m[6] != 77:
            notes.append((m[6], m[7] if m[0] == 4 else 0))

    v.hook_addr(VISIT[v.profile['name']], visit)
    hook_triggers(v, ppf, trigger, require_split=True)
    v.hook_addr(link_symbol(ppf, 'cfw_pulse_source') & ~1, verify)
    v.hook_addr(JACK, listen)
    hle.enable_audio(v)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=length*125+60)
    if manual:
        seed = v.r32(rnd + 16)
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(65)
        v.inputs.touch(4, 0)
        s.run_ms(105)
        assert v.mu.mem_read(jam + 1464, 1)[0]
        if '--reverse' in sys.argv:
            v.inputs.touch(4, 1)
            s.run_ms(65)
            v.inputs.button(BTN_SHIFT, 1)
        else:
            v.inputs.button(BTN_SHIFT, 1)
            s.run_ms(65)
            v.inputs.touch(4, 1)
        s.run_ms(90)
        print('after manual Fill', d.texts()[-10:], v.r32(pairs + 0x800),
              v.r32(rnd + 48), seed, v.r32(rnd + 16))
        s.shot(str(work / 'after-manual.png'))
        assert not v.mu.mem_read(jam + 1464, 1)[0]
        assert v.r32(rnd + 16) == seed and v.r32(rnd + 48) == 0x3f800000
        assert v.r32(pairs + 0x800) == 64
    else:
        if '--fourth' in sys.argv:
            s.run_ms(2 * length * 125)
        print('before Save', counts[8], 'turn', v.mu.mem_read(jam + TURNS, 1)[0])
        assert v.mu.mem_read(jam + TURNS, 1)[0] == (4 if '--fourth' in sys.argv else 2)
        s.tap(4, hold_ms=45, after_ms=200)
        assert not v.r32(rnd + 48)
    s.run_ms(length * (125 if '--fourth' in sys.argv else 375) + 60)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=450)
    assert not v.stopped and seen == grid and not pending
    print('visits', len(seen), counts, 'Jack', notes[:14])
    assert min(counts[i] for i in range(16)) >= 4 * length
    assert bool(counts['different']) == bool(counts['repeat']) == offset
    active = Counter()
    attacks = []
    for pitch, velocity in notes:
        active[pitch] += 1 if velocity else -1
        assert active[pitch] >= 0
        if velocity:
            attacks.append((pitch, velocity))
    expected = [(heard[i % length], (80, 56, 104, 56)[i // length % 4])
                for i in range(counts[8])]
    assert attacks == expected, (attacks, expected)
    assert not any(active.values()), active
    assert tuple(d.param(8, i, 6) for i in range(length)) == (original if manual else heard)
    for i in range(length):
        assert d.param(8, i, 0) == 80 and d.param(8, i, 1) == 24
    print('PASS visits, independent phases, Jack pitches, accents, releases and stored notes')
    return True


if __name__ == '__main__':
    main(run)
