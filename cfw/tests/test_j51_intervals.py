#!/usr/bin/env python3
"""Measure Echo 1/32 in the current images. Model one accelerating tail separately."""
import hashlib
from pathlib import Path
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE

BEAT, BLOCK = 22050, 128


def block(sample):
    return (sample + BLOCK - 1) // BLOCK * BLOCK


def baseline(root, profile):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    p.load()
    e, b = p.e, p.b
    j = p.call('cfw_jam_state')
    del e.stubs[p.sym['cfw_jam_stop'] & ~1]
    sel = p.app + b.APP_CTRL + b.CTRL_SEL
    mode = 0x20024000
    e.w32(p.app + b.APP_CTRL + b.CTRL_MODE, mode)
    e.w32(p.app + b.APP_CTRL + b.CTRL_MODE + 0x24, mode)
    e.w32(p.app + b.APP_CTRL + b.CTRL_STEP_MODE, 0x20024800)
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    e.w32(sel + b.SEL_TRACKS, 256)
    saved = bytes(e.mu.mem_read(p.save, SIZE))
    clock, log = 0, []
    e.stub(p.sym['cfw_toast'], lambda *_: 1)
    e.stub(p.sym['cfw_jam_send'], lambda cpu, ch, k, n, v: log.append((clock, ch, k, n, v)) or 0)

    def tick(now):
        nonlocal clock
        clock = now
        p.call('cfw_jam_audio', clock, BEAT)

    def attack(pitch, velocity):
        e.w8(j + 71, 9)
        p.call('cfw_jam_route', 0, pitch, velocity, clock, BEAT)
        e.w8(j + 71, 0)

    def pad(key, up=False):
        assert p.call('cfw_jam_pad', p.app + b.APP_LISTENER, key, int(up))

    gap = BEAT * 12 // 96
    key = 6 * 20 + 10
    for voices in (1, 12):
        log.clear()
        pad(key)
        tick(0)
        for n in range(voices):
            attack(60 + n, 100)
        for t in range(BLOCK, BEAT, BLOCK):
            tick(t)
        pad(key, True)
        tick(block(BEAT))
        expected = []
        gain = 100
        for i in range(1, 7):
            gain = gain * 85 // 100
            on = block(gap * i)
            off = block(on + gap // 2)
            for sample, kind, velocity in ((on, 4, gain), (off, 5, 0)):
                expected.extend((sample, 0, kind, 60 + n, velocity) for n in range(voices))
        assert log == expected, log[:12]
        print(profile, 'fixed gap, voices', voices, 'messages', len(log), 'pitch 60', [r[0] for r in log if r[3] == 60])

    for end in ('release', 'stop'):
        for when in (BLOCK, block(gap) + BLOCK):
            log.clear()
            pad(key)
            tick(0)
            attack(60, 100)
            for t in range(BLOCK, when, BLOCK):
                tick(t)
            if end == 'stop':
                p.call('cfw_jam_stop')
            else:
                pad(key, True)
            for t in range(when, BEAT, BLOCK):
                tick(t)
            if end == 'stop':
                pad(key, True)
            assert log == ([] if when < gap else [(block(gap), 0, 4, 60, 85), (when, 0, 5, 60, 0)])
    assert saved == bytes(e.mu.mem_read(p.save, SIZE))
    print(profile, 'PASS release and Stop before and during repeat, saved bytes unchanged')


def plan(cancel=None, retrigger=False):
    """Host only. One original note, already released, owns the trial tail."""
    intervals = [48, 40, 32, 24, 16, 12]
    ticks = 0
    events = []
    for i, dt in enumerate(intervals):
        ticks += dt
        on = block(BEAT * ticks // 96)
        following = intervals[min(i + 1, len(intervals) - 1)]
        off = block(on + BEAT * following // 192)
        if cancel is not None and on >= cancel:
            break
        events.append((on, 'on'))
        events.append((min(off, cancel) if cancel is not None else off, 'off'))
    if retrigger:
        events.append((cancel, 'dry'))
    return events


def trial():
    original = plan()
    assert len(original) == 12
    attacks = [t for t, k in original if k == 'on']
    gaps = [b - a for a, b in zip([0] + attacks, attacks)]
    assert all(a > b for a, b in zip(gaps, gaps[1:]))
    assert all(a[0] < b[0] for a, b in zip(original, original[1:]))
    n = 0
    for cancel in range(0, original[-1][0] + 2 * BLOCK, BLOCK):
        for retrigger in (False, True):
            trialled = plan(cancel, retrigger)
            balance = 0
            for sample, kind in trialled:
                assert sample <= cancel
                if kind == 'dry':
                    assert sample == cancel and balance == 0
                else:
                    assert kind != 'on' or sample < cancel
                    balance += 1 if kind == 'on' else -1
                    assert balance in (0, 1)
            assert not balance
            n += 1
    print('HOST ONLY gaps in samples', gaps, 'cancellation and retrigger positions', n)


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        baseline(Path(sys.argv[1]), target)
    trial()
