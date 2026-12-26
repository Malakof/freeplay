#!/usr/bin/env python3
"""J72a. Arch 7 and Skip 5 through the panel, sequencer and Jack driver.

Use a clean virtual boot, matching link map, VPLAY_PROFILE and a private
VPLAY_DIR per run. Only the step fixtures use direct writes. No simulated
attacks or writes to Jam state. The trace and screenshots stay in VPLAY_DIR.
"""
import json
from time import monotonic

import boards
import hle
import viewer
from trace_fill_order import SITES, hook_triggers
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_jam import device, jack, link_symbol, main, midi
from vdev_midifx import BTN_BACK, BTN_CLICK, BTN_PLAY, BTN_SHIFT, PLAY
from vdev_mod import SAVE_SIZE
from vdev_options import SUB_CURSOR, _submenu, row_index


# Chromatic note 60, velocity 80. Independent of the tables in the image.
PITCH = (60, 61, 62, 63, 62, 61, 59)
VELOCITY = (102, 80, 64, 94, 72)
# B01 ARM layout of struct jam, in bytes. Check against real panel changes
# and every actual note before trusting a read of the wrap at attack 210.
LINE, PHASE, INDEX = 1472, 4060, 4071
VIEW = 11


def period(seq):
    return next(n for n in range(1, len(seq) + 1) if seq[n:] == seq[:-n])


