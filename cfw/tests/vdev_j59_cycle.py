#!/usr/bin/env python3
"""J59. Hear Rise 5 and Arch 7 across rests on two virtual MIDI tracks.

Use VPLAY_PROFILE and a private VPLAY_DIR with a matching boot snapshot.
Use --paths to cross the 210-count wrap with XY and both Shape options.
No new boot, writes to Jam controls or simulated attacks. Only the step
fixture uses direct writes. Only Jack MIDI events count as evidence.
"""
import hashlib
import sys
from pathlib import Path
from statistics import median

import boards
from unicorn import UC_HOOK_CODE
from vdev_jam import device, jack, link_symbol, main, midi
from vdev_line_periods import LINE, Trace, period
from vdev_midifx import BTN_BACK, BTN_CLICK, BTN_PLAY
from vdev_options import SUB_CURSOR, _submenu, row_index


PITCH = ((60,), (60, 61, 62, 59, 60), (60, 59, 58), (60, 61, 62, 63, 62, 61, 59))
DEJA = '--deja' in sys.argv
PITCH += ((), (60, 58, 60, 59, 61), (), (), (), (), (60, 61, 60, 62, 60, 63, 62))
PATHS = '--paths' in sys.argv
# Default LFO 4 is bipolar Random at full depth. Four seeded anchors.
PITCH += ((), (), (), (60, 61, 59, 62, 61, 62, 60, 63, 59, 60, 58, 61, 58, 59, 57, 60),
          (58, 58, 65, 65, 54, 54, 56, 56),
          (58, 58, 58, 58, 65, 65, 65, 65, 54, 54, 54, 54, 56, 56, 56, 56))
VELOCITY = (102, 80, 64, 94, 72)
TICKS = (24, 48)
LABELS = ('Line', 'Advance', 'Groove', 'Phrase')


def check(name, calls, events, hits, shapes):
    clocks, visits = [0] * 8, [0] * 8
    spans, starts = [[], []], {}
    sequences = [[], []]
    for c in calls:
        row = c['track'] - 8
        i = visits[row]
        visits[row] += 1
        assert c['site'] == 'grid' and c['col'] == i % 16, c
        target, advance, groove, phrase = c['line']
        assert (target, advance, groove) == (9, hits, 2), c
        if row == 0 or (row == 1 and i % 2 == 0):
            pos = clocks[row] if hits else i % 16
            pitch_pos = len(sequences[row]) if PATHS and hits else pos
            note = PITCH[phrase][pitch_pos % len(PITCH[phrase])]
            velocity = VELOCITY[pos % len(VELOCITY)]
            assert c['index'] == pos and c['notes'] == [(row, note, velocity)], c
            sequences[row].append((phrase, note, velocity))
            if hits:
                clocks[row] = (pos + 1) % 210
        else:
            assert not c['notes'] and c['before'] == c['after'], c
        assert c['after'] == clocks, c
    assert min(visits) == max(visits)
    for block, ch, note, velocity in events:
        if velocity:
            starts[ch] = block
        else:
            spans[ch].append(block - starts.pop(ch))
    for ch, seq in enumerate(sequences):
        changes = [q[0] for i, q in enumerate(seq) if not i or q[0] != seq[i-1][0]]
        assert changes == shapes, (name, ch, changes)
        assert len(seq) == len(spans[ch]) and len(seq) >= 5
        # A transport stop can truncate only the last gate on either channel.
        nominal = TICKS[ch] * 44100 * 60 / (240 * 400 * 128)
        assert all(abs(n - nominal) <= 2 for n in spans[ch][:-1]), (nominal, spans[ch])
        assert spans[ch][-1] <= nominal + 2
        print(name, 'Jack', ch + 1, 'visits', visits[ch], 'attacks', len(seq),
              'silent', visits[ch] - len(seq), 'changes', changes, 'gate blocks',
              min(spans[ch][:-1]), max(spans[ch][:-1]), 'last', spans[ch][-1],
              'first', seq[:7], flush=True)
    assert median(spans[0]) < median(spans[1])
    return sequences


