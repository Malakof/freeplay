#!/usr/bin/env python3
"""J9. Gesture, compatibility with existing steps, Jack and Play+ synth."""
from collections import Counter
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_midifx import BTN_SHIFT, BTN_PLAY, STOCK_HANDLER, PLAY
from vdev_length import jack_track
from vdev_jam import main, link_symbol
import hle


def setup(ppf, work):
    d = jack_track(ppf, work)
    s, vp, results = d.s, d.vp, []
    st = d.step(8, 0)
    art = link_symbol(ppf, 'cfw_art_of')
    events = []

    def check(title, ok, info=None):
        results.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + title, '' if ok else info, flush=True)

    def put(param, val):
        vp.call_fn(d.vfn(st, 0x10), st, param, val)

    def edit(delta, shot=None):
        vp.inputs.pad(0, 0, 0)
        s.run_ms(110)
        vp.inputs.button(BTN_SHIFT, 0)
        s.run_ms(90)
        s.knob(7, delta, after_ms=150)
        if shot:
            s.shot(str(work / shot))
        vp.inputs.button(BTN_SHIFT, 1)
        s.run_ms(80)
        vp.inputs.pad(0, 0, 1)
        s.run_ms(130)

    def listen(cpu, dest):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5):
            events.append((dest, 4 if m[0] == 4 and m[7] else 5, m[6], cpu.audio_blocks))

    put(6, 60)
    put(1, 240)
    put(10, 3)
    check('old step is untouched', vp.call_fn(art, st) == 0)
    vp.hook_addr(STOCK_HANDLER, lambda cpu: listen(cpu, 'Jack'))
    if not PLAY:
        vp.hook_addr(0x600ddf44, lambda cpu: listen(cpu, 'Synth'))
    hle.enable_audio(vp)
    return d, st, art, results, events, check, put, edit


def run(ppf, work):
    d, st, art, results, events, check, put, edit = setup(ppf, work)
    s, vp = d.s, d.vp

    def play(label, dest, style):
        events.clear()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=640)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
        on = [(n, b) for dev, k, n, b in events if k == 4 and dev == dest]
        off = [n for dev, k, n, b in events if k == 5 and dev == dest]
        pitches = [n for n, b in on]
        check(label + ' chord notes', len(on) >= 3 and len(set(pitches)) >= 3, events[:12])
        check(label + ' timing', len(on) >= 3 and
              (on[0][1] == on[2][1] if style == 0 else on[0][1] < on[1][1] < on[2][1]), on)
        check(label + ' releases', bool(on) and not (Counter(pitches) - Counter(off)), (on, off))

    play('plain', 'Jack', 0)
    edit(20, 'step-strum.png')
    check('Shift + Chord to Strum', vp.call_fn(art, st) == 20 and d.is_on(8, 0)
          and d.param(8, 0, 10) == 3, (d.param(8, 0, 11), d.param(8, 0, 10)))
    play('strum', 'Jack', 20)
    edit(-19, 'step-arp.png')
    check('step Up 1/16', vp.call_fn(art, st) == 1, d.param(8, 0, 11))
    play('Up', 'Jack', 1)
    if not PLAY:
        put(9, 32)
        play('internal Up', 'Synth', 1)
        put(9, 0)
    # Three identical long chords on consecutive steps. All input Offs must
    # reach the driver even if the corresponding arpeggio was replaced.
    second = d.step(8, 1)
    vp.mu.mem_write(second, bytes(vp.mu.mem_read(st, 42)))
    events.clear()
    vp.mu.mem_write(d.step(8, 2), bytes(vp.mu.mem_read(st, 42)))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=850)
    count = len(events)
    s.run_ms(250)
    check('gates finish before Stop', len(events) == count, events[count:])
    s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
    ons = [n for dev, k, n, _ in events if k == 4 and dev == 'Jack']
    offs = [n for dev, k, n, _ in events if k == 5 and dev == 'Jack']
    check('overlapping chords release all notes', len(ons) >= 4 and not (Counter(ons) - Counter(offs))
          and all(n in offs for n in (60, 64, 67)), (ons, offs))
    # Plain, different note between two identical long arpeggios. The old
    # chord's offs must not terminate the third step one half-beat early.
    vp.mu.mem_write(second + 20, bytes(2))
    vp.call_fn(d.vfn(second, 0x10), second, 10, 0)
    vp.call_fn(d.vfn(second, 0x10), second, 6, 62)
    events.clear()
    s.tap(BTN_PLAY, hold_ms=40, after_ms=830)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
    pitches = [n for dev, k, n, _ in events if k == 4 and dev == 'Jack']
    check('old offs survive the intervening plain step', 62 in pitches and
          len(pitches[pitches.index(62)+1:]) >= 4, events[:30])
    # Stock cuts a matching plain chord before triggering its replacement.
    # Replay both transitions through the real sequencer, including its Offs.
    tag = bytes(vp.mu.mem_read(st, 42))
    plain = bytearray(tag)
    plain[20:22] = b'\0\0'
    plain[39] &= ~8
    for label, sequence in [('plain, Up', [plain, tag]), ('Up, plain, Up', [tag, plain, tag])]:
        for c in range(3):
            dst = d.step(8, c)
            if c < len(sequence):
                vp.mu.mem_write(dst, bytes(sequence[c]))
            else:
                vp.call_fn(d.vfn(dst, 8), dst, 0)
        events.clear()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=830)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
        notes = [n for dev, k, n, _ in events if k == 4 and dev == 'Jack']
        offs = [n for dev, k, n, _ in events if k == 5 and dev == 'Jack']
        check(label + ' on identical pitches preserves all four arp attacks',
              notes[-4:] == [60, 64, 67, 60] and len(notes) >= 7 and
              not (Counter(notes) - Counter(offs)), events[:30])
    for c in (1, 2):
        step = d.step(8, c)
        vp.call_fn(d.vfn(step, 8), step, 0)
    edit(14)
    events.clear()
    s.tap(BTN_PLAY, hold_ms=40, after_ms=600)
    check('two octaves, includes upper root', any(k == 4 and n == 72 for dev, k, n, _ in events), events[:12])
    s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
    edit(-15)
    check('Off clears only the articulation lock', vp.call_fn(art, st) == 0 and d.param(8, 0, 11) is None
          and d.param(8, 0, 10) == 3 and d.is_on(8, 0))
    put(11, 0)
    vp.mu.mem_write(st + 20, bytes([20, 1]))
    check('foreign lock is ignored', vp.call_fn(art, st) == 0)
    edit(1)
    check('foreign lock is preserved', bytes(vp.mu.mem_read(st+20, 2)) == bytes([20, 1]))
    print(f'{sum(results)}/{len(results)} passed')
    return all(results)


if __name__ == '__main__':
    main(run)