class Trace:
    """Pair each real caller with its return, including silent calls."""

    def __init__(self, d, ppf, jam):
        self.v = v = d.vp
        self.jam = jam
        b = boards.of(v)
        buf = v.r32(jam)
        self.calls, self.events = [], []
        self.pending = None

        def incoming(cpu, site, caller):
            assert self.pending is None
            step = cpu.mu.reg_read(UC_ARM_REG_R0)
            ctx = cpu.mu.reg_read(UC_ARM_REG_R1)
            t, rem = divmod(ctx - buf - b.BUF_CTX, b.BUF_TRACK_STRIDE)
            col, byte = divmod(step - ctx + b.BUF_CTX - b.BUF_STEP0, b.BUF_STEP_SIZE)
            if site != 'step':
                assert not rem and not byte and 0 <= t < 16 and 0 <= col < 64
            self.pending = dict(site=site, track=t, col=col if site != 'step' else None,
                                block=cpu.audio_blocks, notes=[], before=self.phases())

        def returned(cpu):
            call = self.pending
            self.pending = None
            if call['track'] >= 8 or call['site'] == 'step':
                call['after'] = self.phases()
                self.calls.append(call)

        def listen(cpu, port=0):
            m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
            if m[0] not in (4, 5):
                return
            velocity = m[7] if m[0] == 4 else 0
            route = port + m[4]  # 0..15 Jack, 16..31 USB, 32..47 internal synths
            self.events.append((cpu.audio_blocks, route, m[6], velocity))
            if velocity:
                call = self.pending
                assert call is not None, self.events[-1]
                call['notes'].append((route, m[6], velocity))
                call['index'] = cpu.mu.mem_read(jam + INDEX, 1)[0]

        hook_triggers(v, ppf, incoming, require_split=True)
        for pc in SITES[b.profile]:
            v.hook_addr(pc + 4, returned)
        v.hook_addr(b.code('fw_midi_jack'), listen)
        v.hook_addr(b.code('fw_midi_usb'), lambda cpu: listen(cpu, 16))
        if not PLAY:
            v.hook_addr(b.code('fw_synth_in'), lambda cpu: listen(cpu, 32))
        hle.enable_audio(v)

    def phases(self):
        return list(self.v.mu.mem_read(self.jam + PHASE, 8))

    def finish(self, work, name):
        assert self.pending is None and not self.v.stopped
        calls, events = self.calls, self.events
        self.calls, self.events = [], []
        (work / (name + '.json')).write_text(json.dumps(dict(calls=calls, midi=events)))
        active = {}
        for block, ch, note, velocity in events:
            key = ch, note
            if velocity:
                assert key not in active, (name, block, key)
                active[key] = block
            else:
                assert key in active and block > active.pop(key), (name, block, key)
        assert not active and events, (name, active)
        assert len(events) == 2 * sum(len(c['notes']) for c in calls)
        print(name, 'On/Off pairs', len(events) // 2, 'phases', self.phases())
        return calls


def run(ppf, work):
    start = monotonic()
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert jam and save
    settings = bytes(v.mu.mem_read(save, SAVE_SIZE))
    midi(d)
    jack(d, 0, 60)
    steps = [d.step(t, 0) for t in range(16)]

    def put(t, col, key, value):
        st = d.step(t, col)
        v.call_fn(d.vfn(st, 0x10), st, key, value)

    put(8, 0, 0, 80)
    seed = bytes(v.mu.mem_read(steps[8], b.BUF_STEP_SIZE))
    empty = bytes(v.mu.mem_read(d.step(8, 1), b.BUF_STEP_SIZE))

    def row(t, cols):
        v.mu.mem_write(steps[t], b''.join(seed if i in cols else empty for i in range(16)))

    def snapshot():
        assert v.mu.mem_read(save, SAVE_SIZE) == settings
        return [bytes(v.mu.mem_read(st, 64 * b.BUF_STEP_SIZE)) for st in steps]

    def tap(key, ms=65):
        s.tap(key, hold_ms=35, after_ms=ms)

    def goto(label):
        target = row_index(d, label)
        distance = target - v.r32(_submenu(d) + SUB_CURSOR)
        if distance:
            s.turn(distance, after_ms=75)
        assert v.r32(_submenu(d) + SUB_CURSOR) == target

    def menu(changes, shot=None):
        tap(BTN_CLICK)
        goto('Jam')
        tap(BTN_CLICK)
        for label, value in changes:
            goto(label)
            offset = jam + LINE + 4 * ('Line', 'Advance', 'Groove', 'Phrase', 'Pulse Tools').index(label)
            delta = value - v.r32(offset)
            assert delta
            tap(BTN_CLICK)
            s.turn(delta, after_ms=65)
            v.eve.cmd_log.clear()
            tap(BTN_CLICK, 125)
            assert v.r32(offset) == value, (label, value, d.texts()[-24:])
        if shot:
            print(shot, d.texts()[-24:])
            s.shot(str(work / (shot + '.png')))
        tap(BTN_BACK)
        tap(BTN_BACK, 120)
        assert not d.menu_is_open()

    row(8, range(8))
    before = snapshot()
    menu([('Line', 1), ('Groove', 2), ('Phrase', 3)], 'grid')
    grid = viewer.leds(v)
    assert grid[:3] == [[255, 24, 128], [0, 175, 144], [72, 8, 90]], grid[:8]
    menu([('Advance', 1)], 'hits')
    assert all(v.r32(jam + LINE + 4*i) == x for i, x in enumerate((1, 1, 2, 3)))
    hits = viewer.leds(v)
    assert hits[:8] == [[85, 119, 85]] * 8 and hits[8:] == grid[8:], hits[:20]
    print('PASS Grid and Hits frames', grid[:3], hits[:3], 'all other pads unchanged')

    # Mute, Solo, Variation and Select still toggle on the physical side pads.
    sm = v.r32(d.ctrl + b.CTRL_STEP_MODE)
    for col, field in enumerate((sm + b.MODE_MUTE, sm + 0x120, sm + b.MODE_VARIATION_ROWS,
                                 d.sel + b.SEL_TRACKS), 16):
        for active in (True, False):
            s.pad(0, col, hold_ms=35, after_ms=70)
            assert bool(v.r32(field)) == active, (col, active, v.r32(field))
    assert before == snapshot()
    print('PASS four side columns and intact steps')

    def play(label, ms):
        before = snapshot()
        tap(BTN_PLAY, ms)
        tap(BTN_PLAY, 105)
        calls = trace.finish(work, label)
        assert before == snapshot(), label
        return calls

    def check(c, rank, ch=0, chord=False):
        pitches = [PITCH[rank % 7] + k for k in ((0, 4, 7) if chord else (0,))]
        assert sorted(c['notes']) == [(ch, n, VELOCITY[rank % 5]) for n in pitches], (rank, c)
        assert c['index'] == rank % 210, (rank, c)
        assert c['after'][c['track'] - 8] == (rank + 1) % 210, (rank, c)

    # Repeat 1 / 1 gives two extra calls, then Skip 1 | Play 1, a chord,
    # an empty slot and one note. A non-target note shares the first slot.
    row(8, [0, 1, 2, 4])
    row(9, [0])
    put(9, 0, 9, 1)
    put(8, 0, 16, 1)
    put(8, 0, 17, 1)
    put(8, 1, 18, 27)
    put(8, 2, 10, 3)
    trace = Trace(d, ppf, jam)
    calls = play('repeat', 560)
    first = [c for c in calls if c['track'] == 8]
    assert [(c['site'], c['col']) for c in first] == [
        ('grid', 0), ('repeat', 0), ('repeat', 0), ('grid', 1), ('grid', 2), ('grid', 3), ('grid', 4)], first
    for rank, i in enumerate((0, 1, 2, 4, 6)):
        check(first[i], rank, chord=(i == 4))
    for i in (3, 5):
        assert not first[i]['notes'] and first[i]['before'] == first[i]['after']
    assert [c['notes'] for c in calls if c['track'] == 9 and c['notes']] == [[(1, 60, 80)]]
    assert trace.phases() == [5] + [0] * 7
    print('PASS two Repeat recalls, Chance rejection, chord, rest and untargeted MIDI 2')

    # One physical source, four rotated slots. Both release orders must
    # leave the pulse preview active, with no Shift or touch still held.
    row(8, [0])
    row(9, [])
    before = snapshot()
    menu([('Pulse Tools', 1)])
    s.pad(0, 19, hold_ms=35, after_ms=70)
    for knob, delta, shift_first in ((10, 3, False), (11, 1, True)):
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(55)
        v.inputs.touch(knob, 0)
        s.run_ms(55)
        s.knob(knob, delta, after_ms=85)
        if shift_first:
            v.inputs.button(BTN_SHIFT, 1)
            s.run_ms(55)
        v.inputs.touch(knob, 1)
        s.run_ms(55)
        if not shift_first:
            v.inputs.button(BTN_SHIFT, 1)
            s.run_ms(55)
    source = link_symbol(ppf, 'cfw_pulse_source')
    assert [i for i in range(16) if v.call_fn(source, d.step(8, i)) == steps[8]] == [1, 5, 9, 13]
    assert before == snapshot()
    pulses = [c for c in play('pulses', 2180) if c['track'] == 8]
    notes = [c for c in pulses if c['notes']]
    assert [c['col'] for c in notes] == [1, 5, 9, 13, 1], notes
    for rank, call in enumerate(notes):
        check(call, rank)
    assert all(c['before'] == c['after'] for c in pulses if not c['notes'])
    print('PASS Pulses across two passes and both release orders')
    menu([('Pulse Tools', 0), ('Line', 9)], 'all')

    # The direct caller can run on a different row from the selection.
    # Measure the actual context and port, never infer them from the pad.
    assert v.r32(d.sel + b.SEL_TRACKS) == 256
    s.knob(2, -40, after_ms=95)
    before = snapshot()
    tap(VIEW)
    tap(VIEW)
    for col, hold in ((0, 35), (1, 320), (0, 35), (0, 35)):
        s.pad(7, col, hold_ms=hold, after_ms=55)
    tap(BTN_PLAY)
    s.pad(7, 0, hold_ms=45, after_ms=70)
    v.inputs.pad(7, 1, 0)
    s.run_ms(65)
    tap(VIEW)  # exit while held
    v.inputs.pad(7, 1, 1)
    s.run_ms(75)
    tap(BTN_PLAY, 105)
    calls = trace.finish(work, 'direct')
    direct = [c for c in calls if c['site'] == 'step' and c['notes']]
    assert len(direct) == 6 and before == snapshot(), direct
    assert len([c for c in calls if c['site'] == 'grid' and c['notes']]) == 1
    phases = [0] * 8
    for c in calls:
        if c['notes']:
            r = c['track'] - 8
            rank = phases[r]
            if c['site'] == 'step':
                col = (0, 1, 0, 0, 0, 1)[direct.index(c)]
                assert len(c['notes']) == 1
                route, n, vel = c['notes'][0]
                assert (n, vel) == (PITCH[rank % 7] - 24 + col, VELOCITY[rank % 5] + 20), c
                print('Direct MIDI row', r + 1, 'route', route, 'pitch/velocity', n, vel)
            else:
                check(c, rank)
            phases[r] += 1
        assert c['after'] == phases, (c, phases)
    print('PASS direct, held, double, neighbour, playback and exit while held')

    # Keep one dense track beside two sparser rows, on separate channels.
    # Exercise encoder turns after leaving View. Do not assume a tempo
    # change. Stop by grid count, never by the phase or number of notes.
    tap(BTN_BACK)
    for _ in range(3):
        s.turn(100, after_ms=70)
    for t, stride in ((8, 1), (9, 2), (15, 4)):
        row(t, range(0, 16, stride))
        for i in range(0, 16, stride):
            put(t, i, 9, t - 8)

    def all_midi(name, count):
        before = snapshot()
        tap(BTN_PLAY, 50)
        deadline = v.ms + 140 * count + 500
        while sum(c['track'] == 8 for c in trace.calls) < count:
            assert v.ms < deadline, (name, len(trace.calls))
            s.run_ms(10)
        tap(BTN_PLAY, 150)
        calls = trace.finish(work, name)
        assert before == snapshot()
        phases, steps_played, pairs = [0] * 8, [0] * 8, []
        for c in calls:
            r = c['track'] - 8
            i = steps_played[r]
            assert c['site'] == 'grid' and c['col'] == i % 16, c
            steps_played[r] += 1
            if r in (0, 1, 7) and i % {0: 1, 1: 2, 7: 4}[r] == 0:
                check(c, phases[r], r)
                phases[r] = (phases[r] + 1) % 210
                if r == 0:
                    pairs.append(c['notes'][0][1:])
            else:
                assert not c['notes'], c
            assert c['after'] == phases, (c, phases)
        assert min(steps_played) >= count and max(steps_played) == min(steps_played)
        assert len(set((phases[0], phases[1], phases[7]))) == 3
        return pairs

    pairs = all_midi('period', 211)
    periods = [period(seq) for seq in (pairs, *map(list, zip(*pairs)))]
    assert periods == [35, 7, 5], periods
    assert pairs[0] == pairs[35] == pairs[210] == (60, 102)
    print('PASS', len(pairs), 'attacks, minimal periods', periods, '1/36/211', pairs[0])
    replay = all_midi('restart', 9)
    assert replay == pairs[:len(replay)]
    print('PASS Stop, independent restart on MIDI 1, 2 and 8, steps and settings unchanged')
    print('Elapsed', round(monotonic() - start, 2), 's, audio blocks', v.audio_blocks,
          'lost in emulation', getattr(v, 'audio_lost', 0))
    return not v.stopped


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
