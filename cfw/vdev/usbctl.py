"""USB device controllers for the virtual Play: register-level models the firmware's own USB stacks drive unmodified.

  Ehci  i.MX RT1062 USB OTG1 in device mode (ChipIdea / EHCI-style: dQH list, dTD chains, prime / complete
        registers), high speed, IRQ 113. Used by the Play+ (NXP device stack) and the Play RT (same stack).
  Khci  Kinetis K66 USB0 full-speed device (BDT with even / odd buffer descriptors, TOKDNE / STAT FIFO), IRQ 53.
        Used by the Play K66 (Teensyduino's stack).

Both offer the same transaction-level bus API to the host (usbhost.py):
  connected()                 the device's pull-up is on
  bus_reset()                 USB reset (the controller's reset interrupt; high speed negotiated on the Ehci)
  frame(n)                    start of (micro)frame n: frame counter, SOF interrupt
  setup(ep, data8)            -> 'ack' | 'nak'
  in_token(ep, iso=False)     -> bytes | 'nak' | 'stall' | None (iso: no data)
  out_token(ep, data, iso=False) -> 'ack' | 'nak' | 'stall' | None (iso: dropped)
  end_frame()                 end of the (micro)frame: isochronous descriptors retire (Ehci)
Interrupts go through vp.raise_irq, so masking / priorities / NVIC enables apply; the host calls vp.service_irqs()
after each transaction (the controller's interrupt is taken at once unless masked, as on hardware).
Anomalies the hardware would show as errors (buffer overruns, partial iso descriptors, tokens while the STAT FIFO is
full ...) are counted in .anomalies rather than raised: a test reads them.
The models keep their state in vp.mmio_w (registers) and RAM (descriptors), plus .snap() / .restore() for the rest.
"""
import os
import struct
from collections import Counter

# ---------------------------------------------------------------------------------------------------------------
# i.MX RT1062 USB OTG1
USB1 = 0x402E0000
R_ID, R_HWGENERAL, R_HWHOST, R_HWDEVICE, R_HWTXBUF, R_HWRXBUF = 0x000, 0x004, 0x008, 0x00C, 0x010, 0x014
R_CAPLENGTH, R_HCSPARAMS, R_HCCPARAMS, R_DCIVERSION, R_DCCPARAMS = 0x100, 0x104, 0x108, 0x120, 0x124
R_USBCMD, R_USBSTS, R_USBINTR, R_FRINDEX, R_DEVICEADDR, R_ENDPTLISTADDR = 0x140, 0x144, 0x148, 0x14C, 0x154, 0x158
R_PORTSC1, R_OTGSC, R_USBMODE = 0x184, 0x1A4, 0x1A8
R_SETUPSTAT, R_PRIME, R_FLUSH, R_EPSTAT, R_COMPLETE, R_EPCTRL = 0x1AC, 0x1B0, 0x1B4, 0x1B8, 0x1BC, 0x1C0
STS_UI, STS_UEI, STS_PCI, STS_FRI, STS_URI, STS_SRI, STS_SLI = 1, 2, 4, 8, 0x40, 0x80, 0x100
CMD_RS, CMD_RST, CMD_SUTW, CMD_ATDTW = 1, 2, 1 << 13, 1 << 14
PORT_CCS, PORT_PE, PORT_SUSP, PORT_PR, PORT_HSP = 1, 4, 0x80, 0x100, 0x200
TOK_ACTIVE, TOK_HALTED, TOK_BUFERR, TOK_XACTERR, TOK_IOC = 0x80, 0x40, 0x20, 0x08, 0x8000
USB_ANALOG_VBUS_STAT = 0x400D81C0             # USB_ANALOG_USB1_VBUS_DETECT_STAT: VBUS valid bit 3


