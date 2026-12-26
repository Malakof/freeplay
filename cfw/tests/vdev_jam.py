#!/usr/bin/env python3
"""J6. Enter and leave Perform in both banks and trace shared-channel notes."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile

from vdev_midifx import Device, boot_snapshot, BTN_PLAY, BTN_SHIFT, STOCK_HANDLER
from vdev_sliceview import link_symbol
from unicorn.arm_const import UC_ARM_REG_R1
import hle
import viewer


def vary_mode(track):
    """One-based Vary position in a published plan, after Invert was added."""
    assert 0 <= track < 16
    # Of 23 Jam types, MIDI omits Start Scatter. Sample omits both
    # loops and Note Length. Vary is the last visible type in either bank.
    return 22 if track >= 8 else 20


def device(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    snap = str(work / f'{Path(ppf).name}.{sha[:10]}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    print(d.vp.profile['name'], sha)
    d.s.run_ms(250)
    return d


def midi(d):
    d.vp.inputs.button(BTN_SHIFT, 0)
    d.s.run_ms(70)
    d.s.tap(2, after_ms=120)
    d.vp.inputs.button(BTN_SHIFT, 1)
    d.s.run_ms(130)


def jack(d, row, pitch):
    s, vp, st = d.s, d.vp, d.step(8 + row, 0)
    s.pad(row, 0, hold_ms=40, after_ms=100)
    vp.inputs.pad(row, 0, 0)
    s.run_ms(70)
    s.knob(2, -40, after_ms=160)
    vp.inputs.pad(row, 0, 1)
    s.run_ms(100)
    vp.call_fn(d.vfn(st, 0x10), st, 6, pitch)
    vp.call_fn(d.vfn(st, 0x10), st, 1, 24)


def run(ppf, work):
    d = device(ppf, work)
    s, vp = d.s, d.vp
    results = []

    def check(title, ok, info=None):
        results.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + title, '' if ok else info, flush=True)

    def verify(title, mask):
        sel, pairs = vp.r32(d.sel + 12), vp.r32(d.sel + 4)
        n = vp.r32(pairs + 0x800)
        want = {(t, c) for t in range(16) if mask >> t & 1 for c in range(64)}
        got = bytes(vp.mu.mem_read(pairs, min(n, 1024) * 2))
        check(title, sel == mask and n == len(want) and set(zip(got[::2], got[1::2])) == want,
              (hex(sel), n, hex(mask)))

    for row in (0, 2):
        s.pad(row, 19, hold_ms=40, after_ms=100)
    verify('two sample rows selected', 5)
    s.tap(9, after_ms=180)
    verify('Perform keeps both sample tracks', 5)
    s.tap(9, after_ms=180)
    verify('grid keeps both sample tracks', 5)
    midi(d)
    for row, note in enumerate((60, 67)):
        jack(d, row, note)
    s.pad(0, 19, hold_ms=40, after_ms=150)
    verify('first MIDI row selected', 256)
    s.tap(9, after_ms=220)
    verify('Perform keeps MIDI selection', 256)
    st = vp.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    events = []

    def output(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5):
            events.append((pkt[0], pkt[4], pkt[6], cpu.mu.mem_read(st + 71, 1)[0]))

    vp.hook_addr(STOCK_HANDLER, output)
    hle.enable_audio(vp)
    before = viewer.leds(vp)[16]
    vp.inputs.button(BTN_PLAY, 0)
    s.run_ms(52)
    vp.inputs.button(BTN_PLAY, 1)
    during = viewer.leds(vp)[16]
    s.shot(str(work / 'perform-jam.png'))
    s.run_ms(200)
    after = viewer.leds(vp)[16]
    check('mute pad flashes and recovers', during != before and after == before, (before, during, after))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=140)
    check('same Jack channel, distinct source tracks', sorted(e for e in events if e[0] == 4) ==
          [(4, 0, 60, 9), (4, 0, 67, 10)], events)
    check("same port and channel stored independently", bytes(vp.mu.mem_read(st + 72, 2)) == bytes([1, 1]))
    check('two independent releases', sorted(e[2] for e in events if e[0] == 5) == [60, 67], events)
    s.pad(1, 19, hold_ms=40, after_ms=130)
    verify('second MIDI row added in Perform', 768)
    s.tap(9, after_ms=190)
    verify('grid restores the new pair', 768)
    print(f'{sum(results)}/{len(results)} passed')
    return all(results)


def main(test):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(os.environ.setdefault('VPLAY_DIR', tmp))
        work.mkdir(parents=True, exist_ok=True)
        raise SystemExit(0 if test(sys.argv[1], work) else 1)


if __name__ == '__main__':
    main(run)
