#!/usr/bin/env python3
"""Exercise Matrix HAND on the linked firmware with synthetic Sample voices.

python3 cfw/tests/test_j55_hand.py BUILD
"""

from pathlib import Path
import hashlib
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, LFO, AMOUNT, SIZE, NAME

NOTE, ATTACK, DECAY = 2, 12, 13
RATE = 540


def check(root, profile, transition=None):
    p = Probe(root, profile)
    e, b = p.e, p.b
    if transition is None:
        from ppf import PPF
        image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
        base = {PLUS: 0x60030000, RT: 0x60020000, K66: 0}[profile]
        linked = bytes(PPF(image).image(base))
        assert bytes(e.mu.mem_read(base, len(linked))) == linked
        print(profile, 'package', hashlib.sha256(image.read_bytes()).hexdigest(),
              'image', hashlib.sha256(linked).hexdigest())
    f = bytearray(p.load())
    f[LFO + 4] = 0
    for t in (0, 1):
        for i, v in ((NOTE, 50), (ATTACK, 100), (DECAY, -100)):
            f[AMOUNT + 14 * t + i] = v & 255
    assert p.load(bytes(f)) == f
    ram = b.sym('cfw_ram')
    buf = 0x2001C000
    vt = b.sym('fw_inst_vt_sample')
    vtbl = e.r32(e.r32(p.app + b.APP_SEQ_PTR))
    e.w32(vtbl + b.SEQ_VT_PLAY_BUF, e.fake_fn(lambda *_: buf, 'sample buffer'))
    voices = [0x20024800, 0x20025800]
    for t, inst in enumerate(voices):
        e.w32(inst, vt)
        e.w32(buf + b.BUF_CTX + t * b.BUF_TRACK_STRIDE, inst)
        e.w32(buf + b.BUF_CTX + t * b.BUF_TRACK_STRIDE + 4, 0x20019000)
        for offset, base, lo, hi in ((80, 0, -2400, 2400), (160, 120, 0, 1000), (176, 730, 0, 1000)):
            e.write(inst + offset, struct.pack('<6h', 0, base, 0, 0, lo, hi))
    target = {5: 80, 10: 160, 11: 176}
    seen = []

    def observe(cpu, inst, i, *args):
        seen.append(inst)
        return inst + target[i] if i in target else 0

    e.stub(e.r32(vt + 0x18), observe)
    p.call('cfw_mod_tick', p.app)
    assert p.call('cfw_mod_reader', 0) == voices[0] + b.INST_READER
    e.w8(ram + 49, 5)
    p.call('cfw_lfo_enter', 1)
    ui = p.call('cfw_mod_ui')
    e.w8(ui + 9, 1)
    assert ui == p.mod + 2564

    def panel():
        return e.r16s(ui + 14) & 65535

    def key(k, shift=False):
        e.w8(ram + 50, int(shift))
        for value in (b.IN_PRESS, b.IN_HOLD, b.IN_RELEASE):
            assert p.call('cfw_lfo_input', b.IN_KEY, k, value)
        e.w8(ram + 50, 0)

    def turn(n):
        assert p.call('cfw_lfo_input', b.IN_ENC, 0, n)

    def arm():
        key(b.BTN_TOP, True)
        assert panel() == 0x8000, hex(panel())

    def block(reader=None):
        e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis')) + 3)
        p.call('cfw_mod_block', (reader or voices[0]) + b.INST_READER)
        return tuple(e.r16s(inst + 82) for inst in voices)

    def intact():
        assert bytes(e.mu.mem_read(p.save, SIZE)) == f
        assert e.r8(ui + 9) == 1 and e.r8(ui) == 1

    def hit(t, i, base):
        return p.signed('cfw_mod_note', voices[t] + (160 if i == ATTACK else 176), base)

    assert block() == (0, 0)
    key(b.BTN_TOP)
    p.call('cfw_mod_tick', p.app)
    assert not panel()
    for addr, bad in (
        (ui + 9, 3),
        (ui + 10, 1),
        (ui + 13, 1),
        (ui + 3, 1),
        (ui + 36, 1),
        (p.save + LFO + 4, 1),
        (p.save + RATE + 1, 1),
        (p.save + RATE + 4, 1),
        (p.save + AMOUNT + 14 * 8 + ATTACK, 1),
    ):
        prior = e.r8(addr)
        e.w8(addr, bad)
        key(b.BTN_TOP, True)
        assert not panel(), (addr - ui, hex(panel()))
        e.w8(addr, prior)
    for i in set(range(14)) - {NOTE, ATTACK, DECAY}:
        e.w8(p.save + AMOUNT + i, 1)
        key(b.BTN_TOP, True)
        assert not panel(), i
        e.w8(p.save + AMOUNT + i, 0)
    arm()
    key(b.BTN_CLICK)
    assert not e.r8(ui + 3)
    for position in [*range(101), *range(100, -1, -1)]:
        turn(position - (panel() & 255))
        assert panel() == 0x8000 + position
        v = 16384 * position // 100
        assert block() == (((v // 2) * 1200) >> 14, 0)
        for base in (0, 120, 730, 1000):
            assert hit(0, ATTACK, base) == min(1000, base + ((v * 1000) >> 14))
            assert hit(0, DECAY, base) == max(0, base + ((-v * 1000) >> 14))
            assert hit(1, ATTACK, base) == hit(1, DECAY, base) == base
        intact()
    turn(-25)
    assert panel() == 0x8000
    turn(156)
    assert panel() == 0x8064 and block() == (600, 0)
    key(b.BTN_BACK)
    p.call('cfw_mod_tick', p.app)
    assert not panel() and e.r16s(voices[0] + 82) == 0
    intact()
    arm()
    turn(100)
    assert block() == (600, 0)
    e.write(voices[0] + 82, struct.pack('<h', 123))
    assert block() == (723, 0)
    key(b.BTN_TOP)
    p.call('cfw_mod_tick', p.app)
    assert not panel() and e.r16s(voices[0] + 82) == 123
    arm()
    turn(100)
    assert block() == (723, 0)
    e.write(voices[0] + 82, struct.pack('<h', -123))
    key(b.BTN_BACK)
    p.call('cfw_mod_tick', p.app)
    assert not panel() and e.r16s(voices[0] + 82) == -123
    p.playing = True
    p.call('cfw_mod_tick', p.app)
    arm()
    turn(100)
    assert block() == (477, 0)
    p.playing = False
    p.call('cfw_mod_tick', p.app)
    assert not panel() and e.r16s(voices[0] + 82) == -123
    intact()
    arm()
    turn(100)
    assert block() == (477, 0)
    e.write(p.project + b.PROJ_NAME, NAME)
    p.call('cfw_mod_tick', p.app)
    assert not panel() and e.r16s(voices[0] + 82) == -123
    intact()
    # Simulate A -> B -> A by replacing only the current track's object.
    # A remains alive and retains its pitch offset across the swap.
    other = 0x20026800
    e.w32(other, vt)
    e.write(other + 80, struct.pack('<6h', 0, 77, 0, 0, -2400, 2400))

    def swap(inst):
        e.w32(buf + b.BUF_CTX, inst)
        p.call('cfw_mod_tick', p.app)

    arm()
    turn(100)
    assert block() == (477, 0)
    if transition in ('interrupt', 'unmap', 'knob'):
        swap(other)
        assert p.call('cfw_hand_waiting') and block(other)[0] == 477
        # A is away. Enable the oscillator, then model cfw_mod_tick just
        # after refreshing the Sample pointer and before its restore lock.
        e.w8(p.save + LFO + 4, 100)
        for _ in range(8):
            block(other)
        assert e.r16s(other + 82) != 77
        e.w32(buf + b.BUF_CTX, voices[0])
        assert e.r32(p.save + SIZE) == other
        e.w32(p.save + SIZE, voices[0])
        if transition == 'unmap':
            e.w8(p.save + AMOUNT + NOTE, 0)
        if transition == 'knob':
            e.write(voices[0] + 82, struct.pack('<h', 245))
        gap = block()[0]
        p.call('cfw_mod_tick', p.app)
        assert not p.call('cfw_hand_waiting')
        e.w8(p.save + LFO + 4, 0)
        final = block()[0]
        assert (gap, final) == ((245, 245) if transition == 'knob' else (477, -123)), (gap, final)
        if transition == 'unmap':
            e.w8(p.save + AMOUNT + NOTE, 50)
        intact()
        print('PASS', profile, transition, 'during', gap, 'returned', final, flush=True)
        return
    if transition:
        # A is still alive but is no longer the current Sample voice.
        # Check that releasing the panel does not even query its targets.
        seen.clear()
        if transition in ('write', 'block'):
            key(b.BTN_BACK)
            assert not seen and not panel()
            if transition == 'write':
                e.write(voices[0] + 82, struct.pack('<h', 245))
            block()
            p.call('cfw_mod_tick', p.app)
            assert block() == ((245 if transition == 'write' else -123), 0)
        else:
            e.w32(buf + b.BUF_CTX, other)
            if transition == 'back':
                key(b.BTN_BACK)
                assert not seen and not panel()
            elif transition in ('reuse', 'new', 'carry'):
                p.call('cfw_mod_tick', p.app)
                assert p.call('cfw_hand_waiting')
                block(other)
                assert e.r16s(other + 82) == 77
                e.w32(buf + b.BUF_CTX, voices[0])
            e.write(p.project + b.PROJ_NAME, NAME)
            if transition == 'new':
                e.write(p.project + b.PROJ_DIR, b'/\0')
            if transition == 'carry':
                e.w32(p.project + 0x18, 1)  # OP_SAVE
            p.call('cfw_mod_tick', p.app)
            if transition in ('open', 'back'):
                block(other)
                assert voices[0] not in seen
            else:
                block()
            assert e.r16s(other + 82) == 77
            assert e.r16s(voices[0] + 82) == (-123 if transition == 'carry' else 477)
        assert not panel() and not p.call('cfw_hand_waiting')
        print('PASS', profile, transition, 'HAND released')
        return
    swap(other)
    assert not panel()
    block(other)
    assert e.r16s(other + 82) == 77
    swap(voices[0])
    after = block()
    print('A-B-A', profile, after, flush=True)
    assert after == (-123, 0), 'stale pitch read as new base'
    arm()
    turn(100)
    assert block() == (477, 0)
    swap(other)
    key(b.BTN_TOP, True)
    assert not panel()
    block(other)
    e.write(voices[0] + 82, struct.pack('<h', 245))
    swap(voices[0])
    assert block() == (245, 0)
    e.w8(p.save + AMOUNT + NOTE, 206)
    arm()
    turn(100)
    assert block() == (-355, 0)
    key(b.BTN_BACK)
    p.call('cfw_mod_tick', p.app)
    assert e.r16s(voices[0] + 82) == 245
    e.w8(p.save + AMOUNT + NOTE, 50)
    e.write(voices[0] + 82, struct.pack('<h', -123))
    assert block() == (-123, 0)
    intact()
    # No current Sample voice. Do not write to the detached object.
    arm()
    turn(100)
    assert block() == (477, 0)
    swap(0)
    assert not panel() and p.call('cfw_hand_waiting') and e.r16s(voices[0] + 82) == 477
    swap(voices[0])
    assert not p.call('cfw_hand_waiting') and block() == (-123, 0)
    # Use the real foreground page-loss handler and leave while Shift is held.
    e.stubs.pop(p.sym['cfw_lfo_blink'] & ~1)
    e.stub(p.sym['cfw_refresh_pads'], lambda *_: 0)  # no stock pad controller in this fixture
    for offset, value in ((13, 1), (1, 1), (9, 0), (9, 2)):
        arm()
        turn(100)
        assert block() == (477, 0)
        old = e.r8(ui + offset)
        e.w8(ui + offset, value)
        p.call('cfw_lfo_blink', p.app + b.APP_CTRL)
        p.call('cfw_mod_tick', p.app)
        assert not panel() and e.r16s(voices[0] + 82) == -123
        e.w8(ui + offset, old)
        intact()
    arm()
    turn(100)
    assert block() == (477, 0)
    e.w8(ram + 50, 1)
    e.w8(ram + 49, 0)
    p.call('cfw_lfo_blink', p.app + b.APP_CTRL)
    p.call('cfw_mod_tick', p.app)
    assert not panel() and e.r16s(voices[0] + 82) == -123
    e.w8(ram + 49, 5)
    e.w8(ram + 50, 0)
    intact()
    arm()
    turn(100)
    assert p.call('cfw_lfo_input', b.IN_PAD, 20 + b.SELECT_COL, b.IN_PRESS)
    assert not panel() and e.r8(ui + 9) == 2
    assert p.call('cfw_lfo_input', b.IN_PAD, 20 + b.SELECT_COL, b.IN_RELEASE)
    e.w8(ui + 9, 1)
    intact()
    arm()
    turn(100)
    assert p.call('cfw_lfo_input', b.IN_KNOB, 1, -1)
    assert not panel() and e.r8(p.save + AMOUNT + NOTE) == 49
    print(
        'PASS',
        profile,
        '202 positions, Note offset and both envelope reads, neighbour, base changes, Stop, project, page exit, focus, route',
        flush=True,
    )


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Supply one build root and keep assertions enabled')
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
        for scenario in ('open', 'back', 'reuse', 'new', 'carry', 'write', 'block', 'interrupt', 'unmap', 'knob'):
            check(Path(sys.argv[1]), board, scenario)
