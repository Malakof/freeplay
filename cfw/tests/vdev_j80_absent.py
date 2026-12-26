#!/usr/bin/env python3
"""J80. Preview and replay Mirror or Melodic Walk on four tracks at the Jack driver.

Use a fresh virtual boot, matching link map and a private VPLAY_DIR.
--before expects the C05 extra attack on a synthetic step with no Note
parameter in Mirror. Use --walk to test Melodic Walk instead.
An explicit No Note value (0) is a separate control.
"""

import hashlib
import json
from pathlib import Path
import sys

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_jam import main, device, midi
from vdev_midifx import BTN_PLAY, BTN_BOT
from vdev_length import JACK


ORIGINAL = ((60, 0, 67, 64), (12, 127, 61, 64), (66, 64, 67, None), (66, 64, 67, 62))
C05 = ((64, 67, 0, 60), (64, 61, 127, 12), (66, 67, 64, None), (62, 67, 64, 66))
STORED = ((64, 0, 67, 60), (64, 61, 127, 12), (67, 64, 66, None), (62, 67, 64, 66))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(ppf, work):
    before = '--before' in sys.argv
    walk = '--walk' in sys.argv
    assert not (before and walk)
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    midi(d)
    for row, pitches in enumerate(ORIGINAL):
        for col, note in enumerate(pitches):
            st = d.step(8+row, col)
            v.call_fn(d.vfn(st, 8), st, 1)
            for field, value in [(9, row), (10, 0), (0, 75+10*row), (1, 12), (6, note)]:
                if value is not None:
                    v.call_fn(d.vfn(st, 16), st, field, value)
        s.pad(row, 19, hold_ms=35, after_ms=85)

    def notes():
        return tuple(tuple(d.param(8+i, j, 6) for j in range(4)) for i in range(4))

    def selection():
        assert v.r32(d.sel+b.SEL_TRACKS) == 0xf00
        pairs = v.r32(d.sel+4)
        assert v.r32(pairs+0x800) == 256
        return bytes(v.mu.mem_read(pairs, 512))

    report = dict(suite=digest(__file__), image=digest(ppf), profile=b.profile,
                  before=before, source=ORIGINAL)
    events = []
    def jack(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5):
            events.append((cpu.audio_blocks, pkt[4], pkt[6], pkt[7] if pkt[0] == 4 else 0))

    def play(label, expected):
        events.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=560)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=175)
        attacks = [[] for _ in range(4)]
        active = {}
        for block, ch, p, vel in events:
            if vel:
                assert (ch, p) not in active and vel == 75+10*ch
                active[ch, p] = block
                attacks[ch].append(p)
            else:
                assert active.pop((ch, p)) < block
        assert not active
        want = [[p for p in row if p] for row in expected] if expected else None
        if before and label == 'preview':
            want[2].append(66)
        print(label, notes(), attacks, flush=True)
        if want is not None:
            assert attacks == want, (label, attacks, want)
        else:
            assert walk and len(attacks[2]) == 3, attacks
        report[label] = dict(events=list(events), attacks=attacks, notes=notes())

    assert notes() == ORIGINAL and d.is_on(10, 3)
    selected = selection()
    v.hook_addr(JACK, jack)
    hle.enable_audio(v)
    play('plain', ORIGINAL)
    s.touch(9)
    s.run_ms(115)
    s.tap(BTN_BOT, after_ms=85)
    s.knob(9, -40, after_ms=120)
    s.knob(9, 4 if walk else 6, after_ms=155)
    s.tap(0, after_ms=95)
    s.knob(9, 100, after_ms=185)
    expected = C05 if before else STORED
    play('preview', None if walk else expected)
    assert notes() == ORIGINAL and selection() == selected
    s.tap(4, hold_ms=35, after_ms=145)
    stored = notes() if walk else expected
    if not before:
        assert stored[0][1] == 0
    assert stored != ORIGINAL and stored[2][3] is None
    assert notes() == stored and d.is_on(10, 3) and not v.r32(d.ctrl+0x190)
    play('saved', stored)
    assert notes() == stored and selection() == selected
    assert (report['preview']['attacks'] != report['saved']['attacks']) == before
    (work/'evidence.json').write_text(json.dumps(report, indent=1))
    print('PASS', 'Melodic Walk' if walk else 'Mirror', 'missing and explicit Note parameters', 'before' if before else 'candidate')
    return not v.stopped


if __name__ == '__main__':
    main(run)
