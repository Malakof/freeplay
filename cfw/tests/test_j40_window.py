#!/usr/bin/env python3
"""Compare a bounded Loop model with the linked C05 ring. No firmware changes.

Run with a C05 release directory. Projections describe event payload only.
"""
from collections import Counter
import struct
import sys
from pathlib import Path
from test_j23_lfo import Probe, PLUS, RT, K66
from test_j44_sets import jam_layout

BEAT, MASK = 22050, 0xffffffff  # samples at 120 BPM, wrap like uint32_t
LIVE = struct.Struct('<IIBBBB')  # at, duration, route, pitch, velocity, row
FROZEN = struct.Struct('<IBBBBBBBB')  # off, gate, age, position, on, route, pitch, velocity, row
assert LIVE.size == FROZEN.size == 12


def project(events, now, slots=None, window=BEAT):
    out = []
    for at, duration, route, pitch, vel, row in events[-slots:] if slots else events:
        elapsed = (now - at) & MASK
        if not 0 < elapsed <= window:
            continue
        age = 1 + (elapsed * 96 - 1) // BEAT
        gate = duration * 96 // BEAT if 0 < duration <= BEAT else 0
        pos = (96 - age % 96) % 96
        fields = 0, gate, age, pos, 0, route, pitch, vel, row
        record = FROZEN.pack(*fields)
        assert FROZEN.unpack(record) == fields
        out.append((route, pitch, gate, age, pos))
    return sorted(out)


def run(root, profile):
    p = Probe(root, profile)
    p.load()
    e = p.e
    del e.stubs[p.sym["cfw_jam_stop"] & ~1]
    j = p.call('cfw_jam_state')
    at = {k: j + off for k, off in jam_layout(profile).items()}
    hist = at['hist[0].on'] - 15
    trace = []
    e.stub(p.sym['cfw_jam_send'], lambda cpu, ch, kind, n, vel: trace.append((ch, kind, n)) or 0)

    def attack(event, schedule=False):
        t, dur, route, pitch, vel, row = event
        assert LIVE.unpack(LIVE.pack(*event)) == event
        e.w8(j + 71, row + 9)
        p.call('cfw_jam_route', route, pitch, vel, t, BEAT)
        e.w8(j + 71, 0)
        if dur and not schedule:
            p.call('cfw_loop_off', j, route, pitch, (t + dur) & MASK)

    for count in (32, 33, 40, 42, 43, 64):
        for spacing in (220, 470):
            now = 768  # the previous part of the phrase crosses uint32 wrap
            p.call('cfw_jam_stop')
            p.call('cfw_jam_audio', (now - 36000) & MASK, BEAT)
            trace.clear()
            events = [((now - (count - i) * spacing) & MASK, 0 if i % 7 == 0 or i + 1 == count else 400,
                       i % 2, 32 + i, 90, 0) for i in range(count)]
            order = []
            for event in events:
                t, dur = event[:2]
                age = (now - t) & MASK
                order.append((-age, True, event))
                if dur:
                    assert age > dur
                    order.append((dur - age, False, event))
            for _, on, event in sorted(order):
                if on:
                    attack(event, True)
                else:
                    t, dur, route, pitch = event[:4]
                    p.call('cfw_loop_off', j, route, pitch, (t + dur) & MASK)
            assert any(t + dur > MASK for t, dur, *_ in events)
            e.w32(at['request'], 0x10121)
            p.call('cfw_jam_audio', now, BEAT)
            got = []
            for slot in range(32):
                data = bytes(e.mu.mem_read(hist + slot * 16, 16))
                if data[14] != 255:
                    got.append((data[8], data[9], data[12], data[13], data[14]))
            reference = project(events, now)
            current = project(events, now, 32)
            compact = project(events, now, 42)
            half = project(events, now, 32, BEAT // 2)
            assert sorted(got) == current and {r[2] for r in got} == {0, 1}
            assert set(current) <= set(compact) <= set(reference)
            if count <= 32:
                assert reference == compact == current
            for t in range(128, BEAT, 128):
                p.call('cfw_jam_audio', now + t, BEAT)
            e.w32(at['request'], 0)
            p.call('cfw_jam_audio', now + BEAT + 128, BEAT)
            active = Counter()
            for route, kind, pitch in trace:
                assert kind in (4, 5)
                active[route, pitch] += 1 if kind == 4 else -1
                assert active[route, pitch] >= 0
            assert not any(active.values())
            assert {(ch, n) for ch, k, n in trace if k == 4} == {(ch, n) for ch, n, *_ in current}
            print(profile, 'burst', count, 'spacing', spacing, 'reference/current/compact/half',
                  len(reference), len(current), len(compact), len(half))

    # Evict an outstanding attack, insert a duplicate, then send its older Off.
    for old_off in (False, True):
        p.call('cfw_jam_stop')
        p.call('cfw_jam_audio', 0, BEAT)
        attack((100, 0, 0, 33, 80, 0))
        for k in range(31):
            attack((200 + k * 160, 128, 1, 40 + k, 87, 0))
        attack((5400, 0, 0, 33, 81, 0))
        if old_off:
            p.call('cfw_loop_off', j, 0, 33, 5900)
        p.call('cfw_loop_off', j, 0, 33, 9400)
        durations = [e.r32(hist + i * 16 + 4) for i in range(32) if e.r8(hist + i * 16 + 9) == 33]
        assert durations == ([500] if old_off else [4000]), durations
        trace.clear()
        e.w32(at['request'], 0x10121)
        timeline = []
        for t in range(0, 5000, 128):
            p.call('cfw_jam_audio', 5400 + BEAT + t, BEAT)
            timeline.extend((t, *item) for item in trace)
            trace.clear()
        assert timeline == [(0, 0, 4, 33), (512 if old_off else 3968, 0, 5, 33)], timeline
        print(profile, 'duplicate, earlier Off', old_off, 'stored', durations, 'replayed', timeline)
    # The upper duration byte aliases "on" before conversion. A real port
    # would need a phase guard at every end() and deadline check.
    dormant = LIVE.pack(0, 0x01000000, 0, 60, 127, 0)
    assert FROZEN.unpack(dormant)[4] == 1
    print(profile, 'LIMIT older Off shortens retained duplicate after eviction')
    print(profile, 'PASS C05 capture and balanced replay, host projections only, alias reproduced')


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        run(Path(sys.argv[1]), target)
