#!/usr/bin/env python3
"""J60a, candidate. Panel controls and ordered firmware visits.

Run a fresh virtual boot for each bank. The controlled visit case enters
the actual CFW visit, returning at the stock boundary. It measures Unicorn
callbacks, not cycles or real-time latency.
"""

from pathlib import Path
from collections import Counter
import json
import struct
import sys
import viewer
import hle
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC
from vdev_jam import main
from vdev_j60a_live import Vary, digest, listen_live


def playback(ppf, work, bank):
    rig = Vary(ppf, work, bank, repeat=True)
    b, v, s = rig.b, rig.v, rig.s
    before = len(rig.rerolls)
    draws = [rig.initial]
    incoming = []
    visits, triggers, messages, reach = listen_live(rig, True, incoming)

    def gesture(ms=8):
        v.inputs.button(b.BTN_BOT, 0)
        s.run_ms(ms)
        v.inputs.button(b.BTN_TOP, 0)
        s.run_ms(ms)
        v.inputs.encoder(1)
        s.run_ms(ms)
        v.inputs.button(b.BTN_TOP, 1)
        s.run_ms(ms)
        v.inputs.button(b.BTN_BOT, 1)
        s.run_ms(ms + 8)

    # Enter the automatic run at rest. The very first index zero counts as loop one.
    gesture(25)
    s.run_ms(92)
    assert rig.check() == draws[0] and len(rig.rerolls) == before
    print('armed', rig.seed(), flush=True)
    s.shot(str(work / 'armed.png'))
    s.tap(b.BTN_PLAY, hold_ms=18, after_ms=20)
    assert v.call_fn(rig.symbol('cfw_seq_playing'), v.profile['app'])
    reach(16)
    assert rig.check() == draws[0]
    reach(17)
    draws.append(rig.check())
    print('fifth loop', rig.seed(), list(draws[1][16:20]), flush=True)
    assert draws[0] != draws[1] and draws[0][80:] == draws[1][80:]
    assert draws[0][16:20] != draws[1][16:20]
    assert len(rig.rerolls) == before
    # Freeze B before the following loop boundary. The last active draw must
    # stay byte-identical across the boundary and through the stop.
    reach(31)
    if '--freeze-save' in sys.argv:
        # This Save must freeze B during playback. Only the next one,
        # after Stop below, may touch Undo and write the pattern.
        s.tap(4, hold_ms=32, after_ms=32)
        assert not rig.read(rig.thin + 2094, 1)[0]
    else:
        gesture()
    assert len(visits) <= 32 and rig.check() == draws[1]
    print('frozen', rig.seed(), flush=True)
    reach(36)
    assert rig.check() == draws[1]
    s.tap(b.BTN_PLAY, hold_ms=20, after_ms=95)
    assert not v.call_fn(rig.symbol('cfw_seq_playing'), v.profile['app'])
    assert len(rig.rerolls) == before and rig.check() == draws[1]
    print('boundary in/out', incoming[16][:3], visits[16][:3], flush=True)
    assert len(incoming) == len(visits)
    assert [i for i, pair in enumerate(zip(incoming, visits)) if pair[0] != pair[1]] == [16]
    assert incoming[16][:2] == visits[16][:2] and incoming[16][2:] == visits[15][2:]
    for i, (_, index, seed, plan) in enumerate(visits):
        draw = draws[i >= 16]
        assert seed == struct.unpack_from('<I', draw, 4)[0] and plan == digest(draw)
    held = Counter()
    for _, note, delta in messages:
        held[note] += delta
        assert held[note] >= 0
    assert not any(held.values())
    if rig.t:
        expected = [draws[rank > 16][16 + idx] - 128 for _, idx, rank, _, _ in triggers]
        ons = [m for _, m, delta in messages if delta == 1]
        assert ons == expected, (ons, expected)
    else:
        assert not messages
    s.shot(str(work / 'frozen.png'))
    frozen = rig.seed()
    s.tap(4, hold_ms=35, after_ms=135)
    assert len(rig.applies) == 1 and not rig.amount()
    saved = rig.snapshot()[0]
    assert saved != rig.original[0]
    assert [rig.d.param(rig.t, i, b.SP_NOTE) for i in range(4)] == [x-128 for x in draws[1][16:20]]
    assert rig.seed() != frozen
    assert sum(site == 'grid' for site, *_ in triggers) == len(visits)
    assert sum(site == 'repeat' for site, *_ in triggers) >= 1
    evidence = dict(profile=b.profile, bank=bank, image=digest(Path(ppf).read_bytes()),
                    suite=digest(Path(__file__).read_bytes()), plans=[digest(p) for p in draws],
                    helper=digest(Path(__file__).with_name('vdev_j60a_live.py').read_bytes()),
                    incoming=incoming, source=digest(rig.original[0]), printed=digest(saved), visits=visits, triggers=triggers,
                    jack=messages, applies=rig.applies, rerolls=rig.rerolls)
    (work / 'evidence.json').write_text(json.dumps(evidence, indent=1))
    print('PASS', b.profile, bank, 'live')
    return True


