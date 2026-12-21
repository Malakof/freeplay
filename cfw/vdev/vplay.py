#!/usr/bin/env python3
"""Virtual Play+: boots the real Play+ firmware (stock or CFW .ppf) in Unicorn.

The CPU is Unicorn's ARMv8 AArch32 core in Thumb state (Unicorn's Cortex-M mode cannot map the
system control space). M-profile-only behaviour is modelled around it:
  * MSR/MRS of PRIMASK map onto CPSR.I (cpsid/cpsie i work natively); the few MSP/PSP/IPSR/BASEPRI
    sites are emulated by address hooks.
  * Interrupts are injected by the host between execution chunks (exception entry/exit in Python).
  * Peripherals are register files with per-register behaviour added as the firmware needs it
    (periph.py). Nothing here is a cycle-accurate model; it exists to run UI and editing code.
"""
import struct
import sys
import os

from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, \
    UC_HOOK_MEM_UNMAPPED, UC_HOOK_CODE, UC_HOOK_INTR, UC_HOOK_INSN_INVALID, UC_PROT_ALL
from unicorn import arm_const as A
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
from ppf import PPF  # noqa: E402

KB, MB = 1024, 1024 * 1024
REGS = [A.UC_ARM_REG_R0, A.UC_ARM_REG_R1, A.UC_ARM_REG_R2, A.UC_ARM_REG_R3, A.UC_ARM_REG_R4,
        A.UC_ARM_REG_R5, A.UC_ARM_REG_R6, A.UC_ARM_REG_R7, A.UC_ARM_REG_R8, A.UC_ARM_REG_R9,
        A.UC_ARM_REG_R10, A.UC_ARM_REG_R11, A.UC_ARM_REG_R12, A.UC_ARM_REG_SP, A.UC_ARM_REG_LR,
        A.UC_ARM_REG_PC]
ISR_RET = 0x0FFE0000
NVIC_ISER, NVIC_ICER, NVIC_ISPR, NVIC_ICPR, NVIC_IPR = 0xE000E100, 0xE000E180, 0xE000E200, 0xE000E280, 0xE000E400
ASYNC_RET = ISR_RET + 0x100   # return address of calls started with async_call()


# the stock images' ends (target.json "after"): Play+ 1.3.0, Play 1.6.0 RT, Play 1.6.0 K66
STOCK_END = {0x60030000: 0x60190a64, 0x60020000: 0x600d9064, 0: 0xb069c}


class Stop(Exception):
    pass


