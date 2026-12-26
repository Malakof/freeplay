#!/usr/bin/env python3
"""Exercise the linked variation guards with synthetic stock objects.

Run with one build root. The panel and driver are covered separately
in vdev_j56_cancel.py. This test makes no card or hardware accesses.
"""
from hashlib import sha256
from pathlib import Path
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PRIMASK
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def run(root, profile):
    d = Probe(root, profile)
    d.load()
    e, b = d.e, d.b
    jam = d.call('cfw_jam_state')
    tap = jam + 4024
    image = root / (PLUS if profile == PLUS else K66)
    print(profile, sha256(next(image.glob('*.ppf')).read_bytes()).hexdigest())
    # Keep the playing buffer clear of all synthetic controller objects.
    grid, ui, screen, seq, buf = 0x20008000, 0x20008800, 0x20008c00, 0x20008e00, 0x2001e000
    app = b.sym('fw_app_obj')
    ctrl, listener, pm = app+b.APP_CTRL, app+b.APP_LISTENER, app+b.APP_PATMGR
    vm = pm + b.PM_VARIATIONS
    flags = vm + 0xa8
    assert flags < buf and buf + 16*b.BUF_TRACK_STRIDE + 16 < 0x2002a000
    read = lambda addr, n: bytes(e.mu.mem_read(addr, n))
    save = read(d.save, SIZE)
    e.w32(app+b.APP_SEQ_PTR, seq)
    e.w32(seq, e.fake_vtable({
        b.SEQ_VT_PLAY_BUF: (lambda *_: playing_buffer, 'current'),
        b.SEQ_VT_PLAYING: (lambda *_: playing, 'rolling')}))
    e.w32(listener+b.LISTENER_UI, ui)
    e.w32(ui+b.UI_PARAM_SCREEN, screen)
    e.w32(grid, b.sym('fw_step_mode_vt'))
    e.w32(jam, buf)
    del e.stubs[d.sym['cfw_jam_stop'] & ~1]
    actions = [buf+b.BUF_STEP0+t*b.BUF_TRACK_STRIDE-16 for t in range(16)]
    writes = []

    def watch(cpu, access, addr, size, value, unused):
        if addr in actions or addr == flags:
            writes.append((addr, size, value, cpu.reg_read(UC_ARM_REG_PRIMASK)))

    e.mu.hook_add(UC_HOOK_MEM_WRITE, watch, begin=flags, end=actions[-1])
    counts = [0, 0]
    for track in range(16):
        for active in (0, 1, 15):
            pending = 0 if active else 1
            pad = (track % 8)*20 + active
            action = actions[track]
            target = vm+0x68+track*4
            bit = 1 << track

            def event(kind, key, val):
                assert not d.call('cfw_gate_input', kind, key, val)
                if kind == b.IN_PAD:
                    e.w32(grid+b.MODE_PRESSED+4*(track % 8//2),
                          0 if val == b.IN_RELEASE else 1 << (active+16*(track % 2)))
                    d.call('cfw_variation_after', key, val)

            def fixture():
                e.w32(ctrl+b.CTRL_MODE, grid)
                e.w32(ctrl+b.CTRL_SEL+b.SEL_PVIEW, buf)
                e.w32(ui+b.UI_CUR_SCREEN, screen)
                e.w8(grid+b.MODE_BANK, track//8)
                e.w8(grid+b.MODE_LIVE_REC, 0)
                e.w8(grid+0x18, 0)
                e.w8(listener+b.LISTENER_SHIFT, 0)
                e.write(grid+b.MODE_PRESSED, bytes(16))
                e.w32(grid+b.MODE_VARIATION_ROWS, bit)
                e.w32(vm+4, pm)
                e.w32(vm+12, seq)
                e.w32(pm+b.PM_PLAYING, 127)
                e.w32(pm+b.PM_QUEUED, 0xffffffff)
                e.w32(flags, 65535)
                e.w32(target, pending)
                e.w8(action, 3)
                e.w32(action+8, pending)
                e.w32(action+12, active)
                e.w32(b.sym('fw_millis'), 0xffffff80)
                assert not e.r32(tap)

            for case in ('short', 'limit', 'hold', 'copy', 'copy_first', 'shift', 'encoder',
                         'second_pad', 'held', 'other_bank', 'keyboard', 'live', 'closed', 'page',
                         'mode', 'view', 'buffer', 'pattern', 'pattern_next', 'stopped', 'stop',
                         'swapped', 'other', 'owner', 'inactive', 'manager', 'none'):
                playing_buffer, playing = buf, 1
                fixture()
                if case == 'copy_first':
                    event(b.IN_KEY, 5, b.IN_PRESS)
                if case == 'held':
                    e.w32(grid+b.MODE_PRESSED+4*((track//2+1) % 4), 1)
                event(b.IN_PAD, pad, b.IN_PRESS)
                if case not in ('held', 'copy_first'):
                    assert e.r32(tap), (track, active, case)
                if case == 'hold':
                    event(b.IN_PAD, pad, b.IN_HOLD)
                elif case == 'copy':
                    event(b.IN_KEY, 5, b.IN_PRESS)
                    event(b.IN_KEY, 5, b.IN_RELEASE)
                elif case == 'shift':
                    e.w8(listener+b.LISTENER_SHIFT, 1)
                elif case == 'encoder':
                    event(b.IN_ENC, 0, 1)
                elif case == 'second_pad':
                    event(b.IN_PAD, (pad+20) % 160, b.IN_PRESS)
                elif case == 'other_bank':
                    e.w8(grid+b.MODE_BANK, 1-track//8)
                elif case == 'keyboard':
                    e.w8(grid+0x18, 1)
                elif case == 'live':
                    e.w8(grid+b.MODE_LIVE_REC, 1)
                elif case == 'closed':
                    e.w32(grid+b.MODE_VARIATION_ROWS, 0)
                elif case == 'page':
                    e.w32(ui+b.UI_CUR_SCREEN, 0)
                elif case == 'mode':
                    e.w32(ctrl+b.CTRL_MODE, 0)
                elif case == 'view':
                    e.w32(ctrl+b.CTRL_SEL+b.SEL_PVIEW, 0)
                elif case == 'buffer':
                    playing_buffer = 0
                elif case == 'pattern':
                    e.w32(pm+b.PM_PLAYING, 126)
                elif case == 'pattern_next':
                    e.w32(pm+b.PM_QUEUED, 1)
                elif case == 'stopped':
                    playing = 0
                elif case == 'stop':
                    d.call('cfw_jam_stop')
                elif case == 'swapped':
                    e.w8(action, 0)
                    e.w32(action+12, pending)
                    e.w32(action+8, active)
                elif case == 'other':
                    e.w32(target, 7)
                    e.w32(action+8, 7)
                elif case == 'owner':
                    e.w32(target, 7)
                elif case == 'inactive':
                    e.w8(action, 0)
                elif case == 'manager':
                    e.w32(vm+4, 0)
                elif case == 'none':
                    e.w32(flags, 65535 & ~bit)
                e.w32(b.sym('fw_millis'), 152 if case == 'limit' else 151)
                writes.clear()
                event(b.IN_PAD, pad, b.IN_RELEASE)
                expected = [(action, 1, 0, 1), (flags, 4, 65535 & ~bit, 1)]
                assert writes == (expected if case == 'short' else []), (case, track, active, writes)
                assert not e.mu.reg_read(UC_ARM_REG_PRIMASK)
                if case == 'copy_first':
                    event(b.IN_KEY, 5, b.IN_RELEASE)
                assert not e.r32(tap), (case, track, active, 'stale tap')
                if case == 'page':
                    e.w32(ui+b.UI_CUR_SCREEN, screen)
                    event(b.IN_PAD, pad, b.IN_RELEASE)
                    assert not writes, 'duplicate release after a page change'
                counts[case != 'short'] += 1
    # All twelve front keys, in both press orders. Missing key-up must
    # preserve the lockout through Stop. A matching release restores use.
    for key in range(b.BTN_VIEW+1):
        for first in (True, False):
            playing_buffer, playing = buf, 1
            fixture()
            if first:
                event(b.IN_KEY, key, b.IN_PRESS)
            event(b.IN_PAD, pad, b.IN_PRESS)
            if not first:
                event(b.IN_KEY, key, b.IN_PRESS)
            event(b.IN_PAD, pad, b.IN_RELEASE)
            assert e.r16s(tap+4) == 1 << key and not e.r32(tap)
            d.call('cfw_jam_stop')
            event(b.IN_PAD, pad, b.IN_PRESS)
            event(b.IN_PAD, pad, b.IN_RELEASE)
            assert e.r32(flags) == 65535 and e.r8(action) == 3
            event(b.IN_KEY, key, b.IN_RELEASE)
            assert not e.r16s(tap+4)
            event(b.IN_PAD, pad, b.IN_PRESS)
            event(b.IN_PAD, pad, b.IN_RELEASE)
            assert e.r32(flags) == 65535 & ~bit and not e.r8(action)
    # A long hold cannot become a fresh tap when the short timer turns over.
    fixture()
    event(b.IN_PAD, pad, b.IN_PRESS)
    event(b.IN_PAD, pad, b.IN_HOLD)
    e.w32(b.sym('fw_millis'), 8300-128)
    event(b.IN_PAD, pad, b.IN_RELEASE)
    assert e.r32(flags) == 65535 and e.r8(action) == 3
    # Lose the hold event too. The foreground must retire the press before
    # the 13-bit clock can wrap. A buffer change also retires a short tap.
    del e.stubs[d.sym['cfw_jam_main'] & ~1]
    e.stub(d.sym['cfw_iso_watch'], lambda *_: 0)
    # All four side columns on every row. The same 32-bit word holds
    # either a candidate tap or the exact held side pads, never both.
    def side(n, val):
        number = (n//4)*20 + 16 + n % 4
        assert not d.call('cfw_gate_input', b.IN_PAD, number, val)
        d.call('cfw_variation_after', number, val)

    def mask(sides, buttons=0):
        assert e.r32(tap) == sides
        assert (e.r16s(tap+4) & 65535) == ((0x8000 if sides else 0) | buttons)

    marker = []
    def side_writes(cpu, access, addr, size, value, unused):
        marker.append((addr, size, cpu.reg_read(UC_ARM_REG_PRIMASK)))

    hook = e.mu.hook_add(UC_HOOK_MEM_WRITE, side_writes, begin=tap, end=tap+5)
    for position in range(32):
        fixture()
        event(b.IN_PAD, pad, b.IN_PRESS)
        assert e.r32(tap)
        marker.clear()
        side(position, b.IN_PRESS)
        assert marker == [(tap, 4, 1), (tap+4, 2, 1)]
        mask(1 << position)
        # Leave the page while the side pad is held, then return.
        e.w32(ui+b.UI_CUR_SCREEN, 0)
        e.w32(ctrl+b.CTRL_MODE, 0)
        event(b.IN_PAD, pad, b.IN_RELEASE)
        mask(1 << position)
        e.w32(ctrl+b.CTRL_MODE, grid)
        e.w32(ui+b.UI_CUR_SCREEN, screen)
        d.call('cfw_jam_stop')
        mask(1 << position)
        event(b.IN_PAD, pad, b.IN_PRESS)
        event(b.IN_PAD, pad, b.IN_RELEASE)
        assert e.r32(flags) == 65535 and e.r8(action) == 3
        # A lost release is recovered by the next complete tap on that pad.
        side(position, b.IN_PRESS)
        mask(1 << position)
        marker.clear()
        side(position, b.IN_RELEASE)
        assert marker[:2] == [(tap, 4, 1), (tap+4, 2, 1)]
        mask(0)
        event(b.IN_PAD, pad, b.IN_PRESS)
        event(b.IN_PAD, pad, b.IN_RELEASE)
        assert e.r32(flags) == 65535 & ~bit and not e.r8(action)
    fixture()
    event(b.IN_PAD, pad, b.IN_PRESS)
    intercepted = []
    # Run the real listener branch with boot upkeep stubbed and force
    # a release owned by a different panel. K66 has no optional block.
    e.stub(d.sym['activity'], lambda *_: 0)
    if 'cfw_ext_ok' in d.sym:
        e.stub(d.sym['cfw_ext_ok'], lambda *_: 1)
    e.stub(d.sym['cfw_jam_select'], lambda _, l, k, v, *_a: intercepted.append((k, v)) or 1)
    d.call('cfw_in_pad', listener, pad, b.IN_RELEASE, 0)
    assert intercepted == [(pad, b.IN_RELEASE)]
    mask(0)
    event(b.IN_PAD, pad, b.IN_RELEASE)
    assert e.r32(flags) == 65535
    for i in range(32):
        side(i, b.IN_PRESS)
        mask((2 << i)-1)
    event(b.IN_KEY, b.BTN_SHIFT, b.IN_PRESS)
    mask(0xffffffff, 1 << b.BTN_SHIFT)
    event(b.IN_KEY, b.BTN_SHIFT, b.IN_RELEASE)
    e.w32(b.sym('fw_millis'), 4000)
    for other in (buf, 0, buf):
        d.call('cfw_jam_main', jam, app, other)
        mask(0xffffffff)
    for i in reversed(range(32)):
        side(i, b.IN_RELEASE)
        mask((1 << i)-1)
    e.mu.hook_del(hook)
    print('PASS 32 side pads, chord, duplicate, lost and intercepted release, page exit, Stop, buffer, expiry, recovery')
    fixture()
    event(b.IN_PAD, pad, b.IN_PRESS)
    assert e.r32(tap)
    e.w32(b.sym('fw_millis'), 151)
    d.call('cfw_jam_main', jam, app, buf)
    assert e.r32(tap)
    e.w32(b.sym('fw_millis'), 152)
    d.call('cfw_jam_main', jam, app, buf)
    assert not e.r32(tap)
    e.w32(b.sym('fw_millis'), 8300-128)
    event(b.IN_PAD, pad, b.IN_RELEASE)
    assert e.r32(flags) == 65535 and e.r8(action) == 3
    fixture()
    event(b.IN_PAD, pad, b.IN_PRESS)
    assert e.r32(tap)
    d.call('cfw_jam_main', jam, app, 0)
    assert not e.r32(tap) and not e.r32(jam)
    print('PASS 12 keys in both orders, missing key releases through Stop, recovery, 8.3 s hold, expiry and buffer change')
    assert read(d.save, SIZE) == save
    print('PASS', profile, counts[0], 'withdrawals,', counts[1], 'guards, paired writes under PRIMASK')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply a build root')
    print('Suite', sha256(Path(__file__).read_bytes()).hexdigest())
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
