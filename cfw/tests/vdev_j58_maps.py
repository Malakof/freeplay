#!/usr/bin/env python3
"""Compare step maps and the full applied payload with a reference build.

Run separately per image and profile, then compare the 'PASS map digest'
lines across builds. --vary adds boundary and edit timing probes.
"""
from hashlib import sha256
import struct
import sys
import boards
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
from vdev_jam import device, link_symbol, main
from vdev_midifx import PLAY


def idle(v, irq, depth):
    assert not v.stopped and v.inputs.idle() and v.async_ctx is None
    assert not v.ipsr and not v.sysregs['basepri'] and not getattr(v, 'owed_ticks', 0)
    assert not v.r32(depth) and v.nvic_enabled(irq) and not v.irq_blocked(irq)


def foreground(v, irq, depth):
    # device() can pause mid-edit at 250 ms. Resume stock to the first
    # input poll before injecting anything, never skip a bad poll.
    poll = v.profile['input_poll'] & ~1
    assert not v.subticks and v.inputs.idle() and v.async_ctx is None
    seen = []

    def pause(mu, pc, _n, _ctx):
        seen.append(pc)
        mu.emu_stop()
        idle(v, irq, depth)

    hook = v.mu.hook_add(UC_HOOK_CODE, pause, begin=poll, end=poll)
    try:
        v.mu.ctl_flush_tb()
        for _ in range(512):
            v.run(250, chunk=250)
            if seen or v.stopped:
                break
    finally:
        v.mu.hook_del(hook)
    assert seen == [poll] and v.pc() == poll, (seen, v.pc(), v.stopped)
    idle(v, irq, depth)