class Ehci:
    irq = 113
    speed = 'high'
    nep = 8

    def __init__(self, vp, base=USB1, vbus=True):
        self.vp, self.base = vp, base
        self.anomalies = Counter()
        self.stats = Counter()
        self.vbus = vbus
        self.zlp_due = set()          # (ep, dir): hardware zero-length termination owed
        self.handed = {}              # IN ep -> (dTD, its buffer when primed, bytes sent since)
        self.races = []               # (ep, dTD, offset, primed bytes, sent bytes): buffer changed after the prime
        r = vp.read_rules
        w = vp.write_rules
        b = base
        const = {R_ID: 0xE4A1FA05, R_HWGENERAL: 0x35, R_HWHOST: 0x10020001, R_HWDEVICE: 0x11, R_HWTXBUF: 0x80060A10,
                 R_HWRXBUF: 0x80A, R_CAPLENGTH: 0x01000040, R_HCSPARAMS: 0x10011, R_HCCPARAMS: 6,
                 R_DCIVERSION: 1, R_DCCPARAMS: 0x180 | self.nep}
        for o, v in const.items():
            r[b + o] = lambda vp, a, s, st, v=v: v
        r[b + R_USBCMD] = lambda vp, a, s, st: st & ~CMD_RST
        w[b + R_USBCMD] = self._w_cmd
        r[b + R_USBSTS] = lambda vp, a, s, st: self.sts
        w[b + R_USBSTS] = self._w1c('sts')
        r[b + R_FRINDEX] = lambda vp, a, s, st: self.frindex
        r[b + R_PORTSC1] = lambda vp, a, s, st: self._portsc(st)
        r[b + R_OTGSC] = lambda vp, a, s, st: (st & 0x7F00FF7F) | ((0xE00 | 0x100) if self.vbus else 0)  # AVV ASV BSV ID
        r[b + R_SETUPSTAT] = lambda vp, a, s, st: self.setupstat
        w[b + R_SETUPSTAT] = self._w1c('setupstat')
        r[b + R_PRIME] = lambda vp, a, s, st: 0
        w[b + R_PRIME] = self._w_prime
        r[b + R_FLUSH] = lambda vp, a, s, st: 0
        w[b + R_FLUSH] = self._w_flush
        r[b + R_EPSTAT] = lambda vp, a, s, st: self.epstat
        r[b + R_COMPLETE] = lambda vp, a, s, st: self.complete
        w[b + R_COMPLETE] = self._w1c('complete')
        r[b + R_EPCTRL] = lambda vp, a, s, st: st | 0x00800080       # ENDPTCTRL0: always enabled, control
        if base == USB1:
            r[USB_ANALOG_VBUS_STAT] = lambda vp, a, s, st: 8 if self.vbus else 0
        self.sts = self.setupstat = self.epstat = self.complete = 0
        self.frindex = 0
        self.port = 0                 # PORTSC1 bits the bus sets: CCS PE PR HSP SUSP
        self.addr_seen = []

    # ---- state -------------------------------------------------------------------------------------------------
    def snap(self):
        return dict(sts=self.sts, setupstat=self.setupstat, epstat=self.epstat, complete=self.complete,
                    frindex=self.frindex, port=self.port, zlp=sorted(self.zlp_due))

    def restore(self, d):
        for k in ('sts', 'setupstat', 'epstat', 'complete', 'frindex', 'port'):
            setattr(self, k, d[k])
        self.zlp_due = set(map(tuple, d['zlp']))

    def reg(self, o):
        return self.vp.mmio_w.get(self.base + o, 0)

    def _w1c(self, name):
        def f(vp, a, s, v):
            setattr(self, name, getattr(self, name) & ~v)
        return f

    def _portsc(self, stored):
        speed = 2 if self.port & PORT_HSP and not stored & (1 << 24) else 0     # PSPD: 2 high, 0 full (PFSC forces it)
        return (stored & ~(PORT_CCS | PORT_PE | PORT_PR | PORT_HSP | PORT_SUSP | 3 << 26)) | self.port | speed << 26

    def _irq(self, bits):
        self.sts |= bits
        if self.sts & self.reg(R_USBINTR):
            self.vp.raise_irq(self.irq)

    def connected(self):
        return bool(self.reg(R_USBCMD) & CMD_RS) and self.reg(R_USBMODE) & 3 == 2

    def _w_cmd(self, vp, a, s, v):
        if v & CMD_RST:                         # controller reset: device registers back to their defaults
            for o in (R_USBINTR, R_DEVICEADDR, R_ENDPTLISTADDR, R_USBMODE) + tuple(R_EPCTRL + 4 * i for i in range(1, 8)):
                vp.mmio_w[self.base + o] = 0
            self.sts = self.setupstat = self.epstat = self.complete = 0
            vp.mmio_w[self.base + R_USBCMD] = v & ~(CMD_RST | CMD_RS)
        if v & CMD_SUTW and self.setupstat == 0:
            pass                                 # (the tripwire stays set: no setup arrives during the copy here)

    # ---- queue heads / transfer descriptors ---------------------------------------------------------------------
    def dqh(self, ep, tx):
        return (self.reg(R_ENDPTLISTADDR) & ~0x7FF) + 64 * (2 * ep + tx)

    @staticmethod
    def bit(ep, tx):
        return 1 << (ep + 16 * tx)

    def _w_prime(self, vp, a, s, v):
        for ep in range(self.nep):
            for tx in (0, 1):
                if v & self.bit(ep, tx):
                    self._prime(ep, tx)

    def _prime(self, ep, tx):
        vp = self.vp
        nm = f'{ep}{"in" if tx else "out"}'
        if self.epstat & self.bit(ep, tx):
            self.stats[f'prime {nm} while primed (ignored)'] += 1
            return
        q = self.dqh(ep, tx)
        nxt = vp.r32(q + 8)
        if nxt & 1 or not nxt:
            self.anomalies[f'prime {nm} with an empty list'] += 1
            return
        self._load(q, nxt & ~0x1F, ep, tx)
        self.epstat |= self.bit(ep, tx)
        if os.environ.get('VPLAY_IRQ_LATE'):   # who primes (diagnostics): the endpoint, the handler (ipsr) and the PC
            from collections import Counter
            self.prime_at = getattr(self, 'prime_at', Counter())
            self.prime_at[(nm, vp.ipsr, hex(vp.pc()) if vp.ipsr == 0 else '-')] += 1
        self.stats[f'prime {ep}{"in" if tx else "out"}'] += 1

    def _load(self, q, td, ep, tx):
        vp = self.vp
        vp.w32(q + 4, td)                       # current dTD
        vp.mu.mem_write(q + 8, bytes(vp.mu.mem_read(td, 28)))   # overlay: next, token, 5 buffer pointers
        if tx and self._ctrl(ep) >> 18 & 3 != 1:   # (not iso) what the firmware handed over: checked when sent
            n = min(vp.r32(q + 12) >> 16 & 0x7FFF, 1024)
            self.handed[ep] = (td, self._copy(q, 0, n=n), 0)

    def _w_flush(self, vp, a, s, v):
        self.epstat &= ~v
        for ep in range(self.nep):
            for tx in (0, 1):
                if v & self.bit(ep, tx):
                    self.zlp_due.discard((ep, tx))

    def _active(self, ep, tx):
        """(dQH, token) of the endpoint's current transfer, or None when it is not primed."""
        if not self.epstat & self.bit(ep, tx):
            return None
        q = self.dqh(ep, tx)
        tok = self.vp.r32(q + 12)
        if not tok & TOK_ACTIVE:
            self.anomalies['primed endpoint with an inactive overlay'] += 1
            self.epstat &= ~self.bit(ep, tx)
            return None
        return q, tok

    def _addr(self, q, pos):
        """bus address of byte `pos` of the overlay's buffer (page 0 carries the offset, pages 1-4 are 4 KB)"""
        p0 = self.vp.r32(q + 16)
        off = (p0 & 0xFFF) + pos
        if off < 0x1000:
            return p0 + pos
        page = off >> 12
        if page > 4:
            self.anomalies['buffer past its five pages'] += 1
            return None
        return (self.vp.r32(q + 16 + 4 * page) & ~0xFFF) + (off & 0xFFF)

    def _copy(self, q, pos, data=None, n=0):
        """write `data` into / read n bytes from the overlay buffer at `pos`, page by page"""
        vp = self.vp
        out = bytearray()
        i = 0
        total = len(data) if data is not None else n
        while i < total:
            a = self._addr(q, pos + i)
            if a is None:
                break
            run = min(total - i, 0x1000 - (a & 0xFFF))
            if data is not None:
                vp.mu.mem_write(a, bytes(data[i:i + run]))
            else:
                out += vp.mu.mem_read(a, run)
            i += run
        return bytes(out)

    def _consume(self, ep, tx, q, tok, n):
        """n bytes moved: advance the overlay (total, page-0 offset)"""
        vp = self.vp
        left = (tok >> 16 & 0x7FFF) - n
        vp.w32(q + 12, (tok & ~(0x7FFF << 16)) | max(left, 0) << 16)
        p0 = vp.r32(q + 16)
        off = (p0 & 0xFFF) + n
        if off >= 0x1000:                       # moved into a later page: the overlay's page 0 becomes that page
            page = off >> 12
            ptrs = [vp.r32(q + 16 + 4 * i) for i in range(5)]
            ptrs = [(ptrs[min(page, 4)] & ~0xFFF) | (off & 0xFFF)] + ptrs[page + 1:] + [0] * page
            for i in range(5):
                vp.w32(q + 16 + 4 * i, ptrs[i])
        else:
            vp.w32(q + 16, p0 + n)
        return left

    def _retire(self, ep, tx, q, err=0):
        """the current dTD is done: status written back, completion flagged, the next one loaded"""
        vp = self.vp
        td = vp.r32(q + 4)
        tok = vp.r32(q + 12)
        tok = (tok & ~TOK_ACTIVE) | err
        vp.w32(q + 12, tok)
        vp.w32(td + 4, tok)                     # the dTD's token: status and the bytes left
        if tok & TOK_IOC:
            self.complete |= self.bit(ep, tx)
            self._irq(STS_UI)
        if err:
            self._irq(STS_UEI)
        nxt = vp.r32(td)                        # the link as it is in memory now (dTDs added while primed)
        if not nxt & 1 and nxt and vp.r32((nxt & ~0x1F) + 4) & TOK_ACTIVE:
            self._load(q, nxt & ~0x1F, ep, tx)
        else:
            vp.w32(q + 8, nxt | 1)
            self.epstat &= ~self.bit(ep, tx)

    def _race(self, ep, data):
        h = self.handed.get(ep)
        if not h:
            return
        td, img, pos = h
        if img[pos:pos + len(data)] != data[:len(img) - pos]:
            self.anomalies[f'{ep}in: buffer changed after the prime'] += 1
            if len(self.races) < 20:
                self.races.append((ep, hex(td), pos, img[pos:pos + len(data)].hex(), data.hex()))
        self.handed[ep] = (td, img, pos + len(data))

    def maxpkt(self, ep, tx):
        cap = self.vp.r32(self.dqh(ep, tx))
        return cap >> 16 & 0x7FF, max(cap >> 30, 1), not cap >> 29 & 1     # max packet, mult, hardware ZLT on

    def _ctrl(self, ep):
        return self.reg(R_EPCTRL + 4 * ep) | (0x00800080 if ep == 0 else 0)

    def _enabled(self, ep, tx):
        c = self._ctrl(ep)
        return bool(c & (1 << 23 if tx else 1 << 7))

    def _stalled(self, ep, tx):
        return bool(self._ctrl(ep) & (1 << 16 if tx else 1))

    # ---- bus side ----------------------------------------------------------------------------------------------
    def bus_reset(self):
        self.port = PORT_CCS | PORT_PE | PORT_PR
        self.setupstat = self.complete = self.epstat = 0
        self.zlp_due.clear()
        self.vp.mmio_w[self.base + R_DEVICEADDR] = 0
        for i in range(1, 8):
            self.vp.mmio_w[self.base + R_EPCTRL + 4 * i] &= ~(0x00800080)
        self._irq(STS_URI)
        self.vp.service_irqs()
        self.port = PORT_CCS | PORT_PE | PORT_HSP     # reset over, chirp done: high speed
        self._irq(STS_PCI)
        self.vp.service_irqs()

    def frame(self, n):
        self.frindex = n & 0x3FFF
        self._irq(STS_SRI)

    def address(self):
        a = self.reg(R_DEVICEADDR)
        return a >> 25

    def setup(self, ep, data):
        vp = self.vp
        if not self.connected():
            return None
        q = self.dqh(ep, 0)
        vp.mu.mem_write(q + 0x28, bytes(data))
        vp.mmio_w[self.base + R_EPCTRL + 4 * ep] = self.reg(R_EPCTRL + 4 * ep) & ~0x00010001   # setup clears stalls
        self.setupstat |= 1 << ep
        self._irq(STS_UI)
        self.stats['setup'] += 1
        return 'ack'

    def in_token(self, ep, iso=False):
        if not self.connected():
            return None
        if not iso and self._stalled(ep, 1):
            return 'stall'
        if (ep, 1) in self.zlp_due:
            self.zlp_due.discard((ep, 1))
            return b''
        a = self._active(ep, 1)
        if a is None:
            if iso:
                self.stats[f'iso {ep}in empty'] += 1
                return None
            return 'nak'
        q, tok = a
        mp, mult, hzlt = self.maxpkt(ep, 1)
        total = tok >> 16 & 0x7FFF
        if iso:
            multo = tok >> 10 & 3
            n = min(total, mp * (multo or mult))
            data = self._copy(q, 0, n=n) if n else b''
            left = self._consume(ep, 1, q, tok, n)
            if left:
                self.anomalies[f'iso {ep}in: dTD larger than one microframe'] += 1
            self._retire(ep, 1, q)
            return data
        n = min(total, mp)
        data = self._copy(q, 0, n=n) if n else b''
        self._race(ep, data)
        left = self._consume(ep, 1, q, tok, n)
        if left == 0 or n < mp:
            if n == mp and hzlt and n:
                self.zlp_due.add((ep, 1))
            self._retire(ep, 1, q)
        return data

    def out_token(self, ep, data, iso=False):
        if not self.connected():
            return None
        if not iso and self._stalled(ep, 0):
            return 'stall'
        a = self._active(ep, 0)
        if a is None:
            if iso:
                self.stats[f'iso {ep}out dropped'] += 1
                return None
            return 'nak'
        q, tok = a
        mp, mult, _ = self.maxpkt(ep, 0)
        total = tok >> 16 & 0x7FFF
        if len(data) > mp * (mult if iso else 1):
            self.anomalies[f'{ep}out: packet over the endpoint\'s max packet'] += 1
        n = min(len(data), total)
        err = 0
        if len(data) > total:
            err = TOK_BUFERR
            self.anomalies[f'{ep}out: data past the dTD (overrun)'] += 1
        self._copy(q, 0, data=data[:n])
        left = self._consume(ep, 0, q, tok, n)
        if iso or left == 0 or len(data) < mp or err:
            self._retire(ep, 0, q, err)
        return 'ack'

    def end_frame(self):
        pass


