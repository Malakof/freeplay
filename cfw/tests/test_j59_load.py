#!/usr/bin/env python3
"""Open existing project settings while Line is active, without a reboot.

python3 cfw/tests/test_j59_load.py BUILD_ROOT
The linked mod tick reads synthetic in-memory files. The stock project
loader, physical storage and the audio path are outside this fixture.
"""
import struct
import sys
from pathlib import Path

from test_j23_lfo import AMOUNT, K66, PLUS, RT, SIZE, SIZES, Probe
from test_j59_phrase import ADVANCE, GROOVE, LINE, PHASE, PHRASE


def check(root, profile):
    p = Probe(root, profile)
    default = p.load()
    e, b = p.e, p.b
    j = p.call('cfw_jam_state')
    assert j and len(default) == SIZE == 2376
    now = 33000

    def change(name, op):
        nonlocal now
        e.w32(p.project + 0x18, op)
        e.write(p.project + b.PROJ_NAME, name.encode().ljust(32, b'\0'))
        for delay in (1, 1600):
            now += delay
            e.w32(b.sym('fw_millis'), now)
            p.call('cfw_mod_tick', p.app)
        return bytes(e.mu.mem_read(p.save, SIZE))

    def arm(phrase):
        for field, value in ((LINE, 9), (ADVANCE, 1), (GROOVE, 2), (PHRASE, phrase)):
            e.w32(j + field, value)
        e.write(j + PHASE, bytes([42, 21] + [0] * 6 + [25]))  # last_line = 9 + 16 * Hits

    def state():
        return (e.r32(j + LINE), e.r32(j + ADVANCE), e.r32(j + GROOVE),
                e.r32(j + PHRASE), e.r8(j + PHASE + 8))

    # Distinct Sustain bytes detect a default or stale read, even for the oldest format.
    for i, size in enumerate(SIZES):
        name = f'Legacy{i}'
        path = '/Projects/cfwMod.' + name
        expected = bytearray(default)
        expected[4] = i + 21
        data = expected[:36] + expected[AMOUNT:AMOUNT + 224] if size == 260 else expected[:size]
        struct.pack_into('<I', data, 0, 0x4d4f4634 + i)
        p.files[path] = bytes(data)
        phrase = 1 if i % 2 == 0 else 3
        arm(phrase)
        assert state() == (9, 1, 2, phrase, 25)
        assert change(name, 0) == expected, size
        # The shapes remain available. Line is Off and the next attack re-arms phase.
        assert state() == (0, 1, 2, phrase, 0), (size, state())
        assert p.files[path] == expected, size
    arm(1)
    assert change('Carry', 1) == expected
    assert state() == (9, 1, 2, 1, 25)
    assert p.files['/Projects/cfwMod.Carry'] == expected
    assert change('NoFile', 0) == default and state() == (0, 1, 2, 1, 0)
    print('PASS', profile, len(SIZES), 'project formats and missing file reset Line and last_line,',
          'Save As keeps the session and writes exactly', SIZE, 'bytes')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
