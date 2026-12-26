#!/usr/bin/env python3
"""Check a displaced note's Off at the next attack boundary.

Run with a C05 reference and candidate build root. Add --expect-regression
only when reproducing the discarded one-sample minimum experiment.
"""
import argparse
import hashlib
from pathlib import Path
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j44_sets import jam_layout

BEAT, NEW, LENGTH = 22050, 5376, 3968


def run(root, profile, minimum, candidate):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    assert digest in image.with_suffix('.md').read_text()
    print(profile, digest, 'minimum' if minimum else 'stock duration rule')
    p = Probe(root, profile)
    p.load()
    e = p.e
    del e.stubs[p.sym['cfw_jam_stop'] & ~1]
    j = p.call('cfw_jam_state')
    at = {k: j + v for k, v in jam_layout(profile).items()}
    hist = at['hist[0].on'] - 15
    # Publish a real foreground selection, without writing the priority field.
    del e.stubs[p.sym['cfw_jam_main'] & ~1]
    e.stub(p.sym['cfw_iso_watch'], lambda *_: 0)
    b = p.b
    ctrl = p.app + b.APP_CTRL
    sel = ctrl + b.CTRL_SEL
    mode, grid, buf = 0x20024000, 0x20026000, 0x20028000
    e.w32(j, buf)
    e.w32(ctrl + b.CTRL_MODE, mode)
    e.w32(ctrl + b.CTRL_MODE + 0x24, mode)
    e.w32(ctrl + b.CTRL_STEP_MODE, grid)
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    saved = bytes(e.mu.mem_read(p.save, SIZE))
    clock = 0
    trace = []
    e.stub(p.sym['cfw_jam_send'], lambda cpu, ch, k, n, v: trace.append((clock, ch, k, n, v)) or 0)

    def tick(t):
        nonlocal clock
        clock = t
        p.call('cfw_jam_audio', t, BEAT)

    def reset():
        p.call('cfw_jam_stop')
        tick(0)
        trace.clear()

    def attack(t, n=33, ch=0, row=0):
        e.w8(j + 71, 9 + row)
        p.call('cfw_jam_route', ch, n, 91, t, BEAT)
        e.w8(j + 71, 0)

    def off(t, ch=0):
        p.call('cfw_loop_off', j, ch, 33, t)

    def current():
        return sorted((e.r32(a), e.r32(a + 4)) for a in range(hist, hist + 512, 16)
                      if e.r8(a + 10) and e.r8(a + 9) == 33 and e.r8(a + 8) == 0)

    def displace():
        reset()
        attack(128)
        for k in range(32):
            attack(256 + 128 * k, 40 + k, 1)
        assert not current()

    for selected in (False, True):
        reset()
        e.w32(sel + b.SEL_TRACKS, 256 if selected else 0)
        p.call('cfw_jam_main', j, p.app, buf)
        attack(128)
        for k in range(32):
            attack(256 + 128 * k, 40 + k, 1, row=1)
        assert bool(current()) == (candidate and selected)
        print(profile, 'selection before capture', selected, 'protected', bool(current()))
        for label in ('earlier', 'coincident', 'only', 'stop', 'stop-before'):
            displace()
            if label == 'earlier':
                off(NEW - 128)
            attack(NEW)
            if label != 'earlier':
                off(NEW)
            if label in ('earlier', 'coincident'):
                off(NEW + LENGTH)
            stored = LENGTH if label == 'earlier' or (label == 'coincident' and not minimum) else int(minimum)
            assert current() == [(NEW, stored)], (label, current())
            if label == 'stop-before':
                p.call('cfw_jam_stop')
                tick(NEW + 128)
                off(NEW + LENGTH)
                assert not current() and not trace
            start = NEW + 22016  # at 120 BPM the age rounds to tick 96
            e.w32(at['request'], 0x10121)
            for dt in range(0, 12000, 128):
                if label == 'stop' and dt == 128:
                    p.call('cfw_jam_stop')
                tick(start + dt)
            e.w32(at['request'], 0)
            tick(start + 12032)
            assert not current()
            if label == 'stop-before':
                assert not trace
                print(profile, label, 'no replay')
                continue
            expected = 128 if label == 'stop' else LENGTH if stored == LENGTH else 11136
            assert trace == [(start, 0, 4, 33, 91), (start + expected, 0, 5, 33, 0)], (label, trace)
            print(profile, label, 'stored', stored, 'replayed', expected)
    if candidate:
        # Keep row zero. Evict a note from row one behind a protected
        # entry, or fill all slots with row zero and refuse a new attack.
        # Both rows route note 33 to channel zero. Off carries no row ID.
        for refused, delay in ((False, 0), (False, 512), (True, 512)):
            reset()
            e.w32(sel + b.SEL_TRACKS, 256)
            p.call('cfw_jam_main', j, p.app, buf)
            if refused:
                for k in range(31):
                    attack(128 + 128 * k, 40 + k, 1)
                attack(NEW)
                attack(NEW + 128, row=1)
            else:
                attack(128, 36, 1)
                attack(256, row=1)
                for k in range(30):
                    attack(384 + 128 * k, 40 + k, 1, row=1)
                attack(NEW)
                assert any(e.r8(a + 10) and e.r8(a + 9) == 36 for a in range(hist, hist + 512, 16))
            assert current() == [(NEW, 0)]
            off(NEW + delay)
            off(NEW + LENGTH)
            stored = delay or (1 if minimum else LENGTH)
            assert current() == [(NEW, stored)]
            start = NEW + 22016
            e.w32(at['request'], 0x10121)
            for dt in range(0, 12000, 128):
                tick(start + dt)
            e.w32(at['request'], 0)
            tick(start + 12032)
            expected = 11136 if stored == 1 else stored
            assert trace == [(start, 0, 4, 33, 91), (start + expected, 0, 5, 33, 0)], trace
            print(profile, 'refusal' if refused else 'move', 'Off delay', delay, 'replayed', expected)
    reset()
    attack(128)
    attack(256)
    off(512, 1)
    assert current() == [(128, 0), (256, 0)]
    off(640)
    assert current() == [(128, 512), (256, 0)]
    off(1024)
    assert current() == [(128, 512), (256, 768)]
    reset()
    attack(128)
    off(128)
    attack(256)
    off(1024)
    # A same-block duration remains ambiguous in C05. Preserve the baseline
    # until the sender can identify which release belongs to which attack.
    assert current() == ([(128, 1), (256, 768)] if minimum else [(128, 896), (256, 0)])
    assert bytes(e.mu.mem_read(p.save, SIZE)) == saved
    print(profile, 'PASS FIFO, distinct route, Stop and saved data, same-block ambiguity', current())


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('reference', type=Path)
    args.add_argument('candidate', type=Path)
    args.add_argument('--expect-regression', action='store_true')
    ns = args.parse_args()
    for target in (PLUS, RT, K66):
        run(ns.reference, target, False, False)
        run(ns.candidate, target, ns.expect_regression, True)