# ---------------------------------------------------------------------------------------------------------------
# Kinetis K66 USB0 (full speed)
USB0 = 0x40072000
K_ISTAT, K_INTEN, K_ERRSTAT, K_ERREN, K_STAT, K_CTL, K_ADDR = 0x80, 0x84, 0x88, 0x8C, 0x90, 0x94, 0x98
K_BDTPAGE1, K_FRMNUML, K_FRMNUMH, K_BDTPAGE2, K_BDTPAGE3, K_ENDPT = 0x9C, 0xA0, 0xA4, 0xB0, 0xB4, 0xC0
K_USBCTRL, K_CONTROL, K_USBTRC0 = 0x100, 0x108, 0x10C
I_USBRST, I_ERROR, I_SOFTOK, I_TOKDNE, I_SLEEP, I_RESUME, I_STALL = 1, 2, 4, 8, 0x10, 0x20, 0x80
CTL_USBEN, CTL_ODDRST, CTL_TXSUSPEND = 1, 2, 0x20
BD_OWN, BD_DATA1, BD_KEEP, BD_NINC, BD_DTS, BD_STALL = 0x80, 0x40, 0x20, 0x10, 0x08, 0x04
PID_OUT, PID_IN, PID_SETUP = 0x1, 0x9, 0xD


