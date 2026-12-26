#!/usr/bin/env python3
"""Menu > USB Audio (usbaudio.c, canvas 40) on the virtual Play+, real firmware end to end.
The vdev has no USB: the computer is played by replacing stock's host-audio copy (ITCM 0x1338c, which writes the
computer's block over l / r while it streams) with a sine, so every FreePlay path around it runs for real.
  * stems: track 1 playing reaches USB channels 3-4 (the render's buffer, 28 channels; the Play 22), not 9-10
  * THROUGH: the Play's sound and the computer's are mixed (stock replaced the Play's); THROUGH 0 = silent
  * Audio In page: encoder sets THROUGH, SEND + encoder the reverb send; the computer's sound reaches that stem
  * Outputs page: the track 1 meter moves
  * Sample from USB: armed waits for sound, records, Stop writes Take 01.wav (header = frames) and imports it;
    Back while recording discards Take 02
usage: vdev_usbaudio.py <patched.ppf> [--out DIR] [--quiet]   (exit status 0 = all pass)
"""
import argparse
import math
import os
import struct
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, make_wavs  # noqa: E402
import vdev_audio as va  # noqa: E402

WMODE = 0x08 + 0x29                  # cfw_state.view.wmode
USB_SET = 0x94                       # cfw_state.usb_set[4]
USB_PTR = 0x98                       # cfw_state.usb
PLAY = 'play-1.6.0' in os.environ.get('VPLAY_PROFILE', 'playplus')  # the Play RT: FreePlay's device (usbdev.c), switched on
HOST_FN = None if PLAY else 0x1338c  # the computer's block over (l, r, n): Play+ ITCM (stock), Play cfw_usbd_in_mix
STEMS = 0x20060000 if PLAY else 0x20003064            # s16 [128][CH]
CH = 22 if PLAY else 28                              # (the Play: no synth pairs)
FX1 = CH // 2 - 2                                    # the FX pairs: Play+ 12 / 13, Play 9 / 10
K66 = 'k66' in os.environ.get('VPLAY_PROFILE', '')  # the Play K66: usbk66.c, stereo (no stems), its own link map
CFG = struct.pack('<I4BI4B', 0x43464733, 9, 0, 0, 0, 0x76543210, 100, 0, 0, 1 | 4)  # cfwSettings: USB Audio on
# struct usb_au offsets (usbaudio.c)
U_REC, U_REVFIRST, U_FILE, U_LV, U_FRAMES = 828, 831, 835, 836, 868
BTN_TOP, BTN_BOT, BTN_CLICK, BTN_BACK, BTN_PLAY, BTN_SHIFT = 0, 3, 6, 7, 8, 10
AMP = 8000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    ap.add_argument('--quiet', action='store_true', help='probe quiet meters and record at peak 511')
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'audio')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    import hashlib  # the image's hash in the name: a snapshot of an older build would carry its RAM (cfw_ram) over
    tag = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:10]
    snap = os.path.join(work, f'{os.path.basename(a.ppf)}.{tag}.wav.boot.snap')
    if not os.path.exists(snap):
        import stage
        files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
        if PLAY:
            files['/Projects/cfwSettings'] = CFG
        stage.stage(a.ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    out = a.out or os.path.join(work, 'shots')
    os.makedirs(out, exist_ok=True)
    results = []

    def check(name, ok, detail=''):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    import flows
    import hle
    import sdcard
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    ram = vp.profile['cfw_ram']
    u8 = lambda ad: vp.mu.mem_read(ad, 1)[0]  # noqa: E731
    usb = lambda: vp.r32(ram + USB_PTR)  # noqa: E731
    flows.load_samples(s, [0])
    s.pad(0, 0, hold_ms=40, after_ms=100)          # a trig on track 1, step 1

    host = {'on': True, 'ph': 0, 'last': None}

    def host_block(vp, l, r, n, *_):                 # the computer: a 441 Hz sine while "streaming"
        if host['on']:
            buf = b''.join(struct.pack('<h', int(host.get('amp', AMP) * math.sin(2 * math.pi * (host['ph'] + i) / 100)))
                           for i in range(n))
            vp.mu.mem_write(l, buf)
            vp.mu.mem_write(r, buf)
            host['ph'] += n
            host['last'] = struct.unpack(f'<{n}h', buf)
        return 0
    host_fn = HOST_FN
    if PLAY:
        for ln in open(os.path.join(os.path.dirname(a.ppf), 'link.map' if os.path.exists(os.path.join(
                os.path.dirname(a.ppf), 'link.map')) else 'link_k66.map' if K66 else 'link_rt1062.map')):
            p = ln.split()
            if len(p) == 2 and p[1] == 'cfw_usbd_in_mix':
                host_fn = int(p[0], 16) & ~1
    hle.hle(vp, host_fn, host_block)
    hle.enable_audio(vp)
    blocks = va.capture(vp, lambda vp: host.update(last=None),   # (out L/R s16 interleaved, stems, the host's block)
                        lambda vp, out: (out, bytes(128 * CH * 2) if K66 else bytes(vp.mu.mem_read(STEMS, 128 * CH * 2)),
                                         host['last']))

    def take(ms):
        del blocks[:]
        s.run_ms(ms)
        return list(blocks)

    # Observe the real renderer, not just the request to animate a frame.
    # This still uses the simulated computer endpoint above.
    rendered = []
    level_addr = U_LV + (11 if PLAY else 14) * 2

    def observe_meters(cpu):
        ptr = usb()
        if ptr:
            left, right = struct.unpack('<HH', cpu.mu.mem_read(ptr + level_addr, 4))
            rendered.append((u8(ptr + 833), left, right))

    if a.quiet:
        from vdev_sliceview import link_symbol
        vp.hook_addr(link_symbol(a.ppf, 'cfw_usb_render'), observe_meters)

    def quiet_meter(page, label):
        if not a.quiet:
            return
        host['amp'] = 0
        take(550)
        rendered.clear()
        host['amp'] = 511
        take(300)
        check(label + ' renders 511 on both channels', (page, 511, 511) in rendered, str(rendered[-5:]))
        s.shot(os.path.join(out, label + '_quiet.png'))
        rendered.clear()
        host['amp'] = 0
        take(300)
        check(label + ' renders the return to silence', (page, 0, 0) in rendered, str(rendered[-5:]))
        s.shot(os.path.join(out, label + '_silent.png'))
        host['amp'] = AMP
        take(300)

    def out_peak(bl):
        return max((abs(x) for o, _, _ in bl for x in struct.unpack('<256h', o)), default=0)

    def stem_peak(bl, pair):
        m = 0
        for _, st, _ in bl:
            v = struct.unpack(f'<{128 * CH}h', st)
            m = max(m, max(abs(v[f * CH + 2 * pair + c]) for f in range(128) for c in (0, 1)))
        return m

    def beyond_host(bl):                            # the output less the computer's block: the Play's own sound
        m = 0
        for o, _, h in bl:
            if h:
                v = struct.unpack('<256h', o)
                m = max(m, max(abs(v[2 * i + c] - h[i]) for i in range(128) for c in (0, 1)))
        return m

    s.run_ms(300)
    check('USB state allocated', usb() != 0 and vp.r32(usb()) == 0x55534231, hex(usb()))
    check('defaults: THROUGH 100, no sends, Wait For Signal', bytes(vp.mu.mem_read(ram + USB_SET, 4)) == bytes([100, 0, 0, 5 if PLAY else 1]),
          bytes(vp.mu.mem_read(ram + USB_SET, 4)).hex())
    bl = take(300)
    check('the computer alone at THROUGH 100: its level on the outputs', abs(out_peak(bl) - AMP) < 400, str(out_peak(bl)))
    check('no send yet: reverb / delay stems silent', stem_peak(bl, FX1) < 50 and stem_peak(bl, FX1 + 1) < 50,
          f'{stem_peak(bl, FX1)} {stem_peak(bl, FX1 + 1)}')

    # Audio In page
    flows.open_menu(s)
    scr = vp.r32(vp.r32(d.listener + 8) + 0x10)
    root = vp.r32(scr + 0x2c)
    lab = vp.r32(root + 0x34)
    names = [bytes(vp.mu.mem_read(vp.r32(lab + 4 * i), 24)).split(b'\0')[0].decode('latin1')
             for i in range(vp.r32(root + 0x0c))]
    check('Menu has USB Audio', 'USB Audio' in names, str(names))
    flows.enter_item(s, names.index('USB Audio') if 'USB Audio' in names else 0)
    s.run_ms(300)
    off = 'Synths' not in names                     # (the Play: its USB Audio Off / On row first)
    flows.enter_item(s, off + 1)                    # Audio In
    s.run_ms(1500)
    check('Audio In page up (wmode 14)', u8(ram + WMODE) == 14, str(u8(ram + WMODE)))
    s.shot(os.path.join(out, 'usb_in.png'))
    quiet_meter(1, 'input')
    s.turn(-100, after_ms=300)
    check('encoder: THROUGH 0', u8(ram + USB_SET) == 0, str(u8(ram + USB_SET)))
    bl = take(300)
    check('THROUGH 0: the computer not on the outputs', out_peak(bl) < 50, str(out_peak(bl)))
    s.tap(BTN_BOT, after_ms=200)
    s.turn(50, after_ms=300)
    check('SEND + encoder: reverb send 50', u8(ram + USB_SET + 1) == 50, str(u8(ram + USB_SET + 1)))
    bl = take(600)
    rev = FX1 if u8(usb() + U_REVFIRST) else FX1 + 1
    STEMS_ON = not K66
    if K66:  # (THROUGH 0: the computer reaches the output only through the reverb: the mixer's FX hook)
        check('reverb send: the computer reaches the output through the reverb', out_peak(bl) > 100, str(out_peak(bl)))
    if STEMS_ON:
        check('reverb send: the computer reaches the reverb stem', stem_peak(bl, rev) > 200, str(stem_peak(bl, rev)))
        check('and not the delay stem', stem_peak(bl, 2 * FX1 + 1 - rev) < 50, str(stem_peak(bl, 2 * FX1 + 1 - rev)))
    s.run_ms(800)
    s.shot(os.path.join(out, 'usb_in_send.png'))
    s.turn(-50, after_ms=200)
    s.tap(BTN_TOP, after_ms=200)
    s.turn(100, after_ms=300)
    check('back to THROUGH 100, send 0', bytes(vp.mu.mem_read(ram + USB_SET, 3)) == bytes([100, 0, 0]),
          bytes(vp.mu.mem_read(ram + USB_SET, 3)).hex())
    s.tap(BTN_BACK, after_ms=600)
    check('Back: page gone', u8(ram + WMODE) != 14, str(u8(ram + WMODE)))

    # Outputs page, with track 1 playing (Play leaves the Menu: start it first)
    def menu_names():
        try:
            scr = vp.r32(vp.r32(d.listener + 8) + 0x10)
            sub = vp.r32(scr + 0x2c)
            if not u8(scr + 0x28) or not sub:
                return []
            lab = vp.r32(sub + 0x34)
            return [bytes(vp.mu.mem_read(vp.r32(lab + 4 * i), 24)).split(b'\0')[0] for i in range(vp.r32(sub + 0x0c))]
        except Exception:
            return []

    def goto(page):                                 # to a USB Audio page from wherever we are
        for _ in range(6):
            if u8(ram + WMODE) == 14:                # on one of our pages (no rows): Back to the list
                s.tap(BTN_BACK, after_ms=400)
                continue
            nm = menu_names()
            if b'Sample from USB' in nm:
                break
            if b'USB Audio' in nm:
                flows.enter_item(s, nm.index(b'USB Audio'))
                s.run_ms(300)
            elif nm:
                s.tap(BTN_BACK, after_ms=300)
            else:
                flows.open_menu(s)
        flows.enter_item(s, off + page)
        s.run_ms(1200)

    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)      # from the USB Audio list
    check('Play from the USB Audio list: no page, nothing stale', u8(ram + WMODE) != 14, str(u8(ram + WMODE)))
    goto(0)
    check('Outputs page up while playing', u8(ram + WMODE) == 14 and u8(usb() + 833) == 0, str(u8(ram + WMODE)))
    bl = take(1200)
    if STEMS_ON:
        check('stems: track 1 on USB 3-4', stem_peak(bl, 1) > 500, str(stem_peak(bl, 1)))
    if not K66:
        check('stems: not on USB 9-10 (track 4)', stem_peak(bl, 4) < 50, str(stem_peak(bl, 4)))
    play = beyond_host(bl)
    check('the Play mixed with the computer (stock replaced it)', play > 500, str(play))
    lv = struct.unpack('<16H', vp.mu.mem_read(usb() + U_LV, 32))
    check('Outputs: the Track 1 and master meters move, Track 5 not', (lv[1] > 500 or not STEMS_ON) and lv[0] > 500 and
          lv[5] == 0, str(lv))
    s.run_ms(500)
    s.shot(os.path.join(out, 'usb_out.png'))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)      # stop
    check('Play on the Outputs page: still up', u8(ram + WMODE) == 14, str(u8(ram + WMODE)))

    quiet_meter(0, 'outputs')

    # Sample from USB
    goto(2)
    quiet_meter(2, 'recorder')
    check('Sample from USB page up', u8(ram + WMODE) == 14 and u8(usb() + 833) == 2, str(u8(ram + WMODE)))
    def takes():
        try:
            fs = __import__('pyfat').Fat32(vp.card.path)
            try:
                return {n for n, a, sz in fs.listdir('/Samples/USB Takes')}
            finally:
                fs.close()
        except Exception:
            return set()
    before = takes()
    host['on'] = False
    s.tap(BTN_TOP, after_ms=300)
    check('ARM with Wait For Signal: armed', u8(usb() + U_REC) == 1 and u8(usb() + U_FILE) == 1,
          f'rec {u8(usb() + U_REC)} file {u8(usb() + U_FILE)}')
    s.shot(os.path.join(out, 'usb_rec_armed.png'))
    s.run_ms(300)
    check('silence: still armed, nothing recorded', u8(usb() + U_REC) == 1 and vp.r32(usb() + U_FRAMES) == 0,
          str(vp.r32(usb() + U_FRAMES)))
    recording_amp = 511 if a.quiet else AMP
    host['amp'] = recording_amp
    host['on'] = True
    s.run_ms(1000)
    check('sound: recording', u8(usb() + U_REC) == 2, str(u8(usb() + U_REC)))
    s.shot(os.path.join(out, 'usb_rec_on.png'))
    s.tap(BTN_CLICK, after_ms=1500)
    frames = vp.r32(usb() + U_FRAMES)
    if a.quiet:
        check('quiet take has no dropped blocks', vp.r32(usb() + 788) == 0)
        host['amp'] = AMP
    check('Stop: file closed', u8(usb() + U_FILE) == 0 and u8(usb() + U_REC) == 0)
    new = sorted(takes() - before)
    check('one new take on the card', len(new) == 1, str(new))
    wav = sdcard.read_file(vp.card.path, '/Samples/USB Takes/' + new[0]) if new else None
    ok = wav is not None and wav[:4] == b'RIFF' and wav[8:16] == b'WAVEfmt ' and \
        struct.unpack_from('<I', wav, 40)[0] == frames * 4 and len(wav) == 44 + frames * 4
    check('the take: header matches its frames', ok, f'frames {frames} len {len(wav) if wav else None}')
    check('about a second recorded', 30000 < frames < 60000, str(frames))
    if wav:
        pcm = struct.unpack_from(f'<{min(2000, frames * 2)}h', wav, 44)
        check('the take holds the sine', recording_amp - (5 if a.quiet else 400) < max(abs(x) for x in pcm) <= recording_amp + 2, str(max(abs(x) for x in pcm)))
    check('imported: toast says so', 'Saved to USB Takes' in d.texts(), str(d.texts())[:200])
    s.tap(BTN_BOT, after_ms=200)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(BTN_BOT, after_ms=200)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(100)
    check('OPTIONS: Wait off, Shift + OPTIONS: Pause on', u8(ram + USB_SET + 3) & 3 == 2, str(u8(ram + USB_SET + 3)))
    kept = takes()
    s.tap(BTN_TOP, after_ms=600)
    check('ARM without Wait: recording at once', u8(usb() + U_REC) == 2, str(u8(usb() + U_REC)))
    s.tap(BTN_BACK, after_ms=1000)
    check('Back while recording: the take discarded', takes() == kept and u8(usb() + U_FILE) == 0, str(takes() - kept))
    check('page still up after Cancel', u8(ram + WMODE) == 14, str(u8(ram + WMODE)))

    # the card failing mid-take (disk_write answers RES_ERROR): the take stops there, Stop keeps it without "Saved"
    s.tap(BTN_TOP, after_ms=600)
    check('ARM again: a new name (the kept take is not overwritten)', u8(usb() + U_REC) == 2 and u8(usb() + U_FILE) == 1,
          f'rec {u8(usb() + U_REC)} file {u8(usb() + U_FILE)}')
    A = hle.A
    wa = vp.profile['disk_write'] & ~1
    good = vp.addr_hooks[wa]

    def bad_write(vp):
        vp.mu.reg_write(A.UC_ARM_REG_R0, 1)
        vp.mu.reg_write(A.UC_ARM_REG_PC, vp.mu.reg_read(A.UC_ARM_REG_LR))
    vp.addr_hooks[wa] = bad_write
    s.run_ms(800)
    check('card write failed: the take stopped (page: CARD ERROR)', u8(usb() + U_FILE) == 2 and u8(usb() + U_REC) == 0,
          f'rec {u8(usb() + U_REC)} file {u8(usb() + U_FILE)}')
    s.shot(os.path.join(out, 'usb_rec_card_error.png'))
    vp.addr_hooks[wa] = good
    del vp.eve.cmd_log[:]
    s.tap(BTN_TOP, after_ms=1500)
    t = d.texts()
    check('Stop after a card error: no "Saved"', u8(usb() + U_FILE) == 0 and not any('Saved' in x for x in t) and
          any('Card' in x for x in t), str(t)[:200])
    w1 = sdcard.read_file(vp.card.path, '/Samples/USB Takes/' + new[0]) if new else None
    check('the first take untouched, the cut one next to it', wav is not None and w1 == wav and len(takes() - kept) == 1,
          f'{len(w1) if w1 else None} vs {len(wav) if wav else None}, new {sorted(takes() - kept)}')
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