def run(ppf, work):
    bank = sys.argv[2]
    if '--play' in sys.argv:
        return playback(ppf, work, bank)
    rig = Vary(ppf, work, bank)
    b, v, s = rig.b, rig.v, rig.s
    a = rig.initial
    top, bottom = b.BTN_TOP, b.BTN_BOT
    events = []
    calls = len(rig.rerolls)
    lights = viewer.leds(v)
    assert len(lights) == 160
    visit = rig.symbol('cfw_cycle_visit')
    first = rig.track
    stock = b.code('fw_grid_visit')

    def frame():
        text = []
        for (word,) in struct.iter_unpack('<I', v.eve.last_dl):
            if word >> 24 == 0:
                break
            if word >> 30 == 2:
                text.append(chr(word & 127))
        return ''.join(text)

    def verify(label, status, plan, shot=False):
        text = frame()
        obs = dict(label=label, ms=v.ms, seed=rig.seed(), text=text, plan=digest(rig.plan()))
        print(label, rig.seed(), text, flush=True)
        assert rig.check() == plan
        assert ('Vary Run' in text) == status and lights == viewer.leds(v)
        assert len(rig.rerolls) == calls
        if shot:
            s.shot(str(work / (label + '.png')))
        events.append(obs)

    def chord(gap=24, inverse=False, detents=(1,), hold=False):
        def edge(key, state):
            v.inputs.button(key, state)
            if gap:
                s.run_ms(gap)
        edge(bottom, 0)
        edge(top, 0)
        if hold:
            edge(top, 2)
        for value in detents:
            v.inputs.encoder(value)
            if gap:
                s.run_ms(gap)
        for key in ((top, bottom) if inverse else (bottom, top)):
            edge(key, 1)
        s.run_ms(87)

    def probe(track, idx):
        count = []
        def meter(mu, pc, _n, _ctx):
            if pc == stock:
                mu.reg_write(UC_ARM_REG_PC, mu.reg_read(UC_ARM_REG_LR))
            else:
                count.append(pc)
        h = v.mu.hook_add(UC_HOOK_CODE, meter)
        try:
            v.mu.ctl_flush_tb()
            v.call_fn(visit, track, idx)
        finally:
            v.mu.hook_del(h)
            v.mu.ctl_flush_tb()
        assert count
        return len(count)

    chord(detents=(1, 1))
    verify('double', False, a)
    chord(hold=True)
    verify('hold', False, a)
    chord(detents=(2,))
    verify('delta', False, a)
    chord()
    verify('armed', True, a, True)
    chord(inverse=True)
    verify('frozen', False, a)
    chord()
    s.tap(4, hold_ms=42, after_ms=95)
    verify('save-freeze', False, a)
    chord()
    s.tap(b.BTN_BACK, hold_ms=42, after_ms=95)
    assert not rig.amount() and not struct.unpack_from('<I', rig.plan(), 8)[0]
    home = rig.snapshot()
    assert 'RANDOMIZE' not in frame() and rig.original[:2] == home[:2]
    assert not rig.applies and not rig.pushes and not rig.read(rig.thin + 2094, 1)[0]
    # Back releases the Randomize command by touching Note. As with Filter,
    # only the stock page label can change inside the Undo area.
    old, now = rig.original[2], home[2]
    assert old[:28] == now[:28] and old[32:] == now[32:]
    pointer = struct.unpack_from('<I', now, 28)[0]
    label = rig.read(pointer, 32).split(b'\0', 1)[0]
    assert label == b'Note', label
    print('back at zero, Note label, unchanged history', flush=True)
    rig.original = home
    s.touch(9, hold_ms=42, after_ms=91)
    s.tap(top, hold_ms=39, after_ms=68)
    s.knob(9, 100, after_ms=95)
    verify('back-restored', False, a)
    chord()
    verify('armed-again', True, a)
    s.knob(9, -100, after_ms=95)
    # The knob is still on Randomize. There is no Filter / CC page label.
    raw = struct.unpack('<f', struct.pack('<I', rig.amount()))[0]
    print('zero', raw, frame(), flush=True)
    assert 0 <= raw < 0.005 and not struct.unpack_from('<I', rig.plan(), 8)[0]
    assert 'RANDOMIZE0%' in frame()
    assert rig.original == rig.snapshot() and not rig.applies and not rig.pushes
    assert 'Vary Run' not in frame()
    s.knob(9, 100, after_ms=89)
    verify('restored', False, a)
    # The next checks inject sequencer entries synchronously at the point
    # immediately before the stock grid handler. No virtual time elapses.
    state = rig.thin + 2088
    # A value which rounds to 100% still has room to rise. The clockwise
    # click may reach the stop but must not arm until a fresh gesture.
    v.w32(rig.rnd + b.RND_AMOUNT, 0x3F7FFFFF)
    s.run_ms(53)
    assert rig.amount() == 0x3F7FFFFF, hex(rig.amount())
    chord()
    assert not rig.read(state + 6, 1)[0]
    s.knob(9, 1, after_ms=84)
    assert rig.check() == a
    # A Save press freezes the run halfway through an incomplete chord.
    # Neither the hold nor the release should reach stock.
    chord()
    assert rig.read(state + 6, 1)[0] == 3
    for key, event in ((bottom, 0), (top, 0), (4, 0), (4, 2), (4, 1), (top, 1), (bottom, 1)):
        v.inputs.button(key, event)
        s.run_ms(24)
    assert rig.check() == a and not rig.read(state + 6, 1)[0]
    print('rounded stop and held Save safe', flush=True)
    costs = {'off': probe(first, 0), 'step': probe(first, 1)}
    chord()
    verify('before-late', True, a)
    assert rig.read(state, 4) == bytes((0, 1, 0, 0)), rig.read(state, 8)
    assert rig.read(state + 6, 1) == b'\x03'
    costs['other'] = probe(first + b.BUF_TRACK_STRIDE, 0)
    assert rig.read(state, 1) == b'\0'
    for i in range(4):
        costs['count'] = probe(first, 0)
        assert rig.read(state, 1)[0] == i + 1 and rig.check() == a
        costs['nonzero'] = probe(first, 1)
        assert rig.read(state, 1)[0] == i + 1
    # Withhold the ready flag just as the foreground does during a refresh.
    v.w32(state, 4)
    costs['miss'] = probe(first, 0)
    assert rig.read(state, 4) == bytes((4, 0, 1, 0)) and rig.check() == a
    v.call_fn(rig.symbol('cfw_thin_tick'), rig.thin, rig.rnd)
    assert rig.read(state, 4) == bytes((4, 1, 0, 0))
    assert probe(first, 1) == costs['nonzero'] and rig.check() == a
    costs['switch'] = probe(first, 0)
    z = rig.check()
    assert z != a and z[80:] == a[80:] and rig.read(state, 4) == bytes((1, 0, 0, 0))
    s.run_ms(89)
    assert 'Vary late' in frame(), frame()
    s.shot(str(work / 'late.png'))
    print('ordered callbacks', costs, flush=True)
    # A delayed draw still owns the same four pads. Freezing while its
    # toast is visible must not write those pitches or push Undo.
    assert lights == viewer.leds(v)
    s.tap(4, hold_ms=32, after_ms=95)
    assert z == rig.check() and not rig.read(state + 6, 1)[0]
    assert lights == viewer.leds(v)
    # The same STOP gesture must cancel a run waiting on a real transport.
    hle.enable_audio(v)
    chord()
    s.tap(b.BTN_PLAY, hold_ms=18, after_ms=46)
    assert v.call_fn(rig.symbol('cfw_seq_playing'), v.profile['app'])
    s.tap(b.BTN_PLAY, hold_ms=27, after_ms=93)
    assert not v.call_fn(rig.symbol('cfw_seq_playing'), v.profile['app'])
    assert z == rig.check() and not rig.read(state + 6, 1)[0]
    # Type and Shift + Save must both leave Run and call stock exactly
    # once. Then Previous must recall the immediately preceding draw.
    for shifted in (False, True):
        s.tap(top, hold_ms=28, after_ms=67)
        s.knob(9, -100, after_ms=76)
        s.knob(9, 100, after_ms=76)
        draw = rig.check()
        chord()
        assert rig.read(state + 6, 1)[0] == 3
        before = len(rig.rerolls)
        if shifted:
            v.inputs.button(b.BTN_SHIFT, 0)
            s.run_ms(42)
            s.tap(4, hold_ms=28, after_ms=46)
            v.inputs.button(b.BTN_SHIFT, 1)
            s.run_ms(63)
        else:
            s.tap(bottom, hold_ms=28, after_ms=69)
            s.knob(9, 1, after_ms=84)
        assert rig.read(state + 6, 1)[0] == 2 and rig.check() != draw
        s.tap(top, hold_ms=23, after_ms=47)
        v.inputs.button(top, 0)
        s.run_ms(32)
        s.turn(1, after_ms=55)
        v.inputs.button(top, 1)
        s.run_ms(71)
        assert rig.read(state + 6, 1)[0] == 1 and rig.check() == draw
        assert len(rig.rerolls) == before + 1 and not rig.applies
        print('manual reroll and Previous', shifted, flush=True)
    evidence = dict(profile=b.profile, bank=bank, image=digest(Path(ppf).read_bytes()),
                    suite=digest(Path(__file__).read_bytes()), events=events,
                    helper=digest(Path(__file__).with_name('vdev_j60a_live.py').read_bytes()),
                    costs=costs)
    (work / 'evidence.json').write_text(json.dumps(evidence, indent=1))
    print('PASS', b.profile, bank)
    return True


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
