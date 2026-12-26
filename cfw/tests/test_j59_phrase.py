#!/usr/bin/env python3
"""J59 / J74. Existing Line tables and two independent Hits clocks.

python3 cfw/tests/test_j59_phrase.py BUILD_ROOT
The ARM trigger is real. A stub marks each sounding step as one attack.
The stock transport, panel and the physical MIDI driver are out of scope.
The pitch/velocity reader is exercised in the captured attack context.
"""

import hashlib
from itertools import product
from pathlib import Path
import sys

from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


# C05 ARM struct jam. Phase and grid offsets are checked in jam.h.
SOURCE, GRID_PITCH, LINE_STEP, LINE = 71, 1457, 1468, 1472
ADVANCE, GROOVE, PHRASE = 1476, 1480, 1484
PHASE, KEY, ATTACKED, INDEX = 4060, 4069, 4070, 4071
PITCH = ((0,), (0, 1, 2, -1, 0), (0, -1, -2), (0, 1, 2, 3, 2, 1, -1))
PITCH += ((0, 2, 0, 1, -1), (0, -2, 0, -1, 1), (0, 1, 3, 2, -2), (0, -1, -3, -2, 2),
          (0, 2, 1, 0, 3, -1, 1), (0, -2, -1, 0, -3, 1, -1),
          (0, 1, 0, 2, 0, 3, 2), (0, -1, 0, -2, 0, -3, -2))
ACCENT = ((0,), (24, -12, 0), (22, 0, -16, 14, -8), (24, -8, 0, 16, -14, 8, -6))


