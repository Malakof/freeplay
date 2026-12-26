#!/usr/bin/env python3
"""Measure current J8 Motion at the two stock MIDI callbacks, without hardware."""
import argparse
import hashlib
from pathlib import Path
import struct
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from test_j39_priority import offsets
from test_j44_sets import jam_layout
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE

BEAT = 22050
PAD = 32  # Perform column 13, row 2
PORTS = ('jack', 'usb')


def run(root, profile, order, legacy):
    img, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, order, hashlib.sha256(img.read_bytes()).hexdigest())
    p = Probe(root, profile)
    p.load()
    e, b = p.e, p.b
    j = p.call('cfw_jam_state')
    del e.stubs[p.sym['cfw_jam_stop'] & ~1]
    at = {k: j + v for k, v in offsets(profile).items()}
    dest = j + jam_layout(profile)['dest']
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
        e.w8(at['source'], 0 if row is None else row + 9)
        p.call('cfw_midi_' + port, dev[port], message)
        e.w8(at['source'], 0)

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
    assert bool(changes('jack')) == legacy
    pad(True)
    if legacy:
        assert changes('jack')[-1][1] == 31
    else:
        assert not changes('jack')
    pad()
    assert changes('jack')
    pad(True)
    assert changes('jack')[-1][1] == 31
    print(profile, 'no route at press', 'late control' if legacy else 'silent until press')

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
    assert e.r8(at['mute']) == 1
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
    def reset(rows=256):
        p.call('cfw_jam_stop')
        tick(2)
        e.w32(grid + b.MODE_MUTE, 0)
        e.w32(sel + b.SEL_TRACKS, rows)
        p.call('cfw_jam_main', j, p.app, buf)
        e.write(dest, bytes(8))
        for port in PORTS:
            msg(port, 6, 74, base[port])
        log.clear()
        warnings.clear()
        assert not e.r32(at['request']) and not e.r32(at['active'])

    # Cross the real pad listener with a held live note and a row change.
    # Neither a fresh destination nor a different row revives a refusal.
    if not legacy:
        reset()
        listener = p.app + b.APP_LISTENER
        stock_pads = []
        e.stub(b.sym('fw_in_pad'), lambda _, l, k, v, m: stock_pads.append((k, v)) or 0)
        if 'cfw_ext_ok' in p.sym:
            e.stub(p.sym['cfw_ext_ok'], lambda *_: 1)
        # Debug overlays allocate a private display outside this fixture.
        if 'cfw_debug_input' in p.sym:
            e.stub(p.sym['cfw_debug_input'], lambda *_: 0)
        msg('jack', 4, 76, 80)
        p.call('cfw_in_pad', listener, PAD, b.IN_PRESS, 0)
        assert warnings == ['No MIDI route']
        route('jack', 0)
        tick(12)
        route('usb', 1)
        e.w32(sel + b.SEL_TRACKS, 512)
        p.call('cfw_jam_main', j, p.app, buf)
        tick(12)
        msg('jack', 5, 76)
        p.call('cfw_in_pad', listener, PAD, b.IN_RELEASE, 0)
        tick(12)
        assert not stock_pads and not any(ev[2] == 6 for ev in log), (stock_pads, log)
        assert [ev[1:] for ev in log if ev[4] == 76] == [
            ('jack', 4, 0, 76, 80), ('jack', 5, 0, 76, 0)]
        assert not e.r32(at['request']) and not e.r32(at['active'])
        print(profile, 'listener refusal, dry Off, new route and row change PASS', flush=True)

    reset()
    route('jack', 0)
    pad()
    assert changes('jack')
    log.clear()
    e.w32(j, 0)
    p.call('cfw_jam_main', j, p.app, buf)
    tick(2)
    assert [v for _, v in changes('jack')] == [base['jack']]
    assert not e.r32(at['request']) and not any(e.mu.mem_read(dest,8))
    pad(True)
    msg('jack', 4, 60, 97)  # Dry input without a sequencer row
    msg('jack', 5, 60)
    assert not any(e.mu.mem_read(dest,8))
    log.clear()
    warnings.clear()
    pad()
    assert warnings == ['No MIDI route'] and not log
    route('jack', 0)
    tick(7)
    assert bool(changes('jack')) == legacy
    pad(True)
    log.clear()
    pad()
    assert changes('jack')
    pad(True)
    assert changes('jack')[-1][1] == base['jack']
    print(profile, 'buffer reset, no source ignored, first sequencer route during hold', 'late control' if legacy else 'silent until new press')
    # Only the initially refused press changes. A selection change must
    # cancel even a valid gesture. Reselecting the original row cannot resume it.
    reset(768)
    route('jack', 0)
    pad()
    assert changes('jack') and not changes('usb')
    route('usb', 1)
    tick(10)
    assert changes('usb')
    log.clear()
    e.w32(sel + b.SEL_TRACKS, 512)
    p.call('cfw_jam_main', j, p.app, buf)
    tick(2)
    for port in PORTS:
        assert [v for _, v in changes(port)] == [base[port]]
    log.clear()
    e.w32(sel + b.SEL_TRACKS, 768)
    p.call('cfw_jam_main', j, p.app, buf)
    tick(11)
    pad(True)
    assert not log
    e.w32(sel + b.SEL_TRACKS, 512)
    pad()
    assert changes('usb') and not changes('jack')
    pad(True)
    assert changes('usb')[-1][1] == base['usb']
    print(profile, 'partial route joins, selection cancels, manual restart targets USB only')

    # The same row can gain a valid destination without a selection change.
    # A HOLD is not a fresh press. A second PRESS can recover a lost release.
    for retry in ('release', 'duplicate', 'other'):
        reset()
        route('jack', 0)
        route('jack', 1)
        pad()
        assert warnings[-1] == 'No MIDI route'
        route('usb', 1)
        log.clear()
        assert p.call('cfw_jam_pad', p.app + b.APP_LISTENER, PAD, b.IN_HOLD)
        tick(11)
        assert bool(changes('jack')) == legacy and not changes('usb')
        if retry == 'release':
            pad(True)
        log.clear()
        new = 12 if retry == 'other' else PAD
        pad(key=new)
        if retry == 'other':
            pad(True)
        tick(7)
        assert len(changes('jack')) >= 2 and not changes('usb')
        pad(True, key=new)
        assert changes('jack')[-1][1] == base['jack']
    print(profile, 'conflict clears, hold and retries', 'late control' if legacy else 'silent until press')

    # Replace an older effect with a refused pad on the same row. The
    # unselected row now shares its destination. Both release orders drain.
    for older in (10, 14, 12):
        for first in (older, PAD):
            reset()
            if older == 10:
                pad(key=older)
                route('jack', 0)
                log.clear()
                tick(44)
            elif older == 14:
                route('jack', 0)
                log.clear()
                tick(171)
                pad(key=older)
            else:
                route('jack', 0)
                log.clear()
                pad(key=older)
            assert len(log) == 1 and log[0][1:5] == ('jack', 6 if older == 12 else 4, 0, 74 if older == 12 else 60), log
            route('jack', 1)
            log.clear()
            pad()
            assert warnings[-1] == 'No MIDI route'
            assert len(log) == 1 and log[0][1:] == (('jack', 6, 0, 74, 31) if older == 12 else ('jack', 5, 0, 60, 0)), log
            log.clear()
            pad(True, key=first)
            pad(True, key=older if first == PAD else PAD)
            tick(90)
            assert not log and not e.r32(at['request'])
    print(profile, 'Echo, Loop and Motion yield to refusal, both release orders')

    # Inject a route-byte change just before or after the single request
    # store. This tests instruction order, not actual interrupt timing.
    for edge in ('before', 'after'):
        for valid in (False, True):
            reset()
            if valid:
                route('jack', 0)
            log.clear()
            updates = []
            writes = []

            def update():
                updates.append(e.r32(at['request']))
                e.w8(dest, 0 if valid else 1 + 16 * order.index('jack'))

            def store(mu, access, addr, size, value, data):
                assert addr == at['request'] and size == 4
                writes.append(value)
                if edge == 'before':
                    update()

            def step(mu, pc, size, data):
                if edge == 'after' and writes and not updates:
                    update()

            hook = e.mu.hook_add(UC_HOOK_MEM_WRITE, store, begin=at['request'], end=at['request'] + 3)
            code = e.mu.hook_add(UC_HOOK_CODE, step)
            try:
                assert p.call('cfw_jam_pad', p.app + b.APP_LISTENER, PAD, b.IN_PRESS)
            finally:
                e.mu.hook_del(code)
                e.mu.hook_del(hook)
            assert len(writes) == 1 and bool(writes[0]) == (valid or legacy)
            assert updates == [0 if edge == 'before' else writes[0]]
            if not legacy:
                assert (warnings[-1] == 'No MIDI route') == (not valid)
            tick(6)
            assert bool(changes('jack')) == (legacy and not valid)
            if valid:
                route('jack', 0)
                tick(7)
                assert changes('jack')
            pad(True)
            if valid or legacy:
                assert changes('jack')[-1][1] == base['jack']
            else:
                assert not log
    print(profile, 'four route changes at request publication, one aligned store each')
    # Replay the 16 controller choices with the linked engine and no boot.
    e.w32(mx + 8, 1536)  # Match the accelerated J8 virtual-panel fixture.
    for index, cc in enumerate([74]*8 + [1, 1, 10, 10, 71, 74, 7, 71]):
        key = 12 + index // 8 + 20 * (index % 8)
        reset()
        pad(key=key)
        assert warnings[-1] == 'No MIDI route'
        route('jack', 0)
        log.clear()
        tick(10)
        pad(True, key=key)
        assert bool(log) == legacy
        msg('jack', 6, cc, 0 if index % 2 else 127)
        log.clear()
        pad(key=key)
        route('jack', 0)
        tick(45)
        msg('jack', 6, cc, 29)
        tick(20)
        pad(True, key=key)
        dry = [(k, n) for _, _, k, _, n, _ in log if k != 6]
        values = [v for _, port, k, ch, n, v in log if (port, k, ch, n) == ('jack', 6, 0, cc)]
        assert dry == [(4, 60), (5, 60)] and len(values) >= 4 and values[-1] == 29, (key, log)
    e.w32(mx + 8, BEAT)
    print(profile, 'all 16 Motion pads, refusal, dry On and Off, latest controller restore')
    assert saved == bytes(e.mu.mem_read(p.save, SIZE))
    print(profile, 'PASS shared route blocked, unknown base restores 127, saved bytes unchanged')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--legacy-rearm', action='store_true', help='expect the old delayed start on a control image')
    args = parser.parse_args()
    for target in (PLUS, RT, K66):
        for ports in (PORTS, PORTS[::-1]):
            run(args.root, target, ports, args.legacy_rearm)
