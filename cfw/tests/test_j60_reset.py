#!/usr/bin/env python3
"""A compatible page survives a tick. Prior builds must not own Save or run."""

from pathlib import Path
import sys
from test_j23_lfo import Probe, PLUS, RT, K66


def check(root, profile, previous):
    p = Probe(root, profile)
    e, b = p.e, p.b
    ram = b.sym('cfw_ram')
    page = 0x20024000
    del e.stubs[p.sym['cfw_pages_slot'] & ~1]
    e.w32(b.sym('fw_millis'), 32000)
    p.call('cfw_ram_check')
    layout = e.r32(ram)
    assert layout >> 24 == 0xCF and (layout >> 16 & 255) > previous
    e.w32(ram + 128, page)
    e.w32(page, 0x50414732)
    e.w8(page + 359, 1)
    slot = p.call('cfw_pages_slot', 1, 0)
    assert page < slot < page + 856
    e.w32(slot, p.mod)
    e.w32(p.mod, 0x4D4F4432)
    thin = p.mod + 3088
    e.w8(thin + 2094, 3)
    e.w32(b.sym('fw_millis'), 32001)
    p.call('cfw_ram_check')
    assert p.call('cfw_vary_save_latch') == page + 359
    assert p.call('cfw_thin_state') == thin
    # Keep time moving forward. The version alone must invalidate the old pointers.
    e.w32(ram, ((0xCF00 | previous) << 16) | (layout & 0xFFFF))
    e.w32(b.sym('fw_millis'), 32002)
    p.call('cfw_ram_check')
    assert e.r32(ram) == layout and not e.r32(ram + 128)
    assert not p.call('cfw_vary_save_latch') and not p.call('cfw_thin_state')
    assert e.r8(page + 359) == 1 and e.r8(thin + 2094) == 3
    print(profile, previous, 'PASS stale Save and Run unreachable, old heap untouched')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Pass a build root and keep assertions enabled')
    for board in (PLUS, RT, K66):
        for previous in (21, 22, 23, 24, 25):
            check(Path(sys.argv[1]), board, previous)