def check(root, profile):
    folder = root / (PLUS if profile == PLUS else K66)
    image = folder / ('PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf')
    print(profile, image.name, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    saved = p.load()
    e, b = p.e, p.b
    jam = p.call('cfw_jam_state')
    assert jam
    e.w32(b.sym('fw_app_obj') + b.APP_PATMGR + b.PM_PROJECT, p.project)
    chromatic = next(i for i in range(39) if e.r16s(b.sym('fw_scale_masks') + 2*i) == 0xfff)
    e.w32(p.project + b.PROJ_SCALE, chromatic)
    buf = 0x2001c000
    e.w32(jam, buf)
    vt = e.fake_vtable({0x0c: (lambda cpu, step, *_: cpu.r32(step+4), 'is_on')})

    def cell(track, col):
        return buf+track*b.BUF_TRACK_STRIDE+b.BUF_STEP0+col*b.BUF_STEP_SIZE

    for track in (8, 9):
        for col in range(16):
            step = cell(track, col)
            e.w32(step, vt)
            e.w32(step+4, int(track == 8 or col % 2 == 0))
            e.w32(step+b.STEP_MASK, (1 << 31) | (1 << b.SP_NOTE))

    def payload():
        return bytes(e.mu.mem_read(cell(8, 0), 2*b.BUF_TRACK_STRIDE))

    original = payload()
    contexts = []
    def stock(cpu, st, ctx, *_):
        if cpu.r32(st+4):
            assert cpu.r32(jam+LINE_STEP) == st
            contexts.append((cpu.r8(jam+SOURCE), cpu.r8(jam+KEY),
                             cpu.r8(jam+INDEX), cpu.r8(jam+GRID_PITCH)))
            cpu.w8(jam+ATTACKED, 1)
        return 0
    e.stub(b.sym('fw_trigger_step'), stock)

    def values(step, source, index):
        # The real trigger clears these two fields on return.
        e.w32(jam+LINE_STEP, step)
        e.w8(jam+SOURCE, source)
        assert e.r8(jam+INDEX) == index
        note = p.signed('cfw_line_param', step, b.SP_NOTE, 60)
        velocity = p.signed('cfw_line_param', step, b.SP_VOLUME, 80)
        e.w32(jam+LINE_STEP, 0)
        e.w8(jam+SOURCE, 0)
        return note, velocity

    e.w32(jam+LINE, 9)  # All MIDI
    e.w32(jam+ADVANCE, 1)
    e.w32(jam+GROOVE, 2)
    ranks = [0, 0]
    points = []
    for pos in range(211):
        shape = 10 if 43 <= pos < 87 else 5
        e.w32(jam+PHRASE, shape)
        for row, track in enumerate((8, 9)):
            st = cell(track, pos % 16)
            contexts.clear()
            p.call('cfw_jam_trigger', st, buf+track*b.BUF_TRACK_STRIDE+b.BUF_CTX, 0, st, 1)
            if row == 0 or pos % 2 == 0:
                index = ranks[row] % 210
                assert contexts == [(track+1, 1, index, 1)], (row, pos, contexts)
                note, velocity = values(st, track+1, index)
                assert note == 60+PITCH[shape][index % len(PITCH[shape])]
                assert velocity == 80+ACCENT[2][index % 5]
                if pos in (0, 35, 42, 43, 44, 86, 87, 88, 208, 209, 210):
                    points.append((track+1, pos+1, index, note, velocity))
                ranks[row] += 1
            else:
                assert not contexts
            assert list(e.mu.mem_read(jam+PHASE, 8)) == [k % 210 for k in ranks] + [0]*6
    assert ranks == [211, 106]
    assert payload() == original and bytes(e.mu.mem_read(p.save, SIZE)) == saved
    # Cover all Phrase and Groove presets at every valid phase. Index 210 wraps to 0.
    st = cell(8, 0)
    for shape, groove in product(range(len(PITCH)), range(len(ACCENT))):
        e.w32(jam+GROOVE, groove)
        e.w32(jam+PHRASE, shape)
        for index in range(210):
            e.w8(jam+INDEX, index)
            note, velocity = values(st, 9, index)
            assert note == 60+PITCH[shape][index % len(PITCH[shape])]
            assert velocity == max(1, min(127, 80+ACCENT[groove][index % len(ACCENT[groove])]))
    assert payload() == original and bytes(e.mu.mem_read(p.save, SIZE)) == saved
    # Pitch LEDs yield to accents in Grid. Hits has no fixed pitch column.
    for shape, groove in product(range(len(PITCH)), range(len(ACCENT))):
        e.w32(jam+GROOVE, groove)
        e.w32(jam+PHRASE, shape)
        for pos in range(64):
            d = PITCH[shape][pos % len(PITCH[shape])]
            g = ACCENT[groove][pos % len(ACCENT[groove])]
            e.w32(jam+ADVANCE, 0)
            ptr = p.call('cfw_line_led', 0, pos)
            rgb = bytes(e.mu.mem_read(ptr, 3)).hex() if ptr else None
            expected = 'ff1880' if g > 0 else '48085a' if g < 0 else '00af90' if d else None
            assert rgb == expected, (shape, groove, pos, rgb, expected)
            e.w32(jam+ADVANCE, 2)
            assert not p.call('cfw_line_led', 0, pos)
    e.w32(jam+GROOVE, 0)
    e.w32(jam+PHRASE, 4)
    e.w8(jam+KEY, 2)
    assert values(st, 9, 209)[0] == 61  # Deja 5 A last degree reversed by Fill
    e.w8(jam+KEY, 1)
    e.w32(jam+1428, 1)  # Cycles MIDI 1
    e.w32(jam+1432, 9)  # Up 1
    e.w8(jam+1448, 1)
    e.w8(jam+INDEX, 1)
    assert values(st, 9, 1)[0] == 63  # Up 1 then Deja 5 A +2
    assert payload() == original and bytes(e.mu.mem_read(p.save, SIZE)) == saved
    print('PASS 3072 Grid LED reads, 3072 Hits Mirror LED reads, Mirror and Cycle plus Phrase')
    print('PASS', profile, 'hits per track', ranks, len(PITCH)*len(ACCENT)*210, 'preset positions', points)
    return hashlib.sha256(repr(points).encode()).hexdigest()


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print('Suite', hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    rows = [check(Path(sys.argv[1]), profile) for profile in (PLUS, RT, K66)]
    assert len(set(rows)) == 1
    print('PASS identical musical checkpoints', rows[0])
