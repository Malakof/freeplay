#!/usr/bin/env python3
"""Measure current local pads and test proposed ownership rules off-device."""
from collections import Counter
import hashlib
from pathlib import Path
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j44_sets import jam_layout

SCENES = tuple(row * 20 + col for row in range(8) for col in range(10, 16))
SIDES = tuple(row * 20 + col for row in range(8) for col in range(16, 20))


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
    e.stub(p.sym['cfw_toast'], lambda *_: 1)
    request = j + jam_layout(profile)['request']

    def edge(pad, action):
        return p.call('cfw_jam_pad', p.app + b.APP_LISTENER, pad, action)

    for pad in SCENES:
        row, col = divmod(pad, 20)
        assert edge(pad, 0)
        expected = e.r32(request)
        assert expected & 255 == 8 * (col - 10) + row + 1
        assert edge(pad, 2) and e.r32(request) == expected
        assert edge(pad, 1) and not e.r32(request)
    for pad in SIDES:
        assert not edge(pad, 0) and not edge(pad, 1)
    assert edge(10, 0)
    p.call('cfw_jam_stop')
    p.call('cfw_jam_audio', 128, 22050)
    assert not e.r32(request) and edge(10, 1)
    assert saved == bytes(e.mu.mem_read(p.save, SIZE))
    print(profile, 'PASS 48 local scenes, 32 side pads bypass scene handler, Stop then release')


class Ownership:
    """Host simulation. Outbound entries are intentions, never acknowledgements."""
    def __init__(self):
        self.remote = False
        self.generation = 1
        self.down = {}
        self.quiet_until_up = set()
        self.trace = []

    def acquire(self, acknowledged, known_base):
        if self.down or self.quiet_until_up or acknowledged != self.generation or not known_base:
            return False
        self.remote = True
        return True

    def press(self, key):
        if key in self.quiet_until_up or key in self.down:
            return
        owner = 'external' if self.remote and key in SCENES else 'local'
        self.down[key] = owner
        self.trace.append((owner, key, 'press'))
        if owner == 'external':
            self.trace.append((owner, key, 'on'))

    def hold(self, key):
        if key in self.down:
            self.trace.append((self.down[key], key, 'hold'))

    def release(self, key):
        self.quiet_until_up.discard(key)
        owner = self.down.pop(key, None)
        if owner is not None:
            if owner == 'external':
                self.trace.append((owner, key, 'off'))
            self.trace.append((owner, key, 'release'))

    def leave(self):
        self.generation += 1
        for key in list(self.down):
            if self.down[key] == 'external':
                self.release(key)
                self.quiet_until_up.add(key)
        self.remote = False


def matrix():
    cases = 0
    for key in SCENES:
        for cause in ('exit', 'stop', 'disconnect', 'pattern change'):
            s = Ownership()
            assert not s.acquire(0, True) and not s.acquire(1, False)
            s.press(key)
            assert not s.acquire(1, True)
            s.hold(key)
            s.release(key)
            assert s.trace == [('local', key, x) for x in ('press', 'hold', 'release')]
            assert s.acquire(1, True)
            side = SIDES[key % len(SIDES)]
            s.press(key)
            other = SCENES[(SCENES.index(key) + 1) % len(SCENES)]
            s.press(other)
            s.press(side)
            s.hold(key)
            s.leave()  # all four causes use one common cancellation policy
            s.release(side)
            assert not s.acquire(1, True)
            count = len(s.trace)
            s.press(key)
            s.hold(key)
            s.release(key)
            s.release(key)
            assert not s.acquire(2, True)
            s.release(other)
            assert len(s.trace) == count  # no local or external edges after cancellation
            assert not s.acquire(1, True) and s.acquire(2, True)
            assert not s.down and not s.quiet_until_up
            assert [(k, action) for owner, k, action in s.trace if owner == 'external' and k == key] == [
                (key, a) for a in ('press', 'on', 'hold', 'off', 'release')]
            assert [a for owner, k, a in s.trace if k == other and owner == 'external'] == [
                'press', 'on', 'off', 'release']
            assert Counter((k, a) for owner, k, a in s.trace if k == side) == Counter(
                [(side, 'press'), (side, 'release')])
            cases += 1
    print('HOST ONLY', cases, 'labelled cases, one common exit policy, 48 distinct key sequences')


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        baseline(Path(sys.argv[1]), target)
    matrix()
