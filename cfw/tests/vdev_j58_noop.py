#!/usr/bin/env python3
"""J58. Save must not discard the draw when there is nothing to write."""
import struct
from unicorn.arm_const import UC_ARM_REG_R0
from vdev_jam import device, link_symbol, main
from vdev_menutree import cstr


def run(ppf, work):
    d = device(ppf, work)
    v = d.vp
    rnd, sel = d.ctrl + 0x160, d.sel
    pv, pairs = v.r32(sel + 0x5c), v.r32(sel + 4)
    state = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    tick = link_symbol(ppf, 'cfw_thin_tick')
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    choose = link_symbol(ppf, 'cfw_rnd_step')
    logs, writes, failures = [], [], []
    v.hook_addr(link_symbol(ppf, 'cfw_toast'),
                lambda cpu: logs.append(cstr(cpu, cpu.mu.reg_read(UC_ARM_REG_R0))))
    cells = [d.step(t, i) for t in (0, 8) for i in range(2)]
    setter = d.vfn(cells[0], 16)
    for i, st in enumerate(cells):
        assert d.vfn(st, 16) == setter
        v.call_fn(d.vfn(st, 8), st, 1)
        v.call_fn(setter, st, 6, 48 + 12 * (i % 2))
        if i >= 2:
            v.call_fn(setter, st, 10, 0)
    v.hook_addr(setter & ~1, lambda cpu: writes.append(cpu.mu.reg_read(UC_ARM_REG_R0)))

    def snapshot():
        return tuple(bytes(v.mu.mem_read(d.step(t, i), 42)) for t in (0, 8) for i in range(64))

    before = snapshot()
    for t in (0, 8):
        v.w32(rnd + 48, 0)
        v.call_fn(tick, state, rnd)
        v.mu.mem_write(sel + 0x84, bytes([int(t != 0)]))
        v.call_fn(choose, rnd, -60)
        v.call_fn(choose, rnd, 60)
        v.mu.mem_write(pairs, bytes([t, 0, t, 1]))
        v.w32(pairs + 0x800, 2)

        def publish(amount, seed):
            v.w32(rnd + 16, seed)
            v.mu.mem_write(rnd + 48, struct.pack('<f', amount))
            v.call_fn(tick, state, rnd)
            base = state + 8 + v.r32(state + 4) * 1040
            return bytes(v.mu.mem_read(base + 16, 2))

        def attempt(case, expected):
            logs.clear()
            writes.clear()
            seed = v.r32(rnd + 16)
            amount = v.r32(rnd + 48)
            v.call_fn(apply, rnd, pv)
            print(t, case, 'seed', seed, '->', v.r32(rnd + 16), 'messages', logs,
                  'amount', hex(v.r32(rnd + 48)), 'writes', len(writes))
            if expected != ['Source changed']:
                assert v.r32(rnd + 48) == amount
            if writes or snapshot() != before or logs != expected or v.r32(rnd + 16) != seed:
                failures.append((t, case))

        publish(1.0, 1234)
        v.w32(pairs + 0x800, 1)
        attempt('selection changed', ['Source changed'])
        assert not v.r32(rnd + 48)
        attempt('second Save at zero', ['Vary 0% - No Redo'])
        v.w32(pairs + 0x800, 2)
        publish(2.235174e-8, 1234)
        attempt('float residue at zero', ['Vary 0% - No Redo'])
        assert publish(.01, 1234) == bytes(2)
        attempt('no selected site', ['Vary no edit - No Redo'])
        for seed in range(256):
            if publish(1., seed) == bytes([128 + 48, 128 + 60]):
                break
        else:
            raise AssertionError('no identical draw found')
        attempt('identical draw', ['Vary no edit - No Redo'])
        v.w32(pairs + 0x800, 1)
        attempt('stale identical draw', ['Source changed'])
        assert not v.r32(rnd + 48)
        v.w32(pairs + 0x800, 2)
        publish(1., seed)
        v.call_fn(choose, rnd, 1)
        assert v.r32(rnd + 16) != seed and v.r32(rnd + 48) == 0x3f800000
        print('PASS Type at the right edge draws again and keeps 100%')
    assert not failures, failures
    return not v.stopped


if __name__ == '__main__':
    main(run)
