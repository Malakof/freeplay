#!/usr/bin/env python3
"""Pulse Avoid: linked foreground handlers with synthetic pattern and row accessors.

python3 cfw/tests/test_j61_avoid.py BUILD_ROOT
No boot, SD card, audio, or device needed. MIDI row numbers start at 8.
"""
import sys
from pathlib import Path
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j62_stack import priority


PULSE, TOOLS, AVOID = 1492, 1488, 4004
SHIFT = 50


def run(root, profile):
    d = Probe(root, profile)
    d.load()
    e, b = d.e, d.b
    j = d.call('cfw_jam_state')
    p, ref = j + PULSE, j + AVOID
    buf = 0x2001e000
    mode, tracks, vt, trvt, stvt = 0x20008000, 0x20008800, 0x20008c00, 0x20008d00, 0x20008e00
    app = b.sym('fw_app_obj')
    # Keep all sixteen synthetic tracks clear of the transport state.
    assert app + b.APP_PATMGR + b.PM_PLAYING + 4 < buf
    assert buf + 16 * b.BUF_TRACK_STRIDE + 16 < 0x2002a000
    ctrl = app + b.APP_CTRL
    sel = ctrl + b.CTRL_SEL
    log = []

    def data(ptr, count):
        return bytes(e.mu.mem_read(ptr, count))

    def byte(ptr):
        return data(ptr, 1)[0]

    def target_row(t):
        return tracks + 16 * t

    def step(t, i):
        return buf + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE + i*b.BUF_STEP_SIZE

    def note(cpu, st, key, out, _):
        assert key == b.SP_NOTE
        cpu.write(out, bytes([60, 0]))
        return 1

    # Place the virtual methods checked by cfw_step_ok inside the code range.
    # Reuse two unrelated code addresses in this isolated emulator instance.
    e.w32(buf, vt)
    e.w32(vt, e.fake_fn(lambda cpu, pv, t, *_: target_row(t), 'track'))
    e.w32(trvt + b.TRACK_VT_LEN, e.fake_fn(lambda cpu, tr, *_: cpu.r32(tr + 4), 'length'))
    e.w32(trvt + b.TRACK_VT_SPEED_NUM, e.stub(d.sym['cfw_jam_cc'], lambda cpu, tr, *_: cpu.r32(tr + 8)))
    e.w32(trvt + b.TRACK_VT_SPEED_DEN, e.fake_fn(lambda cpu, tr, *_: cpu.r32(tr + 12), 'den'))
    e.w32(stvt + b.STEP_VT_GET_PARAM, e.stub(d.sym['cfw_lfo_where'], note))
    e.w32(stvt + b.STEP_VT_IS_ON, e.fake_fn(lambda cpu, st, *_: byte(st + b.STEP_MASK + 3) >> 7, 'on'))
    e.w32(j, buf)
    e.w32(sel + b.SEL_PVIEW, buf)
    e.w32(ctrl + b.CTRL_MODE, mode)
    e.w32(mode, b.sym('fw_step_mode_vt'))
    e.w8(b.sym('cfw_ram') + SHIFT, 1)
    e.stub(d.sym['cfw_toast'], lambda cpu, text, *_: log.append(cpu.cstr(text)))
    e.stub(d.sym['cfw_colors_refresh_pads'], lambda *_: 0)
    links, tail = data(j + 4020, 10), data(j + 4032, 20)
    e.write(j + 4030, bytes(range(2)))
    save = data(d.save, SIZE)

    def set_hit(row, index, state):
        e.w8(step(row, index) + b.STEP_MASK + 3, 0x90 if state == 2 else 0x80 if state else 0)

    def setup(src=0, dst=8, length=16, busy=(0, 4, 8, 12), hits=(0,), tool=1):
        e.write(p, bytes(2512))
        e.write(ref, bytes(16))
        e.w32(ref, src + 1)
        e.w32(j + TOOLS, tool)
        e.w32(sel + b.SEL_TRACKS, 1 << dst)
        e.w8(mode + b.MODE_BANK, int(dst >= 8))
        for t in (src, dst):
            row = target_row(t)
            e.w32(row, trvt)
            for k, value in [(4, length), (8, 1), (12, 1)]:
                e.w32(row + k, value)
            for i in range(64):
                e.w32(step(t, i), stvt)
                set_hit(t, i, i in (busy if t == src else hits))
        log.clear()

    def turn(knob, delta):
        rc = d.call('cfw_pulse_input', b.IN_KNOB, knob, delta & 0xffffffff)
        assert rc == 1, (knob, rc, log)
        return log[-1]

    def mapping(length=16):
        return list(data(p + 16, length))

    def pins():
        return int.from_bytes(data(p+8, 8), 'little')

    def body(t):
        return data(step(t, 0), 64*b.BUF_STEP_SIZE)

    setup()
    before = body(0), body(8)
    msg = turn(10, 3)
    print(profile, msg, mapping(), flush=True)
    assert msg == 'M1 Pulses 4 Avoid S1' and mapping() == [0, 1, 0, 0]*4
    for i in range(16):
        out = d.call('cfw_pulse_source', step(8, i))
        assert out == (step(8, 0) if i % 4 == 1 else 0 if i == 0 else step(8, i))
    assert turn(14, 1) == 'M1 Preview only / S1' and byte(p) == 1
    assert (body(0), body(8)) == before
    # A refused pin on a written hit must not change the live map or leave a pin.
    prior = data(p, 80)
    assert turn(13, 1) == 'Pinned conflict' and data(p, 80) == prior
    assert turn(14, -1) == 'Pulses off' and not byte(p)
    assert (body(0), body(8)) == before

    def change(offset, value):
        e.w32(j + offset, value)
        tmp = 0x20008f00
        e.w32(tmp, offset)
        d.call('option_changed', tmp)

    # Change modes after the rotation, with a pinned rest and the source
    # on either side of the target. An automatic accent is not a manual Fill.
    for src, dst in ((0, 8), (8, 0), (15, 0), (0, 15)):
        for length in (15, 16):
            setup(src, dst, length, tool=1)
            untouched = body(src), body(dst)
            turn(10, 3)
            turn(11, 2)
            turn(12, 3)
            turn(13, 1)
            initial = data(p, 80)
            for tool in (6, 3, 4, 5, 2, 1):
                change(TOOLS, tool)
                assert byte(p) == 1 and byte(p+4) == 2 and pins() == 8
                assert not any(mapping(length)[i] for i in (0, 3, 4, 8, 12))
                assert sum(bool(x) for x in mapping(length)) == 4
                for manual in (1, 0):
                    e.w8(j + 1464, manual)
                    mapped = d.call('cfw_pulse_source', step(dst, 0))
                    assert mapped == (0 if manual or tool % 2 else step(dst, 0))
                    assert d.call('cfw_pulse_source', step(src, 0)) == step(src, 0)
                assert (body(src), body(dst)) == untouched
            assert data(p, 80) == initial
            turn(14, -1)
    print(profile, 'PASS both row orders, 15/16, mode round trip with rotation and pinned rest')

    setup()
    turn(10, 3)
    change(AVOID, 0)
    assert not byte(p) and log[-1] == 'Avoid Off'
    turn(10, 3)
    assert mapping() == [1, 0, 0, 0]*4
    change(AVOID, 1)
    assert not byte(p)
    turn(10, 3)
    change(AVOID, 16)
    assert not byte(p)
    # A previously frozen ordinary copy has no live Avoid source. Menu
    # changes cannot rewrite the pending map or turn it into a live link.
    setup()
    change(AVOID, 0)
    turn(10, 3)
    assert turn(14, 1) == 'Pick empty var' and byte(p) == 2
    stored = data(p, 2512)
    change(AVOID, 1)
    assert data(p, 2512) == stored
    turn(14, -1)
    assert not byte(p)

    for reason in ('Choose other row', 'Empty source', 'No room', 'Match lengths', 'Match speeds', 'Pinned conflict'):
        setup(src=8 if reason=='Choose other row' else 0,
              busy=() if reason=='Empty source' else range(16) if reason=='No room' else (0,))
        if reason == 'Match lengths':
            e.w32(target_row(0)+4, 15)
        elif reason == 'Match speeds':
            e.w32(target_row(0)+12, 2)
        elif reason == 'Pinned conflict':
            set_hit(8, 0, 2)
        initial = body(0), body(8)
        msg = turn(10, 3)
        assert not byte(p) and msg == reason, (reason, msg)
        assert (body(0), body(8)) == initial

    # Check source, length, pulse, pattern and selection changes at every side
    # of the commit gesture. Avoid must never reach the ordinary copy states.
    for cause in ('source', 'length', 'target', 'speed', 'pattern', 'menu'):
        setup()
        turn(10, 3)
        if cause == 'source':
            set_hit(0, 15, 1)
        if cause == 'length':
            e.w32(target_row(0)+4, 15)
        if cause == 'target':
            set_hit(8, 2, 1)
        if cause == 'speed':
            e.w32(target_row(8)+8, 2)
        if cause == 'pattern':
            e.w32(app+b.APP_PATMGR+b.PM_PLAYING, 1)
        if cause == 'menu':
            e.w32(ref, 0)
        initial = body(0), body(8)
        assert turn(14, 1) == 'Source changed' and byte(p) == 0, (profile, cause, log)
        assert (body(0), body(8)) == initial
        e.w32(app+b.APP_PATMGR+b.PM_PLAYING, 0)

    setup(busy=(0, 1, 2), length=4)
    turn(10, 1)
    turn(12, 3)
    prior = data(p, 80)
    assert turn(13, 1) == 'No room' and data(p, 80) == prior

    # Both banks and all bit boundaries. The reference ranks only slots still
    # available after removing both kinds of protected positions.
    cases = 0
    for src, dst in ((0, 8), (15, 0)):
        for length in (2, 7, 8, 9, 15, 16, 31, 32, 33, 63, 64):
            blocked = {i for i in range(length) if i % 4 == 0 or i in (7, 15, 31, 63)}
            allowed = [i for i in range(length) if i not in blocked]
            for tool in range(1, 7):
                setup(src, dst, length, blocked, tool=tool)
                initial = body(src), body(dst)
                turn(10, 3)
                assert data(ref+4, 8) == sum(1 << i for i in blocked).to_bytes(8, 'little')
                assert byte(p) == 1 and byte(p+3) == min(4,len(allowed))
                assert all(not mapping(length)[i] for i in blocked)
                # The written hit under source position 1 seeds later slots.
                # It may not be pinned as a sounding conflict.
                prior = data(p, 80)
                assert turn(13, 1) == 'Pinned conflict' and data(p, 80) == prior
                for density in (0, 1, 3, 5, len(allowed), 3):
                    count = min(density, len(allowed))
                    delta = count - byte(p+3)
                    if delta:
                        turn(10, delta)
                    for rotation in (1, 0):
                        turn(11, 1 if rotation else -1)
                        if tool in (5, 6):
                            selected = set(priority(len(allowed))[:count])
                        else:
                            selected = {i for i in range(len(allowed)) if i * count % len(allowed) < count}
                        choose = {allowed[(i+rotation) % len(allowed)] for i in selected}
                        want = [int(i in choose) for i in range(length)]
                        assert mapping(length) == want, (src, dst, tool, length, rotation, count, mapping(length), want)
                        assert byte(p+3) == count and not pins()
                        cases += 1
                if length >= 7:
                    turn(12, 4)
                    assert turn(13, 1) == 'Pinned 5' and pins() == 1 << 4
                    turn(12, -3)
                    turn(13, 1)
                    turn(10, 64)
                    assert pins() == 18 and mapping(length) == [int(i in allowed and i != 1) for i in range(length)]
                assert (body(src), body(dst)) == initial
                turn(14, -1)
                assert not byte(p)

    for mode_id in range(1, 7):
        setup(hits=(0, 1, 4), tool=mode_id)
        turn(10, 1)
        turn(12, 1)
        turn(13, 1)
        turn(10, -64)
        assert pins() == 2 and mapping() == [0, 2] + [0]*14
        turn(10, 64)
        assert byte(p+3) == 12 and mapping()[1] == 2
        assert all(not mapping()[i] for i in (0, 4, 8, 12))
        if mode_id in (3, 4):
            assert mapping()[5] == 5, mapping()
        # A manual Fill controls every even mode. An ordinary mode stays active.
        e.w8(j + 1464, 0)
        assert bool(d.call('cfw_pulse_source', step(8, 0))) == (mode_id % 2 == 0)
        e.w8(j + 1464, 1)
        assert not d.call('cfw_pulse_source', step(8, 0))
        e.w8(j + 1464, 0)
        assert d.call('cfw_pulse_source', step(0, 0)) == step(0, 0)
        turn(14, -1)

    assert data(j + 4020, 10) == links and data(j + 4032, 20) == tail
    assert data(j + 4030, 2) == bytes(range(2))
    assert data(d.save, SIZE) == save

    # Links, spare bytes and adjacent state must stay intact. Establish
    # a real preview, then supply the hold normally made in Perform.
    gate = j + 4052
    e.write(gate, bytes(8))
    setup(src=9, dst=8, tool=5)
    turn(10, 3)
    draft = data(p, 2512)
    source = data(ref, 16)
    assert source[0] == 10 and sum(bool(k) for k in mapping()) == 4
    bodies = body(9), body(8)
    pattern = e.r32(app + b.APP_PATMGR + b.PM_PLAYING)
    assert pattern < 256
    observed = []

    def attack(cpu, *args):
        observed.append(data(gate + 7, 1)[0])
        return 0

    e.stub(b.sym('fw_trigger_step'), attack)
    for row in (8, 9):
        e.write(gate + 4, bytes([0x20 | (row - 7), 1, pattern, 0]))
        for target in (8, 9):
            index = next(i for i, k in enumerate(mapping()) if k) if target == 8 else 0
            grid = step(target, index)
            sound = d.call('cfw_pulse_source', grid)
            assert sound == step(target, 0)
            d.call('cfw_jam_trigger', sound, buf + target*b.BUF_TRACK_STRIDE + b.BUF_CTX, 0, grid, 1)
            assert observed[-1] == (2 if target == row else 0)
            assert not byte(gate + 7)
        assert data(p, 2512) == draft and data(ref, 16) == source
    assert observed == [2, 0, 0, 2]

    del e.stubs[d.sym['cfw_jam_stop'] & ~1]
    d.call('cfw_jam_stop')
    assert not byte(gate + 4) and byte(gate + 5)
    assert data(ref, 16) == source and data(p, 2512) == draft
    e.w8(gate + 4, 0x21)
    d.call('settings_set', d.mod, 0)
    assert not e.r32(ref) and not e.r32(j + TOOLS) and not byte(p)
    assert not byte(gate + 4) and byte(gate + 5)
    assert d.call('cfw_gate_input', b.IN_KEY, b.BTN_BOT, b.IN_RELEASE)
    assert not byte(gate + 5)
    assert data(j + 4020, 10) == links and data(j + 4032, 20) == tail
    assert data(j + 4030, 2) == bytes(range(2)) and (body(9), body(8)) == bodies
    print(profile, 'PASS Gate and Avoid isolation, Stop, project reset and paired release')
    print('PASS', profile, cases, 'maps, both banks, six modes, protected rests and hits, copy refusal')

    return True


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply one build root')
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
