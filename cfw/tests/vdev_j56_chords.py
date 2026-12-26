#!/usr/bin/env python3
"""Check Copy in both orders and a press spanning the wrap on a Sample row."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import boards
import hle
import viewer
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
from vdev_chance import BTN_COPY
from vdev_jam import device, link_symbol, main, BTN_PLAY


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    pv = v.r32(jam)
    tr = v.call_fn(d.vfn(pv, 0), pv, 0)
    mgr = d.ctrl-b.APP_CTRL+b.APP_PATMGR+b.PM_VARIATIONS
    changes = []
    stock = []

    def record(cpu, kind):
        stock.append([kind, cpu.mu.reg_read(UC_ARM_REG_R1), cpu.mu.reg_read(UC_ARM_REG_R2), cpu.ms])

    v.hook_addr(b.code('fw_in_pad'), lambda cpu: record(cpu, 'pad'))
    v.hook_addr(b.code('fw_in_button'), lambda cpu: record(cpu, 'button'))
    v.mu.ctl_flush_tb()

    def body():
        return sha256(v.mu.mem_read(d.step(0, 0), 64*b.BUF_STEP_SIZE)).hexdigest()

    def setrow(index):
        v.call_fn(d.vfn(tr, 0x28), tr, 8)
        v.call_fn(d.vfn(d.step(0, index), b.STEP_VT_SET_ON), d.step(0, index), 1)
        return body()

    def tap(col):
        s.pad(0, col, hold_ms=35, after_ms=45)

    def verify(label, active, pending):
        playing = v.call_fn(d.vfn(tr, 0x64), tr)
        action = v.mu.mem_read(d.step(0, 0)-16, 1)[0]
        waiting = v.r32(mgr+0xa8) & 1
        target = v.r32(mgr+0x68) if waiting else None
        state = [label, v.ms, getattr(v, 'audio_blocks', 0), playing, action, waiting,
                 target, body(), viewer.leds(v)[:3]]
        changes.append(state)
        print(*state, flush=True)
        assert playing == active and body() == rows[active]
        assert action == (3 if pending is not None else 0)
        assert waiting == (pending is not None) and target == pending

    rows = [setrow(0)]
    tap(18)
    tap(1)
    rows.append(setrow(1))
    tap(0)
    assert rows[0] != rows[1]
    verify('Stopped', 0, None)
    hle.enable_audio(v)
    begin = v.ms
    s.tap(BTN_PLAY, hold_ms=35, after_ms=55)
    tap(1)
    verify('Queued', 0, 1)
    v.inputs.button(BTN_COPY, 0)
    s.run_ms(35)
    tap(0)
    v.inputs.button(BTN_COPY, 1)
    s.run_ms(45)
    verify('Copy then V1', 0, 1)
    v.inputs.pad(0, 0, 0)
    s.run_ms(35)
    s.tap(BTN_COPY, hold_ms=35, after_ms=45)
    v.inputs.pad(0, 0, 1)
    s.run_ms(45)
    verify('V1 then Copy', 0, 1)
    assert [a for k, i, a, _ in stock if k == 'button' and i == BTN_COPY] == [0, 1, 0, 1]
    # At 120 bpm, the eight-step wrap follows the initial hit by 1 second.
    s.run_ms(begin+935-v.ms)
    v.inputs.pad(0, 0, 0)
    s.run_ms(35)
    verify('Press before wrap', 0, 1)
    s.run_ms(130)
    verify('Held through wrap', 1, None)
    v.inputs.pad(0, 0, 1)
    s.run_ms(80)
    verify('Factory return after wrap', 1, 0)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=110)
    verify('Stop applies return', 0, None)
    assert [a for k, i, a, at in stock if k == 'pad' and i == 0 and at >= begin] == [0, 1]*3
    tap(1)
    verify('V2 intact', 1, None)
    tap(0)
    verify('V1 intact', 0, None)
    tap(18)
    report = dict(profile=b.profile, image=sha256(Path(ppf).read_bytes()).hexdigest(),
                  suite=sha256(Path(__file__).read_bytes()).hexdigest(), rows=rows,
                  stock=stock, changes=changes)
    (work/'evidence.json').write_text(json.dumps(report, indent=1))
    print('PASS stock Copy in both orders, held through wrap, Stop and restored rows')
    return not v.stopped


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply a patched PPF')
    main(run)
