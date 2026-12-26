#!/usr/bin/env python3
"""J14/J52. Count visits to the first physical step on the virtual Play.

Use separate boot clones for the default Repeat case, --offset (15/16),
--direct (one-step Live Rec), --held, --four and --late (two-step Live Rec,
before or after a first step), --modes (nonlinear play orders), and
--styles (Jack chords for all nine original styles).
"""
from collections import Counter
import json
import sys
import boards
from trace_fill_order import hook_triggers
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5
from vdev_jam import main, link_symbol, device, midi
from vdev_midifx import BTN_BACK, BTN_PLAY
from vdev_length import jack_track, JACK
import hle

CYCLES, STYLES, TURNS, LAST_TARGET = 1428, 1432, 1448, 1456
VIEW = 11
# Stock resolves the physical step into r5 *before* suppressing an attack
# under a held Live Rec key. That register is independent of the hook ABI.
VISIT = {'playplus-1.3.0': 0x6010c53a, 'play-1.6.0-rt': 0x6006fbb2,
         'play-1.6.0-k66': 0x49f96}
# Play Mode settings from First Steps to Pixelizer. In particular,
# Mashup revisits step 1 and Repeater starts away from step 1.
MODES = (2, 10, 13, 14, 18, 24, 28, 34)


def run(ppf, work):
    four = '--four' in sys.argv
    held = four or '--held' in sys.argv
    late = '--late' in sys.argv
    direct = held or late or '--direct' in sys.argv
    offset = '--offset' in sys.argv
    modes = '--modes' in sys.argv
    d = device(ppf, work)
    if direct:
        midi(d)
    if modes:
        for _ in range(3):
            d.s.turn(100, after_ms=60)
    v, s = d.vp, d.s
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    buf = v.r32(jam)
    assert buf == v.r32(d.sel + b.SEL_PVIEW)
    v.w32(jam + CYCLES, 9)
    for i, style in enumerate([3, 4, 0, 3]):
        v.w32(jam + STYLES + 4*i, style)
    rows = [v.call_fn(d.vfn(buf, 0), buf, t) for t in range(8, 16)]
    sizes = [15, 16] * 4 if offset else [2] * 8
    if modes:
        sizes = [8] * 8
    elif direct:
        sizes = [2 if held or late else 1] * 8
    for i, tr in enumerate(rows):
        v.call_fn(d.vfn(tr, 0x28), tr, sizes[i])
        assert v.call_fn(d.vfn(tr, b.TRACK_VT_LEN), tr) == sizes[i]
        if modes:
            v.call_fn(d.vfn(tr, 0x24), tr, MODES[i])
            assert v.call_fn(d.vfn(tr, 0x20), tr) == MODES[i]
        if direct or modes:
            continue
        silent = offset and i % 2 == 1
        first = d.step(8 + i, int(silent))
        v.call_fn(d.vfn(first, 8), first, 1)
        for k, x in [(0, 80), (1, 24), (6, 60 + i), (9, 0), (16, i + 1), (17, 1)]:
            v.call_fn(d.vfn(first, 16), first, k, x)
        assert bool(d.is_on(8 + i, 0)) != silent

    def turns():
        return bytes(v.mu.mem_read(jam + TURNS, 8))

    pending, log = [], []
    phase = 'play'
    sm = v.r32(d.ctrl + b.CTRL_STEP_MODE)

    visits, returns = [], []

    def visit(cpu):
        tr = cpu.mu.reg_read(UC_ARM_REG_R0)
        index = cpu.mu.reg_read(UC_ARM_REG_R1)
        st = cpu.mu.reg_read(UC_ARM_REG_R5)
        t, rest = divmod(tr - buf - 0x10, b.BUF_TRACK_STRIDE)
        pos, rem = divmod(st - buf - b.BUF_STEP0 - t * b.BUF_TRACK_STRIDE, b.BUF_STEP_SIZE)
        assert not rest and 0 <= t < 16 and not rem and 0 <= pos < 64 and index == pos
        visits.append((cpu.audio_blocks, t - 8, pos, turns(), cpu.mu.mem_read(jam + LAST_TARGET, 1)[0]))

    def returned(cpu):
        assert len(visits) == len(returns) + 1
        block, row, pos, before, previous = visits[-1]
        expected = bytearray(before if previous == 9 else bytes(8))
        if row >= 0 and pos == 0:
            expected[row] = expected[row] % 4 + 1
        returns.append((block, row, pos, turns(), bytes(expected)))

    address = VISIT[v.profile['name']]
    v.hook_addr(address, visit)
    v.hook_addr(address + 4, returned)

    def incoming(cpu, site, _caller):
        st = cpu.mu.reg_read(UC_ARM_REG_R0)
        ctx = cpu.mu.reg_read(UC_ARM_REG_R1)
        t, rest = divmod(ctx - buf - b.BUF_CTX, b.BUF_TRACK_STRIDE)
        pos, rem = divmod(st - ctx + b.BUF_CTX - b.BUF_STEP0, b.BUF_STEP_SIZE)
        assert not pending and not rest and 0 <= t < 16
        if site == 'step':
            assert direct and t >= 8
            assert bool(cpu.mu.mem_read(sm + b.MODE_LIVE_REC, 1)[0]) == (phase == 'record')
            if phase == 'record':
                # The actual first MIDI step, not the usual temporary key object.
                assert t == 8 and pos == rem == 0, (t, pos, rem)
        else:
            assert not rem and 0 <= pos < 64
        before, previous = turns(), cpu.mu.mem_read(jam + LAST_TARGET, 1)[0]
        if site == 'grid':
            assert visits[-1][:3] == (cpu.audio_blocks, t - 8, pos)
            before, previous = visits[-1][3:]
        pending.append((site, t - 8, pos if not rem and 0 <= pos < 64 else -1, before, previous))

    def after(cpu):
        site, row, pos, before, previous = pending.pop()
        expected = bytearray(before if previous == 9 else bytes(8))
        if site == 'grid' and 0 <= row < 8 and pos == 0:
            expected[row] = expected[row] % 4 + 1
        assert cpu.mu.mem_read(jam + LAST_TARGET, 1)[0] == 9
        log.append((phase, cpu.audio_blocks, site, row, pos, before, previous, turns(), bytes(expected)))

    hook_triggers(v, ppf, incoming, require_split=True)
    v.hook_addr(link_symbol(ppf, 'cfw_pulse_source') & ~1, after)
    hle.enable_audio(v)
    if direct:
        s.pad(0, 19, hold_ms=40, after_ms=70)
        assert v.r32(d.sel + b.SEL_TRACKS) == 1 << 8
        for _ in range(2):
            s.tap(VIEW, hold_ms=35, after_ms=80)
        for name in ('idle', 'active', 'record', 'stopped'):
            phase = name
            if name in ('active', 'stopped'):
                s.tap(BTN_PLAY, hold_ms=35, after_ms=90)
            if name == 'record':
                # Put the key just before or after a first-step boundary.
                s.tap(BTN_BACK, hold_ms=35, after_ms=240 if late else 210 if held else 85)
            hold = (885 if four else 385) if held and name == 'record' else 42
            s.pad(7, 4, hold_ms=hold, after_ms=80)
            if name == 'record':
                s.tap(BTN_BACK, hold_ms=35, after_ms=425 if held or late else 85)
            print(name, [(r[3], r[4], r[5].hex(), r[7].hex()) for r in log if r[0] == name and r[2] == 'step'])
    else:
        wait = 4520 if offset else 740 if modes else 805
        s.tap(BTN_PLAY, hold_ms=35, after_ms=wait)
        s.tap(BTN_PLAY, hold_ms=55, after_ms=150)
    with (work / 'cycles-grid.json').open('w') as f:
        json.dump(log, f, default=bytes.hex)
    with (work / 'cycles-visits.json').open('w') as f:
        json.dump(visits, f, default=bytes.hex)
    with (work / 'cycles-returns.json').open('w') as f:
        json.dump(returns, f, default=bytes.hex)
    assert visits and len(visits) == len(returns)
    if not direct:
        assert [r[:3] for r in visits] == [(r[1], r[3], r[4]) for r in log if r[2] == 'grid']
    calls = Counter(r[2] for r in log if 0 <= r[3] < 8)
    advances = Counter(r[2] for r in log if r[5] != r[7] and 0 <= r[3] < 8)
    wrong = [r for r in log if r[7] != r[8]]
    print('MIDI calls', calls, 'changes', advances, 'mismatches', len(wrong), wrong[:1])
    assert not v.stopped and not pending and not wrong
    if direct:
        keys = [r for r in log if r[2] == 'step']
        assert [r[0] for r in keys] == ['idle', 'active', 'record', 'stopped'], keys
        idle, active, recorded, stopped = keys
        assert not any(idle[7])
        assert active[5] == active[7] and any(active[7])
        assert recorded[5] == recorded[7] and recorded[7][0] and d.is_on(8, 0)
        # Live Rec can suppress one or more attacks without stopping the
        # physical playhead. Count all first-step visits, including omissions.
        first = [[block for block, r, pos, *_ in visits if r == i and pos == 0] for i in range(8)]
        played = [r[1] for r in log if r[2:5] == ('grid', 0, 0)]
        missing = sorted(set(first[0]) - set(played))
        print('MIDI 1 first-step visits', first[0], 'suppressed attacks', missing, 'turns', list(stopped[5]))
        assert len({len(vs) for vs in first}) == 1 and len(first[0]) >= 5
        assert len(missing) == (0 if late else 4 if four else 2 if held else 1)
        if late:
            assert first[0][2] < recorded[1] < first[0][3]
        else:
            assert recorded[1] < missing[0]
        # Equal turns alone would hide four missed visits. Inspect each
        # physical return independently, even without a subsequent trigger.
        for block, row, pos, actual, expected in returns:
            if row == 0 and pos == 0 and block in missing:
                assert actual == expected, (block, actual, expected)
        assert stopped[5] == bytes((len(vs) - 1) % 4 + 1 for vs in first), stopped
        # Stop leaves a pending reset even when the next call is off-grid.
        assert any(stopped[5]) and not stopped[6] and not any(stopped[7]), stopped
    elif modes:
        for row, mode in enumerate(MODES):
            grid = [r for r in log if r[2] == 'grid' and r[3] == row]
            seq = [r[4] for r in grid]
            assert len(seq) >= 16 and seq.count(0) >= 2, (mode, seq)
            if mode == 14:
                assert seq[:2] == [0, 0] and seq[:8].count(0) > 2
            if mode == 18:
                assert seq[0] != 0 and not grid[0][7][row]
            count = 0
            for event in grid:
                count += event[4] == 0
                expected = (count - 1) % 4 + 1 if count else 0
                assert event[7][row] == expected, (mode, event)
            print('mode', mode, 'steps', [x + 1 for x in seq[:8]], 'first-step visits', count)
    else:
        repeats = [r for r in log if r[2] == 'repeat' and r[3] >= 0 and r[4] == 0]
        assert repeats and all(r[5][r[3]] and r[5] == r[7] for r in repeats)
        for row, n in enumerate(sizes):
            grid = [r for r in log if r[2] == 'grid' and r[3] == row]
            assert len(grid) >= (2*n if offset else 7)
            assert all(r[4] == i % n and r[7][row] == i // n % 4 + 1 for i, r in enumerate(grid))
    bad = [r for r in returns if r[3] != r[4]]
    print('Physical visits', len(visits), 'wrong phase at return', len(bad))
    assert not bad, bad[:2]
    print('PASS only the first physical step advances each MIDI row')
    return True


def chord_styles(ppf, work):
    """Check all voices of a real Jack chord following a silent first step."""
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    buf = v.r32(jam)
    tr = v.call_fn(d.vfn(buf, 0), buf, 8)
    v.call_fn(d.vfn(tr, 0x28), tr, 3)
    v.w32(jam + CYCLES, 9)
    first, chord = d.step(8, 0), d.step(8, 1)
    for k, x in [(0, 80), (1, 24), (6, 60), (10, 3)]:
        v.call_fn(d.vfn(first, 0x10), first, k, x)
    v.mu.mem_write(chord + 4, bytes(v.mu.mem_read(first + 4, b.BUF_STEP_SIZE - 4)))
    v.call_fn(d.vfn(first, 8), first, 0)
    assert not d.is_on(8, 0) and d.is_on(8, 1)
    original = bytes(v.mu.mem_read(first, 3 * b.BUF_STEP_SIZE))
    events, history, visits, grids = [], [], [], []

    def visit(cpu):
        visits.append((cpu.audio_blocks, cpu.mu.reg_read(UC_ARM_REG_R5)))

    def trigger(cpu, site, _caller):
        assert site == 'grid'
        grids.append((cpu.audio_blocks, cpu.mu.reg_read(UC_ARM_REG_R0)))

    v.hook_addr(VISIT[v.profile['name']], visit)
    hook_triggers(v, ppf, trigger, require_split=True)

    def listen(cpu):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5):
            events.append((cpu.audio_blocks, m[4], m[6], m[7] if m[0] == 4 else 0,
                           cpu.mu.mem_read(jam + TURNS, 1)[0]))

    # Style indices 0..8: Base, Short, Long, Soft, Loud and four combinations.
    params = [(80, 24), (80, 12), (80, 48), (56, 24), (104, 24),
              (56, 12), (104, 48), (104, 12), (56, 48)]
    v.hook_addr(JACK, listen)
    hle.enable_audio(v)
    for start in range(0, 9, 3):
        for i in range(4):
            v.w32(jam + STYLES + 4 * i, (start + i) % 9)
        events.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=1130)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=60)
        history.append(events.copy())
        with (work / 'cycles-chords.json').open('w') as f:
            json.dump(history, f)
        assert visits and grids == visits
        assert len(events) == 18, events
        for turn, (vel, gate) in enumerate(params[start:start + 3], 1):
            notes = [e for e in events if e[4] == turn]
            on, off = [e for e in notes if e[3]], [e for e in notes if not e[3]]
            assert sorted((e[1], e[2], e[3]) for e in on) == [(0, p, vel) for p in (60, 64, 67)], notes
            assert sorted((e[1], e[2]) for e in off) == [(0, p) for p in (60, 64, 67)], notes
            assert len({e[0] for e in on}) == len({e[0] for e in off}) == 1, notes
            duration = off[0][0] - on[0][0]
            # 240 ticks per quarter, 120 BPM. Releases are quantized to audio blocks.
            assert abs(duration - gate * 44100 / (2 * 240 * 128)) <= 2, notes
            print('style', start + turn - 1, 'turn', turn, 'chord velocity', vel, 'gate blocks', duration)
        assert bytes(v.mu.mem_read(first, 3 * b.BUF_STEP_SIZE)) == original
    assert not v.stopped
    print('PASS nine styles, silent first step, 27 Jack attacks and matching releases')
    return True


if __name__ == '__main__':
    options = ('--offset', '--direct', '--held', '--four', '--late', '--modes', '--styles')
    if not __debug__ or not (len(sys.argv) == 2 or len(sys.argv) == 3 and sys.argv[2] in options):
        raise SystemExit('Run without -O: vdev_cycles_grid.py IMAGE.ppf [' + '|'.join(options) + ']')
    main(chord_styles if '--styles' in sys.argv else run)
