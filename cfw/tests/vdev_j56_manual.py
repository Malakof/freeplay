#!/usr/bin/env python3
"""J56. Record the panel's own variation changes against Jack and grid.

Only fixture notes and lengths use virtual stock methods. Each choice is
a real pad gesture. No Follow or weighting code is installed in firmware.
"""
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
            for k, x in ((9, t), (10, 0), (6, pitch), (0, 80+i), (1, 16)):
                v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, k, x)

    def row(t):
        return sha256(v.mu.mem_read(d.step(8+t, 0), 64*b.BUF_STEP_SIZE)).hexdigest()

    def pad(t, col):
        s.pad(t, col, hold_ms=38, after_ms=150)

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

    def block():
        return getattr(v, 'audio_blocks', 0)

    trace = Trace(d, ppf, jam)
    changes = []

    def sample(action):
        lights = viewer.leds(v)
        frame = dict(action=action, ms=v.ms, block=block(), led=[lights[20*t:20*t+3] for t in (0, 1)],
                     index=[index(t) for t in (0, 1)], steps=[rows[t].index(row(t)) for t in (0, 1)])
        changes.append(frame)
        print(action, frame['block'], frame['index'], frame['steps'], flush=True)

    def choose(t, col, wait):
        name = f'{t+1}/V{col+1}'
        sample(name+' press')
        v.inputs.pad(t, col, 0)
        s.run_ms(37)
        sample(name+' release')
        v.inputs.pad(t, col, 1)
        s.run_ms(wait)
        sample(name+' after')

    s.tap(BTN_PLAY, hold_ms=35, after_ms=135)
    choose(0, 1, 230)
    choose(1, 1, 210)
    choose(0, 2, 300)
    choose(0, 0, 60)
    choose(0, 1, 90)
    choose(0, 0, 450)
    choose(1, 0, 460)
    sample('before stop')
    s.tap(BTN_PLAY, hold_ms=35, after_ms=165)
    events = tuple(trace.events)
    calls = trace.finish(work, 'variation')
    sample('stopped')
    for t in (0, 1):
        pad(t, 0)
        assert index(t) == 0 and row(t) == rows[t][0]
        pad(t, 18)
    assert bytes(v.mu.mem_read(save, SAVE_SIZE)) == saved
    changes_at_jack = []
    for t in (0, 1):
        previous = None
        for k, channel, pitch, velocity in events:
            if channel != t or not velocity:
                continue
            assert pitch in (60+t, 67+t), (t, pitch)
            if pitch != previous:
                changes_at_jack.append((t, k, pitch, velocity-80))
                previous = pitch
    report = dict(profile=b.profile, image=sha256(Path(ppf).read_bytes()).hexdigest(),
                  suite=sha256(Path(__file__).read_bytes()).hexdigest(), rows=rows,
                  changes=changes, transitions=changes_at_jack, calls=len(calls),
                  pairs=len(events)//2, settings=sha256(saved).hexdigest())
    (work/'evidence.json').write_text(json.dumps(report, indent=1))
    print('PASS manual choices, return, paired notes', report['pairs'], changes_at_jack)
    return not v.stopped


if __name__ == '__main__':
    main(run)
