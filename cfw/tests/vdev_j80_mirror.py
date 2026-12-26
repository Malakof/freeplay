#!/usr/bin/env python3
"""J80. Exercise Mirror or --invert with virtual panel controls and Jack playback.

Use a fresh virtual boot, matching link map and a private VPLAY_DIR.
Only the step and per-track scale fixtures use direct writes. The normal
path covers five MIDI tracks. --sample checks the Sample bank separately.
"""

import hashlib
import json
from pathlib import Path
import sys

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_SP
from vdev_jam import device, link_symbol, main, midi
from vdev_length import JACK
from vdev_midifx import BTN_BACK, BTN_BOT, BTN_PLAY, BTN_SHIFT, PLAY
from vdev_mod import SAVE_SIZE
from vdev_scale import NAMES, TSC


# Distinct pitches and velocities make reversal of whole events observable.
COLUMNS = ((0, 1, 3, 5), (0, 2, 4), (1,), (1, 4), (2, 4))
ORIGINAL = ((60, 62, 67, 64), (71, 66, 61), (72,), (12, 127), (54, 57))
HALF = ((64, 62, 67, 60), (61, 66, 71), (72,), (127, 12), (54, 57))
FULL = ((64, 67, 62, 60), (61, 66, 71), (72,), (127, 12), (54, 57))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(ppf, work):
    invert = '--invert' in sys.argv
    sample = '--sample' in sys.argv
    def limits(rows):
        if not sample:
            return rows
        return tuple(tuple(119 if n == 127 else n for n in row) for row in rows)
    source, half, full = map(limits, (ORIGINAL, HALF, FULL))
    if invert:
        half = ((60, 59, 53, 64), *source[1:])
        full = ((60, 59, 53, 57), *source[1:])
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    rnd, first = d.ctrl + 0x160, 0 if sample else 8
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert save
    if sample:
        s.pad(0, 0, hold_ms=35, after_ms=95)
    else:
        midi(d)
        # MIDI 2, C major. The original C# and F# are outside the scale.
        major = next(i for i in range(39) if bytes(v.mu.mem_read(v.r32(NAMES+4*i), 5)).lower() == b'major')
        v.mu.mem_write(save+TSC+9, bytes([major+1]))
        v.mu.mem_write(save+TSC+16+9, b'\x01')
        filt = v.r32(v.profile['app'] + (0x2e60 if PLAY else 0x4430)) + 0x1f8
        v.mu.mem_write(filt, b'\x01')

    if invert:
        major = next(i for i in range(39) if bytes(v.mu.mem_read(v.r32(NAMES+4*i), 5)).lower() == b'major')
        for t in range(first, first+4):
            v.mu.mem_write(save+TSC+t, bytes([major+1]))
            v.mu.mem_write(save+TSC+16+t, b'\x01')

    cells = []
    for row, (cols, pitches) in enumerate(zip(COLUMNS, source)):
        cells.append([])
        for col, pitch in zip(cols, pitches):
            st = d.step(first+row, col)
            cells[-1].append(st)
            v.call_fn(d.vfn(st, 8), st, 1)
            fields = [(6, pitch), (0, 6200+col if sample else 80+col)]
            if not sample:
                fields.extend([(1, 12), (9, row), (10, 0)])
            for key, value in fields:
                v.call_fn(d.vfn(st, 16), st, key, value)
        if row != 4:  # an active but unselected row
            s.pad(row, 19, hold_ms=35, after_ms=85)

    heads = [d.step(t, 0) for t in range(16)]
    def payload():
        return b''.join(v.mu.mem_read(p, b.BUF_STEP_SIZE*64) for p in heads)

    def state():
        pairs = v.r32(d.sel+4)
        assert v.r32(d.sel+b.SEL_TRACKS) == 15 << first
        n = v.r32(pairs+0x800)
        assert n == 4*64, n
        return bytes(v.mu.mem_read(pairs, n*2)) + bytes(v.mu.mem_read(save, SAVE_SIZE))

    def notes():
        return tuple(tuple(d.param(first+i, col, 6) for col in cols) for i, cols in enumerate(COLUMNS))

    def preview():
        v.w32((v.mu.reg_read(UC_ARM_REG_SP)-0x80) & ~7, 0)
        return tuple(tuple(v.call_fn(v.r32(v.r32(rnd)), rnd, st, 6, pitch)
                           for st, pitch in zip(row, pitches)) for row, pitches in zip(cells, notes()))

    def shifted(button):
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(75)
        s.tap(button, hold_ms=40, after_ms=160)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(140)

    events = []
    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5):
            events.append((cpu.audio_blocks, pkt[4], pkt[6], pkt[7] if pkt[0] == 4 else 0))

    def play(label):
        events.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=765)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=190)
        report[label] = list(events)
        held = set()
        attacks = [[] for _ in full]
        for block, ch, note, velocity in events:
            key = ch, note
            if velocity:
                assert key not in held
                held.add(key)
                attacks[ch].append((note, velocity))
            else:
                held.remove(key)
        assert not held
        expected = list(full)
        expected[1] = (71, 67, 62) if invert else (62, 67, 71)
        # The enabled Scale Filter caps the upper MIDI endpoint on output.
        expected[3] = (12, 119) if invert else (119, 12)
        print(label, attacks, flush=True)
        for actual, pitches, cols in zip(attacks, expected, COLUMNS):
            assert actual == list(zip(pitches, [80+col for col in cols])), attacks

    report = dict(suite=digest(Path(__file__).read_bytes()), image=digest(Path(ppf).read_bytes()),
                  profile=b.profile, bank='sample' if sample else 'midi')
    assert notes() == source, notes()
    original, settings = payload(), state()
    s.touch(9)
    s.run_ms(185)
    s.tap(BTN_BOT, after_ms=95)
    s.knob(9, -40, after_ms=125)
    turns = (26 if sample else 22) if invert else (12 if sample else 6)
    s.knob(9, turns, after_ms=185)
    label = {'playplus-1.3.0': 0x2001dc78, 'play-1.6.0-rt': 0x2000e49c, 'play-1.6.0-k66': 0x20001f30}
    assert bytes(v.mu.mem_read(label[b.profile]+33, 33)).split(b'\0')[0] == (b'Invert' if invert else b'Mirror')
    if invert:
        s.shot(str(work/'invert-type.png'))
    s.tap(0, after_ms=110)
    assert preview() == source
    for delta, expected in ((50, half), (-50, source), (100, full)):
        s.knob(9, delta, after_ms=190)
        print(delta, preview(), flush=True)
        assert preview() == expected and payload() == original and state() == settings
    s.shot(str(work/('invert.png' if invert else 'mirror.png')))
    if not sample:
        v.hook_addr(JACK, listen)
        hle.enable_audio(v)
        play('preview')
    assert payload() == original
    s.tap(4, hold_ms=40, after_ms=225)
    assert notes() == full and not v.r32(rnd+48) and state() == settings
    reversed_steps = payload()
    if not sample:
        play('replay')
    s.knob(9, 100, after_ms=210)
    assert preview() == source and payload() == reversed_steps
    s.tap(4, hold_ms=40, after_ms=245)
    assert payload() == original and state() == settings
    s.tap(BTN_BACK, after_ms=185)
    shifted(BTN_BACK)
    assert payload() == reversed_steps
    shifted(9)
    assert payload() == original and state() == settings
    report.update(original=source, half=half, full=full, before=digest(original),
                  once=digest(reversed_steps), twice=digest(payload()), settings=digest(state()))
    (work/'evidence.json').write_text(json.dumps(report, indent=1))
    print('PASS', 'Invert' if invert else 'Mirror', 'zero, half, full, double Save, Undo and Redo', report['twice'])
    return not v.stopped


if __name__ == '__main__':
    main(run)
