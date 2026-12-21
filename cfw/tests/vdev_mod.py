#!/usr/bin/env python3
"""The voice layer on the virtual Play+ / Play RT: moving playheads, Sustain / Release, Menu > LFO.

  1. Sample Start / End page while playing: an amber playhead moves through the waveform, and is gone
     once the voice has ended,
  2. Attack / Decay page: a playhead on the envelope. Holding Shift changes only the two text rows to
     Sustain / Release (the curve's vertices stay the same); keys pick, encoder and knob 12 set them,
  3. Sustain and Release change the audio as drawn, compared with a control pass,
  3b. live parameters: nothing selected, a knob turn changes nothing; a knob turned mid-note moves the voice at once
      (Note too, as an offset the next note clears),
      an LFO keeps moving around the new value,
  4. the settings reach /Projects/cfwMod.<project> a moment after the last change; Save As takes them along (over a file
     already under that name), Open loads the project's own (none: everything off),
  5. Menu > LFO: tiles, scope, the cells; taking a cell and turning changes it; Shift + turn too,
  6. pick a track with its select pad, then Map held + touch or turn a knob maps it, the knob sets the amount, a touch
     frees it; the Matrix: one knob per cell, nothing else moves; LFO 1 on track 1's Filter and track 3's Pan: those
     live targets swing and the others stay; Start mapped: each note starts elsewhere,
  7. the LFO panel's Back leaves the menu; Slice panel and Points editor show the playhead too.
Screenshots go to --out.

usage: vdev_mod.py <patched.ppf> [--out DIR]   (needs link.map next to the .ppf)
"""
import argparse
import os
import struct
import sys

import unicorn.arm_const as A

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device  # noqa: E402
import boards  # noqa: E402
from vdev_sliceview import BOOT_MS, WAVES, link_symbol, make_wavs  # noqa: E402

BTN_TOP, BTN_BOT, BTN_CLICK, BTN_BACK, BTN_PLAY, BTN_SHIFT = 0, 3, 6, 7, 8, 10
C_PLAY = 0xffb020
MIDI_ROW = {'playplus-1.3.0': 6, 'play-1.6.0-rt': 5, 'play-1.6.0-k66': 5}
# struct mod_save
O_SUS, O_REL, O_LFO, O_AMT, O_CUT = 4, 12, 20, 52, 1344     # four LFOs (2026-11-20); the Slicer's cut lists (2026-12-05)
SAVE_SIZE = 52 + 4 * 8 * 14 + 40 + 16 + 16 + 16 + 64 + 128 + 32 + 4 * 128 + 4 + 4 + 12 + 8 * 64 * 2 + 8   # + Slice engine fields, + LFO -> rate (Batch 26), + Filter TYPE (27c), + decimator (36), + MIDI FX (52), + pattern colours, + scale per track, + chance combinations, + MIDI FX per synth, + cut lists + the drive TYPE per track (2026-12-12)


