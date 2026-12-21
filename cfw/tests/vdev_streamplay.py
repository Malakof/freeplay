#!/usr/bin/env python3
"""SD streaming, voices (stream.c stage S2) on the virtual Play+: a 20 s stereo sample on track 1 plays the same with
streaming on (the pool holds its first 32768 frames, the rest comes from the card) as with it off (all in the pool).

Renders the pattern twice from one snapshot: streaming switched off (state magic ST_OFF) and on; compares the audio
sample for sample, and checks the voice really read the card (chunks read, no frame played as silence). Pitched up (the
trig's note 108 / 119: a block reads 128 x the step + 3 frames, past stock's 2048-frame window) it plays the same; a
96 kHz file at note 119 (step ~65.8: only the frames stock reads are copied) plays the file's frames from the card, or
silence where the card has not caught up, never the pool's data past its start (noise) nor another block's frames; so
does note 119 (a stereo 44.1 kHz file there needs ~5.2 MB/s, the Play+ card gives ~4.7: the cycle-model vdev's gaps).

usage: vdev_streamplay.py <PlayPlus_FreePlay.ppf> [--ms 3000]   (exit status 0 = all pass)
"""
import argparse
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'vdev')]
from vdev_slice import Device  # noqa: E402
from vdev_audio import BTN_PLAY  # noqa: E402
from vdev_stream import WAVS, make, ST_MAGIC, state_at  # noqa: E402
import boards  # noqa: E402
from vdev_sliceview import BOOT_MS  # noqa: E402

ST_OFF = 0x2d4f4646
RES = 32768                     # frames a streamed sample keeps in the pool
SP_START, SP_NOTE = 10, 6       # step params (Sample Start 0..32767; note: pitch = note x 100 - 6000 cents)
WIDE = ('c_st96.wav', 96000, 8.0)   # stereo 16-bit, rate, seconds: at note 119 a step > 64 (the frames stock reads)


