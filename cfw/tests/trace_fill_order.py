#!/usr/bin/env python3
"""J57 probe. Trace the stock scheduler and Jam hooks in audio block order.

Use a separate virtual boot clone per profile. No automatic Fill implementation
required. Each pass plays through the real transport. Track length and notes
are fixtures. Add --long to play into the fifth pass, --edge for one-step
rows, repeats and mute, or --pulse for direct foreground validation calls.
"""
from collections import Counter, defaultdict
import json
import sys
from unicorn import UC_HOOK_CODE

import boards
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_LR
from vdev_jam import main, link_symbol, device, midi
from vdev_midifx import BTN_PLAY, PLAY, BTN_SHIFT
import hle


# The physical caller is an independent oracle for J57's three entry points.
# Rows follow the call order in target.json: Repeat, direct play, grid.
SITES = {
    'playplus-1.3.0': (0x6010c39a, 0x6010c45e, 0x6010c562),
    'play-1.6.0-rt': (0x6006fa12, 0x6006fad6, 0x6006fbda),
    'play-1.6.0-k66': (0x49d64, 0x49eae, 0x49fbe),
}


def hook_triggers(vp, ppf, callback, require_split=False):
    """Call callback(cpu, site, caller) on the split J57 or single older entry."""
    names = ('repeat', 'step', 'grid')
    roles = dict(zip(SITES[vp.profile['name']], names))
    entries = {}
    for name in names:
        try:
            entries[name] = link_symbol(ppf, 'cfw_trigger_' + name) & ~1
        except KeyError:
            if name == 'step' or require_split:
                raise
    assert len(entries) in (1, 3) and len(set(entries.values())) == len(entries), entries

    def observe(cpu, entry):
        caller = (cpu.mu.reg_read(UC_ARM_REG_LR) & ~1) - 4
        site = roles[caller]
        assert len(entries) == 1 or site == entry, (hex(caller), site, entry)
        callback(cpu, site, caller)

    for name, address in entries.items():
        vp.hook_addr(address, lambda cpu, entry=name: observe(cpu, entry))


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)

    def sym(name):
        return link_symbol(ppf, 'cfw_' + name)

    jam = v.call_fn(sym('jam_state'))
    buf = v.r32(jam)
    assert buf == v.r32(d.sel + b.SEL_PVIEW)
    stride = b.BUF_TRACK_STRIDE
    tracks = [v.call_fn(d.vfn(buf, 0), buf, t) for t in range(16)]
    lengths = [x + (0xc0 if PLAY else 0xcc) for x in tracks]
    heads = [buf + b.BUF_PLAYHEAD + t * stride for t in range(16)]

    def size(t, n):
        v.w32(lengths[t], n)
        assert v.call_fn(d.vfn(tracks[t], b.TRACK_VT_LEN), tracks[t]) == n

    def note(t, pos, shift=0):
        st = d.step(t, pos)
        v.call_fn(d.vfn(st, 8), st, 1)
        for key, value in [(0, 94), (1, 24), (6, 48 + t), (9, 0), (20, shift)]:
            v.call_fn(d.vfn(st, 0x10), st, key, value)
        assert d.is_on(t, pos) and d.param(t, pos, 20) == shift

    def locate(st):
        t, off = divmod(st - buf - b.BUF_STEP0, stride)
        return t + 1, off // b.BUF_STEP_SIZE + 1

    def positions():
        return [v.r32(i) for i in heads]

    trace, hits, active = [], [], []
    phase = 'ready'
    serial = 0

    def mark(kind, *args):
        trace.append((phase, getattr(v, 'audio_blocks', 0), kind, *args))

    # B1C counts a physical visit before Live Rec can suppress its attack.
    # Older images called cycle_step inside trigger, with a step pointer.
    try:
        sym('cycle_visit')
        split_visit = True
    except KeyError:
        split_visit = False
    visits = []

    def trigger(cpu, site, caller):
        st = cpu.mu.reg_read(UC_ARM_REG_R0)
        ctx = cpu.mu.reg_read(UC_ARM_REG_R1)
        t, i = locate(st)
        assert ctx == buf + b.BUF_CTX + (t - 1) * stride, (t, i, hex(st), hex(ctx))
        on = bool(cpu.mu.mem_read(st + b.STEP_MASK + 3, 1)[0] & 128)
        pc = hex(caller)
        row = [phase, v.audio_blocks, t, i, on, pc, positions(), [], serial]
        if split_visit and site == 'grid':
            assert visits.pop() == (v.audio_blocks, t, i)
            row[7].append('cycle_step')
        hits.append(row)
        active[:] = [row]
        event = cpu.mu.reg_read(UC_ARM_REG_R2)
        mark('step', t, i, on, pc, row[6], bytes(cpu.mu.mem_read(event, 16)).hex())

    def hook(cpu, kind):
        if split_visit and kind == 'cycle_step':
            track = cpu.mu.reg_read(UC_ARM_REG_R0)
            if track:
                t, rem = divmod(track - buf - 0x10, stride)
                index = cpu.mu.reg_read(UC_ARM_REG_R1)
                assert not visits and not rem and 0 <= t < 16 and index < 64
                visits.append((cpu.audio_blocks, t + 1, index + 1))
                mark(kind, t + 1, index + 1)
                return
            assert active
            active[0][7].append(kind)
            mark(kind, *active[0][2:4])
            return
        if active:
            active[0][7].append(kind)
            mark(kind, *locate(cpu.mu.reg_read(UC_ARM_REG_R0)))

    def audio(cpu):
        nonlocal serial
        serial += 1
        active.clear()
        mark('audio', positions(), cpu.mu.mem_read(jam + 467, 1)[0])

    def listen(cpu):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5):
            mark('jack', m[0], m[6], m[7])

    hook_triggers(v, ppf, trigger)
    for name in ['cycle_step', 'pulse_source', 'jam_trigger']:
        v.hook_addr(sym(name) & ~1, lambda cpu, k=name: hook(cpu, k))
    v.hook_addr(b.code('fw_trigger_step'), lambda cpu: hook(cpu, 'stock'))
    v.hook_addr(sym('jam_audio') & ~1, audio)
    v.hook_addr(sym('jam_main') & ~1, lambda cpu: mark('main'))
    v.hook_addr(sym('jam_stop') & ~1, lambda cpu: mark('stop', hex(cpu.mu.reg_read(UC_ARM_REG_LR))))
    v.hook_addr(b.code('fw_midi_jack'), listen)
    hle.enable_audio(v)
    s.run_ms(40)

    def play(label, ms, stop_ms=40):
        nonlocal phase
        phase = label
        first = len(hits)
        mark('Play')
        s.tap(BTN_PLAY, hold_ms=32, after_ms=ms - 32)
        mark('Stop')
        s.tap(BTN_PLAY, hold_ms=stop_ms, after_ms=stop_ms)
        current = hits[first:]
        print(label, 'rows', Counter(h[2] for h in current),
              'routes', Counter((h[5], tuple(h[7])) for h in current), flush=True)
        for block in sorted(set(h[1] for h in current)):
            group = [h for h in current if h[1] == block]
            a = group[0]
            print(block, ' '.join(f'{h[2]}.{h[3]}' + ('+' if h[4] else '') for h in group),
                  'heads 1/9/16', [(h[6][0], h[6][8], h[6][15]) for h in (a, group[-1])])
        print('stops', Counter(r[1:] for r in trace if r[0] == phase and r[2] == 'stop'), flush=True)
        with (work / 'order.json').open('w') as f:
            json.dump(dict(trace=trace, hits=hits), f)
        assert current and not v.stopped
        assert not visits
        check_hooks(current)

    if '--edge' in sys.argv:
        # Keep a one-step row and two-step rows, then mute just the
        # extreme references. Probe stock Repeat at the first step of 9.
        for t in range(16):
            size(t, 1 if t in (0, 15) else 2)
        for t in range(8, 16):
            note(t, 0)
            st = d.step(t, 0)
            v.call_fn(d.vfn(st, 0x10), st, 16, t - 7)
            v.call_fn(d.vfn(st, 0x10), st, 17, 1)
        play('repeat', 720)
        s.pad(0, 16, hold_ms=32, after_ms=65)
        midi(d)
        s.pad(7, 16, hold_ms=32, after_ms=65)
        mask = v.r32(v.r32(d.ctrl + b.CTRL_STEP_MODE) + b.MODE_MUTE)
        print('mute mask', hex(mask), flush=True)
        assert mask & 0x8001 == 0x8001
        play('muted', 520)
        check_trace(trace)
        return True

    # Silent first step in both reference rows. Row 1 wraps a step before row 16.
    size(0, 15)
    note(8, 0)
    note(8, 15)
    note(15, 1)
    play('15-16', 8170 if '--long' in sys.argv else 2220)
    for t in range(16):
        size(t, 2)
    note(8, 0, -9)
    note(15, 0, 9)
    play('early9-late16', 790)
    note(8, 0, 9)
    note(15, 0, -9)
    play('late9-early16', 790, 1)
    play('restart', 180)
    check_trace(trace)
    return True


