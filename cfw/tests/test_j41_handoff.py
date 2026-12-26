#!/usr/bin/env python3
"""Measure C05 single-pad handoff. Pass one C05 release folder.

This deliberately reproduces the overlapping route. Stock output is a trace,
so a successful run says nothing about a particular MIDI instrument.
"""
from collections import Counter
import hashlib
import sys
from pathlib import Path
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j44_sets import jam_layout

BEAT = 22050
ECHO, LOOP = 10, 14  # top row, zero-based columns


def run(root, profile):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    p.load()
    e, b = p.e, p.b
    j = p.call('cfw_jam_state')
    del e.stubs[p.sym['cfw_jam_stop'] & ~1]
    at = {k: j + v for k, v in jam_layout(profile).items()}
    ctrl = p.app + b.APP_CTRL
    sel = ctrl + b.CTRL_SEL
    mode, grid = 0x20024000, 0x20024800
    buf = e.alloc(16 * b.BUF_TRACK_STRIDE + 512)
    e.w32(j, buf)
    e.w32(ctrl + b.CTRL_MODE, mode)
    e.w32(ctrl + b.CTRL_MODE + 0x24, mode)
    e.w32(ctrl + b.CTRL_STEP_MODE, grid)
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    e.w32(sel + b.SEL_TRACKS, 256)
    e.stub(p.sym['cfw_toast'], lambda *_: 1)
    saved = bytes(e.mu.mem_read(p.save, SIZE))
    clock = 0
    trace = []
    e.stub(p.sym['cfw_jam_send'], lambda cpu, ch, k, n, v: trace.append((clock, ch, k, n, v)) or 0)

    def tick(now):
        nonlocal clock
        clock = now
        p.call('cfw_jam_audio', now, BEAT)

    def stop():
        p.call('cfw_jam_stop')
        last = len(trace)
        tick(clock + 128)
        assert all(k == 5 for _, _, k, _, _ in trace[last:])
        n = len(trace)
        for t in (128, BEAT, 2 * BEAT):
            tick(clock + t)
        assert len(trace) == n and not e.r8(at['loop_rows']) and not e.r32(at['request'])
        active = Counter()
        for _, ch, k, pitch, _ in trace:
            assert k in (4, 5)
            active[ch, pitch] += 1 if k == 4 else -1
            assert active[ch, pitch] >= 0
        assert not any(active.values())
        trace.clear()

    def pad(key, up=False):
        assert p.call('cfw_jam_pad', p.app + b.APP_LISTENER, key, int(up))
        tick(clock + 128)

    def attack(pitch, route=0, row=0):
        e.w8(j + 71, row + 9)
        p.call('cfw_jam_route', route, pitch, 100, clock, BEAT)
        e.w8(j + 71, 0)

    stop()
    for first, last in ((ECHO, LOOP), (LOOP, ECHO)):
        for end in (first, last, None):
            tick(0)
            attack(60)
            tick(170 * 128)  # two successive Loop starts fit the beat
            pad(first)
            assert e.r8(at['loop_rows']) == (first == LOOP)
            pad(last)
            assert e.r8(at['loop_rows']) == (last == LOOP)
            assert e.r32(at['request']) & 255 == (33 if last == LOOP else 1)
            if end is None:
                stop()
                pad(first, True)
                pad(last, True)
            else:
                pad(end, True)
                assert bool(e.r32(at['request'])) == (end == first)
                pad(first if end == last else last, True)
                assert not e.r32(at['request'])
            stop()
    print(profile, 'both pad orders, both release orders and Stop, newest only')

    for ch in (0, 1, 16):
        tick(0)
        attack(60, ch)
        tick((172 - 46) * 128)
        pad(ECHO)
        attack(60)
        tick(171 * 128)
        assert trace == [(171 * 128, 0, 4, 60, 70)], trace
        pad(LOOP)
        assert trace[-2:] == [(172 * 128, ch, 4, 60, 100), (172 * 128, 0, 5, 60, 0)], trace
        print(profile, 'overlap' if ch == 0 else 'separate', trace)
        pad(ECHO, True)
        pad(LOOP, True)
        stop()

    # Give the release a complete audio block before engaging Loop.
    tick(0)
    attack(60)
    tick(125 * 128)
    pad(ECHO)
    attack(60)
    tick(170 * 128)
    pad(ECHO, True)
    pad(LOOP)
    assert trace == [(170 * 128, 0, 4, 60, 70), (171 * 128, 0, 5, 60, 0), (172 * 128, 0, 4, 60, 100)], trace
    print(profile, 'release in preceding block', trace)
    pad(LOOP, True)
    stop()

    tick(0)
    pad(ECHO)
    for n in range(40, 53):
        attack(n)
    tick(clock + 44 * 128)
    assert [n for _, _, k, n, _ in trace if k == 4] == list(range(40, 52))
    stop()
    pad(ECHO, True)
    print(profile, '13 triggers, 12 echoes, one drop, Stop drains all twelve')

    # Real sequencer decision path. The note generator records calls only.
    hits = []
    step = 0x20026000
    e.w32(step, e.fake_vtable({b.STEP_VT_IS_ON: (lambda *_: 1, 'is on')}))
    e.stub(b.sym('fw_trigger_step'), lambda *_: hits.append(e.r8(j + 71)))

    def trigger(t, gate):
        code = 0x1f000 + gate if gate else 0
        e.w8(step + b.STEP_CX2, code & 255)
        e.w8(step + b.STEP_MASK + 2, (code >> 3) & 224)
        e.w8(step + b.STEP_MASK + 3, ((code >> 11) & 15) | ((code >> 10) & 96))
        assert p.call('cfw_gate_of', step) == gate
        p.call('cfw_jam_trigger', step, buf + t * b.BUF_TRACK_STRIDE + b.BUF_CTX, 0, step, 1)

    for seeded in (0, 1):
        stop()
        hits.clear()
        if seeded:
            trigger(8, 0)
            assert hits == [9]
            hits.clear()
        tick(0)
        attack(60)
        tick(128)
        pad(LOOP)
        trigger(8, 0)
        assert not hits and e.r8(at['loop_rows']) == 1
        trigger(9, 1)
        assert hits == ([10] if seeded else []), hits
        print(profile, 'NEI when previous pass', seeded, hits)
        pad(LOOP, True)
    stop()
    assert saved == bytes(e.mu.mem_read(p.save, SIZE))
    print(profile, 'PASS characterised single effect, saved bytes unchanged')


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        run(Path(sys.argv[1]), target)
