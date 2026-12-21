#!/usr/bin/env python3
"""Audio-engine profiler for the virtual Play+ (engine scouting, 2026-11-22). Counts instructions per function
inside the audio render callback only (ITCM 0x13a18, entry to return), first with plain playback, then with one
effect or engine turned up at a time; prints each case's functions that cost more than in the base run, with the
extra instructions per audio block (128 frames). Stock or CFW image; Play+ addresses.

usage: dsp_profile.py [image.ppf]   (default: the stock PlayPlus_v1.3.0.ppf; fresh VPLAY_DIR recommended)"""
import bisect
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [os.path.join(TOP, 'cfw', 'vdev'), os.path.join(TOP, 'cfw', 'tests')]
import unicorn  # noqa: E402

AUDIO_CB = 0x13a18
BLOCK_HZ = 44100 / 128


def fnmap():
    rows = [ln.split('\t') for ln in open(os.path.join(TOP, 'rebuild', 'export', 'functions.tsv')).read().splitlines()[1:]]
    f = sorted((int(r[0], 16), int(r[4]), r[5]) for r in rows)
    return f, [a for a, _, _ in f]


def main():
    ppf = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TOP, 'PlayPlus_v1.3.0.ppf')
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-dsp'), 'dsp')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    from vdev_sliceview import BOOT_MS, WAVES, make_wavs
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    snap = os.path.join(work, os.path.basename(ppf) + '.wav.boot.snap')
    if not os.path.exists(snap):
        import stage
        print('booting with WAVs (one-off) ...', flush=True)
        files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
        stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    from vdev_slice import Device
    import flows
    import hle
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    s.run_ms(200)
    flows.load_samples(s, [0])
    for c in range(0, 16, 2):
        s.pad(0, c, hold_ms=40, after_ms=60)

    F, keys = fnmap()
    st = dict(on=False, n=0, hits={}, calls={})
    starts = set(keys)
    call_fn = vp.call_fn

    def counted(addr, *a, **k):  # the audio clock (hle.enable_audio) calls the callback from the host
        if (addr & ~1) != AUDIO_CB:
            return call_fn(addr, *a, **k)
        st['on'] = True
        st['n'] += 1
        try:
            return call_fn(addr, *a, **k)
        finally:
            st['on'] = False
    vp.call_fn = counted

    def block(mu, a, sz, u):
        if st['on']:
            st['hits'][a] = st['hits'].get(a, 0) + sz // 2  # ~instructions (Thumb, mostly 16-bit)
            if a in starts:
                st['calls'][a] = st['calls'].get(a, 0) + 1
    vp.mu.hook_add(unicorn.UC_HOOK_BLOCK, block)
    hle.enable_audio(vp)  # after the wrap: its tick calls vp.call_fn
    s.tap(8, hold_ms=40, after_ms=300)  # Play

    def measure(ms=600):
        st['hits'], st['n'], st['calls'] = {}, 0, {}
        s.run_ms(ms)
        out = {}
        for a, n in st['hits'].items():
            i = bisect.bisect_right(keys, a) - 1
            if i >= 0 and a < F[i][0] + max(F[i][1], 2):
                out[F[i][0]] = out.get(F[i][0], 0) + n
            else:
                out[a & ~0xff] = out.get(a & ~0xff, 0) + n  # outside Ghidra's functions: per 256-byte page
        blocks = max(st['n'], 1)
        return {a: n / blocks for a, n in out.items()}, blocks

    base, nb = measure()
    tot = sum(base.values())
    print(f'base: {nb} blocks, {tot:.0f} insns/block ({tot * BLOCK_HZ / 1e6:.1f} M insns/s)')
    calls = {a: c / nb for a, c in st['calls'].items()}
    sizes = {a: sz for a, sz, _ in F}
    print('   function     insns/blk  calls/blk  bytes   (calls: 1 = master bus, ~voices = per voice)')
    for a, n in sorted(base.items(), key=lambda x: -x[1])[:30]:
        print(f'   {a:#010x} {n:9.0f} {calls.get(a, 0):9.1f} {sizes.get(a, 0):7d}')
    if os.environ.get('BASE_ONLY'):
        return

    name = {a: (sz, nm) for a, sz, nm in F}

    def case(title, setup, undo):
        setup()
        prof, nb = measure()
        undo()
        extra = sorted(((a, n - base.get(a, 0)) for a, n in prof.items() if n - base.get(a, 0) > 50), key=lambda x: -x[1])
        print(f'\n{title}: {sum(prof.values()) - tot:+.0f} insns/block')
        for a, n in extra[:10]:
            sz = name.get(a, (0, ''))[0]
            print(f'   {a:#010x} {n:+8.0f}  {sz:5d} B')

    def knob(k, dlt, key=None):
        def f():
            s.touch(k, after_ms=200)
            if key is not None:
                s.tap(key, after_ms=150)
            s.knob(k, dlt, after_ms=300)
        return f
    case('reverb send +60', knob(3, 60, 0), knob(3, -60, 0))
    case('delay send +60', knob(3, 60, 3), knob(3, -60, 3))
    case('overdrive +60', knob(8, 60, 0), knob(8, -60, 0))
    case('bit depth -8', knob(8, -8, 3), knob(8, 8, 3))
    case('filter LP 50', knob(11, -50, 0), knob(11, 50, 0))
    case('filter HP 50 + Q 60', lambda: (knob(11, 50, 0)(), knob(11, 60, 3)()), lambda: (knob(11, -60, 3)(), knob(11, -50, 0)()))


if __name__ == '__main__':
    main()
