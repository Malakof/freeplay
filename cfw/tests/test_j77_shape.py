#!/usr/bin/env python3
"""J77. Replay the linked Shape clock under changing Sample activity.

Pass one release build folder. The stock attack stub counts active voices.
No panel, timing or physical output claims.
"""
from pathlib import Path
import hashlib
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, BI, UNI, LFO, AMOUNT, FILTER, SIZE
from test_j77_clock import degree
from test_j59_phrase import SOURCE, LINE_STEP, LINE, ADVANCE, PHRASE, ATTACKED


def check(root, profile):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    data = bytearray(p.load())
    offset = LFO+3*8
    data[offset:offset+8] = bytes([0, 1, 72, 5, 100, 1])+BI
    data[AMOUNT+3*8*14+FILTER] = 50
    assert p.load(bytes(data)) == data
    e, b = p.e, p.b
    jam = p.call('cfw_jam_state')
    e.w32(b.sym('fw_app_obj') + b.APP_PATMGR + b.PM_PROJECT, p.project)
    chromatic = next(i for i in range(39) if e.r16s(b.sym('fw_scale_masks') + 2*i) == 0xfff)
    e.w32(p.project + b.PROJ_SCALE, chromatic)
    e.write(p.target, struct.pack('<6h', 0, 500, 0, 0, 0, 1000))
    e.write(p.project+b.PROJ_TEMPO, struct.pack('<f', 120.0))
    p.playing = True
    buf = 0x2001c000
    e.w32(jam, buf)
    base = buf + 8*b.BUF_TRACK_STRIDE
    vt = e.fake_vtable({0x0c: (lambda cpu, step, *_: 1, 'is_on')})

    def stock(cpu, st, ctx, *_):
        assert cpu.r32(jam+LINE_STEP) == st
        cpu.w8(jam+ATTACKED, 2)
        return 0
    e.stub(b.sym('fw_trigger_step'), stock)
    e.w32(jam+LINE, 1)
    e.w32(jam+ADVANCE, 1)
    samples, filter_values = [], set()
    for length in (8, 16):
        e.w32(jam+PHRASE, 15 if length == 8 else 16)
        for pol in (BI, UNI):
            for shape in range(7):
                for depth in (0, 100):
                    data[offset:offset+8] = bytes([shape, 1, 72, 5, depth, 1])+pol
                    e.write(p.save+offset, bytes(data[offset:offset+8]))
                    moves = []
                    for i in range(32):
                        e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis'))+125)
                        if i % 4:
                            p.call('cfw_mod_tick', p.app)
                        if i >= 16:
                            e.w32(p.save+SIZE, p.inst)
                            p.call('cfw_mod_block', p.inst+b.INST_READER)
                            filter_values.add(e.r16s(p.target+2))
                        phase = p.position(3)
                        x = (i % length) * ((1 << 32)//length)
                        wave = p.signed('cfw_lfo_sample', p.save+offset,
                                        (x*4 if shape >= 5 else x) & 0xffffffff, x >> 30)
                        move = degree(wave, depth)
                        assert abs(move) <= 7 and (pol == BI or move >= 0)
                        moves.append(move)
                        st = base + b.BUF_STEP0 + i % 16 * b.BUF_STEP_SIZE
                        e.w32(st, vt)
                        e.w32(st+b.STEP_MASK, (1 << 31) | (1 << b.SP_NOTE))
                        p.call('cfw_jam_trigger', st, base+b.BUF_CTX, 0, st, 1)
                        # Simulate multiple reads during an attack after Depth changes.
                        e.w32(jam+LINE_STEP, st)
                        e.w8(jam+SOURCE, 9)
                        e.w8(p.save+offset+4, 100-depth)
                        for pitch in (12, 60, 67, 127):
                            wanted = pitch+move if 12 <= pitch+move <= 127 else pitch
                            assert p.signed('cfw_line_param', st, b.SP_NOTE, pitch) == wanted
                        e.w8(p.save+offset+4, depth)
                        e.w32(jam+LINE_STEP, 0)
                        e.w8(jam+SOURCE, 0)
                        assert p.position(3) == phase
                    assert moves[:16] == moves[16:]
                    assert moves[:length] == moves[length:2*length]
                    if not depth:
                        assert moves == [0]*32
                    elif pol == BI and shape == 0 and length == 8:
                        assert moves[:8] == [0,5,7,5,0,-5,-7,-5]
                    assert bytes(e.mu.mem_read(p.save, SIZE)) == data
                    samples.extend(moves)
    assert len(filter_values) > 1
    print('PASS', len(samples), 'attacks, 7 shapes, 2 lengths, Bi/Uni, 0/100, voice change, late ticks, bounds')
    return samples


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    rows = [check(Path(sys.argv[1]), profile) for profile in (PLUS, RT, K66)]
    assert rows[0] == rows[1] == rows[2]