def run(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    assert (work / f'{Path(ppf).name}.{sha[:10]}.boot.snap').is_file()
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert jam and save
    # On a clean boot the encoder controls tempo before entering the MIDI bank.
    for _ in range(3):
        s.turn(100, after_ms=70)
    midi(d)
    jack(d, 0, 60)
    steps = [d.step(t, 0) for t in range(16)]

    def put(t, col, key, value):
        st = d.step(t, col)
        v.call_fn(d.vfn(st, 0x10), st, key, value)

    put(8, 0, 0, 80)
    size = b.BUF_STEP_SIZE
    seed = bytes(v.mu.mem_read(steps[8], size))
    rest = bytes(v.mu.mem_read(d.step(8, 1), size))
    for row, ticks in enumerate(TICKS):
        track = 8 + row
        v.mu.mem_write(steps[track], b''.join(seed if i % (row+1) == 0 else rest for i in range(16)))
        for i in range(0, 16, row+1):
            put(track, i, 9, row)
            put(track, i, 1, ticks)

    def saved():
        return bytes(v.mu.mem_read(save, 2376)), [bytes(v.mu.mem_read(st, 64*size)) for st in steps]

    original = saved()
    print('Fixture', sha, hashlib.sha256(original[0] + b''.join(original[1])).hexdigest(), flush=True)

    def tap(key, ms=65):
        s.tap(key, hold_ms=35, after_ms=ms)

    def goto(label):
        target = row_index(d, label)
        distance = target - v.r32(_submenu(d) + SUB_CURSOR)
        if distance:
            s.turn(distance, after_ms=75)
        assert v.r32(_submenu(d) + SUB_CURSOR) == target

    def read():
        return [v.r32(jam + LINE + i*4) for i in range(4)]

    tap(BTN_CLICK)
    goto('Jam')
    tap(BTN_CLICK)

    def adjust(field, value, shot=None):
        goto(LABELS[field])
        delta = value - read()[field]
        assert delta
        tap(BTN_CLICK)
        s.turn(delta, after_ms=85)
        assert read()[field] == value, (field, value, read())
        print('Turn', LABELS[field], delta, read(), 'block', getattr(v, 'audio_blocks', 0), flush=True)
        v.eve.cmd_log.clear()
        tap(BTN_CLICK, 125)
        assert read()[field] == value
        print('Click', LABELS[field], value, 'block', getattr(v, 'audio_blocks', 0), flush=True)
        if shot:
            print(shot, d.texts()[-24:], flush=True)
            s.shot(str(work / (shot + '.png')))

    five, seven = (14, 15) if PATHS else (5, 10) if DEJA else (1, 3)
    for i, setting in enumerate((9, 1, 2, five)):
        adjust(i, setting, ('xy' if PATHS else 'deja-five' if DEJA else 'rise') if i == 3 else None)

    trace = Trace(d, ppf, jam)

    def mark(*_):
        # Trace opens a record at this same grid entry before this observer runs.
        assert trace.pending is not None
        trace.pending['line'] = read()

    pc = link_symbol(ppf, 'cfw_trigger_grid') & ~1
    v.mu.hook_add(UC_HOOK_CODE, mark, begin=pc, end=pc)

    def start():
        assert not trace.calls and saved() == original
        tap(BTN_PLAY, 65)
        assert trace.calls, d.texts()[-24:]

    def until(n):
        deadline = v.ms + 140 * n + 500
        while sum(c['track'] == 8 for c in trace.calls) < n:
            assert v.ms < deadline, (n, len(trace.calls))
            s.run_ms(7)
        print('Visit', n, 'phases', trace.phases(), 'block', getattr(v, 'audio_blocks', 0), flush=True)

    def stop(name, hits, shapes):
        tap(BTN_PLAY, 145)
        events = trace.events
        calls = trace.finish(work, name)
        assert saved() == original
        return check(name, calls, events, hits, shapes)

    start()
    if PATHS:
        until(48)
        adjust(3, 15, 'shape8')
        until(100)
        adjust(3, 16, 'shape16')
        until(186)
        adjust(3, 14)
        until(224)
        live = stop('path', 1, [14, 15, 16, 14])
        assert live[0][210][1] == 59
        start()
        until(34)
        again = stop('path-restart', 1, [14])
        assert again[0][:20] == live[0][:20]
        assert again[1][:10] == live[1][:10]
        tap(BTN_BACK)
        tap(BTN_BACK, 120)
        assert not d.menu_is_open() and saved() == original
        print('PASS XY, Shape 8 and 16, live return, rest, wrap, Stop, both gates, 1024 steps and 2376 bytes')
        return not v.stopped
    until(82)
    adjust(3, seven, 'deja-seven' if DEJA else 'arch')
    until(199)
    adjust(3, five)
    until(213)
    live = stop('live', 1, [five, seven, five])
    for ch, seq in enumerate(live):
        rise = seq[:81 if ch == 0 else 41]
        arch = [p for p in seq if p[0] == seven]
        assert period(rise) == 5 and rise[0] == rise[-1]
        assert len(arch) >= 57 and period(arch) == 35 and arch[0] == arch[35]
        assert period([x[1] for x in arch]) == 7
        assert period([x[2] for x in arch]) == 5
        assert len(seq) % 5
    assert live[0][0] == live[0][210]

    start()
    until(13)
    adjust(3, seven)
    until(32)
    again = stop('rise-restart', 1, [five, seven])
    for ch, seq in enumerate(again):
        assert seq[:7] == live[ch][:7]
        assert len(seq) % 7 and len(seq) % 5

    start()
    until(17)
    arch = stop('arch-restart', 1, [seven])
    assert arch[0][:8] == arch[1][:8]

    adjust(3, five)
    adjust(1, 0)
    start()
    until(20)
    grid = stop('grid', 0, [five])
    for ch, seq in enumerate(grid):
        assert seq[0] == seq[16 >> ch] != live[ch][16 >> ch]
    tap(BTN_BACK)
    tap(BTN_BACK, 120)
    assert not d.menu_is_open() and saved() == original
    print('PASS 5 and 7, Skip 5, live return, rest, wrap, Stop, both gates, Grid, 1024 steps and 2376 bytes')
    return not v.stopped


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
