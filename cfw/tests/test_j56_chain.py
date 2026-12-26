#!/usr/bin/env python3
"""Exercise the linked Chain guards, including interrupted listener calls.

The fixture uses real firmware code with synthetic objects. The actual
listener, menu and Jack tests live in vdev_j56_chain.py.
"""
from hashlib import sha256
from pathlib import Path
import sys

from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def run(root, profile):
    d = Probe(root, profile)
    saved = d.load()
    e, b = d.e, d.b
    jam = d.call('cfw_jam_state')
    chain = jam + 4120
    image = root / (PLUS if profile == PLUS else K66)
    print(profile, sha256(next(image.glob('*.ppf')).read_bytes()).hexdigest())
    grid, ui, screen, seq, buf = 0x20008000, 0x20008800, 0x20008c00, 0x20008e00, 0x2001e000
    app = b.sym('fw_app_obj')
    ctrl, listener, pm = app+b.APP_CTRL, app+b.APP_LISTENER, app+b.APP_PATMGR
    vm = pm + b.PM_VARIATIONS
    flags = vm + 0xa8
    assert flags < buf and buf + 16*b.BUF_TRACK_STRIDE + 16 < 0x2002a000
    e.w32(app+b.APP_SEQ_PTR, seq)
    # Use internal RAM for the table. The K66 excludes M7 SDRAM.
    vt = seq + 0x100
    e.w32(seq, vt)
    e.w32(vt + b.SEQ_VT_PLAY_BUF, e.fake_fn(lambda *_: buf, 'current'))
    e.w32(vt + b.SEQ_VT_PLAYING, e.fake_fn(lambda *_: playing, 'rolling'))
    e.w32(listener+b.LISTENER_UI, ui)
    e.w32(ui+b.UI_PARAM_SCREEN, screen)
    e.w32(grid, b.sym('fw_step_mode_vt'))
    e.w32(jam, buf)
    del e.stubs[d.sym['cfw_jam_stop'] & ~1]
    e.stub(d.sym['cfw_toast'], lambda *_: int(ready))
    e.stub(d.sym['cfw_step_on'], lambda _, st, *_args: int(st == steps and occupied))
    taps = []

    def listener_call(cpu, obj, pad, state, value):
        nonlocal playing
        assert obj == listener and not value
        assert state == (len(taps) & 1)
        taps.append(pad)
        if state == interrupt:
            playing = 0
            e.w32(jam+4052, e.r32(jam+4052)+1)
        if state == b.IN_RELEASE and playing:
            target = pad % 20
            e.w32(vm+0x68+4*t, target)
            e.w32(flags, 1 << t)
            e.w32(steps-8, target)
            e.w8(steps-16, 3)
        return 0
    e.stub(b.sym('fw_in_pad'), listener_call)

    def visit(column):
        d.call('cfw_cycle_step', buf+0x10+t*b.BUF_TRACK_STRIDE, column)

    def main():
        d.call('chain_main', jam, app, grid)

    for t in (0, 7, 8, 15):
        steps = buf+b.BUF_STEP0+t*b.BUF_TRACK_STRIDE
        for slot in (0, 1):
            pad = (t % 8)*20 + 1-slot
            for case in ('speed', 'flag', 'mode', 'retry', 'pending',
                         'one', 'four', 'empty', 'stopped', 'manual', 'queued', 'pattern',
                         'bank', 'view', 'chord', 'live', 'auto', 'hold', 'late', 'press', 'release'):
                interrupt = {'press': b.IN_PRESS, 'release': b.IN_RELEASE}.get(case, 255)
                taps.clear()
                e.w32(ctrl+b.CTRL_MODE, grid)
                e.w32(ctrl+b.CTRL_SEL+b.SEL_PVIEW, buf)
                e.w32(ui+b.UI_CUR_SCREEN, screen)
                e.w8(grid+b.MODE_BANK, t//8)
                e.w8(grid+b.MODE_LIVE_REC, 0)
                e.write(grid+b.MODE_PRESSED, bytes(16))
                e.w32(grid+b.MODE_VARIATION_ROWS, 1 << t)
                e.w32(vm+4, pm)
                e.w32(vm+12, seq)
                e.w32(pm+b.PM_PLAYING, 127)
                e.w32(pm+b.PM_QUEUED, 0xffffffff)
                e.w32(flags, 0)
                e.w8(steps-16, 0)
                track = steps-b.BUF_STEP0+0x10
                e.w32(track+0x5c, 0 if case == 'speed' else 0x3f800000)
                e.w8(track+0x60, int(case == 'flag'))
                e.w8(0x20009400+0x164, int(case == 'mode'))
                e.w32(steps-0x68-12, 0x20009400)
                e.w32(steps-0x68, 15+(t & 1))
                e.w32(steps-0x68+16, 1)
                e.w32(steps-0x68+20, 1)
                e.w32(jam+4076, 0)
                e.write(chain, bytes(12))
                e.w32(chain, 2 if case == 'four' else 1)
                ready = case != 'retry'
                playing, occupied = 0, case != 'empty'
                e.w32(steps-4, 1-slot)
                main()
                occupied = True
                e.w32(steps-4, slot)
                main()
                if not ready:
                    assert not e.r8(chain+7)
                    ready = True
                    main()
                playing = 1
                if case == 'four':
                    for _ in range(3):
                        visit(0)
                        main()
                        assert not taps
                visit(0)
                if case == 'manual':
                    d.call('cfw_gate_input', b.IN_PAD, (t % 8)*20+slot, b.IN_PRESS)
                elif case == 'pending':
                    e.w8(steps-16, 3)
                    e.w32(flags, 1 << t)
                    main()
                    assert not taps
                    e.w8(steps-16, 0)
                    e.w32(flags, 0)
                elif case == 'queued':
                    e.w32(flags, 1 << t)
                elif case == 'pattern':
                    e.w32(pm+b.PM_QUEUED, 126)
                elif case == 'stopped':
                    playing = 0
                    d.call('cfw_jam_stop')
                elif case == 'bank':
                    e.w8(grid+b.MODE_BANK, 1-t//8)
                elif case == 'view':
                    e.w32(grid+b.MODE_VARIATION_ROWS, 0)
                elif case == 'chord':
                    e.w32(grid+b.MODE_VARIATION_ROWS, 3 << (8*(t//8)))
                elif case == 'live':
                    e.w8(grid+b.MODE_LIVE_REC, 1)
                elif case == 'auto':
                    e.w32(jam+4076, 1)
                elif case == 'hold':
                    e.w32(grid+b.MODE_PRESSED, 1)
                elif case == 'late':
                    visit(1)
                main()
                main()
                expected = case in ('one', 'four', 'press', 'release', 'retry', 'pending')
                assert taps == ([pad]*2 if expected else []), (profile, case, t, slot, taps)
                if interrupt != 255:
                    assert e.r8(chain+7) == 0
    for option, weight1 in ((3, 3), (4, 1)):
        interrupt = 255
        playing, occupied = 0, True
        e.write(chain, bytes(12))
        e.w32(chain, option)
        e.w32(grid + b.MODE_VARIATION_ROWS, 1 << t)
        e.w32(steps-4, 1)
        main()
        e.w32(steps-4, 0)
        main()
        playing = 1
        seed, slot = 0, 0
        observed = [0, 0]
        for decision in range(64):
            taps.clear()
            for turn in range(3):
                visit(0)
                main()
                assert not taps and (e.r16s(chain+10) & 65535) == seed
            seed = (25173*seed + 13849) % 65536
            choice = int(seed // 16384 >= weight1)
            visit(0)
            main()
            main()
            assert (e.r16s(chain+10) & 65535) == seed
            assert taps == ([] if choice == slot else [(t % 8)*20 + choice]*2)
            observed[choice] += 1
            slot = choice
            e.w32(flags, 0)
            e.w8(steps-16, 0)
            e.w32(steps-4, slot)
        print('PASS 64 four-turn decisions', option, observed)
    assert bytes(e.mu.mem_read(d.save, SIZE)) == saved
    print('PASS 168 combinations, both banks, step boundaries, refusals, paired calls, unchanged settings')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply a build root')
    for board in (PLUS, RT, K66):
        run(Path(sys.argv[1]), board)
