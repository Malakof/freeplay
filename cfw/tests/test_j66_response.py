#!/usr/bin/env python3
"""J66. Replay the linked route hook and note reader with explicit synthetic step locks.

Pass a release build root. This checks transformation and refusal rules.
Use vdev_j66_order.py --same and --contra for panel and output checks.
"""
from pathlib import Path
from hashlib import sha256
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j44_sets import jam_layout
from test_j59_phrase import SOURCE, GRID_PITCH, LINE_STEP, LINE, PHRASE, KEY, ATTACKED, ADVANCE, INDEX


def check(root, profile):
    p = Probe(root, profile)
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, sha256(image.read_bytes()).hexdigest())
    saved = p.load()
    e, b = p.e, p.b
    jam = p.call('cfw_jam_state')
    fields = jam_layout(profile)
    ref = jam + fields['melody']
    pm = b.sym('fw_app_obj') + b.APP_PATMGR
    e.w32(pm + b.PM_PROJECT, p.project)
    major = next(i for i in range(39) if e.r16s(b.sym('fw_scale_masks') + 2*i) == 0xab5)
    e.w32(p.project + b.PROJ_SCALE, major)
    e.w32(p.project + b.PROJ_ROOT, 0)
    step = e.alloc(b.BUF_STEP_SIZE)
    e.w32(step+b.STEP_MASK, (1 << 31) | (1 << b.SP_NOTE))
    e.w32(jam + LINE_STEP, step)
    e.w32(jam + LINE, 2)
    e.w8(jam + GRID_PITCH, 1)
    e.w8(jam + fields['cancel'], 0)
    locks = {}

    def read(cpu, st, idx, ptr, *_):
        assert st == step
        value = locks[idx]
        if value is None:
            return 0
        cpu.write(ptr, value.to_bytes(2, 'little'))
        return 1

    e.stub(p.sym['cfw_param'], read)
    e.stub(p.sym['cfw_loop_record'], lambda *_: 0)

    def send(note, device=0, chord=0, vel=100, count=1, ch=0):
        locks.update({b.SP_CHORD: chord, b.SP_DEVICE: device})
        e.w8(jam+SOURCE, 9)
        e.w8(jam+KEY, 0)
        e.w8(jam+ATTACKED, count)
        p.call('cfw_jam_route', ch, note, vel, 0, 0)

    def answer(value=48, device=1, chord=0):
        locks.update({b.SP_CHORD: chord, b.SP_DEVICE: device})
        e.w8(jam+SOURCE, 10)
        e.w8(jam+KEY, 1)
        return p.signed('cfw_line_param', step, b.SP_NOTE, value)

    for mode, pitches in [(12, (48, 50, 52, 53)), (13, (48, 47, 45, 43))]:
        e.w32(jam+PHRASE, mode)
        e.w32(ref, 0)
        assert answer() == 48
        for note, wanted in zip((60, 62, 64, 65), pitches):
            send(note)
            assert answer() == answer() == wanted
        assert answer(12) >= 12 and answer(127) <= 127
        e.w32(pm+b.PM_PLAYING, 1)
        assert answer() == 48 and not e.r32(ref)
        e.w32(pm+b.PM_PLAYING, 0)
        for kwargs in (dict(chord=1), dict(chord=None), dict(device=None), dict(device=32),
                       dict(device=1), dict(vel=0), dict(count=2), dict(ch=32)):
            send(60)
            send(62, **kwargs)
            assert answer() == 48 and not e.r32(ref), kwargs
        for kwargs in (dict(device=0), dict(device=16), dict(device=None), dict(device=32),
                       dict(chord=1), dict(chord=None)):
            send(60)
            send(62)
            assert answer(**kwargs) == 48 and not e.r32(ref), kwargs
        for field in ('cancel', 'loop_rows'):
            send(60)
            send(62)
            e.w8(jam+fields[field], 1)
            assert answer() == 48 and not e.r32(ref), field
            e.w8(jam+fields[field], 0)
        send(60)
        send(62)
        assert answer() == pitches[1]
        assert answer(device=2) == 48 and not e.r32(ref)
    e.w32(jam + PHRASE, 12)
    send(59)
    assert answer(12) == 23
    send(68)
    assert answer(127) == 116
    e.w32(jam + ADVANCE, 0)
    for mode in (12, 13):
        e.w32(jam + PHRASE, mode)
        for track in (1, 2, 9):
            e.w32(jam + LINE, track)
            for pos in range(64):
                assert not p.call('cfw_line_led', track-1 if track != 9 else 0, pos)
            if track != 2:
                e.w8(jam + INDEX, 1)
                assert answer() == 48
    assert bytes(e.mu.mem_read(p.save, SIZE)) == saved
    print('PASS Same and Contra, rest, range, changed pattern, source and destination refusals, cancel, Loop, shared route')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    for profile in (PLUS, RT, K66):
        check(Path(sys.argv[1]), profile)
