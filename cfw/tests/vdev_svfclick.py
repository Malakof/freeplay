#!/usr/bin/env python3
"""The sample filter without clicks (svf.c; hardware 2026-12-15: low-pass clicky while a pattern played, and while the
cutoff turned): one sample track, the filter set before each audio block on a schedule (freq set / mode set at their
stock entries, the damping, mod_save ftype), the output captured.
  * held LP / HP / resonant LP on short hits: the output is the same filter run without a break on the dry capture
    (from the first note: no dry attack after silence, no tail cut, no state left over for the next note);
  * a cutoff change in a held note glides (about 10 ms, no step), a note-on takes the new cutoff at once;
  * 12 -> 24 dB in a held low-pass note: no dip (the second stage starts at rest);
  * Play+: a stereo hit's tail stays stereo after the sample ends.
usage: vdev_svfclick.py <image.ppf>"""
import os
import struct
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'vdev'), os.path.join(os.path.dirname(HERE), 'tools')]
from vdev_slice import Device  # noqa: E402
from vdev_sliceview import BOOT_MS, link_symbol  # noqa: E402
import vdev_audio as va  # noqa: E402
import boards  # noqa: E402
import flows  # noqa: E402
import hle  # noqa: E402
from unicorn.arm_const import UC_ARM_REG_R0  # noqa: E402

FTYPE = 556  # offsetof(struct mod_save, ftype) (slice.h)
SR, BLK = 44100, 128
results = []


def check(name, ok, info=''):
    results.append(bool(ok))
    print(f'{"PASS" if ok else "FAIL"}: {name}' + (f'  ({info})' if info else ''), flush=True)


def wavs(d):
    """short hits (they end before the next trig), a held pad, a stereo hit, a stereo hit with a silent right channel"""
    t = np.arange(int(0.18 * SR)) / SR
    rng = np.random.default_rng(1)
    tp = np.arange(int(2.6 * SR)) / SR
    pad = sum(np.sin(2 * np.pi * 110 * h * tp) / h for h in range(1, 12)) * 0.5
    st = np.stack([rng.uniform(-1, 1, len(t)) * np.exp(-t * 20), np.sin(2 * np.pi * 330 * t) * np.exp(-t * 20)], 1)
    out = {'a_hit.wav': rng.uniform(-1, 1, len(t)) * np.exp(-t * 25) * 0.4, 'b_pad.wav': pad * np.minimum(1, tp * 200),
           'c_st.wav': st}  # (the hits at -8 dB: a high-pass / resonant overshoot stays inside 16 bits)
    out['d_left.wav'] = np.stack([rng.uniform(-1, 1, len(t)) * np.exp(-t * 25) * 0.4, np.zeros(len(t))], 1)
    for n, y in out.items():
        with wave.open(os.path.join(d, n), 'wb') as w:
            w.setnchannels(y.ndim); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.asarray(y) * 26000).astype('<i2').tobytes())
    return list(out)


def svf_ref(x, g, r, out='lp'):
    """the TPT SVF, unbroken, on x (g / r per sample or constant)"""
    g = np.broadcast_to(g, x.shape); s1 = s2 = 0.0; y = np.zeros(len(x))
    for i in range(len(x)):
        gi = g[i]; h = 1 / (1 + gi * (r + gi))
        hp = (x[i] - (r + gi) * s1 - s2) * h; bp = gi * hp + s1; lp = gi * bp + s2
        s1 = gi * hp + bp; s2 = gi * bp + lp
        y[i] = lp if out == 'lp' else hp
    return y