def check_hooks(current):
    for hit in current:
        assert hit[1] == hit[8]  # jam_audio has already run for this block
        assert hit[7] == ['cycle_step', 'pulse_source', 'jam_trigger', 'stock'], hit


def check_trace(trace):
    # Independent reference: consecutive physical steps within each row,
    # including silences. Derive a common ordinal at equal forward speed.
    # Do not use the stock turn at event+10: Micro Move can suppress it.
    grid = {hex(s[2]) for s in SITES.values()}
    repeated = {hex(s[0]) for s in SITES.values()}
    phases = list(dict.fromkeys(t[0] for t in trace if t[2] == 'step'))
    for phase in phases:
        events = [t for t in trace if t[0] == phase and t[2] == 'step']
        lengths = [2] * 16
        if phase == '15-16':
            lengths = [15] + [16] * 15
        elif phase in ('repeat', 'muted'):
            lengths[0] = lengths[15] = 1
        counts = Counter()
        grouped = defaultdict(list)
        repeats = 0
        missed = Counter()
        for _, block, _, row, idx, _, pc, heads, payload in events:
            event = bytes.fromhex(payload)
            turn = int.from_bytes(event[10:14], 'little')
            if pc in repeated:
                assert event[0] == 1 and counts[row]
                repeats += 1
            else:
                assert pc in grid and not event[0], (pc, payload)
                counts[row] += 1
                grouped[counts[row] - 1].append((block, row, idx, turn))
            rank = counts[row] - 1
            length = lengths[row - 1]
            assert idx == rank % length + 1, (phase, block, row, idx, rank)
            if turn != rank // length:
                missed[row] += 1
        assert len(counts) == 16 and max(counts.values()) - min(counts.values()) <= 1
        print(phase, len(events), 'hooks,', repeats, 'repeats, event+10 mismatches', dict(missed))
        if phase in ('early9-late16', 'late9-early16'):
            assert set(missed) == {9, 16}, missed
        if phase in ('repeat', 'muted'):
            assert repeats and not missed
        if phase == '15-16':
            assert not missed
            for ref in (1, 16):
                assert not any(e[5] for e in events if e[3] == ref and e[4] == 1)
                length = lengths[ref - 1]
                for rank in (length, 3 * length - 1, 3 * length, 4 * length - 1, 4 * length):
                    if rank not in grouped:
                        continue
                    group = grouped[rank]
                    assert [row for _, row, _, _ in group] == list(range(1, 17))
                    assert len({block for block, _, _, _ in group}) == 1
                    print('ref', ref, 'rank', rank, 'first/last', group[0], group[-1])
        # Counter design under evaluation only. Never write into the firmware.
        for ref in (1, 16):
            size = lengths[ref - 1]
            cursor = bytearray(16)
            for rank, group in grouped.items():
                reference = rank // size % 4 == 3
                for _, row, _, _ in reversed(group):
                    current = cursor[row - 1]
                    assert (current >= 3 * size) == reference
                    cursor[row - 1] = (current + 1) % (4 * size)
        if phase == 'restart':
            stop = next(i for i, t in enumerate(trace) if t[0] == 'late9-early16' and t[2] == 'Stop')
            start = next(i for i, t in enumerate(trace) if t[0] == phase and t[2] == 'step')
            assert any(t[2] == 'audio' and t[4] for t in trace[stop:start])
            assert all(idx == 1 for _, _, idx, _ in grouped[0])


