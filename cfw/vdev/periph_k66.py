"""Kinetis K66 peripherals for the virtual original Play (K66 board), as far as its firmware needs them.

Same idea as periph.py (i.MX RT): register files with behaviour added where the firmware waits on a
status bit or talks to a device. Addresses from the MK66F reference manual (K66P144M180SF5RMV2).
"""
import struct

SIM, MCG, OSC, PIT, PMC, SMC, RCM = 0x40047000, 0x40064000, 0x40065000, 0x40037000, 0x4007D000, 0x4007E000, 0x4007F000
DSPI = {0: 0x4002C000, 1: 0x4002D000, 2: 0x400AC000}
GPIO = {'A': 0x400FF000, 'B': 0x400FF040, 'C': 0x400FF080, 'D': 0x400FF0C0, 'E': 0x400FF100}


class DSPIBus:
    """Kinetis DSPI master: PUSHR (+0x34) shifts a frame out to `device(bus, word, tcr)`, POPR (+0x38)
    returns the answer; SR (+0x2C) always shows transfer complete, TX FIFO not full, RX data ready
    (one-word FIFO model). CS is GPIO driven on the Play (see gpio_watch)."""
    def __init__(self, vp, n, base):
        self.vp, self.bus, self.base = vp, n, base
        self.device = None
        self.rx = []

    def pushr(self, vp, a, size, v):
        word = v & 0xFFFF
        fs = 8  # frame size from CTARn (bits 30..27 = FMSZ - 1); the Teensy core sets 8 or 16
        ctar = vp.mmio_w.get(self.base + 0x0C + 4 * ((v >> 28) & 3), 0x38000000)
        fs = ((ctar >> 27) & 0xF) + 1
        r = 0
        self.log_pushr = v
        if self.device:
            if fs > 8:
                r = (self.device(self.bus, (word >> 8) & 0xFF, v) << 8) | self.device(self.bus, word & 0xFF, v)
            else:
                r = self.device(self.bus, word & 0xFF, v)
        self.rx.append(r & 0xFFFF)
        if len(self.rx) > 4:
            self.rx.pop(0)

    def popr(self, vp, a, size, st):
        return self.rx.pop(0) if self.rx else 0

    def sr(self, vp, a, size, st):
        n = len(self.rx)
        # TCF (31), EOQF (28), TFFF (25), RFDF (17) when data; RXCTR (7..4), TXCTR 0
        return (1 << 31) | (1 << 28) | (1 << 25) | ((1 << 17) if n else 0) | (min(n, 4) << 4)

    def sr_w(self, vp, a, size, v):
        vp.mmio_w[a] = 0  # write-1-to-clear flags: reads are computed

    def mcr(self, vp, a, size, v):
        if v & (1 << 10):   # CLR_RXF
            self.rx.clear()


