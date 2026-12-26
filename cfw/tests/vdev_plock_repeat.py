#!/usr/bin/env python3
"""A Rnd Repeat action on step 2 must not alter step 1's locked CC.

Channel 5 is a negative control. With --fixed, tracks 6 and 7 use fixed
Repeat types 6 and 7 instead of a draw. Check actual Jack packets for
each locked visit, even when no Repeat retrigger is audible. Count all
scheduled repeats separately from the eight grid visits per step.
"""

import sys
from collections import Counter

import boards
import hle
from trace_fill_order import hook_triggers
from unicorn.arm_const import UC_ARM_REG_R0 as R0
from unicorn.arm_const import UC_ARM_REG_R1 as R1
from unicorn.arm_const import UC_ARM_REG_R2 as R2
from vdev_jam import device, link_symbol, main
from vdev_menutree import cstr


def run(ppf, work):
    d = device(ppf, work)
    v, s = d.vp, d.s
    b = boards.of(v)
    steps = {}
    fixed = "--fixed" in sys.argv
    assert not (fixed and "--plain" in sys.argv)
    repeat = not fixed and "--plain" not in sys.argv
    assert cstr(v, v.r32(b.sym("fw_action_names2") + 5 * 4)) == "Rnd Repeat"
    for n in (4, 5, 6):
        track = 8 + n
        stream = v.r32(d.sel + b.SEL_PVIEW)
        row = v.call_fn(d.vfn(stream, 0), stream, track)
        v.call_fn(d.vfn(row, 0x28), row, 2)
        assert v.call_fn(d.vfn(row, b.TRACK_VT_LEN), row) == 2
        for i in (0, 1):
            q = d.step(track, i)
            assert not d.is_on(track, i)
            steps[q] = n, i
            v.call_fn(d.vfn(q, b.STEP_VT_SET_ON), q, 1)
            action = 5 if repeat and (n, i) == (5, 1) else 0
            for k, x in [
                (0, 80),
                (1, 12),
                (2, 40 + n + 40 * i),
                (6, 60 + n),
                (9, n),
                (10, 0),
                (18, 0),
                (19, action),
            ]:
                v.call_fn(d.vfn(q, b.STEP_VT_SET_PARAM), q, k, x)
                assert d.param(track, i, k) == x
            if fixed and i and n in (5, 6):
                for k, x in [(16, n + 1), (17, 4)]:
                    v.call_fn(d.vfn(q, b.STEP_VT_SET_PARAM), q, k, x)
                    assert d.param(track, i, k) == x
            extra = bytes([0, 0, 0, 1 - i, 0, 0, 0, 0])
            v.mu.mem_write(d.out_word, extra)
            v.call_fn(link_symbol(ppf, "cfw_cx_put"), q, d.out_word)
            v.mu.mem_write(d.out_word, bytes(8))
            v.call_fn(link_symbol(ppf, "cfw_cx_get"), q, d.out_word)
            assert bytes(v.mu.mem_read(d.out_word, 8)) == extra

    def saved():
        return [bytes(v.mu.mem_read(q, b.BUF_STEP_SIZE)) for q in steps]

    visits, current, notes = [], {}, Counter()

    def trigger(cpu, site, caller):
        q = cpu.mu.reg_read(R0)
        if q not in steps:  # Empty tracks also reach the trigger hook.
            return
        n, i = steps[q]
        event = (v.audio_blocks, site, n, i, [], [])
        visits.append(event)
        current[n] = event

    # Observe the selector at entry, before the filter send can clear it.
    # A run without exposure would pass the CC check even on the broken build.
    effects = {}

    def lock(cpu):
        n, i = steps[cpu.mu.reg_read(R1)]
        key = (v.audio_blocks, n)
        assert not i and key not in effects
        data = cpu.mu.reg_read(R2)
        assert data
        effects[key] = cpu.mu.mem_read(data + 1, 1)[0]  # PLAY_REPEAT_EFFECT

    def jack(cpu):
        msg = cpu.mu.mem_read(cpu.mu.reg_read(R1), 8)
        kind, ch, p, x = msg[0], msg[4], msg[6], msg[7]
        if kind == 6 and p == 74:
            current[ch][4].append(x)
        if kind in (4, 5):
            if kind == 4 and x:
                current[ch][5].append(p)
                notes[ch, p] += 1
            else:
                notes[ch, p] -= 1
                assert notes[ch, p] >= 0

    before = saved()
    hook_triggers(v, ppf, trigger, require_split=True)
    v.hook_addr(link_symbol(ppf, "cfw_mod_lock") & ~1, lock)
    v.hook_addr(b.code("fw_midi_jack"), jack)
    v.mu.ctl_flush_tb()
    hle.enable_audio(v)
    s.run_ms(40)
    assert not visits
    s.tap(b.BTN_PLAY, hold_ms=30, after_ms=1936)
    s.tap(b.BTN_PLAY, hold_ms=32, after_ms=110)
    assert not v.stopped and saved() == before and not any(notes.values())
    counts = Counter()
    drift = []
    ramps = Counter()
    for event in visits:
        block, tag, n, i, cc, on = event
        print(event)
        if tag == "repeat":
            assert i and ((repeat and n == 5) or (fixed and n in (5, 6)))
            continue
        assert tag == "grid"
        counts[n, i] += 1
        if not i:
            effect = effects.pop((block, n))
            if effect in (9, 10):
                ramps[n, effect] += 1
            assert not on and len(cc) == 1
            if cc != [40 + n]:
                drift.append(event)
        else:
            assert on == [60 + n] and len(cc) == 1
    assert counts == Counter({pair: 8 for pair in steps.values()})
    assert not effects
    print("Filter ramps at lock entry", sorted(ramps.items()))
    if fixed:
        assert set(ramps) == {(5, 9), (6, 10)}, ramps
    elif repeat:
        assert {n for n, _ in ramps} == {5}, ramps
    else:
        assert not ramps, ramps
    assert not drift, drift
    print("PASS 24 silent locks, exact filter on Jack, notes paired and steps unchanged")
    return True


if __name__ == "__main__":
    main(run)
