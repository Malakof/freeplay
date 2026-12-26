#!/usr/bin/env python3
"""J74. One 4x4 offset per attack, independent of Groove's 210-position clock.

Exercise the linked ARM trigger and parameter hooks. The stock stub
marks whether an attack happened. Pass a release build folder.
"""
from pathlib import Path
import hashlib
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j44_sets import jam_layout
from test_j59_phrase import SOURCE, LINE_STEP, LINE, ADVANCE, GROOVE, PHRASE, PHASE, KEY, ATTACKED, INDEX, ACCENT


def check(root, profile):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    saved = p.load()
    fields = jam_layout(profile)
    e, b = p.e, p.b
    jam = p.call('cfw_jam_state')
    e.w32(b.sym('fw_app_obj') + b.APP_PATMGR + b.PM_PROJECT, p.project)
    chromatic = next(i for i in range(39) if e.r16s(b.sym('fw_scale_masks') + 2*i) == 0xfff)
    e.w32(p.project + b.PROJ_SCALE, chromatic)
    buf = 0x2001c000
    e.w32(jam, buf)
    vt = e.fake_vtable({0x0c: (lambda cpu, step, *_: 1, 'is_on')})

    def stock(cpu, st, ctx, *_):
        assert cpu.r32(jam+LINE_STEP) == st
        cpu.w8(jam+ATTACKED, count)
        return 0
    e.stub(b.sym('fw_trigger_step'), stock)
    e.w32(jam+LINE, 9)
    e.w32(jam+ADVANCE, 1)
    e.w32(jam+GROOVE, 3)
    e.w32(jam+PHRASE, 14)
    ranks = [0]*8
    for hit in range(226):
        for row in (0, 1, 7):
            count = 0 if row == 1 and hit % 3 == 0 else 2 if row == 7 else 1
            r = ranks[row]
            base = buf + (row+8)*b.BUF_TRACK_STRIDE
            st = base + b.BUF_STEP0 + hit % 16 * b.BUF_STEP_SIZE
            e.w32(st, vt)
            e.w32(st+b.STEP_MASK, (1 << 31) | (1 << b.SP_NOTE))
            p.call('cfw_jam_trigger', st, base+b.BUF_CTX, 0, st, 1)
            assert e.r8(jam+INDEX) == r % 210
            e.w32(jam+LINE_STEP, st)
            e.w8(jam+SOURCE, row+9)
            x, y = (0, 1, -1, 2)[r % 4], (0, 1, -1, -2)[r // 4 % 4]
            for pitch in (60, 67):
                assert p.signed('cfw_line_param', st, b.SP_NOTE, pitch) == pitch+x+y
            assert p.signed('cfw_line_param', st, b.SP_VOLUME, 80) == 80 + ACCENT[3][r % 7]
            e.w32(jam+LINE_STEP, 0)
            e.w8(jam+SOURCE, 0)
            ranks[row] += bool(count)
            assert e.r32(jam+fields['melody']) == sum((n % 16) << (4*k) for k, n in enumerate(ranks))
            assert list(e.mu.mem_read(jam+PHASE, 8)) == [n % 210 for n in ranks]
    e.w32(jam+GROOVE, 0)
    e.w32(jam+ADVANCE, 0)
    for col in range(64):
        x, y = (0, 1, -1, 2)[col % 4], (0, 1, -1, -2)[col // 4 % 4]
        assert bool(p.call('cfw_line_led', 0, col)) == bool(x+y)
    melody = jam+fields['melody']
    count = 1

    def fire(mode, track=2, advance=1, col=0):
        e.w32(jam+LINE, track)
        e.w32(jam+ADVANCE, advance)
        e.w32(jam+PHRASE, mode)
        base = buf + (track+7)*b.BUF_TRACK_STRIDE
        st = base + b.BUF_STEP0 + col*b.BUF_STEP_SIZE
        e.w32(st, vt)
        e.w32(st+b.STEP_MASK, (1 << 31) | (1 << b.SP_NOTE))
        p.call('cfw_jam_trigger', st, base+b.BUF_CTX, 0, st, 1)
        return e.r32(melody), (e.r8(jam+KEY) >> 2) - 8

    assert fire(14) == (16, 0)
    assert fire(12)[0] == 0
    e.w32(melody, 60 | 62 << 7)
    assert fire(13)[0] == 0
    e.w32(melody, 60 | 62 << 7)
    assert fire(14) == (16, 0)
    assert fire(15)[0] == 32
    assert fire(16)[0] == 48
    assert fire(14) == (64, 2)
    assert fire(14, track=3) == (256, 0)
    # The probe stubs the panel Stop. Raise its real audio cancellation flag.
    e.w8(jam+fields['cancel'], 1)
    p.call('cfw_jam_audio', 0, 0)
    assert fire(14, track=3) == (256, 0)
    for mode in (14, 15, 16):
        for col in range(16):
            n, move = fire(mode, advance=0, col=col)
            assert not n and bool(move) == bool(p.call('cfw_line_led', 1, col))
        e.w8(jam+fields['fill'], 1)
        for i in range(4):
            n, move = fire(mode, advance=2)
            assert (e.r8(jam+KEY) & 3) == 2 and n == 16*(i+1)
        e.w8(jam+fields['fill'], 0)
    print('PASS trigger transitions Same/Contra, XY/Shape continuity, target, Stop flag, Grid, Mirror')
    assert bytes(e.mu.mem_read(p.save, SIZE)) == saved
    print('PASS 226 visits, attack totals', ranks, '64 Grid LEDs, 16-position wrap through 210, one move per chord')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    for profile in (PLUS, RT, K66):
        check(Path(sys.argv[1]), profile)
