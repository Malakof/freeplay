#!/usr/bin/env python3
"""Measure a Vary proposal and compare all stored steps with the audition.

Private boot clone per profile. No project data or physical devices required.
"""
import struct
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SP
from vdev_jam import device, link_symbol, main


def run(ppf, work):
    d = device(ppf, work)
    v = d.vp
    rnd = d.ctrl + 0x160
    sel = v.r32(rnd + 4)
    pv = v.r32(sel + 0x5c)
    assert pv == v.r32(d.sel + 0x5c)
    pairs = v.r32(sel + 4)
    choose = link_symbol(ppf, 'cfw_rnd_step')
    state = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    tick = link_symbol(ppf, 'cfw_thin_tick')
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    affected = link_symbol(ppf, 'cfw_rnd_live')
    src = link_symbol(ppf, 'cfw_step_source')
    assert state

    def audition(amount):
        v.mu.mem_write(rnd + 0x30, struct.pack('<f', amount))
        v.call_fn(tick, state, rnd)
        return tuple(v.call_fn(v.r32(v.r32(rnd)), rnd, st, 6, notes[i]) for i, st in enumerate(cells))

    def snapshot():
        return [bytes(v.mu.mem_read(st, 42)) for st in cells]

    for track in (0, 8):
        v.mu.mem_write(sel + 0x84, bytes([int(track == 8)]))
        cells = [d.step(track, i) for i in range(16)]
        notes = tuple([48, 48, 55, 60] * 3 + [41, 83, 69, 72])
        for i, st in enumerate(cells):
            v.call_fn(d.vfn(st, 8), st, int(i != 15))
            for field, value in [(6, notes[i]), (0, 80 if track else 6600), (20, i % 4)]:
                v.call_fn(d.vfn(st, 16), st, field, value)
            if track:
                v.call_fn(d.vfn(st, 16), st, 10, int(i == 12) * 3)
                if i == 13:
                    v.call_fn(d.vfn(st, 0x30), st, 10)
            elif i in (12, 13):
                v.call_fn(d.vfn(st, 8), st, 0)
        v.mu.mem_write(cells[14] + 41, bytes([v.mu.mem_read(cells[14] + 41, 1)[0] | 16]))
        v.mu.mem_write(pairs, bytes(b for i in range(16) for b in (track, i)))
        v.w32(pairs + 0x800, 16)
        v.w32((v.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        v.call_fn(choose, rnd, -60)
        v.call_fn(choose, rnd, 60)
        assert not v.stopped
        original = snapshot()
        proposals = set()
        for seed in range(10):
            v.w32(rnd + 16, (seed * 2654435761) & 0xffffffff)
            previous = audition(0)
            assert previous == notes
            before = set()
            for pct, count in [(0.25, 3), (0.50, 6), (0.75, 9), (1.0, 12)]:
                row = audition(pct)
                active = {i for i, st in enumerate(cells) if v.call_fn(affected, rnd, st, 6, 0)}
                assert len(active) == count and before <= active <= set(range(12)), (pct, row, active)
                assert all(row[i] == previous[i] for i in before)
                assert set(row[:12]) <= set(notes[:12]) and row[12:] == notes[12:]
                assert all(v.call_fn(src, st) == st for st in cells)
                assert original == snapshot()
                previous, before = row, active
            proposals.add(row)
        assert len(proposals) >= 8, proposals
        print('PASS track', track, 'ten seeds, stable dose, membership, locks, chords and gaps')
        # Count emulated callbacks at a real Note getter, not CPU cycles.
        trace = []
        hook = v.mu.hook_add(UC_HOOK_CODE, lambda cpu, *_: trace.append(cpu.reg_read(UC_ARM_REG_CPSR) & 128))
        v.mu.ctl_flush_tb()
        try:
            v.call_fn(v.r32(v.r32(rnd)), rnd, cells[0], 6, notes[0])
            print('Note callbacks', len(trace))
            assert 0 < len(trace) <= 2100
        finally:
            v.mu.hook_del(hook)
        v.w32(pairs + 0x800, 15)
        v.call_fn(apply, rnd, pv)
        assert snapshot() == original, 'stale selection was written'
        v.w32(pairs + 0x800, 16)
        assert audition(0) == notes
        row = audition(1)
        assert row != notes
        # The dose can change in the same foreground pass as Save, before
        # the next plan is published. Only the audible plan can be saved.
        v.mu.mem_write(rnd + 0x30, struct.pack('<f', 0.5))
        heard = tuple(v.call_fn(v.r32(v.r32(rnd)), rnd, st, 6, notes[i]) for i, st in enumerate(cells))
        assert heard == row
        v.call_fn(apply, rnd, pv)
        assert tuple(d.param(track, i, 6) for i in range(16)) == row
        for a, b in zip(original, snapshot()):
            assert sum(x != y for x, y in zip(a, b)) <= 1, (a, b)
        assert not v.r32(rnd + 0x30) and not v.stopped
        print('PASS track', track, 'stale Save, zero, same-pass Save matches audition, only Note changed')
    return True


if __name__ == '__main__':
    main(run)
