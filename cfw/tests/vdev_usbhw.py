#!/usr/bin/env python3
"""USB on the virtual Play with the controller model (usbctl.py) and a virtual computer (usbhost.py): the firmware's
own USB stack, unmodified, end to end. The computer is plugged in from power-on (it enumerates while the Play boots).
  * enumeration: descriptors valid (USB 2.0, IADs, UAC1 / UAC2, MIDI; spec deviations real hosts accept are listed
    as warnings), strings, configuration; on the K66 with USB Audio on: the device leaves the bus once and comes back
  * audio class requests (UAC2 clock: 44.1 kHz, one range)
  * to the computer while a pattern plays: packet sizes, the rate, and every channel sample-exact against what the
    Play renders (Play+ / RT: the 28 / 22-channel stem buffer; K66: the codec output) with a constant latency
  * from the computer while the Play is stopped: a numbered pattern reaches the codec with no frame lost or repeated;
    the feedback converges on the nominal rate; no packet finds the endpoint unprimed
  * the codec clock +-1000 ppm off the USB clock, both directions streaming: the rate to the computer and the
    feedback follow it, the computer's pattern stays continuous
  * USB MIDI: Start / Clock / Stop to the computer with Play / Stop (24 clocks a beat)
  * unplug / plug back: enumerates again, both streams restart clean
usage: vdev_usbhw.py <ppf> [--board playplus|rt|k66] [--short]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import os
import struct
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'vdev'), HERE]
os.environ['VPLAY_USB'] = '1'
import boot  # noqa: E402
import flows  # noqa: E402
import hle  # noqa: E402
import usbhost  # noqa: E402
from audiotap import CodecTap  # noqa: E402
from session import Session  # noqa: E402
from usbhost import IsoIn, IsoOut, IsoFeedback  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, make_wavs  # noqa: E402

CFG = struct.pack('<I4BI4B', 0x43464733, 9, 0, 0, 0, 0x76543210, 100, 0, 0, 1 | 4)  # cfwSettings: USB Audio on
BOARDS = {
    'playplus': dict(profile='playplus-1.3.0', halves=(0x2000281C, 0x20002A1C), stems=0x20003064, cfg=False, ch=28),
    'rt': dict(profile='play-1.6.0-rt', halves=(0x2000181C, 0x20001A1C), stems=0x20060000, cfg=True, ch=22),  # (no synths)
    'k66': dict(profile='play-1.6.0-k66', halves=(0x1FFF0200, 0x1FFF0400), stems=None, cfg=True, ch=2),
}
BTN_PLAY = 8


class BootSession(Session):
    def __init__(self, vp):          # noqa: super not called: the device is booted here, not restored
        self.vp = vp



def blocks_per_ms(vp):
    """audio blocks a ms: the board's own rate (the cycle vdev, claude/vdev-cycles), else the older vdev's 44.1"""
    import hle
    f = getattr(hle, 'audio_blocks_per_ms', None)
    return f(vp) if f else hle.AUDIO_BLOCKS_PER_MS

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--board', choices=BOARDS)
    ap.add_argument('--short', action='store_true', help='shorter streams (a quick look, not the full check)')
    a = ap.parse_args()
    prof = os.environ.get('VPLAY_PROFILE', '')
    board = a.board or ('k66' if 'k66' in prof else 'rt' if 'play-1.6.0' in prof else 'playplus')
    B = BOARDS[board]
    os.environ['VPLAY_PROFILE'] = B['profile']
    work = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
    if B['cfg']:
        files['/Projects/cfwSettings'] = CFG
    scale = 0.5 if a.short else 1.0
    results = []
    t_start = time.time()

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    def info(text):
        print(f'     {text}', flush=True)

    vp = boot.make(a.ppf, sd_files=files)
    s = BootSession(vp)
    u = vp.usb
    if hasattr(u, 'vbus'):
        u.vbus = True
    host = usbhost.UsbHost(vp, u)
    hle.enable_audio(vp)                         # the codec runs from power-on, as on hardware
    tap = CodecTap(vp, B['halves'])
    stems = []                                   # per block: s16 [128][ch] the Play rendered for USB

    if B['stems']:
        def stem_tap(vp):
            stems.append(struct.unpack(f'<{128 * B["ch"]}h', bytes(vp.mu.mem_read(B['stems'], 256 * B['ch']))))
        vp.audio_taps.append(stem_tap)

    order = []                                   # Play+: per audio callback 'c', then 'p' (the 28 channels queued for
    if board == 'playplus':                      # the computer, ITCM 0x132dc) and 'r' (the render, `blx` at 0x600ad394)
        from unicorn import UC_HOOK_CODE
        for at, tag in ((0x600ad378, 'c'), (0x132dc, 'p'), (0x600ad394, 'r')):
            vp.mu.hook_add(UC_HOOK_CODE, lambda mu, a, n, d, t=tag: order.append(t), begin=at, end=at)

    def run_ms(n):
        t = getattr(vp, 'ms', 0) + n
        vp.run(10 ** 12, on_chunk=lambda v: setattr(v, 'stopped', '_ok') if v.ms >= t else None)
        if vp.stopped == '_ok':
            vp.stopped = None
        if vp.stopped:
            raise RuntimeError(vp.stopped)
    s.run_ms = run_ms
    print(f'booting {os.path.basename(a.ppf)} ({board}) with the computer plugged in ...', flush=True)
    run_ms(BOOT_MS)
    info(f'booted in {time.time() - t_start:.0f} s; USB IRQs {getattr(vp, "irq_taken", {}).get(u.irq, 0)}, '
         f'audio blocks {getattr(vp, "audio_blocks", 0)} (late {getattr(vp, "audio_lost", 0)})')
    for t, e in host.events:
        info(f'{t:9.1f} ms  {e}')

    # ---- enumeration
    ok = host.state == 'configured'
    check('enumerated and configured while booting', ok, f'state {host.state}, problems {host.problems}')
    if not ok:
        return finish(results, u, host)
    errs, warns = usbhost.split(host.problems)
    check('descriptors valid (USB 2.0 / IAD / audio / MIDI)', not errs, '; '.join(errs))
    for w in warns:
        info(f'warning (hosts accept it): {w}')
    info(f'device {host.dev.hex()}  strings {[v for k, v in host.strings.items() if k]}')
    if board == 'k66':
        left = sum('left the bus' in e for _, e in host.events)
        check('K66: left the bus once at start-up and came back (USB Audio on)', left == 1 and host.enumerations == 2,
              f'{left} times, {host.enumerations} enumerations')
    au = host.cfg_model['audio']
    asi = {v['dir']: (k, v) for k, v in au['as_ifs'].items()}
    check('audio function: one streaming interface each way', set(asi) == {'in', 'out'}, str(list(au['as_ifs'])))
    if set(asi) != {'in', 'out'}:
        return finish(results, u, host)
    (ki, vi), (ko, vo) = asi['in'], asi['out']
    hs = u.speed == 'high'
    info(f'UAC{au.get("version")}, {u.speed} speed; to the computer {vi["chans"]} x {vi["sub"]} B ({vi["bits"]} bit) '
         f'EP {vi["ep"]["addr"]:#04x}; from it {vo["chans"]} x {vo["sub"]} B EP {vo["ep"]["addr"]:#04x}, feedback '
         f'{vo["fb"]["addr"]:#04x}' if vo['fb'] else '')
    if au.get('version') == 2:
        for c in sorted(au['clocks']):
            try:
                cur = host.request(run_ms, 0xA1, 1, 0x0100, c << 8 | 0, 4)
                rng = host.request(run_ms, 0xA1, 2, 0x0100, c << 8 | 0, 14)
                n = struct.unpack_from('<H', rng)[0] if len(rng) >= 2 else 0
                subs = [struct.unpack_from('<III', rng, 2 + 12 * i) for i in range(n)] if len(rng) >= 2 + 12 * n else []
                check(f'clock {c}: 44.1 kHz, one range', struct.unpack('<I', cur)[0] == 44100 and subs ==
                      [(44100, 44100, 0)], f'CUR {cur.hex()} RANGE {rng.hex()}')
            except (usbhost.Stall, usbhost.Timeout) as e:
                check(f'clock {c}: requests answered', False, str(e))

    def ep_iv(ep):                               # service interval in (micro)frames
        if not hs:
            return 1
        return 1 << (ep['interval'] - 1)
    fbytes_in = vi['chans'] * vi['sub']
    fbytes_out = vo['chans'] * vo['sub']
    per = 8000 if hs else 1000
    fs = blocks_per_ms(vp) * 128 * 1000   # the codec's rate (K66: 44117.647 Hz, I2S0_MDR)
    nominal = fs / per

    def fb_stream():
        fe = vo['fb']
        if au.get('version') == 1:
            iv = 1 << (fe['refresh'] or 0)
        else:
            iv = ep_iv(fe)
        return IsoFeedback(host, fe['addr'], iv, '16.16' if hs else '10.14')

    # ---- to the computer while a pattern plays
    flows.load_samples(s, [0])
    s.pad(0, 0, hold_ms=40, after_ms=100)          # a trig on track 1, step 1
    host.set_interface(run_ms, ki[0], ki[1])
    cap = IsoIn(host, vi['ep']['addr'], ep_iv(vi['ep']), fbytes_in)
    host.streams.append(cap)
    midi_in = []
    midi = host.cfg_model.get('midi') or []
    mep = next((e for m in midi for e in m['eps'] if e['addr'] & 0x80 and e['type'] == 2), None)
    if mep:
        host.polls.append((mep['addr'], 1, lambda r: midi_in.append((host.ms(), r))))
    b0, f0 = len(stems), len(tap.frames)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=int(3000 * scale))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    host.streams.remove(cap)
    pk = cap.packets
    i1 = next((i for i, p in enumerate(pk) if p[1]), len(pk))     # the first packet with data
    sizes = Counter(p / fbytes_in if p else p for _, p in pk)
    info(f'to the computer: packets (frames: count) {sorted(sizes.items(), key=lambda x: (x[0] is None, x[0] or 0))}')
    if i1 < len(pk) and pk[i1][1] % fbytes_in:
        info(f'the first packet is {pk[i1][1]} B, {pk[i1][1] / fbytes_in:.2f} frames (the endpoint\'s first buffer)')
    late = [p for p in pk[i1 + int(10 * per / 1000):] if not p[1]]     # the first 10 ms: the Play's ring fills
    lo, hi = int(nominal), int(nominal) + 1
    # The Play+ sends stock's own stream to the computer, and stock sizes a packet 4 / 5 / 6 frames by its balance:
    # the unmodified stock image sends 4-frame packets here too (11 of them, 2026-12-02), and how many depends on the
    # timing phase (0 or 20 across FreePlay builds). So on the Play+ a 4 is stock's; empty and other sizes still fail.
    sizes_ok = (lo - 1, lo, hi) if board == 'playplus' else (lo, hi)
    bad = Counter(p / fbytes_in for _, p in pk[i1 + 1:] if p and p / fbytes_in not in sizes_ok)
    if board == 'playplus':
        info(f'to the computer: {sum(1 for _, p in pk[i1 + 1:] if p == fbytes_in * (lo - 1))} packets of {lo - 1} '
             f'frames (stock\'s sizing)')
    check('to the computer: after the first packet whole frames, nominal +-1 frame (UAC; the Play+ also stock\'s 4), '
          'none empty after 10 ms', not late and not bad, f'{len(late)} empty, other sizes {dict(bad)}')
    tail = pk[len(pk) // 10:]
    nfr = sum(p for _, p in tail if p) / fbytes_in
    rate = nfr / ((tail[-1][0] - tail[0][0] + 1) / per)
    info(f'to the computer: {rate:.1f} Hz (all but the first tenth)')
    check(f'to the computer: the codec\'s {fs:.1f} Hz on average (+-0.05 %)', abs(rate - fs) < fs * 5e-4,
          f'{rate:.1f} Hz')
    # content
    U = [f for c in cap.chunks for f in decode(c, vi['chans'], vi['sub'])]
    if B['stems']:
        R = [tuple(blk[i * B['ch']:(i + 1) * B['ch']]) for blk in stems[b0:] for i in range(128)]
        conv = infer(U, R, vi['sub'])
        res = align(conv, R)
    else:
        R = tap.frames[f0:]
        conv = infer(U, R, vi['sub'])
        res = align(conv, R)
    info(f'content: {res}')
    check('to the computer: sample-exact against the render, constant latency (no frame lost / repeated / changed)',
          res['ok'] and res['matched'] > 0.9 * len(U) and res['nonzero'], str(res))
    if order:  # (hardware 2026-12-19: queued after the render, a long render paced the stream late; the computer played stale frames)
        segs = ''.join(order).split('c')[1:]
        segs = segs[next((i for i, g in enumerate(segs) if 'r' in g), len(segs)):]  # from the engine's first render
        bad = Counter(g for g in segs if g != 'pr')
        check('Play+: each block queued for the computer at the callback\'s start, before the render (once)',
              segs and not bad, f'{len(segs)} callbacks, others {dict(bad)}')
    dump = dict(pk=pk, data=bytes(cap.data), chunks=cap.chunks, stems=stems[b0:], codec=tap.frames[f0:], blocks=tap.blocks,
                fbin=fbytes_in, chans=vi['chans'], sub=vi['sub'], midi=midi_in, ustats=dict(u.stats),
                events=host.events)
    # MIDI
    if mep:
        pk4 = [p[i:i + 4] for _, p in midi_in for i in range(0, len(p), 4)]
        size = {0x8: 3, 0x9: 3, 0xA: 3, 0xB: 3, 0xE: 3, 0xC: 2, 0xD: 2}
        bad = [x.hex() for x in pk4 if len(x) != 4 or x[0] >> 4 != 0 or (x[0] & 0xF) in size and (
            x[1] >> 4 != x[0] & 0xF or any(b & 0x80 for b in x[2:1 + size[x[0] & 0xF]]) or
            any(x[1 + size[x[0] & 0xF]:]))]
        c = Counter(x[1] for x in pk4 if len(x) == 4)
        info(f'USB MIDI to the computer: {len(pk4)} event packets, ' + ', '.join(f'{k:02x} x{v}' for k, v in sorted(c.items())))
        check('USB MIDI: every event packet well formed (cable 0, CIN = status, data bytes 0..127, unused bytes 0)',
              pk4 and not bad, f'{len(bad)} bad: {bad[:6]}')
        aon = sorted({x[1] & 0xF for x in pk4 if len(x) == 4 and x[1] >> 4 == 0xB and x[2] == 123})
        check('USB MIDI: All Notes Off on the 16 channels at Stop', aon == list(range(16)), str(aon))

    # ---- from the computer, the Play stopped
    host.set_interface(run_ms, ki[0], 0)
    fb = fb_stream()
    src = pattern(vo['chans'], vo['sub'])
    out = IsoOut(host, vo['ep']['addr'], ep_iv(vo['ep']), nominal, src, fb, vo['ep']['mps'] * vo['ep']['mult'],
                 fbytes_out)
    host.streams += [fb]
    host.set_interface(run_ms, ko[0], ko[1])
    f1 = len(tap.frames)
    host.streams.append(out)
    run_ms(int(6000 * scale))
    seq = continuity(tap.frames[f1:])
    info(f'from the computer: sent {out.sent}, taken {out.taken}, dropped packets {len(out.dropped)}, sizes '
         f'{dict(out.sizes)}; codec {seq}')
    dump.update(codec2=tap.frames[f1:], fbh=fb.history)
    import pickle
    pickle.dump(dump, open(os.path.join(work, 'usbhw_dump.pkl'), 'wb'))
    check('from the computer: every packet taken (endpoint primed in time)', not out.dropped,
          f'{len(out.dropped)} dropped, first {out.dropped[:3]}')
    check('from the computer: the pattern continuous at the codec (no frame lost / repeated)',
          seq['frames'] > 0.8 * out.taken and seq['jumps'] == 0, str(seq))
    settle(fb, nominal, per, check, 'feedback converges on the nominal rate (+-0.05 %)', info)

    # ---- the codec clock off the USB clock, both directions
    if not a.short:
        host.set_interface(run_ms, ki[0], ki[1])
        for ppm in (1000, -1000):
            vp.audio_ppm = ppm
            lost0, blocks0 = getattr(vp, 'audio_lost', 0), getattr(vp, 'audio_blocks', 0)
            trace = []
            if board == 'playplus' and os.environ.get('VPLAY_IRQ_LATE'):   # stock's USB audio bookkeeping, per block
                def lvl_tap(vp, t=trace):
                    m = vp.mu.mem_read
                    t.append((getattr(vp, 'audio_blocks', 0), host.fcount, vp.r32(0x20016084), vp.r32(0x200005ac),
                              vp.r32(0x200160a4), vp.r32(0x20016094), vp.r32(0x200160b0), vp.r32(0x200160a8),
                              m(0x20016248, 1)[0], m(0x2000b47d, 1)[0], m(0x2000b47c, 1)[0]))
                vp.audio_taps.append(lvl_tap)
            cap = IsoIn(host, vi['ep']['addr'], ep_iv(vi['ep']), fbytes_in)
            host.streams.append(cap)
            f2 = len(tap.frames)
            d0 = len(out.dropped)
            run_ms(8000)
            host.streams.remove(cap)
            if trace:
                vp.audio_taps.remove(lvl_tap)
                lv = [t[2] for t in trace]
                resets = [i for i in range(1, len(trace)) if trace[i][2] + 0x80 < trace[i - 1][2]]
                info(f'IN level min {min(lv)} max {max(lv)} over {len(trace)} blocks; resets at {resets[:6]}; '
                     f'(block, uframe, level, acc, a4, 94, b0, outlvl, en, outf, out7c) every 250: '
                     f'{trace[::250]}')
                for i in resets[:2]:
                    info(f'  around reset {i}: {trace[max(0, i - 6):i + 4]}')
            want = fs * (1 + ppm * 1e-6)
            half = cap.packets[len(cap.packets) // 2:]
            nfr = sum(p for _, p in half if p) // fbytes_in
            rate = nfr / ((half[-1][0] - half[0][0] + 1) / per)
            seq = continuity(tap.frames[f2:])
            sizes = Counter(p for _, p in half)
            odd = [(uf, p) for uf, p in half if p not in (fbytes_in * 5, fbytes_in * 6)]
            # +-300 ppm: the IN side's balance (sent - pushed) drifts by up to a block across the 4 s window, so the
            # count over it is a block uncertain (stock itself read +102 ppm here); a third of the step still tells
            check(f'codec clock {ppm:+d} ppm: rate to the computer follows ({want:.1f} Hz +-300 ppm)',
                  abs(rate - want) < want * 3e-4, f'{rate:.1f} Hz; sizes {dict(sizes)}; odd {odd[:12]}')
            runs, k, allp = [], 0, cap.packets
            while k < len(allp):   # runs of consecutive odd packets over the whole capture: (first uframe, count, sizes)
                if allp[k][1] in (fbytes_in * 5, fbytes_in * 6):
                    k += 1
                    continue
                j = k
                while j < len(allp) and allp[j][1] not in (fbytes_in * 5, fbytes_in * 6):
                    j += 1
                runs.append((allp[k][0], j - k, sorted(set(p for _, p in allp[k:j]))))
                k = j
            info(f'audio blocks {getattr(vp, "audio_blocks", 0) - blocks0} (late {getattr(vp, "audio_lost", 0) - lost0}); '
                 f'capture {allp[0][0]}..{allp[-1][0]}, sizes {dict(Counter(p for _, p in allp))}; odd runs {runs[:20]}; '
                 f'empty sent at {getattr(host, "zero_at", {}) and host.zero_at.most_common(6)}; '
                 f'primes {getattr(host.ctl, "prime_at", {}) and host.ctl.prime_at.most_common(10)}')
            settle(fb, nominal * (1 + ppm * 1e-6), per, check,
                   f'codec clock {ppm:+d} ppm: feedback follows (+-0.05 %)', info)
            check(f'codec clock {ppm:+d} ppm: the computer\'s pattern continuous, nothing dropped',
                  seq['jumps'] == 0 and len(out.dropped) == d0, f'{seq}, dropped {len(out.dropped) - d0}')
        vp.audio_ppm = 0

    # ---- unplug, plug back
    for st in host.streams:
        st.active = False
    host.streams.clear()
    n0 = host.enumerations
    host.jobs.clear()
    host.address = 0
    host.state, host.since = 'debounce', host.ms()
    host.note('cable unplugged and plugged back')
    ok = host.wait_configured(run_ms, 3000, count=n0 + 1)
    check('plugged back: enumerates again', ok, f'state {host.state}')
    if ok:
        host.set_interface(run_ms, ki[0], ki[1])
        cap = IsoIn(host, vi['ep']['addr'], ep_iv(vi['ep']), fbytes_in)
        fb = fb_stream()
        out = IsoOut(host, vo['ep']['addr'], ep_iv(vo['ep']), nominal, src, fb,
                     vo['ep']['mps'] * vo['ep']['mult'], fbytes_out)
        host.set_interface(run_ms, ko[0], ko[1])
        f3 = len(tap.frames)
        host.streams += [cap, fb, out]
        run_ms(int(1500 * scale))
        seq = continuity(tap.frames[f3:])
        n = sum(p for _, p in cap.packets if p) // fbytes_in
        check('plugged back: both streams run again', n > 0.9 * 44.1 * 1500 * scale * 0.9 and seq['jumps'] == 0 and
              not out.dropped, f'{n} frames to the computer, codec {seq}, dropped {len(out.dropped)}')
    return finish(results, u, host, t_start)


def decode(data, chans, sub):
    n = len(data) // (chans * sub)
    if sub == 4:
        v = struct.unpack(f'<{n * chans}i', data[:n * chans * 4])
    elif sub == 2:
        v = struct.unpack(f'<{n * chans}h', data[:n * chans * 2])
    else:
        v = [int.from_bytes(data[i:i + 3], 'little', signed=True) for i in range(0, n * chans * 3, 3)]
    return [tuple(v[i * chans:(i + 1) * chans]) for i in range(n)]


def infer(U, R, sub):
    """bring the USB frames to the reference's s16 scale (32-bit slots: the s16 in the top half, or as is)"""
    if sub == 2:
        return U
    top = sum(1 for f in U[:4000] for x in f if x and x & 0xFFFF == 0)
    nz = sum(1 for f in U[:4000] for x in f if x)
    sh = 16 if nz and top == nz else 8 if sub == 3 else 0
    return [tuple(x >> sh for x in f) for f in U]