class VPlay:
    def __init__(self, ppf_path, base=0x60030000, verbose=False):
        self.verbose = verbose
        self.mu = mu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        mu.ctl_set_cpu_model(A.UC_CPU_ARM_MAX)
        ppf = PPF(ppf_path)
        img = ppf.image(base)
        if os.environ.get('VPLAY_DROP_APPENDED') and base + len(img) > STOCK_END.get(base, 1 << 32):
            img = img[:STOCK_END[base] - base]   # gapless files: the appended records follow the image in one run
        self.base, self.img = base, img
        # records past the image end (CFW "ext" code) are flashed too, like a full update; set
        # VPLAY_DROP_APPENDED=1 to model an updater that only writes the image itself
        self.k66 = base == 0
        if self.k66:
            self._map_k66(ppf, img)
        else:
            self._map_rt(ppf, img, base)
        self._init_common(img)

    def _map_k66(self, ppf, img):
        """Kinetis MK66FX1M0 (the original Play's K66 board): 1 MB flash at 0, SRAM_L 64 KB below
        0x20000000, SRAM_U 192 KB above it, peripherals with bit-band aliases."""
        mu = self.mu
        # records past the image end in the K66 range (CFW code) are flashed too, as the K66 loader does
        # (it is proven to write them up to about 0xC3000: play-envyu, docs/HANDOFF.md)
        self.extra = [] if os.environ.get('VPLAY_DROP_APPENDED') else \
            [(a, b) for a, b in ppf.segments() if a != 0 and a < 0x100000]
        mu.mem_map(0x00000000, 1 * MB)              # program flash
        mu.mem_write(0, img)
        mu.mem_write(len(img), b'\xff' * (1 * MB - len(img)))
        for a, b in self.extra:
            mu.mem_write(a, b)
        mu.mem_map(0x1FFF0000, 256 * KB)            # SRAM_L 0x1FFF0000..0x1FFFFFFF, SRAM_U 0x20000000..0x2002FFFF
        mu.mem_map(0x14000000, 4 * KB)              # FlexRAM (EEPROM emulation window)
        mu.mem_map(0x22000000, 32 * MB)             # SRAM bit-band alias
        mu.mem_map(0x40000000, 1 * MB)              # AIPS0/1 peripherals + GPIO (0x400FF000)
        mu.mem_map(0x42000000, 32 * MB)             # peripheral bit-band alias
        mu.mem_map(0x70000000, 32 * MB)             # FlexBus external RAM (samples; the firmware tests it at boot)
        mu.mem_map(0xE0000000, 1 * MB)              # PPB / SCS
        self._junk([(0x1FFF0000, 256 * KB), (0x70000000, 32 * MB)])
        self.bitband = True

    def _map_rt(self, ppf, img, base):
        mu = self.mu
        self.bitband = False
        self.extra = [] if os.environ.get('VPLAY_DROP_APPENDED') else \
            [(a, b) for a, b in ppf.segments() if a != base and 0x60000000 <= a < 0x61000000]
        # memory map (i.MX RT1062 as configured by this firmware)
        mu.mem_map(0x00000000, 512 * KB)            # ITCM (FlexRAM)
        mu.mem_map(0x20000000, 512 * KB)            # DTCM
        mu.mem_map(0x20200000, 32 * KB)             # FlexRAM's one OCRAM bank (stock's GPR17): nothing behind it (hardware,
                                                    # Play+ 2026-11-29, Play 2026-12-13: writes read back 0); using it faults here
        mu.mem_map(0x60000000, 16 * MB)             # FlexSPI flash (XIP)
        mu.mem_write(0x60000000, b'\xff' * (base - 0x60000000))
        mu.mem_write(base, img)
        end = base + len(img)
        mu.mem_write(end, b'\xff' * (0x60000000 + 16 * MB - end))   # erased flash
        for a, b in self.extra:
            mu.mem_write(a, b)
        mu.mem_map(0x80000000, 32 * MB)             # SEMC SDRAM
        mu.mem_map(0x40000000, 4 * MB)              # AIPS peripherals
        mu.mem_map(0x42000000, 64 * KB)             # GPIO6-9 (fast)
        mu.mem_map(0xE0000000, 1 * MB)              # PPB / SCS
        self._junk([(0x20000000, 512 * KB), (0x20200000, 32 * KB), (0x80000000, 32 * MB)])

    def _junk(self, regions):
        """VPLAY_JUNK=<seed>: RAM holds junk at power-on, as the hardware's does (2026-12-13: stock leaves a new trig's
        param 21 byte as it found it; zeroed RAM hid that)"""
        seed = os.environ.get('VPLAY_JUNK')
        if seed:
            import random
            blk = random.Random(int(seed)).randbytes(64 * KB)
            for a, n in regions:
                for o in range(0, n, len(blk)):
                    self.mu.mem_write(a + o, blk[:min(len(blk), n - o)])

    def _init_common(self, img):
        mu = self.mu
        mu.mem_map(ISR_RET & ~0xFFF, 4 * KB)
        mu.mem_write(ISR_RET & ~0xFFF, b'\x00\xbf' * 2048)
        mu.hook_add(UC_HOOK_CODE, self._async_ret, begin=ASYNC_RET, end=ASYNC_RET)
        self.async_ctx = None
        self.mmio_w = {}
        self.mmio_log = []
        self.read_rules = {}    # addr -> fn(vp, addr, size, stored) -> value
        self.write_rules = {}   # addr -> fn(vp, addr, size, value)
        self.range_rules = []   # (lo, hi, read_fn, write_fn)
        mu.hook_add(UC_HOOK_MEM_READ, self._mmio_read, begin=0x40000000, end=0x4FFFFFFF)
        mu.hook_add(UC_HOOK_MEM_WRITE, self._mmio_write, begin=0x40000000, end=0x4FFFFFFF)
        mu.hook_add(UC_HOOK_MEM_READ, self._mmio_read, begin=0xE0000000, end=0xE00FFFFF)
        mu.hook_add(UC_HOOK_MEM_WRITE, self._mmio_write, begin=0xE0000000, end=0xE00FFFFF)
        mu.hook_add(UC_HOOK_MEM_UNMAPPED, self._unmapped)
        mu.hook_add(UC_HOOK_INTR, self._intr)
        mu.hook_add(UC_HOOK_INSN_INVALID, self._invalid)
        self.addr_hooks = {}
        self.icount = 0           # instructions executed (chunk granularity)
        self.cycles = 0
        # reset state
        sp, pc = struct.unpack_from('<II', img, 0)
        mu.reg_write(A.UC_ARM_REG_SP, sp)
        mu.reg_write(A.UC_ARM_REG_PC, pc)
        # privileged, IRQs masked until the firmware enables them; VFP on
        mu.reg_write(A.UC_ARM_REG_C1_C0_2, 0xF << 20)
        mu.reg_write(A.UC_ARM_REG_FPEXC, 0x40000000)
        self.pending = set()
        self.enabled_irqs = set()
        self.stopped = None
        self.md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
        self.sysregs = dict(msp=sp, psp=0, basepri=0, faultmask=0, control=0)
        self.ipsr = 0
        self.invalid_seen = {}
        self._sub_acc = 0
        self.subticks = []        # fn(vp, k): called after each 1/SLICES ms of execution (USB microframes ...)
        for n in range(8):        # NVIC: enable state kept at mmio_w[('nvic', n)] (snapshotted)
            self.write_rules[NVIC_ISER + 4 * n] = lambda vp, a, s, v, n=n: vp._nvic_set(n, v, True)
            self.write_rules[NVIC_ICER + 4 * n] = lambda vp, a, s, v, n=n: vp._nvic_set(n, v, False)
            self.write_rules[NVIC_ISPR + 4 * n] = lambda vp, a, s, v, n=n: vp._nvic_pend(n, v, True)
            self.write_rules[NVIC_ICPR + 4 * n] = lambda vp, a, s, v, n=n: vp._nvic_pend(n, v, False)
            for base in (NVIC_ISER, NVIC_ICER):
                self.read_rules[base + 4 * n] = lambda vp, a, s, st, n=n: vp._nvic_mask(n)
            for base in (NVIC_ISPR, NVIC_ICPR):
                self.read_rules[base + 4 * n] = lambda vp, a, s, st, n=n: sum(
                    1 << (i & 31) for i in vp.irq_pending if i >> 5 == n)
        self.irq_pending = set()
        self.irq_handlers = {}    # irq -> fn(vp): a modelled handler in place of the vector (e.g. the audio block)
        self.irq_always = set()   # irqs taken whatever the NVIC enable says (masking still applies)

    # ---- helpers -----------------------------------------------------------------------------
    def r32(self, a): return struct.unpack('<I', self.mu.mem_read(a, 4))[0]
    def w32(self, a, v): self.mu.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
    def pc(self): return self.mu.reg_read(A.UC_ARM_REG_PC)

    def hook_addr(self, addr, fn):
        a = addr & ~1
        self.addr_hooks[a] = fn
        self.mu.hook_add(UC_HOOK_CODE, lambda mu, ad, sz, _: self.addr_hooks[ad](self), begin=a, end=a)

    # ---- MMIO ----------------------------------------------------------------------------------
    def _mmio_read(self, mu, access, addr, size, value, _):
        a = addr & ~3
        stored = self.mmio_w.get(a, 0)
        fn = self.read_rules.get(a)
        if fn is None:
            for lo, hi, rf, wf in self.range_rules:
                if lo <= a < hi and rf:
                    fn = rf
                    break
        v = fn(self, a, size, stored) if fn else stored
        if v is not None:
            mu.mem_write(a, struct.pack('<I', v & 0xFFFFFFFF))
        if self.verbose:
            self.mmio_log.append(('R', a, v, self.pc()))

    def _mmio_write(self, mu, access, addr, size, value, _):
        a = addr & ~3
        sh = (addr & 3) * 8
        mask = ((1 << (size * 8)) - 1) << sh
        cur = self.mmio_w.get(a, 0)
        nv = (cur & ~mask) | ((value << sh) & mask)
        self.mmio_w[a] = nv
        fn = self.write_rules.get(a)
        if fn is None:
            for lo, hi, rf, wf in self.range_rules:
                if lo <= a < hi and wf:
                    fn = wf
                    break
        if fn:
            fn(self, a, size, nv)
        if self.verbose:
            self.mmio_log.append(('W', a, nv, self.pc()))

    def _unmapped(self, mu, access, addr, size, value, _):
        self.stopped = f'unmapped access {addr:#x} size {size} at pc {self.pc():#x}'
        return False

    def _intr(self, mu, intno, _):
        pc = self.pc()
        if intno == 2:  # SVC
            self.stopped = f'svc at {pc:#x}'
        elif intno == 7:  # BKPT
            self.stopped = f'bkpt at {pc:#x}'
        else:
            self.stopped = f'exception {intno} at {pc:#x}'
        mu.emu_stop()

    REGNAME = {'r0': A.UC_ARM_REG_R0, 'r1': A.UC_ARM_REG_R1, 'r2': A.UC_ARM_REG_R2, 'r3': A.UC_ARM_REG_R3,
               'r4': A.UC_ARM_REG_R4, 'r5': A.UC_ARM_REG_R5, 'r6': A.UC_ARM_REG_R6, 'r7': A.UC_ARM_REG_R7,
               'r8': A.UC_ARM_REG_R8, 'r9': A.UC_ARM_REG_R9, 'sb': A.UC_ARM_REG_R9, 'r10': A.UC_ARM_REG_R10,
               'sl': A.UC_ARM_REG_R10, 'r11': A.UC_ARM_REG_R11, 'fp': A.UC_ARM_REG_R11,
               'r12': A.UC_ARM_REG_R12, 'ip': A.UC_ARM_REG_R12, 'sp': A.UC_ARM_REG_SP, 'lr': A.UC_ARM_REG_LR}

    def _invalid(self, mu, _):
        """Emulate M-profile-only instructions the A-profile core rejects; returns True to go on."""
        pc = self.pc()
        code = bytes(mu.mem_read(pc, 4))
        ins = next(self.md.disasm(code, pc), None)
        if ins is None:
            self.stopped = f'undecodable instruction at {pc:#x}: {code.hex()} (lr {mu.reg_read(A.UC_ARM_REG_LR):#x})'
            return False
        m, ops = ins.mnemonic, [o.strip() for o in ins.op_str.split(',')]
        self.invalid_seen[pc] = f'{m} {ins.op_str}'
        if m == 'msr' and len(ops) == 2:
            v = mu.reg_read(self.REGNAME[ops[1]])
            r = ops[0]
            if r == 'primask':
                cpsr = mu.reg_read(A.UC_ARM_REG_CPSR)
                mu.reg_write(A.UC_ARM_REG_CPSR, (cpsr | 0x80) if v & 1 else (cpsr & ~0x80))
            elif r == 'msp':
                self.sysregs['msp'] = v
                mu.reg_write(A.UC_ARM_REG_SP, v)
            elif r in self.sysregs:
                self.sysregs[r] = v
            else:
                self.stopped = f'unhandled msr {ins.op_str} at {pc:#x}'
                return False
        elif m == 'mrs' and len(ops) == 2:
            r = ops[1]
            if r == 'primask':
                v = (mu.reg_read(A.UC_ARM_REG_CPSR) >> 7) & 1
            elif r == 'ipsr':
                v = self.ipsr
            elif r == 'msp':
                v = mu.reg_read(A.UC_ARM_REG_SP)
            elif r in self.sysregs:
                v = self.sysregs[r]
            else:
                self.stopped = f'unhandled mrs {ins.op_str} at {pc:#x}'
                return False
            mu.reg_write(self.REGNAME[ops[0]], v)
        elif m in ('wfi', 'wfe', 'sev', 'nop'):
            pass
        else:
            self.stopped = f'invalid instruction {m} {ins.op_str} at {pc:#x}'
            return False
        mu.reg_write(A.UC_ARM_REG_PC, (pc + ins.size) | 1)
        return True

    # ---- interrupts ----------------------------------------------------------------------------
    def irq_masked(self):
        return bool(self.mu.reg_read(A.UC_ARM_REG_CPSR) & 0x80)

    # NVIC: enable / pending / priority as the hardware keeps them. An interrupt raised while it is disabled or
    # masked stays pending (once: a second raise meanwhile is not counted) and is taken as soon as it can be.
    def _nvic_mask(self, n):
        m = self.mmio_w.get(('nvic', n))
        return self.mmio_w.get(NVIC_ISER + 4 * n, 0) if m is None else m   # (older snapshots: the last ISER write)

    def _nvic_set(self, n, v, on):
        m = self._nvic_mask(n)
        self.mmio_w[('nvic', n)] = (m | v) if on else (m & ~v)

    def _nvic_pend(self, n, v, on):
        for i in range(32):
            if v >> i & 1:
                (self.irq_pending.add if on else self.irq_pending.discard)(n * 32 + i)

    def nvic_enabled(self, irq):
        if irq in self.irq_always:
            return True
        return bool(self._nvic_mask(irq >> 5) >> (irq & 31) & 1)

    def irq_priority(self, irq):
        return self.mmio_w.get(NVIC_IPR + (irq & ~3), 0) >> (8 * (irq & 3)) & 0xFF

    def irq_blocked(self, irq):
        """PRIMASK, BASEPRI (a priority at or below it waits) or an active handler of the same or higher priority."""
        if self.irq_masked():
            return True
        bp = self.sysregs.get('basepri', 0) & 0xFF
        if bp and self.irq_priority(irq) >= bp:
            return True
        return self.ipsr >= 16 and self.irq_priority(irq) >= self.irq_priority(self.ipsr - 16)

    def raise_irq(self, irq):
        self.irq_pending.add(irq)

    def service_irqs(self):
        """Take every pending, enabled, unmasked interrupt, highest priority (lowest number) first."""
        guard = 0
        while self.irq_pending and not self.stopped and guard < 64:
            ready = sorted((self.irq_priority(i), i) for i in self.irq_pending
                           if self.nvic_enabled(i) and not self.irq_blocked(i))
            if not ready:
                return
            irq = ready[0][1]
            self.irq_pending.discard(irq)
            outer, self.ipsr = self.ipsr, 16 + irq
            self.irq_taken = getattr(self, 'irq_taken', {})
            self.irq_taken[irq] = self.irq_taken.get(irq, 0) + 1
            fn = self.irq_handlers.get(irq)
            ok = fn(self) is not False if fn else self.call_isr(16 + irq)
            self.ipsr = outer
            if not ok:
                self.stopped = self.stopped or f'IRQ {irq} handler did not return ({self.pc():#x})'
            guard += 1

    def call_isr(self, vector, max_insns=5_000_000):
        """Run exception handler `vector` (16 + IRQ number) to completion, preserving context."""
        mu = self.mu
        handler = self.r32(self.vtor + 4 * vector)
        saved = [mu.reg_read(r) for r in REGS]
        cpsr = mu.reg_read(A.UC_ARM_REG_CPSR)
        fp = [mu.reg_read(getattr(A, f'UC_ARM_REG_D{i}')) for i in range(16)]
        fpscr = mu.reg_read(A.UC_ARM_REG_FPSCR)
        sp = (saved[13] - 0x68) & ~7
        mu.reg_write(A.UC_ARM_REG_SP, sp)
        mu.reg_write(A.UC_ARM_REG_LR, ISR_RET | 1)
        try:
            mu.emu_start(handler | 1, ISR_RET, count=max_insns)
        finally:
            ok = (self.pc() & ~1) == ISR_RET
            for r, v in zip(REGS, saved):
                if r != A.UC_ARM_REG_PC:
                    mu.reg_write(r, v)
            for i, v in enumerate(fp):
                mu.reg_write(getattr(A, f'UC_ARM_REG_D{i}'), v)
            mu.reg_write(A.UC_ARM_REG_FPSCR, fpscr)
            mu.reg_write(A.UC_ARM_REG_CPSR, cpsr)
            mu.reg_write(A.UC_ARM_REG_PC, saved[15] | 1)
        return ok

    def call_fn(self, addr, *args, max_insns=50_000_000):
        """Call firmware function `addr` with r0-r3 = args from a stopped context; returns r0."""
        mu = self.mu
        saved = [mu.reg_read(r) for r in REGS]
        cpsr = mu.reg_read(A.UC_ARM_REG_CPSR)
        fp = [mu.reg_read(getattr(A, f'UC_ARM_REG_D{i}')) for i in range(16)]
        fpscr = mu.reg_read(A.UC_ARM_REG_FPSCR)
        mu.reg_write(A.UC_ARM_REG_SP, (saved[13] - 0x80) & ~7)
        for r, v in zip((A.UC_ARM_REG_R0, A.UC_ARM_REG_R1, A.UC_ARM_REG_R2, A.UC_ARM_REG_R3), args):
            mu.reg_write(r, v & 0xFFFFFFFF)
        mu.reg_write(A.UC_ARM_REG_LR, ISR_RET | 1)
        try:
            mu.emu_start(addr | 1, ISR_RET, count=max_insns)
            ret = mu.reg_read(A.UC_ARM_REG_R0)
            ok = (self.pc() & ~1) == ISR_RET
        finally:
            for r, v in zip(REGS, saved):
                if r != A.UC_ARM_REG_PC:
                    mu.reg_write(r, v)
            for i, v in enumerate(fp):
                mu.reg_write(getattr(A, f'UC_ARM_REG_D{i}'), v)
            mu.reg_write(A.UC_ARM_REG_FPSCR, fpscr)
            mu.reg_write(A.UC_ARM_REG_CPSR, cpsr)
            mu.reg_write(A.UC_ARM_REG_PC, saved[15] | 1)
        if not ok:
            self.stopped = self.stopped or f'call {addr:#x} did not return (pc {self.pc():#x})'
        return ret

    def async_call(self, addr, *args, done=None):
        """Start firmware function `addr`(r0-r3 = args) from the current context, as if the code
        at PC had called it, and keep running normally (SysTick and peripherals keep going, so the
        function may block on time or run nested main loops). When it returns, every register is
        restored and `done(r0)` runs. Only valid at a function-call boundary (a safe point)."""
        mu = self.mu
        if self.async_ctx is not None:
            raise RuntimeError('async_call already in progress')
        saved = [mu.reg_read(r) for r in REGS]
        cpsr = mu.reg_read(A.UC_ARM_REG_CPSR)
        fp = [mu.reg_read(getattr(A, f'UC_ARM_REG_D{i}')) for i in range(16)]
        fpscr = mu.reg_read(A.UC_ARM_REG_FPSCR)
        self.async_ctx = (saved, cpsr, fp, fpscr, done)
        mu.reg_write(A.UC_ARM_REG_SP, (saved[13] - 0x80) & ~7)
        for r, v in zip((A.UC_ARM_REG_R0, A.UC_ARM_REG_R1, A.UC_ARM_REG_R2, A.UC_ARM_REG_R3), args):
            mu.reg_write(r, v & 0xFFFFFFFF)
        mu.reg_write(A.UC_ARM_REG_LR, ASYNC_RET | 1)
        mu.reg_write(A.UC_ARM_REG_PC, addr | 1)

    def _async_ret(self, mu, address, size, _):
        if self.async_ctx is None:
            return
        saved, cpsr, fp, fpscr, done = self.async_ctx
        self.async_ctx = None
        ret = mu.reg_read(A.UC_ARM_REG_R0)
        for r, v in zip(REGS, saved):
            if r != A.UC_ARM_REG_PC:
                mu.reg_write(r, v)
        for i, v in enumerate(fp):
            mu.reg_write(getattr(A, f'UC_ARM_REG_D{i}'), v)
        mu.reg_write(A.UC_ARM_REG_FPSCR, fpscr)
        mu.reg_write(A.UC_ARM_REG_CPSR, cpsr)
        mu.reg_write(A.UC_ARM_REG_PC, saved[15] | 1)
        if done:
            done(ret)

    @property
    def vtor(self):
        v = self.mmio_w.get(0xE000ED08, 0)
        return v or self.base

    # ---- time ----------------------------------------------------------------------------------
    INSNS_PER_MS = 100_000        # simulated time: one SysTick per 100k instructions
    SLICES = 8                    # with sub-ticks: the millisecond runs as 8 slices (USB high-speed microframes)
    CYCLES_PER_INSN = 6           # DWT CYCCNT scaled to a 600 MHz core

    def cyccnt(self):
        self._cyc_reads = getattr(self, '_cyc_reads', 0) + 1
        return (self.icount * self.CYCLES_PER_INSN + self._cyc_reads * 4) & 0xFFFFFFFF

    def systick_enabled(self):
        csr = self.mmio_w.get(0xE000E010, 0)
        return (csr & 3) == 3

    def tick(self):
        """Advance simulated time by 1 ms: SysTick plus any registered periodic handlers."""
        self.ms = getattr(self, 'ms', 0) + 1
        if self.irq_masked():
            # PRIMASK set right now: the tick is taken as soon as it clears (run() steps in small chunks
            # meanwhile), as the hardware does, so masked moments never lose a millisecond
            self.owed_ticks = getattr(self, 'owed_ticks', 0) + 1
            self.pending.add(15)
            return
        if self.systick_enabled() or 15 in self.pending:
            self.pending.discard(15)
            self.ipsr = 15
            ok = self.call_isr(15)
            self.ipsr = 0
            if not ok:
                self.stopped = self.stopped or f'SysTick handler did not return ({self.pc():#x})'
        for fn in getattr(self, 'periodic', []):
            fn(self)

    # ---- run -----------------------------------------------------------------------------------
    def run(self, insns, chunk=None, on_chunk=None):
        mu = self.mu
        chunk = chunk or self.INSNS_PER_MS
        done = 0
        while done < insns and not self.stopped:
            pc = self.pc() | 1
            owed = getattr(self, 'owed_ticks', 0)
            if owed and not self.irq_masked():
                self.owed_ticks = 0
                self.ms -= owed          # tick() counts them again
                for _ in range(owed):
                    self.tick()
            ran = chunk if not getattr(self, 'owed_ticks', 0) else 500
            if self.subticks:
                # sub-ticks by instructions executed, whatever the chunk (catch-up chunks while ticks are owed
                # included): every INSNS_PER_MS / SLICES instructions, one slice (a USB microframe)
                step = self.INSNS_PER_MS // self.SLICES
                left = ran
                while left and not self.stopped:
                    n = min(left, step - self._sub_acc)
                    try:
                        mu.emu_start(self.pc() | 1, 0xFFFFFFFF, count=n)
                    except UcError as e:
                        self.stopped = self.stopped or f'{e} at pc {self.pc():#x}'
                    self.icount += n
                    self._sub_acc += n
                    left -= n
                    if self._sub_acc >= step:
                        self._sub_acc = 0
                        self._slice = (getattr(self, '_slice', -1) + 1) % self.SLICES
                        for fn in self.subticks:
                            fn(self, self._slice)
                    self.service_irqs()
                self.icount -= ran - left
                if self.stopped:
                    break
            else:
                try:
                    mu.emu_start(pc, 0xFFFFFFFF, count=ran)
                except UcError as e:
                    self.stopped = self.stopped or f'{e} at pc {self.pc():#x}'
                    break
                self.service_irqs()
            if getattr(self, 'at_safe_point', False):
                self.at_safe_point = False
                self.deliver_inputs()
            done += ran
            self.icount += ran
            self.cycles += ran
            self._chunk_acc = getattr(self, '_chunk_acc', 0) + ran
            while self._chunk_acc >= self.INSNS_PER_MS and not self.stopped:
                self._chunk_acc -= self.INSNS_PER_MS
                self.tick()
            if on_chunk:
                on_chunk(self)
        return done


