#!/usr/bin/env python3
"""J38. Exercise the linked Send CC actions, output discovery and audio queue."""

from hashlib import sha256
from pathlib import Path
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def run(root, profile, order):
    image = root / (PLUS if profile == PLUS else K66)
    print(profile, sha256(next(image.glob('*.ppf')).read_bytes()).hexdigest(), order)
    p = Probe(root, profile)
    saved = p.load()
    e, b = p.e, p.b
    jam = p.call('cfw_jam_state')
    mod_slot, cc_slot, ui, ctx, menu, fn = [e.alloc(n) for n in (4, 4, 160, 64, 64, 8)]
    e.w32(mod_slot, p.mod)
    e.w32(cc_slot, ui)
    e.write(ui, bytes(160))
    e.w32(ui, 0x43434631)
    e.stubs[p.sym['cfw_pages_slot'] & ~1] = (lambda _, k, *_a: cc_slot if k == 2 else mod_slot, 'slots')
    assert p.call('cfw_jam_state') == jam
    if 'cfw_state_new' in p.sym:
        e.stub(p.sym['cfw_state_new'], lambda cpu, n, *_: cpu.alloc(n))
    p.call('cfw_mfx_main', p.app)
    e.w32(ctx + b.MENU_CTX_PROJ, p.project)
    ctrl = p.app + b.APP_CTRL
    e.w32(ctx + b.MENU_CTX_CTRL, ctrl)
    dirty = [e.alloc(512), e.alloc(512)]
    for at, ptr in zip((b.CTRL_DIRTY_A, b.CTRL_DIRTY_B), dirty):
        e.w32(ctrl + at, ptr)
    mapping = p.project + 0x201
    e.write(mapping, bytes(range(8))*32)
    calls, messages, controls, actions, lists = [], [], [], [], {}
    e.stub(p.sym['cfw_add_submenu'], lambda cpu, m, title, action, *_:
           lists.update({cpu.cstr(title, 24): action}) or 0)
    e.stub(p.sym['cfw_add_action'], lambda cpu, value, m, label, action:
           actions.append((cpu.cstr(label, 32), value, action)) or 0)
    e.stub(p.sym['cfw_menu_toast'], lambda cpu, context, text, *_:
           messages.append(cpu.cstr(text, 33)) or 0)
    e.stub(b.sym('fw_operator_new'), lambda *_: 1)
    e.stub(b.sym('fw_menu_option_init'), lambda cpu, item, m, title, value:
           controls.append((cpu.cstr(title, 24), value)) or 0)
    send = [b.sym(n) for n in ('fw_midi_jack', 'fw_midi_usb')]
    dev = [e.alloc(64), e.alloc(64)]
    for port in (0, 1):
        e.stub(send[port], lambda cpu, obj, m, *_, index=port:
               calls.append((index, obj, cpu.r32(m), cpu.r32(m+4))) or 0)
    msg = e.alloc(8)
    e.write(msg, struct.pack('<II', 6, 74 << 16))

    def state():
        return (bytes(e.mu.mem_read(mapping, 256)), bytes(e.mu.mem_read(p.save, SIZE)),
                bytes(e.mu.mem_read(dirty[0], 512)), bytes(e.mu.mem_read(dirty[1], 512)))

    def enter(channel):
        controls.clear()
        actions.clear()
        p.call('cfw_cc_append', ctx, menu, channel)
        e.call(lists['Send CC'], ctx, menu)
        assert controls[0][0] == 'Control' and len(controls) == 1
        assert [x for x, _, _ in actions] == [f'Send {v}' for v in [*range(0, 128, 16), 127]]
        assert not e.r32(controls[0][1]) and not calls and not e.r32(jam+4136)

    def choose(i):
        _, level, callback = actions[i]
        e.w32(fn, level)
        e.call(callback, fn)
        assert not calls
        return messages[-1]

    def tick():
        p.call('cfw_mfx_tick')

    initial = state()
    enter(0)
    assert choose(0) == 'Busy or port unseen'
    tick()
    for port in order:
        assert not p.call('cfw_mfx_msg', dev[port], msg, send[port], 0)
    count = 0
    for channel in range(32):
        enter(channel)
        port = channel // 16
        for slot, cc in enumerate((80, 81, 82, 83, 102, 103, 104, 105)):
            e.w32(controls[0][1], slot)
            controls.clear()
            actions.clear()
            e.call(lists['Send CC'], ctx, menu)
            assert e.r32(controls[0][1]) == slot
            tick()
            assert not calls
            at = mapping + channel*8 + slot
            e.w8(at, cc)
            assert choose(4) == 'In CC Mapping'
            tick()
            assert not calls
            e.w8(at, slot)
            for i, (_, level, _) in enumerate(actions):
                assert choose(i).endswith(f' CC{cc} = {level}'), (messages[-1],channel,slot,level,send,dev)
                if i == 0:
                    assert choose(8) == 'Busy or port unseen'
                tick()
                assert calls == [(port, dev[port], 6, (channel & 15) | cc << 16 | level << 24)], calls
                calls.clear()
                count += 1
    assert state() == initial and initial[1] == saved
    choose(8)
    p.call('settings_set', p.mod, 0)
    tick()
    assert not calls and not e.r32(jam+4136)
    print('PASS', count, 'sends, remap conflicts, unseen driver, busy queue, settings and dirty flags')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply a build root')
    for board in (PLUS, RT, K66):
        for registration in ((0, 1), (1, 0)):
            run(Path(sys.argv[1]), board, registration)
