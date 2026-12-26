#!/usr/bin/env python3
"""J66. Compare actual physical-step calls and emulated Jack order.

Use a separate fresh boot per profile. Default is unmodified playback.
--same and --contra select the corresponding Phrase options on MIDI 2.
"""

from collections import defaultdict
from hashlib import sha256
import json
import sys

import flows
from vdev_options import open_jam, set_row
from pathlib import Path

import boards
from vdev_jam import device, link_symbol, main
from vdev_line_periods import Trace, LINE, PHASE, INDEX, SAVE_SIZE, BTN_PLAY


def first(groups):
    return sum(len(row) == 2 and row[0][0] == 0 for row in groups)


def check_first(rows):
    pairs = [row for row in rows[:240] if len(row) == 2]
    assert len(pairs) == 224
    reversed_order = first([row[::-1] for row in pairs])
    assert first(pairs) == 224 and reversed_order == 0
    return pairs, reversed_order


def model(pitches):
    # The fixture uses four successive C major degrees, a fixed pivot of
    # C4 and a target at C3. Rests keep the last degree. A stop resets it.
    degree = 0
    same, contra = [], []
    for value in pitches:
        if value is not None:
            degree = (60, 62, 64, 65).index(value)
        same.append((48, 50, 52, 53)[degree])
        contra.append((48, 47, 45, 43)[degree])
    return same, contra


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    pv = v.r32(d.sel+b.SEL_PVIEW)
    assert jam and save and v.r32(jam) == pv
    assert (LINE, PHASE, INDEX) == (1472, 4060, 4071)
    assert v.r32(jam+LINE) == v.r32(jam+LINE+12) == 0
    for _ in range(3):
        s.turn(100, after_ms=70)
    notes = (60, 62, 64, 65)*3+(60, 62, None)
    for route, row in enumerate((notes, (48,)*16)):
        track = v.call_fn(d.vfn(pv, 0), pv, 8+route)
        v.call_fn(d.vfn(track, 0x28), track, len(row))
        assert v.call_fn(d.vfn(track, b.TRACK_VT_LEN), track) == len(row)
        for i, pitch in enumerate(row):
            if pitch is None:
                continue
            st = d.step(8+route, i)
            v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
            for key, value in [(9, route), (10, 0), (6, pitch), (0, 70+i), (1, 8)]:
                v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, key, value)

    mode = 13 if '--contra' in sys.argv else 12 if '--same' in sys.argv else 0
    if mode:
        project = v.r32(v.profile['app'] + b.APP_PATMGR + b.PM_PROJECT)
        masks = bytes(v.mu.mem_read(b.sym('fw_scale_masks'), 39 * 2))
        major = next(i for i in range(39) if int.from_bytes(masks[i*2:i*2+2], 'little') == 0xab5)
        v.w32(project + b.PROJ_SCALE, major)
        v.w32(project + b.PROJ_ROOT, 0)
        open_jam(d)
        set_row(d, 'Line', 2)
        set_row(d, 'Phrase', mode)
        assert v.r32(jam + LINE) == 2 and v.r32(jam + LINE + 12) == mode
        print('Phrase', mode, d.texts()[-24:])
        s.shot(str(work / ('contra.png' if mode == 13 else 'same.png')))
        flows.close_menu(s)

    def body():
        data = b''.join(v.mu.mem_read(d.step(t, 0), b.BUF_STEP_SIZE*64) for t in range(16))
        return sha256(data+bytes(v.mu.mem_read(save, SAVE_SIZE))).hexdigest()

    original = body()
    trace = Trace(d, ppf, jam)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=80)
    for _ in range(125):
        hits = sum(ch == 1 and vel != 0 for _, ch, _, vel in trace.events)
        if hits >= 241:
            break
        if _ % 20 == 0:
            print('Playback', v.ms, hits, len(trace.calls), flush=True)
        s.run_ms(110)
    assert hits >= 241, (hits, trace.events[:6])
    s.tap(BTN_PLAY, hold_ms=35, after_ms=150)
    events = tuple(trace.events)
    calls = trace.finish(work, 'order')
    assert original == body()
    groups = defaultdict(list)
    for block, ch, p, vel in events:
        if vel:
            groups[block].append((ch, p, vel))
    # A unique target velocity identifies every step in the 16-step cycle.
    rows = list(groups.values())
    assert len(rows) >= 241
    midi = [(block, note) for block, attacks in groups.items() for note in attacks]
    visits = [(c['block'], note) for c in calls for note in c['notes']]
    assert midi == visits
    expected = model([notes[i % 15] for i in range(len(rows))])[mode - 12] if mode else [48]*len(rows)
    print('first 16', rows[:16])
    for i, attacks in enumerate(rows):
        want = [(1, expected[i], 70+i % 16)]
        if notes[i % 15] is not None:
            want.append((0, notes[i % 15], 70+i % 15))
        assert sorted(attacks) == sorted(want), (i, attacks, want)
    pairs, reversed_order = check_first(rows)
    same, contra = model([next((p for ch, p, _ in row if ch == 0), None) for row in rows[:240]])
    assert same[:4] == [48, 50, 52, 53] and contra[:4] == [48, 47, 45, 43]
    assert same[14] == same[13] and contra[14] == contra[13]
    result = dict(profile=b.profile, phrase=mode, image=sha256(Path(ppf).read_bytes()).hexdigest(),
                  suite=sha256(Path(__file__).read_bytes()).hexdigest(), steps=len(rows),
                  notes=len(events)//2, first240=len(pairs), leader_first=first(pairs),
                  reversed_first=reversed_order, boundary=[rows[i] for i in (0, 240)],
                  same=same[:16], contra=contra[:16], unchanged=original)
    (work/'evidence.json').write_text(json.dumps(result, indent=1))
    print('PASS transport and note ends', result, flush=True)
    return not v.stopped


if __name__ == '__main__':
    main(run)
