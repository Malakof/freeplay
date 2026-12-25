#!/usr/bin/env python3
"""J2. Exercise Randomize and the ARP editor on any virtual Play. Pass the built .ppf."""
import hashlib
import os
from pathlib import Path
import struct
import sys
from vdev_midifx import Device, boot_snapshot, BTN_SHIFT, BTN_TOP, BTN_CLICK, BTN_BACK
from vdev_sliceview import link_symbol
from vdev_scale import TSC, NAMES
from unicorn.arm_const import UC_ARM_REG_SP


def run(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    snap = str(work / f'{Path(ppf).name}.{sha[:10]}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    profile = vp.profile['name']
    print(profile, sha)
    widget = {'playplus-1.3.0': 0x2001dc78, 'play-1.6.0-rt': 0x2000e49c, 'play-1.6.0-k66': 0x20001f30}[profile]
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    rnd, pv, pairs = d.ctrl + 0x160, vp.r32(d.sel + 0x5c), vp.r32(d.sel + 4)
    results = []

    def check(label, ok, detail=None):
        results.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + label, '' if ok else detail, flush=True)

    def title(name):
        text = bytes(vp.mu.mem_read(widget + 0x21, 33)).split(b'\0')[0]
        check('panel selects ' + name, text == name.encode(), text)
        s.shot(str(work / (name.lower().replace(' ', '-') + '.png')))

    def shift(on):
        vp.inputs.button(BTN_SHIFT, 0 if on else 1)
        s.run_ms(80)

    def amount(value):
        vp.mu.mem_write(rnd + 0x30, struct.pack('<f', value))

    def preview(t, c, param):
        st = d.step(t, c)
        val = d.param(t, c, param)
        vp.w32((vp.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        return vp.call_fn(vp.r32(vp.r32(rnd)), rnd, st, param, val)

    def put(t, c, param, value):
        st = d.step(t, c)
        vp.call_fn(d.vfn(st, 0x10), st, param, value)

    def select(entries):
        vp.mu.mem_write(pairs, b''.join(bytes([t, c]) for t, c in entries))
        vp.w32(pairs + 0x800, len(entries))

    s.run_ms(300)
    shift(True)
    s.tap(2, after_ms=150)
    shift(False)
    s.pad(0, 0, hold_ms=40, after_ms=130)
    vp.inputs.pad(0, 0, 0)
    s.run_ms(100)
    s.knob(2, -40, after_ms=250)
    vp.inputs.pad(0, 0, 1)
    s.run_ms(200)
    s.pad(0, 19, hold_ms=40, after_ms=200)
    s.touch(9)
    s.run_ms(350)
    s.tap(3, after_ms=200)
    s.knob(9, 40, after_ms=250)
    s.knob(9, -1, after_ms=320)
    title('Note Length')
    tracks = (8, 9)
    cells = [(t, c) for t in tracks for c in range(8)]
    selected = cells + [(0, 0)]  # even a stray sample step must never change Pan
    for t, c in selected:
        st = d.step(t, c)
        vp.call_fn(d.vfn(st, 8), st, 1)
        put(t, c, 6, [12, 127, 60, 67, 64, 72, 0, 60][c])
        put(t, c, 1, [1, 3840, 240, 240, 240, 240, 240, 240][c] if t else 700)
        if c == 7:
            addr = st + 0x29
            vp.mu.mem_write(addr, bytes([vp.mu.mem_read(addr, 1)[0] | 16]))
    select(selected)
    lens = [d.param(t, c, 1) for t, c in selected]
    notes = [d.param(t, c, 6) for t, c in selected]
    vp.w32(rnd + 0x10, 78)
    amount(0)
    check('0 percent keeps all durations', [preview(t, c, 1) for t, c in selected] == lens)
    amount(1)
    lengths = [preview(t, c, 1) for t, c in selected]
    check('durations use -60 to +480 ticks inside playable limits', lengths != lens and
          all(1 <= a <= 3840 and -60 <= a-b <= 480 for a, b in zip(lengths, lens)), lengths)
    check('No Note, lock trigs and sample Pan untouched',
          all(lengths[i] == lens[i] for i in [6, 7, 14, 15, 16]), lengths)
    amount(0.5)
    half = [preview(t, c, 1) for t, c in selected]
    check('50 percent halves each signed draw away from the bounds',
          all(half[i] - 240 == int((lengths[i] - 240) / 2) for i in [2, 3, 4, 5, 10, 11, 12, 13]), half)
    amount(1)
    vp.call_fn(apply, rnd, pv)
    check('Apply keeps pitches and writes exactly the length preview',
          [d.param(t, c, 1) for t, c in selected] == lengths and [d.param(t, c, 6) for t, c in selected] == notes)
    s.knob(9, -1, after_ms=320)
    title('In Scale')
    save = vp.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    major = next(i for i in range(39) if bytes(vp.mu.mem_read(vp.r32(NAMES + 4*i), 5)).lower() == b'major')
    vp.mu.mem_write(save + TSC + 8, bytes([major+1, major+1]))
    vp.mu.mem_write(save + TSC + 24, bytes([1, 2]))
    select(cells)
    amount(1)
    values = [preview(t, c, 6) for t, c in cells]
    for t in tracks:
        actual = values[(t-8)*8:(t-7)*8]
        check(f'track {t+1} chooses another scale tone within an octave',
              all(12 <= n <= 127 and 0 < abs(n - notes[c]) <= 12 and
                  (n - (t-8)) % 12 in (0, 2, 4, 5, 7, 9, 11) for c, n in enumerate(actual[:6])), actual)
        check(f'track {t+1} keeps No Note and its controller-only step', actual[6:] == [0, 60], actual)
    amount(0.5)
    part = [preview(t, c, 6) for t, c in cells]
    check('lower probability keeps or reuses the same pitch', all(p in (v, n) for p, v, n in zip(part, values, notes)))
    amount(1)
    vp.call_fn(apply, rnd, pv)
    check('Apply preserves duration and writes the scale preview',
          [d.param(t, c, 6) for t, c in cells] == values and [d.param(t, c, 1) for t, c in selected] == lengths)
    # Octave Jump at both ends: keep a full octave or do nothing on silent steps.
    choose = link_symbol(ppf, 'cfw_rnd_step')
    vp.call_fn(choose, rnd, -40)
    vp.call_fn(choose, rnd, 5)  # 3 (last stock MIDI type) + 2
    for (t, c), note in zip(cells, notes):
        put(t, c, 6, note)
    amount(1)
    for seed in range(6):
        vp.w32(rnd + 0x10, seed)
        jump = [preview(8, c, 6) for c in range(8)]
        check(f'Octave Jump keeps pitch class and silence, seed {seed}',
              jump[:2] == [24, 115] and jump[6:] == [0, 60] and
              all(abs(jump[i] - notes[i]) == 12 for i in range(2, 6)), jump)
    vp.call_fn(apply, rnd, pv)
    check('Octave Jump writes exactly its preview', [d.param(8, c, 6) for c in range(8)] == jump)
    # From a clean project use the encoder and the normal UI, then inspect the settings word.
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    s.run_ms(300)
    shift(True)
    s.tap(2, after_ms=200)
    shift(False)
    s.pad(0, 19, hold_ms=40, after_ms=200)
    s.pad(0, 0, hold_ms=40, after_ms=200)
    vp.inputs.pad(0, 0, 0)
    s.run_ms(100)
    s.knob(2, -40, after_ms=250)
    vp.inputs.pad(0, 0, 1)
    s.run_ms(250)
    s.touch(13)
    s.run_ms(350)
    shift(True)
    s.tap(BTN_TOP, after_ms=250)
    shift(False)
    s.tap(BTN_CLICK, after_ms=300)
    cfg = vp.call_fn(link_symbol(ppf, 'cfw_mod_save_data')) + 588
    old = vp.r32(cfg)
    check('old default chord settings', old & 0x8000007d == 0x80000021, hex(old))
    s.turn(1)
    s.tap(BTN_CLICK, after_ms=160)
    for i, name in enumerate(('Converge', 'Diverge', 'Pinky')):
        s.turn(1 if i else 4, after_ms=300)
        check(name + ' keeps the rate, gate, echo and other fields', vp.r32(cfg) == old | (1 << 29) | (i << 2), hex(vp.r32(cfg)))
        s.shot(str(work / (name.lower() + '.png')))
    s.turn(-2)
    s.tap(BTN_CLICK)
    s.turn(1)
    s.tap(BTN_CLICK)
    s.turn(8, after_ms=350)
    check('rate stops at 1/2 without overwriting Mode', vp.r32(cfg) == (old & ~0x70) | (6 << 4) | (1 << 29), hex(vp.r32(cfg)))
    s.shot(str(work / 'half-note.png'))
    s.turn(-4)
    s.tap(BTN_CLICK)
    s.turn(-1)
    s.tap(BTN_CLICK)
    s.turn(-4, after_ms=250)
    check('back to Up 1/16 restores the old word bit for bit', vp.r32(cfg) == old, hex(vp.r32(cfg)))
    print(f'{sum(results)}/{len(results)} passed')
    return all(results)


if __name__ == '__main__':
    work = Path(os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-generative'))
    work.mkdir(parents=True, exist_ok=True)
    raise SystemExit(0 if run(sys.argv[1], work) else 1)
