#!/usr/bin/env python3
"""Extras missing on the virtual Play+ / Play RT / K66, against the stock image (DEBUG_INVENTORY section 5): the updater
wrote the image but not the appended records (VPLAY_DROP_APPENDED=1), so FreePlay's hooks fall back to stock (Play+ /
RT: cfw_ext_ok; K66: guard.c's stubs, which run the stock instructions they replaced: cfw_s_*). With the computer
plugged in from power-on (the settings file asking for FreePlay's USB Audio on the Play):
  * enumeration: the same device and configuration descriptors, strings and number of enumerations as stock's
    (K66: the setup dispatch through cfw_s_cfw_usbk_setup_hook)
  * Play, 2 s, Stop: the same USB MIDI event packets in the same order, clocks +-2 (K66: endpoint traffic through
    cfw_s_cfw_usbk_ep_hook)
  * the sound in this state: vdev_stockaudio's cases (run_all's suite noextaudio; K66: cfw_s_cfw_audio_post_k66,
    cfw_s_cfw_fx_send)
Stock's record is kept (VPLAY_DIR/noext, by the stock image's SHA-256).

usage: vdev_noext.py <patched.ppf> [--stock <stock.ppf>]   (exit status 0 = all pass)
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [os.path.join(HERE, '..', 'vdev'), HERE]
from vdev_usbhw import BOARDS, BTN_PLAY, CFG, BootSession  # noqa: E402  (sets VPLAY_USB)

PROF = os.environ.get('VPLAY_PROFILE', 'playplus-1.3.0')
TARGET = 'playplus-1.3.0' if PROF.startswith('playplus') else 'play-1.6.0'


def record(ppf):
    """boot with the computer plugged in, then Play 2 s and Stop: what the computer saw"""
    import boot
    import usbhost
    from vdev_sliceview import BOOT_MS
    board = 'k66' if 'k66' in PROF else 'rt' if 'play-1.6.0' in PROF else 'playplus'
    import hle
    vp = boot.make(ppf, sd_files={'/Projects/cfwSettings': CFG} if BOARDS[board]['cfg'] else {})
    if board == 'rt':
        # Stock's USB class list has two empty slots (info NULL), and NXP's USB_DeviceClassInit (0x6003d346) reads
        # info->type through them: the byte at 0x4. The vdev's ITCM there is 0, the class table's end marker, so stock
        # would call its NULL init; stock boots with USB on hardware, so that byte is no class type there.
        vp.mu.mem_write(4, b'\xff')
    hle.enable_audio(vp)                             # (the sequencer runs on the audio clock)
    s, u = BootSession(vp), vp.usb
    if hasattr(u, 'vbus'):
        u.vbus = True
    host = usbhost.UsbHost(vp, u)

    def run_ms(n):
        t = getattr(vp, 'ms', 0) + n
        vp.run(10 ** 12, on_chunk=lambda v: setattr(v, 'stopped', '_ok') if v.ms >= t else None)
        if vp.stopped == '_ok':
            vp.stopped = None
        if vp.stopped:
            raise RuntimeError(vp.stopped)
    s.run_ms = run_ms
    run_ms(BOOT_MS)
    r = dict(state=host.state, enumerations=host.enumerations, problems=sorted(map(str, host.problems)),
             dev=(host.dev or b'').hex(), config=(host.config or b'').hex(),
             strings={str(k): v for k, v in host.strings.items()}, midi=[])
    midi = (host.cfg_model or {}).get('midi') or []
    mep = next((e for m in midi for e in m['eps'] if e['addr'] & 0x80 and e['type'] == 2), None)
    if mep:
        host.polls.append((mep['addr'], 1, lambda p: r['midi'].extend(p[i:i + 4].hex() for i in range(0, len(p), 4))))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=2000)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--stock')
    ap.add_argument('--record-to')                   # (internal: one image's record, in a process of its own)
    a = ap.parse_args()
    base = os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid())))
    if a.record_to:
        json.dump(record(a.ppf), open(a.record_to, 'w'), default=lambda o: o.hex() if isinstance(o, bytes) else str(o))
        return 0
    stock = a.stock or os.path.join(TOP, json.load(open(os.path.join(TOP, 'cfw', 'targets', TARGET, 'target.json')))['input'])
    sha = hashlib.sha256(open(stock, 'rb').read()).hexdigest()[:12]
    cache = os.path.join(base, 'noext', f'{PROF}.{sha}')
    sdir = os.path.join(cache, 'image')              # (the stock image alone in its folder: no FreePlay module beside it)
    os.makedirs(sdir, exist_ok=True)
    if not os.path.exists(os.path.join(sdir, os.path.basename(stock))):
        shutil.copy(stock, sdir)

    def child(ppf, work, to, drop):
        os.makedirs(work, exist_ok=True)
        env = dict(os.environ, VPLAY_DIR=work)
        env.pop('VPLAY_DROP_APPENDED', None)
        if drop:
            env['VPLAY_DROP_APPENDED'] = '1'
        subprocess.run([sys.executable, os.path.abspath(__file__), ppf, '--record-to', to], env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return json.load(open(to))

    ref = os.path.join(cache, 'record.json')
    want = json.load(open(ref)) if os.path.exists(ref) else child(os.path.join(sdir, os.path.basename(stock)),
                                                                   os.path.join(cache, 'vp'), ref, False)
    got = child(a.ppf, os.path.join(base, 'noext_fp'), os.path.join(base, 'noext_fp.json'), True)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    keys = ('state', 'enumerations', 'problems', 'dev', 'config', 'strings')
    check('stock\'s own record: configured, MIDI events seen', want['state'] == 'configured' and want['midi'],
          f'{want["state"]}, {len(want["midi"])} events')
    check('enumeration: the same descriptors, strings and enumerations as stock\'s',
          all(want[k] == got[k] for k in keys), '; '.join(f'{k}: {got[k]} (stock {want[k]})' for k in keys
                                                          if want[k] != got[k])[:600])
    ns = lambda r: [m for m in r['midi'] if m[2:4] != 'f8']
    nc = lambda r: sum(m[2:4] == 'f8' for m in r['midi'])
    check('Play / Stop: the same USB MIDI events in the same order, clocks +-2',
          ns(want) == ns(got) and abs(nc(want) - nc(got)) <= 2,
          f'clocks {nc(got)} (stock {nc(want)}); others {ns(got)[:12]} (stock {ns(want)[:12]})')
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
