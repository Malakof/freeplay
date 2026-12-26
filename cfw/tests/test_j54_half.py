#!/usr/bin/env python3
"""J54. Local depth follows the matching Sample Start, preserving its neighbour.

Pass a release build folder. This linked ARM test supplies the Sample
target table and grid attacks. See vdev_j54_start for the real trigger.
"""
import hashlib
from pathlib import Path
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, LFO, AMOUNT, FILTER, SIZE
from test_j44_sets import jam_layout
from test_j59_phrase import SOURCE, GRID_PITCH


def run(root, profile):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    e, b = p.e, p.b
    fields = jam_layout(profile)
    fixture = bytearray(p.load())
    fixture[580:588] = bytes([254, 147, 229, 0, 3, 0, 0, 0])
    fixture[LFO:LFO + 8] = bytes([4, 0, 1, 5, 100, 0, 0, 0])
    for t in (0, 1):
        fixture[AMOUNT + 14*t + FILTER] = 50
    assert p.load(bytes(fixture)) == fixture
    jam = p.call('cfw_jam_state')
    ctl = jam+fields['trg_half']
    assert not e.r32(ctl)

    def target(_, inst, i, *_args):
        return inst + 132 if i == 8 else inst + 148 if i == 9 else inst + 64 if i == 1 else 0

    voices = [e.alloc(1024) for _ in range(2)]
    vt = e.fake_vtable({0x18: (target, 'sample target')})
    for i, inst in enumerate(voices):
        e.w32(p.save + SIZE + 4*i, inst)
        e.w32(inst, vt)
        e.write(inst+64, struct.pack('<6h', 0, 500, 0, 0, 0, 1000))

    def block():
        e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis'))+3)
        p.call('cfw_mod_block', voices[0] + b.INST_READER)
        return tuple(p.signed('cfw_mod_live_t', FILTER, t) for t in range(2))

    def hit(voice, flag, off=132, source=None):
        e.w8(jam+GRID_PITCH, flag)
        e.w8(jam+SOURCE, voice+1 if source is None else source)
        assert p.call('cfw_mod_note', voices[voice]+off, 123) == 123
        e.w8(jam+SOURCE, 0)
        e.w8(jam+GRID_PITCH, 0)

    hit(0, 3)
    hit(1, 1)
    assert block() == (499, 499)
    e.w32(ctl, 1)
    hit(0, 3, 148)
    assert block() == (499, 499)
    hit(0, 3, source=2)
    assert block() == (499, 499)
    hit(0, 3)
    assert block() == (249, 499)
    hit(1, 3)
    assert block() == (249, 249)
    hit(1, 0)
    assert block() == (249, 499)
    hit(0, 3)
    hit(0, 1)
    assert block() == (499, 499)
    hit(0, 3)
    assert block() == (249, 499)
    p.call('cfw_half_reset')
    assert block() == (499, 499)
    hit(0, 3)
    assert block() == (249, 499)
    e.w32(ctl, 0)
    assert block() == (499, 499)
    assert bytes(e.mu.mem_read(p.save, SIZE)) == fixture
    # Compare a complete grid page at each of the 16 settings, plus Off.
    buf = 0x2001c000
    e.w32(jam, buf)
    st = e.fake_vtable({0x0c: (lambda cpu, step, *_: 1, 'is_on')})

    marks = []

    def stock(cpu, step, ctx, *_):
        assert cpu.r8(jam+SOURCE) == row+1
        marks.append(cpu.r8(jam+GRID_PITCH) == 3)
        assert marks[-1] == (sequenced and choice == col % 16 + 1)
        return 0
    e.stub(b.sym('fw_trigger_step'), stock)
    sequenced = True
    row = 0
    for choice in range(17):
        e.w32(ctl, choice)
        for col in range(64):
            step = buf+b.BUF_STEP0+col*b.BUF_STEP_SIZE
            e.w32(step, st)
            e.w32(step+b.STEP_MASK, 1 << 31)
            p.call('cfw_jam_trigger', step, buf+b.BUF_CTX, 0, step, 1)
            assert not e.r8(jam+GRID_PITCH) and not e.r8(jam+SOURCE)
    assert bytes(e.mu.mem_read(p.save, SIZE)) == fixture
    assert len(marks) == 1088 and sum(marks) == 64
    # A rejected Fill step and a manual hit at the chosen grid address.
    code = 0x1f003
    e.w8(step+b.STEP_CX2, code & 255)
    e.w8(step+b.STEP_MASK+2, (code >> 3) & 224)
    e.w8(step+b.STEP_MASK+3, 128 | ((code >> 11) & 15) | ((code >> 10) & 96))
    assert p.call('cfw_gate_of', step) == 3
    p.call('cfw_jam_trigger', step, buf+b.BUF_CTX, 0, step, 1)
    assert len(marks) == 1088
    sequenced = False
    e.w32(step+b.STEP_MASK, 1 << 31)
    p.call('cfw_jam_trigger', step, buf+b.BUF_CTX, 0, step, 0)
    assert len(marks) == 1089 and not marks[-1]
    # Pulse/Swap may provide another object. Follow track 8's visited
    # column even when the supplied step on the same row has another index.
    row, sequenced, col = 7, True, 15
    track = buf+row*b.BUF_TRACK_STRIDE
    other = track+b.BUF_STEP0
    e.w32(other, st)
    e.w32(other+b.STEP_MASK, 1 << 31)
    p.call('cfw_jam_trigger', other, track+b.BUF_CTX, 0, other+col*b.BUF_STEP_SIZE, 1)
    assert len(marks) == 1090 and marks[-1]
    print('PASS 1088 columns, Fill rejection, manual hit, track 8 substitution, Start, End, Off and reset')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    for profile in (PLUS, RT, K66):
        run(Path(sys.argv[1]), profile)
