#!/usr/bin/env python3
"""Compare two linked sample voices sharing an LFO, with and without TRG."""
from pathlib import Path
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, LFO, AMOUNT, FILTER, SIZE, UNI, BI


def run(root, profile):
    p = Probe(root, profile)
    e, b = p.e, p.b
    fixture = bytearray(p.load())
    fixture[580:588] = bytes([0, 100, 25, 100, 10, 11, 12, 13])
    assert p.load(bytes(fixture)) == fixture
    p.call('cfw_lfo_trigger', 0, 3)
    assert bytes(e.mu.mem_read(p.save + 580, 8)) == bytes([254, 147, 229, 0, 3, 0, 0, 0])
    fixture[580:588] = bytes([254, 147, 229, 8, 0, 0, 0, 0])
    fixture[LFO:LFO + 8] = bytes([0, 0, 72, 5, 100, 0, 0, 0])
    for t in (0, 1):
        fixture[AMOUNT + 14 * t + FILTER] = 50
    assert p.load(bytes(fixture)) == fixture
    ram = b.sym('cfw_ram')
    e.w8(ram + 0x31, 5)
    p.call('cfw_lfo_enter', 0)
    for value in (b.IN_PRESS, b.IN_RELEASE):
        assert p.call('cfw_lfo_input', b.IN_PAD, b.SELECT_COL, value)
    assert p.call('cfw_lfo_input', b.IN_ENC, 0, 4)
    e.w8(ram + 50, 1)
    for value in (b.IN_PRESS, b.IN_RELEASE):
        assert p.call('cfw_lfo_input', b.IN_KEY, b.BTN_CLICK, value)
    e.w8(ram + 50, 0)
    e.w8(ram + 0x31, 0)
    fixture[584] = 1
    assert bytes(e.mu.mem_read(p.save, SIZE)) == fixture, bytes(e.mu.mem_read(p.save + 580, 8))
    assert p.load(bytes(fixture), workspace=True) == fixture

    def target(_, inst, i, *_args):
        return inst + 132 if i == 8 else inst + 148 if i == 9 else inst + 64 if i == 1 else 0

    voices = [e.alloc(1024) for _ in range(2)]
    vt = e.fake_vtable({0x18: (target, 'sample target')})
    for i, inst in enumerate(voices):
        e.w32(p.save + SIZE + 4 * i, inst)
        e.w32(inst, vt)
        e.write(inst + 64, struct.pack('<6h', 0, 500, 0, 0, 0, 1000))

    def block(dt=3):
        e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis')) + dt)
        p.call('cfw_mod_block', voices[0] + b.INST_READER)
        return tuple(e.r16s(inst + 66) for inst in voices)

    def hit(voice, off=132):
        assert p.call('cfw_mod_note', voices[voice] + off, 123) == 123

    def scaled(wave):
        return max(0, min(1000, 500 + ((int((wave >> 1) / 2) * 1000) >> 14)))

    a, bass = block()
    assert a == bass
    for shape in range(7):
        for marker in (BI, UNI):
            e.w8(p.save + LFO, shape)
            e.write(p.save + LFO + 6, marker)
            first = []
            for n in range(35):
                if n % 7 == 0:
                    hit(0)
                hit(1)
                hit(0, 148)
                a, bass = block()
                global_wave = p.signed('cfw_lfo_out', 0)
                assert bass == scaled(global_wave), (n, bass, global_wave)
                if n % 7 == 0:
                    first.append(a)
                    if shape < 5:
                        assert a == scaled(p.signed('cfw_lfo_sample', p.save + LFO, 0, 0)), (n, a)
                    start = p.position(0)[0]
                elif shape < 5:
                    phase = (p.position(0)[0] - start) & 0xffffffff
                    assert a == scaled(p.signed('cfw_lfo_sample', p.save + LFO, phase, 0)), (n, a)
            if shape >= 5:
                assert len(set(first)) > 1, first
    # Cross multiple *local* cycles without a new hit. The global wrap must
    # not pick a different random value before this track wraps.
    completed = 0
    for shape in (5, 6):
        e.w8(p.save + LFO, shape)
        e.write(p.save + LFO + 6, BI)
        hit(0)
        a, _ = block()
        phase0, cycle0 = p.position(0)
        seed = 14 * 5 + shape - 4 + completed + (1 << 20)
        wraps = 0
        for n in range(250):
            a, _ = block()
            phase, cycle = p.position(0)
            wraps = cycle - cycle0 - (phase < phase0)
            expected = p.signed('cfw_lfo_sample', p.save + LFO, (phase - phase0) & 0xffffffff, seed + wraps)
            assert a == scaled(expected), (shape, n, wraps, a, scaled(expected))
        assert wraps >= 2, wraps
        completed += wraps
    # Restart Play in the middle of a local cycle. The test sequencer has
    # no playing buffer, so reattach both voices after each main-loop tick.
    def tick():
        p.call('cfw_mod_tick', p.app)
        for t, inst in enumerate(voices):
            e.w32(p.save + SIZE + 4 * t, inst)

    e.w8(p.save + LFO, 0)
    e.w8(p.save + LFO + 5, 1)
    hit(0)
    block()
    start = p.position(0)[0]
    for _ in range(13):
        block()
    phase = (p.position(0)[0] - start) & 0xffffffff
    p.playing = True
    tick()
    assert p.position(0) == (0, 0)
    a, bass = block()
    assert a != bass and bass == scaled(p.signed('cfw_lfo_out', 0))
    assert a == scaled(p.signed('cfw_lfo_sample', p.save + LFO, (phase + p.position(0)[0]) & 0xffffffff, 0))
    old = p.position(0)
    assert block(100) == (a, bass) and p.position(0) == old
    hit(0)
    assert block(160)[0] == scaled(p.signed('cfw_lfo_sample', p.save + LFO, 0, 0))
    p.playing = False
    tick()
    # Remove the marker without a notification. Never hold the last local value.
    e.w8(p.save + 580, 0)
    for n in range(24):
        a, bass = block()
        assert a == bass, ('orphan TRG', a, bass)
    e.w8(p.save + 580, 254)
    p.call('cfw_lfo_trigger', 0, 1)
    hit(0)
    a, bass = block()
    assert a == bass
    assert e.r8(p.save + 583) == 8 and e.r8(p.save + 584) == 0
    # The first Drift hit in a fresh project is reproducible even after
    # exhausting many cycles on this track in the previous project.
    def fresh_hit(name):
        e.write(p.project + b.PROJ_DIR, b'/\0')
        e.write(p.project + b.PROJ_NAME, name.ljust(32, b'\0'))
        tick()
        assert not any(e.mu.mem_read(p.save + 580, 8))
        e.write(p.save + LFO, bytes([6, 0, 72, 5, 100, 0]) + UNI)
        e.w8(p.save + AMOUNT + FILTER, 50)
        p.call('cfw_lfo_trigger', 0, 1)
        hit(0)
        return block()[0]

    first = fresh_hit(b'New A')
    expected = scaled(p.signed('cfw_lfo_sample', p.save + LFO, 0, (1 << 20) + 1))
    second = fresh_hit(b'New B')
    assert first == second == expected, ('New inherited TRG cycle', first, second, expected)
    # Re-arming restarts the local sequence. Other LFOs use their own seed.
    for _ in range(2):
        p.call('cfw_lfo_trigger', 0, 1)
    hit(0)
    assert block()[0] == first
    e.w8(p.save + AMOUNT + FILTER, 0)
    e.write(p.save + LFO + 8, bytes([6, 0, 72, 5, 100, 0]) + UNI)
    e.w8(p.save + AMOUNT + 14 * 8 + FILTER, 50)
    p.call('cfw_lfo_trigger', 1, 1)
    e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis')) + 250)
    tick()
    hit(0)
    other = scaled(p.signed('cfw_lfo_sample', p.save + LFO + 8, 0, (1 << 24) + (1 << 20) + 1))
    assert block()[0] == other != first
    # Accelerate to the last block of a 16-bit Drift counter. Preserve the
    # actual phase increment from the ARM binary and compare both neighbours.
    fresh_hit(b'Long run')
    # Cross-check the linked Jam pointer against the record layout in mod.c.
    local = p.call('cfw_jam_state') + 4136 + 8 * 2 * 4 * 4
    assert local == p.mod + 9576
    assert e.r32(local) == 0 and e.r32(local + 32) == 1
    block()
    step = e.r32(local)
    assert 0 < step < (1 << 31)
    for count in (65535, 0xffffffff):
        e.w32(local, (-2 * step) & 0xffffffff)
        e.w32(local + 32, count)
        for phase, cycle in ((-step, count), (0, count + 1)):
            a, _ = block()
            seed = ((1 << 20) + cycle) & 0xffffffff
            wave = p.signed('cfw_lfo_sample', p.save + LFO, phase & 0xffffffff, seed)
            assert a == scaled(wave), ('Drift wrap', count, phase, a, scaled(wave))
    print('PASS', profile, 'Shift + click, workspace, 490 dual-voice blocks, 7 shapes, both polarities, Play, gaps, New, re-arm, seeds, 16/32-bit wrap')


if __name__ == '__main__':
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
