#!/usr/bin/env python3
"""The Play's USB audio device (usbdev.c, Menu > USB Audio > USB Audio) on the virtual Play RT, real firmware end to end.
The vdev has no USB controller: the stack's audio send / receive are stubbed (recorded) and the endpoint completions and
clock requests are played by calling the audio classes' callback the way the class driver does.
  * switched on (cfwSettings bit): the two audio classes registered in stock's empty slots, the audio flags and the
    channel counts set, the class handles on the composite device
  * to the computer: 22 x 32-bit frames (no synth channels: hardware 2026-12-04), 4..7 a microframe; track 1 on
    channels 3-4, the output on 1-2, 5-18 silent
  * from the computer: its frames reach the Play's output; the feedback near 44100 / 8000 in 16.16
  * the clock source's requests: 44.1 kHz, valid, one range; others refused
  * switched off (no settings file): stock's slots, flags and descriptors untouched
usage: vdev_usbdev.py <patched.ppf>   (exit status 0 = all pass; the Play RT image)"""
import hashlib
import math
import os
import struct
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'vdev'), HERE]
from vdev_slice import Device  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, make_wavs  # noqa: E402

CLASSES, FLAGS, COMP_PTR, COMP = 0x2000058c, 0x200005d4, 0x20008088, 0x200080a4
CH_BYTES = (0x20000122, 0x20000153, 0x2000019a, 0x200001e8)
SEND, RECV = 0x6003cca8, 0x6003cccc          # the audio class's send / receive (stubbed)
OUT_HALVES = (0x2000181C, 0x20001A1C)
USBD, TH_W = 0x20061610, 44                 # usbdev.c's state (target.h USBD_STATE), its th_w (th_r next)
SCRATCH = 0x81fff000                          # SDRAM past the sample pool: messages, packets
CFG = struct.pack('<I4BI4B', 0x43464733, 9, 0, 0, 0, 0x76543210, 100, 0, 0, 1 | 4)  # cfwSettings: USB Audio on
AMP = 8000


