#!/usr/bin/env python3
"""J60a, four manual Vary changes between four-loop phrases. No automatic mode.

Run each bank on a fresh J79 virtual boot. Stock setters prepare the short row.
The real transport drives visits, Repeat and Jack. Only panel inputs change draws.
"""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

import boards
import hle
from trace_fill_order import hook_triggers
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_cycles_grid import VISIT
from vdev_jam import device, link_symbol, main, midi, vary_mode


def digest(data):
    return sha256(data).hexdigest()


class Vary:
    def __init__(self, ppf, work, bank, repeat=False):
        assert bank in ('sample', 'midi')
        self.ppf = ppf
        self.t = t = 8 if bank == 'midi' else 0
        self.d = d = device(ppf, work)
        self.s = s = d.s
        self.v = v = d.vp
        self.b = b = boards.of(v)
        if repeat:
            # At 240 BPM each sixteenth is about 62 ms.
            s.turn(120, after_ms=70)
        self.rnd = d.ctrl + b.CTRL_RND
        self.thin = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
        if t:
            midi(d)
            s.knob(2, -40, after_ms=95)
        s.pad(0, 0, hold_ms=35, after_ms=95)
        self.pv = pv = v.r32(d.sel + b.SEL_PVIEW)
        self.track = tr = v.call_fn(d.vfn(pv, 0), pv, t)
        assert tr == pv + 0x10 + t * b.BUF_TRACK_STRIDE
        v.call_fn(d.vfn(tr, 0x28), tr, 4)
        assert v.call_fn(d.vfn(tr, b.TRACK_VT_LEN), tr) == 4
        for i, n in enumerate((48, 52, 55, 60)):
            st = d.step(t, i)
            v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
            fields = [(b.SP_NOTE, n), (b.SP_VOLUME, 92 if t else 6400)]
            if t:
                fields.extend([(b.SP_DEVICE, 0), (b.SP_CHORD, 0), (1, 24)])
            if repeat and i == 0:
                fields.extend([(16, 1), (17, 1)])
            for key, value in fields:
                v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, key, value)
        s.pad(0, b.SELECT_COL, hold_ms=40, after_ms=95)
        self.original = self.snapshot()
        self.rerolls, self.applies, self.pushes = [], [], []
        v.hook_addr(b.code('fw_undo_push'), lambda cpu: self.pushes.append(v.ms))
        v.hook_addr(b.code('fw_rnd_reroll'), lambda cpu: self.rerolls.append((v.ms, self.seed())))
        v.hook_addr(self.symbol('cfw_rnd_apply') & ~1, lambda cpu: self.applies.append(v.ms))
        v.mu.ctl_flush_tb()
        s.touch(9, hold_ms=40, after_ms=85)
        s.tap(b.BTN_BOT, hold_ms=35, after_ms=72)
        s.knob(9, 40, after_ms=91)
        s.tap(b.BTN_TOP, hold_ms=35, after_ms=72)
        s.knob(9, 100, after_ms=100)
        self.initial = self.check()

    def symbol(self, name):
        return link_symbol(self.ppf, name)

    def read(self, addr, n):
        return bytes(self.v.mu.mem_read(addr, n))

    def snapshot(self):
        v, b, d = self.v, self.b, self.d
        assert self.pv == v.r32(d.sel + b.SEL_PVIEW)
        ptr = v.r32(d.sel + b.SEL_PAIRS)
        assert v.r32(ptr + 0x800) == 64 and v.r32(d.sel + b.SEL_TRACKS) & 0xFFFF == 1 << self.t
        pairs = self.read(ptr, 128)
        assert set(zip(pairs[::2], pairs[1::2])) == {(self.t, i) for i in range(64)}
        grid = b''.join(
            self.read(self.pv + b.BUF_STEP0 + i * b.BUF_TRACK_STRIDE, 64 * b.BUF_STEP_SIZE) for i in range(16)
        )
        return grid, pairs, self.read(d.ctrl + b.CTRL_UNDO, b.CTRL_KNOB - b.CTRL_UNDO)

    def plan(self):
        index = self.v.r32(self.thin + 4)
        assert index in (0, 1)
        return self.read(self.thin + 8 + index * 1040, 1040)

    def seed(self):
        return self.v.r32(self.rnd + self.b.RND_SEED)

    def amount(self):
        return self.v.r32(self.rnd + self.b.RND_AMOUNT)

    def check(self, active=True):
        now = self.snapshot()
        assert self.original[:2] == now[:2] and not self.applies and not self.pushes and not self.v.stopped
        if active:
            assert self.original[2] == now[2]
        else:
            # Touching knob 11 sets the stock page label even without an edit.
            base, undo = self.original[2], now[2]
            assert base[:28] == undo[:28] and base[32:] == undo[32:]
            pointer = struct.unpack_from('<I', undo, 28)[0]
            self.exit_label = self.read(pointer, 32).split(b'\0', 1)[0].decode('ascii')
            assert self.exit_label == ('CC' if self.t else 'Filter Cutoff'), self.exit_label
        p = self.plan()
        if active:
            assert self.amount() == 0x3F800000
            assert struct.unpack_from('<IIII', p) == (self.pv, self.seed(), self.amount(), vary_mode(self.t))
            assert p[80:144] == bytes([176, 180, 183, 188]).ljust(64, b'\0')
            assert p[144:155] == bytes([self.t + 1, 4] + [255] * 8 + [1])
            assert set(p[16:20]) <= set(p[80:84]) and not any(p[20:80])
        else:
            assert not self.amount() and not struct.unpack_from('<I', p, 8)[0]
        return p