# ---- input ------------------------------------------------------------------------------------
class Inputs:
    """Queue of input events delivered at the main loop's input-poll call (a safe point)."""
    def __init__(self, vp, listener, vtbl_slots, safe_point):
        self.vp, self.listener, self.slots = vp, listener, vtbl_slots
        self.queue = []
        vp.inputs = self
        vp.delivering = False
        vp.hook_addr(safe_point, self._safe)
        vp.deliver_inputs = self.deliver

    def _safe(self, vp):
        if self.queue and not getattr(vp, 'delivering', False):
            vp.at_safe_point = True
            vp.mu.emu_stop()

    def deliver(self):
        """At the safe point: start the next queued handler as a real call (async_call), so a
        handler that blocks (sample loading, progress loops) runs with time advancing. The next
        event goes in when the main loop reaches the safe point again."""
        vp = self.vp
        if vp.delivering or not self.queue:
            return
        slot, args = self.queue.pop(0)
        vt = vp.r32(self.listener)
        fn = vp.r32(vt + 4 * slot)
        vp.delivering = True
        self.delivered = getattr(self, 'delivered', 0) + 1

        def done(_ret):
            vp.delivering = False
        vp.async_call(fn, self.listener, *args, done=done)

    def idle(self):
        return not self.queue and not self.vp.delivering

    def button(self, btn, state):
        self.queue.append((self.slots['button'], (btn, state)))

    def pad(self, row, col, state):
        self.queue.append((self.slots['pad'], (row * 20 + col, state)))

    def knob(self, knob, delta):
        self.queue.append((self.slots['knob'], (knob, delta & 0xFFFFFFFF)))

    def touch(self, knob, state):
        """knob touch (listener slot 3): state 0 touched, 1 released, 2 held"""
        self.queue.append((self.slots['track'], (knob, state)))

    def encoder(self, delta):
        self.queue.append((self.slots['encoder'], (0, delta & 0xFFFFFFFF)))


