#!/usr/bin/env python3
"""Play+ linked menu callback and Synth input. Stub the arena, clock and physical output."""
from pathlib import Path
import sys
from test_j23_lfo import Probe, PLUS


def check(root):
    p = Probe(root, PLUS)
    e, b = p.e, p.b
    p.load()
    app = b.sym('fw_app_obj')
    sb = app + b.APP_SYNTHMGR
    msg, dev, ctx, arg, inst = (e.alloc(n) for n in (8, 24, 128, 4, 2048))
    name, owner, patch = (e.alloc(64) for _ in range(3))
    e.w32(arg, ctx)
    e.w32(ctx + b.MENU_CTX_APP, app)
    e.w32(app + b.APP_SEQ_PTR, e.r32(p.app + b.APP_SEQ_PTR))
    for k, x in [(b.SLOT_INST, inst), (b.SLOT_PATCH, patch), (b.SLOT_PATCH_CB, owner),
                 (b.SLOT_PATCH_NAME, name), (b.SLOT_PATCH_NAME + 4, 4)]:
        e.w32(sb + k, x)
    e.write(name, b'Test')
    e.w32(inst + b.INST_PATCH, patch)
    e.w32(msg, 6)
    events, toasts, alloc = [], [], []
    e.stub(p.sym['cfw_try_state_new'], lambda e, size, *_: alloc.append(size) or (0 if len(alloc) == 1 else e.alloc(size)))
    e.stub(b.sym('fw_synth_in'), lambda e, d, m, *_: events.append((d, e.r32(m), e.r32(m+4))) or 123)
    e.stub(b.sym('fw_toast_show'), lambda e, t, s, *_: toasts.append(e.cstr(s)) or 0)
    p.call('cfw_ram_check')
    e.w8(b.sym('cfw_ram') + 51, 1)
    out = p.call('cfw_mod_ui') - 20

    def toggle(text):
        p.call('inv_macro', arg)
        assert toasts[-1] == text, toasts

    def send(x, expected, lock=True, ch=0, cc=105):
        w = ch | (cc << 16)
        e.w32(msg + 4, w | (x << 24))
        p.call('cfw_macro_filter', int(lock))
        assert p.call('cfw_synth_in', dev, msg) == 123
        p.call('cfw_macro_filter', 0)
        assert e.r32(msg+4) == w | (x << 24)
        assert events.pop() == (dev, 6, w | (expected << 24)), (x, expected)
        assert not events

    e.w8(p.save + 24, 100)
    e.w32(out, 32767)
    assert p.call('cfw_lfo_out', 0) == 32767
    arm = 'LFO1 until Stop'
    off = 'Filter locks Off'
    toggle('Use VAP on Synth 1')
    e.w32(sb, 4)
    toggle('No room for LFO')
    send(40, 40)
    p.playing = True
    toggle('Stop to arm')
    p.playing = False
    toggle(arm)
    send(42, 42, False)
    send(42, 42, ch=1)
    send(42, 42, cc=106)
    send(42, 66)
    send(119, 127)
    toggle(off)
    assert events.pop() == (dev, 6, 105 << 16 | 119 << 24)
    toggle(arm)
    e.w32(out, -32768)
    send(12, 0)
    send(34, 10)
    send(10, 10, False)
    toggle(off)
    assert not events
    toggle(arm)
    e.w8(p.save + 24, 50)
    send(42, 30)
    e.write(name, b'Edit')
    toggle(off)
    assert not events
    toggle(arm)
    send(44, 32)
    e.w32(inst + b.INST_PATCH, owner)
    send(44, 44)
    toggle('Check Synth 1')
    e.w32(inst + b.INST_PATCH, patch)
    toggle(arm)
    send(40, 28)
    p.call('cfw_rand_reset')
    send(40, 40)
    toggle(arm)
    send(40, 28)
    p.call('cfw_macro_cancel')
    assert events.pop() == (dev, 6, 105 << 16 | 40 << 24)
    send(40, 40)
    toggle(arm)
    send(44, 32)
    p.call('cfw_macro_end', 1)
    assert events.pop() == (dev, 6, 105 << 16 | 44 << 24)
    send(44, 44)
    assert len(alloc) == 2, alloc
    print('PASS Synth 1 lock scope, depth, saturation, manual takeover, patch, Stop, reset and arena', alloc)


if __name__ == '__main__':
    check(Path(sys.argv[1]))