def costs(rig):
    """Count callbacks through the actual CFW entry, excluding the stock visit."""
    v, b = rig.v, rig.b
    stop = b.code('fw_grid_visit')
    events = []
    addr = 0x0FFE1000
    v.mu.mem_map(addr, 4096)

    def measure(mu, pc, _n, _ctx):
        if pc == stop:
            mu.reg_write(UC_ARM_REG_PC, mu.reg_read(UC_ARM_REG_LR))
            return
        events.append(pc)

    readings = {}
    hook = v.mu.hook_add(UC_HOOK_CODE, measure)
    try:
        v.mu.ctl_flush_tb()
        for idx in (0, 1):
            events.clear()
            v.call_fn(rig.symbol('cfw_cycle_visit'), rig.track, idx)
            readings['visit-' + str(idx)] = len(events)
            st = rig.d.step(rig.t, idx)
            v.w32(addr, rig.initial[80 + idx] - 128)
            events.clear()
            assert v.call_fn(rig.symbol('cfw_vary_live'), rig.rnd, st, addr) == 1
            readings['vary-' + str(idx)] = len(events)
            assert v.r32(addr) == rig.initial[16 + idx] - 128
        # Force the normal foreground refresh without altering the source.
        v.w32(rig.thin, (v.r32(b.sym('fw_millis')) - 40) & 0xFFFFFFFF)
        events.clear()
        v.call_fn(rig.symbol('cfw_thin_tick'), rig.thin, rig.rnd)
        readings['foreground'] = len(events)
        assert min(readings.values()) > 0 and rig.check() == rig.initial
    finally:
        v.mu.hook_del(hook)
        v.mu.ctl_flush_tb()
        v.mu.mem_unmap(addr, 4096)
    return readings


def listen_live(rig, repeat, incoming=None):
    ppf, s, v, b = rig.ppf, rig.s, rig.v, rig.b
    visits, triggers, messages = [], [], []

    def visit(cpu, trace=visits):
        tr, index = (cpu.mu.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1))
        if tr == rig.track:
            assert index == len(trace) % 4
            trace.append((cpu.audio_blocks, index, rig.seed(), digest(rig.plan())))

    def trigger(cpu, site, _caller):
        st = cpu.mu.reg_read(UC_ARM_REG_R0)
        t, off = divmod(st - rig.pv - b.BUF_STEP0, b.BUF_TRACK_STRIDE)
        if t == rig.t:
            idx, rem = divmod(off, b.BUF_STEP_SIZE)
            assert not rem and idx < 4 and visits
            if site == 'grid':
                assert visits[-1][:2] == (cpu.audio_blocks, idx)
            else:
                assert repeat and site == 'repeat' and idx == 0
            triggers.append((site, idx, len(visits), cpu.audio_blocks, rig.seed()))

    def listen(cpu):
        m = rig.read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5) and not m[4]:
            messages.append((cpu.audio_blocks, m[6], 1 if m[0] == 4 and m[7] else -1))

    def reach(count):
        for _ in range(250):
            if len(visits) >= count:
                break
            s.run_ms(8)
        assert len(visits) == count, (len(visits), count)

    # VISIT is the branch *to* the CFW callback. The stock handler sees
    # the published plan after the callback has counted the downbeat.
    if incoming is not None:
        v.hook_addr(VISIT[b.profile], lambda cpu: visit(cpu, incoming))
    v.hook_addr(b.code('fw_grid_visit'), visit)
    hook_triggers(v, ppf, trigger, require_split=True)
    v.hook_addr(b.code('fw_midi_jack'), listen)
    hle.enable_audio(v)
    v.mu.ctl_flush_tb()
    return visits, triggers, messages, reach