def g_of(i):
    """cfw_svf_freq's g for cutoff index i (float32, as svf.c computes it)"""
    i = min(max(i, 0), 477); f = np.float32((i % 50) * np.float32(0.02))
    w = np.float32(0.0014247586) * np.float32(1 << (i // 50)) * (np.float32(1) + f * (np.float32(0.6565) + np.float32(0.344) * f))
    return np.float32(np.sin(w, dtype=np.float32) / np.sin(np.float32(1.5707964) - w, dtype=np.float32))


def cut(y, ref, first):
    """the loudest the unbroken filter still is in a block the device left silent (the node gone idle), from the
    first note on: a tail cut short shows here"""
    worst = 0.0
    for b in range(first // BLK, min(len(y), len(ref)) // BLK):
        if not y[b * BLK:(b + 1) * BLK].any():
            worst = max(worst, float(np.abs(ref[b * BLK:(b + 1) * BLK]).max()))
    return worst


def run(ppf, snap, smp, steps, plan, ms=2600, on_update=None):
    """sample smp on track 1, trigs on steps, plan(block) -> (idx, mode, ftype, q) before each block; the capture
    (frames x 2) and per block the node's g / last g after it"""
    d = Device(ppf, snap); s, vp = d.s, d.vp; mu = vp.mu
    B = boards.of(vp)
    flows.load_samples(s, [smp])
    for st in steps:
        s.pad(0, st, hold_ms=40, after_ms=60)
    msd = vp.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    pool = B.sym('fw_app_obj') + B.APP_ENGINE + 4
    node = lambda: vp.r32(pool) + B.SVF_IN_INST  # noqa: E731
    blk, gs, done = [0], [], [-1]

    def apply(k):  # (the node's fields written as freq set / mode set write them: no firmware call inside a code hook)
        n = node()
        idx, m, ft, q = plan(k)
        mu.mem_write(msd + FTYPE, bytes([ft]))
        mu.mem_write(n + 0x18, struct.pack('<f', g_of(idx)))
        mu.mem_write(n + B.SVF_MODE, bytes([m]))
        mu.mem_write(n + 0x1c, struct.pack('<i', int(2 ** 30 / q)))

    def before(vp):
        if blk[0]:
            n = node()
            gs.append(struct.unpack('<2f', bytes(mu.mem_read(n + 0x18, 4)) + bytes(mu.mem_read(n + 0x20, 4))))
        blk[0] += 1

    def at_update(vp):  # (at the node update's entry: after stock's note-on / param apply in the same interrupt)
        if vp.mu.reg_read(UC_ARM_REG_R0) == node() and done[0] != blk[0]:
            done[0] = blk[0]
            apply(max(blk[0] - 1, 0))
            if on_update:
                on_update(vp, blk[0], node())
    apply(0)
    vp.hook_addr(link_symbol(ppf, 'cfw_svf_update'), at_update)
    hle.enable_audio(vp)
    blocks = va.capture(vp, before)
    s.tap(va.BTN_PLAY, hold_ms=40, after_ms=ms)
    return np.frombuffer(b''.join(blocks), '<i2').astype(np.float64).reshape(-1, 2), np.array(gs), vp, node


def main():
    ppf = sys.argv[1]
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'svfclick')
    os.makedirs(work, exist_ok=True); os.environ['VPLAY_DIR'] = work
    names = wavs(work)
    snap = os.path.join(work, 'boot.snap')
    if not os.path.exists(snap):
        import stage
        stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True,
                    sd_files={f'/Samples/{n}': open(os.path.join(work, n), 'rb').read() for n in names})
    hits, later = (0, 4, 8, 12), (4, 8, 12)  # (later: silence first, the first note well inside the capture)
    fixed = lambda idx, m, q=0.7: (lambda k: (idx, m, 0, q))  # noqa: E731

    # held filters on short hits: the device = the unbroken filter on its dry capture, from the first note on
    dry, _, vp, node = run(ppf, snap, 0, later, fixed(0, 0))
    first = int(np.argmax(np.abs(dry[:, 0]) > 0))
    for case, idx, m, q in (('LP', 250, 1, 0.7), ('HP', 150, 2, 0.7), ('resonant LP (Q 5)', 250, 1, 5.0)):
        y, gs, *_ = run(ppf, snap, 0, later, fixed(idx, m, q))
        g = gs[-1][0]
        ref = svf_ref(dry[:, 0], g, int(2 ** 30 / q) / 2 ** 30, 'lp' if m == 1 else 'hp')
        n = min(len(y), len(ref)); e = np.abs(y[first:n, 0] - ref[first:n])
        k = int(np.argmax(e))
        check(f'{case} held, short hits: the output is the unbroken filter from the first note (max error <= 48)',
              e.max() <= 48, f'max {e.max():.0f} at block {(first + k) // BLK} +{(first + k) % BLK}, peak {np.abs(ref).max():.0f}')

    # a resonant 24 dB low-pass tail (80 Hz, Q 5): the node goes idle only once the filter has rung out (its second
    # stage, the resonant one, quiet too)
    q = 5.0
    y, gs, *_ = run(ppf, snap, 0, later, lambda k: (100, 1, 1 | 0x10, q))
    g, r = gs[-1][0], int(2 ** 30 / q) / 2 ** 30
    w = cut(y[:, 0], svf_ref(svf_ref(dry[:, 0], g, 1.847759), g, 0.5411961 * r), first)
    check('a resonant 24 dB tail rings out: silent blocks only where the unbroken filter is quiet (<= 3)', w <= 3,
          f'the filter still at {w:.0f} in a silent block')

    # a cutoff change in a held pad: a glide, no step (second differences no bigger than the held sound's)
    cb = 300
    y, gs, *_ = run(ppf, snap, 1, (0,), lambda k: (120 if k < cb else 330, 1, 0, 0.7))
    d2 = np.abs(np.diff(y[:, 0], 2))
    near, held = d2[cb * BLK - 2 * BLK: (cb + 20) * BLK].max(), d2[(cb + 60) * BLK: (cb + 160) * BLK].max()
    g0, g1 = gs[cb - 5][1], gs[-1][0]
    frac = [(gs[cb + i][1] - g0) / (g1 - g0) for i in (0, 1, 2, 8, 16)]
    check('a cutoff change in a held note: no step (second differences around it <= the held sound\'s x 1.1)',
          near <= held * 1.1, f'around {near:.0f}, held {held:.0f}')
    check('it glides: g a quarter of the way after the first block, > 90 % after 9, > 99 % after 17',
          0.2 < frac[0] < 0.3 and frac[3] > 0.9 and frac[4] > 0.99, ' '.join(f'{f:.2f}' for f in frac))

    # a note-on takes a new cutoff at once (stock's note-on flag at SVF_MODE + 2, set before the update)
    seen = []

    def on_upd(vp, k, n):
        B = boards.of(vp)
        if vp.mu.mem_read(n + B.SVF_MODE + 2, 1)[0]:
            seen.append(k - 1)  # (the block being rendered: before() has counted it)
            if len(seen) == 2:
                vp.mu.mem_write(n + 0x18, struct.pack('<f', g_of(330)))
    y, gs, *_ = run(ppf, snap, 1, hits, lambda k: (120, 1, 0, 0.7) if len(seen) < 2 else (330, 1, 0, 0.7), on_update=on_upd)
    ok = len(seen) >= 4 and abs(gs[seen[1]][1] - gs[seen[1]][0]) < 1e-6
    check('a note-on: stock\'s flag on each trig, the new cutoff at once (no glide)', ok,
          f'flag at blocks {seen[:6]}, after the 2nd: g {gs[seen[1]][0] if len(seen) > 1 else 0:.4f} '
          f'last {gs[seen[1]][1] if len(seen) > 1 else 0:.4f}')

    # 12 -> 24 dB in a held low-pass note (80 Hz): it moves from the 12 dB sound to the 24 dB one without a dip (stage B
    # at rest on stage A's output): its distance from a note 24 dB all along only shrinks
    y24, *_ = run(ppf, snap, 1, (0,), lambda k: (100, 1, 1 | (0x10 if k >= cb else 0), 0.7))
    yfull, *_ = run(ppf, snap, 1, (0,), lambda k: (100, 1, 1 | 0x10, 0.7))
    dist = np.abs(y24[:, 0] - yfull[:len(y24), 0])
    pre, post = dist[(cb - 4) * BLK: cb * BLK].max(), dist[cb * BLK: (cb + 4) * BLK].max()
    check('12 -> 24 dB in a held low-pass note: no dip (its distance from a 24 dB note after the switch <= before x 1.1)',
          post <= pre * 1.1, f'before {pre:.0f}, after {post:.0f}')

    # Play+ (stereo voices): a stereo hit's tail stays stereo after the sample ends
    if boards.of(vp).SVF_CHANS > 1:
        y, gs, *_ = run(ppf, snap, 2, (0,), lambda k: (150, 1, 0, 0.7), ms=1200)
        d2r = np.abs(np.diff(y[:, 1], 2))
        end = int(np.nonzero(np.abs(y[:, 1]) > 4)[0][-1])
        check('Play+: a stereo hit\'s low-pass tail stays stereo (right channel: no step when the sample ends)',
              d2r[:end].max() < 400, f'max right second difference {d2r[:end].max():.0f}')
        # a stereo hit with a silent right channel (hard panned): the left tail rings out (the right one's quiet
        # does not end it)
        dl, *_ = run(ppf, snap, 3, later, fixed(0, 0))
        y, gs, *_ = run(ppf, snap, 3, later, lambda k: (100, 1, 0, q))
        g, r = gs[-1][0], int(2 ** 30 / q) / 2 ** 30
        w = cut(y[:, 0], svf_ref(dl[:, 0], g, r), int(np.argmax(np.abs(dl[:, 0]) > 0)))
        check('Play+: a hard-panned stereo hit\'s left tail rings out (silent blocks only where the filter is quiet, <= 3)',
              w <= 3, f'the filter still at {w:.0f} in a silent block')
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    main()
