#!/usr/bin/env python3
"""J20 live On Fill. Add --mirror for J21 to combine it with Hits Mirror.
Run separately with --follow on J22 to cover Follow and Fill Follow.
Use --stack to compare a manual Fill Stack and its release with the base.
Use --stale to model a changed source at the next Fill press (J20+).

Use a separate VPLAY_DIR for each profile and image. Only the source steps
and Echo preset are fixtures. The panel and sequencer run with audio IRQs.
"""
import argparse
from collections import Counter

from unicorn.arm_const import UC_ARM_REG_R1
from vdev_jam import main, link_symbol
from vdev_length import jack_track, JACK
from vdev_midifx import BTN_SHIFT, BTN_PLAY
from vdev_options import open_jam, set_row
import flows
import hle


def run(ppf, work, mirror, follow, stale, stack=False):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    first, resume = d.step(8, 0), d.step(8, 11)
    echo = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data')) + 588
    led = link_symbol(ppf, 'cfw_pulse_led')
    source = link_symbol(ppf, 'cfw_pulse_source')
    events, faults = [], []
    for name in ('cfw_fault', 'cfw_boot_display'):
        v.hook_addr(link_symbol(ppf, name) & ~1, lambda cpu, label=name: faults.append(label))

    def step(addr, param, value):
        v.call_fn(d.vfn(addr, 0x10), addr, param, value)

    def pattern():
        return bytes(v.mu.mem_read(first, 42 * 64))

    def shift(held):
        v.inputs.button(BTN_SHIFT, int(not held))
        s.run_ms(65)

    def turn(knob, delta):
        shift(True)
        v.inputs.touch(knob, 0)
        s.run_ms(65)
        s.knob(knob, delta, after_ms=130)
        v.inputs.touch(knob, 1)
        s.run_ms(65)
        shift(False)

    def select():
        if v.r32(d.sel + 12) != 256:
            s.pad(0, 19, hold_ms=40, after_ms=180)
        assert v.r32(d.sel + 12) == 256

    def hold():
        shift(True)
        v.inputs.touch(4, 0)
        s.run_ms(65)
        shift(False)

    def release():
        v.inputs.touch(4, 1)
        s.run_ms(65)

    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5):
            events.append((cpu.audio_blocks, pkt[4], 4 if pkt[0] == 4 and pkt[7] else 5, pkt[6], pkt[7]))

    def play():
        events.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=100)

    def stop(label, expected, strum=False):
        before = len(events)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=250)
        print(label, events, flush=True)
        assert not v.stopped and not faults and len(events) == before, (v.stopped, faults, events)
        ons = [(b, p, vel) for b, _, k, p, vel in events if k == 4]
        assert [(p, vel) for _, p, vel in ons] == expected, ons
        active, offs = {}, Counter()
        for b, ch, k, p, _ in events:
            assert ch == 0
            if k == 4:
                assert p not in active
                active[p] = b
            else:
                # Strum releases both the input chord and the articulated voices.
                offs[p] += 1
                assert p in active or (strum and offs[p] % 2 == 0), events
                if p in active:
                    assert b > active.pop(p)
        assert not active
        if strum:
            assert offs == Counter(p for _, p, _ in ons for _ in range(2))
        return [b for b, _, _ in ons]

    def note(i, held, pitch=60, velocity=80):
        if mirror:
            sign = -1 if held else 1
            pitch += sign * (0, 1, 2, -1, 0)[i % 5]
            velocity += sign * (24, -12, 0)[i % 3]
        return pitch, velocity

    def timing(blocks, slots):
        # The very first attack can start a few audio blocks late on Play.
        assert len(blocks) == len(slots)
        for i in range(1, len(slots)):
            gap = (slots[i] - slots[i - 1]) * 44100 / (8 * 128)
            assert abs(blocks[i] - blocks[i - 1] - gap) <= (4 if i == 1 else 2), blocks

    def positions():
        return [i for i in range(16) if v.call_fn(source, d.step(8, i)) == first]

    v.hook_addr(JACK, listen)
    if stale:
        open_jam(d)
        set_row(d, 'Pulse Tools', 2)
        flows.close_menu(s)
        select()
        for case in ('lock', 'no note'):
            turn(10, 3)
            assert v.call_fn(led, 8, 4)
            held_source = pattern()[:42]
            # Model an Undo changing the source behind a prepared rhythm.
            # No pad event to tell the preview its source has changed.
            if case == 'lock':
                v.mu.mem_write(first + 41, bytes([held_source[41] | 0x10]))  # MASK_CXTL
            else:
                step(first, 6, 0)
                assert d.param(8, 0, 6) < 12
            assert d.is_on(8, 0)
            before = pattern()
            hold()
            dest = d.step(8, 4)
            mapped = v.call_fn(source, dest)
            active = bool(v.call_fn(led, 8, 4))
            print(case, 'source', hex(first), 'destination', hex(dest),
                  'mapped', hex(mapped), 'preview', active, flush=True)
            assert mapped == dest and not active, 'protected source was reused or preview remained active'
            release()
            assert pattern() == before and not faults and not v.stopped
            v.mu.mem_write(first, held_source)
        print('PASS stale lock and invalid MIDI sources cancel preview without writing')
        return True

    if follow:
        for index, pitch, velocity in ((0, 60, 80), (4, 64, 75), (8, 67, 94)):
            addr = d.step(8, index)
            if index:
                v.mu.mem_write(addr, pattern()[:42])
            for param, value in ((6, pitch), (0, velocity), (1, 24)):
                step(addr, param, value)
        c, e, g = (60, 80), (64, 75), (67, 94)
        before = pattern()
        open_jam(d)
        set_row(d, 'Pulse Tools', 3)
        s.shot(str(work / 'follow.png'))
        flows.close_menu(s)
        select()
        turn(10, 3)
        hle.enable_audio(v)
        play()
        s.run_ms(1770)
        timing(stop('Follow', [c, c, e, g, g, g]), [0, 3, 6, 8, 11, 14])
        # A pinned E remains audible but may no longer seed the new step after it.
        turn(12, 4)
        turn(13, 1)
        turn(11, 1)
        play()
        s.run_ms(1770)
        timing(stop('Pinned source', [c, e, c, g, g, g]), [1, 4, 5, 8, 11, 14])
        turn(14, -1)
        assert pattern() == before

        # No earlier playable step. E is the first free seed, even before step 5.
        v.call_fn(d.vfn(first, 8), first, 0)
        before = pattern()
        open_jam(d)
        set_row(d, 'Pulse Tools', 1)
        s.shot(str(work / 'fill-follow.png'))
        flows.close_menu(s)
        select()
        turn(10, 4)
        hold()
        play()
        s.run_ms(295)
        release()
        s.run_ms(1100)
        timing(stop('Fill Follow and release', [e, e, e, g]), [0, 3, 4, 8])
        turn(14, -1)
        assert pattern() == before
        print('PASS Follow, protected source, Fill Follow, first free source, release')
        return not v.stopped

    if stack:
        for param, value in ((6, 60), (0, 80), (1, 24)):
            step(first, param, value)
        before = pattern()
        open_jam(d)
        set_row(d, 'Pulse Tools', 6)
        assert 'Fill Stack' in d.texts()[-16:]
        s.shot(str(work / 'fill-stack.png'))
        flows.close_menu(s)
        select()
        turn(10, 4)
        assert positions() == [0]
        hold()
        assert positions() == [0, 2, 4, 8, 12]
        hle.enable_audio(v)
        play()
        s.run_ms(1100)
        release()
        assert positions() == [0]
        s.run_ms(560)
        blocks = stop('Fill Stack and release', [(60, 80)] * 4)
        timing(blocks, [0, 2, 4, 8])
        assert pattern() == before
        turn(14, -1)
        hold()
        assert positions() == [0] and not v.call_fn(led, 8, 0)
        release()
        assert pattern() == before
        print('PASS manual Fill Stack, release before the fifth attack, cancel')
        return not v.stopped

    # A quiet, distinct note on step 12 must come back one step after release.
    for param, value in ((6, 60), (0, 80), (1, 96)):
        step(first, param, value)
    v.mu.mem_write(resume, pattern()[:42])
    for param, value in ((6, 65), (0, 75), (1, 24)):
        step(resume, param, value)
    before = pattern()
    open_jam(d)
    if mirror:
        set_row(d, 'Line', 1)
        set_row(d, 'Advance', 2)
        set_row(d, 'Groove', 1)
        set_row(d, 'Phrase', 1)
        s.shot(str(work / 'hits-mirror.png'))
    set_row(d, 'Pulse Tools', 2)
    print('Jam', d.texts()[-16:], flush=True)
    s.shot(str(work / 'on-fill.png'))
    flows.close_menu(s)
    select()
    turn(10, 3)
    assert v.call_fn(led, 8, 4)
    assert v.call_fn(source, d.step(8, 4)) == d.step(8, 4), 'preview leaked before Fill'
    hle.enable_audio(v)
    play()
    hold()
    s.run_ms(990)  # 1320 ms from Play, while the fourth note is sounding
    release()
    s.run_ms(440)
    blocks = stop('Fill and release', [note(0, False)] + [note(i, True) for i in (1, 2, 3)] +
                  [note(4, False, 65, 75)])
    timing(blocks, [0, 4, 7, 10, 11])
    off = next(b for b, _, k, p, _ in events if k == 5 and p == note(3, True)[0] and b > blocks[3])
    assert abs(off - blocks[3] - 96 * 44100 / (480 * 128)) <= 2
    assert pattern() == before

    # One +12 echo after 1/16. Lift Chance between the copied attack and its echo.
    old_echo = v.r32(echo)
    v.w32(echo, 0x98000002)
    play()
    hold()
    s.run_ms(235)
    release()
    s.run_ms(160)
    expected = []
    for p, vel in (note(0, False), note(1, True)):
        expected.extend([(p, vel), (p + 12, vel)])
    blocks = stop('Echo tail', expected)
    for i in (0, 2):
        assert abs(blocks[i + 1] - blocks[i] - 43) <= 1
    v.w32(echo, old_echo)
    assert pattern() == before
    turn(14, -1)
    assert not v.call_fn(led, 8, 4) and pattern() == before

    # A gate longer than four steps must outlive the gesture that created it.
    v.call_fn(d.vfn(resume, 8), resume, 0)
    step(first, 1, 264)
    before = pattern()
    turn(10, 1)
    hold()
    play()
    s.run_ms(935)
    release()
    s.run_ms(550)
    blocks = stop('Long gate', [note(0, True), note(1, True)])
    timing(blocks, [0, 8])
    assert abs(events[-1][0] - blocks[1] - 264 * 44100 / (480 * 128)) <= 2
    turn(14, -1)
    assert pattern() == before

    # Pin a chord and a rest, rotate and lift Chance in the second Strum.
    step(first, 1, 96)
    step(first, 10, 3)  # major triad
    v.inputs.pad(0, 0, 0)
    s.run_ms(110)
    turn(7, 20)
    v.inputs.pad(0, 0, 1)
    s.run_ms(130)
    assert v.call_fn(link_symbol(ppf, 'cfw_art_of'), first) == 20
    select()
    before = pattern()
    turn(13, 1)
    turn(12, 1)
    turn(13, 1)
    turn(10, 3)
    turn(11, 1)
    hold()
    assert positions() == [0, 3, 8, 13], positions()
    play()
    s.run_ms(280)
    release()
    s.run_ms(700)
    chord = []
    for i in (0, 1):
        p, vel = note(i, True)
        chord.extend((p + delta, vel) for delta in (0, 4, 7))
    blocks = stop('Pinned hit and rest, rotated Strum', chord, strum=True)
    for i in (0, 3):
        assert blocks[i] < blocks[i + 1] < blocks[i + 2]
    assert positions() == [0] and pattern() == before
    turn(14, -1)

    # No Fill on the source must also suppress every copy in a held Fill.
    v.inputs.pad(0, 0, 0)
    s.run_ms(90)
    turn(4, 4)
    v.inputs.pad(0, 0, 1)
    s.run_ms(130)
    assert v.call_fn(link_symbol(ppf, 'cfw_gate_of'), first) == 4
    select()
    before = pattern()
    turn(10, 3)
    hold()
    play()
    s.run_ms(550)
    stop('No Fill', [])
    release()
    play()
    s.run_ms(560)
    p, vel = note(0, False)
    stop('No Fill after release', [(p + i, vel) for i in (0, 4, 7)], strum=True)
    assert pattern() == before
    print('PASS On Fill, resume, Echo, long gate, rotated Strum, No Fill', '+ Hits Mirror' if mirror else '')
    return not v.stopped


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ppf')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--mirror', action='store_true')
    mode.add_argument('--follow', action='store_true')
    mode.add_argument('--stale', action='store_true')
    mode.add_argument('--stack', action='store_true')
    args = parser.parse_args()
    if not __debug__:
        parser.error('assertions require Python without -O')
    main(lambda _, work: run(args.ppf, work, args.mirror, args.follow, args.stale, args.stack))
