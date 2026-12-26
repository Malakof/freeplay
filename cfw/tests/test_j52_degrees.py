#!/usr/bin/env python3
"""J52. Exercise the linked ARM parameter readers, without scheduling notes.

python3 cfw/tests/test_j52_degrees.py BUILD_ROOT
The virtual transport tests independently check what reaches the Jack driver.
"""
from pathlib import Path
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


# Offsets in the 4,116-byte ARM Jam session. grid_pitch occupies former padding.
SOURCE, CYCLES, STYLES, TURNS = 71, 1428, 1432, 1448
GRID_PITCH, LINE_STEP, PHRASE, KEY_LINE, INDEX = 1457, 1468, 1484, 4069, 4071


def walk_major(pitch, delta, root=0):
    """Select the nth available note strictly above or below the input."""
    if not delta:
        return pitch
    sign = 1 if delta > 0 else -1
    choices = [n for n in range(pitch + sign, 128 if delta > 0 else 11, sign)
               if (n - root) % 12 in (0, 2, 4, 5, 7, 9, 11)]
    return choices[abs(delta) - 1] if len(choices) >= abs(delta) else pitch


def run(root, profile):
    p = Probe(root, profile)
    e, b = p.e, p.b
    saved = p.load()
    jam = p.call('cfw_jam_state')
    assert jam
    # Bind the stock project used by cfw_scale_of to the same simulated instance.
    e.w32(b.sym('fw_app_obj') + b.APP_PATMGR + b.PM_PROJECT, p.project)
    major = next(i for i in range(39) if e.r16s(b.sym('fw_scale_masks') + 2*i) == 0xab5)
    e.w32(p.project + b.PROJ_SCALE, major)
    step = e.alloc(b.BUF_STEP_SIZE)
    mask = step + b.STEP_MASK
    e.w32(mask, (1 << 31) | (1 << b.SP_NOTE))
    e.w32(jam + LINE_STEP, step)
    e.w8(jam + SOURCE, 9)
    e.w8(jam + GRID_PITCH, 1)
    e.w32(jam + CYCLES, 1)
    e.w8(jam + TURNS, 1)

    def note(n, address=step):
        return p.signed('cfw_line_param', address, b.SP_NOTE, n)

    def gate_and_velocity():
        return (p.signed('cfw_cycle_param', 1, 120), p.signed('cfw_cycle_param', 0, 80))

    # Old settings keep their indices and their mono gate/velocity behaviour.
    old = ((120, 80), (60, 80), (240, 80), (120, 56), (120, 104),
           (60, 56), (240, 104), (60, 104), (240, 56))
    for style, pair in enumerate(old):
        e.w32(jam + STYLES, style)
        assert gate_and_velocity() == pair and note(61) == 61
    count = 0
    for tonic in (2, 0):
        e.w32(p.project + b.PROJ_ROOT, tonic)
        for style, delta in enumerate((1, -1, 2, -2), 9):
            e.w32(jam + STYLES, style)
            assert gate_and_velocity() == (120, 80)
            for n in range(12, 128):
                actual = note(n)
                assert actual == walk_major(n, delta, tonic), (tonic, style, n, actual)
                count += 1
            for n in (-1, 0, 11, 128):
                assert note(n) == n
    e.w32(jam + STYLES, 9)
    assert note(61) == 62 and note(61, step + b.BUF_STEP_SIZE) == 61
    for offset, disabled in ((SOURCE, 0), (SOURCE, 8), (SOURCE, 17), (GRID_PITCH, 0),
                             (TURNS, 0), (TURNS, 5)):
        original = e.r8(jam + offset)
        e.w8(jam + offset, disabled)
        assert note(61) == 61
        e.w8(jam + offset, original)
    for target in (0, 2):
        e.w32(jam + CYCLES, target)
        assert note(61) == 61
    e.w32(jam + CYCLES, 9)
    assert note(61) == 62
    normal = e.r32(mask)
    for bits in (normal | b.MASK_CXTL, normal & ~(1 << b.SP_NOTE)):
        e.w32(mask, bits)
        assert note(61) == 61
    e.w32(mask, normal)
    # Fall 3 at position 3. Hits Mirror reverses only the second walk.
    e.w32(jam + PHRASE, 2)
    e.w8(jam + INDEX, 2)
    e.w8(jam + KEY_LINE, 1)
    assert note(61) == 59
    e.w8(jam + KEY_LINE, 2)
    assert note(61) == 65
    e.w32(jam + STYLES, 11)
    assert note(125) == 125
    e.w8(jam + KEY_LINE, 1)
    assert note(125) == 122
    assert e.r32(mask) == normal and bytes(e.mu.mem_read(p.save, SIZE)) == saved
    print(profile, 'PASS', count, 'major-scale walks, 9 old styles, target, bounds, automation, Phrase, mirror')


if __name__ == '__main__':
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
