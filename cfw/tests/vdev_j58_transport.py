#!/usr/bin/env python3
"""B02. Cross Vary, Cycles and Auto Fill on real virtual transport.

Use a separate fresh boot clone per case. --held and --late straddle
or follow the occupied first step, --unison strikes its preview pitch
and --empty exercises actual recording. --quick and --normal restart
with 1 and 65 ms key/gap times. --redraw-N first rerolls with Shift+Save.
Only initial step/length and Jam settings are fixtures. The panel controls
the keyboard, Live Rec, Vary (including the seed), Stop and restart.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R3, UC_ARM_REG_R5
from trace_fill_order import hook_triggers
from vdev_cycles_grid import CYCLES, STYLES, TURNS, VISIT
from vdev_j57_order import AUTO_LEN, AUTO_REF, stopped_observer
from vdev_jam import device, link_symbol, main, midi
from vdev_menutree import cstr

STOPS = {'--quick': 1, '--normal': 65, '--redraw-1': 1, '--redraw-5': 5, '--redraw-20': 20}
LIVE = ('--held', '--late', '--unison', '--empty')


def run(ppf, work):
    case = sys.argv[2]
    live = case in LIVE
    late = case == '--late'
    redraw = case.startswith('--redraw-')
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    profile = v.profile['name']
    assert profile == os.environ.get('VPLAY_PROFILE', profile)
    suite = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    print('suite', suite, 'profile', profile, 'case', case)
    mode = v.r32(d.ctrl + b.CTRL_STEP_MODE)
    rnd = d.ctrl + b.CTRL_RND
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    thin = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    buf = v.r32(jam)
    assert thin and buf == v.r32(d.sel + b.SEL_PVIEW)
    size = 4 if live else 2
    source = (40, 42, 44, 46)[:size]
    empty = case == '--empty'
    if empty:
        source = (None, 42, 44, 46)
    probe = 3 if empty else 0
    phase = 'start'
    visits, triggers, keys, notes, toasts, accents = [], [], [], [], [], []
    pending = []
    observed = stopped_observer(v, ppf)
    data = dict(suite=suite, profile=profile, case=case, visits=visits, triggers=triggers, keys=keys, notes=notes, toasts=toasts, accents=accents)

    def byte(a):
        return v.mu.mem_read(a, 1)[0]

    def rec():
        return byte(mode + b.MODE_LIVE_REC)

    def auto():
        return byte(jam + AUTO_LEN)

    def preview():
        # Read the published map without invoking the note getter or changing the seed.
        p = thin + 8 + v.r32(thin + 4) * (16 + 16 * 64)
        seed = v.r32(rnd + b.RND_SEED)
        assert v.r32(p) == buf and v.r32(p + 4) == seed
        assert v.r32(rnd + b.RND_AMOUNT) == v.r32(p + 8) == 0x3f800000
        assert (byte(p + 144), byte(p + 145)) == (9, size)
        def pitches(offset):
            return tuple(val - 128 if val else None for val in v.mu.mem_read(p + offset, size))
        assert pitches(80) == source
        plan = pitches(16)
        assert set(plan) <= set(source)
        assert all((val is None) == (src is None) for val, src in zip(plan, source))
        return seed, plan

    def grid():
        start = buf + b.BUF_STEP0
        return {(t, i): bytes(v.mu.mem_read(start + t*b.BUF_TRACK_STRIDE + i*b.BUF_STEP_SIZE, b.BUF_STEP_SIZE))
                for t in range(b.NUM_TRACKS) for i in range(b.NUM_STEPS)}

    def visit(cpu):
        tr, index, st = (cpu.mu.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R5))
        t, rest = divmod(tr - buf - 0x10, b.BUF_TRACK_STRIDE)
        assert not rest and 0 <= t < 16 and index < size
        assert st == buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE + index*b.BUF_STEP_SIZE
        visits.append([phase, cpu.audio_blocks, t, index, auto()])

    def returned(cpu):
        t = visits[-1][2]
        visits[-1].append(byte(jam + TURNS + t - 8) if t >= 8 else 0)

    def incoming(cpu, site, _caller):
        st = cpu.mu.reg_read(UC_ARM_REG_R0)
        ctx = cpu.mu.reg_read(UC_ARM_REG_R1)
        t, rest = divmod(ctx - buf - b.BUF_CTX, b.BUF_TRACK_STRIDE)
        i, rem = divmod(st - buf - b.BUF_STEP0 - t*b.BUF_TRACK_STRIDE, b.BUF_STEP_SIZE)
        assert not pending and not rest and 0 <= t < 16 and site != 'repeat'
        if site == 'step':
            track, off = divmod(st - buf - b.BUF_STEP0, b.BUF_TRACK_STRIDE)
            pos, delta = divmod(off, b.BUF_STEP_SIZE)
            data['address'] = (track, pos) if not delta and 0 <= track < 16 and pos < 64 else None
        if site == 'grid':
            assert not rem and visits[-1][:4] == [phase, cpu.audio_blocks, t, i]
        pending.append((phase, cpu.audio_blocks, site, t, i if not rem and 0 <= i < 64 else -1,
                        rec(), auto(), byte(jam + TURNS), v.r32(rnd + b.RND_AMOUNT)))

    def after(cpu):
        event = pending.pop()
        mask = int.from_bytes(cpu.mu.mem_read(jam + AUTO_LEN + 1, 2), 'little')
        triggers.append((*event, auto(), mask, byte(jam + TURNS)))

    def keyboard(cpu):
        keys.append((cpu.audio_blocks, cpu.mu.reg_read(UC_ARM_REG_R1),
                     cpu.mu.reg_read(UC_ARM_REG_R3), rec()))

    def listen(cpu, port):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5):
            notes.append((phase, cpu.audio_blocks, port, m[4], m[6], m[7] if m[0] == 4 else 0))

    def tap(key, after=80):
        s.tap(key, hold_ms=35, after_ms=after)

    def vary():
        s.touch(9, hold_ms=55, after_ms=120)
        tap(b.BTN_BOT)
        s.knob(9, 40, after_ms=100)
        tap(b.BTN_TOP)
        s.knob(9, 100, after_ms=140)
        initial = preview()
        data['initial'] = initial
        for _ in range(12):
            seed, plan = preview()
            if plan[probe] != source[probe] and (not redraw or (seed, plan) != initial and seed != initial[0]):
                print('Vary', seed, source, plan, 'REC', rec(), 'Auto Fill', auto())
                data.update(seed=seed, source=source, plan=plan)
                s.shot(str(work / 'vary.png'))
                return seed, plan
            v.inputs.button(b.BTN_SHIFT, 0)
            s.run_ms(80)
            tap(4, 150)
            v.inputs.button(b.BTN_SHIFT, 1)
            s.run_ms(140)
            print('Shift+Save', seed, '->', v.r32(rnd + b.RND_SEED))
            assert v.r32(rnd + b.RND_SEED) != seed
        raise AssertionError('no changed first pitch after panel rerolls')

    midi(d)
    s.knob(2, -40, after_ms=120)  # free keyboard device, before selecting the MIDI row
    for t in range(16):
        tr = v.call_fn(d.vfn(buf, 0), buf, t)
        v.call_fn(d.vfn(tr, 0x28), tr, size)
        assert v.call_fn(d.vfn(tr, b.TRACK_VT_LEN), tr) == size
    for i, pitch in enumerate(source):
        if pitch is None:
            assert not d.is_on(8, i)
            continue
        st = d.step(8, i)
        v.call_fn(d.vfn(st, 8), st, 1)
        for k, val in ((0, 80), (1, 24), (6, pitch), (9, 0), (10, 0)):
            v.call_fn(d.vfn(st, 16), st, k, val)
        assert d.is_on(8, i) and d.param(8, i, 6) == pitch
    sample = d.step(0, 0)
    if not live:
        # A Fill-only sample is an independent witness for the effective mask.
        v.call_fn(d.vfn(sample, 8), sample, 1)
        v.mu.mem_write(sample + b.STEP_CX2, b'\x03')
        v.mu.mem_write(sample + b.STEP_MASK + 3, b'\xee')
        assert v.call_fn(link_symbol(ppf, 'cfw_gate_of'), sample) == 3
    v.w32(jam + AUTO_REF, 9)
    v.w32(jam + CYCLES, 9)
    for i, style in enumerate((0, 3, 4, 3)):
        v.w32(jam + STYLES + 4*i, style)
    s.pad(0, b.SELECT_COL, hold_ms=40, after_ms=85)
    assert v.r32(d.sel + b.SEL_TRACKS) == 1 << 8 and auto() == 255 and not rec()
    if live:
        tap(b.BTN_VIEW)
        tap(b.BTN_VIEW)
    else:
        seed, plan = vary()
    address = VISIT[v.profile['name']]
    v.hook_addr(address, visit)
    v.hook_addr(address + 4, returned)
    hook_triggers(v, ppf, incoming, require_split=True)
    v.hook_addr(link_symbol(ppf, 'cfw_pulse_source') & ~1, after)
    v.hook_addr(link_symbol(ppf, 'cfw_toast') & ~1,
                lambda cpu: toasts.append((cpu.audio_blocks, cstr(cpu, cpu.mu.reg_read(UC_ARM_REG_R0)))))
    v.hook_addr(b.code('fw_kb_note'), keyboard)
    v.hook_addr(b.code('fw_midi_jack'), lambda cpu: listen(cpu, 'jack'))
    if b.profile.startswith('playplus'):
        v.hook_addr(b.code('fw_synth_in'), lambda cpu: listen(cpu, 'synth'))

    def stock(cpu):
        if cpu.mu.reg_read(UC_ARM_REG_R0) == sample:
            accents.append((phase, cpu.audio_blocks))

    v.hook_addr(b.code('fw_trigger_step'), stock)
    v.mu.ctl_flush_tb()
    hle.enable_audio(v)
    try:
        if live:
            tap(b.BTN_PLAY, 140)
            assert auto() == size and not rec()
            tap(b.BTN_BACK, 100)  # close Device
            if not rec():
                tap(b.BTN_BACK, 100)
            print('armed', rec(), auto(), 'messages', toasts)
            assert rec() and not auto()
            s.shot(str(work / 'armed.png'))
            seed, plan = vary()
            assert rec() and not auto()
            # The occupied first step must already sound different on Jack.
            # The empty control witnesses the varied fourth step instead.
            data['strikes'] = []
            baseline = grid()
            pitches = (49,) if empty else (plan[0],) if case == '--unison' else (40, 49)
            for key in pitches:
                start = len(visits)
                for _ in range(230):
                    s.run_ms(5)
                    row = [x for x in visits[start:] if x[2] == 8]
                    if row and row[-1][3] == size - 1 and any(x[3] == probe for x in row):
                        break
                else:
                    raise AssertionError('missing phrase under Vary')
                s.run_ms(94)
                prior = next(x for x in reversed(row) if x[3] == probe)
                assert [n[4] for n in notes if n[1] == prior[1] and n[5]] == [plan[probe]], prior
                assert preview() == (seed, plan) and rec()
                original = grid()
                before, pos, on, first = len(visits), len(triggers), len(keys), len(notes)
                if late:
                    s.run_ms(41)
                s.pad(7, key - 36, hold_ms=68, after_ms=90)
                direct, = [x for x in triggers[pos:] if x[2] == 'step']
                print('keyboard', keys[on:], 'direct', direct)
                print('Jack', notes[first:], 'messages', toasts)
                s.shot(str(work / f'after-{key}.png'))
                stored = tuple(d.param(8, i, 6) for i in range(size))
                changed = [k for k, raw in grid().items() if raw != original[k]]
                amount = v.r32(rnd + b.RND_AMOUNT)
                print('stored', stored, 'changes', changed, 'address', data['address'], 'amount', amount)
                data['strikes'].append(dict(key=key, stored=stored, changed=changed,
                                            address=data['address'], amount=amount))
                assert [x[1:] for x in keys[on:]] == [(key, 1, 1), (key, 0, 1)], keys
                boundary, = [x for x in visits[before:] if x[2:4] == [8, 0]]
                assert keys[on][0] <= direct[1] < keys[on+1][0], direct
                if late:
                    assert 0 < keys[on][0] - boundary[1] < 9, (keys[on], boundary)
                else:
                    assert direct[1] < boundary[1] <= keys[on+1][0], (direct, boundary)
                assert direct[5:7] == (1, 0) and direct[7] == direct[11] and not direct[9], direct
                assert any(msg == 'Manual Fill only' and at < direct[1] for at, msg in toasts)
                assert all(not x[4] for x in visits[before:])
                assert [n[4] for n in notes[first:] if n[1] == direct[1] and n[5]] == [key]
                assert any(n[4] == key and not n[5] and n[1] >= keys[on+1][0] for n in notes[first:])
                heard = [n[4] for n in notes[first:] if n[1] == boundary[1] and n[5]]
                if empty:
                    assert direct[3:5] == data['address'] == (8, 0) and not heard
                    assert changed == [(8, 0)] and stored == (key, *source[1:]) and d.is_on(8, 0)
                    assert not amount and any(msg == 'Source changed' for _, msg in toasts)
                else:
                    # The occupied-step fixture uses the temporary keyboard object,
                    # in the next MIDI context. Check the context separately from
                    # the actual address and all 1,024 persisted step payloads.
                    assert direct[3:5] == (9, -1) and data['address'] is None, direct
                    assert not changed and stored == source and preview() == (seed, plan)
                    assert heard == [plan[0]] and direct[8] == 0x3f800000
            tap(b.BTN_PLAY, 155)
            persisted = [k for k, raw in grid().items() if raw != baseline[k]]
            print('changes after Stop', persisted)
            assert persisted == ([(8, 0)] if empty else [])
            # Match every grid trigger, including silent steps, with physical
            # visits. Only the recorded empty step may suppress one trigger.
            expected = [(x[1], x[2], x[3]) for x in visits if not (empty and x is boundary)]
            assert [(x[1], x[3], x[4]) for x in triggers if x[2] == 'grid'] == expected
        else:
            wait = STOPS[case]
            # Stop on the next first turn, never on 4 where wrap would mask a missed reset.
            tap(b.BTN_PLAY, 1050)
            assert byte(jam + TURNS) == 1 and len(accents) == 1 and preview() == (seed, plan)
            observed.clear()
            s.tap(b.BTN_PLAY, hold_ms=wait, after_ms=wait)
            phase = 'restart'
            tap(b.BTN_PLAY, 1060)
            restarted = [x for x in visits if x[0] == phase]
            data.update(stop_ms=wait, observed=observed.copy())
            print('Stop hold and gap', wait, 'foreground', observed, 'first visits', restarted[:1], restarted[8:9])
            print('Vary after', preview(), 'accents', accents, 'Jack', notes[-6:])
            assert preview() == (seed, plan) and restarted
            assert not redraw or seed != data['initial'][0]
            assert observed or wait == 1
            assert restarted[0][4] == (255 if observed else 0)
            s.shot(str(work / 'restart.png'))
            tap(b.BTN_PLAY, 140)
            assert tuple(d.param(8, i, 6) for i in range(size)) == source
            expected_accents = []
            for part in ('start', 'restart'):
                active = part == 'start' or bool(data['observed'])
                counts = Counter()
                for x in triggers:
                    if x[0] != part:
                        continue
                    _, block, site, t, i, _, _, _, _, length, mask, _ = x
                    rank = counts[t]
                    counts[t] += 1
                    assert site == 'grid' and i == rank % size and length == (size if active else 0), x
                    if active:
                        assert (mask >> t & 1) == (rank // size % 4 == 3), x
                        if t == 0 and not i and rank // size % 4 == 3:
                            expected_accents.append((part, block))
                    if t == 8:
                        assert any(n[:2] == (part, block) and n[4:] ==
                                   (plan[i], (80, 56, 104, 56)[rank // size % 4]) for n in notes), (x, notes)
                assert all(counts[t] >= 9 for t in range(16)), counts
            assert accents == expected_accents, (accents, expected_accents)
            assert len(triggers) == len(visits)
        ledger, held = Counter(), Counter()
        for part, block, t, i, length, turn in visits:
            if t >= 8:
                ledger[part, t] += i == 0
                assert turn == (ledger[part, t]-1) % 4 + 1, (part, block, t, i, turn, ledger)
        for _, _, port, channel, pitch, velocity in notes:
            assert port == 'jack' and not channel
            held[pitch] += 1 if velocity else -1
            assert held[pitch] >= 0
        assert notes and not any(held.values()) and not pending and not v.stopped, held
        print('PASS', case, len(visits), 'physical visits, Jack attacks/releases', len(notes)//2)
        return True
    finally:
        (work / 'transport.json').write_text(json.dumps(data))


if __name__ == '__main__':
    choices = (*LIVE, *STOPS)
    if not __debug__ or len(sys.argv) != 3 or sys.argv[2] not in choices:
        raise SystemExit('Run without -O: vdev_j58_transport.py IMAGE.ppf ' + '|'.join(choices))
    main(run)