# ---- snapshots -------------------------------------------------------------------------------
SNAP_REGIONS = [(0x00000000, 512 * KB), (0x20000000, 512 * KB), (0x20200000, 32 * KB),
                (0x80000000, 32 * MB), (0x40000000, 4 * MB), (0x42000000, 64 * KB), (0xE0000000, 1 * MB)]
# K66 board: SRAM_L + SRAM_U, FlexBus RAM, FlexRAM, peripherals, PPB (flash is reloaded from the .ppf)
SNAP_REGIONS_K66 = [(0x1FFF0000, 256 * KB), (0x70000000, 32 * MB), (0x14000000, 4 * KB), (0x40000000, 1 * MB),
                    (0xE0000000, 1 * MB)]


def save_snapshot(vp, path):
    """Registers, RAM, peripheral register files and host-side state (flash is reloaded)."""
    import pickle
    import zlib
    mu = vp.mu
    regs = {name: mu.reg_read(getattr(A, name)) for name in dir(A)
            if name.startswith('UC_ARM_REG_') and name[11:] in
            [f'R{i}' for i in range(13)] + ['SP', 'LR', 'PC', 'CPSR', 'FPSCR', 'FPEXC', 'C1_C0_2'] +
            [f'D{i}' for i in range(32)]}
    regions = SNAP_REGIONS_K66 if getattr(vp, 'k66', False) else SNAP_REGIONS
    mem = {base: zlib.compress(bytes(mu.mem_read(base, size)), 1) for base, size in regions}
    host = dict(mmio_w=vp.mmio_w, ms=getattr(vp, 'ms', 0), icount=vp.icount, cycles=vp.cycles,
                sysregs=vp.sysregs, ipsr=vp.ipsr, pending=vp.pending, gpio_in=getattr(vp, 'gpio_in', {}),
                chunk_acc=getattr(vp, '_chunk_acc', 0), cyc_reads=getattr(vp, '_cyc_reads', 0),
                spi_rx={b: s.rx for b, s in getattr(vp, 'spi', {}).items()},
                extra=dict(getattr(vp, 'snap_extra', {}), **({'usbctl': vp.usb.snap()} if getattr(vp, 'usb', None) else {})),
                irq_pending=sorted(vp.irq_pending),
                async_ctx=vp.async_ctx[:4] if vp.async_ctx else None,
                inputs=(list(vp.inputs.queue), vp.delivering) if getattr(vp, 'inputs', None) else None,
                display=vp.display.state() if getattr(vp, 'display', None) else None,
                eve=eve_state(vp))
    with open(path, 'wb') as f:
        pickle.dump(dict(regs=regs, mem=mem, host=host), f, protocol=4)


