#!/usr/bin/env python3
"""J56, J61 and J64 project Open, New and Save As through the linked ARM mod tick.
The single initialization precedes arming. No direct clear between projects.
All project storage lives in the inherited in-memory fixture.
"""
import sys
from pathlib import Path
from unicorn import UC_HOOK_CODE
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j61_avoid import AVOID, TOOLS, PULSE


def probe(root, profile):
    d = Probe(root, profile)
    default = d.load()
    e, b = d.e, d.b
    j = d.call('cfw_jam_state')
    assert j and len(default) == SIZE == 2376
    now = 33000
    seen = []
    addr = d.sym['settings_set'] & ~1
    e.mu.hook_add(UC_HOOK_CODE, lambda cpu, pc, count, _: seen.append(pc), begin=addr, end=addr)

    def state():
        return e.r32(j + AVOID), e.r32(j + TOOLS), e.r8(j + PULSE), e.r32(j + 4020), e.r32(j + 4024), e.r16s(j + 4028) & 65535

    def project(name, operation=0, folder=b'/Projects'):
        nonlocal now
        e.w32(d.project + 0x18, operation)
        e.write(d.project + b.PROJ_NAME, name.encode().ljust(32, b'\0'))
        e.write(d.project + b.PROJ_DIR, folder + b'\0')
        for ms in (1, 1600):
            now += ms
            e.w32(b.sym('fw_millis'), now)
            d.call('cfw_mod_tick', d.app)
        return bytes(e.mu.mem_read(d.save, SIZE))

    def arm(side=False):
        e.w32(j + AVOID, 16)
        e.w32(j + TOOLS, 5)
        e.w8(j + PULSE, 1)
        e.w32(j + 4020, 1)
        e.w32(j + 4024, 0x112)
        e.write(j + 4028, bytes((32, 128 if side else 0)))
        assert state() == (16, 5, 1, 1, 0x112, 0x8020 if side else 32)

    data = default[:4] + bytes([37]) + default[5:]
    d.files['/Projects/cfwMod.With'] = data
    arm()
    assert project('With') == data
    assert state() == (0, 0, 0, 0, 0, 0) and seen == [addr]
    arm(side=True)
    assert project('Carry', 1) == data
    assert state() == (16, 5, 1, 1, 0x112, 0x8020) and seen == [addr]
    assert d.files['/Projects/cfwMod.Carry'] == data
    assert project('Absent') == default
    assert state() == (0, 0, 0, 0, 0, 0) and seen == [addr] * 2
    arm(side=True)
    assert project('New', 2, b'/') == default
    assert state() == (0, 0, 0, 0, 0, 0) and seen == [addr] * 3
    print('PASS', profile, hex(addr), 'Open present, Save As, Open absent, New. 3 resets including variation tap and held keys and side pads, 1 carry. Exact 2376-byte Save As.')


if __name__ == '__main__':
    for board in (PLUS, RT, K66):
        probe(Path(sys.argv[1]), board)
