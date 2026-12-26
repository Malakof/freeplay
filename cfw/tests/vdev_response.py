#!/usr/bin/env python3
"""Call & Response on each virtual Play. Use the same image and boot directory as vdev_midifx.py."""
import argparse
import hashlib
import os
from pathlib import Path
import struct
from vdev_midifx import Device, boot_snapshot, BTN_SHIFT, BTN_BACK
from vdev_sliceview import link_symbol
from vdev_scale import TSC, NAMES, JACK
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_SP
import hle


def run(ppf, work):
    data = Path(ppf).read_bytes()
    tag = hashlib.sha256(data).hexdigest()[:10]
    print(f"{os.environ.get('VPLAY_PROFILE', 'playplus-1.3.0')} image SHA-256 {hashlib.sha256(data).hexdigest()}")
    snap = work / f'{Path(ppf).name}.{tag}.boot.snap'
    if not snap.exists():
        boot_snapshot(ppf, str(snap))
    d = Device(ppf, str(snap))
    s, vp = d.s, d.vp
    rnd, track = d.ctrl + 0x160, 8
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    pv = vp.r32(d.sel + 0x5c)
    pairs = vp.r32(d.sel + 4)
    results = []

    def check(name, ok, detail=None):
        results.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + name, '' if ok else detail, flush=True)

    def set_note(t, col, n):
        st = d.step(t, col)
        vp.call_fn(d.vfn(st, 0x10), st, 6, n)

    def lock(t, col, on):
        p = d.step(t, col) + 0x29
        v = vp.mu.mem_read(p, 1)[0]
        vp.mu.mem_write(p, bytes([v | 16 if on else v & ~16]))

    def select(entries):
        vp.mu.mem_write(pairs, b''.join(bytes([t, c]) for t, c in entries))
        vp.w32(pairs + 0x800, len(entries))

    def amount(value):
        vp.mu.mem_write(rnd + 0x30, struct.pack('<f', value))

    def heard(t, col):
        st, value = d.step(t, col), d.param(t, col, 6)
        vp.w32((vp.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        return vp.call_fn(vp.r32(vp.r32(rnd)), rnd, st, 6, value)

    def shift(on):
        vp.inputs.button(BTN_SHIFT, 0 if on else 1)
        s.run_ms(70)

    s.run_ms(300)
    shift(True)
    s.tap(2, after_ms=150)
    shift(False)
    s.pad(0, 19, hold_ms=40, after_ms=120)
    cols = [0, 1, 2, 3, 5, 6, 7, 10, 13]
    for c in cols:
        s.pad(0, c, hold_ms=35, after_ms=55)
    s.pad(0, 19, hold_ms=40, after_ms=240)  # tapping trigs cleared track selection
    s.touch(9)
    s.run_ms(320)
    s.tap(3, after_ms=200)
    s.knob(9, 40, after_ms=200)
    s.knob(9, -1, after_ms=350)
    name_buf = {'playplus-1.3.0': 0x2001dc78, 'play-1.6.0-rt': 0x2000e49c, 'play-1.6.0-k66': 0x20001f30}
    name = bytes(vp.mu.mem_read(name_buf[vp.profile['name']] + 0x21, 33)).split(b'\0')[0]
    check('MIDI Call & Response precedes Vary', name == b'Call & Response', name)
    s.shot(str(work / 'response.png'))
    scale_names = [bytes(vp.mu.mem_read(vp.r32(NAMES + 4 * i), 24)).split(b'\0')[0] for i in range(39)]
    major = next(i for i, n in enumerate(scale_names) if n.lower().startswith(b'major'))
    save = vp.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    vp.mu.mem_write(save + TSC, bytes([major + 1]))
    vp.mu.mem_write(save + TSC + 16, bytes([1]))
    vp.mu.mem_write(save + TSC + track, bytes([major + 1, major + 1]))
    vp.mu.mem_write(save + TSC + 16 + track, bytes([1, 2]))  # C and C# major

    def snapshot():
        return [d.param(track, c, 6) for c in cols]

    original = [60, 0, 64, 77, 67, 87, 72, 81, 93]
    for c, note in zip(cols, original):
        set_note(track, c, note)
    lock(track, 3, True)
    # Omit 6 and 13, add an empty step and duplicate step 5. Pitched selection = [0,2,5,7,10].
    entries = [(track, c) for c in [10, 5, 3, 7, 2, 0, 1, 4, 5]]
    select(entries)
    check('fixture has nine active trigs and one gap', all(d.is_on(track, c) for c in cols)
          and not d.is_on(track, 4) and snapshot() == original, snapshot())
    amount(0)
    check('zero amount leaves the phrase alone', [heard(track, c) for c in cols] == original)
    amount(1)
    first = [heard(track, c) for c in cols]
    check('odd and sparse selection preserves the middle, No Note, lock trig and unselected notes',
          first[:6] == original[:6] and first[6] == 60 and first[8] == 93, first)
    check('final answer is one or two degrees away from E in C major', first[7] in (60, 62, 65, 67), first)
    check('preview is repeatable and has not edited the phrase',
          first == [heard(track, c) for c in cols] and snapshot() == original)
    seed = vp.r32(rnd + 0x10)
    if not vp.profile['name'].endswith('k66'):
        # Simulate the cached result of the safe-start check (vdev_safestart.py).
        # The scale lookup lives in the optional block on these two boards.
        ext = d.cfw_ram + 0x08 + 0x2b
        before = bytes(vp.mu.mem_read(ext, 1))
        vp.mu.mem_write(ext, bytes([3]))
        check('missing extension leaves preview alone', before == bytes([1]) and
              [heard(track, c) for c in cols] == original)
        vp.call_fn(apply, rnd, pv)
        check('missing extension leaves the pattern alone', snapshot() == original)
        vp.mu.mem_write(ext, before)
        vp.w32(rnd + 0x10, seed)  # Apply normally rerolls the phrase
    amount(0.5)
    half = [heard(track, c) for c in cols]
    check('partial amount keeps or copies the same pitches', all(h in (o, f) for h, o, f in zip(half, original, first)))
    vp.call_fn(apply, rnd, pv)
    check('partial Apply matches preview and preserves the gap', snapshot() == half and not d.is_on(track, 4), snapshot())

    # Test single notes and pitch limits, and ensure the last note uses its own track's scale.
    for t, base, allowed in [(0, 0, (2, 4)), (0, 119, (115, 117)), (8, 12, (14, 16)),
                             (8, 127, (125, 124)), (9, 61, (58, 60, 63, 65))]:
        for c in [0, 2]:
            st = d.step(t, c)
            vp.call_fn(d.vfn(st, 8), st, 1)
            set_note(t, c, base if c == 0 else 90)
        select([(t, 0)])
        amount(1)
        check(f'track {t + 1} singleton is unchanged', heard(t, 0) == base)
        select([(t, 0), (t, 2)])
        ends = set()
        for seed in range(12):
            vp.w32(rnd + 0x10, seed)
            ends.add(heard(t, 2))
        check(f'track {t + 1} endings from {base} stay playable and in scale', ends <= set(allowed) and len(ends) >= 2, ends)
    # Exercise stock Apply / undo on the real Randomize page.
    for c, note in zip(cols, original):
        set_note(track, c, note)
    select(entries)
    amount(1)
    want = [heard(track, c) for c in cols]
    s.tap(4, after_ms=280)
    check('page Apply writes the preview, resets amount', snapshot() == want and want != original and
          vp.r32(rnd + 0x30) == 0, (snapshot(), want))
    s.tap(BTN_BACK, after_ms=400)  # close Randomize before using the global undo shortcut
    check('Back leaves Apply in place', snapshot() == want, snapshot())
    shift(True)
    s.tap(BTN_BACK, after_ms=300)
    shift(False)
    check('Shift + Back restores the original notes', snapshot() == original, snapshot())
    # A fresh project. Use the actual track selection and transport, intercept
    # notes as the sequencer hands them to the stock Jack output driver.
    d = Device(ppf, str(snap))
    s, vp = d.s, d.vp
    rnd = d.ctrl + 0x160
    s.run_ms(300)
    shift(True)
    s.tap(2, after_ms=150)
    shift(False)
    s.pad(0, 19, hold_ms=40, after_ms=120)
    for c, note in enumerate((60, 64, 72, 76)):
        s.pad(0, c, hold_ms=40, after_ms=90)
        vp.inputs.pad(0, c, 0)
        s.run_ms(100)
        s.knob(2, -40, after_ms=150)  # Jack channel 1
        vp.inputs.pad(0, c, 1)
        s.run_ms(140)
        set_note(track, c, note)
    s.pad(0, 19, hold_ms=40, after_ms=240)  # tapping trigs cleared track selection
    s.touch(9)
    s.run_ms(400)
    s.tap(3, after_ms=250)
    s.knob(9, 40, after_ms=200)
    s.knob(9, -1, after_ms=450)
    s.tap(0, after_ms=200)
    s.knob(9, 120, after_ms=450)
    s.shot(str(work / 'amount.png'))
    check('Randomize amount set from the panel', vp.r32(rnd + 0x30) == 0x3f800000)
    want = [heard(track, c) for c in range(4)]
    check('100 percent preview on four Jack steps', want[:3] == [60, 64, 60] and want[3] in (62, 63, 65, 66), want)
    notes = []

    def jack(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] == 4 and pkt[7] and not pkt[4]:
            notes.append(pkt[6])
    vp.hook_addr(JACK, jack)
    hle.enable_audio(vp)
    s.tap(8, hold_ms=40, after_ms=600)
    s.shot(str(work / 'playing.png'))
    s.tap(8, hold_ms=40, after_ms=150)
    check('Jack Note Ons during playback match the preview', notes == want, (notes, want))
    print(f'{sum(results)}/{len(results)} passed')
    return all(results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ppf')
    args = parser.parse_args()
    work = Path(os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-response'))
    work.mkdir(parents=True, exist_ok=True)
    raise SystemExit(0 if run(args.ppf, work) else 1)
