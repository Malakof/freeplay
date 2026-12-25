#!/usr/bin/env python3
"""J15. Step voicings on Jack and Play+ synth, plus exact MIDI limits."""
from collections import Counter
from vdev_chord import setup
from vdev_midifx import BTN_PLAY, PLAY, SCRATCH
from vdev_jam import main, link_symbol


def run(ppf, work):
    d, st, art, results, events, check, put, edit = setup(ppf, work)
    s, v = d.s, d.vp
    for style in range(29, 33):
        edit(29 if style == 29 else 1, 'voicing.png' if style == 31 else None)
        check('gesture ' + str(style), v.call_fn(art, st) == style and d.param(8, 0, 10) == 3)
        for dest in (['Jack', 'Synth'] if not PLAY and style >= 31 else ['Jack']):
            put(9, 32 if dest == 'Synth' else 0)
            events.clear()
            s.tap(BTN_PLAY, hold_ms=40, after_ms=620)
            s.tap(BTN_PLAY, hold_ms=40, after_ms=150)
            on = [(n, b) for dev, k, n, b in events if k == 4 and dev == dest]
            off = Counter(n for dev, k, n, b in events if k == 5 and dev == dest)
            expected = [64, 67, 72] if style & 1 else [55, 60, 64]
            label = dest + ' ' + str(style)
            check(label + ' pitches', [n for n, b in on] == expected, events)
            check(label + ' timing', len(on) == 3 and
                  (on[0][1] == on[2][1] if style < 31 else on[0][1] < on[1][1] < on[2][1]), on)
            check(label + ' Note Off', not (Counter(expected) - off), off)
            put(9, 0)
    # Trigger another inversion before the first gate ends.
    second = d.step(8, 1)
    def chord(step, root, style, length):
        for k, val in [(6, root), (1, length), (10, 3)]:
            v.call_fn(d.vfn(step, 0x10), step, k, val)
        v.mu.mem_write(step + 20, bytes([style, 0x4a if style else 0]))
        if not style:
            v.mu.mem_write(step + 39, bytes([v.mu.mem_read(step + 39, 1)[0] & ~8]))

    v.mu.mem_write(second, bytes(v.mu.mem_read(st, 42)))
    chord(st, 60, 29, 240)
    chord(second, 60, 30, 240)
    events.clear()
    s.tap(BTN_PLAY, hold_ms=40, after_ms=840)
    jack = [(k, n, b) for dev, k, n, b in events if dev == 'Jack']
    print('replacement', jack)
    for pitch in (72, 55):
        check('release before Stop ' + str(pitch),
              [k for k, n, _ in jack if n == pitch][:2] == [4, 5], jack)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
    # A C4 outlives step 1. The F chord brings its C5 down to C4.
    chord(st, 60, 0, 180)
    chord(second, 65, 30, 240)
    events.clear()
    s.tap(BTN_PLAY, hold_ms=40, after_ms=820)
    shared = [(k, b) for dev, k, n, b in events if dev == 'Jack' and n == 60]
    print('overlap', shared)
    start = [b for k, b in shared if k == 4]
    check('old Off does not cut the inversion', len(start) == 2 and
          any(k == 5 and b >= start[1] + 165 for k, b in shared) and
          not any(k == 5 and start[1] < b < start[1] + 165 for k, b in shared), events)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
    # Stress the deferred-release path during Stop. The fourth Off passes through.
    v.call_fn(d.vfn(second, 8), second, 0)
    v.mu.mem_write(st + 39, bytes([v.mu.mem_read(st + 39, 1)[0] | 8]))
    chord(st, 60, 29, 240)
    events.clear()
    s.tap(BTN_PLAY, hold_ms=40, after_ms=150)
    defer = link_symbol(ppf, 'cfw_art_defer')
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    assert v.r32(jam) == v.r32(d.sel + 0x5c) and st == d.step(8, 0)
    invalid = [v.call_fn(defer, 0, 72, ptr) for ptr in (0, st + 1, d.step(9, 0), st + 64 * 42)]
    check('unknown, unaligned, other row and past the end', invalid == [0] * 4, invalid)
    ret = [v.call_fn(defer, 0, 72, st) for _ in range(4)]
    check('three deferred releases at most', ret == [1, 1, 1, 0], ret)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=210)
    check('Stop drains all deferred releases', sum(k == 5 and n == 72 for dev, k, n, _ in events
                                                    if dev == 'Jack') == 4, events)
    # jam_chord fields: notes[8] at 12, n at 20, style at 25.
    voiced = link_symbol(ppf, 'voiced')
    for style, notes, expected in [
            (29, [116, 127], [116, 127]), (30, [0, 11], [0, 11]),
            (29, [60, 67, 72], [60, 67, 72]), (30, [0, 12], [0, 12]),
            (31, [60], [60]), (32, [48, 60, 67], [48, 55, 60]),
            (29, [36, 40, 50, 60, 63, 67, 74, 76], [40, 48, 50, 60, 63, 67, 74, 76])]:
        v.mu.mem_write(SCRATCH + 12, bytes(notes))
        v.mu.mem_write(SCRATCH + 20, bytes([len(notes), 0, 0, 0, 0, style]))
        result = [v.call_fn(voiced, SCRATCH, i) for i in range(len(notes))]
        check('boundaries ' + str(notes), expected == result, result)
    print(f'{sum(results)}/{len(results)} passed')
    return all(results) and not v.stopped


if __name__ == '__main__':
    main(run)
