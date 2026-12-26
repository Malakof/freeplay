#!/usr/bin/env python3
"""Measure a real monophonic sequencer pass against the ephemeral Loop history.

Run with a C05 PPF and its matching private virtual device snapshot.
The stopped eligibility check is a host model with no copy operation.
"""
from dataclasses import dataclass, replace
import struct
from unicorn.arm_const import UC_ARM_REG_R1
import boards
import hle
from vdev_jam import device, jack, link_symbol, main, midi
from vdev_midifx import BTN_PLAY, STOCK_HANDLER, MFX_PTR


@dataclass(frozen=True)
class Pass:
    positions: tuple
    events: tuple
    length: int
    stopped: bool = True
    complete: bool = True
    loss: bool = False
    source_changed: bool = False
    occupied: bool = False
    pulses_busy: bool = False
    lock: bool = False
    effect: str = ''


def eligible(take):
    if (not take.stopped or not take.complete or take.loss or take.source_changed or
            take.occupied or take.pulses_busy or take.lock or take.effect or
            not 1 <= take.length <= 64 or take.positions != tuple(range(take.length))):
        return False
    # Deliberately narrow fixture. Every step has one attack and a matching Off.
    if len(take.events) != 2 * take.length:
        return False
    previous = -1
    for i in range(0, len(take.events), 2):
        on, off = take.events[i:i + 2]
        if (on[0] != 4 or off[0] != 5 or on[1:3] != off[1:3] or on[3] < previous or
                off[3] <= on[3] or on[4] != 9 or on[2] != 0):
            return False
        previous = off[3]
    return True


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    j = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    buf = v.r32(j)
    tr = v.call_fn(d.vfn(buf, 0), buf, 8)
    mx = v.r32(v.profile['cfw_ram'] + MFX_PTR)
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    midi(d)
    jack(d, 0, 60)
    original = bytes(v.mu.mem_read(d.step(8, 0) + 4, b.BUF_STEP_SIZE - 4))
    for k in range(16):
        st = d.step(8, k)
        v.mu.mem_write(st + 4, original)
        v.call_fn(d.vfn(st, 0x10), st, 6, 60 + k)
        v.call_fn(d.vfn(st, 0x10), st, 1, 8)
        assert d.is_on(8, k)
    events = []
    histories = []

    def sent(cpu):
        data = bytes(cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8))
        if data[0] not in (4, 5):
            return
        now, beat = cpu.r32(mx + 4), cpu.r32(mx + 8)
        events.append((data[0], data[6], data[4], now, cpu.mu.mem_read(j + 71, 1)[0]))
        if data[0] == 4:
            history = [struct.unpack('<IIBBBBBBBB', cpu.mu.mem_read(j + 864 + i * 16, 16)) for i in range(32)]
            histories.append(sorted((h[0], h[3]) for h in history if h[4] and 0 < now - h[0] <= beat))

    v.hook_addr(STOCK_HANDLER, sent)
    hle.enable_audio(v)
    for length in (15, 16):
        events.clear()
        histories.clear()
        v.call_fn(d.vfn(tr, 0x28), tr, length)
        assert v.call_fn(d.vfn(tr, b.TRACK_VT_LEN), tr) == length
        before = (bytes(v.mu.mem_read(save, 2376)), bytes(v.mu.mem_read(d.step(8, 0), 16 * b.BUF_STEP_SIZE)))
        s.tap(BTN_PLAY, hold_ms=40, after_ms=150)
        for _ in range(30):
            if len(histories) > length:
                break
            s.run_ms(110)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=150)
        attacks = [r for r in events if r[0] == 4]
        print('pass', length, 'events', events[:length * 2 + 1], flush=True)
        assert [r[1] for r in attacks[:length + 1]] == [*range(60, 60 + length), 60]
        returned = histories[length]
        beat = v.r32(mx + 8)
        expected = [(r[3], r[1]) for r in attacks[:length] if 0 < attacks[length][3] - r[3] <= beat]
        assert returned == expected and 0 < len(returned) < length, returned
        assert not any(v.mu.mem_read(j + 864 + i * 16 + 10, 1)[0] for i in range(32))
        assert before == (bytes(v.mu.mem_read(save, 2376)), bytes(v.mu.mem_read(d.step(8, 0), 16 * b.BUF_STEP_SIZE)))
        first = tuple(events[:2 * length])
        model = Pass(tuple(r[1] - 60 for r in attacks[:length]), first, length)
        assert eligible(model)
        bad = [replace(model, **{k: True}) for k in ('loss', 'source_changed', 'occupied', 'pulses_busy', 'lock')]
        bad.extend(replace(model, effect=k) for k in ('ARP', 'Repeat', 'Echo', 'Swap', 'Scatter', 'Strum', 'chord'))
        bad.extend([replace(model, events=first[:-1]), replace(model, stopped=False),
                    replace(model, positions=model.positions[:-1]), replace(model, complete=False),
                    replace(model, events=first + (events[length * 2],)),
                    replace(model, events=(first[0][:4] + (0,),) + first[1:]),
                    replace(model, events=(first[0], first[2], first[1]) + first[3:])])
        assert all(not eligible(candidate) for candidate in bad)
        print('PASS length', length, 'within one beat at return', returned, 'Stop clears Loop, model refusals', len(bad))
    return True


if __name__ == '__main__':
    main(run)
