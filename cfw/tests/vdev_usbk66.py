#!/usr/bin/env python3
"""The Play K66's USB audio (usbk66.c, Menu > USB Audio > USB Audio) on the virtual K66, real firmware end to end.
The vdev has no USB controller: the test plays the host by filling stock's BDT / USB0 registers and calling stock's
usb_isr (0x12b9c), so both hooks (setup dispatch 0x12cfc, token path 0x12bac) and stock's own paths run for real.
  * switched off (no settings file): stock's config descriptor, endpoints 8 / 9 stay off, audio requests stalled
  * switched on: the device left the bus and came back once; the config descriptor = stock's + the audio function;
    SET_CONFIGURATION sets stock's endpoints 1..7 and 8 / 9; stock's requests (device descriptor) and tokens (CDC data
    on EP 2) still reach stock; SET / GET_INTERFACE of 4..6
  * to the computer: 43..46 frames a packet, 44.1 on average, the Play's output in them
  * from the computer: its frames on the Play's output, the feedback near 44.1 in 10.14
usage: vdev_usbk66.py <patched.ppf>   (exit status 0 = all pass; VPLAY_PROFILE=play-1.6.0-k66)"""
import hashlib
import math
import os
import struct
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'vdev'), HERE]
from vdev_slice import Device  # noqa: E402
import boards  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, make_wavs  # noqa: E402

ISR, USB0, BDT = 0x12b9c, 0x40072000, 0x1fff0000
ISTAT, STAT, ENDPT0, CONTROL = USB0 + 0x80, USB0 + 0x90, USB0 + 0xc0, USB0 + 0x108
EP0_RX_BUF, EP0_BANK, EP0_PTR, EP0_REM = 0x20000c58, 0x20000cd8, 0x20000cdc, 0x20000cda
RX_LAST = 0x20000d04                          # usb_rx last packet per endpoint - 1
STOCK_CFG, STOCK_DEV = 0x1fff1dd8, 0x1fff1e90
USBK = boards.Board('play-1.6.0-k66').USBK_STATE   # usbk66.c's state
K_MAGIC, K_ON, K_PHASE, K_ALT, K_TH_W, K_FH_W, K_TH_RUN, K_FH_RUN = 4, 8, 16, 17, 20, 28, 60, 61
OUT_HALVES = (0x1fff0200, 0x1fff0400)
XRAM = 0x1fff4354                             # stock's external RAM allocator {vt, ptr, left}
K_TH = 840                                    # usbk66.c's ring pointer
CFG = struct.pack('<I4BI4B', 0x43464733, 9, 0, 0, 0, 0x76543210, 100, 0, 0, 1 | 4)  # cfwSettings: USB Audio on
AMP = 8000
FB_NOM = 722534



def blocks_per_ms(vp):
    """audio blocks a ms: the board's own rate (the cycle vdev, claude/vdev-cycles), else the older vdev's 44.1"""
    import hle
    f = getattr(hle, 'audio_blocks_per_ms', None)
    return f(vp) if f else hle.AUDIO_BLOCKS_PER_MS

