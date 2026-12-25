#!/usr/bin/env python3
"""J16. A lock-only round trip must preserve a gate and keep pairs empty."""
from vdev_jam import main, device, link_symbol
from vdev_midifx import BTN_SHIFT, SCRATCH


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    gate, put, get = [link_symbol(ppf, name) for name in ('cfw_gate_of', 'cfw_cx_put', 'cfw_cx_get')]
    s.pad(1, 0, hold_ms=40, after_ms=100)
    v.inputs.pad(1, 0, 0)
    s.run_ms(90)
    v.inputs.button(BTN_SHIFT, 0)
    s.run_ms(80)
    s.knob(4, 2, after_ms=160)
    v.inputs.button(BTN_SHIFT, 1)
    s.run_ms(70)
    v.inputs.pad(1, 0, 1)
    s.run_ms(110)
    st = d.step(1, 0)
    before = bytes(v.mu.mem_read(st, 42))
    assert d.is_on(1, 0) and v.call_fn(gate, st) == 2
    checks = 1
    for lock in (1, 0):
        v.mu.mem_write(SCRATCH, bytes([0, 0, 0, lock, 0, 0, 0, 0]))
        v.call_fn(put, st, SCRATCH)
        v.mu.mem_write(SCRATCH, bytes(8))
        v.call_fn(get, st, SCRATCH)
        assert v.call_fn(gate, st) == 2
        assert bytes(v.mu.mem_read(SCRATCH + 1, 5)) == bytes([0, 0, lock, 0, 0])
        checks += 2
    assert bytes(v.mu.mem_read(st, 42)) == before
    checks += 1
    print(f'{checks}/6 passed')
    return not v.stopped


if __name__ == '__main__':
    main(run)