def amber_x(dl):
    """x of the amber vertical playhead lines in a display list"""
    out, on, line = [], False, False
    for i in range(len(dl) // 4):
        w = struct.unpack_from('<I', dl, 4 * i)[0]
        op = w >> 24
        if op == 0x04:
            on = (w & 0xffffff) == C_PLAY
        elif op == 0x1f:
            line = (w & 15) == 3
        elif w >> 30 == 1 and on and line:
            out.append(((w >> 15) & 0x7fff) / 16)
    return sorted(set(round(x) for x in out))


def strip_vertices(dl):
    """vertices of line strips (the envelope curve)"""
    out, strip = [], False
    for i in range(len(dl) // 4):
        w = struct.unpack_from('<I', dl, 4 * i)[0]
        if w >> 24 == 0x1f:
            strip = (w & 15) == 4
        elif w >> 30 == 1 and strip:
            out.append(w)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--out')
    a = ap.parse_args()
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'mod')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
        make_wavs(wavdir)
    snap = os.path.join(work, os.path.basename(a.ppf) + '.wavfonts.boot.snap')
    if not os.path.exists(snap):
        import stage
        print('booting with WAVs on the card (one-off) ...', flush=True)
        files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
        stage.stage(a.ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    out = a.out or os.path.join(work, 'shots')
    os.makedirs(out, exist_ok=True)
    results = []

    def check(name, ok, detail=''):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''))

    import flows
    import hle
    import sdcard
    sym_save = link_symbol(a.ppf, 'cfw_mod_save_data')
    sym_out = link_symbol(a.ppf, 'cfw_lfo_out')
    sym_ui = link_symbol(a.ppf, 'cfw_mod_ui')

    def view(d):                                     # the LFO page's view: 0 LFO, 1 Matrix (since 2026-11-20 no tiles there)
        return d.vp.mu.mem_read(d.vp.call_fn(sym_ui), 1)[0]

    def boot():
        d = Device(a.ppf, snap)
        d.s.run_ms(200)
        flows.load_samples(d.s, [0])                 # break120.wav, 2.00 s
        d.s.pad(0, 0, hold_ms=40, after_ms=100)      # one trig on track 1, step 1
        hle.enable_audio(d.vp)
        return d

    def save_bytes(d):
        p = d.vp.call_fn(sym_save)
        return bytes(d.vp.mu.mem_read(p, SAVE_SIZE)), p

    def ctx(d, t=0):
        vp = d.vp
        seq = vp.r32(vp.profile['app'] + 0x10)
        buf = vp.call_fn(vp.r32(vp.r32(seq) + 8), seq)
        return buf + boards.of(vp).BUF_CTX + t * boards.of(vp).BUF_TRACK_STRIDE

    def target(d, ident, t=0):
        vp = d.vp
        inst = vp.r32(ctx(d, t))
        return vp.call_fn(vp.r32(vp.r32(inst) + 0x18), inst, ident)

    def level(d, ms=200, every=20):
        vp, peak = d.vp, 0
        base = boards.of(vp).sym('fw_audio_out')
        for _ in range(ms // every):
            d.s.run_ms(every)
            b = struct.unpack('<512h', bytes(vp.mu.mem_read(base, 1024)))
            peak = max(peak, max(abs(x) for x in b))
        return peak

    # --- 1. Start / End: the playhead moves -------------------------------------------------------
    d = boot()
    s, vp = d.s, d.vp
    s.knob(7, 1, after_ms=300)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=250)
    xs = []
    for k in range(4):
        s.run_ms(300)
        xs.append(amber_x(vp.eve.last_dl or b''))
        if k == 1:
            s.shot(os.path.join(out, 'mod_1_startend_playhead.png'))
    flat = [x[0] for x in xs if x]
    check('Start / End: one amber playhead in each frame', len(flat) == 4, str(xs))
    check('Start / End: it moves to the right', all(b > a for a, b in zip(flat, flat[1:])), str(flat))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=2300)
    check('Start / End: gone when the voice has ended', amber_x(vp.eve.last_dl or b'') == [],
          str(amber_x(vp.eve.last_dl or b'')))

    # --- 2. Attack / Decay page ---------------------------------------------------------------------
    d = boot()
    s, vp = d.s, d.vp
    s.knob(12, 40, after_ms=300)                     # Attack up
    s.tap(BTN_BOT, after_ms=200)
    s.knob(12, 30, after_ms=300)                     # Decay up
    s.tap(BTN_TOP, after_ms=200)
    curve0 = strip_vertices(vp.eve.last_dl or b'')
    check('envelope: a curve is drawn', len(curve0) > 40, str(len(curve0)))
    s.shot(os.path.join(out, 'mod_2_env.png'))
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    vp.inputs.button(BTN_SHIFT, 2)
    vp.eve.cmd_log.clear()
    s.run_ms(200)
    t = d.texts()
    check('Shift: the boxes SUSTAIN / RELEASE are the active ones', 'SUSTAIN' in t and 'RELEASE' in t and 'Off' in t, str(t[-8:]))
    check('Shift: the envelope itself does not change', strip_vertices(vp.eve.last_dl or b'') == curve0)
    s.shot(os.path.join(out, 'mod_2_env_shift.png'))
    s.tap(BTN_TOP, after_ms=150)                     # SUSTAIN picked (the control rules: Shift + key picks)
    s.turn(40, after_ms=200)                         # Sustain 40 %
    sv, _ = save_bytes(d)
    check('Shift + SUSTAIN, encoder sets Sustain (40 %)', sv[O_SUS] == 40, str(sv[O_SUS]))
    s.tap(BTN_BOT, after_ms=150)
    s.knob(12, 25, after_ms=200)                     # Release 25 %, with the knob
    sv, _ = save_bytes(d)
    check('Shift + bottom key, knob 12 sets Release (25 %)', sv[O_REL] == 25 and sv[O_SUS] == 40, f'{sv[O_REL]} {sv[O_SUS]}')
    vp.eve.cmd_log.clear()
    s.run_ms(150)
    check('the boxes show the values', '40%' in d.texts() and '25%' in d.texts(), str(d.texts()[-6:]))
    curve1 = strip_vertices(vp.eve.last_dl or b'')
    check('the curve follows the values', curve1 != curve0)
    s.shot(os.path.join(out, 'mod_2_env_sr.png'))
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(200)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=400)
    s.touch(12)
    s.run_ms(200)
    ax = amber_x(vp.eve.last_dl or b'')
    check('envelope: the playhead shows while it plays', len(ax) == 1, str(ax))
    s.shot(os.path.join(out, 'mod_2_env_playhead.png'))
    s.run_ms(300)
    ax2 = amber_x(vp.eve.last_dl or b'')
    check('envelope: the playhead moves', ax2 and ax and ax2[0] > ax[0], f'{ax} {ax2}')
    s.tap(BTN_PLAY, hold_ms=40, after_ms=2300)
    # the page's track is the one it shows: track 3 selected (its pad in column 20) while track 1's step pad is the last
    # touched -> Shift + encoder sets track 3's Sustain (it set the last touched step's track)
    d.hold(2, [19]), d.release(2, [19])
    s.run_ms(300)
    sel = vp.r32(d.sel + 0x0c) & 0xffff
    s.touch(12)
    s.run_ms(200)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    vp.inputs.button(BTN_SHIFT, 2)
    s.run_ms(200)
    s.tap(BTN_TOP, after_ms=150)                     # Sustain (Release was picked above)
    s.turn(15, after_ms=200)
    sv, _ = save_bytes(d)
    check("track 3 selected: Shift + encoder sets track 3's Sustain, track 1 keeps 40 %",
          sel == 4 and sv[O_SUS + 2] == 15 and sv[O_SUS] == 40, f'{sel:#x} {list(sv[O_SUS:O_SUS + 8])}')
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(200)

    # --- 3. what it does to the sound -------------------------------------------------------------
    def peaks(sus, rel):
        d = boot()
        p = d.vp.call_fn(sym_save)
        d.vp.mu.mem_write(p + O_SUS, bytes([sus]))
        d.vp.mu.mem_write(p + O_REL, bytes([rel]))
        d.s.tap(BTN_PLAY, hold_ms=40, after_ms=10)
        # 0 .. 1.8 s of the 2 s sample in 200 ms windows on the device's own clock, the output looked at every 5 ms (a
        # 20 ms look can land between a window's hits, and where it lands moves with the code's timing; the windows end
        # at fixed times, so the many short runs' overshoot does not add up: 2026-12-07)
        t0, lv = d.vp.ms, []
        base = boards.of(d.vp).sym('fw_audio_out')
        for k in range(9):
            peak = 0
            while d.vp.ms < t0 + 200 * (k + 1):
                d.s.run_ms(5)
                b = struct.unpack('<512h', bytes(d.vp.mu.mem_read(base, 1024)))
                peak = max(peak, max(abs(x) for x in b))
            lv.append(peak)
        d.s.tap(BTN_PLAY, hold_ms=40, after_ms=100)
        return lv
    ctl, sus, rel = peaks(0, 0), peaks(30, 0), peaks(0, 50)
    print('levels', ctl, sus, rel, flush=True)
    check('control: the sample sounds to its end', min(ctl) > 200, str(ctl))
    # the gain goes through the firmware's volume curve, so 30 % sounds like the Volume knob at 30 %: about -26 dB
    check('Sustain 30 % holds a steady lower level', all(0.02 * c < x < 0.12 * c for c, x in zip(ctl[2:], sus[2:])), f'{ctl} {sus}')
    # (0.4 .. 1 s: loud and steady; the 0.2 .. 0.4 s window is quiet with a hit at its edge, and the release's cost in the
    # audio interrupt moves the start by a few ms on the cycle model)
    check('Release 50 %: first half as stock, last part fading', all(r > 0.8 * c for c, r in zip(ctl[2:5], rel[2:5]))
          and rel[8] < 0.35 * ctl[8], f'{ctl} {rel}')

    # --- 3b. live parameters (user, 2026-12-02): a knob turned while the sample plays changes its voice at once; an
    # LFO on that parameter keeps moving around the new value; a held trig's turn reaches its voice too
    d = boot()
    s, vp = d.s, d.vp

    def cur(ident, t=0):                             # the voice's live target value (TG_CUR)
        return struct.unpack('<h', bytes(vp.mu.mem_read(target(d, ident, t) + 2, 2)))[0]
    sel0 = vp.r32(d.sel + 0x0c) & 0xffff             # nothing selected (user, 2026-12-03): a knob turn changes nothing
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    n0, q0 = cur(1), d.param(0, 0, 2)
    s.knob(11, 20, after_ms=150)
    n1, q1 = cur(1), d.param(0, 0, 2)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    check('nothing selected: a Filter turn changes neither the trig nor its sounding voice',
          sel0 == 0 and n1 == n0 and q1 == q0, f'selected {sel0:#x} voice {n0} -> {n1} trig {q0} -> {q1}')
    d.hold(0, [19]), d.release(0, [19])              # track 1 selected: the knob edits its trigs
    s.run_ms(200)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)        # step 1's trig: the 2 s sample sounds
    f0 = cur(1)
    s.knob(11, 20, after_ms=150)                     # Filter, mid-note
    f1, want = cur(1), d.param(0, 0, 2)
    check('a Filter turn while the sample plays: its voice at the trig\'s new value at once',
          want is not None and f1 == want and f1 != f0, f'{f0} -> {f1}, the trig {want}')
    p = vp.call_fn(sym_save)
    vp.mu.mem_write(p + O_AMT + 4, bytes([20]))      # LFO 1 on track 1's Filter (target 4), 20 % (no clamping)
    s.run_ms(400)
    s.knob(11, 30, after_ms=100)
    want2 = d.param(0, 0, 2)
    live_t = link_symbol(a.ppf, 'cfw_mod_live_t')
    vals, bases = [], []
    for _ in range(12):                              # the voice = its base + what the LFO adds now (cfw_mod_live_t)
        s.run_ms(25)
        c = cur(1)
        vals.append(c)
        bases.append(c - struct.unpack('<i', struct.pack('<I', vp.call_fn(live_t, 4, 0)))[0])
    check('with LFO 1 on it: still moving, around the new value (its base)', max(vals) > min(vals) and
          all(abs(b - want2) <= 2 for b in bases), f'new {want2} before {want} bases {bases[:4]} values {vals[:4]}')
    g = target(d, 1)                                 # amount 100 %, depth 100 %: the whole range each way (a tester,
    span = struct.unpack('<h', bytes(vp.mu.mem_read(g + 0x0a, 2)))[0] - \
        struct.unpack('<h', bytes(vp.mu.mem_read(g + 8, 2)))[0]   # 2026-12-17: a send at 0 reached only half way)
    vp.mu.mem_write(p + O_AMT + 4, bytes([100]))
    peak = 0
    for _ in range(160):
        s.run_ms(50)
        peak = max(peak, abs(struct.unpack('<i', struct.pack('<I', vp.call_fn(live_t, 4, 0)))[0]))
        if peak >= 0.97 * span:
            break
    check('amount and depth 100 %: the LFO swings the whole range each way', span > 0 and 0.97 * span <= peak <= span,
          f'peak {peak} of {span}')
    vp.mu.mem_write(p + O_AMT + 4, bytes([0]))
    vp.inputs.pad(0, 0, 0)                           # the trig held: Volume turned, its voice follows
    s.run_ms(100)
    s.knob(6, -10, after_ms=150)
    v_now, want3 = cur(0), d.param(0, 0, 0)
    vp.inputs.pad(0, 0, 1)
    s.run_ms(200)
    check('a held trig\'s Volume turned: its voice at the new value at once', want3 is not None and v_now == want3,
          f'{v_now} vs {want3}')
    # Note: a live Note sets the voice's pitch base (stock sets it at each note on); the Note target (an LFO's offset)
    # stays; the voice's update recomputes the reader's rate from them
    pp = vp.profile['name'].startswith('playplus')
    inst_pitch, rate_at = (0x1b0, 0xd8 + 0x40) if pp else (0x198, 0xd8 + 0x3c)   # target.h / play160.h INST_PITCH

    def pitch():
        inst = vp.r32(ctx(d, 0))
        return (struct.unpack('<i', bytes(vp.mu.mem_read(inst + inst_pitch, 4)))[0], cur(5),
                struct.unpack('<f', bytes(vp.mu.mem_read(inst + rate_at, 4)))[0])
    if not vp.r32(d.sel + 0x0c) & 1:                 # (track 1 selected again: the held pad may have cleared it)
        d.hold(0, [19]), d.release(0, [19])
        s.run_ms(200)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=200)        # stop, then play again: the turn well inside step 1's note
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)
    b0, o0, r0 = pitch()
    s.knob(1, 5, after_ms=150)                       # Note +5, mid-note
    n_new = d.param(0, 0, 6)
    b1, o1, r1 = pitch()
    check('a Note turn while the sample plays: its pitch at once (the voice\'s base and rate)',
          n_new is not None and b1 == n_new * 100 - 6000 and b1 != b0 and o1 == o0 and r0 > 0
          and abs(r1 / r0 - 2 ** ((b1 - b0) / 1200)) < 1e-3, f'base {b0} -> {b1} offset {o0} -> {o1} rate {r0} -> {r1}')
    s.knob(1, 5, after_ms=150)                       # again in the same note: the Note target's value is unchanged,
    n2 = d.param(0, 0, 6)                            # so stock's setter would not mark it (mod.c TG_DIRTY)
    b3, o3, r3 = pitch()
    check('a second Note turn in the same note: its pitch at once too',
          n2 is not None and b3 == n2 * 100 - 6000 and b3 != b1 and o3 == o0
          and abs(r3 / r1 - 2 ** ((b3 - b1) / 1200)) < 1e-3, f'base {b1} -> {b3} rate {r1} -> {r3}')
    n_new, r1 = n2, r3
    s.run_ms(2200)                                   # the pattern again: step 1's trig, now that note
    b2, o2, r2 = pitch()
    check('the next note: that pitch, nothing left over', o2 == o0 and b2 == n_new * 100 - 6000 and abs(r2 - r1) < 1e-3 * r1,
          f'base {b2} offset {o2} rate {r2} vs {r1}')
    # a track with its own scale (Scale Filter on): a live Note lands where the sequencer plays it (scale.c
    # cfw_scale_track), not on the project's scale (Chromatic). The step's Note is written out of the scale directly (a
    # knob's entry would snap it first), then mod.c's part of the edit hook runs
    from vdev_scale import TSC
    name = vp.profile['name']
    k66, play = name.endswith('k66'), 'play-1.6.0' in name
    names_at = 0x9f704 if k66 else 0x600c4df0 if play else 0x6007a828   # fw_scale_names / masks (as vdev_scale)
    masks_at = 0xac838 if k66 else 0x600d1f24 if play else 0x6008890c
    app = 0x1fff44a8 if k66 else 0x2000aa68 if play else 0x20018c18
    proj = vp.r32(app + (0x2e60 if play else 0x4430))
    names = [bytes(vp.mu.mem_read(vp.r32(names_at + 4 * i), 24)).split(b'\0')[0].lower() for i in range(39)]
    major = next(i for i, nm in enumerate(names) if nm.startswith(b'major'))
    mask, root = struct.unpack('<H', bytes(vp.mu.mem_read(masks_at + 2 * major, 2)))[0], vp.r32(proj + 0x1e8)
    vp.mu.mem_write(vp.call_fn(sym_save) + TSC, bytes([major + 1]))      # track 1: Major
    vp.mu.mem_write(proj + 0x1f8, b'\1')                                  # Scale Filter on

    def in_major(n):
        return mask >> ((n - root) % 12) & 1
    n_out = next(n for n in range(61, 72) if not in_major(n))
    want = next(n for n in range(n_out, n_out + 12) if in_major(n))
    st = d.step(0, 0)
    vp.call_fn(d.vfn(st, 0x10), st, 6, n_out)
    vp.call_fn(link_symbol(a.ppf, 'cfw_mod_knob'), app, 6)
    b3, _, _ = pitch()
    check('a live Note on a track with its own scale: snapped as it plays (Major)', b3 == want * 100 - 6000,
          f'note {n_out} -> base {b3}, want {want} ({(want - 60) * 100})')
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)

    # --- 4. the settings file --------------------------------------------------------------------
    d = boot()
    s, vp = d.s, d.vp
    p = vp.call_fn(sym_save)
    # a saved project keeps a settings file (a new, never saved one has the folder "/" and keeps none: mod.c)
    proj0 = vp.r32(vp.profile['app'] + boards.of(vp).APP_PATMGR)
    vp.mu.mem_write(proj0 + 0xe4, b'/Projects\0')
    s.knob(12, 1, after_ms=200)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(BTN_TOP, after_ms=100)                     # SUSTAIN picked (the control rules)
    s.turn(7, after_ms=100)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(2500)
    proj = vp.r32(vp.profile['app'] + boards.of(vp).APP_PATMGR)
    name = bytes(vp.mu.mem_read(proj + 0x2c, 32)).split(b'\0')[0].decode()
    names = f'project {name!r}'
    data = sdcard.read_file(vp.card.path, '/Projects/cfwMod.' + name)
    check('settings file written', data is not None and len(data) == SAVE_SIZE and data[O_SUS] == 7, f'{names}')
    # the card failing as the settings are written (disk_write answers RES_ERROR): saved again once it works
    wa = vp.profile['disk_write'] & ~1
    good = vp.addr_hooks[wa]

    def bad_write(vp):
        vp.mu.reg_write(A.UC_ARM_REG_R0, 1)
        vp.mu.reg_write(A.UC_ARM_REG_PC, vp.mu.reg_read(A.UC_ARM_REG_LR))
    vp.addr_hooks[wa] = bad_write
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.turn(1, after_ms=100)                          # SUSTAIN 8
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(2500)
    vp.addr_hooks[wa] = good
    s.run_ms(2500)
    data = sdcard.read_file(vp.card.path, '/Projects/cfwMod.' + name)
    check('a settings write the card failed: saved again once the card works', data is not None and
          len(data) == SAVE_SIZE and data[O_SUS] == 8, f'{names} {data and data[O_SUS]}')
    vp.inputs.button(BTN_SHIFT, 0)                   # (SUSTAIN 7 again: the checks below compare with it)
    s.run_ms(60)
    s.turn(-1, after_ms=100)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(2500)
    # Save As vs Open: stock's last file operation (project + 0x18: Open 0, Save 1) with the name rewritten as stock does
    # (a zero-padding copy: our mark in its last byte gone)
    def as_stock(nm, op):
        vp.mu.mem_write(proj + 0x2c, nm.encode().ljust(32, b'\0'))
        vp.w32(proj + 0x18, op)
        s.run_ms(2500)
        sv, _ = save_bytes(d)
        f = sdcard.read_file(vp.card.path, '/Projects/cfwMod.' + nm)
        return sv[O_SUS], f[O_SUS] if f is not None and len(f) == SAVE_SIZE else None
    got = as_stock('SaveAsB', 1)
    check('Save As: the settings go with it, written under the new name', got == (7, 7), str(got))
    got = as_stock('OpenNone', 0)
    check('Open of a project without a settings file: everything off', got[0] == 0, str(got))
    got = as_stock('SaveAsB', 0)
    check('Open of a project with one: its settings', got[0] == 7, str(got))
    as_stock('OpenNone', 0)
    got = as_stock('SaveAsB', 1)
    check('Save As onto a name that has a file: the current settings, written over it', got == (0, 0), str(got))

    # --- 4b. settings files of older FreePlay versions (mod.c widen; the two-LFO file widened in load()): booted with
    # them on the card (written behind a running device, stock's FatFs could miss them), each opens with its values,
    # what it lacks is zero, and it is written back in the current format
    import stage
    tmpl = bytearray(data)
    tmpl[O_SUS + 1] = 33                                         # track 2's Sustain
    tmpl[O_AMT] = 25                                             # LFO 1 -> track 1, target 0
    tmpl[O_AMT + 112 + 2 * 14 + 3] = 0xf6                        # LFO 2 -> track 3, target 3: -10
    OLD = {'Old13': (0x4d4f463d, 2368), 'Old12': (0x4d4f463c, 1344), 'Old11': (0x4d4f463b, 1332), 'Old10': (0x4d4f463a, 0x28c), 'Old9': (0x4d4f4639, 0x24c), 'Old8': (0x4d4f4638, 0x23c),
           'Old7': (0x4d4f4637, 0x22c), 'Old6': (0x4d4f4636, 0x21c), 'Old4': (0x4d4f4635, 500), 'Old2': (0x4d4f4634, 260)}
    OLD['Cur'] = (struct.unpack('<I', bytes(data[:4]))[0], SAVE_SIZE)  # a current file: its cut lists open as saved
    tmpl[O_CUT + 2 * 128:O_CUT + 2 * 128 + 6] = struct.pack('<3H', 3, 1000, 20000)   # (track 3: 3 slices)
    files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
    for nm, (m, n) in OLD.items():                               # (the two-LFO file: Sustain / Release / 2 LFOs, 2 amounts)
        body = bytes(tmpl[4:n]) if nm != 'Old2' else bytes(tmpl[4:36]) + bytes(tmpl[O_AMT:O_AMT + 224])
        files['/Projects/cfwMod.' + nm] = struct.pack('<I', m) + body
    oldw = os.path.join(work, 'old')
    os.makedirs(oldw, exist_ok=True)
    os.environ['VPLAY_DIR'] = oldw
    osnap = os.path.join(oldw, os.path.basename(a.ppf) + '.old.snap')
    stage.stage(a.ppf, None, osnap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
    d = Device(a.ppf, osnap)
    s, vp = d.s, d.vp
    s.run_ms(max(8000, 32000 - vp.ms))                           # (past the boot's workspace window, WS_BOOT_MS 30 s, by the
                                                                 # device's clock: a loaded machine's staging stops early)
    proj = vp.r32(vp.profile['app'] + boards.of(vp).APP_PATMGR)
    vp.mu.mem_write(proj + 0xe4, b'/Projects\0')
    for nm, (m, n) in OLD.items():                               # Open each (stock's last file operation 0)
        vp.mu.mem_write(proj + 0x2c, nm.encode().ljust(32, b'\0'))
        vp.w32(proj + 0x18, 0)
        s.run_ms(2500)
        sv, _ = save_bytes(d)
        f = sdcard.read_file(vp.card.path, '/Projects/cfwMod.' + nm)
        kept = sv[O_SUS:O_SUS + 16] == tmpl[O_SUS:O_SUS + 16] and sv[O_AMT] == 25 and sv[O_AMT + 112 + 31] == 0xf6
        if nm == 'Old2':                                         # (LFO 3 / 4 a new project's; their amounts none)
            kept = kept and sv[20:36] == tmpl[20:36] and not any(sv[O_AMT + 224:O_AMT + 448])
        else:
            kept = kept and sv[20:n] == tmpl[20:n] and not any(sv[n:])
        check(f'settings file {nm} ({n} bytes): its values, the rest zero, rewritten in the current format',
              kept and f is not None and len(f) == SAVE_SIZE and f[:4] == data[:4],
              f'kept {kept} sus {list(sv[O_SUS:O_SUS + 3])} amt {sv[O_AMT]} {sv[O_AMT + 143]} file {len(f) if f else None}')
    os.environ['VPLAY_DIR'] = work

    # --- 5. Menu > LFO ----------------------------------------------------------------------------
    SEL_COL = 19
    F, P = 4, 1                                      # Filter, Pan in the table

    def open_lfo(d):
        d.s.tap(BTN_CLICK, after_ms=500)
        d.s.turn(-64, after_ms=300)
        d.s.turn(2, after_ms=200)                    # File, Samples, LFO
        d.s.tap(BTN_CLICK, after_ms=600)

    def amt(sv, l, t, i):
        return struct.unpack('b', sv[O_AMT + l * 112 + t * 14 + i:O_AMT + l * 112 + t * 14 + i + 1])[0]

    def sel_pad(row):
        s.pad(row, SEL_COL, hold_ms=40, after_ms=150)

    def map_hold(after):                             # hold Map, run after(), let go
        vp.inputs.button(BTN_BOT, 0)
        s.run_ms(80)
        vp.inputs.button(BTN_BOT, 2)
        s.run_ms(80)
        after()
        vp.inputs.button(BTN_BOT, 1)
        s.run_ms(200)

    d = boot()
    s, vp = d.s, d.vp
    sel_pad(2)                                       # track 3 selected with its select pad, before the panel
    open_lfo(d)
    check('Menu > LFO: panel with the tiles LFO 1 / MAP', d.tiles() == ['LFO 1', 'MAP'] and d.menu_is_open(), str(d.tiles()))
    s.shot(os.path.join(out, 'mod_5_lfo1.png'))
    sv, p = save_bytes(d)
    d0 = sv[O_LFO + 4]
    s.turn(2, after_ms=120)                          # Rate -> Shape -> Depth
    s.tap(BTN_CLICK, after_ms=120)                   # take it
    s.turn(-30, after_ms=120)
    s.tap(BTN_CLICK, after_ms=120)                   # let go
    s.turn(-1, after_ms=120)                         # back to Shape
    sv, _ = save_bytes(d)
    check('taken: the encoder changes Depth', sv[O_LFO + 4] == d0 - 30, f'{sv[O_LFO + 4]} {d0}')
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.turn(2, after_ms=120)                          # Shape +2 directly
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(60)
    sv, _ = save_bytes(d)
    check('Shift + encoder changes the highlighted cell', sv[O_LFO] == 2, str(sv[O_LFO]))
    s.tap(BTN_TOP, after_ms=200)
    check('top key: LFO 2', d.tiles() == ['LFO 2', 'MAP'], str(d.tiles()))
    s.shot(os.path.join(out, 'mod_5_lfo2.png'))
    vp.inputs.button(BTN_SHIFT, 0)                   # Shift + top key: back to LFO 1 (four LFOs since 2026-11-20)
    s.run_ms(40)
    s.tap(BTN_TOP, after_ms=200)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(60)
    a0 = vp.call_fn(sym_out, 0)
    s.run_ms(400)
    a1 = vp.call_fn(sym_out, 0)
    check('the LFO moves with nothing playing (for the scope)', a0 != a1, f'{a0} {a1}')

    # the select pad of the track being edited blinks blue; the others don't
    leds = []

    def led_hit(vp):
        r = vp.mu.reg_read
        if r(A.UC_ARM_REG_R1) % 20 == SEL_COL:
            leds.append((r(A.UC_ARM_REG_R1) // 20, bytes(vp.mu.mem_read(r(A.UC_ARM_REG_R2), 3)) if r(A.UC_ARM_REG_R2) else b''))
    vp.hook_addr(boards.of(vp).code('fw_led_set'), led_hit)
    s.run_ms(1100)
    blue = b'\x00\x28\xc0'
    on = [x for x in leds if x[1] == blue]
    check('the select pad of track 3 blinks blue', len(on) >= 2 and {x[0] for x in on} == {2} and any(x[0] == 2 and x[1] != blue for x in leds), str(leds[:10]))
    leds.clear()
    s.pad(5, SEL_COL, hold_ms=40, after_ms=700)      # track 6
    s.pad(2, SEL_COL, hold_ms=40, after_ms=100)      # and back to track 3
    check('another track: its pad blinks instead', any(x == (5, blue) for x in leds), str(leds[:10]))

    # --- 6. pick a track, then map: hold Map, touch or turn a knob ------------------------------------
    map_hold(lambda: s.touch(11, hold_ms=120, after_ms=150))
    sv, _ = save_bytes(d)
    check('a track selected before the panel is the one edited (track 3)', amt(sv, 0, 2, F) == 50 and amt(sv, 0, 0, F) == 0,
          f'{amt(sv, 0, 2, F)} {amt(sv, 0, 0, F)}')
    map_hold(lambda: s.touch(11, hold_ms=120, after_ms=150))
    sv, _ = save_bytes(d)
    check('Map held, touch a mapped knob and let go: freed', amt(sv, 0, 2, F) == 0, str(amt(sv, 0, 2, F)))
    sel_pad(0)                                       # track 1
    vp.inputs.button(BTN_BOT, 0)
    s.run_ms(80)
    vp.inputs.button(BTN_BOT, 2)
    s.run_ms(80)
    s.shot(os.path.join(out, 'mod_6_held.png'))
    vp.eve.cmd_log.clear()
    s.touch(11, hold_ms=120, after_ms=200)
    sv, p = save_bytes(d)
    check('Map held + touch the Filter knob: track 1 Filter, amount 50', amt(sv, 0, 0, F) == 50, str(amt(sv, 0, 0, F)))
    check('it says so', 'Filter: LFO 1' in d.texts(), str(d.texts()[:6]))
    s.knob(11, 20, after_ms=200)
    sv, _ = save_bytes(d)
    check('the knob goes on setting the amount', amt(sv, 0, 0, F) == 70, str(amt(sv, 0, 0, F)))
    s.shot(os.path.join(out, 'mod_6_held_filter.png'))
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.knob(11, 3, after_ms=200)                      # a slight turn, with Shift: its second parameter
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(60)
    sv, _ = save_bytes(d)
    check('Map + Shift + turn: Resonance, the knob\'s second parameter', amt(sv, 0, 0, 5) == 50 and amt(sv, 0, 0, F) == 70,
          f'{amt(sv, 0, 0, 5)} {amt(sv, 0, 0, F)}')
    s.knob(5, 1, after_ms=150)                       # Tempo: not a target
    sv2, _ = save_bytes(d)
    check('a knob with no target maps nothing', sv2[O_AMT:] == sv[O_AMT:])
    vp.inputs.button(BTN_BOT, 1)
    s.run_ms(200)
    check('Map used as a shortcut: the view stays', d.tiles() == ['LFO 1', 'MAP'], str(d.tiles()))
    vp.mu.mem_write(p + O_AMT + 5, bytes([0]))       # Resonance off again

    # a tap on Map: the Matrix. The knobs are its own, the encoder does nothing
    s.tap(BTN_BOT, after_ms=250)
    check('a tap on Map opens the Matrix (the whole screen: no key tiles)', view(d) == 1 and d.tiles() == [], str(d.tiles()))
    before = save_bytes(d)[0]
    s.turn(5, after_ms=150)
    check('Matrix: turning only moves between the cells', save_bytes(d)[0] == before)
    s.tap(BTN_CLICK, after_ms=120)                   # cell 5 (Pan) taken
    s.turn(7, after_ms=120)
    s.tap(BTN_CLICK, after_ms=120)                   # let go
    s.turn(1, after_ms=120)                          # moves on: Volume, unchanged
    sv, _ = save_bytes(d)
    check('Matrix: click, turn, click sets the cell with the encoder', amt(sv, 0, 0, P) == 7 and amt(sv, 0, 0, 0) == 0, f'{amt(sv, 0, 0, P)} {amt(sv, 0, 0, 0)}')
    s.turn(-1, after_ms=120)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(BTN_CLICK, after_ms=120)                   # Shift + click: back to 0
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(60)
    sv, _ = save_bytes(d)
    check('Matrix: Shift + click clears the cell', amt(sv, 0, 0, P) == 0, str(amt(sv, 0, 0, P)))
    s.shot(os.path.join(out, 'mod_6_matrix.png'))
    # the request: LFO 1 on track 1's Filter and track 3's Pan
    sel_pad(2)                                       # track 3
    s.knob(5, -30, after_ms=150)                     # knob 5: Pan
    sv, _ = save_bytes(d)
    check('LFO 1: track 1 Filter and track 3 Pan at once, each only there',
          amt(sv, 0, 0, F) == 70 and amt(sv, 0, 2, P) == -30 and amt(sv, 0, 2, F) == 0 and amt(sv, 0, 0, P) == 0,
          f'{amt(sv, 0, 0, F)} {amt(sv, 0, 2, P)} {amt(sv, 0, 2, F)} {amt(sv, 0, 0, P)}')
    s.shot(os.path.join(out, 'mod_6_matrix_t3.png'))
    # LFO 2 on the same parameter of another track: in the Matrix an LFO is picked by tapping its block on the pads
    s.pad(2, 0, hold_ms=40, after_ms=200)            # LFO 2's block
    s.knob(11, 40, after_ms=150)                     # LFO 2, track 3, Filter
    s.pad(0, 0, hold_ms=40, after_ms=200)            # LFO 1's block
    sv, _ = save_bytes(d)
    check('LFO 2 can have track 3 Filter as well', amt(sv, 1, 2, F) == 40 and amt(sv, 0, 0, F) == 70, f'{amt(sv, 1, 2, F)} {amt(sv, 0, 0, F)}')
    # several tracks: hold one select pad, tap another
    vp.inputs.pad(3, SEL_COL, 0)
    s.run_ms(80)
    s.pad(4, SEL_COL, hold_ms=40, after_ms=100)
    s.knob(1, 12, after_ms=150)                      # knob 1: Note
    vp.inputs.pad(3, SEL_COL, 1)
    s.run_ms(80)
    sv, _ = save_bytes(d)
    check('hold a select pad, tap another: the knob sets both', amt(sv, 0, 3, 2) == 12 and amt(sv, 0, 4, 2) == 12 and amt(sv, 0, 2, 2) == 0,
          f'{amt(sv, 0, 3, 2)} {amt(sv, 0, 4, 2)} {amt(sv, 0, 2, 2)}')
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    sel_pad(0)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(60)
    s.knob(6, 9, after_ms=150)                       # knob 6: Volume
    sv, _ = save_bytes(d)
    check('Shift + select pad: all tracks', all(amt(sv, 0, t, 0) == 9 for t in range(8)), str([amt(sv, 0, t, 0) for t in range(8)]))
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(60)
    s.tap(BTN_CLICK, after_ms=150)                   # Shift + click: the cell touched last (Volume) back to 0, all tracks
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(60)
    sv, _ = save_bytes(d)
    check('Matrix: click clears the cell touched last', all(amt(sv, 0, t, 0) == 0 for t in range(8)) and amt(sv, 0, 3, 2) == 12,
          str([amt(sv, 0, t, 0) for t in range(8)]))
    sel_pad(0)
    # the fader (pad column 16): a destination pad patches the LFO shown there (50 %) and selects that route; a fader pad
    # sets its amount (rows +50 .. -50); the column shows it as a bar from the middle in the LFO's colour
    fader = {}

    def fader_hit(vp):
        r = vp.mu.reg_read
        if r(A.UC_ARM_REG_R1) % 20 == 15 and r(A.UC_ARM_REG_R2):
            fader[r(A.UC_ARM_REG_R1) // 20] = bytes(vp.mu.mem_read(r(A.UC_ARM_REG_R2), 3))
    vp.hook_addr(boards.of(vp).code('fw_led_set'), fader_hit)
    s.pad(2, 7, hold_ms=40, after_ms=200)            # Volume's block (knob 6), LFO 1's corner
    a_tap = amt(save_bytes(d)[0], 0, 0, 0)
    s.pad(1, 15, hold_ms=40, after_ms=400)           # the fader's second pad: +36
    a_fad = amt(save_bytes(d)[0], 0, 0, 0)
    br, dm = b'\xff\x50\x00', b'\x30\x0e\x00'     # LFO 1 bright / dim (lfoui.c mx_bright / mx_dim)
    bar = [fader.get(r) for r in range(8)]
    check('Matrix fader: a destination tap patches it (50), a fader pad sets 36, the bar lit from +8 to +36',
          a_tap == 50 and a_fad == 36 and bar == [dm, br, br, br, dm, dm, dm, dm], f'{a_tap} {a_fad} {bar}')
    s.pad(2, 7, hold_ms=40, after_ms=200)            # the block again: unpatched
    check('... a second tap unpatches it', amt(save_bytes(d)[0], 0, 0, 0) == 0, str(amt(save_bytes(d)[0], 0, 0, 0)))
    tempo0 = bytes(vp.mu.mem_read(vp.r32(vp.profile['app'] + boards.of(vp).APP_PATMGR) + boards.of(vp).PROJ_TEMPO, 4))
    s.knob(0, 10, after_ms=150)                      # knob 0: Microtune, not Master
    r0 = save_bytes(d)[0][O_LFO + 2]
    s.knob(14, 4, after_ms=150)                      # knob 14: the LFO's Rate
    sv, _ = save_bytes(d)
    check('every knob sets its own cell', amt(sv, 0, 0, 3) == 10 and sv[O_LFO + 2] == r0 + 4, f'{amt(sv, 0, 0, 3)} {sv[O_LFO + 2]} {r0}')
    tempo1 = bytes(vp.mu.mem_read(vp.r32(vp.profile['app'] + boards.of(vp).APP_PATMGR) + boards.of(vp).PROJ_TEMPO, 4))
    check('the knobs\' regular functions stay out of it (Tempo unchanged)', tempo0 == tempo1)
    check('the panel stays up', view(d) == 1 and d.menu_is_open(), str(view(d)))
    s.shot(os.path.join(out, 'mod_6_matrix_set.png'))
    vp.mu.mem_write(p + O_AMT, bytes(4 * 112))       # clean up for the sound checks
    s.tap(BTN_BACK, after_ms=200)                    # the LFO view again (Back, since 2026-11-20)
    check('Back: back to the LFO view', view(d) == 0 and d.tiles() == ['LFO 1', 'MAP'], str(d.tiles()))
    s.shot(os.path.join(out, 'mod_6_lfo_after.png'))
    # what it does: a sine, track 1's Filter and track 3's Pan
    vp.mu.mem_write(p + O_LFO, bytes([0, 0, 40, 5, 100, 0, 0, 0]))  # Sine, free, 1.6 Hz
    vp.mu.mem_write(p + O_AMT + 0 * 14 + F, bytes([100]))
    vp.mu.mem_write(p + O_AMT + 2 * 14 + P, bytes([100]))
    s.pad(1, 2, hold_ms=40, after_ms=100)            # trigs on tracks 2 and 3 as well
    s.pad(2, 2, hold_ms=40, after_ms=100)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=300)

    def s16(a):
        return struct.unpack('<h', bytes(vp.mu.mem_read(a + 2, 2)))[0]
    c3 = ctx(d, 2)
    mix, slot = vp.r32(c3 + 4), vp.r32(c3 + 8)
    tg, tg3 = target(d, 1), target(d, 1, 2)
    pan3 = vp.call_fn(vp.r32(vp.r32(mix) + 0x10), mix, slot, 1)
    pan1 = vp.call_fn(vp.r32(vp.r32(mix) + 0x10), mix, vp.r32(ctx(d, 0) + 8), 1)
    vals, f3, p3, p1 = [], [], [], []
    for _ in range(40):
        s.run_ms(30)
        vals.append(s16(tg))
        f3.append(s16(tg3))
        p3.append(s16(pan3))
        p1.append(s16(pan1))
    print('filter values', vals[:12], flush=True)
    check('track 1 Filter swings both ways', max(vals) > 2500 and min(vals) < -2500, f'{min(vals)} {max(vals)}')
    check('track 3 Pan swings both ways', max(p3) > 2500 and min(p3) < -2500, f'{min(p3)} {max(p3)}')
    check('track 3 Filter and track 1 Pan stay', set(f3) == {0} and set(p1) == {0}, f'{set(f3)} {set(p1)}')
    s.shot(os.path.join(out, 'mod_6_live.png'))
    vp.mu.mem_write(p + O_AMT + F, bytes([0]))       # unmapped
    s.run_ms(100)
    check('unmapped: the base value is back', s16(tg) == 0, str(s16(tg)))
    # Sample Start mapped: read at note on
    vp.mu.mem_write(p + O_AMT + 10, bytes([100]))
    vp.mu.mem_write(p + O_LFO, bytes([0, 0, 22, 5, 100, 0, 0, 0]))
    inst = vp.r32(ctx(d))
    rd = inst + 0xd8
    starts = set()
    for _ in range(206):                             # every 97 ms over ~20 s: ten notes, about half of them with the LFO
                                                     # below zero (Start clamps at 0), the rest at different places
        s.run_ms(97)
        starts.add(vp.r32(rd + boards.of(vp).RD_START))
    sv2, _ = save_bytes(d)
    print('debug Start amounts by LFO', [amt(sv2, l, 0, 10) for l in range(4)], 'shapes', [sv2[O_LFO + 8 * l] for l in range(4)],
          'outs', [vp.call_fn(sym_out, l) for l in range(4)], flush=True)
    check('Sample Start mapped: notes start at different places', len(starts) >= 3, str(starts))
    vp.mu.mem_write(p + O_AMT + 10, bytes([0]))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=100)
    # --- 7. leave ------------------------------------------------------------------------------------
    s.tap(BTN_BACK, after_ms=500)
    s.shot(os.path.join(out, 'mod_7_back.png'))
    check('Back leaves the LFO panel: no key tiles over the menu list', d.tiles() == [] and d.menu_is_open(), str(d.tiles()))
    # Menu > Matrix, right under LFO; Back leaves it for the menu
    s.turn(1, after_ms=200)
    s.tap(BTN_CLICK, after_ms=600)
    check('Menu > Matrix: opens the Matrix', view(d) == 1 and d.tiles() == [], str(d.tiles()))
    s.tap(BTN_BACK, after_ms=500)
    check('Back leaves the Matrix for the menu', d.tiles() == [] and d.menu_is_open(), str(d.tiles()))
    leds.clear()
    s.run_ms(800)
    check('out of the panel the select pads stop blinking', not any(x[1] == blue for x in leds), str(leds[:8]))

    # --- 7b. a parameter an LFO moves is seen moving on its knob page ------------------------------------
    d = boot()
    s, vp = d.s, d.vp
    _, p = save_bytes(d)
    vp.mu.mem_write(p + O_LFO, bytes([0, 0, 40, 5, 100, 0, 0, 0]))   # Sine, 1.6 Hz
    s.tap(BTN_PLAY, hold_ms=40, after_ms=200)
    s.knob(11, 1, after_ms=300)                      # the Filter page; nothing mapped: still
    c0 = strip_vertices(vp.eve.last_dl or b'')
    s.run_ms(300)
    check('Filter page, no LFO: the curve is still', strip_vertices(vp.eve.last_dl or b'') == c0)
    vp.mu.mem_write(p + O_AMT + F, bytes([80]))      # LFO 1, track 1, Filter
    frames = []
    for _ in range(6):
        s.run_ms(120)
        frames.append(strip_vertices(vp.eve.last_dl or b''))
    check('with an LFO on track 1 Filter the curve moves', len({tuple(f) for f in frames}) >= 4, str(len({tuple(f) for f in frames})))
    vp.eve.cmd_log.clear()
    s.run_ms(100)
    check('the row says which LFO (LFO1)', 'LFO1' in d.texts(), str(d.texts()[-6:]))
    s.shot(os.path.join(out, 'mod_7b_filter.png'))
    vp.mu.mem_write(p + O_AMT + F, bytes([0]))
    vp.mu.mem_write(p + O_AMT + 9, bytes([80]))      # Reverb
    s.knob(3, 1, after_ms=300)
    bars = []
    for _ in range(6):
        s.run_ms(120)
        bars.append(bytes(vp.eve.last_dl or b'')[:4096])
    check('Reverb page with an LFO: its bar moves', len(set(bars)) >= 3, str(len(set(bars))))
    s.shot(os.path.join(out, 'mod_7b_reverb.png'))
    vp.mu.mem_write(p + O_AMT + 9, bytes([0]))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=200)

    # --- 8. CC presets: MIDI > CC Mapping > Jack Channel 1 ---------------------------------------------
    d = boot()
    s, vp = d.s, d.vp
    proj = vp.r32(vp.profile['app'] + boards.of(vp).APP_PATMGR)

    def cc(ch=0):
        return list(vp.mu.mem_read(proj + 0x201 + ch * 8, 8))

    def open_channel(ch=0):
        s.tap(BTN_CLICK, after_ms=500)                 # Menu
        s.turn(-64, after_ms=200)
        s.turn(MIDI_ROW[vp.profile['name']], after_ms=200)
        s.tap(BTN_CLICK, after_ms=400)                 # MIDI
        s.turn(-64, after_ms=200)
        s.tap(BTN_CLICK, after_ms=400)                 # CC Mapping
        s.turn(-64, after_ms=200)
        s.turn(ch, after_ms=200)
        s.tap(BTN_CLICK, after_ms=400)                 # the channel

    before = cc()
    open_channel()
    s.shot(os.path.join(out, 'mod_8_cc_rows.png'))
    s.turn(-64, after_ms=150)
    s.tap(BTN_CLICK, after_ms=150)                     # the stock row: its value
    s.turn(3, after_ms=150)
    s.tap(BTN_BACK, after_ms=200)
    changed = cc()
    check('the stock row edits project + 0x201: first of the 8', changed[0] != before[0] and changed[1:] == before[1:], f'{before} {changed}')
    # 8 CC rows, stock's "Set values for Polyend Tracker", then Load Preset, Save Preset
    s.turn(-64, after_ms=150)
    s.turn(9, after_ms=150)
    vp.eve.cmd_log.clear()
    s.tap(BTN_CLICK, after_ms=500)
    check('Load Preset lists the synths', 'Korg minilogue xd' in d.texts(), str(d.texts()[-8:]))
    s.shot(os.path.join(out, 'mod_8_cc_list.png'))
    s.turn(15, after_ms=200)                           # Sequential Prophet-6, the 16th
    vp.eve.cmd_log.clear()
    s.tap(BTN_CLICK, after_ms=300)
    check('Prophet-6 loaded', cc() == [102, 103, 43, 44, 51, 47, 9, 106], str(cc()))
    check('toast', 'Loaded Sequential Prophet-6' in d.texts(), str(d.texts()[:6]))
    # Save Preset, User 3
    s.turn(-64, after_ms=150)
    s.turn(10, after_ms=150)
    s.tap(BTN_CLICK, after_ms=400)
    s.turn(2, after_ms=150)
    s.tap(BTN_CLICK, after_ms=500)
    data = sdcard.read_file(vp.card.path, '/Projects/cfwCC')
    check('Save Preset: User 3 in /Projects/cfwCC', data is not None and data[4] == 4 and list(data[8 + 16:8 + 24]) == [102, 103, 43, 44, 51, 47, 9, 106],
          str(data[:32] if data else None))
    # a synth with slots it leaves alone: TB-03 keeps slots 3 and 5. The list now starts with User 3
    s.turn(-64, after_ms=150)
    s.turn(9, after_ms=150)
    s.tap(BTN_CLICK, after_ms=400)
    s.turn(-64, after_ms=200)
    s.turn(31, after_ms=200)                           # the 31st synth, after User 3
    vp.eve.cmd_log.clear()
    s.tap(BTN_CLICK, after_ms=300)
    check('TB-03 leaves the slots it has no control for', cc() == [74, 71, 43, 75, 51, 19, 17, 18], str(cc()))
    s.turn(-64, after_ms=150)
    s.turn(9, after_ms=150)
    s.tap(BTN_CLICK, after_ms=400)
    s.turn(-64, after_ms=200)
    s.tap(BTN_CLICK, after_ms=500)                     # first row: User 3
    check('Load Preset: the saved one comes first and loads', cc() == [102, 103, 43, 44, 51, 47, 9, 106], str(cc()))

    print(f'{sum(results)}/{len(results)} passed; screenshots in {out}')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