def main():
    ppf = sys.argv[1]
    os.environ.setdefault('VPLAY_PROFILE', 'play-1.6.0-k66')
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'usbk66')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    tag = hashlib.sha256(open(ppf, 'rb').read()).hexdigest()[:10]
    import stage
    snaps = {}
    for on in (1, 0):
        snaps[on] = os.path.join(work, f'{os.path.basename(ppf)}.{tag}.usbk{on}.boot.snap')
        if not os.path.exists(snaps[on]):
            files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
            if on:
                files['/Projects/cfwSettings'] = CFG
            stage.stage(ppf, None, snaps[on], insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    sym = {}
    for ln in open(os.path.join(os.path.dirname(ppf), 'link_k66.map')):
        p = ln.split()
        if len(p) == 2 and p[0].startswith('0x'):
            sym[p[1]] = int(p[0], 16)
    res = []

    def check(name, ok, detail=''):
        res.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if not ok else ''))

    import flows
    import hle

    def host(d):
        """the host side: setup requests and endpoint tokens through stock's usb_isr"""
        vp = d.vp
        st = {'istat': 0}

        def rd_istat(vp, a, size, stored):
            return st['istat']

        def wr_istat(vp, a, size, nv):           # write 1 to clear
            st['istat'] &= ~(nv & 0xff)
        vp.read_rules[ISTAT] = rd_istat
        vp.write_rules[ISTAT] = wr_istat
        u8 = lambda a: vp.mu.mem_read(a, 1)[0]   # noqa: E731

        def token(stat, frame=None):
            if frame is not None:                 # the USB frame number (FRMNUML / H)
                for o, v in ((0xa0, frame & 0xff), (0xa4, frame >> 8 & 7)):
                    vp.mu.mem_write(USB0 + o, bytes([v]))
                    vp.mmio_w[USB0 + o] = v
            vp.mu.mem_write(STAT, bytes([stat]))
            vp.mmio_w[STAT] = stat
            st['istat'] = 8
            vp.call_fn(ISR)

        def setup(rt, rq, val=0, idx=0, ln=0xffff):
            vp.w32(BDT + 4, EP0_RX_BUF)
            vp.w32(BDT, 8 << 16 | 0xd << 2)        # SETUP, 8 bytes, EP 0 RX even
            vp.mu.mem_write(EP0_RX_BUF, struct.pack('<BBHHH', rt, rq, val, idx, ln))
            bank = u8(EP0_BANK)
            vp.mu.mem_write(ENDPT0, b'\x0d')
            vp.mmio_w[ENDPT0] = 0x0d
            token(0x00)
            if u8(ENDPT0) == 0x0f:
                return 'stall'
            desc, addr = vp.r32(BDT + 8 * (2 | bank)), vp.r32(BDT + 8 * (2 | bank) + 4)
            if not desc & 0x80:
                return None                       # (nothing sent: a request with an OUT data stage)
            n = desc >> 16 & 0x3ff
            rest, rem = vp.r32(EP0_PTR), struct.unpack('<H', vp.mu.mem_read(EP0_REM, 2))[0]
            total = (rest - addr + rem) if rest else n if n < 64 or u8(EP0_BANK) == bank else None
            if total is None:                     # two packets queued, nothing left
                d2 = vp.r32(BDT + 8 * (2 | bank ^ 1))
                total = n + (d2 >> 16 & 0x3ff)
            return addr, bytes(vp.mu.mem_read(addr, total)) if total else b''
        return token, setup, u8

    stock_cfg = None
    # ---- switched off: stock as it was
    d = Device(ppf, snaps[0])
    vp = d.vp
    d.s.run_ms(100)
    token, setup, u8 = host(d)
    check('off: nothing taken from the external RAM allocator', vp.r32(0x1fff4354 + 8) == 0x1180, hex(vp.r32(0x1fff4354 + 8)))
    check('off: state up, not on, never left the bus', vp.r32(USBK + K_MAGIC) == 0x55534b36 and u8(USBK + K_ON) == 0 and
          u8(USBK + K_PHASE) == 0, f'{vp.r32(USBK + K_MAGIC):#x} on {u8(USBK + K_ON)} phase {u8(USBK + K_PHASE)}')
    r = setup(0x80, 6, 0x0200)
    stock_cfg = r[1] if r else b''
    check('off: stock\'s config descriptor (0xb5 B, 4 interfaces)', r and r[0] == STOCK_CFG and len(r[1]) == 0xb5 and
          r[1][4] == 4, str(r and (hex(r[0]), len(r[1]))))
    setup(0x00, 9, 1)
    check('off: SET_CONFIGURATION leaves endpoints 8 / 9 off', u8(ENDPT0 + 32) == 0 and u8(ENDPT0 + 36) == 0 and
          bytes(vp.mu.mem_read(ENDPT0 + 4, 28))[::4] == bytes.fromhex('15191515191519'),
          bytes(vp.mu.mem_read(ENDPT0, 40))[::4].hex())
    check('off: SET_INTERFACE 6 stalled (stock)', setup(0x01, 11, 1, 6, 0) == 'stall')

    # ---- switched on
    d = Device(ppf, snaps[1])
    s, vp = d.s, d.vp
    s.run_ms(100)
    token, setup, u8 = host(d)
    xp = vp.r32(XRAM + 4)
    check('on: its rings (4 KB) from stock\'s external RAM allocator', vp.r32(USBK + K_TH) == xp - 4096 and
          0x70000000 <= xp - 4096 and vp.r32(XRAM + 8) == 0x1180 - 4096, f'{vp.r32(USBK + K_TH):#x} {xp:#x} {vp.r32(XRAM + 8):#x}')
    check('on: on, left the bus and came back (pull-up on)', u8(USBK + K_ON) == 1 and u8(USBK + K_PHASE) == 2 and
          u8(CONTROL) == 0x10, f'on {u8(USBK + K_ON)} phase {u8(USBK + K_PHASE)} control {u8(CONTROL):#x}')
    r = setup(0x80, 6, 0x0100)
    check('on: device descriptor still stock\'s (stock path through the hook)', r and r[0] == STOCK_DEV and
          len(r[1]) == 18 and r[1][:2] == b'\x12\x01', str(r and (hex(r[0]), r[1].hex())))
    r = setup(0x80, 6, 0x0200)
    cfg = r[1] if r else b''
    ok = len(cfg) == 363 and cfg[2:5] == bytes([0x6b, 1, 7]) and cfg[5:0xb5] == stock_cfg[5:] and cfg[:2] == stock_cfg[:2]
    walk, i, ifs, eps = True, 0, set(), []
    while ok and i < len(cfg):
        ln, ty = cfg[i], cfg[i + 1]
        walk &= ln > 0
        if ty == 4:
            ifs.add(cfg[i + 2])
        if ty == 5 and i >= 0xb5:
            eps.append((cfg[i + 2], cfg[i + 3], struct.unpack_from('<H', cfg, i + 4)[0]))
        i += max(ln, 1)
    check('on: config = stock\'s + audio (363 B, 7 interfaces)', ok and walk and i == 363 and ifs == set(range(7)),
          f'{len(cfg)} {cfg[:9].hex()} {sorted(ifs)}')
    check('on: endpoints 0x08 OUT 192, 0x88 feedback 3, 0x89 IN 184', eps == [(0x08, 5, 192), (0x88, 0x11, 3),
          (0x89, 5, 184)], str(eps))
    setup(0x00, 9, 1)
    check('on: SET_CONFIGURATION: stock\'s 1..7, 8 = 0x1c, 9 = 0x14',
          bytes(vp.mu.mem_read(ENDPT0 + 4, 36))[::4] == bytes.fromhex('151915151915191c14'),
          bytes(vp.mu.mem_read(ENDPT0, 40))[::4].hex())
    bd = BDT + 8 * 8                               # EP 2 RX even (CDC data): stock's token path through the hook
    pk = vp.r32(bd + 4)
    vp.mu.mem_write(pk, b'hello')
    vp.w32(bd, 5 << 16 | 1 << 2)
    token(0x20)
    check('on: a CDC packet on EP 2 still queued by stock', pk and vp.r32(RX_LAST + 4) == pk - 8 and
          struct.unpack('<H', vp.mu.mem_read(pk - 8, 2))[0] == 5, f'{pk:#x} {vp.r32(RX_LAST + 4):#x}')
    check('on: requests to other interfaces / endpoints: stock (stall)', setup(0x01, 11, 1, 2, 0) == 'stall' and
          setup(0x22, 1, 0x0100, 0x08, 3) == 'stall')
    check('on: SET_INTERFACE 4 alt 1 refused', setup(0x01, 11, 1, 4, 0) == 'stall')

    # to the computer
    r = setup(0x01, 11, 1, 6, 0)
    armed = [vp.r32(BDT + 8 * b) for b in (38, 39)]
    check('SET_INTERFACE 6 alt 1: EP 9 IN armed (zero-length status)', r is not None and r[1] == b'' and
          all(a & 0x80 and 43 * 4 <= a >> 16 <= 46 * 4 for a in armed), str([hex(a) for a in armed]))
    r = setup(0x81, 10, 0, 6, 1)
    check('GET_INTERFACE 6 = 1', r is not None and r[1] == b'\x01', str(r))
    flows.load_samples(s, [0])
    s.pad(0, 0, hold_ms=40, after_ms=100)
    s.tap(8, hold_ms=40, after_ms=200)               # play
    hle.enable_audio(vp)
    clk = {'t': vp.ms}

    def usb_ms():                                    # the next USB frame: one per emulated millisecond (a run_ms(1)
        clk['t'] += 1                                # may run longer: then the frames catch up, as a host's would)
        while vp.ms < clk['t']:
            s.run_ms(1)
    sizes, frames, runs, fills = [], [], [], []
    for i in range(1200):                            # 1.2 s of frames, one IN packet a millisecond
        o = i & 1
        desc, addr = vp.r32(BDT + 8 * (38 + o)), vp.r32(BDT + 8 * (38 + o) + 4)
        n = (desc >> 16 & 0x3ff) // 4
        if i == 200:
            b0 = vp.audio_blocks
        if i >= 200:
            sizes.append(n)
            runs.append(u8(USBK + K_TH_RUN))
            fills.append((vp.r32(USBK + K_TH_W) - vp.r32(USBK + K_TH_W + 4), n, vp.ms))
            frames += struct.unpack(f'<{2 * n}h', vp.mu.mem_read(addr, 4 * n))
        token(0x98 | o << 2, i)
        usb_ms()
    avg, want = sum(sizes) / len(sizes), blocks_per_ms(vp) * 128   # (the K66's 44117.647 Hz, I2S0_MDR)
    check('to the computer: 43..46 frames a packet, the Play\'s rate on average, no gap', min(sizes) >= 43 and
          max(sizes) <= 46 and abs(avg - want) < 0.1 and all(runs), f'{min(sizes)}..{max(sizes)} avg {avg:.3f} '
          f'produced {want:.3f} gaps {runs.count(0)} around the first: '
          f'{fills[max(0, runs.index(0) - 12):runs.index(0) + 3] if 0 in runs else ""}')
    pl, pr = max(abs(x) for x in frames[0::2]), max(abs(x) for x in frames[1::2])
    check('to the computer: the Play\'s output (track 1) in them, streaming', pl > 500 and pr > 500 and
          u8(USBK + K_TH_RUN) == 1, f'{pl} {pr} run {u8(USBK + K_TH_RUN)}')
    s.tap(8, hold_ms=40, after_ms=300)               # stop
    setup(0x01, 11, 0, 6, 0)
    w = vp.r32(USBK + K_TH_W)
    s.run_ms(20)
    check('SET_INTERFACE 6 alt 0: EP 9 disarmed, nothing queued', vp.r32(BDT + 8 * 38) == 0 and
          vp.r32(BDT + 8 * 39) == 0 and vp.r32(USBK + K_TH_W) == w, str(vp.r32(USBK + K_TH_W) - w))

    # from the computer: a 441 Hz sine, 44.1 frames a millisecond
    setup(0x01, 11, 1, 5, 0)
    fbs = [vp.r32(BDT + 8 * b) for b in (32, 33, 34, 35)]
    check('SET_INTERFACE 5 alt 1: EP 8 OUT armed (192), feedback armed (3)', all(a & 0x80 for a in fbs) and
          [a >> 16 for a in fbs] == [192, 192, 3, 3] and abs(vp.r32(vp.r32(BDT + 8 * 34 + 4)) - FB_NOM) < FB_NOM // 32,
          str([hex(a) for a in fbs]))
    ph, acc, fb, runs, rate = 0, 0, [], [], FB_NOM   # the host: frames at the feedback's rate (10.14)
    clk['t'] = vp.ms
    b0 = vp.audio_blocks
    for i in range(1000):
        o = i & 1
        acc += rate
        n, acc = acc >> 14, acc & 0x3fff
        pk = b''.join(struct.pack('<hh', v, v) for v in
                      (int(AMP * math.sin(2 * math.pi * (ph + k) / 100)) for k in range(n)))
        ph += n
        vp.mu.mem_write(vp.r32(BDT + 8 * (32 + o) + 4), pk)
        vp.w32(BDT + 8 * (32 + o), len(pk) << 16 | 1 << 2)
        token(0x80 | o << 2, 5000 + i)
        if i % 32 == 0:
            token(0x88 | o << 2, 5000 + i)           # the feedback read
            fb.append(vp.r32(vp.r32(BDT + 8 * (34 + o) + 4)) & 0xffffff)
            rate = fb[-1]
        if i == 500:
            b0 = vp.audio_blocks
        if i >= 500:
            runs.append(u8(USBK + K_FH_RUN))
        usb_ms()
    want = blocks_per_ms(vp) * 128 * 16384
    out = max(abs(x) for h in OUT_HALVES for x in struct.unpack('<256h', bytes(vp.mu.mem_read(h, 0x200))))
    check('from the computer: its sound on the Play\'s output, streaming', abs(out - AMP) < 600 and
          u8(USBK + K_FH_RUN) == 1, f'{out} run {u8(USBK + K_FH_RUN)}')
    late = fb[len(fb) // 2:]
    fill = vp.r32(USBK + K_FH_W) - vp.r32(USBK + K_FH_W + 4)
    check('feedback: the Play\'s rate in 10.14 (less its fill\'s correction), followed without a gap', all(runs) and
          abs(sum(late) / len(late) - want) < 0.2 * 16384 and 64 <= fill <= 448, f'{[round(f / 16384, 3) for f in late]} want '
          f'{want / 16384:.3f} gaps {runs.count(0)} fill {vp.r32(USBK + K_FH_W) - vp.r32(USBK + K_FH_W + 4)}')
    setup(0x01, 11, 0, 5, 0)
    check('nothing else taken from the external RAM allocator meanwhile', vp.r32(XRAM + 4) == xp, hex(vp.r32(XRAM + 4)))
    check('SET_INTERFACE 5 alt 0: EP 8 disarmed', all(vp.r32(BDT + 8 * b) == 0 for b in (32, 33, 34, 35)))
    print(f'{sum(res)}/{len(res)} passed')
    sys.exit(0 if all(res) else 1)


if __name__ == '__main__':
    main()
