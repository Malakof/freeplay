#!/usr/bin/env python3
"""J42. Inject a competing grid hit at the first unmasked instruction after an ARP lift.

This adversarial foreground call is a stronger assumption than the measured
isometric pad path, where note messages already run in the audio interrupt.
Use the same build root as test_j42_voices.py.
"""
from pathlib import Path
import struct
import sys

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from test_j42_voices import A, ARP, K66, OFF, ON, PLUS, RT, Rig, interrupted
from emu import RET


def race(root, profile, deferred):
    x = Rig(root, profile)
    e, mu = x.e, x.e.mu
    slot = x.mx + 28
    original, other = (0, 0), (1, 1)
    if deferred:
        interrupted(x, original, 8)
        x.cfg(original, 0x98000aa1)
        x.event(original, ON, 36, 90)
        x.tick(17)
        x.want(original, (ON, 36, 90), (OFF, 36, 0), (ON, 48, 90))
        for _ in range(8):
            x.event(original, OFF, 48, 95, expiry=True)
        x.want(original)
    else:
        x.cfg(original, ARP)
        x.event(original, ON, 48, 90)
        x.tick(1)
        x.want(original, (ON, 48, 90))
    assert e.r8(slot+1) == 1 and e.r16s(slot+4) == 48 and e.r8(slot+2) == deferred
    x.cfg(other, ARP)
    pending, ready = [], []

    def freed(mu, access, addr, size, value, _):
        if not value and not pending:
            pending.append(mu.reg_read(A.UC_ARM_REG_PRIMASK))

    def preempt(mu, pc, size, _):
        if pending and not ready and not mu.reg_read(A.UC_ARM_REG_PRIMASK):
            ready.append(pc)
            mu.emu_stop()

    h1 = mu.hook_add(UC_HOOK_MEM_WRITE, freed, begin=slot+1, end=slot+1)
    h2 = mu.hook_add(UC_HOOK_CODE, preempt)
    e.write(x.msg, struct.pack('<IBBBB', OFF, 0, 0, 36 if deferred else 48, 86))
    dev = x.table[0]
    for reg, val in [(A.UC_ARM_REG_SP, e.stack_top), (A.UC_ARM_REG_R0, dev),
                     (A.UC_ARM_REG_R1, x.msg), (A.UC_ARM_REG_LR, RET | 1)]:
        mu.reg_write(reg, val)
    mu.emu_start(e.r32(e.r32(dev)) | 1, RET, count=100000)
    mu.hook_del(h1)
    mu.hook_del(h2)
    assert ready and e.r8(slot+1) == 0

    # Reuse the slot on a second output with a separate packet and stack.
    # Restore registers, while preserving all RAM changes by the callback.
    regs = mu.context_save()
    e.stack_top = (mu.reg_read(A.UC_ARM_REG_SP)-128) & ~7
    x.msg = e.alloc(64)
    x.event(other, ON, 60, 78, grid=True)
    x.tick(1)
    assert e.r8(slot+1) == 1 and e.r8(slot) == 17 and e.r16s(slot+4) == 60
    mu.context_restore(regs)
    mu.emu_start(ready[0] | 1, RET, count=100000)
    assert mu.reg_read(A.UC_ARM_REG_PC) == RET
    x.event(other, OFF, 60, 92, expiry=True)
    x.tick(16)
    expected = [(*other, ON, 60, 78)] + [(*original, OFF, 48, 0)] * (1+deferred) + [(*other, OFF, 60, 0)]
    assert x.trace == expected and pending == [1], (x.trace, pending)
    print(profile, 'PASS release with', deferred, 'extra ends and concurrent slot reuse')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O: test_j42_interrupt.py BUILD_ROOT')
    for board in (PLUS, RT, K66):
        for count in (0, 8):
            race(Path(sys.argv[1]), board, count)
