#!/usr/bin/env python3
"""J52. Follow Cycles visits and Jack packets on a pre-existing, private snapshot.

Run with VPLAY_PROFILE set, VPLAY_DIR pointing to a private matching snapshot
and sd.img, and the patched PPF as the only argument. Start and stop with Play.
Drive audio callbacks directly with brief foreground service on K66.
The second replay uses explicit notes with Cycles Off on the forward tracks.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
import shutil
import tempfile

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5
from vdev_cycles_grid import CYCLES, STYLES, TURNS, VISIT
from vdev_jam import link_symbol
from vdev_line_periods import LINE
from vdev_midifx import Device, BTN_PLAY
from vdev_scale import JACK, TSC, NAMES

LENGTHS = (15, 16, 15, 16, 15, 16, 16, 15)
CHANNELS = (0, 1, 2, 2, 3, 4, 5, 6)
MODES = {4: 14, 5: 18}
PITCHES = {60: (60, 62, 60, 64, 59), 59: (59, 60, 59, 62, 57)}


def notes(r, pos):
    if r in MODES:
        return 60, 90
    if r in (6, 7):
        return (60, 24) if pos == 1 else None
    if pos == 0:
        return 60, 120
    if pos == LENGTHS[r] - 1:
        return 59, 90


def run(ppf, work, control):
    profile = os.environ['VPLAY_PROFILE']
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    snap = work / f'{Path(ppf).name}.{sha[:10]}.boot.snap'
    assert snap.is_file() and (work / 'sd.img').is_file()
    d = Device(ppf, str(snap))
    s, v = d.s, d.vp
    b = boards.of(v)
    assert v.profile['name'] == profile
    print(profile, sha, 'explicit' if control else 'cycles', flush=True)
    s.run_ms(50)
    for _ in range(3):
        s.turn(100, after_ms=32)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    ms = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    buf = v.r32(jam)
    assert jam and ms and buf == v.r32(d.sel + b.SEL_PVIEW)
    assert v.r32(jam + LINE) == v.r32(jam + CYCLES) == 0
    major = next(i for i in range(39) if bytes(v.mu.mem_read(v.r32(NAMES + 4*i), 5)).lower() == b'major')
    v.mu.mem_write(ms + TSC + 8, bytes([major + 1]) * 8)
    v.mu.mem_write(ms + TSC + 16 + 8, bytes([1]) * 8)
    project = v.r32(v.profile['app'] + b.APP_PATMGR + b.PM_PROJECT)
    v.mu.mem_write(project + b.PROJ_SCALE_FILTER, bytes(1))
    v.w32(jam + CYCLES, 0 if control else 9)
    for i, style in enumerate([9, 0, 11, 10]):
        v.w32(jam + STYLES + 4*i, style)
    for r, n in enumerate(LENGTHS):
        tr = v.call_fn(d.vfn(buf, 0), buf, 8+r)
        size = n * 4 if control and r not in MODES else n
        v.call_fn(d.vfn(tr, 0x28), tr, size)
        assert v.call_fn(d.vfn(tr, b.TRACK_VT_LEN), tr) == size
        if r in MODES:
            v.call_fn(d.vfn(tr, 0x24), tr, MODES[r])
            assert v.call_fn(d.vfn(tr, 0x20), tr) == MODES[r]
        for i in range(size):
            hit = notes(r, i % n)
            if not hit or (control and r in MODES):
                assert not d.is_on(8+r, i)
                continue
            pitch, gate = hit
            if control:
                pitch = PITCHES[pitch][i // n + 1]
            st = d.step(8+r, i)
            v.call_fn(d.vfn(st, 8), st, 1)
            for k, x in [(0, 80), (1, gate), (6, pitch), (9, CHANNELS[r]), (10, 0)]:
                v.call_fn(d.vfn(st, 16), st, k, x)
            assert d.param(8+r, i, 6) == pitch and d.param(8+r, i, 1) == gate

    def grid():
        return b''.join(bytes(v.mu.mem_read(buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE,
                                           64*b.BUF_STEP_SIZE)) for t in range(16))

    before = grid()
    trace, midi = [], []
    counts = [0]*8
    phase = [0]*8

    def visit(cpu):
        tr, index, st = (cpu.mu.reg_read(reg) for reg in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5))
        t, rest = divmod(tr - buf - 0x10, b.BUF_TRACK_STRIDE)
        assert not rest and 0 <= t < 16
        pos, rem = divmod(st - buf - b.BUF_STEP0 - t*b.BUF_TRACK_STRIDE, b.BUF_STEP_SIZE)
        assert not rem and 0 <= pos < 64 and index == pos
        if t < 8:
            return
        r = t - 8
        if pos == 0 and not control:
            phase[r] = phase[r] % 4 + 1
        counts[r] += 1
        trace.append((cpu.audio_blocks, r, pos, phase[r]))

    def returned(cpu):
        actual = list(cpu.mu.mem_read(jam + TURNS, 8))
        assert actual == phase, (actual, phase, trace[-1:])

    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5):
            midi.append((cpu.audio_blocks, pkt[4], pkt[6], pkt[7] if pkt[0] == 4 else 0))

    v.hook_addr(VISIT[profile], visit)
    v.hook_addr(VISIT[profile]+4, returned)
    v.hook_addr(JACK, listen)
    hle.enable_audio(v)
    s.tap(BTN_PLAY, hold_ms=32, after_ms=20)
    block = v.irq_handlers[v.profile.get('audio_irq', 0)]
    # The stock scheduler, visit hook and note queues all run inside this IRQ.
    while counts[0] < 70:
        block(v)
        # K66 needs periodic foreground service during long bursts of MIDI.
        if profile.endswith('k66') and v.audio_blocks % 100 == 0:
            s.run_ms(5)
        assert v.audio_blocks < 3800 and not v.stopped, (v.stopped, v.audio_blocks, counts)
    for _ in range(8):
        block(v)
    stop = v.audio_blocks
    s.tap(BTN_PLAY, hold_ms=32, after_ms=65)
    assert not v.stopped and grid() == before
    print('stop block', stop, 'visits by row', counts, 'Jack messages', len(midi), flush=True)
    data = dict(profile=profile, ppf=sha, control=control, visits=trace, midi=midi, stop=stop)
    (work / ('control.json' if control else 'passes.json')).write_text(json.dumps(data)+'\n')
    return data


def check(data):
    events = data['midi']
    trace = data['visits']
    control = data['control']
    attacks = []
    per_row = []
    for r, length in enumerate(LENGTHS):
        row = [(b, p, k) for b, t, p, k in trace if t == r]
        assert len(row) >= 70 and all(p < (length*4 if control and r not in MODES else length)
                                      for b, p, k in row)
        if r in MODES:
            seq = [pos for b, pos, k in row]
            assert seq.count(0) >= 5 and any(x == y == 0 for x, y in zip(seq, seq[1:]))
            if r == 5:
                assert seq[0] != 0
            else:
                assert seq[0] == 0
        else:
            width = length * (4 if control else 1)
            assert all(p == i % width for i, (b, p, k) in enumerate(row))
        per_row.append(row)
    ticks = [b for b, p, k in per_row[0]]
    assert all([b for b, p, k in row] == ticks for row in per_row)
    for i, block in enumerate(ticks):
        for r, row in enumerate(per_row):
            _, pos, turn = row[i]
            if control and r in MODES:
                continue
            if r not in MODES:
                expect = i // LENGTHS[r] % 4 + 1
                assert turn == (0 if control else expect)
            else:
                # The visit hook has already checked every byte of the phase table.
                expect = turn
            hit = notes(r, pos % LENGTHS[r])
            if hit:
                n, gate = hit
                attacks.append((block, CHANNELS[r], PITCHES[n][expect], 80))
    observed = [tuple(e) for e in events if e[3]]
    assert observed == attacks, (observed[:10], attacks[:10], len(observed), len(attacks))

    active = {}
    durations = []
    for block, ch, note, velocity in events:
        key = ch, note
        if velocity:
            assert key not in active, (key, block)
            active[key] = block
        else:
            assert key in active, (key, block)
            durations.append((ch, note, active.pop(key), block))
    assert not active and len(events) == 2*len(attacks)
    # First return is a unison. The last note of pass 3 (62) must still
    # release after the first attack of pass 4 (59), on each private channel.
    for ch, n in enumerate(LENGTHS[:2]):
        line = [(b, p, v) for b, c, p, v in events if c == ch]
        assert line[2:5] == [(ticks[n-1], 60, 80), (ticks[n], 60, 0), (ticks[n], 60, 80)]
        assert any(c == ch and p == 62 and on == ticks[3*n-1] and ticks[3*n] < off < ticks[3*n+1]
                   for c, p, on, off in durations)
    shared = [(p, v) for b, c, p, v in events if b == ticks[15] and c == 2]
    assert shared == [(60, 0), (60, 80), (60, 0), (60, 80)]
    print('pairs', len(attacks), 'active after Stop', len(active), 'shared unison', shared)
    if not control:
        for r in MODES:
            row = per_row[r]
            line = [p for b, ch, p, v in observed if ch == CHANNELS[r]]
            print('mode', MODES[r], 'first visits', sum(p == 0 for b, p, k in row),
                  'first 10 steps', [p+1 for b, p, k in row[:10]], 'pitches', line[:10])
    return [tuple(event) for event in events if event[1] not in (3, 4)]


def main():
    work = Path(os.environ['VPLAY_DIR']).resolve()
    # Both replays must start with the same unmodified virtual card.
    traces = []
    for control in (False, True):
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            shutil.copyfile(work/'sd.img', Path(tmp)/'sd.img')
            os.environ['VPLAY_DIR'] = tmp
            try:
                traces.append(run(sys.argv[1], work, control))
            finally:
                os.environ['VPLAY_DIR'] = str(work)
    a, b = map(check, traces)
    assert a == b, (a[:10], b[:10])
    print('PASS', len(a), 'ordered Jack events match explicit notes including blocks')


if __name__ == '__main__':
    main()
