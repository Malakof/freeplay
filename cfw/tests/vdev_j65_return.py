#!/usr/bin/env python3
"""J65a. Shuffle then Vary with a multi-track refusal, using panel gestures.

Use a separate fresh VPLAY_DIR with the matching VPLAY_PROFILE. Inject a
synthetic sample only. Create the six hits and their notes on the panel.
"""

import json
import struct
import time
import boards
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP

from vdev_jam import main, device, link_symbol
from vdev_j65_pins import resident_sample, enable_audio, digest, expected_row, SAVE, SLC6
from vdev_slicer import BTN_BACK, BTN_BOT, BTN_CLICK, BTN_PERFORM, BTN_SHIFT, BTN_TOP, SE_KNOB, edges, equal
from vdev_menutree import cstr


def run(ppf, work):
    started = time.monotonic()
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)

    def mem(ptr, n):
        return bytes(v.mu.mem_read(ptr, n))

    def sym(name):
        return link_symbol(ppf, name)

    resident_sample(v, b, ppf)
    v.audio_lost = 0
    save = v.call_fn(sym('cfw_mod_save_data'))
    assert save
    hits = (0, 2, 4, 8, 12, 14)
    origin = (1, 2, 3, 4, 1, 2)
    rnd = d.ctrl + 0x160
    pushes, messages = [], []

    def step_field(k):
        return tuple(d.param(0, i, k) for i in hits)

    def state():
        base = v.r32(d.sel + b.SEL_PVIEW) + b.BUF_STEP0
        return (tuple(mem(base + t * b.BUF_TRACK_STRIDE, 64 * b.BUF_STEP_SIZE) for t in range(16)), mem(save, 2376))

    def event(stage, **kw):
        grid, settings = state()
        print(
            json.dumps(
                dict(
                    stage=stage,
                    virtual_ms=v.ms,
                    wall_s=round(time.monotonic() - started, 2),
                    notes=step_field(b.SP_NOTE),
                    edges=list(zip(step_field(b.SP_START), step_field(b.SP_END))),
                    pushes=pushes,
                    messages=messages,
                    tiles=d.tiles(),
                    frame=d.texts()[-6:],
                    lost=v.audio_lost,
                    blocks=getattr(v, 'audio_blocks', 0),
                    grid=digest(b''.join(grid)),
                    settings=digest(settings),
                    **kw,
                )
            )
        )
        assert not v.stopped

    def chord(k):
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(70)
        s.tap(k, hold_ms=50, after_ms=135)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(110)

    def selection(row, count):
        s.pad(row, 19, hold_ms=45, after_ms=125)
        pairs = v.r32(d.sel + 4)
        assert v.r32(pairs + 0x800) == count * 64
        raw = mem(pairs, count * 128)
        assert set(zip(raw[::2], raw[1::2])) == {(t, i) for t in range(count) for i in range(64)}

    def audition():
        v.w32((v.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        return tuple(v.call_fn(v.r32(v.r32(rnd)), rnd, d.step(0, i), b.SP_NOTE, n) for i, n in zip(hits, pitches))

    # The Note knob sets each next pitch. A fresh device uses slot zero.
    for j, i in enumerate(hits):
        if j:
            s.knob(1, 2, after_ms=110)
        s.pad(0, i, hold_ms=40, after_ms=100)
    s.tap(BTN_BACK, after_ms=155)
    pitches = step_field(b.SP_NOTE)
    assert len(set(pitches)) == 6 and None not in pitches, pitches
    assert tuple(i for i in range(64) if d.is_on(0, i)) == hits
    event('six-pads', slots=step_field(b.SP_SAMPLE))
    assert step_field(b.SP_SAMPLE)[0] == 0
    s.touch(SE_KNOB, after_ms=185)
    assert d.tiles() == ['START', 'END']
    v.inputs.button(BTN_SHIFT, 0)
    s.run_ms(70)
    s.tap(BTN_TOP, after_ms=90)
    s.turn(1, after_ms=130)
    v.inputs.button(BTN_SHIFT, 1)
    s.run_ms(75)
    s.tap(BTN_BACK, after_ms=155)
    assert d.tiles() == ['SLICES', 'CUT']
    s.turn(-4, after_ms=150)
    chord(BTN_BOT)
    s.tap(BTN_CLICK, after_ms=175)
    table = {i: edges(equal(4), i - 1) for i in range(1, 5)}
    event('A')
    assert tuple(zip(step_field(b.SP_START), step_field(b.SP_END))) == tuple(table[i] for i in origin)
    assert step_field(b.SP_NOTE) == pitches
    initial = state()
    enable_audio(v)

    def pushed(cpu):
        label = cpu.mu.reg_read(UC_ARM_REG_R1)
        pushes.append(mem(label, 16).split(b'\0')[0].decode('latin1') if label else '')

    v.hook_addr(b.code('fw_undo_push'), pushed)
    v.hook_addr(sym('cfw_toast'), lambda cpu: messages.append(cstr(cpu, cpu.mu.reg_read(UC_ARM_REG_R0))))
    chord(BTN_BOT)
    s.turn(3, after_ms=180)
    v.inputs.button(BTN_BOT, 0)
    s.run_ms(85)
    s.pad(0, 2, hold_ms=45, after_ms=75)
    v.inputs.button(BTN_BOT, 1)
    s.run_ms(145)
    slot = v.call_fn(sym('cfw_pages_slot'), 3, 0)
    addr = v.r32(slot)
    end = addr + (912 if 'plus' in v.profile['name'] else 664)
    assert v.r32(addr) == SLC6 and not addr % 8
    assert mem(end - 10, 10) == struct.pack('<BBQ', 1, 0, 2)
    assert not pushes and state() == initial and d.tiles() == ['REROLL', 'PLACE']
    plan = tuple(mem(end - 84, 64)[i] for i in hits)
    event('pin', assignment=plan)
    assert plan != origin and sorted(plan) == sorted(origin) and plan[1] == plan[5] == 2
    s.tap(BTN_CLICK, after_ms=185)
    s.tap(BTN_BACK, after_ms=165)
    expected_edges = tuple(table[i] for i in plan)
    mid = state()
    event('B')
    assert pushes == ['Shuffle'] and mid != initial and mid[1] == initial[1]
    assert mid[0][1:] == initial[0][1:] and step_field(b.SP_NOTE) == pitches
    assert tuple(zip(step_field(b.SP_START), step_field(b.SP_END))) == expected_edges
    assert mid[0][0] == expected_row(initial[0][0], hits, bounds=expected_edges)
    selection(0, 1)
    s.touch(9, after_ms=165)
    s.tap(BTN_BOT, after_ms=100)
    s.knob(9, 40, after_ms=180)
    s.tap(BTN_TOP, after_ms=100)
    s.knob(9, 100, after_ms=180)
    proposal = audition()
    seed = v.r32(rnd + 16)
    event('preview', proposal=proposal, seed=seed)
    assert set(proposal) <= set(pitches) and proposal != pitches and state() == mid
    # A second track invalidates Vary. Remove it and dose again.
    selection(1, 2)
    event('refusal', dose=v.r32(rnd + 48), seed=v.r32(rnd + 16), effective=audition())
    assert not v.r32(rnd + 48) and v.r32(rnd + 16) == seed and audition() == pitches
    assert messages == ['Select one track'] and pushes == ['Shuffle'] and state() == mid
    selection(1, 1)
    s.knob(9, 100, after_ms=210)
    assert v.r32(rnd + 16) == seed and audition() == proposal and state() == mid
    s.tap(SAVE, after_ms=225)
    s.tap(BTN_BACK, after_ms=155)
    event('C')
    final = state()
    assert pushes == ['Shuffle', 'Randomize'] and step_field(b.SP_NOTE) == proposal
    assert tuple(zip(step_field(b.SP_START), step_field(b.SP_END))) == expected_edges
    assert final[1] == mid[1] and mid[0][1:] == final[0][1:] and final != mid
    assert final[0][0] == expected_row(mid[0][0], hits, notes=proposal)
    assert d.tiles() == ['LFO', 'SAMPLE'] and not d.menu_is_open()
    for key, name, target in [
        (BTN_BACK, 'undo-Vary', mid),
        (BTN_BACK, 'undo-Shuffle', initial),
        (BTN_PERFORM, 'redo-Shuffle', mid),
        (BTN_PERFORM, 'redo-Vary', final),
    ]:
        chord(key)
        event(name)
        assert state() == target, name
    assert v.audio_blocks > 0
    print('PASS Shuffle then Vary, selection refusal, two Undo and two Redo')
    return not v.stopped


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(run)