def install(vp):
    R, W = vp.read_rules, vp.write_rules

    def const(v):
        return lambda vp, a, size, st: v

    # core: DWT CYCCNT, SysTick current value
    R[0xE0001004] = lambda vp, a, s, st: vp.cyccnt()
    R[0xE000E018] = lambda vp, a, s, st: (180000 - (vp.cyccnt() % 180000)) & 0xFFFFFF

    # MCG (byte registers: C1 +0 .. C4 +3, C5 +4, C6 +5, S +6): the startup code walks FEI -> FBE -> PBE ->
    # PEE and waits on MCG_S after each step. S follows C1 / C6: CLKST, IREFST, PLLST, LOCK0, OSCINIT0.
    def mcg_s(vp, a, size, st):
        c1 = vp.mmio_w.get(MCG + 0, 0x04) & 0xFF
        c6 = (st >> 8) & 0xFF
        clks, irefs, plls = (c1 >> 6) & 3, (c1 >> 2) & 1, (c6 >> 6) & 1
        clkst = 3 if (clks == 0 and plls) else clks
        s_ = (clkst << 2) | (irefs << 4) | (plls << 5) | (1 << 6) | (1 << 1)
        return (st & 0xFF00FFFF) | (s_ << 16)
    R[MCG + 4] = mcg_s
    R[MCG + 0x0C] = const(0)                       # MCG_SC: no lock loss
    R[OSC + 0] = lambda vp, a, s, st: st
    R[PMC + 0] = lambda vp, a, s, st: (st | (1 << 18)) & ~(1 << 19)   # PMC_REGSC (+2): REGONS, ACKISO clear
    # SMC_PMSTAT (+3) follows SMC_PMCTRL.RUNM (+1, bits 6..5): 3 = HSRUN (0x80), else RUN (0x01)
    R[SMC + 0] = lambda vp, a, s, st: (st & 0x00FFFFFF) | ((0x80 if ((st >> 13) & 3) == 3 else 0x01) << 24)
    R[RCM + 0] = const(0x82)                        # reset source: power-on
    # SIM_SDID / FCFG: plausible values; UID words
    R[SIM + 0x1024] = const(0x00000F90)
    # PIT: the timers count down
    for ch in range(4):
        R[PIT + 0x104 + 0x10 * ch] = lambda vp, a, s, st: (0xFFFFFFFF - vp.cyccnt()) & 0xFFFFFFFF
    # USB0 / USBDCD: present but idle (the firmware polls USB0_ISTAT etc. in its ISR only)
    # RTC: time valid
    R[0x4003D014] = const(0x10)                     # RTC_SR: TCE

    # ADC0/1: conversions complete at once (status COCO), result mid-scale
    for adc in (0x4003B000, 0x400BB000):
        R[adc + 0x00] = lambda vp, a, s, st: st | 0x80            # SC1A COCO
        R[adc + 0x10] = const(0x8000)                              # RA
        R[adc + 0x24] = lambda vp, a, s, st: st & ~0xC0                    # SC3: calibration done (CAL, CALF clear)

    # DSPI buses
    vp.spi = {}
    for n, base in DSPI.items():
        b = DSPIBus(vp, n, base)
        vp.spi[n] = b
        W[base + 0x34] = b.pushr
        R[base + 0x38] = b.popr
        R[base + 0x2C] = b.sr
        W[base + 0x2C] = b.sr_w
        W[base + 0x00] = b.mcr

    # I2C0..3 (byte registers: A1 0, F 1, C1 2, S 3, D 4, C2 5, FLT 6): every byte completes at once and
    # is acknowledged; BUSY follows C1.MST; reads return vp.i2c_rx (default 0x00: nothing touched)
    vp.i2c_log = []
    for base in (0x40066000, 0x40067000, 0x400E6000, 0x400E7000):
        def word0(vp, a, size, st, base=base):
            c1 = (st >> 16) & 0xFF
            s_ = 0x80 | 0x02 | (0x20 if c1 & 0x20 else 0)          # TCF, IICIF, BUSY; RXAK = 0 (ack)
            return (st & 0x00FFFFFF) | (s_ << 24)

        def word4(vp, a, size, st, base=base):
            rx = getattr(vp, 'i2c_rx', None)
            d = rx(base) if rx else 0x00   # 0xFF read as "every knob touched" (the touch controller, addr 0x28)
            return (st & 0xFFFFFF00) | (d & 0xFF)

        def word4_w(vp, a, size, v, base=base):
            vp.i2c_log.append((base, v & 0xFF))
            if len(vp.i2c_log) > 4096:
                del vp.i2c_log[:2048]
        R[base] = word0
        R[base + 4] = word4
        W[base + 4] = word4_w

    # UART0..4 (byte registers: C2 +3, S1 +4, D +7, TCFIFO +0x14): every byte goes out at once (S1 TDRE | TC,
    # TX FIFO empty, no RX data). The Teensy core queues MIDI bytes in a ring its status ISR drains a byte per call:
    # the IRQ is level-triggered, asserted while C2 TIE / TCIE are set (the ISR clears them once the ring is empty).
    # Without it the ring fills and a send from the audio ISR waits for good (chance, K66)
    for base, irq in ((0x4006A000, 31), (0x4006B000, 33), (0x4006C000, 35), (0x4006D000, 37), (0x400EA000, 66)):
        R[base + 4] = lambda vp, a, s, st: (st & ~0xFF) | 0xC0
        R[base + 0x14] = lambda vp, a, s, st: st & ~0xFF
        W[base] = lambda vp, a, s, v, irq=irq: vp.raise_irq(irq) if (v >> 24) & 0xC0 else None

        def uart_isr(vp, irq=irq, base=base):
            for _ in range(4096):           # (a ring is 512 bytes at most)
                if not vp.call_isr(16 + irq):
                    return False
                if not (vp.mmio_w.get(base, 0) >> 24) & 0xC0:
                    break
            vp.irq_pending.discard(irq)     # (raised again by the handler's own C2 writes)
            return True
        vp.irq_handlers[irq] = uart_isr

    install_gpio(vp)
    install_bitband(vp)


