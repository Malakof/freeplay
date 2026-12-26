#!/usr/bin/env python3
"""J76. MIDI ingress and the real Jam audio clock with recorder endpoints."""
from pathlib import Path
from hashlib import sha256
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE
from test_j76_reply import BEAT, BLOCK, block


def run(root, profile):
    image = root / (PLUS if profile == PLUS else K66)
    print(profile, sha256(next(image.glob('*.ppf')).read_bytes()).hexdigest())
    p = Probe(root, profile)
    saved = p.load()
    e, b = p.e, p.b
    jam = p.call('cfw_jam_state')
    if 'cfw_state_new' in p.sym:
        e.stub(p.sym['cfw_state_new'], lambda cpu, n, *_: cpu.alloc(n))
    e.write(p.project + b.PROJ_TEMPO, struct.pack('<f', 120.0))
    p.call('cfw_mfx_main', p.app)
    del e.stubs[p.sym['cfw_jam_stop'] & ~1]
    sel = p.app + b.APP_CTRL + b.CTRL_SEL
    mode = 0x20024000
    e.w32(p.app + b.APP_CTRL + b.CTRL_MODE, mode)
    e.w32(p.app + b.APP_CTRL + b.CTRL_MODE + 0x24, mode)
    e.w32(p.app + b.APP_CTRL + b.CTRL_STEP_MODE, 0x20024800)
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    e.w32(sel + b.SEL_TRACKS, 256)
    e.stub(p.sym['cfw_toast'], lambda *_: 1)
    outputs, log = [e.alloc(64) for _ in range(3)], []
    send = [b.sym(n) for n in ('fw_midi_jack', 'fw_midi_usb')]
    send.append(e.fake_fn(lambda *_: 0, 'synth'))
    for port in (0, 1):
        e.stub(send[port], lambda cpu, obj, m, *_, index=port:
               log.append((now, index, obj, cpu.r32(m), cpu.r32(m+4))) or 0)
    msg = e.alloc(8)
    now = 0
    due = block(BEAT // 2)
    off = block(due + BEAT // 4)
    option = jam + 4140

    def pad(lift):
        assert p.call('cfw_jam_pad', p.app + b.APP_LISTENER, 11, int(lift))

    def advance(stop):
        nonlocal now
        while now < stop:
            now += BLOCK
            p.call('cfw_mfx_tick')

    def attack(key, vel, channel=2, source=9, grid=True, port=0):
        e.w8(jam+71, source)
        e.w8(jam+1457, int(grid))
        e.write(msg, struct.pack('<II', 4, channel | key << 16 | vel << 24))
        p.call('cfw_mfx_msg', outputs[port], msg, send[port], int(port == 2))
        e.w8(jam+71, 0)

    def start():
        nonlocal now
        p.call('settings_set', p.mod, 0)
        assert e.r32(option) == 0
        e.w32(option, 1)
        pad(False)
        p.call('cfw_mfx_tick')
        log.clear()
        now = 0

    def finish(expected):
        advance(2*BEAT)
        pad(True)
        advance(now + BLOCK)
        assert log == expected, (log, expected)

    def pair(port=0, pitch=72, velocity=70, end=off):
        return [(due, port, outputs[port], 4, 15 | pitch << 16 | velocity << 24),
                (end, port, outputs[port], 5, 15 | pitch << 16)]

    for port in (1, 0, 2):
        for pitch in (60, 115, 116):
            for velocity in (95, 96, 127):
                start()
                attack(pitch, velocity, port=port)
                accept = pitch <= 115 and velocity >= 96 and port < 2
                finish(pair(port, pitch+12, velocity*7//10) if accept else [])
    for rejected in (dict(source=0), dict(source=10), dict(grid=False), dict(channel=15)):
        start()
        attack(60, 100, **rejected)
        finish([])
    start()
    for key in (60, 62, 64):
        attack(key, 100)
    advance(due)
    attack(67, 100)
    finish(pair())
    for method in ('stop', 'lift', 'load', 'conflict', 'keyboard', 'audition'):
        for at in (due-BLOCK, due+BLOCK):
            start()
            attack(60, 100)
            advance(at)
            if method == 'stop':
                p.call('cfw_jam_stop')
            elif method == 'lift':
                pad(True)
            elif method == 'load':
                p.call('settings_set', p.mod, 0)
                assert e.r32(option) == 0
            else:
                attack(72, 100, channel=15, source=0 if method == 'keyboard' else 9, grid=method != 'audition')
            end = at if method == 'conflict' else at + BLOCK
            advance(2*BEAT)
            if method != 'lift':
                pad(True)
            advance(now+BLOCK)
            assert log == (pair(end=end) if at >= due else []), (method, at, log)
    start()
    attack(70, 100, channel=15)
    attack(60, 100)
    attack(60, 100, port=1)
    finish(pair(1))
    assert bytes(e.mu.mem_read(p.save, SIZE)) == saved
    print('PASS 27 boundaries, source and chord guards, conflicts, Stop, release and project reset')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply a build root')
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
