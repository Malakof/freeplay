#!/usr/bin/env python3
"""P-Lock and Rnd Cutoff CC. Four passes with alternating conditions.

Each virtual Jack channel uses a locked step followed by an ordinary control
with the same actions. Track the decision and actual randomizer calls as
well as the outgoing CC. A draw can legitimately pick the original value.
"""
from collections import Counter, defaultdict

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R0 as R0, UC_ARM_REG_R1 as R1
from unicorn.arm_const import UC_ARM_REG_R2 as R2, UC_ARM_REG_SP as SP
from trace_fill_order import hook_triggers
from vdev_jam import main, device, link_symbol


def run(ppf, work):
    d = device(ppf, work)
    v, s = d.vp, d.s
    b = boards.of(v)
    steps = {}
    # Play 1 | Skip 1 = 11, Skip 1 | Play 1 = 27. Channel 1 has Play Step only.
    # Rnd Cutoff CC belongs to exactly one pair on each of channels 2 to 6.
    routes = [(0, 0), (1, 11), (2, 11), (2, 27), (3, 11), (3, 27)]
    for n, (pair, condition) in enumerate(routes):
        track = 8 + n
        stream = v.r32(d.sel + b.SEL_PVIEW)
        row = v.call_fn(d.vfn(stream, 0), stream, track)
        v.call_fn(d.vfn(row, 0x28), row, 2)
        assert v.call_fn(d.vfn(row, b.TRACK_VT_LEN), row) == 2
        for i in (0, 1):
            st = d.step(track, i)
            assert not d.is_on(track, i)
            steps[st] = (n, i)
            v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
            for k, x in [(0, 80), (1, 12), (2, 40 + n + 40*i), (6, 60 + n),
                         (9, n), (10, 0), (18, 11), (19, 4 if pair == 1 else 0)]:
                v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, k, x)
                assert d.param(track, i, k) == x
            extra = bytearray(8)
            extra[3] = 1 - i
            if pair >= 2:
                extra[pair - 1], extra[pair + 2] = condition, 4
            v.mu.mem_write(d.out_word, bytes(extra))
            v.call_fn(link_symbol(ppf, 'cfw_cx_put'), st, d.out_word)
            v.mu.mem_write(d.out_word, bytes(8))
            v.call_fn(link_symbol(ppf, 'cfw_cx_get'), st, d.out_word)
            assert bytes(v.mu.mem_read(d.out_word, 8)) == bytes(extra)

    def saved():
        return [bytes(v.mu.mem_read(q, b.BUF_STEP_SIZE)) for q in steps]

    reg = v.mu.reg_read
    trace = defaultdict(list)
    notes = Counter()

    def record(st, *event):
        if st in steps:
            n, i = steps[st]
            trace[v.audio_blocks, n].append((event[0], i, *event[1:]))

    def randomizer(cpu):
        st = reg(R1)
        if st in steps and reg(R2) == 2:
            record(st, 'draw', v.mu.mem_read(st + b.STEP_ACT, 1)[0], v.mu.mem_read(reg(SP), 1)[0])

    def jack(cpu):
        msg = cpu.mu.mem_read(reg(R1), 8)
        kind, ch, p, x = msg[0], msg[4], msg[6], msg[7]
        if kind == 6 and p == 74:
            trace[v.audio_blocks, ch].append(('cc', x))
        if kind in (4, 5):
            if kind == 4 and x:
                trace[v.audio_blocks, ch].append(('note', p))
                notes[ch, p] += 1
            else:
                notes[ch, p] -= 1
                assert notes[ch, p] >= 0

    before = saved()
    hook_triggers(v, ppf, lambda cpu, site, caller: record(reg(R0), site), require_split=True)
    v.hook_addr(link_symbol(ppf, 'cfw_chance_more') & ~1,
                lambda cpu: record(reg(R0), 'decision', reg(R2) & 255))
    v.hook_addr(b.code('fw_rnd_mod'), randomizer)
    v.hook_addr(b.code('fw_midi_jack'), jack)
    v.mu.ctl_flush_tb()
    hle.enable_audio(v)
    s.run_ms(40)
    assert not trace
    s.tap(b.BTN_PLAY, hold_ms=30, after_ms=936)
    s.tap(b.BTN_PLAY, hold_ms=32, after_ms=110)
    assert not v.stopped and saved() == before and not any(notes.values())
    visits = Counter()
    for (block, n), events in trace.items():
        print(block, n, events)
        tag, i = events[0]
        assert tag == 'grid' and i in (0, 1)
        visits[n, i] += 1
        first = visits[n, i] % 2
        pair, condition = routes[n]
        assert ('decision', i, first) in events
        passed = bool(pair and first == int(condition == 11))
        send = bool(pair or first)
        values = [e[1] for e in events if e[0] == 'cc']
        assert len(values) == int(send)
        assert [e[1] for e in events if e[0] == 'note'] == ([60 + n] if i and send else [])
        assert events.count(('draw', i, 4, 1)) == int(passed), (block, n, i, passed, events)
        if send and not passed:
            assert values == [40 + n + 40*i], events
    assert len(visits) == 2*len(routes) and set(visits.values()) == {4}
    print('PASS 48 steps, alternating CC actions per pair, silent locks, paired note ends, unchanged steps')
    return True


if __name__ == '__main__':
    main(run)