def install_gpio(vp):
    """Kinetis GPIO: PDOR +0, PSOR +4, PCOR +8, PTOR +0xC, PDIR +0x10, PDDR +0x14. Inputs read
    vp.gpio_in[(port letter, bit)] (default high: pull-ups)."""
    vp.gpio_in = getattr(vp, 'gpio_in', {})
    vp.gpio_watch = getattr(vp, 'gpio_watch', [])
    for port, base in GPIO.items():
        def mk(port=port, base=base):
            def pdir(vp, a, size, st):
                out, ddr = vp.mmio_w.get(base, 0), vp.mmio_w.get(base + 0x14, 0)
                pins = 0xFFFFFFFF
                for (p, b), lvl in vp.gpio_in.items():
                    if p == port:
                        pins = (pins | (1 << b)) if lvl else (pins & ~(1 << b))
                return (out & ddr) | (pins & ~ddr)

            def upd(vp, new):
                old = vp.mmio_w.get(base, 0)
                vp.mmio_w[base] = new & 0xFFFFFFFF
                if new != old:
                    for fn in vp.gpio_watch:
                        fn(vp, base, new)

            def pdor(vp, a, size, v):
                old = getattr(vp, '_k66_pdor', {}).get(base, 0)
                vp._k66_pdor = getattr(vp, '_k66_pdor', {})
                vp._k66_pdor[base] = v
                if v != old:
                    for fn in vp.gpio_watch:
                        fn(vp, base, v)

            def psor(vp, a, size, v):
                vp.mmio_w[a] = 0
                upd(vp, vp.mmio_w.get(base, 0) | v)

            def pcor(vp, a, size, v):
                vp.mmio_w[a] = 0
                upd(vp, vp.mmio_w.get(base, 0) & ~v)

            def ptor(vp, a, size, v):
                vp.mmio_w[a] = 0
                upd(vp, vp.mmio_w.get(base, 0) ^ v)
            vp.read_rules[base + 0x10] = pdir
            vp.write_rules[base + 0x00] = pdor
            vp.write_rules[base + 0x04] = psor
            vp.write_rules[base + 0x08] = pcor
            vp.write_rules[base + 0x0C] = ptor
        mk()


def install_bitband(vp):
    """Cortex-M4 bit-band: 0x42000000 + 32 * byte offset + 4 * bit <-> bit of 0x40000000 + offset (the
    Teensy core's digitalWrite / pinMode use it for GPIO), 0x22000000 <-> 0x20000000 SRAM."""
    from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
    mu = vp.mu

    def target(addr):
        if addr >= 0x42000000:
            off = addr - 0x42000000
            return 0x40000000 + (off >> 5 & ~3), ((off >> 5) & 3) * 8 + ((off >> 2) & 7)
        off = addr - 0x22000000
        return 0x20000000 + (off >> 5 & ~3), ((off >> 5) & 3) * 8 + ((off >> 2) & 7)

    def rd(mu, access, addr, size, value, _):
        a, bit = target(addr)
        if a >= 0x40000000:
            vp._mmio_read(mu, access, a, 4, 0, None)
        v = struct.unpack('<I', mu.mem_read(a, 4))[0]
        mu.mem_write(addr & ~3, struct.pack('<I', (v >> bit) & 1))

    def wr(mu, access, addr, size, value, _):
        a, bit = target(addr)
        if a >= 0x40000000:
            cur = vp.mmio_w.get(a, 0)
            nv = (cur | (1 << bit)) if value & 1 else (cur & ~(1 << bit))
            sh = 0
            vp._mmio_write(mu, access, a, 4, nv, None)
            mu.mem_write(a, struct.pack('<I', vp.mmio_w.get(a, nv) & 0xFFFFFFFF))
        else:
            v = struct.unpack('<I', mu.mem_read(a, 4))[0]
            v = (v | (1 << bit)) if value & 1 else (v & ~(1 << bit))
            mu.mem_write(a, struct.pack('<I', v))
    mu.hook_add(UC_HOOK_MEM_READ, rd, begin=0x42000000, end=0x43FFFFFF)
    mu.hook_add(UC_HOOK_MEM_WRITE, wr, begin=0x42000000, end=0x43FFFFFF)
    mu.hook_add(UC_HOOK_MEM_READ, rd, begin=0x22000000, end=0x23FFFFFF)
    mu.hook_add(UC_HOOK_MEM_WRITE, wr, begin=0x22000000, end=0x23FFFFFF)