class Khci:
    irq = 53
    speed = 'full'
    nep = 16

    def __init__(self, vp, base=USB0):
        self.vp, self.base = vp, base
        self.anomalies = Counter()
        self.stats = Counter()
        self.istat = 0
        self.fifo = []                      # STAT values of finished tokens, oldest first (4 deep)
        self.odd = {}                       # (ep, tx) -> next BD parity the SIE uses
        self.frm = 0
        r, w, b = vp.read_rules, vp.write_rules, base
        r[b + K_ISTAT] = lambda vp, a, s, st: self.istat
        w[b + K_ISTAT] = self._w_istat
        r[b + K_STAT] = lambda vp, a, s, st: self.fifo[0] if self.fifo else 0
        w[b + K_CTL] = self._w_ctl
        r[b + K_FRMNUML] = lambda vp, a, s, st: self.frm & 0xFF
        r[b + K_FRMNUMH] = lambda vp, a, s, st: self.frm >> 8 & 7
        r[b + K_USBTRC0] = lambda vp, a, s, st: st & ~0x80          # USBRESET self-clears
        self.toggle_log = []
        self.last_setup = None
        self.expect = {}                    # host's view: (ep, tx) -> DATA0/1 it expects next (non-iso)

    def snap(self):
        return dict(istat=self.istat, fifo=list(self.fifo), odd=dict(self.odd), frm=self.frm)

    def restore(self, d):
        self.istat, self.fifo, self.odd, self.frm = d['istat'], list(d['fifo']), dict(d['odd']), d['frm']

    def reg(self, o):
        return self.vp.mmio_w.get(self.base + o, 0)

    def _w_istat(self, vp, a, s, v):
        v &= 0xFF
        if v & I_TOKDNE and self.fifo:
            self.fifo.pop(0)                 # clearing TOKDNE advances the STAT FIFO
        self.istat &= ~v
        if self.fifo:
            self.istat |= I_TOKDNE
            self._raise()

    def _w_ctl(self, vp, a, s, v):
        if v & CTL_ODDRST:
            self.odd.clear()

    def _raise(self):
        if self.istat & self.reg(K_INTEN):
            self.vp.raise_irq(self.irq)

    def _flag(self, bits):
        self.istat |= bits
        self._raise()

    def bdt(self):
        return (self.reg(K_BDTPAGE1) & 0xFE) << 8 | (self.reg(K_BDTPAGE2) & 0xFF) << 16 | (self.reg(K_BDTPAGE3) & 0xFF) << 24

    def connected(self):
        return bool(self.reg(K_CONTROL) & 0x10) and bool(self.reg(K_CTL) & CTL_USBEN)

    def bus_reset(self):
        self.odd.clear()
        self.expect.clear()
        self.fifo.clear()
        self.vp.mmio_w[self.base + K_ADDR] = 0
        self._flag(I_USBRST)
        self.vp.service_irqs()

    def frame(self, n):
        self.frm = n & 0x7FF
        self._flag(I_SOFTOK)

    def address(self):
        return self.reg(K_ADDR) & 0x7F

    def _ep(self, ep):
        return self.reg(K_ENDPT + 4 * ep)

    def _bd(self, ep, tx):
        odd = self.odd.get((ep, tx), 0)
        a = self.bdt() + 8 * (4 * ep + 2 * tx + odd)
        return a, odd

    def _done(self, ep, tx, odd, a, desc, pid, n):
        vp = self.vp
        if len(self.fifo) >= 4:
            self.anomalies['STAT FIFO overflow'] += 1
        keep = desc & BD_KEEP
        if not keep:
            desc = (desc & ~(BD_OWN | 0x3C | 0x3FF << 16)) | pid << 2 | (n & 0x3FF) << 16
            vp.w32(a, desc)
        self.odd[(ep, tx)] = odd ^ 1
        self.fifo.append(ep << 4 | tx << 3 | odd << 2)
        self.istat |= I_TOKDNE
        self._raise()

    def _busy(self):
        return bool(self.reg(K_CTL) & CTL_TXSUSPEND)

    def setup(self, ep, data):
        vp = self.vp
        if not self.connected():
            return None
        if self._busy() or len(self.fifo) >= 4:
            return 'nak'
        a, odd = self._bd(ep, 0)
        desc = vp.r32(a)
        if not desc & BD_OWN:
            self.stats['setup NAK: no BD'] += 1
            return 'nak'
        buf = vp.r32(a + 4)
        if (desc >> 16 & 0x3FF) < 8:
            self.anomalies['setup BD shorter than 8 bytes'] += 1
        vp.mu.mem_write(buf, bytes(data))
        self.last_setup = bytes(data).hex()
        vp.mmio_w[self.base + K_ENDPT + 4 * ep] = self._ep(ep) & ~0x02              # setup clears EPSTALL
        vp.mmio_w[self.base + K_CTL] = self.reg(K_CTL) | CTL_TXSUSPEND               # the SIE holds until cleared
        self.expect[(ep, 1)] = 1
        self.expect[(ep, 0)] = 1
        self._done(ep, 0, odd, a, desc, PID_SETUP, 8)
        self.stats['setup'] += 1
        return 'ack'

    def in_token(self, ep, iso=False):
        vp = self.vp
        if not self.connected():
            return None
        c = self._ep(ep)
        if not c & 0x04:
            return None if iso else 'stall' if ep == 0 else None
        if c & 0x02:
            self._flag(I_STALL)
            return 'stall'
        if self._busy() or (len(self.fifo) >= 4 and not iso):
            return None if iso else 'nak'
        a, odd = self._bd(ep, 1)
        desc = vp.r32(a)
        if not desc & BD_OWN:
            if iso:
                self.stats[f'iso {ep}in empty'] += 1
                return None
            return 'nak'
        if desc & BD_STALL:
            return 'stall'
        n = desc >> 16 & 0x3FF
        buf = vp.r32(a + 4)
        data = bytes(vp.mu.mem_read(buf, n)) if n else b''
        if not iso and c & 0x01:
            want = self.expect.get((ep, 1), 0)
            got = 1 if desc & BD_DATA1 else 0
            if got != want:
                self.anomalies[f'{ep}in: DATA{got} sent, DATA{want} due'] += 1
            self.expect[(ep, 1)] = got ^ 1
        self._done(ep, 1, odd, a, desc, PID_IN, n)
        return data

    def out_token(self, ep, data, iso=False):
        vp = self.vp
        if not self.connected():
            return None
        c = self._ep(ep)
        if not c & 0x08:
            return None
        if c & 0x02:
            self._flag(I_STALL)
            return 'stall'
        if self._busy() or (len(self.fifo) >= 4 and not iso):
            return None if iso else 'nak'
        a, odd = self._bd(ep, 0)
        desc = vp.r32(a)
        if not desc & BD_OWN:
            if iso:
                self.stats[f'iso {ep}out dropped'] += 1
                return None
            return 'nak'
        if desc & BD_STALL:
            return 'stall'
        room = desc >> 16 & 0x3FF
        tog = self.expect.get((ep, 0), 0)
        if not iso and desc & BD_DTS and bool(desc & BD_DATA1) != bool(tog):
            # USB 2.0 8.6.4: a toggle mismatch is ACKed and the data discarded (the BD stays armed, no TOKDNE).
            # Teensy's stack relies on it: the first status ZLP after a reset meets a BD armed for DATA0.
            self.stats[f'{ep}out: toggle mismatch, ACKed and discarded'] += 1
            self.expect[(ep, 0)] = tog ^ 1
            return 'ack'
        if len(data) > room:
            self.anomalies[f'{ep}out: data past the BD (overrun)'] += 1
        n = min(len(data), room)
        vp.mu.mem_write(vp.r32(a + 4), bytes(data[:n]))
        if not iso:
            self.expect[(ep, 0)] = tog ^ 1
        self._done(ep, 0, odd, a, desc, PID_OUT, n)
        return 'ack'

    def end_frame(self):
        pass