def align(U, R):
    """find U in R (U starts somewhere in R: the latency), then walk both; on a mismatch resync to classify"""
    res = dict(ok=False, matched=0, nonzero=0, lost=0, repeated=0, changed=0, latency=None)
    first = next((i for i, f in enumerate(U) if any(f)), None)
    if first is None:
        return dict(res, why='the computer got silence')
    w = U[first:first + 16]
    pos = next((j for j in range(len(R) - 16) if R[j:j + 16] == w), None)
    if pos is None:
        return dict(res, why=f'the first sound (USB frame {first}) is nowhere in the render')
    res['latency'] = pos - first        # render frame index - USB frame index (negative: the render came first)
    i, j = first, pos
    while i < len(U) and j < len(R):
        if U[i] == R[j]:
            res['matched'] += 1
            res['nonzero'] += any(U[i])
            i += 1
            j += 1
            continue
        k = next((d for d in range(1, 300) if j + d + 8 <= len(R) and U[i:i + 8] == R[j + d:j + d + 8]), None)
        if k:
            res['lost'] += k
            j += k
            continue
        k = next((d for d in range(1, 300) if i + d + 8 <= len(U) and U[i + d:i + d + 8] == R[j:j + 8]), None)
        if k:
            res['repeated'] += k
            i += k
            continue
        res['changed'] += 1
        i += 1
        j += 1
    res['ok'] = not (res['lost'] or res['repeated'] or res['changed'])
    return res


