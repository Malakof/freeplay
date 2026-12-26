#!/usr/bin/env python3
"""J68. One envelope-only HAND route, live gestures and tempo-derived return.

Pass the release image directory. The linked foreground runs against a
simulated sequencer with a Sample voice and a synthetic millisecond clock.
"""
from pathlib import Path
import hashlib
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, LFO, AMOUNT, SIZE
from test_j44_sets import jam_layout
from test_j55_hand import ATTACK, DECAY, NOTE


def check(root, profile):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    e, b = p.e, p.b
    data = bytearray(p.load())
    data[LFO + 4] = 0
    data[AMOUNT + ATTACK] = 100
    data[AMOUNT + DECAY] = 156
    assert p.load(bytes(data)) == data
    ram = b.sym('cfw_ram')
    buf = 0x2001c000
    vt = b.sym('fw_inst_vt_sample')
    seq = e.r32(p.app + b.APP_SEQ_PTR)
    e.w32(b.sym('fw_app_obj') + b.APP_SEQ_PTR, seq)
    e.w32(e.r32(seq) + b.SEQ_VT_PLAY_BUF, e.fake_fn(lambda *_: buf, 'sample buffer'))
    inst = 0x20024800
    e.w32(inst, vt)
    e.w32(buf + b.BUF_CTX, inst)
    e.w32(buf + b.BUF_CTX + 4, 0x20019000)
    for offset, base in ((160, 120), (176, 730)):
        e.write(inst+offset, struct.pack('<6h', 0, base, 0, 0, 0, 1000))
    e.stub(e.r32(vt + 0x18), lambda cpu, voice, i, *_: voice + 16*i if i in (10, 11) else 0)
    e.write(p.project + b.PROJ_TEMPO, struct.pack('<f', 120.0))
    e.w8(ram+49, 5)
    p.call('cfw_lfo_enter', 1)
    ui = p.call('cfw_mod_ui')
    e.w8(ui+9, 1)
    ctl = p.call('cfw_jam_state') + jam_layout(profile)['wander']
    assert not e.r32(ctl)

    def panel():
        return e.r16s(ui+14) & 65535

    def key(k, shift=False):
        e.w8(ram+50, int(shift))
        for value in (b.IN_PRESS, b.IN_HOLD, b.IN_RELEASE):
            assert p.call('cfw_lfo_input', b.IN_KEY, k, value)
        e.w8(ram+50, 0)

    def turn(n):
        assert p.call('cfw_lfo_input', b.IN_ENC, 0, n)

    def tick(ms):
        e.w32(b.sym('fw_millis'), (e.r32(b.sym('fw_millis'))+ms) & 0xffffffff)
        p.call('cfw_mod_tick', p.app)
        amount = panel() & 255
        v = 16384*amount//100
        assert p.signed('cfw_mod_note', inst+160, 120) == min(1000, 120 + ((v*1000) >> 14))
        assert p.signed('cfw_mod_note', inst+176, 730) == max(0, 730 + ((-v*1000) >> 14))
        assert e.r16s(inst+162) == 120 and e.r16s(inst+178) == 730
        assert bytes(e.mu.mem_read(p.save, SIZE)) == data

    def begin():
        key(b.BTN_TOP, True)
        turn(80)
        assert panel() == 0x8050
        key(b.BTN_CLICK)
        assert panel() == 0xa050

    p.playing = True
    tick(0)
    for mode in range(1, 6):
        span = 2000 << max(0, mode-2)
        e.w32(ctl, mode)
        e.w32(b.sym('fw_millis'), 0xffffff00)
        begin()
        tick(0)
        tick(span//4)
        assert abs((panel() & 255)-40) <= 1
        tick(span - span//4)
        assert panel() == 0xa050
        key(b.BTN_CLICK)
        if mode > 1:
            tick(span//2)
            assert panel() == 0xc028
            tick(span//2)
        assert not panel()
        tick(8)
    begin()
    tick(16000)
    key(b.BTN_CLICK)
    tick(8000)
    turn(-7)
    assert panel() == 0x8021
    tick(17000)
    assert panel() == 0x8021
    key(b.BTN_CLICK)
    key(b.BTN_CLICK)
    key(b.BTN_CLICK)
    assert not panel()
    begin()
    p.playing = False
    tick(16)
    assert not panel()
    key(b.BTN_TOP, True)
    key(b.BTN_CLICK)
    assert panel() == 0x8000
    turn(60)
    key(b.BTN_CLICK)
    assert panel() == 0x803c  # stopped
    key(b.BTN_BACK)
    data[AMOUNT+NOTE] = 50
    e.w8(p.save+AMOUNT+NOTE, 50)
    p.playing = True
    tick(16)
    key(b.BTN_TOP, True)
    turn(80)
    key(b.BTN_CLICK)
    assert panel() == 0x8050
    key(b.BTN_BACK)
    assert not panel()
    # Highest source and track bits adjacent to the two motion flags.
    data[LFO + 3*8+4] = 0
    start = AMOUNT + 3*112 + 7*14
    data[start+ATTACK] = 100
    data[start+DECAY] = 156
    e.write(p.save, bytes(data))
    e.w32(buf+b.BUF_CTX, 0)
    e.w32(buf+b.BUF_CTX+7*b.BUF_TRACK_STRIDE, inst)
    e.w32(buf+b.BUF_CTX+7*b.BUF_TRACK_STRIDE+4, 0x20019000)
    e.w8(ui+9, 128)
    e.w8(ui+1, 3)
    for tempo in (10.5, 999.5):
        e.write(p.project + b.PROJ_TEMPO, struct.pack('<f', tempo))
        tick(8)
        key(b.BTN_TOP, True)
        key(b.BTN_CLICK)
        assert panel() == 0x9f00
        turn(100)
        key(b.BTN_CLICK)
        tick(0)
        assert panel() == 0xbf64
        span = int(240000/tempo+0.5)
        tick(8 * span)
        assert panel() == 0xbf64
        key(b.BTN_CLICK)
        tick(0)
        assert panel() == 0xdf64
        tick(8 * span)
        assert not panel()
    print('PASS Now, 1/2/4/8 bars, wrap, handover, emergency Home, Stop, 0%, Note refused, TR8/LFO4, tempo')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit(__doc__)
    for profile in (PLUS, RT, K66):
        check(Path(sys.argv[1]), profile)
