#!/usr/bin/env python3
"""J75. Move one Stack hit, then restore the exact map via the existing Pulse controls.

python3 cfw/tests/test_j75_pins.py BUILD_ROOT
The ARM input handler, distributor, Avoid check and source lookup run on
synthetic Sample rows. Shift is held. There is no panel timing or audio here.
"""
from hashlib import sha256
from pathlib import Path
import sys

from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j61_avoid import AVOID, TOOLS, PULSE, SHIFT


# Length, protection, preparation pin (0 = none), step to pin, destination, initial hits.
# Step numbers here and in the assertions start at 1.
CASES = (
    (15, False, 0, 9, 10, (2, 3, 5, 9, 13)),
    (16, False, 3, 10, 11, (2, 4, 6, 10, 14)),
    (15, True, 0, 10, 11, (1, 3, 6, 10, 13)),
    (16, True, 4, 11, 12, (1, 3, 7, 11, 14)),
    (16, True, 4, 14, 13, (1, 3, 7, 11, 14)),
)


def check(root, profile):
    # RT and K66 use separate maps for the same dual-target Play image.
    image = root / (PLUS if profile == PLUS else K66)
    payload = image / ('PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf')
    print(root.name, profile, payload.name, sha256(payload.read_bytes()).hexdigest())
    d = Probe(root, profile)
    saved = d.load()
    e, b = d.e, d.b
    j = d.call('cfw_jam_state')
    assert j and len(saved) == SIZE
    p, ref = j + PULSE, j + AVOID
    ctrl = b.sym('fw_app_obj') + b.APP_CTRL
    sel = ctrl + b.CTRL_SEL
    buf, mode = 0x2001e000, 0x20008000
    tracks = (0x20008800, 0x20008810)
    messages = []

    def step(track, pos):
        return buf + b.BUF_STEP0 + track*b.BUF_TRACK_STRIDE + (pos-1)*b.BUF_STEP_SIZE

    def read(addr, n):
        return bytes(e.mu.mem_read(addr, n))

    def rows():
        return tuple(read(step(t, 1), 64*b.BUF_STEP_SIZE) for t in (0, 1))

    def turn(knob, delta):
        assert delta
        assert d.call('cfw_pulse_input', b.IN_KNOB, knob, delta & 0xffffffff) == 1
        assert rows() == original and read(d.save, SIZE) == saved
        assert e.r32(sel + b.SEL_TRACKS) == 1
        assert read(p + 16 + length, 64 - length) == tail
        assert e.r8(p) == (0 if knob == 14 else 1), messages[-2:]
        return messages[-1]

    def at(pos):
        delta = pos - 1 - e.r8(p+5)
        if delta:
            assert turn(12, delta) == f'Step {pos}'
        assert e.r8(p+5) == pos - 1

    def pin(pos, enable=True):
        at(pos)
        label = 'Pinned' if enable else 'Free'
        assert turn(13, 1 if enable else -1) == f'{label} {pos}'

    def verify(expected, pinned):
        assert read(p+2, 3) == bytes([length, 5, 1])
        assert read(p+8, 8) == sum(1 << (i-1) for i in pinned).to_bytes(8, 'little')
        assert read(ref, 16) == reserved
        assert read(p+16, length) == bytes(i in expected for i in range(1, length+1))
        for i in range(1, 65):
            st = step(0, i)
            source = d.call('cfw_pulse_source', st)
            assert source == (step(0, 1) if i in expected else 0 if i == 1 else st)

    # Synthetic rows have virtual methods outside the firmware's code range.
    valid = set(tracks) | {step(t, i) for t in (0, 1) for i in range(1, 65)}
    e.stub(d.sym['cfw_step_ok'], lambda cpu, ptr, *_: int(ptr in valid))
    e.stub(d.sym['cfw_colors_refresh_pads'], lambda *_: 0)
    e.stub(d.sym['cfw_toast'], lambda cpu, msg, *_: messages.append(cpu.cstr(msg)))
    e.w32(buf, e.fake_vtable({b.PV_VT_TRACK: (lambda cpu, pv, t, *_: tracks[t], 'track')}))
    trvt = e.fake_vtable({
        b.TRACK_VT_LEN: (lambda cpu, tr, *_: cpu.r32(tr+4), 'length'),
        b.TRACK_VT_SPEED_NUM: (lambda *_: 1, 'speed'),
        b.TRACK_VT_SPEED_DEN: (lambda *_: 1, 'den'),
    })
    stvt = e.fake_vtable({b.STEP_VT_IS_ON: (lambda cpu, st, *_: cpu.r32(st+4), 'on')})
    e.w32(j, buf)
    e.w32(ctrl + b.CTRL_MODE, mode)
    e.w32(mode, b.sym('fw_step_mode_vt'))
    e.w32(sel + b.SEL_PVIEW, buf)
    e.w32(sel + b.SEL_TRACKS, 1)
    e.w8(b.sym('cfw_ram') + SHIFT, 1)
    e.w32(j + TOOLS, 5)

    for length, protect, prep, old, new, baseline in CASES:
        for t, tr in enumerate(tracks):
            e.w32(tr, trvt)
            e.w32(tr+4, length)
            for i in range(1, 65):
                st = step(t, i)
                e.w32(st, stvt)
                e.w32(st+4, int(i in ((5, 9) if t else (1, 64))))
        original = rows()
        e.write(ref, bytes(16))
        e.w32(ref, 2 if protect else 0)
        tail = bytes(range(length, 64))
        e.write(p+16+length, tail)
        fixed = {1, length} if protect else set()
        if protect:
            pin(1)
            pin(length)
            at(1)
        turn(10, 4)
        turn(11, 1)
        reserved = read(ref, 16)
        assert e.r8(ref+12) == (2 if protect else 0)
        assert int.from_bytes(reserved[4:12], 'little') == (0x110 if protect else 0)
        initial = set(baseline)
        verify(initial, fixed)
        seed = read(p, 80)
        if prep:
            pin(prep)
            fixed.add(prep)
            verify(initial, fixed)
        changed = initial - {old} | {new}
        for _ in range(2):
            pin(old)
            verify(changed, fixed | {old})
            pin(old, False)
            verify(initial, fixed)
        if prep:
            pin(prep, False)
        at(1)
        assert read(p, 80) == seed
        assert turn(14, -1) == 'Pulses off'
        assert all(d.call('cfw_pulse_source', step(0, i)) == step(0, i) for i in range(1, 65))
        print('PASS', profile, length, 'protected', protect, 'prep', prep, sorted(initial), '->',
              sorted(changed), 'twice, exact return and discard')
    # Reducing free positions can wrap rotation or clamp the count. Restoring
    # free positions does not reverse either change.
    e.w32(ref, 0)
    for rotation in (15, 14):
        turn(10, 4)
        turn(11, rotation)
        assert e.r8(p+4) == rotation
        pin(3)
        if rotation == 14:
            assert e.r8(p+4) == 14
            pin(10)
            assert e.r8(p+4) == 0
            pin(10, False)
        assert e.r8(p+4) == 0
        pin(3, False)
        assert e.r8(p+4) == 0
        turn(14, -1)
    turn(10, 15)
    assert e.r8(p+3) == 16
    pin(3)
    pin(3, False)
    assert e.r8(p+3) == 15
    print('LIMIT', profile, 'Rotate 15 with one pin or 14 with two wraps to 0,',
          '16 hits with one pinned rest drops to 15. Unpin keeps these changes.')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
