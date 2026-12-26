#!/usr/bin/env python3
"""Exercise USB Grid with linked panel handlers and isolated MIDI stubs."""
import hashlib
from pathlib import Path
import struct
import sys
from test_j44_sets import jam_layout
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE

BEAT = 22050
PORTS = ('jack', 'usb')


def run(root, profile, order):
    img, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, order, hashlib.sha256(img.read_bytes()).hexdigest())
    p = Probe(root, profile)
    p.load()
    e, b = p.e, p.b
    j = p.call('cfw_jam_state')
    del e.stubs[p.sym['cfw_jam_stop'] & ~1]
    sel = b.sym('fw_app_obj') + b.APP_CTRL + b.CTRL_SEL
    mode = 0x20024000
    e.w32(b.sym('fw_app_obj') + b.APP_CTRL + b.CTRL_MODE, mode)
    e.w32(b.sym('fw_app_obj') + b.APP_CTRL + b.CTRL_STEP_MODE, 0x20024800)
    e.w32(b.sym('fw_app_obj') + b.APP_CTRL + b.CTRL_MODE + 0x24, mode)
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

    grid, ui, screen, seq, buf = 0x20008000, 0x20008800, 0x20008c00, 0x20008e00, 0x2001e000
    ctrl = b.sym('fw_app_obj') + b.APP_CTRL
    e.w32(b.sym('fw_app_obj') + b.APP_SEQ_PTR, seq)
    vt = seq + 0x100
    playing = False
    e.w32(seq, vt)
    e.w32(vt + b.SEQ_VT_PLAY_BUF, e.fake_fn(lambda *_: buf, 'current'))
    e.w32(vt + b.SEQ_VT_PLAYING, e.fake_fn(lambda *_: playing, 'rolling'))
    e.w32(b.sym('fw_app_obj') + b.APP_LISTENER + b.LISTENER_UI, ui)
    e.w32(ui + b.UI_PARAM_SCREEN, screen)
    e.w32(ui + b.UI_CUR_SCREEN, screen)
    e.w32(grid, b.sym('fw_step_mode_vt'))
    e.w32(ctrl + b.CTRL_STEP_MODE, grid)
    e.w32(ctrl + b.CTRL_MODE, grid)
    e.w32(sel + b.SEL_PVIEW, buf)
    e.w32(j, buf)
    e.w32(b.sym('fw_app_obj') + b.APP_PATMGR + b.PM_PLAYING, 1)
    e.stub(p.sym['cfw_iso_on'], lambda *_: 0)
    layout = jam_layout(profile)
    arm = j + layout['usb_grid']
    e.w8(j + layout['usb_abort'], 0)  # arming callback clears Stop
    route = j + layout['usb_route']
    key, pad, turn = b.IN_KEY, b.IN_PAD, b.IN_KNOB
    perform = b.BTN_PERFORM

    def event(kind, n, action):
        return p.call('cfw_gate_input', kind, n, action & 0xffffffff)

    def toggle():
        assert event(key, perform, 0) and event(key, perform, 1)

    e.w32(arm, 1)
    toggle()
    assert not log and not e.r8(route)  # no known USB output
    for port in order:
        msg(port, 6, 74, 44)
    log.clear()
    playing = True
    e.w32(arm, 1)
    toggle()
    assert not log and not e.r8(route)
    e.w32(arm, 1)
    p.call('cfw_jam_stop')
    playing = False
    toggle()
    assert e.r8(route) == order.index('usb') * 16 + 15, warnings
    assert log[-1][2:] == (6, 15, 118, 127)
    pads = [row * 20 + col for row in range(8) for col in range(16)]
    for i, n in enumerate(pads):
        assert event(pad, n, 0) and event(pad, n, 2)
        assert log[-1][2:] == (4, 15, i, 100)
    for k in range(15):
        for d in (-100, -1, 1, 100):
            assert event(turn, k, d)
            assert log[-1][2:] == (6, 15, k + 1, max(1, min(127, 64 + d)))
    assert event(pad, pads[0], 1)
    assert log[-1][2:] == (5, 15, 0, 0)
    p.call('cfw_jam_stop')
    assert event(pad, pads[1], 1)
    assert not e.r8(route)
    assert [r[4] for r in log if r[2] == 5] == list(range(128))
    assert log[-1][2:] == (6, 15, 118, 0)
    assert len(log) == 318
    e.w8(j + layout['usb_abort'], 0)
    e.w32(arm, 1)
    toggle()
    assert not e.r8(route)
    for n in pads[2:]:
        assert event(pad, n, 1)
    assert len(log) == 318
    e.w32(arm, 1)
    toggle()
    assert event(pad, 4, 0)
    assert not event(b.IN_TOUCH, 3, 1)  # foreign release
    assert event(b.IN_TOUCH, 2, 0)
    toggle()
    assert event(b.IN_TOUCH, 2, 1)
    assert not e.r8(route) and event(pad, 4, 1)
    assert log[-2][2:] == (5, 15, 4, 0)
    e.w32(arm, 1)
    toggle()
    clock = b.sym('fw_millis')
    e.w32(clock, (e.r32(clock) + 205) & 0xffffffff)
    assert event(pad, 4, 0)
    assert log[-2][2:] == (6, 15, 119, 1)
    e.w32(clock, (e.r32(clock) + 510) & 0xffffffff)
    assert event(pad, 4, 1) and not e.r8(route)
    assert log[-2][2:] == (5, 15, 4, 0)
    assert all(r[1] == 'usb' and r[3] == 15 for r in log)
    assert saved == bytes(e.mu.mem_read(p.save, SIZE))
    print('PASS 128 pads, 60 turns, arm before Stop, touch ownership, 500 ms timeout, blocked re-entry, exit and isolated USB output')


if __name__ == '__main__':
    assert __debug__ and len(sys.argv) == 2
    for board in (PLUS, RT, K66):
        for ports in (PORTS, PORTS[::-1]):
            run(Path(sys.argv[1]), board, ports)
