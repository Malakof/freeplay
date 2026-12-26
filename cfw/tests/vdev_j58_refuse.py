#!/usr/bin/env python3
"""J58. Reject invalid rows, unvarying material and stale Save with feedback."""
from unicorn.arm_const import UC_ARM_REG_R0
from vdev_jam import device, link_symbol, main
from vdev_menutree import cstr


def run(ppf, work):
    d = device(ppf, work)
    v = d.vp
    rnd, sel = d.ctrl + 0x160, d.sel
    assert sel == v.r32(rnd + 4)
    pv, pairs = v.r32(sel + 0x5c), v.r32(sel + 4)
    state = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    tick = link_symbol(ppf, 'cfw_thin_tick')
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    choose = link_symbol(ppf, 'cfw_rnd_step')
    reported, failures = [], []
    v.hook_addr(link_symbol(ppf, 'cfw_toast'),
                lambda cpu: reported.append(cstr(cpu, cpu.mu.reg_read(UC_ARM_REG_R0))))

    def snapshot():
        return [bytes(v.mu.mem_read(d.step(t, i), 42)) for t in (0, 8) for i in range(64)]

    def select(data):
        v.mu.mem_write(pairs, bytes(data))
        v.w32(pairs + 0x800, len(data) // 2)

    def verify(case, msg, before):
        print(case, reported, hex(v.r32(rnd + 48)))
        if not (reported == [msg] and not v.r32(rnd + 48) and snapshot() == before):
            failures.append(case)

    for t in (0, 8):
        v.mu.mem_write(sel + 0x84, bytes([int(t != 0)]))
        v.call_fn(choose, rnd, -60)
        v.call_fn(choose, rnd, 60)
        for i in range(3):
            st = d.step(t, i)
            v.call_fn(d.vfn(st, 8), st, 1)
            v.call_fn(d.vfn(st, 16), st, 6, (48, 48, 60)[i])
            if t:
                v.call_fn(d.vfn(st, 16), st, 10, 0)
        for name, row, msg in (
                ('empty', (t, 3), 'Need two pitches'),
                ('same pitch', (t, 0, t, 1), 'Need two pitches'),
                ('two rows', (t, 0, t+1, 2), 'Select one track'),
                ('wrong bank', (t ^ 8, 0, t ^ 8, 2), 'Select one track'),
                ('stale Save', (t, 0, t, 1, t, 2), 'Source changed')):
            v.w32(rnd + 48, 0)
            v.call_fn(tick, state, rnd)
            select(row)
            before = snapshot()
            reported.clear()
            v.w32(rnd + 48, 0x3f800000)
            v.call_fn(tick, state, rnd)
            if name == 'stale Save':
                assert v.r32(rnd + 48) and not reported
                select((t, 0, t, 2))
                seed = v.r32(rnd + 16)
                v.call_fn(apply, rnd, pv)
                assert v.r32(rnd + 16) == seed, 'rerolled after rejected Save'
            v.call_fn(tick, state, rnd)  # no second warning on the next tick
            verify(name, msg, before)
    assert not failures, failures
    print('PASS ten refusals with messages, neutral dose and intact steps')
    return not v.stopped


if __name__ == '__main__':
    main(run)