def main():
    ppf = sys.argv[1]
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'usbdev')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    tag = hashlib.sha256(open(ppf, 'rb').read()).hexdigest()[:10]
    import stage
    snaps = {}
    for on in (1, 0):
        snaps[on] = os.path.join(work, f'{os.path.basename(ppf)}.{tag}.usbdev{on}.boot.snap')
        if not os.path.exists(snaps[on]):
            files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
            if on:
                files['/Projects/cfwSettings'] = CFG
            stage.stage(ppf, None, snaps[on], insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    sym = {}
    mp = os.path.join(os.path.dirname(ppf), 'link.map')
    for ln in open(mp if os.path.exists(mp) else os.path.join(os.path.dirname(ppf), 'link_rt1062.map')):
        p = ln.split()
        if len(p) == 2 and p[0].startswith('0x'):
            sym[p[1]] = int(p[0], 16)
    res = []

    def check(name, ok, detail=''):
        res.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if not ok else ''))

    import flows
    import hle
    # ---- switched off: stock as it was
    d = Device(ppf, snaps[0])
    vp = d.vp
    d.s.run_ms(100)
    slots = [vp.r32(CLASSES + 36 + 4 * i) for i in range(6)]
    flags = bytes(vp.mu.mem_read(FLAGS, 3))
    chs = [vp.mu.mem_read(a, 1)[0] for a in CH_BYTES]
    check('off: stock slots, flags, descriptors', slots == [0] * 6 and flags == b'\x01\x00\x00' and chs == [0] * 4,
          f'{slots} {flags.hex()} {chs}')

    # ---- switched on
    d = Device(ppf, snaps[1])
    s, vp = d.s, d.vp
    u8 = lambda ad: vp.mu.mem_read(ad, 1)[0]  # noqa: E731
    cb = sym['cfw_usbd_cb'] | 1
    slot = [(vp.r32(CLASSES + 36 + 12 * k), vp.r32(CLASSES + 40 + 12 * k), vp.r32(CLASSES + 44 + 12 * k)) for k in (0, 1)]
    comp = vp.r32(COMP_PTR)
    check('on: two audio classes in the empty slots', all(c == cb and i for c, h, i in slot), str(slot))
    check('on: audio flags, 22 channels', bytes(vp.mu.mem_read(FLAGS, 3)) == b'\x01\x01\x01' and
          all(u8(a) == 22 for a in CH_BYTES), bytes(vp.mu.mem_read(FLAGS, 3)).hex())
    h_to, h_from = slot[0][1], slot[1][1]
    if not comp and not h_to:  # the vdev has no USB controller: the stack's class init fails (stock's MIDI handle stays
        comp, h_to, h_from = COMP, SCRATCH + 0x800, SCRATCH + 0x900  # 0 too) -> what it would have set, set here
        vp.w32(CLASSES + 40, h_to)
        vp.w32(CLASSES + 52, h_from)
        vp.w32(comp + 0x5c, h_to)
        vp.w32(comp + 0x50, h_from)
        vp.w32(COMP_PTR, comp)
        print('(vdev: no USB controller, the class handles set by the test)')
    else:
        check('on: the class handles on the composite device', comp and vp.r32(comp + 0x5c) == h_to and
              vp.r32(comp + 0x50) == h_from, hex(comp))

    sent = []

    def stub(vp, h, ep, buf, ln, *_):
        sent.append((h, ep, bytes(vp.mu.mem_read(buf, ln)) if ln else b''))
        return 0
    hle.hle(vp, SEND, stub)
    hle.hle(vp, RECV, lambda vp, *a: 0)
    hle.enable_audio(vp)

    def call(h, ev, buf=0, ln=0, req=False):
        if req:
            vp.mu.mem_write(SCRATCH, struct.pack('<IIIB', 0, 0, 0, 1))
        else:
            vp.mu.mem_write(SCRATCH, struct.pack('<II', buf, ln))
        return vp.call_fn(cb, h, ev, SCRATCH)

    # to the computer: track 1 playing, the interface on
    flows.load_samples(s, [0])
    s.pad(0, 0, hold_ms=40, after_ms=100)
    s.tap(8, hold_ms=40, after_ms=200)                  # play
    vp.mu.mem_write(comp + 0xbf, b'\x01')
    s.run_ms(30)
    frames, ok_n = [], True
    for i in range(4000):                               # 0.5 s of microframes, the audio running between
        del sent[:]
        call(h_to, 1, 0, 0)
        if len(sent) != 1 or sent[0][1] != 2 or len(sent[0][2]) % 88:
            ok_n = False
            break
        n = len(sent[0][2]) // 88
        ok_n &= 4 <= n <= 7
        frames += [struct.unpack('<22i', sent[0][2][88 * f:88 * f + 88]) for f in range(n)]
        if i % 8 == 7:
            s.run_ms(1)
    peak = lambda c: max(abs(f[c] >> 16) for f in frames) if frames else 0  # noqa: E731
    check('to the computer: 4..7 frames of 22 x 32 bits each microframe', ok_n and len(frames) > 2000, f'{len(frames)}')
    check('to the computer: the output on 1-2, track 1 on 3-4, 5-18 silent',
          peak(0) > 500 and peak(1) > 500 and peak(2) > 500 and peak(3) > 500 and max(peak(c) for c in range(4, 18)) == 0,
          str([peak(c) for c in range(22)]))
    s.tap(8, hold_ms=40, after_ms=300)                  # stop
    vp.mu.mem_write(comp + 0xbf, b'\x00')
    s.run_ms(20)
    for _ in range(98):                                 # the track's release tail: wait for the Play to go quiet
        if max(abs(x) for h in OUT_HALVES for x in struct.unpack('<256h', bytes(vp.mu.mem_read(h, 0x200)))) < 300:
            break
        s.run_ms(10)
    check('to the computer: off again, nothing kept', vp.r32(USBD + TH_W) == vp.r32(USBD + TH_W + 4),
          f'{vp.r32(USBD + TH_W)} {vp.r32(USBD + TH_W + 4)}')

    # from the computer: a 441 Hz sine, 6 frames a packet, then the Play's output
    vp.mu.mem_write(comp + 0xbd, b'\x01')
    ph = 0
    for _ in range(400):
        pk = b''.join(struct.pack('<hh', v, v) for v in
                      (int(AMP * math.sin(2 * math.pi * (ph + i) / 100)) for i in range(6)))
        ph += 6
        vp.mu.mem_write(SCRATCH + 0x100, pk)
        call(h_from, 2, SCRATCH + 0x100, len(pk))
    del sent[:]
    call(h_from, 1, 0, 4)                               # the feedback endpoint done
    fb = struct.unpack('<I', sent[0][2])[0] if sent and sent[0][1] == 3 and len(sent[0][2]) == 4 else 0
    check('feedback: 44100 / 8000 in 16.16, less as the ring fills', 0x50000 < fb <= 0x58333 + 0x1000, hex(fb))
    s.run_ms(15)
    out = max(abs(x) for h in OUT_HALVES for x in struct.unpack('<256h', bytes(vp.mu.mem_read(h, 0x200))))
    check('from the computer: its sound on the Play\'s output', abs(out - AMP) < 600, str(out))

    # the clock source's requests
    def req(ev):
        r = call(h_to, ev, req=True)
        b, n = vp.r32(SCRATCH + 4), vp.r32(SCRATCH + 8)
        return r, bytes(vp.mu.mem_read(b, n)) if b and n < 64 else b''
    r1, f = req(0x8130)
    r2, v = req(0x8131)
    r3, rg = req(0x8630)
    r4, _ = req(0x8e30)
    check('requests: 44.1 kHz, valid, one range, others refused', (r1, r2, r3, r4) == (0, 0, 0, 5) and
          f == struct.pack('<I', 44100) and v == b'\x01' and rg == struct.pack('<HIII', 1, 44100, 44100, 0),
          f'{(r1, r2, r3, r4)} {f.hex()} {v.hex()} {rg.hex()}')
    print(f'{sum(res)}/{len(res)} passed')
    sys.exit(0 if all(res) else 1)


if __name__ == '__main__':
    main()