def load_snapshot(vp, path):
    import pickle
    import zlib
    with open(path, 'rb') as f:
        d = pickle.load(f)
    mu = vp.mu
    for base, blob in d['mem'].items():
        mu.mem_write(base, zlib.decompress(blob))
    for name, v in d['regs'].items():
        if name != 'UC_ARM_REG_PC':
            mu.reg_write(getattr(A, name), v)
    mu.reg_write(A.UC_ARM_REG_PC, d['regs']['UC_ARM_REG_PC'])
    h = d['host']
    vp.mmio_w, vp.ms, vp.icount, vp.cycles = h['mmio_w'], h['ms'], h['icount'], h['cycles']
    vp.sysregs, vp.ipsr, vp.pending = h['sysregs'], h['ipsr'], h['pending']
    vp.gpio_in = h['gpio_in']
    vp._chunk_acc, vp._cyc_reads = h['chunk_acc'], h['cyc_reads']
    for b, rx in h['spi_rx'].items():
        if b in getattr(vp, 'spi', {}):
            vp.spi[b].rx = rx
    vp.snap_extra = h.get('extra', {})
    vp.irq_pending = set(h.get('irq_pending', ()))
    if getattr(vp, 'usb', None) and 'usbctl' in vp.snap_extra:
        vp.usb.restore(vp.snap_extra['usbctl'])
    if h.get('async_ctx'):
        # a handler started by async_call was still running: finish it the same way
        def done(_ret):
            vp.delivering = False
        vp.async_ctx = tuple(h['async_ctx']) + (done,)
    if h.get('inputs') and getattr(vp, 'inputs', None):
        vp.inputs.queue, vp.delivering = list(h['inputs'][0]), h['inputs'][1]
    if h.get('display') and getattr(vp, 'display', None):
        vp.display.restore(h['display'])
    if h.get('eve') and getattr(vp, 'eve', None):
        eve_restore(vp, h['eve'])


def eve_state(vp):
    import zlib
    e = getattr(vp, 'eve', None)
    if e is None:
        return None
    r = e.renderer
    return dict(mem=zlib.compress(bytes(e.mem), 1), state={k: v for k, v in e.state.items() if k != 'widgets'},
                dl_ptr=e.dl_ptr, swaps=e.swaps,
                handles=[dict((k, getattr(hd, k)) for k in hd.__slots__) for hd in r.handles] if r else None)


def eve_restore(vp, st):
    import zlib
    e = vp.eve
    m = zlib.decompress(st['mem'])
    e.mem[:len(m)] = m
    e.state.update(st['state'])
    e.dl_ptr, e.swaps = st['dl_ptr'], st['swaps']
    if st.get('handles'):
        import eve_render
        e.renderer = eve_render.Renderer()
        for hd, d in zip(e.renderer.handles, st['handles']):
            for k, v in d.items():
                setattr(hd, k, v)