def check_trace(trace, points, writes, expected, off, on, k66):
    primask, depth, masked, ipsr = zip(*trace)
    print('Save callbacks', len(trace), 'audio mask calls', points, 'PRIMASK', sum(primask))
    assert points and len(points) % 2 == 0
    assert [pc for _, pc, _ in points] == [off, on] * (len(points) // 2)
    # call_fn restores CPSR on return. Check the last instruction inside
    # the call too. M7 gates the audio NVIC channel, K66 uses PRIMASK.
    assert not any(ipsr) and not masked[0] and not masked[-1]
    assert not depth[0] and not depth[-1]
    assert all(not d or blocked for d, blocked in zip(depth, masked))
    if k66:
        assert primask == masked
    else:
        assert not any(primask)
    edges = [i for i in range(1, len(trace)) if masked[i] != masked[i-1]]
    assert len(edges) == len(points), edges
    for j, (i, pc, _) in enumerate(points):
        limit = points[j+1][0] if j+1 < len(points) else len(trace)
        assert i < edges[j] < limit and masked[edges[j]] == (pc == off)
    assert expected and [args for _, args in writes] == expected, writes
    assert all(depth[i] == 1 and masked[i] for i, _ in writes), 'unprotected Note setter'
    print('audio off windows', [end-start for start, end in zip(edges[::2], edges[1::2])],
          'Note writes', len(writes), 'depth 1')


def run(ppf, work):
    d = device(ppf, work)
    v = d.vp
    b = boards.of(v)
    irq, depth = v.profile.get('audio_irq', 0), b.sym('fw_edit_lock_depth')
    foreground(v, irq, depth)
    rnd = d.ctrl + 0x160
    sel = v.r32(rnd + 4)
    pv = v.r32(sel + 0x5c)
    pairs = v.r32(sel + 4)
    choose = link_symbol(ppf, 'cfw_rnd_step')
    state = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    tick = link_symbol(ppf, 'cfw_thin_tick')
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    src = link_symbol(ppf, 'cfw_step_source')
    assert state
    length = v.call_fn(d.vfn(pv, 0), pv, 8) + (0xc0 if PLAY else 0xcc)
    v.w32(length, 64)
    v.mu.mem_write(sel + 0x84, bytes([1]))
    cells = [d.step(8, i) for i in range(64)]
    assert cells[-1] == cells[0] + 63 * 42
    v.mu.mem_write(pairs, bytes(b for i in range(64) for b in (8, i)))
    v.w32(pairs + 0x800, 64)
    for i, st in enumerate(cells):
        v.call_fn(d.vfn(st, 8), st, int(i % 3 != 0))
        for k, value in [(6, i + 32), (0, 80 + i % 10), (10, 0)]:
            v.call_fn(d.vfn(st, 16), st, k, value)

    def plan(mode, amount, seed):
        v.w32(rnd + 0x30, 0)
        v.call_fn(tick, state, rnd)
        v.call_fn(choose, rnd, -60)
        v.call_fn(choose, rnd, mode)
        v.w32(rnd + 16, seed)
        v.mu.mem_write(rnd + 0x30, struct.pack('<f', amount))
        v.call_fn(tick, state, rnd)
        return state + 8 + v.r32(state + 4) * 1040 + 16

    def snapshot():
        return bytes(v.mu.mem_read(cells[0], 42 * 64))

    before = snapshot()
    digest = sha256()
    for pos in (9, 10, 11):
        for amount in (.25, .75, 1):
            for seed in (0, 42, 0xffffffff):
                v.mu.mem_write(cells[0], before)
                base = plan(3 + pos, amount, seed)
                digest.update(v.mu.mem_read(base, 1024))
                assert snapshot() == before
                v.call_fn(apply, rnd, pv)
                assert snapshot() != before
                digest.update(snapshot())
    print('PASS map digest', digest.hexdigest())
    if '--vary' not in sys.argv:
        return not v.stopped

    for i, st in enumerate(cells):
        v.call_fn(d.vfn(st, 8), st, 1)
        v.call_fn(d.vfn(st, 16), st, 6, 127 if i < 32 else 35)
    v.call_fn(d.vfn(cells[0], 16), cells[0], 6, 11)
    assert d.param(8, 0, 6) < 12
    # At least two distinct eligible pitches are required. Keep 127 in
    # the material, including an actual published proposal for that pitch.
    v.call_fn(d.vfn(cells[4], 16), cells[4], 6, 35)
    before = snapshot()
    v.w32(length, 5)
    base = plan(60, 1, 41)
    values = v.mu.mem_read(base, 64)
    assert not values[0] and 255 in values[1:5] and not any(values[5:])
    assert set(values[1:5]) <= {128 + 35, 255}
    assert all(v.call_fn(src, st) == st for st in cells), 'Vary confused 127 with Thin mute'
    v.w32(length, 64)
    v.call_fn(apply, rnd, pv)
    assert snapshot() == before
    print('PASS note 127, No Note, short track, refusal after length change')
    v.mu.mem_write(pairs + 2, bytes([9, 1]))
    plan(60, 1, 42)
    assert not v.r32(rnd + 0x30) and snapshot() == before
    v.mu.mem_write(pairs + 2, bytes([8, 1]))
    plan(60, 1, 43)
    v.call_fn(apply, rnd, pv + 4)
    assert snapshot() == before
    plan(60, 1, 44)
    v.call_fn(d.vfn(cells[2], 16), cells[2], 6, 60)
    edited = snapshot()
    v.call_fn(apply, rnd, pv)
    assert snapshot() == edited
    print('PASS multiple rows, wrong pattern and edited source rejected')
    v.mu.mem_write(cells[0], before)
    v.call_fn(d.vfn(cells[0], 16), cells[0], 6, 64)
    base = plan(60, 1, 45)
    at_save = snapshot()
    preview, original = [v.mu.mem_read(base + k*b.NUM_STEPS, b.NUM_STEPS) for k in (0, 1)]
    expected = [(st, b.SP_NOTE, preview[i]-128) for i, st in enumerate(cells)
                if preview[i] and preview[i] != original[i]]
    trace, points, writes = [], [], []
    off, on = [b.code(name) for name in ('fw_audio_irq_off', 'fw_audio_irq_on')]
    setter = d.vfn(cells[0], b.STEP_VT_SET_PARAM) & ~1
    idle(v, irq, depth)

    def count(mu, pc, _n, _ctx):
        if pc in (off, on):
            points.append((len(trace), pc, hex(mu.reg_read(UC_ARM_REG_LR))))
        if pc == setter:
            args = tuple(mu.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2))
            writes.append((len(trace), args))
        assert not v.sysregs['basepri']
        blocked = v.irq_blocked(irq) or not v.nvic_enabled(irq)
        trace.append((v.irq_masked(), v.r32(depth), blocked, v.ipsr))

    hook = v.mu.hook_add(UC_HOOK_CODE, count)
    v.mu.ctl_flush_tb()
    try:
        v.call_fn(apply, rnd, pv, max_insns=200000)
    finally:
        v.mu.hook_del(hook)
    check_trace(trace, points, writes, expected, off, on, v.k66)
    idle(v, irq, depth)
    assert snapshot() != before and snapshot() != at_save and not v.stopped
    return True


if __name__ == '__main__':
    main(run)