def run(ppf, work):
    bank = sys.argv[2]
    repeat = '--plain' not in sys.argv
    rig = Vary(ppf, work, bank, repeat)
    s, v, b = rig.s, rig.v, rig.b
    measured = costs(rig)
    print('isolated Unicorn callbacks', measured, flush=True)
    s.tap(b.BTN_BOT, hold_ms=35, after_ms=75)
    draws = [rig.check()]
    moves = []
    before = len(rig.rerolls)
    assert before == 1
    visits, triggers, messages, reach = listen_live(rig, repeat)
    s.tap(b.BTN_PLAY, hold_ms=36, after_ms=38)
    assert v.call_fn(rig.symbol('cfw_seq_playing'), v.profile['app'])
    for n in range(4):
        # The last physical step has sounded. There is one step left
        # before the next downbeat, including for both key release orders.
        row = 16 * (n + 1)
        reach(row)
        prior = rig.seed()
        assert rig.check() == draws[-1]
        stamp = v.ms
        if n % 2:
            order = (4, b.BTN_SHIFT) if n == 1 else (b.BTN_SHIFT, 4)
            for key, up in [(b.BTN_SHIFT, 0), (4, 0), (order[0], 1), (order[1], 1)]:
                v.inputs.button(key, up)
                s.run_ms(10)
        else:
            s.knob(9, 1, after_ms=40)
        assert len(visits) == row and len(rig.rerolls) == before + n + 1
        assert rig.rerolls[-1][1] == prior and rig.seed() != prior
        draws.append(rig.check())
        moves.append((row, stamp, v.ms, rig.seed()))
        print('manual', moves[-1], 'pitches', list(draws[-1][16:20]), flush=True)
        reach(row + 1)
        assert visits[-1][2:] == (rig.seed(), digest(draws[-1]))
    # Keep the last draw until the middle of the next phrase. Leave the
    # page with a Filter / CC touch and play past the next four-loop boundary.
    reach(70)
    last = rig.seed()
    assert rig.check() == draws[-1]
    s.touch(11, hold_ms=18, after_ms=28)
    rig.check(False)
    reach(82)
    rig.check(False)
    s.tap(b.BTN_PLAY, hold_ms=40, after_ms=170)
    assert not v.call_fn(rig.symbol('cfw_seq_playing'), v.profile['app'])
    assert rig.seed() == last and len(rig.rerolls) == before + 4
    rig.check(False)
    for i, (_, index, seed, plan) in enumerate(visits):
        if i < 70:
            draw = draws[i // 16]
            assert seed == struct.unpack_from('<I', draw, 4)[0] and plan == digest(draw)
        else:
            assert seed == last
    grid = [tr for tr in triggers if tr[0] == 'grid']
    repeats = [tr for tr in triggers if tr[0] == 'repeat']
    assert len(grid) == len(visits) and bool(repeats) == repeat
    on = [note for _, note, delta in messages if delta == 1]
    print('grid', len(grid), 'repeat', len(repeats), 'on', len(on), flush=True)
    if rig.t:
        expected = [
            (draws[(rank - 1) // 16] if rank <= 70 else draws[-1])[(16 if rank <= 70 else 80) + idx] - 128
            for _, idx, rank, _, _ in triggers
        ]
        assert on == expected, (on, expected)
        held = Counter()
        for _, note, delta in messages:
            held[note] += delta
            assert held[note] >= 0
        assert not any(held.values())
    else:
        assert not messages
    result = dict(
        profile=b.profile,
        image=digest(Path(ppf).read_bytes()),
        suite=digest(Path(__file__).read_bytes()),
        bank=bank,
        repeat=repeat,
        costs=measured,
        source=digest(rig.original[0]),
        selection=digest(rig.original[1]),
        rerolls=rig.rerolls,
        moves=moves,
        plans=[digest(p) for p in draws],
        visits=visits,
        triggers=triggers,
        jack=messages,
        applies=rig.applies,
        pushes=rig.pushes,
        exit_label=rig.exit_label,
    )
    (work / 'evidence.json').write_text(json.dumps(result, indent=1))
    print('PASS', b.profile, bank, 'manual four', flush=True)
    return True


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