def pattern(chans, sub):
    """frame i: channel c = 100 + 3 i (mod 30000), negated on odd channels: the codec says which frame it played"""
    fmt = {2: 'h', 4: 'i'}[sub]

    def f(i):
        v = (i * 3) % 30000 + 100
        if sub == 4:
            v <<= 16
        return struct.pack('<' + fmt * chans, *[v if c % 2 == 0 else -v for c in range(chans)])
    return f


def continuity(frames):
    """the computer's pattern at the codec: a frame is the pattern when L = 100 + 3 k and R = -L; counted from the first
    run of 1000 clean frames (before it the Play's own sound may still ring out)"""
    idx = [((l - 100) // 3) if l >= 100 and (l - 100) % 3 == 0 and r == -l else None for l, r in frames]
    start = next((i for i in range(len(idx) - 1000) if idx[i] is not None and
                  all(idx[i + j] is not None and (idx[i + j] - idx[i]) % 10000 == j for j in (1, 10, 100, 999))), None)
    if start is None:
        return dict(frames=0, jumps=0, why='the pattern never reaches the codec cleanly')
    idx = idx[start:]
    steps = Counter((b - a) % 10000 if a is not None and b is not None else 'x' for a, b in zip(idx, idx[1:]))
    jumps = sum(v for k, v in steps.items() if k != 1)
    where = [i for i, (a, b) in enumerate(zip(idx, idx[1:])) if a is None or b is None or (b - a) % 10000 != 1][:5]
    return dict(frames=len(idx), from_frame=start, jumps=jumps, steps=dict(steps.most_common(4)), first_jumps=where)


def settle(fb, want, per, check, name, info):
    h = fb.history
    tail = [v for *_, v in h[len(h) * 2 // 3:]]
    if not tail:
        return check(name, False, 'no feedback read')
    mean = sum(tail) / len(tail)
    info(f'feedback: last third mean {mean:.5f} frames/{"microframe" if per == 8000 else "frame"} '
         f'({mean * per:.1f} Hz), want {want:.5f}, range {min(tail):.5f}..{max(tail):.5f}, empty reads {fb.empty}')
    check(name, abs(mean - want) < want * 5e-4, f'{mean * per:.1f} Hz vs {want * per:.1f}')


def finish(results, u, host, t0=None):
    if u.anomalies:
        print('     controller anomalies: ' + ', '.join(f'{k} x{v}' for k, v in u.anomalies.items()))
    for r in getattr(u, 'races', [])[:6]:
        print(f'     buffer changed after the prime: EP {r[0]} IN, dTD {r[1]} +{r[2]}: primed {r[3][:48]} sent {r[4][:48]}')
    p = sum(results)
    print(f'{p}/{len(results)} passed' + (f' ({time.time() - t0:.0f} s)' if t0 else ''))
    return 0 if p == len(results) and not u.anomalies else 1


if __name__ == '__main__':
    sys.exit(main())