def pulse_probe(ppf, work):
    """Measure direct calls. Compare the source before and after the next tick."""
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    p, manual = jam + 1492, jam + 1464
    src = link_symbol(ppf, 'cfw_pulse_source')
    validate = link_symbol(ppf, 'cfw_pulse_validate')
    v.w32(jam + 1488, 2)
    midi(d)
    s.pad(0, 19, hold_ms=32, after_ms=70)
    assert v.r32(d.sel + b.SEL_TRACKS) == 256
    buf = v.r32(jam)
    trk = v.call_fn(d.vfn(buf, 0), buf, 8)
    length = trk + (0xc0 if PLAY else 0xcc)
    st = d.step(8, 0)
    target = d.step(8, 4)

    def state():
        return v.mu.mem_read(p, 1)[0]

    def data():
        return bytes(v.mu.mem_read(st, 64 * b.BUF_STEP_SIZE))

    def arm():
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(40)
        v.inputs.touch(10, 0)
        s.run_ms(40)
        s.knob(10, 3, after_ms=50)
        v.inputs.touch(10, 1)
        s.run_ms(40)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(40)
        assert state() == 1

    def count(label):
        counter = [0, 0]

        def meter(mu, pc, n, arg):
            counter[0] += 1
            if pc == redraw:
                counter[1] += 1

        handle = v.mu.hook_add(UC_HOOK_CODE, meter)
        try:
            v.mu.ctl_flush_tb()
            v.call_fn(validate, jam, max_insns=1000000)
        finally:
            v.mu.hook_del(handle)
        print(label, 'instructions', counter[0], 'redraw', counter[1], 'state', state(), flush=True)
        assert counter[0] and not v.stopped
        return counter[1]

    redraw = link_symbol(ppf, 'cfw_colors_refresh_pads') & ~1
    assert count('idle') == 0
    v.call_fn(d.vfn(st, 8), st, 1)
    v.call_fn(d.vfn(st, 0x10), st, 6, 60)
    original = data()
    for change in ('lock', 'low', 'empty', 'length', 'destination'):
        arm()
        assert count('16 sparse') == 0 and state() == 1 and data() == original
        # Simulate the automatic bit between two foreground checks.
        v.mu.mem_write(manual, b'\1')
        assert v.call_fn(src, target) == st
        if change == 'lock':
            v.mu.mem_write(st + 41, bytes([original[41] | 16]))
        elif change == 'low':
            v.call_fn(d.vfn(st, 0x10), st, 6, 3)
        elif change == 'empty':
            v.call_fn(d.vfn(st, 8), st, 0)
        elif change == 'destination':
            v.mu.mem_write(target, original[:41] + bytes([original[41] | 16]))
            assert d.is_on(8, 4)
        else:
            v.w32(length, 15)
        before = data()
        pending = v.call_fn(src, target)
        print(change, 'mapped before foreground', pending == st)
        assert count(change) == 1 and state() == 0
        assert v.call_fn(src, target) == target and data() == before
        v.mu.mem_write(manual, b'\0')
        v.w32(length, 16)
        v.mu.mem_write(st, original)

    for n in (16, 64):
        v.w32(length, n)
        v.mu.mem_write(st, original[:42] * n)
        arm()
        before = data()
        assert count(f'{n} dense') == 0 and state() == 1 and data() == before
        v.mu.mem_write(p, b'\0')
    return True


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) < 2 or sys.argv[2:] not in ([], ['--long'], ['--edge'], ['--pulse']):
        raise SystemExit('Run without -O: trace_fill_order.py IMAGE.ppf [--long|--edge|--pulse]')
    main(pulse_probe if '--pulse' in sys.argv else run)
