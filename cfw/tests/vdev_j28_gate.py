#!/usr/bin/env python3
"""J28a. Check the real Perform card and Jack Note Off times in vplay.

Use one fresh clone of the matching boot snapshot per invocation. Pass
--control on an earlier C02 image without the gate. Four rows share one Jack channel.
Two have pre-shortened notes for simultaneous timing comparisons. All gestures use the panel input listener.
"""
import hashlib
import json
import sys
from pathlib import Path

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_jam import main, link_symbol
from vdev_length import jack_track, JACK
from vdev_cycles_grid import CYCLES, STYLES

HOLD, DOWN, ATTACK = 4056, 4057, 4059


def run(ppf, work):
    assert __debug__
    control = '--control' in sys.argv
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    ui = v.r32(d.listener + b.LISTENER_UI)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    settings = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert jam and settings
    press, release = b.IN_PRESS, b.IN_RELEASE
    top, bottom, shift = b.BTN_TOP, b.BTN_BOT, b.BTN_SHIFT
    events, pushes, checks = [], [], []
    v.audio_lost = 0

    def mem(p, size):
        return bytes(v.mu.mem_read(p, size))

    def byte(p):
        return mem(p, 1)[0]

    def picture():
        start = v.r32(d.sel + b.SEL_PVIEW) + b.BUF_STEP0
        return (b''.join(mem(start + row*b.BUF_TRACK_STRIDE, 64*b.BUF_STEP_SIZE) for row in range(16)),
                mem(settings, 2376))

    def selected():
        q = v.r32(d.sel + b.SEL_PAIRS)
        n = v.r32(q + b.PAIRS_COUNT)
        rows = v.r32(d.sel + b.SEL_TRACKS)
        assert n <= 1024
        expected = {(t, i) for t in range(16) if rows & (1 << t) for i in range(64)}
        raw = mem(q, 2*n)
        assert n == len(expected) and set(zip(raw[::2], raw[1::2])) == expected
        return rows

    def key(k, edge, ms=75):
        v.inputs.button(k, edge)
        s.run_ms(ms)

    def select(r):
        s.pad(r, 19, hold_ms=45, after_ms=95)

    def check(label, hold=0, down=None, rows=256, card=True):
        if down is None:
            down = int(bool(hold))
        grid, mod = picture()
        current = v.r32(ui + d.ui_cur)
        row = dict(stage=label, ms=v.ms, selected=selected(), card=current == v.r32(ui + b.UI_PERF_SCREEN),
                   hold=byte(jam + HOLD), down=byte(jam + DOWN), current=hex(current),
                   blocks=getattr(v, 'audio_blocks', 0), lost=v.audio_lost, messages=d.texts()[-6:],
                   grid=hashlib.sha256(grid).hexdigest(), settings=hashlib.sha256(mod).hexdigest())
        if not control:
            row['ready'] = v.call_fn(link_symbol(ppf, 'cfw_gate_page'))
        print(json.dumps(row))
        checks.append(row)
        assert not v.stopped and (grid, mod) == base and not pushes, (label, pushes)
        assert (row['hold'], row['down']) == ((0, 0) if control else (hold, down)), row
        if card is not None:
            assert row['card'] == card
        if rows is not None:
            assert row['selected'] == rows
        return row

    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5) and pkt[4] == 0:
            events.append((pkt[6], pkt[7] if pkt[0] == 4 else 0, cpu.audio_blocks,
                           byte(jam + 71), byte(jam + ATTACK)))

    # Sample the resolved value returned to the scheduler independently
    # of the eventual Jack timing. Several lookups can serve one attack.
    resolved = set()
    seen = None

    def before_cycle(cpu):
        nonlocal seen
        source = byte(jam + 71)
        seen = source if source and cpu.mu.reg_read(UC_ARM_REG_R0) == 1 else None

    def after_cycle(cpu):
        if seen:
            resolved.add((cpu.audio_blocks, seen, cpu.mu.reg_read(UC_ARM_REG_R0)))

    def durations(notes):
        values = {}
        print('Resolved', sorted(resolved), 'Jack', events)
        for pitch, source, expected in notes:
            line = [r for r in events if r[0] == pitch]
            assert len(line) == 2 and line[0][1] == 80 and not line[1][1] and line[0][3] == source, events
            delta = line[1][2] - line[0][2]
            target = expected * 44100 / (240 * 2 * 128)
            assert (line[0][2], source, expected) in resolved, (line, expected, resolved)
            # Jack works in blocks. Compare equal-length notes sounding at
            # the same instant, including the stock, pre-shortened fixtures.
            assert abs(delta - target) <= 3, (pitch, delta, target)
            key = line[0][2], expected
            assert values.setdefault(key, delta) == delta, (key, values, delta)
        assert len(events) == 2 * len(notes), events
        print('Jack', values)
        events.clear()
        resolved.clear()

    # Fixed data only. Keep the four notes far enough apart for distinct
    # releases even without any reduction. No panel or gate state is injected.
    template = mem(d.step(8, 0), b.BUF_STEP_SIZE)
    plain = (135,) * 4
    expected = (135, 67, 33, 135)
    short = (67, 33, 135, 135)
    for t, pitch, lengths in ((8, 60, plain), (9, 70, plain), (10, 80, expected), (11, 90, short)):
        for i in range(4):
            step = d.step(t, i * 4)
            v.mu.mem_write(step, template)
            for k, value in ((0, 80), (1, lengths[i]), (6, pitch + i)):
                v.call_fn(d.vfn(step, 0x10), step, k, value)
            assert d.param(t, i * 4, 1) == lengths[i]
    s.tap(b.BTN_BACK, after_ms=185)
    s.tap(b.BTN_PERFORM, after_ms=160)
    assert v.r32(d.ctrl + b.CTRL_MODE) == v.r32(d.ctrl + b.CTRL_MODE + 0x24)
    assert selected() == 0
    base = picture()
    assert len(base[0]) == 43008
    v.hook_addr(b.code('fw_undo_push'), lambda cpu: pushes.append(cpu.ms))
    check('perform-with-home', rows=0, card=False)
    s.tap(shift, hold_ms=50, after_ms=165)
    check('preset', rows=0)
    key(bottom, press)
    key(bottom, release)
    check('no-selection', rows=0)
    select(0)
    select(1)
    key(bottom, press)
    check('multiple', rows=768)
    key(bottom, release)
    select(1)
    check('target')
    for mask, delta, name in ((0x21, 0, 'half'), (0x11, -2, 'three-quarters'),
                              (0x31, 2, 'quarter'), (0x41, 5, 'eighth')):
        if delta:
            s.turn(delta, after_ms=100)
        else:
            key(bottom, press, 125)
            key(bottom, b.IN_HOLD, 65)
        check(name, mask)
        if name == 'half' and not control:
            assert 'TEMP GATE' in d.texts()[-10:] and '1/2' in d.texts()[-10:]
            s.shot(str(work/'gate.png'))
    key(bottom, release, 95)
    check('release')
    for _ in range(2):
        key(bottom, press, 50)
        check('fresh-half', 0x21)
        key(bottom, release, 55)
        check('tap')
    # A second key cancels the effect. Its release cannot restore it.
    key(bottom, press)
    key(top, press)
    key(top, release)
    check('other-key', down=1)
    key(bottom, release)
    check('all-up')
    key(bottom, press)
    select(1)
    check('selection-change', down=1, rows=768)
    select(1)
    check('back-to-one', down=1)
    key(bottom, release)
    # While the first note sounds, arm the half gate. Turn while the second
    # sounds. Release before note four. The other row is always unmodified.
    mapname = 'link.map' if 'plus' in b.profile else 'link_k66.map' if 'k66' in b.profile else 'link_rt1062.map'
    records = Path(ppf).with_name(mapname).read_text().splitlines()
    call, = [int(x.split()[1], 16) for x in records if x.startswith('reloc ') and ' THM_CALL cfw_cycle_param ' in x]
    v.hook_addr(call, before_cycle)
    v.hook_addr(call + 4, after_cycle)
    v.hook_addr(JACK, listen)
    v.mu.ctl_flush_tb()
    hle.enable_audio(v)
    s.tap(b.BTN_PLAY, hold_ms=40, after_ms=90)
    key(bottom, press, 170)
    check('playing-half', 0x21)
    s.run_ms(265)
    s.turn(1, after_ms=85)
    check('playing-quarter', 0x31)
    s.run_ms(520)
    key(bottom, release, 120)
    check('playing-base')
    s.run_ms(540)
    key(bottom, press, 45)
    check('before-stop', 0x21)
    s.tap(b.BTN_PLAY, hold_ms=45, after_ms=120)
    check('stop', down=1)
    s.turn(1, after_ms=75)
    check('no-rearm', down=1)
    key(bottom, release)
    check('stopped')
    durations([(pitch + k, source, n) for pitch, source, lengths in
               ((60, 9, plain if control else expected), (70, 10, plain), (80, 11, expected), (90, 12, short))
               for k, n in enumerate(lengths)])
    # Short resolves 135 to 67 first. A half hold resolves that to 33.
    v.w32(jam + CYCLES, 1)
    for k in range(4):
        v.w32(jam + STYLES + 4*k, 1)
    s.tap(b.BTN_PLAY, hold_ms=40, after_ms=90)
    key(bottom, press, 575)
    check('short-half', 0x21)
    key(bottom, release)
    s.run_ms(70)
    s.tap(b.BTN_PLAY, hold_ms=40, after_ms=140)
    durations([(60, 9, 67), (61, 9, 67 if control else 33), (70, 10, 135), (71, 10, 135),
               (80, 11, 135), (81, 11, 67), (90, 12, 67), (91, 12, 33)])
    check('short-stop')
    # Two Shift orders and both releases. A lone Shift can clear the row.
    for a, z in ((bottom, shift), (shift, bottom)):
        for u, w in ((a, z), (z, a)):
            if not selected():
                select(0)
            key(a, press)
            key(z, press)
            check(f'chord-{a}-{z}', down=int(a == bottom), rows=None, card=None)
            key(u, release)
            key(w, release)
            # C02 clears the row only when Shift was both pressed second
            # and released first. Preserve the other three combinations.
            check(f'up-{u}-{w}', rows=0 if a == bottom and u == shift else 256)
    if not selected():
        select(0)
    key(bottom, press)
    check('before-exit', 0x21)
    s.tap(b.BTN_BACK, hold_ms=45, after_ms=120)
    check('back', down=1, rows=None, card=False)
    key(bottom, release)
    check('exit', rows=None, card=False)
    print('PASS', len(checks), 'control' if control else 'hold', 'Perform gestures, original grid and Jack releases')
    return True


if __name__ == '__main__':
    main(run)
