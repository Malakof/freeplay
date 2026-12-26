#!/usr/bin/env python3
"""J42. Carry C18's resident header across a warm restart and check the MIDI FX reset.

Pass the C18 build root first and a candidate build root second. This uses
the linked reset and FX initialiser with simulated RAM and allocator on RT.
K66 uses the entire fixed area immediately below the resident header.
"""
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from test_j42_voices import K66, PLUS, RT, Rig, boards

FX_SIZE = 512
FX_POINTER = 156


def restart(old_root, root, profile):
    ram = boards.Board(profile).sym('cfw_ram')
    old = Rig(old_root, profile)
    layout = old.e.r32(ram)
    assert layout == 0xcf1a00e8
    x = Rig(root, profile)
    e = x.e
    header = e.r32(ram)
    assert (header >> 24) == 0xcf and ((header >> 16) & 255) >= 27

    # Keep the clock unchanged. The layout alone must invalidate the old pool.
    e.write(ram, bytes(old.e.mu.mem_read(ram, layout & 0xffff)))
    assert e.r32(ram + FX_POINTER) == old.mx
    e.call(x.sym['cfw_ram_check'])
    assert e.r32(ram) == header and not e.r32(ram + FX_POINTER)
    e.w8(ram + 51, 1)
    if profile == K66:
        ptr = x.mx
        assert ptr + FX_SIZE == ram
    else:
        ptr = e.alloc(FX_SIZE + 16) + 8

        def allocate(emu, size, *_):
            assert size == FX_SIZE
            return ptr

        # Keep the instruction hook installed by Rig and change its return area.
        e.stubs[x.sym['cfw_state_new'] & ~1] = (allocate, 'poisoned FX arena')

    def guards():
        return bytes(e.mu.mem_read(ptr - 8, 8)) + bytes(e.mu.mem_read(ptr + FX_SIZE, 8))

    # A zero store outside the arena must be detectable even in fresh RAM.
    # Preserve the live resident header immediately above the K66 area.
    e.write(ptr - 8, b'\xa5' * 8)
    if profile != K66:
        e.write(ptr + FX_SIZE, b'\xc3' * 8)
    e.write(ptr, b'\x5a' * FX_SIZE)
    sentinel = guards()
    covered = set()

    def writer(mu, access, addr, size, value, _):
        assert ptr <= addr and addr + size <= ptr + FX_SIZE
        if not value:
            covered.update(range(addr - ptr, addr - ptr + size))

    hook = e.mu.hook_add(UC_HOOK_MEM_WRITE, writer, begin=ptr - 8, end=ptr + FX_SIZE + 7)
    e.call(x.sym['cfw_mfx_main'], e.alloc(0x5000))
    e.mu.hook_del(hook)
    assert e.r32(ram + FX_POINTER) == ptr and e.r32(ram) == header
    assert covered == set(range(FX_SIZE)) and sentinel == guards()
    assert e.r32(ptr) == 0x4d465831 and e.r32(ptr + 8) == 22050
    assert not e.r32(ptr + 4) and not any(e.mu.mem_read(ptr + 12, FX_SIZE - 12))
    print(profile, 'PASS', hex(layout), hex(header), 'reset, cleared', len(covered),
          'bytes from', hex(ptr), 'to', hex(ptr + FX_SIZE - 1), 'both guards intact')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit('Run without -O: test_j42_warm.py C18_ROOT CANDIDATE_ROOT')
    for board in (PLUS, RT, K66):
        restart(Path(sys.argv[1]), Path(sys.argv[2]), board)
