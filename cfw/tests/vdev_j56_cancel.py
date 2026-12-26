#!/usr/bin/env python3
"""J56. Withdraw a queued variation through real pads and check every Jack attack.

Use a separate fresh virtual boot for each profile. Only the fixture steps
and track lengths use direct methods. Choices, tempo and Play use the panel.
"""
import sys
from hashlib import sha256
import json
from pathlib import Path

import boards
import viewer
from vdev_jam import device, link_symbol, main, midi
from vdev_line_periods import Trace, SAVE_SIZE, BTN_PLAY


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert jam and save
    saved = bytes(v.mu.mem_read(save, SAVE_SIZE))
    for _ in range(3):
        s.turn(100, after_ms=70)
    midi(d)
    pv = v.r32(jam)
    tracks = [v.call_fn(d.vfn(pv, 0), pv, 8+t) for t in (0, 1)]
    mode = v.r32(d.ctrl+b.CTRL_STEP_MODE)
    lengths = (15, 16)

    def index(t):
        return v.call_fn(d.vfn(tracks[t], 0x64), tracks[t])

    def setrow(t, pitch):
        n = lengths[t]
        track = tracks[t]
        v.call_fn(d.vfn(track, 0x28), track, n)
        assert v.call_fn(d.vfn(track, b.TRACK_VT_LEN), track) == n
        for i in range(n):
            st = d.step(8+t, i)
            v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
            for k, x in ((9, t), (10, 0), (6, pitch), (0, 80+i), (1, 8)):
                v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, k, x)

    def row(t):
        return sha256(v.mu.mem_read(d.step(8+t, 0), 64*b.BUF_STEP_SIZE)).hexdigest()

    def pad(t, col):
        s.pad(t, col, hold_ms=35, after_ms=80)

    rows = []
    for t in (0, 1):
        assert index(t) == 0
        setrow(t, 60+t)
        a = row(t)
        pad(t, 18)
        assert v.r32(mode+b.MODE_VARIATION_ROWS) & (1 << (8+t))
        pad(t, 1)
        assert index(t) == 1
        setrow(t, 67+t)
        z = row(t)
        pad(t, 2)
        assert index(t) == 2 and not any(d.is_on(8+t, i) for i in range(64))
        empty = row(t)
        pad(t, 1)
        assert index(t) == 1 and row(t) == z
        pad(t, 0)
        assert index(t) == 0 and row(t) == a
        rows.append((a, z, empty))
        print('Stopped', t, index(t), a, z, empty, flush=True)

    leds = viewer.leds(v)
    initial = [leds[:3], leds[20:23]]
    trace = Trace(d, ppf, jam)
    mgr = d.ctrl-b.APP_CTRL+b.APP_PATMGR+b.PM_VARIATIONS
    checks = []

    def check(label, active, actions):
        leds = viewer.leds(v)
        frame = dict(label=label, block=getattr(v, 'audio_blocks', 0), ms=v.ms,
                     indices=[index(t) for t in (0, 1)],
                     steps=[rows[t].index(row(t)) for t in (0, 1)],
                     pending=v.r32(mgr+0xa8) >> 8,
                     actions=[v.mu.mem_read(d.step(t, 0)-16, 1)[0] for t in (8, 9)],
                     pads=[leds[:3], leds[20:23]])
        print(label, frame['block'], frame['indices'], frame['actions'], frame['pending'], flush=True)
        checks.append(frame)
        assert frame['indices'] == frame['steps'] == active, frame
        assert frame['actions'] == actions and frame['pending'] == sum(
            (a != 0) << t for t, a in enumerate(actions)), frame
        return frame['block']

    def choose(t, col, after=40):
        s.pad(t, col, hold_ms=35, after_ms=after)

    # At 400 bpm, the two first wraps fall 562.5 and 600 ms after start.
    s.tap(BTN_PLAY, hold_ms=35, after_ms=60)
    choose(0, 1)
    choose(1, 1)
    choose(0, 2)
    check('Replace V2 with empty V3 on MIDI 1', [0, 0], [3, 3])
    s.run_ms(170)
    choose(0, 0, after=16)
    before = check('Withdraw V3 close to wrap', [0, 0], [0, 3])
    s.run_ms(145)
    check('MIDI 2 takes V2 alone', [0, 1], [0, 0])
    choose(1, 0)
    check('V1 waiting on MIDI 2', [0, 1], [0, 3])
    choose(1, 1)
    check('Stay on V2', [0, 1], [0, 0])
    choose(0, 1)
    choose(0, 0)
    s.run_ms(300)
    check('After two wraps', [0, 1], [0, 0])
    after_wraps = checks[-1]['pads']
    choose(1, 0)
    choose(0, 1)
    check('Both wait', [0, 1], [3, 3])
    choose(0, 0, after=16)
    check('Withdraw before Stop', [0, 1], [0, 3])
    s.tap(BTN_PLAY, hold_ms=35, after_ms=110)
    events = tuple(trace.events)
    calls = trace.finish(work, 'variation')
    check('Only MIDI 2 changes at Stop', [0, 0], [0, 0])
    for t in (0, 1):
        for slot in (1, 2, 0):
            pad(t, slot)
            assert index(t) == slot and row(t) == rows[t][slot]
        pad(t, 18)
    assert bytes(v.mu.mem_read(save, SAVE_SIZE)) == saved
    assert not v.r32(mode+b.MODE_VARIATION_ROWS)
    counts = []
    for t, n in enumerate(lengths):
        notes = [(blk, pitch, vel) for blk, ch, pitch, vel in events if ch == t and vel]
        assert len(notes) > 2*n
        counts.append(len(notes))
        for i, (blk, pitch, vel) in enumerate(notes):
            want = 68 if t and i >= n else 60+t
            assert (pitch, vel) == (want, 80+i % n), (t, i, blk, pitch, vel, want)
        if t == 0:
            lead = notes[n][0]-before
            assert 0 < lead <= 20, lead
    assert sum(counts)*2 == len(events)
    report = dict(profile=b.profile, image=sha256(Path(ppf).read_bytes()).hexdigest(),
                  suite=sha256(Path(__file__).read_bytes()).hexdigest(), rows=rows,
                  checks=checks, initial=initial, calls=len(calls), paired=counts, blocks_to_wrap=lead,
                  settings=sha256(saved).hexdigest())
    (work/'evidence.json').write_text(json.dumps(report, indent=1))
    # The cleared slot must have returned to its own resting colour.
    # Compare against this boot rather than hard-coding a palette.
    assert len({tuple(rgb) for rgb in initial[0]}) == 3, initial
    assert after_wraps[0] == initial[0] and after_wraps[1] == [
        initial[1][1], initial[1][0], initial[1][2]], (initial, after_wraps)
    assert checks[-1]['pads'] == initial, (initial, checks[-1]['pads'])
    print('PASS two wraps, Stop, all six slots, paired Jack notes', counts, 'blocks to wrap', lead)
    return not v.stopped


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply a patched PPF')
    main(run)
