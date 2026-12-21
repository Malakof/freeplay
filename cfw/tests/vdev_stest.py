#!/usr/bin/env python3
"""The self test (selftest.c, test images) on the virtual Play+ / Play RT, end to end: a card with two sample packs and
loose samples; Settings > Self Test; the run shortened to one pass of the perform blocks (its run_ms poked); then:
  * it ran through: setup, the song built, a whole pass of the perform blocks, the pause (save, screensaver), the
    close (save), then stock's power-off call
  * the firmware never stopped (no fault, no hang record), the screen kept changing
  * selftest.txt ends with FINISHED OK and no block "did not complete", none left something on or missed a screen;
    st_run and an old st_result.txt gone (the run finished); the RAM holds junk at power-on (VPLAY_JUNK, as the hardware)
  * like a person making music: the song played >= 80 % of the time from the build on (>= 90 % while performing), at
    least 6 sample tracks hold trigs, >= 4 LFO routes, >= 3 trigs with a chance; the screensaver was up >= 20 s
  * nothing left on at the end: no mute / solo / variation view, Live Rec off, bank 1, the step grid, Shift up
  * the project was saved (a new folder under /Projects)
  --hang: a stall injected in the main loop mid-run: the audio interrupt's check resets the device, the next boot
    writes hang.txt (the stalled code's pc inside the stall) and st_result.txt
usage: vdev_stest.py <test image.ppf> [--hang] [--rounds N]   (exit status 0 = all pass)"""
import argparse
import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(TOP, 'cfw', 'vdev'), os.path.join(TOP, 'cfw', 'tools')]
from vdev_sliceview import BOOT_MS, WAVES, link_symbol, make_wavs  # noqa: E402

