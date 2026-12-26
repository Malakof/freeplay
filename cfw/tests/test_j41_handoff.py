#!/usr/bin/env python3
"""Check the single-effect handover. Pass a release folder.

Use --legacy-order only on a control with the original Echo to Loop issue.
The final Jack and USB handlers record events. No queue or device is tested.
"""
import argparse
from collections import Counter
import hashlib
import struct
from pathlib import Path
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j39_priority import offsets

BEAT = 22050
ECHO, LOOP = 10, 14  # top row, zero-based columns


def run(root, profile, legacy):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    p.load()
    e, b = p.e, p.b
    j = p.call('cfw_jam_state')
    del e.stubs[p.sym['cfw_jam_stop'] & ~1]
    at = {k: j + v for k, v in offsets(profile).items()}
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
    # Run cfw_jam_send and the actual MFX registration path. Only the
    # final stock Jack and USB driver calls are replaced by recorders.
    devices = [e.alloc(32), e.alloc(32)]
    ports = ('jack', 'usb')
    data, mx = e.alloc(8), e.alloc(4096)
    p.call('cfw_ram_check')
    e.w8(b.sym('cfw_ram') + 51, 1)
    e.write(mx, bytes(4096))
    e.w32(mx, 0x4d465831)
    e.w32(mx + 8, BEAT)
    e.w32(b.sym('cfw_ram') + 0x9c, mx)

    def stock(port):
        def send(cpu, dev, msg, *_):
            assert dev == devices[port]
            kind, ch, _, pitch, value = struct.unpack('<IBBBB', cpu.mu.mem_read(msg, 8))
            trace.append((clock, port * 16 + ch, kind, pitch, value))
            return 0
        return send

    def cc(port, number, value=0):
        e.write(data, struct.pack('<IBBBB', 6, 0, 0, number, value))
        p.call('cfw_midi_' + ports[port], devices[port], data)
        assert trace.pop() == (clock, 16 * port, 6, number, value)

    for port, name in enumerate(ports):
        e.stub(b.sym('fw_midi_' + name), stock(port))
        cc(port, 74, 31)
        assert e.cstr(p.call('cfw_jam_port', port)).strip().lower() == name
    assert not trace

    def tick(now):
        nonlocal clock
        clock = now
        e.w32(mx + 4, now)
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

    def press(key, up=False):
        assert p.call('cfw_jam_pad', p.app + b.APP_LISTENER, key, int(up))

    def pad(key, up=False):
        press(key, up)
        tick(clock + 128)

    def attack(pitch, route=0, row=0):
        e.w8(at['source'], row + 9)
        p.call('cfw_jam_route', route, pitch, 100, clock, BEAT)
        e.w8(at['source'], 0)

    stop()
    e.w32(sel + b.SEL_TRACKS, 0)
    for key in (ECHO, LOOP):
        assert not p.call('cfw_jam_pad', p.app + b.APP_LISTENER, key, 0)
        assert not e.r32(at['request'])
    e.w32(sel + b.SEL_TRACKS, 256)
    print(profile, 'no selection, both pad presses returned to stock')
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
        expected = [(172 * 128, 0, 5, 60, 0), (172 * 128, ch, 4, 60, 100)]
        assert trace[-2:] == (expected[::-1] if legacy else expected), trace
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

    def history():
        # Duration becomes an absolute deadline on playback. Compare the
        # recorded attack time, route, pitch, velocity and row in each slot.
        mem = bytes(e.mu.mem_read(at['hist'], 32 * 16))
        return [(mem[i:i+4], mem[i+8:i+12]) for i in range(0, len(mem), 16)]

    for output in (0, 16):
        for case in ('switch', 'mute', 'cc-before', 'cc-after'):
            tick(0)
            for n in (60, 61):
                attack(n, output)
            tick(126 * 128)
            pad(ECHO)
            for n in range(60, 73):
                attack(n, output)
            tick(171 * 128)
            assert trace == [(clock, output, 4, n, 70) for n in range(60, 72)]
            stored = history()
            if case == 'mute':
                e.w8(at['mute'], 1)
            press(LOOP)
            if case == 'cc-before':
                cc(output // 16, 123)
            tick(172 * 128)
            offs = [(clock, output, 5, n, 0) for n in range(60, 72)]
            ons = [(clock, output, 4, n, 100) for n in (60, 61)] if case in ('switch', 'cc-after') else []
            assert trace[12:] == (ons + offs if legacy else offs + ons), trace
            if case != 'cc-before':
                assert history() == stored and e.r8(at['frozen'])
            if case == 'cc-after':
                cc(output // 16, 123)
            if case.startswith('cc-'):
                tick(clock + 128)
                assert not e.r32(at['request']) and not e.r8(at['frozen'])
                remaining = trace[12 + len(offs) + len(ons):]
                assert remaining == [(clock, output, 5, n, 0) for _, _, _, n, _ in ons]
            stop()
            pad(ECHO, True)
            pad(LOOP, True)
            e.w8(at['mute'], 0)
            assert not trace
        order = '2 Ons before 12 Offs' if legacy else '12 Offs before 2 Ons'
        print(profile, ports[output // 16], order, 'plus mute and CC123 before and after the switch')

    tick(0)
    attack(60)
    tick(171 * 128)
    pad(LOOP)
    pad(ECHO)
    attack(60)
    tick(217 * 128)
    assert trace == [(172 * 128, 0, 4, 60, 100), (173 * 128, 0, 5, 60, 0), (217 * 128, 0, 4, 60, 70)], trace
    pad(LOOP, True)
    pad(ECHO, True)
    assert trace[-1] == (219 * 128, 0, 5, 60, 0)
    stop()

    tick(0)
    attack(60)
    tick(170 * 128)
    pad(12)  # Cutoff
    pad(LOOP)
    assert trace == [(171 * 128, 0, 6, 74, 20), (172 * 128, 0, 4, 60, 100), (172 * 128, 0, 6, 74, 31)], trace
    trace[:] = [ev for ev in trace if ev[2] != 6]
    pad(12, True)
    pad(LOOP, True)
    stop()

    tick(0)
    attack(60)
    tick(171 * 128)
    pad(LOOP)
    pad(LOOP + 1)
    assert trace == [(172 * 128, 0, 4, 60, 100), (173 * 128, 0, 5, 60, 0)], trace
    for _ in range(172):
        tick(clock + 128)
    assert trace[-1] == (344 * 128, 0, 4, 60, 100), trace
    pad(LOOP, True)
    pad(LOOP + 1, True)
    stop()
    print(profile, 'Loop to Echo, Motion restore and Loop to reverse Loop order unchanged')

    # Real sequencer decision path. The note generator records calls only.
    hits = []
    step = 0x20026000
    e.w32(step, e.fake_vtable({b.STEP_VT_IS_ON: (lambda *_: 1, 'is on')}))
    e.stub(b.sym('fw_trigger_step'), lambda *_: hits.append(e.r8(at['source'])))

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
    print(profile, 'PASS single-effect handover, saved bytes unchanged')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--legacy-order', action='store_true')
    args = parser.parse_args()
    for target in (PLUS, RT, K66):
        run(args.root, target, args.legacy_order)
