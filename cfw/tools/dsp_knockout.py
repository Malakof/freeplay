#!/usr/bin/env python3
"""Which stock function is which audio engine (engine scouting, 2026-11-22): for each setting (one effect turned up
on a playing beat) a snapshot; then for each candidate function, the same snapshot with the function made to return
at once (`bx lr`), 400 ms of output captured from the audio buffer and compared with the untouched run. Prints the
output change per candidate and setting (RMS of the difference / RMS of the untouched output, %). A function that
changes only the reverb column is the reverb, etc. Play+ 1.3.0 addresses (candidates from dsp_profile.py).

Caveats (RE_NOTES "Audio engines"): knock out a node's update, not its DSP core (a core that returns at once
leaves freshly allocated blocks unwritten = garbage); `bx lr` on a float function returns its input in s0; check
that the setting really reaches a sounding voice (the reverb input was the zero block in ko_reverb).
usage: dsp_knockout.py [image.ppf]   (uses dsp_profile.py's boot snapshot under $VPLAY_DIR/dsp)"""
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [os.path.join(TOP, 'cfw', 'vdev'), os.path.join(TOP, 'cfw', 'tests')]

AUDIO_CB, AUDIO_OUT, OUT_BYTES = 0x13a18, 0x2000281c, 2 * 128 * 2 * 2
CANDS = [int(a, 16) for a in os.environ['CANDS'].split(',')] if os.environ.get('CANDS', 'auto') != 'auto' else [
    0x601114cc, 0x60112634, 0x60111a88, 0x600ebfa0, 0x60110a38, 0x6011074c, 0x60112b34, 0x60112424, 0x60112394,
    0x60112234, 0x6010c624, 0xe828, 0x11f34, 0x600db6f0, 0x10008]


def fn_start(mu, a):
    """walk back from a hot block to its function's push {..., lr}"""
    for x in range(a & ~1, max((a & ~1) - 0x1000, 0), -2):
        try:
            h = int.from_bytes(mu.mem_read(x, 2), 'little')
        except Exception:  # noqa: BLE001  (walked off a mapped region)
            return None
        if (h & 0xff00) == 0xb500 or (h == 0xe92d and mu.mem_read(x + 3, 1)[0] & 0x40):
            return x
    return None


def hot_functions(snap, ppf, ms=300, top=60):
    import unicorn
    import hle
    from session import Session
    s = Session(snap, ppf=ppf)
    vp = s.vp
    st = dict(on=False, hits={})
    call_fn = vp.call_fn

    def cf(addr, *a, **k):
        if (addr & ~1) != AUDIO_CB:
            return call_fn(addr, *a, **k)
        st['on'] = True
        try:
            return call_fn(addr, *a, **k)
        finally:
            st['on'] = False
    vp.call_fn = cf

    def bh(mu, a, sz, u):
        if st['on']:
            st['hits'][a] = st['hits'].get(a, 0) + sz
    vp.mu.hook_add(unicorn.UC_HOOK_BLOCK, bh)
    hle.enable_audio(vp)
    s.run_ms(ms)
    cost = {}
    for a, n in st['hits'].items():
        f = fn_start(vp.mu, a)
        if f is not None:
            cost[f] = cost.get(f, 0) + n
    return [a for a, _ in sorted(cost.items(), key=lambda x: -x[1])[:top] if a != AUDIO_CB]


def main():
    ppf = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TOP, 'PlayPlus_v1.3.0.ppf')
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-dsp'), 'dsp')
    os.environ['VPLAY_DIR'] = work
    snap = os.path.join(work, os.path.basename(ppf) + '.wav.boot.snap')
    from session import Session
    from vdev_slice import Device
    import flows
    import hle

    sys.path.insert(0, HERE)
    from progress import Job
    job = Job('engine knock-out', 1 + 7 * 2 + len(CANDS) * 7)
    job.step('playing beat')
    # one playing beat, then a snapshot per setting
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    s.run_ms(200)
    flows.load_samples(s, [0])
    for c in range(0, 16, 2):
        s.pad(0, c, hold_ms=40, after_ms=60)
    hle.enable_audio(vp)
    s.tap(8, hold_ms=40, after_ms=300)
    play = os.path.join(work, 'ko_play.snap')
    s.save(play)

    def knob(k, dlt, key):
        s.touch(k, after_ms=200)
        s.tap(key, after_ms=150)
        s.knob(k, dlt, after_ms=300)
    settings = [('dry', []), ('reverb', [(3, 70, 0)]), ('delay', [(3, 70, 3)]), ('drive', [(8, 80, 0)]),
                ('bits', [(8, -12, 3)]), ('filter', [(11, -60, 0), (11, 60, 3)]), ('limit', [(0, 60, 0)])]
    snaps = {}
    for name, moves in settings:
        job.step(f'setting {name}')
        s = Session(play, ppf=ppf)
        vp = s.vp
        hle.enable_audio(vp)
        for k, dlt, key in moves:
            knob(k, dlt, key)
        s.run_ms(300)
        snaps[name] = os.path.join(work, f'ko_{name}.snap')
        s.save(snaps[name])

    def capture(name, patch=None, ms=400):
        job.step(f'{name}' + (f' without {patch:#x}' if patch is not None else ' reference'))
        s = Session(snaps[name], ppf=ppf)
        vp = s.vp
        if patch is not None:
            vp.mu.mem_write(patch & ~1, b'\x70\x47')  # bx lr
            vp.mu.ctl_remove_cache(patch & ~1, (patch & ~1) + 4)  # code already translated would ignore it
        out = bytearray()
        call_fn = vp.call_fn

        def cf(addr, *a, **k):
            r = call_fn(addr, *a, **k)
            if (addr & ~1) == AUDIO_CB:
                out.extend(vp.mu.mem_read(AUDIO_OUT, OUT_BYTES))
            return r
        vp.call_fn = cf
        hle.enable_audio(vp)
        try:
            s.run_ms(ms)
        except Exception as e:  # noqa: BLE001
            return None, str(e)[:30]
        return struct.unpack(f'<{len(out) // 2}h', bytes(out)), ''

    if os.environ.get('CANDS') == 'auto':  # every hot function of the render, from a profile of the reverb setting
        CANDS[:] = hot_functions(snaps['reverb'], ppf)
        job.total = 1 + 7 * 2 + len(CANDS) * 7
        print(f'{len(CANDS)} hot functions', flush=True)
    ref = {n: capture(n)[0] for n, _ in settings}
    rms = {n: math.sqrt(sum(x * x for x in v) / max(len(v), 1)) or 1 for n, v in ref.items()}
    print('candidate    ' + ' '.join(f'{n:>8}' for n, _ in settings) + '   (output change %, - = crash)')
    for a in CANDS:
        row = []
        for n, _ in settings:
            v, err = capture(n, a)
            if v is None:
                row.append('       -')
                continue
            m = min(len(v), len(ref[n]))
            dif = math.sqrt(sum((v[i] - ref[n][i]) ** 2 for i in range(m)) / max(m, 1))
            row.append(f'{100 * dif / rms[n]:8.0f}')
        print(f'{a:#010x}   ' + ' '.join(row), flush=True)
    job.done()


if __name__ == '__main__':
    main()
