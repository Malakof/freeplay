#!/usr/bin/env python3
"""Thin Out on the virtual Play. Compare panel, pads, Jack playback, Apply and stock Undo."""
import os
from pathlib import Path
import struct
import sys
import tempfile

from vdev_midifx import BTN_SHIFT, BTN_BACK, BTN_PLAY, SCRATCH, STOCK_HANDLER
from vdev_length import jack_track
from vdev_sliceview import link_symbol
from unicorn.arm_const import UC_ARM_REG_R1
import hle
import viewer


def run(ppf, work):
    d = jack_track(ppf, work)
    s, vp = d.s, d.vp
    rnd, track = d.ctrl + 0x160, 8
    apply = link_symbol(ppf, 'cfw_rnd_apply')
    muted = link_symbol(ppf, 'cfw_thin_muted')
    pv = vp.r32(d.sel + 0x5c)
    pairs = vp.r32(d.sel + 4)
    results, notes = [], []
    cols = list(range(8))

    def check(title, ok, detail=None):
        results.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + title, '' if ok else detail, flush=True)

    def set_param(t, col, param, value):
        st = d.step(t, col)
        vp.call_fn(d.vfn(st, 0x10), st, param, value)

    def select(entries):
        vp.mu.mem_write(pairs, b''.join(bytes([t, c]) for t, c in entries))
        vp.w32(pairs + 0x800, len(entries))

    def amount(percent):
        vp.mu.mem_write(rnd + 0x30, struct.pack('<f', percent / 100))
        s.run_ms(95)

    def mask(t=track, cells=cols):
        return [c for c in cells if vp.call_fn(muted, d.step(t, c))]

    def off(t=track, cells=cols):
        return [c for c in cells if not d.is_on(t, c)]

    def jack(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] == 4 and pkt[7] and not pkt[4]:
            notes.append(pkt[6])

    def listen(title, want):
        notes.clear()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=1100)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
        check(title, notes == want, (notes, want))

    # Actual pad entry and track selection. Give each Jack trig an identifiable pitch.
    for c in cols:
        if c:
            s.pad(0, c, hold_ms=40, after_ms=90)
            vp.inputs.pad(0, c, 0)
            s.run_ms(100)
            s.knob(2, -40, after_ms=150)
            vp.inputs.pad(0, c, 1)
            s.run_ms(140)
        set_param(track, c, 6, 60 + c)
    s.pad(0, 19, hold_ms=40, after_ms=240)
    s.touch(9)
    s.run_ms(320)
    s.tap(3, after_ms=200)
    s.knob(9, 40, after_ms=240)
    s.knob(9, -12, after_ms=320)
    name_buf = {'playplus-1.3.0': 0x2001dc78, 'play-1.6.0-rt': 0x2000e49c, 'play-1.6.0-k66': 0x20001f30}
    name = bytes(vp.mu.mem_read(name_buf[vp.profile['name']] + 0x21, 33)).split(b'\0')[0]
    check('Thin Out on the MIDI Type row', name == b'Thin Out', name)
    s.shot(str(work / 'thin-out.png'))
    s.tap(0, after_ms=200)
    full = viewer.leds(vp)[:8]
    s.knob(9, 50, after_ms=400)
    s.shot(str(work / 'thin-preview.png'))
    want = mask()
    dim = viewer.leds(vp)[:8]
    check('half the six weak beats muted, no pattern write', len(want) == 3 and not off() and
          not set(want) & {0, 4}, (want, off(), vp.r32(rnd + 0x30)))
    check('only the corresponding pads dim', len(full) == 8 and
          [c for c in cols if sum(dim[c]) < sum(full[c])] == want, (full, dim, want))
    vp.hook_addr(STOCK_HANDLER, jack)
    hle.enable_audio(vp)
    heard = [60 + c for c in cols if c not in want]
    listen('Jack output in preview', heard)
    check('transport does not mutate or reroll the phrase', not off() and mask() == want, mask())
    s.tap(4, after_ms=300)
    check('Apply writes the preview, resets amount', off() == want and vp.r32(rnd + 0x30) == 0, off())
    check('disabled trigs keep note locks', [d.param(track, c, 6) for c in cols] == list(range(60, 68)))
    listen('Jack output after Apply', heard)
    s.tap(BTN_BACK, after_ms=400)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(90)
    s.tap(BTN_BACK, after_ms=300)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(100)
    check('one global Undo restores every trig and pitch', not off() and
          [d.param(track, c, 6) for c in cols] == list(range(60, 68)), off())
    listen('Jack output after Undo', list(range(60, 68)))

    # Explicit selection fixtures. Duplicates and out-of-range entries do not count.
    select([(track, c) for c in cols + [0, 4, 16, 64]] + [(16, 1)])
    seed = vp.r32(rnd + 0x10)
    for pct, count in [(0, 0), (1, 0), (50, 3), (74, 4), (75, 6), (100, 7)]:
        amount(pct)
        actual = mask()
        check(f'{pct}% count and beat protection', len(actual) == count and
              (pct >= 75 or not set(actual) & {0, 4}) and not off(), actual)
    # No time elapses here. Inspect a read between the knob change and
    # the main loop, then invalidate the preview by changing the pattern.
    last = mask()
    vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 0.99))
    check('no transient unmute while turning', mask() == last and len(last) == 7)
    vp.w32(rnd + 0x30, 0)
    check('zero stops the preview immediately', not mask())
    vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 1))
    original_step = d.step(track, last[0])
    vp.w32(d.sel + 0x5c, 0)
    inactive = not vp.call_fn(muted, original_step)
    vp.w32(d.sel + 0x5c, pv)
    check('pattern change invalidates the old mask', inactive)
    # Even extra Chance / Action pairs must not revive a skipped step.
    put = link_symbol(ppf, 'cfw_cx_put')
    chosen = mask()
    for c in chosen:
        set_param(track, c, 19, 1)
        vp.mu.mem_write(SCRATCH, bytes([0, 0, 0, 0, 1, 2, 0, 0]))
        vp.call_fn(put, d.step(track, c), SCRATCH)
    listen('Jack suppresses all three action pairs', [60 + c for c in cols if c not in chosen])
    for c in chosen:
        set_param(track, c, 19, 0)
        vp.mu.mem_write(SCRATCH, bytes(8))
        vp.call_fn(put, d.step(track, c), SCRATCH)
    vp.w32(rnd + 0x10, seed + 1)
    check('a stale seed silences nothing', not mask())
    amount(100)
    check('fresh mask for a new seed', len(mask()) == 7)
    select([(track, 0), (track, 4)])
    amount(74)
    check('strong beats only at 74%', not mask())
    amount(75)
    check('two strong beats at 75% leave one', len(mask()) == 1)
    select([(track, 0)])
    amount(100)
    check('singleton survives', not mask())
    st = d.step(track, 2) + 0x29
    vp.mu.mem_write(st, bytes([vp.mu.mem_read(st, 1)[0] | 16]))
    set_param(track, 3, 6, 0)
    select([(track, c) for c in (0, 1, 2, 3, 9)])
    amount(100)
    want = mask()
    check('lock only, No Note, gaps and unselected trigs are protected', len(want) == 1 and want[0] in (0, 1), want)
    vp.call_fn(apply, rnd, pv)
    check('sparse Apply disables only its target', off() == want and not d.is_on(track, 9), off())
    # Worst case pair list, sixteen tracks with distinct independent masks.
    cells = list(range(16))
    for t in range(16):
        for c in cells:
            st = d.step(t, c)
            vp.call_fn(d.vfn(st, 8), st, 1)
            if t >= 8:
                set_param(t, c, 6, 48 + c)
    # A lit step past the current track length must never be removed.
    hidden = d.step(0, 31)
    vp.call_fn(d.vfn(hidden, 8), hidden, 1)
    select([(t, c) for t in range(16) for c in range(64)])
    amount(100)
    dense = [mask(t, cells) for t in range(16)]
    check('1024 pairs retain a hit per track plus the lock trig',
          all(len(row) == (14 if t == track else 15) for t, row in enumerate(dense)), [len(x) for x in dense])
    vp.w32(pairs + 0x800, 1025)
    amount(100)
    check('oversize selection ignored', not any(mask(t, cells) for t in range(16)))
    vp.w32(pairs + 0x800, 1024)
    vp.call_fn(apply, rnd, pv)
    check('sixteen tracks applied independently', all(off(t, cells) == dense[t] for t in range(16)))
    check('step past the current length is preserved', d.is_on(0, 31))
    print(f'{sum(results)}/{len(results)} passed')
    return all(results)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        raise SystemExit(0 if run(sys.argv[1], work) else 1)
