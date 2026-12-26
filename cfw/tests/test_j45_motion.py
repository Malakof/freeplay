#!/usr/bin/env python3
"""Exercise all four LFOs on eight Sample tracks in linked ARM firmware.

Run with a reference build root and optionally a candidate build root.
A target vtable, file calls and the sequencer are synthetic. Counts are
emulator instruction counts for cfw_mod_block, not cycle or deadline estimates.
"""

import hashlib
from pathlib import Path
import struct
import sys
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP
from test_j23_lfo import Probe, PLUS, RT, K66, LFO, AMOUNT, SIZE

TARGETS = (0, -1, 5, 6, 1, 2, 4, 3, -2, -3, 8, 9, 10, 11)
LOCAL = 9636
MASK = 0xFFFFFFFF


def check(root, profile, shape):
    p = Probe(root, profile)
    b, e = p.b, p.e
    data = bytearray(p.load())

    def sign(i, t):
        return 1 if (i + t) % 2 == 0 else -1

    for source in range(4):
        data[LFO + 8 * source : LFO + 8 * (source + 1)] = bytes((shape, 0, 50 + source, 5, 100, 0, 0, 0))
        for t in range(8):
            for i in range(14):
                data[AMOUNT + source * 112 + t * 14 + i] = (sign(i, t) * 100) & 255
        for other in range(4):
            if source != other:
                data[540 + source * 4 + other] = 100 if other % 2 else 156
    data[580:588] = bytes((254, 147, 229, 0, 255, 255, 255, 255))
    assert p.load(bytes(data)) == data
    ui = p.call('cfw_mod_ui')
    assert ui == p.mod + 2564
    inst = [e.alloc(1024) for _ in range(8)]
    mix = [e.alloc(128) for _ in range(8)]
    vt = e.fake_vtable({0x18: (lambda _, g, i, *a: g + 16 + 16 * i, 'instrument target')})
    mt = e.fake_vtable({0x10: (lambda _, g, slot, i, *a: g + 16 + 16 * i, 'mixer target')})

    def target(t, i):
        k = TARGETS[i]
        return (inst[t] if k >= 0 else mix[t]) + 16 + 16 * abs(k)

    for t in range(8):
        e.w32(p.save + SIZE + 4 * t, inst[t])
        e.w32(p.save + SIZE + 32 + 4 * t, mix[t])
        e.w32(inst[t], vt)
        e.w32(mix[t], mt)
        for i in range(14):
            e.write(target(t, i), struct.pack('<6h', 0, 500, 0, 0, 0, 1000))
        p.call('cfw_mod_note', target(t, 10), 500)
    for source in range(4):
        assert e.r8(p.mod + LOCAL + 84 * source + 81) == 255

    counts = []
    result = hashlib.sha256()

    def observe(cpu, pc, n, _):
        nonlocal low, count
        low = min(low, cpu.reg_read(UC_ARM_REG_SP))
        count += 1

    token = e.mu.hook_add(UC_HOOK_CODE, observe)
    # A Start read schedules a retrigger at the next block. Skip Start until
    # the end of the first four blocks so local voices can actually advance between attacks.
    increments = struct.unpack('<4I', e.mu.mem_read(ui - 52, 16))
    assert all(increments)
    phases = [0] * 4
    for frame, dt in enumerate((2, 3, 99, 100, 2, 3, 99, 100)):
        reset = frame in (0, 4)
        for source in range(4):
            assert e.r8(p.mod + LOCAL + 84 * source + 81) == (255 if reset else 0)

        e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis')) + dt)
        count = 0
        low = e.stack_top
        p.call('cfw_mod_block', inst[0] + b.INST_READER)
        counts.append((count, e.stack_top - low))
        for source in range(4):
            route = p.mod + LOCAL + 84 * source
            assert e.r8(route + 80) == 255 and e.r8(route + 81) == 0
            step = increments[source] * dt if dt < 100 else 0
            phases[source] = 0 if reset else (phases[source] + step) & MASK
            assert struct.unpack('<8I', e.mu.mem_read(route, 32)) == (phases[source],) * 8

        for t in range(8):
            local = [e.r16s(p.mod + LOCAL + 84 * q + 64 + 2 * t) for q in range(4)]
            global_out = struct.unpack('<4i', e.mu.mem_read(ui - 20, 16))
            for i in range(14):
                if i == 10 and frame != 3:
                    continue
                values = local if i < 10 else global_out
                delta = (sum(v >> 1 for v in values) * sign(i, t) * (1200 if i == 2 else 1000)) >> 14
                expect = max(0, min(1000, 500 + delta))
                got = e.r16s(target(t, i) + 2) if i < 10 else p.call('cfw_mod_note', target(t, i), 500)
                assert got == expect, (profile, shape, dt, t, i, got, expect)
                result.update(struct.pack('<h', got))
        result.update(e.mu.mem_read(p.mod + LOCAL, 336))
        assert bytes(e.mu.mem_read(p.save, SIZE)) == data
    e.mu.hook_del(token)
    print(root.name, profile, shape, result.hexdigest(), counts, flush=True)
    return result.digest()


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) < 2:
        raise SystemExit('Supply at least one build root and keep assertions enabled')
    for board in (PLUS, RT, K66):
        for wave in (4, 6):
            assert len({check(Path(tag), board, wave) for tag in sys.argv[1:]}) == 1
