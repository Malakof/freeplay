#!/usr/bin/env python3
"""Measure current J8 Motion at the two stock MIDI callbacks, without hardware."""
import hashlib
from pathlib import Path
import struct
import sys
from test_j44_sets import jam_layout
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE

BEAT = 22050
PAD = 32  # Perform column 13, row 2
PORTS = ('jack', 'usb')


def run(root, profile, order):
    img, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, order, hashlib.sha256(img.read_bytes()).hexdigest())
    p = Probe(root, profile)
    p.load()
    e, b = p.e, p.b
    j = p.call('cfw_jam_state')
    del e.stubs[p.sym['cfw_jam_stop'] & ~1]
    sel = p.app + b.APP_CTRL + b.CTRL_SEL
    mode = 0x20024000
    e.w32(p.app + b.APP_CTRL + b.CTRL_MODE, mode)
    e.w32(p.app + b.APP_CTRL + b.CTRL_STEP_MODE, 0x20024800)
    e.w32(p.app + b.APP_CTRL + b.CTRL_MODE + 0x24, mode)
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    e.w32(sel + b.SEL_TRACKS, 256)
    saved = bytes(e.mu.mem_read(p.save, SIZE))
    dev = {name: e.alloc(32) for name in PORTS}
    message, mx = e.alloc(8), e.alloc(4096)
    p.call('cfw_ram_check')
    e.w8(b.sym('cfw_ram') + 51, 1)
    e.write(mx, bytes(4096))
    e.w32(mx, 0x4d465831)
    e.w32(mx + 8, BEAT)
    e.w32(b.sym('cfw_ram') + 0x9c, mx)
    log, warnings = [], []
    e.stub(p.sym['cfw_toast'], lambda cpu, ptr, *_: warnings.append(cpu.cstr(ptr)) or 1)

    def stock(port):
        def record(cpu, address, data, *_):
            assert dev[port] == address
            kind, ch, _, setting, value = struct.unpack('<IBBBB', cpu.mu.mem_read(data, 8))
            log.append((cpu.r32(mx + 4), port, kind, ch, setting, value))
            return 0
        return record

    for port in PORTS:
        e.stub(b.sym('fw_midi_' + port), stock(port))

    def msg(port, kind, note, vel=0, row=None, ch=0):
        e.write(message, struct.pack('<IBBBB', kind, ch, 0, note, vel))
        e.w8(j + 71, 0 if row is None else row + 9)
        p.call('cfw_midi_' + port, dev[port], message)
        e.w8(j + 71, 0)

    def route(port, row, ch=0):
        msg(port, 4, 60 + row, 97, row, ch)
        msg(port, 5, 60 + row, ch=ch)

    def tick(n=1):
        for _ in range(n):
            p.call('cfw_mfx_tick')

    def pad(up=False, key=PAD):
        assert p.call('cfw_jam_pad', p.app + b.APP_LISTENER, key, int(up))
        tick()

    def changes(port):
        return [(t, v) for t, output, k, ch, cc, v in log if k == 6 and cc == 74 and output == port and ch == 0]

    base = {'jack': 31, 'usb': 47}
    for slot, port in enumerate(order):
        msg(port, 6, 74, base[port])
        assert e.cstr(p.call('cfw_jam_port', slot)).strip().lower() == port
    assert [r[1] for r in log] == list(order)
    warnings.clear()
    log.clear()
    pad()
    tick(10)
    assert not log and warnings[-1] == 'No MIDI route'
    route('jack', 0)
    tick()
    assert changes('jack')
    pad(True)
    assert changes('jack')[-1][1] == 31
    print(profile, 'LIMIT no route becomes active while pad is still held')

    route('usb', 1)
    e.w32(sel + b.SEL_TRACKS, 768)
    for stop in (None, 'jack', 'usb'):
        for port in PORTS:
            msg(port, 6, 74, base[port])
        log.clear()
        pad()
        tick(88)
        for port in PORTS:
            moves = changes(port)
            assert len(moves) >= 16
            assert all(t - t0 >= 640 and v != old for (t0, old), (t, v) in zip(moves, moves[1:]))
        assert changes('jack') == changes('usb')
        t0 = e.r32(mx + 4)
        for port in PORTS:
            msg(port, 4, 67, 85)
            msg(port, 5, 67)
            msg(port, 6, 74, base[port] + 1)
        assert [x for x in log if x[2] == 5] == [(t0, port, 5, 0, 67, 0) for port in PORTS]
        log.clear()
        if stop:
            msg(stop, 6, 123)
            tick(96)
            pad(True)
        else:
            pad(True)
        tick(16)
        for port in PORTS:
            assert changes(port) == [(t0 + 128, base[port] + 1)], changes(port)
        print(profile, 'CC123 on ' + stop if stop else 'release', 'per port moves', len(moves), 'restore', log)

    e.w32(sel + b.SEL_TRACKS, 256)
    route('jack', 1)
    warnings.clear()
    log.clear()
    pad()
    tick(12)
    pad(True)
    assert warnings[-1] == 'No MIDI route' and not log
    route('usb', 1)
    # During a constant S&H step an outside write remains audible until
    # the next value. The final restoration still uses that outside write.
    log.clear()
    pad(key=132)
    before = changes('jack')
    assert len(before) == 1 and before[0][1] != 3
    msg('jack', 6, 74, 3)
    log.clear()
    tick(10)
    assert not log
    tick(34)
    assert len(changes('jack')) == 1
    pad(True, key=132)
    assert changes('jack')[-1][1] == 3
    print(profile, 'LIMIT S&H outside CC persists within interval', changes('jack'))
    msg('jack', 6, 74, base['jack'] + 1)
    # A muted row keeps its last route. The existing momentary control
    # will still send to it and can hand off during one hold.
    # Publish the grid mute through the linked foreground handler.
    del e.stubs[p.sym['cfw_jam_main'] & ~1]
    e.stub(p.sym['cfw_iso_watch'], lambda *_: 0)
    grid = e.r32(p.app + b.APP_CTRL + b.CTRL_STEP_MODE)
    buf = e.alloc(16 * b.BUF_TRACK_STRIDE + 512)
    e.w32(j, buf)
    e.w32(grid + b.MODE_MUTE, 256)
    p.call('cfw_jam_main', j, p.app, buf)
    assert e.r8(j + jam_layout(profile)['hist[0].on'] - 16) == 1  # C05 mute
    warnings.clear()
    log.clear()
    pad()
    tick(10)
    assert changes('jack') and not changes('usb')
    route('jack', 1, 2)
    route('usb', 0)
    log.clear()
    tick(10)
    pad(True)
    assert len(changes('jack')) == 1 and changes('jack')[0][1] == base['jack'] + 1
    assert len(changes('usb')) >= 2 and changes('usb')[-1][1] == base['usb'] + 1
    print(profile, 'LIMIT mute does not remove a route, target change restores old base', log)
    route('jack', 0, 1)
    warnings.clear()
    log.clear()
    pad()
    tick(10)
    pad(True)
    assert log[-1][1:] == ('jack', 6, 1, 74, 127) and all(x[3] == 1 for x in log)
    assert saved == bytes(e.mu.mem_read(p.save, SIZE))
    print(profile, 'PASS shared route blocked, unknown base restores 127, saved bytes unchanged')


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        for ports in (PORTS, PORTS[::-1]):
            run(Path(sys.argv[1]), target, ports)