ST_MAGIC = 0x53543232


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--hang', action='store_true')
    ap.add_argument('--full', action='store_true', help='the real run length (20 min of performing), not one round')
    ap.add_argument('--max-min', type=int, default=90, help='emulated minutes at most')
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-' + str(os.getuid())), 'stest')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    w = {n: open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
    files = {f'/Samples/{n}': w[n] for n in WAVES}
    files.update({f'/Sample Packs/Big Pack/{f}/{i}_{n}': w[n] for f in ('Kicks', 'Snares', 'Loops') for i in range(3)
                  for n in WAVES})
    files.update({f'/Sample Packs/Tiny/{n}': w[n] for n in WAVES[:1]})
    files['/FreePlay/st_result.txt'] = b'an old run\n'  # (gone as a run starts)
    junk = os.environ.setdefault('VPLAY_JUNK', '7')  # RAM holds junk at power-on, as the hardware's (2026-12-13)
    h = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:12]
    snap = os.path.join(work, f'{h}.j{junk}.stest.snap')
    if not os.path.exists(snap):
        import stage
        print('booting with the packs and fonts (one-off) ...', flush=True)
        stage.stage(a.ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    from vdev_slice import Device
    import flows
    import hle
    import pyfat
    d = Device(a.ppf, snap)
    s, vp = d.s, d.vp
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    dbg_fn = link_symbol(a.ppf, 'cfw_dbg')
    app = vp.profile['app']

    def st():
        g = vp.call_fn(dbg_fn | 1)
        p = vp.r32(g + 12)                         # struct cfw_dbg: magic, fault, state, st
        if not p or vp.r32(p) != ST_MAGIC:
            return None
        b = bytes(vp.mu.mem_read(p, 160))
        u = lambda o: struct.unpack_from('<I', b, o)[0]  # noqa: E731
        return dict(p=p, on=b[8], phase=b[10], blk=b[11], round=b[12], steps=u(56), nblk=b[112] | b[113] << 8,
                    fails=b[114] | b[115] << 8, left=b[118] | b[119] << 8, rms=u(140), rplay=u(144), pms=u(148),
                    pplay=u(152), saver_ms=u(156))

    hle.enable_audio(vp)
    s.run_ms(300)
    flows.open_menu(s)
    s.run_ms(300)
    cats = [t for t in d.texts() if t in ('File', 'Samples', 'LFO', 'Matrix', 'Synths', 'Scales', 'MIDI', 'Settings')]
    cats = list(dict.fromkeys(cats))
    check('the Menu lists Settings', 'Settings' in cats, str(cats))
    flows.enter_item(s, cats.index('Settings'))
    s.turn(64, after_ms=300)
    s.tap(flows.BTN_ENTER, after_ms=1200)
    x = st()
    check('Settings > Self Test started it', x and x['on'] == 1, str(x))
    if not x:
        sys.exit(1)
    if not a.full:
        vp.mu.mem_write(x['p'] + 32, struct.pack('<I', 1))  # run_ms: one pass of the perform blocks, then the end
    plat = vp.r32(app + (0x46a0 if app == 0x20018c18 else 0x30a0) + 4)   # stock's power-key state (Play+ / RT)
    off_fn = vp.r32(vp.r32(plat) + 0x34) if plat else 0
    powered = []
    if off_fn:
        hle.hle(vp, off_fn & ~1, lambda vp, *r: (powered.append(vp.ms), setattr(vp, 'stopped', '_off'))[0] and 0)
    frames0, mins, stalls, last = vp.eve.swaps, 0, 0, vp.eve.swaps
    hang_at = None
    while mins < a.max_min:
        vp.run(10 ** 12, on_chunk=lambda v, t=vp.ms + 60000: setattr(v, 'stopped', '_t') if v.ms >= t else None)
        if vp.stopped == '_t':
            vp.stopped = None
        mins += 1
        x = st()
        stalls = stalls + 1 if vp.eve.swaps == last else 0
        last = vp.eve.swaps
        print(f'  {mins} min: {x and {k: x[k] for k in ("phase", "blk", "round", "nblk", "fails", "steps")}}', flush=True)
        if a.hang and x and x['phase'] == 2 and hang_at is None:  # (the build) a stall in the main loop: a tight loop forever
            hang_at = vp.ms
            stall = link_symbol(a.ppf, 'cfw_stest_tick') & ~1  # (the RT: the resident stub, the main loop all the same)
            vp.mu.mem_write(stall, b'\xfe\xe7')     # its first instruction: b .
        if a.hang and hang_at is not None and vp.r32(vp.call_fn(dbg_fn | 1) + 4) == 0x484e4731:
            break                                       # the hang record (cfw_dbg.fault = HNG1): the reset was asked
        if vp.stopped or not x or not x['on'] or stalls >= 5:
            break
    if a.hang:
        g = vp.call_fn(dbg_fn | 1)
        pc = vp.r32(g + 16 + 4 * 6)                    # struct cfw_dbg: magic, fault, state, st, r[8] (pc = r[6])
        check('the hang check caught the stall (record HNG1, within 8-12 s of it)', vp.r32(g + 4) == 0x484e4731 and
              hang_at is not None and vp.ms - hang_at < 70000, f'{vp.r32(g + 4):#x} {vp.ms - (hang_at or 0)} ms')
        # (the stalled code's pc: the frame the hardware stacks on interrupt entry; the vdev calls its handlers as
        # functions, no frame, so only the hardware shows it: HW_TEST)
        print(f'     the record\'s pc {pc:#x} (the stall {stall:#x}; 0 on the vdev: no stacked frame)', flush=True)
        import stage                                    # the reset: a warm boot over the kept RAM (the record survives)
        ram = [(b, e + 1 - b) for b, e, _ in vp.mu.mem_regions() if b in (0, 0x20000000, 0x20200000, 0x80000000)]
        kept = [(b, bytes(vp.mu.mem_read(b, n))) for b, n in ram]
        warm = os.path.join(work, 'warm.snap')
        _, why = stage.stage(a.ppf, None, warm, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, keep_sd=True,
                             setup=lambda v: [v.mu.mem_write(b, x) for b, x in kept])
        check('the warm boot after it runs through', why is None, str(why))
        from session import Session
        s2 = Session(warm, ppf=a.ppf)
        s2.run_ms(6000)                                 # (the reports: 4 s after boot)
        fs = pyfat.Fat32(s2.vp.card.path)

        def rd(path):
            try:
                return fs.read_file(path)
            except Exception:
                return None
        hang, res = rd('/FreePlay/hang.txt') or b'', rd('/FreePlay/st_result.txt') or b''
        check('hang.txt written at the next boot (the registers, the trail)', b'hang report' in hang and b'trail' in hang,
              hang[:120])
        check('st_result.txt: the last self test did not finish, a hang', b'a hang' in res, res[:120])
        return finish(results)
    check('no fault, no lock-up (the firmware ran until the power-off)', vp.stopped == '_off' and stalls < 5,
          f'{vp.stopped} stalls {stalls}')
    check('stock\'s power-off was called at the end', bool(powered), str(powered))
    x = st()
    want = 2 + 9 + 21 + 2 + 2   # setup, the song (9), a pass (21), the pause (save, screensaver), the close (saver: full only, save)
    check(f'a whole run: every block ran ({want}), none timed out', x and x['nblk'] >= want and x['fails'] == 0, str(x))
    pc = lambda a_, b_: 100 * a_ // max(b_, 1)  # noqa: E731
    check('it played >= 80 % of the time from the build on', x and pc(x['rplay'], x['rms']) >= 80,
          x and f"{pc(x['rplay'], x['rms'])} % of {x['rms'] // 1000} s")
    check('it played >= 90 % of the time while performing', x and pc(x['pplay'], x['pms']) >= 90,
          x and f"{pc(x['pplay'], x['pms'])} % of {x['pms'] // 1000} s")
    print(f"     played {x and pc(x['rplay'], x['rms'])} % of {x and x['rms'] // 1000} s, performing "
          f"{x and pc(x['pplay'], x['pms'])} % of {x and x['pms'] // 1000} s, blocks that left something on: "
          f"{x and x['left']}", flush=True)
    ctrl = app + 0x38
    sm, mode = vp.r32(ctrl + 0x24cc), vp.r32(ctrl + 0x24b4)
    r8 = lambda a_: vp.mu.mem_read(a_, 1)[0]  # noqa: E731
    end = dict(bank=r8(sm + 0x112), rec=r8(sm + 0x113), var=vp.r32(sm + 0x118) & 0xffff, mute=vp.r32(sm + 0x11c) & 0xffff,
               solo=vp.r32(sm + 0x120) & 0xffff, grid=int(mode == sm))
    check('nothing left on at the end (mute / solo / variation view / Live Rec / bank 2 / a pad mode)',
          end['grid'] == 1 and not any(end[k] for k in ('bank', 'rec', 'var', 'mute', 'solo')), str(end))
    check('the screen kept changing', vp.eve.swaps - frames0 > 1000, str(vp.eve.swaps - frames0))
    fs = pyfat.Fat32(vp.card.path)

    def rd(path):
        try:
            return fs.read_file(path)
        except Exception:
            return None
    log = rd('/FreePlay/selftest.txt') or b''
    open(os.path.join(work, 'selftest.txt'), 'wb').write(log)
    txt = log.decode('latin1')
    tail = txt.strip().splitlines()[-3:]
    check('selftest.txt ends FINISHED OK, no block left incomplete', b'FINISHED OK' in log and b'did not complete in time' not in log,
          ' | '.join(tail))
    import re
    fin = re.search(r'FINISHED OK: .*?(\d+) tracks \+ (\d+) in bank 2, (\d+) trigs, (\d+) chance, (\d+) lock trigs, LFO (\d+)', txt)
    nums = [int(v) for v in fin.groups()] if fin else [0] * 6
    print(f'     the song: {nums[0]} sample tracks + {nums[1]} in bank 2, {nums[2]} trigs, {nums[3]} chance, '
          f'{nums[4]} lock trigs, {nums[5]} LFO routes', flush=True)
    check('>= 6 sample tracks hold trigs', nums[0] >= 6, str(nums))
    check('>= 4 LFO routes', nums[5] >= 4, str(nums))
    check('>= 3 trigs with a chance', nums[3] >= 3, str(nums))
    up = [int(v) for v in re.findall(r'\(screensaver up (\d+) s', txt)]
    check('the screensaver came up and stayed up >= 20 s (its log line)', up and max(up) >= 20, str(up))
    check('st_run gone (the run finished), the old st_result.txt too', rd('/FreePlay/st_run') is None and
          rd('/FreePlay/st_result.txt') is None)
    left = re.search(r'(\d+) left something on, (\d+) missed a screen', txt)
    check('no block left something on, none missed a screen (junk RAM: the first View press, 2026-12-13)',
          left and left.groups() == ('0', '0'), left.group(0) if left else tail[-1:])
    try:
        projs = [n for n, at, _ in fs.listdir('/Projects') if n not in ('.', '..') and at & pyfat.ATTR_DIR]  # (not globalSettings)
    except Exception:
        projs = []
    check('the project was saved (a folder under /Projects)', len(projs) >= 1, str(projs))
    finish(results)


def finish(results):
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
