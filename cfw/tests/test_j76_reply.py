#!/usr/bin/env python3
"""Measure a constrained Echo Oct Up voice and model an accent off-device."""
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

    # C05 has no single-repeat preset. Check the real count first, then
    # force one remaining repeat in this private, transient test voice.
    key = 11
    due = block(BEAT // 2)
    for stop in (None, due - BLOCK, due + BLOCK):
        log.clear()
        pad(key)
        tick(0)
        attack(60, 100)
        assert e.r8(j + 111) == 3
        e.w8(j + 111, 1)
        for t in range(BLOCK, BEAT * 2, BLOCK):
            if t == stop:
                p.call('cfw_jam_stop')
            tick(t)
        pad(key, True)
        tick(block(BEAT * 2))
        expected = [(due, 0, 4, 72, 70), (block(due + BEAT // 4), 0, 5, 72, 0)]
        if stop:
            expected = [] if stop < due else [expected[0], (stop, 0, 5, 72, 0)]
        assert log == expected, log
        assert not e.r8(j + 111) and not e.r8(j + 112)
        print(profile, 'one forced repeat, Stop', stop, log)
    assert saved == bytes(e.mu.mem_read(p.save, SIZE))


def respond(source, pitch, velocity, generation, end=None):
    """Host only. A 96 threshold and an octave are experiment parameters."""
    if source != 'grid' or generation or not 96 <= velocity <= 127 or not 0 <= pitch <= 115:
        return []
    due = block(BEAT // 2)
    if end is not None and end <= due:
        return []
    off = block(due + BEAT // 4)
    if end is not None:
        off = min(end, off)
    return [(due, 4, pitch + 12, 1), (off, 5, pitch + 12, 1)]


def model():
    cases = 0
    for velocity in (0, 1, 95, 96, 127):
        for pitch in (0, 60, 115, 116, 127):
            for source in ('grid', 'keyboard', 'response', 'echo', 'loop'):
                for generation in (0, 1, 2):
                    result = respond(source, pitch, velocity, generation)
                    valid = source == 'grid' and generation == 0 and velocity >= 96 and pitch <= 115
                    assert bool(result) == valid
                    if valid:
                        on, off = result
                        assert 0 < on[0] < off[0] and on[1] == 4 and off[1] == 5 and on[2] == off[2]
                        assert not respond('grid', on[2], velocity, on[3])
                    cases += 1
    for end in range(0, BEAT, BLOCK):
        result = respond('grid', 60, 100, 0, end)
        assert bool(result) == (end > block(BEAT // 2))
        if result:
            assert result[0][0] < result[1][0] <= end
    print('HOST ONLY', cases, 'generation and source tests plus Stop block sweep')


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        baseline(Path(sys.argv[1]), target)
    model()
