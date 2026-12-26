#!/usr/bin/env python3
"""J58. Trace keyboard velocity in an occupied or recorded MIDI 1 step.

A new boot clone per run. --midi2, --midi1 and --off use different
track lengths so MIDI 1 is Soft and MIDI 2 is Loud at the same time.
--write and --write-vary record on an empty MIDI 1 step under Loud and
replay with Cycles disabled. Only the fixtures are injected, never
the clock, live recording, selection, keyboard notes or playback.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys

import boards
import hle
from trace_fill_order import hook_triggers
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R3, UC_ARM_REG_R5, UC_ARM_REG_LR
from vdev_cycles_grid import CYCLES, STYLES, TURNS, VISIT
from vdev_j57_order import AUTO_LEN, AUTO_REF, stopped_observer
from vdev_jam import device, link_symbol, main, midi
from vdev_menutree import cstr

TARGET = {'--midi2': 2, '--midi1': 1, '--off': 0, '--write': 9, '--write-vary': 9}
SOURCE = 71  # Jam source uses one-based track numbers, cleared after each trigger.


def run(ppf, work):
    case = sys.argv[2]
    target = TARGET[case]
    write = case.startswith('--write')
    vary = case == '--write-vary'
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    profile = v.profile['name']
    assert profile == os.environ.get('VPLAY_PROFILE', profile)
    suite = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    print('suite', suite, 'profile', profile, 'case', case)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    mode = v.r32(d.ctrl + b.CTRL_STEP_MODE)
    rnd = d.ctrl + b.CTRL_RND
    buf = v.r32(jam)
    assert buf == v.r32(d.sel + b.SEL_PVIEW)
    lens = [4] * 16
    if not write:
        lens[9] = 3
    seq = v.r32(v.profile['app'] + b.APP_SEQ_PTR)
    stops = stopped_observer(v, ppf)
    data = dict(suite=suite, profile=profile, case=case, target=target, lens=lens[8:10], stops=stops,
                notes=[], visits=[], direct=[], keys=[], velocity=[], toasts=[], stored={})
    phase = 'record'
    pending = []
    after_hook = set()

    def byte(a):
        return v.mu.mem_read(a, 1)[0]

    def rec():
        return byte(mode + b.MODE_LIVE_REC)

    def turns():
        return list(v.mu.mem_read(jam + TURNS, 2))

    def raw(st):
        return bytes(v.mu.mem_read(st, b.BUF_STEP_SIZE))

    def grid():
        start = buf + b.BUF_STEP0
        return {(t, i): raw(start + t*b.BUF_TRACK_STRIDE + i*b.BUF_STEP_SIZE)
                for t in range(b.NUM_TRACKS) for i in range(b.NUM_STEPS)}

    def tap(key, after=80):
        s.tap(key, hold_ms=35, after_ms=after)

    midi(d)
    s.knob(2, -40, after_ms=120)
    for t, size in enumerate(lens):
        tr = v.call_fn(d.vfn(buf, 0), buf, t)
        v.call_fn(d.vfn(tr, 0x28), tr, size)
        assert v.call_fn(d.vfn(tr, b.TRACK_VT_LEN), tr) == size
    for i, pitch in enumerate((40, 42, 44, 46)):
        assert not d.is_on(8, i)
        if write and i == 0:
            continue
        st = d.step(8, i)
        v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
        for k, x in ((0, 80), (1, 24), (6, pitch), (9, 0), (10, 0)):
            v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, k, x)
        assert d.is_on(8, i) and d.param(8, i, 6) == pitch
    # Calibrate the raw velocity byte on an unrelated synthetic note.
    ref = d.step(8, 1)
    original = raw(ref)
    v.call_fn(d.vfn(ref, b.STEP_VT_SET_PARAM), ref, 0, 81)
    edited = raw(ref)
    off, = [i for i in range(len(original)) if original[i] != edited[i]]
    assert original[off] == 80 and edited[off] == d.param(8, 1, 0) == 81
    v.call_fn(d.vfn(ref, b.STEP_VT_SET_PARAM), ref, 0, 80)
    assert raw(ref) == original
    data['velocity_offset'] = off
    st0 = d.step(8, 0)
    v.w32(jam + AUTO_REF, 9)
    v.w32(jam + CYCLES, target)
    for i, style in enumerate((0, 3, 4, 3)):
        v.w32(jam + STYLES + 4*i, style)
    s.pad(0, b.SELECT_COL, hold_ms=40, after_ms=85)
    assert v.r32(d.sel + b.SEL_TRACKS) == 1 << 8 and not rec()
    tap(b.BTN_VIEW)
    tap(b.BTN_VIEW)

    def visit(cpu):
        tr, index, st = (cpu.mu.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5))
        t, rest = divmod(tr - buf - 0x10, b.BUF_TRACK_STRIDE)
        assert not rest and 0 <= t < 16 and index < lens[t]
        assert st == buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE + index*b.BUF_STEP_SIZE
        if t in (8, 9):
            data['visits'].append([phase, cpu.audio_blocks, t, index])

    def returned(cpu):
        if data['visits'] and len(data['visits'][-1]) == 4:
            data['visits'][-1].append(turns()[data['visits'][-1][2] - 8])

    def trigger(cpu, site, _caller):
        if site == 'step':
            st = cpu.mu.reg_read(UC_ARM_REG_R0)
            ctx = cpu.mu.reg_read(UC_ARM_REG_R1)
            t, rem = divmod(ctx - buf - b.BUF_CTX, b.BUF_TRACK_STRIDE)
            assert not rem and 0 <= t < 16
            track, off_track = divmod(st - buf - b.BUF_STEP0, b.BUF_TRACK_STRIDE)
            pos, delta = divmod(off_track, b.BUF_STEP_SIZE)
            addr = [track, pos] if not delta and 0 <= track < 16 and pos < 64 else None
            data['direct'].append(dict(block=cpu.audio_blocks, context=t, address=addr, turns=turns(),
                                       rec=rec(), target=v.r32(jam + CYCLES), amount=v.r32(rnd+b.RND_AMOUNT)))

    def key(cpu):
        data['keys'].append([cpu.audio_blocks, cpu.mu.reg_read(UC_ARM_REG_R1),
                             cpu.mu.reg_read(UC_ARM_REG_R3), rec(), byte(st0 + off)])

    def velocity(cpu):
        if cpu.mu.reg_read(UC_ARM_REG_R0) != 0:
            return
        assert not pending
        addr = cpu.mu.reg_read(UC_ARM_REG_LR) & ~1
        pending.append([phase, cpu.audio_blocks, byte(jam + SOURCE), *turns(), cpu.mu.reg_read(UC_ARM_REG_R1)])
        if addr not in after_hook:
            assert addr not in v.addr_hooks
            v.hook_addr(addr, velocity_return)
            after_hook.add(addr)

    def velocity_return(cpu):
        if pending:
            data['velocity'].append(pending.pop() + [cpu.mu.reg_read(UC_ARM_REG_R0)])

    def listen(cpu, port):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5):
            data['notes'].append([phase, cpu.audio_blocks, port, m[4], m[6], m[7] if m[0] == 4 else 0])

    def observe(label):
        current = grid()
        changed = [[t, i] for (t, i), payload in current.items() if payload != baseline[t, i]]
        note = d.param(8, 0, 6)
        vel = d.param(8, 0, 0)
        playing = bool(v.call_fn(d.vfn(seq, b.SEQ_VT_PLAYING), seq) & 1)
        data['stored'][label] = dict(block=v.audio_blocks, note=note, velocity=vel, raw=byte(st0 + off),
                                     playing=playing, rec=rec(), target=v.r32(jam + CYCLES),
                                     changed=changed, on=bool(d.is_on(8, 0)), amount=v.r32(rnd+b.RND_AMOUNT))
        print(label, data['stored'][label])

    address = VISIT[profile]
    v.hook_addr(address, visit)
    v.hook_addr(address + 4, returned)
    hook_triggers(v, ppf, trigger, require_split=True)
    v.hook_addr(b.code('fw_kb_note'), key)
    v.hook_addr(link_symbol(ppf, 'cfw_cycle_param') & ~1, velocity)
    v.hook_addr(link_symbol(ppf, 'cfw_toast') & ~1,
                lambda cpu: data['toasts'].append([cpu.audio_blocks, cstr(cpu, cpu.mu.reg_read(UC_ARM_REG_R0))]))
    v.hook_addr(b.code('fw_midi_jack'), lambda cpu: listen(cpu, 'jack'))
    if profile.startswith('playplus'):
        v.hook_addr(b.code('fw_synth_in'), lambda cpu: listen(cpu, 'synth'))
    v.mu.ctl_flush_tb()
    hle.enable_audio(v)
    try:
        tap(b.BTN_PLAY, 140)
        tap(b.BTN_BACK, 100)
        if not rec():
            tap(b.BTN_BACK, 100)
        assert rec() and not byte(jam + AUTO_LEN) and not v.r32(rnd + b.RND_AMOUNT)
        if vary:
            s.touch(9, hold_ms=55, after_ms=120)
            tap(b.BTN_BOT)
            s.knob(9, 40, after_ms=100)
            tap(b.BTN_TOP)
            s.knob(9, 100, after_ms=140)
            thin = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
            m = thin + 8 + v.r32(thin + 4) * (16 + 16 * 64)
            assert v.r32(m) == buf and v.r32(m + 4) == v.r32(rnd + b.RND_SEED)
            assert v.r32(m + 8) == v.r32(rnd + b.RND_AMOUNT) == 0x3f800000
            data['plan'] = [x - 128 if x else None for x in v.mu.mem_read(m + 16, 4)]
            data['seed'] = v.r32(m + 4)
            assert data['plan'][0] is None and data['plan'][3] != 46
        baseline = grid()
        count = 12 if write else 8
        for _ in range(330):
            row = [x for x in data['visits'] if x[2] == 8]
            if len(row) >= count:
                break
            s.run_ms(5)
        assert len(row) == count and row[-1][3] == 3 and rec()
        s.run_ms(94)
        data['selection'] = v.r32(d.sel + b.SEL_TRACKS)
        s.pad(7, 13, hold_ms=68, after_ms=15)  # note 49, held through the first physical step
        observe('released')
        s.run_ms(75)
        print('direct', data['direct'], 'keys', data['keys'], 'Jack', data['notes'][-6:])
        stops.clear()
        tap(b.BTN_PLAY, 155)
        observe('stopped')
        assert data['stored']['released']['playing'] and not data['stored']['stopped']['playing']
        if write:
            # Remove the style only while stopped and read the actual replayed velocity.
            phase = 'replay'
            v.w32(jam + CYCLES, 0)
            tap(b.BTN_PLAY, 215)
            tap(b.BTN_PLAY, 155)
            observe('replayed')
            assert not data['stored']['replayed']['playing'] and not data['stored']['replayed']['target']
        direct, = data['direct']
        block = direct['block']
        down, up = data['keys']
        edge = row[-1][1]
        boundary, = [x for x in data['visits'] if x[0] == 'record' and x[2:4] == [8, 0] and x[1] > edge]
        assert down[1:4] == [49, 1, 1] and up[1:4] == [49, 0, 1]
        assert down[0] <= block < boundary[1] <= up[0]
        assert direct['rec'] and direct['target'] == target and direct['amount'] == (0x3f800000 if vary else 0)
        assert data['selection'] == 1 << 8
        assert direct['context'] == (8 if write else 9)
        assert direct['address'] == ([8, 0] if write else None)
        assert direct['turns'] == ([3, 3] if write else [2, 3] if target else [0, 0])
        dyn, = [x for x in data['velocity'] if x[1] == block]
        vel, = [n[5] for n in data['notes'] if n[1] == block and n[4] == 49 and n[5]]
        assert dyn[2:6] == [direct['context'] + 1, *direct['turns'], 100] and dyn[6] == vel
        print('velocity (source, turns, input, output)', dyn[2:])
        data.update(dynamics=dyn, emitted=vel, boundary=boundary)
        for label, saved in data['stored'].items():
            assert saved['on'] and saved['note'] == (49 if write else 40)
            assert saved['raw'] == saved['velocity'] and not saved['amount']
            assert saved['changed'] == ([[8, 0]] if write else [])
        heard = [n[4:] for n in data['notes'] if n[1] == boundary[1] and n[5]]
        data['next_grid'] = heard
        if write:
            assert not heard and vel == 124
            assert not vary or any(msg == 'Source changed' for _, msg in data['toasts'])
            replay, = [n for n in data['notes'] if n[0] == 'replay' and n[4] == 49 and n[5]]
            data['replayed'] = replay
            assert all(item['velocity'] == replay[5] for item in data['stored'].values())
        else:
            assert heard == [[40, 104 if target == 1 else 80]]
            assert all(item['velocity'] == 80 for item in data['stored'].values())
        for t in (8, 9):
            for i, (_, _, _, pos, turn) in enumerate(x for x in data['visits'] if x[0] == 'record' and x[2] == t):
                assert i % lens[t] == pos and turn == (i // lens[t] % 4 + 1 if target else 0)
        held = Counter()
        for part, _, port, channel, pitch, velocity_out in data['notes']:
            assert port == 'jack' and not channel
            held[part, pitch] += 1 if velocity_out else -1
            assert 0 <= held[part, pitch] <= 1
        assert not any(held.values()) and not pending and not v.stopped
        print('PASS', case, 'direct', vel, 'stored', data['stored']['stopped']['velocity'])
        return True
    finally:
        data['lost'] = getattr(v, 'audio_lost', 0)
        (work / 'keyboard.json').write_text(json.dumps(data, indent=2))


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 3 or sys.argv[2] not in TARGET:
        raise SystemExit('Use a new boot clone. vdev_j58_keyboard.py IMAGE.ppf ' + '|'.join(TARGET))
    main(run)