def make96(path):
    import numpy as np
    import wave
    n, rate, sec = WIDE
    fr = int(rate * sec)
    t = np.arange(fr) / rate
    rng = np.random.default_rng(9)
    x = np.stack([np.sin(2 * np.pi * (110 + 40 * c) * t) * 0.6 + rng.standard_normal(fr) * 0.05 for c in range(2)], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(np.clip(np.round(x * 32767), -32767, 32767).astype('<i2').tobytes())


def run(ppf, snap, on, ms, start=None, note=None, fidx=0):
    import flows
    import hle
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    import unicorn.arm_const as A
    s.run_ms(300)
    board = vp.profile['name']
    pools, st = [], [None]

    def on_insert(*_):          # (before the insert: streaming's state is there by then, set up in the main loop)
        pools.append(vp.mu.reg_read(A.UC_ARM_REG_R0))
        if st[0] is None:
            p = pools[0]
            a = state_at(vp, board, p)
            st[0] = a if vp.r32(a) == ST_MAGIC else 0
            if st[0] and not on:
                vp.w32(st[0], ST_OFF)
    vp.hook_addr(boards.of(vp).code('fw_pool_insert'), on_insert)
    flows.load_samples(s, [fidx], settle_ms=15000)    # 0: a_st16.wav, 2: c_st96.wav
    if not st[0]:
        return None, 0, 0, 0, 1, {}
    pool = pools[0]
    used = vp.r32(pool + 0x14) - vp.r32(pool + 0xc)
    s.pad(0, 0, hold_ms=40, after_ms=200)
    info = {'note0': d.param(0, 0, SP_NOTE), 'step': 0.0, 'pos': 0, 'fault': None}
    o = d.step(0, 0)
    for idx, val in ((SP_START, start), (SP_NOTE, note)):   # Sample Start (as the Start page sets it), the trig's note
        if val is not None:
            vp.call_fn(d.vfn(o, 0x10), o, idx, val)
    if start is not None or note is not None:
        s.run_ms(600)                             # (streaming's pattern scan: every 200 ms)
    import vdev_audio as va
    hle.enable_audio(vp)
    blocks = va.capture(vp)
    B = boards.of(vp)

    def on_update(*_):                            # the sample reader's update (every block): its step, its frame
        rd = vp.mu.reg_read(A.UC_ARM_REG_R0)
        if vp.mu.mem_read(rd + B.RD_ACTIVE, 1)[0]:
            info['step'] = max(info['step'], struct.unpack('<f', vp.mu.mem_read(rd + B.RD_STEP, 4))[0])
            info['pos'] = max(info['pos'], vp.r32(rd + B.RD_POS))
    vp.hook_addr(B.code('fw_reader_update'), on_update)
    try:
        s.tap(BTN_PLAY, hold_ms=40, after_ms=ms)
    except Exception as e:                        # (an unmapped read: the vdev's fault)
        info['fault'] = repr(e)
    info['fault'] = info['fault'] or vp.stopped
    miss, reads = struct.unpack('<2I', vp.mu.mem_read(st[0] + 4, 8)) if on else (0, 0)
    return b''.join(blocks), used, miss, reads, B.ST_MAXCH, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--ms', type=int, default=3000)
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'streamplay')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVS):
        make(wavdir)
    if not os.path.exists(os.path.join(wavdir, WIDE[0])):
        make96(os.path.join(wavdir, WIDE[0]))
    import hashlib
    sha = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:10]   # (a snapshot only fits its own build)
    snap = os.path.join(work, os.path.basename(a.ppf) + f'.{sha}.streamplay96.boot.snap')
    if not os.path.exists(snap):
        import stage
        files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in (*WAVS, WIDE[0])}
        stage.stage(a.ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    for start in (None, 16384):
        compare(a, snap, check, start)
    for note in (108, 119):                       # +48 / +59 semitones: steps 16 / ~30.2, past stock's 2048-frame window
        compare(a, snap, check, note=note)
    compare(a, snap, check, note=119, fidx=2)     # 96 kHz: step ~65.8, a wide window (stream.c ST_DENSE)
    import hle
    if 'card_ms' in hle.PLAYPLUS_130:             # the cycle vdev's card read time (VPLAY_CARD_TIME): a voice faster than
        os.environ['VPLAY_CARD_TIME'] = 'read'    # the card (the Play+'s at note 108: ~3/4 of the frames) plays the chunks
        _, _, miss, _, _, ig = run(a.ppf, snap, True, 1500, None, 108)   # it gets, between gaps (it passed each one
        del os.environ['VPLAY_CARD_TIME']         # while it was read, before: 79 % missed)
        check('note 108 at the card\'s read speed: under half the frames missed', not ig.get('fault') and miss < 441000,
              f'{miss} missed, fault {ig.get("fault")}')
    print(f'{sum(results)}/{len(results)} passed')
    sys.exit(0 if all(results) else 1)


def compare(a, snap, check, start=None, note=None, fidx=0):
    full = int(WIDE[1] * WIDE[2]) if fidx else 882000
    tag = ('from the start' if start is None else f'Start {start} (frame {start * full >> 15})') + \
        (f', note {note}' if note is not None else '') + (f', {WIDE[1] // 1000} kHz' if fidx else '')
    ms = a.ms if note is None else min(a.ms, 1500)
    ref, used_ref, _, _, ch, ir = run(a.ppf, snap, False, ms, start, note, fidx)
    got, used, miss, reads, ch, ig = run(a.ppf, snap, True, ms, start, note, fidx)
    print(f'  {tag}: note was {ig.get("note0")}, step {ig.get("step", 0):.3f}, last frame {ig.get("pos")}, '
          f'{miss} missed, {reads} chunks, fault {ir.get("fault")} / {ig.get("fault")}')
    check(f'{tag}: streaming off: the whole sample in the pool', used_ref == full * 2 * ch, str(used_ref))
    check(f'{tag}: streaming on: its first 32768 frames in the pool', used == RES * 2 * ch, str(used))
    step = ig.get('step') or 1.0
    wide = fidx or (note or 0) > 108              # faster than a card may give (a stereo 44.1 kHz file at note 119:
                                                  # ~5.2 MB/s, the Play+ card ~4.7): the file's frames or silence
    if note is not None:
        check(f'{tag}: the voice played past the pool\'s start (step {step:.2f})', ig['pos'] > RES + step * 128,
              f'last frame {ig["pos"]}')
    if wide:
        check(f'{tag}: no fault', not ir.get('fault') and not ig.get('fault'), f'{ir.get("fault")} / {ig.get("fault")}')
    loud = lambda b: next((i for i in range(0, len(b) - 3, 4) if max(map(abs, struct.unpack_from('<hh', b, i))) > 64),  # noqa: E731
                          None)                   # (the first loud frame: a whole one, left and right)
    r0, g0 = loud(ref or b''), loud(got or b'')
    check(f'{tag}: both render sound', r0 is not None and g0 is not None, f'{r0} {g0}')
    if r0 is not None and g0 is not None:
        r, g = ref[r0:], got[g0:]
        n = min(len(r), len(g)) // 4 * 4
        frames = n // 4
        past = int(RES / step)                    # the output frame where the pool's part ends
        if note is not None:
            check(f'{tag}: the off render sounds past the pool\'s part (output frame {past}, {past / 44.1:.0f} ms)',
                  loud(r[past * 4 + 1024:int(full / step) * 4]) is not None)
        if wide:                                  # faster than the card: the file's frames or silence, nothing else
            odd = [r[i:i + 4] != g[i:i + 4] and any(g[i:i + 4]) for i in range(0, n, 4)]   # neither the file's frame
            bad = [k for k in range(frames) if odd[k] and ((k and odd[k - 1]) or (k + 1 < frames and odd[k + 1]))]
            # nor silent (a frame the card had not given): only alone (stock interpolates the last frame there is to a
            # zero, at a gap's edge or a block's end the next block has in full); wrong data would be a run of them
            got_ = sum(1 for i in range(past * 4 + 1024, n, 4) if r[i:i + 4] == g[i:i + 4] and any(r[i:i + 4]))
            check(f'{tag}: past the pool\'s part the file\'s frames from the card (step {step:.2f} > 16: the frames '
                  f'stock reads)', step > 16.04 and reads > 0 and got_ > 0, f'{reads} chunks, {got_} frames')
            diff = next((i for i in range(0, n, 4) if r[i:i + 4] != g[i:i + 4]), None)
            check(f'{tag}: each frame is the file\'s or silent (one alone by a gap), all the file\'s when none was missed '
                  f'({frames} frames)', not bad and frames > past and (miss or diff is None),
                  f'{len(bad)} frames neither, the first at {bad[0] if bad else None}; {miss} missed, first difference '
                  f'at {diff // 4 if diff is not None else None}')
            return
        diff = next((i for i in range(0, n, 4) if r[i:i + 4] != g[i:i + 4]), None)
        check(f'{tag}: the same audio, sample for sample ({frames} frames, {frames / 44100:.2f} s, past '
              f'{past / 44100:.2f} s)', diff is None and frames > 44100,
              f'first difference at frame {diff // 4 if diff is not None else None}')
    check(f'{tag}: the voice read the card', reads > 0, str(reads))
    check(f'{tag}: no frame played as silence', miss == 0, str(miss))

if __name__ == '__main__':
    main()
