#!/usr/bin/env python3
"""J52a. Count physical visits alongside the emulated Jack driver.

Use one private boot clone per run. Default tests stride, filter and Repeat.
--panel drives Menu > Jam, --limits checks bounds and target selection,
--phrase checks the order of the walks, --root checks filter and tonic,
--last repeats the last step just before a silent first step.
"""
from collections import Counter
import sys
import boards
import flows
import hle
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_cycles_grid import CYCLES, STYLES, TURNS
from vdev_jam import main, link_symbol
from vdev_length import jack_track, JACK
from vdev_line_periods import LINE
from vdev_midifx import BTN_PLAY
from vdev_options import open_jam, set_row
from vdev_scale import TSC, NAMES


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    ms = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    filt = v.r32(v.profile['app'] + b.APP_PATMGR + b.PM_PROJECT) + b.PROJ_SCALE_FILTER
    major = next(i for i in range(39) if bytes(v.mu.mem_read(v.r32(NAMES + 4*i), 5)).lower() == b'major')
    tr = v.call_fn(d.vfn(v.r32(jam), 0), v.r32(jam), 8)
    v.call_fn(d.vfn(tr, 0x28), tr, 2)
    assert v.call_fn(d.vfn(tr, b.TRACK_VT_LEN), tr) == 2
    v.mu.mem_write(ms + TSC + 8, bytes([major + 1]))
    v.mu.mem_write(ms + TSC + 16 + 8, bytes([1]))
    v.mu.mem_write(filt, bytes([0]))
    st = d.step(8, 0)
    for k, x in [(0, 80), (1, 24), (6, 60), (9, 0), (10, 0)]:
        v.call_fn(d.vfn(st, 16), st, k, x)
    assert v.r32(jam + LINE) == v.r32(jam + CYCLES) == 0
    assert not any(v.r32(jam + STYLES + 4*i) for i in range(4))
    if '--panel' in sys.argv:
        open_jam(d)
        set_row(d, 'Cycles', 1)
        set_row(d, 'Cycle 2', 9)
        set_row(d, 'Cycle 4', 10)
        s.run_ms(1630)
        s.shot(str(work / 'degrees.png'))
        print('Menu', d.texts()[-24:])
        assert v.r32(jam + CYCLES) == 1
        assert [v.r32(jam + STYLES + 4*i) for i in range(4)] == [0, 9, 0, 10]
        flows.close_menu(s)
    else:
        v.w32(jam + CYCLES, 1)
    events = []

    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5) and pkt[4] == 0:
            events.append((pkt[6], pkt[7] if pkt[0] == 4 else 0, cpu.audio_blocks,
                           cpu.mu.mem_read(jam + TURNS, 1)[0]))

    v.hook_addr(JACK, listen)
    hle.enable_audio(v)

    def play(label, expected, repeat=False):
        before = bytes(v.mu.mem_read(st, 64*b.BUF_STEP_SIZE))
        events.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=1250 if '--last' in sys.argv else 1150)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=180)
        print(label, events)
        assert not v.stopped and bytes(v.mu.mem_read(st, len(before))) == before
        on = [(n, turn) for n, vel, t, turn in events if vel]
        assert Counter(n for n, turn in on) == Counter(n for n, vel, t, turn in events if not vel)
        assert all(vel in (80, 0) for n, vel, t, turn in events)
        want = [(n, (i % 4) + 1) for i, n in enumerate(expected)]
        if repeat:
            want = [item for item in want for _ in range(3)]
        assert on == want, (on, want)
        assert len(events) == 2 * len(want)
        for start, end in zip(events[::2], events[1::2]):
            assert start[1] and not end[1] and start[0] == end[0] and end[2] > start[2]
            if not repeat:
                assert abs(end[2] - start[2] - 17) <= 2

    def styles(*values):
        for i, val in enumerate(values):
            v.w32(jam + STYLES + 4*i, val)

    simple = [60, 62, 60, 59, 60]
    if '--panel' in sys.argv:
        play('panel', simple)
    elif '--root' in sys.argv:
        # The degree walks from the stored pitch. Only then does the
        # playback filter snap Base and unmodified pitches upwards.
        v.mu.mem_write(filt, bytes([1]))
        v.call_fn(d.vfn(st, 16), st, 6, 61)
        styles(0, 9, 11, 10)
        play('C major Base Up1 Up2 Down1', [62, 62, 64, 60, 62])
        v.mu.mem_write(ms + TSC + 16 + 8, bytes([3]))  # D, track override
        v.call_fn(d.vfn(st, 16), st, 6, 62)
        styles(0, 0, 0, 0)
        open_jam(d)
        set_row(d, 'Cycle 2', 11)
        set_row(d, 'Cycle 4', 12)
        s.run_ms(1630)
        assert 'Up 2' in d.texts() and 'Down 2' in d.texts()
        assert [v.r32(jam + STYLES + 4*i) for i in range(4)] == [0, 11, 0, 12]
        flows.close_menu(s)
        play('D major Base Up2 Base Down2', [62, 66, 62, 59, 62])
        styles(9, 10, 11, 12)
        play('D major Up1 Down1 Up2 Down2', [64, 61, 66, 59, 64])
    elif '--last' in sys.argv:
        # Last-step repeat leaves no empty step before the next physical visit.
        last = d.step(8, 1)
        v.mu.mem_write(last, bytes(v.mu.mem_read(st, b.BUF_STEP_SIZE)))
        v.call_fn(d.vfn(st, 8), st, 0)
        for key in (16, 17):
            v.call_fn(d.vfn(last, 16), last, key, 1)
        styles(9, 10, 11, 12)
        play('last step repeat', [62, 59, 64, 57, 62], repeat=True)
    elif '--limits' in sys.argv:
        styles(9, 10, 11, 12)
        for n, want in [(12, [14, 12, 16, 12, 14]), (127, [127, 125, 127, 124, 127])]:
            v.call_fn(d.vfn(st, 16), st, 6, n)
            play('bound '+str(n), want)
        v.w32(jam + CYCLES, 2)
        play('different target', [127]*5)
    elif '--phrase' in sys.argv:
        # Keep Phrase on Grid. A silent first step, note on step 2 of Fall 3
        # gives a constant -1. At 125, +2 would cross 127, so stay then step down.
        v.mu.mem_write(d.step(8, 1), bytes(v.mu.mem_read(st, b.BUF_STEP_SIZE)))
        v.call_fn(d.vfn(d.step(8, 1), 16), d.step(8, 1), 6, 125)
        v.call_fn(d.vfn(st, 8), st, 0)
        v.w32(jam + LINE, 1)
        v.w32(jam + LINE + 12, 2)
        styles(11, 11, 11, 11)
        play('degree then phrase', [124]*5)
        # 61 -1 then +1 must yield 62. Combining the offsets would give 61.
        v.call_fn(d.vfn(d.step(8, 1), 16), d.step(8, 1), 6, 61)
        v.w32(jam + LINE + 12, 1)  # Rise 5, Grid step 2 = +1
        styles(10, 10, 10, 10)
        play('off scale, two walks', [62]*5)
    else:
        styles(0, 9, 0, 10)
        play('basic', simple)
        styles(11, 12, 9, 10)
        play('four degrees', [64, 57, 62, 59, 64])
        v.mu.mem_write(filt, bytes([1]))
        v.call_fn(d.vfn(st, 16), st, 6, 61)
        styles(0, 9, 11, 10)
        play('C major Base Up1 Up2 Down1', [62, 62, 64, 60, 62])
        styles(11, 12, 9, 10)
        v.call_fn(d.vfn(st, 16), st, 6, 60)
        for key in (16, 17):
            v.call_fn(d.vfn(st, 16), st, key, 1)
        play('repeat', [64, 57, 62, 59, 64], repeat=True)
    print('PASS pitch, releases, phase and unmodified steps')
    return True


if __name__ == '__main__':
    main(run)
