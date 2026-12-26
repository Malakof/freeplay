#!/usr/bin/env python3
"""The actual Jack Gate duration in Note Length preview and after Apply, on the virtual Play."""
import hashlib
import os
from pathlib import Path
import struct
import sys
from vdev_midifx import Device, boot_snapshot, BTN_SHIFT, BTN_BOT, BTN_PLAY
from vdev_scale import JACK
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_SP
import hle


def jack_track(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    snap = str(work / f'{Path(ppf).name}.{sha[:10]}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    print(vp.profile['name'], sha)
    s.run_ms(300)
    vp.inputs.button(BTN_SHIFT, 0)
    s.run_ms(70)
    s.tap(2, after_ms=150)
    vp.inputs.button(BTN_SHIFT, 1)
    s.run_ms(180)
    s.pad(0, 0, hold_ms=40, after_ms=130)
    vp.inputs.pad(0, 0, 0)
    s.run_ms(100)
    s.knob(2, -40, after_ms=250)
    vp.inputs.pad(0, 0, 1)
    s.run_ms(250)
    return d


def run(ppf, work):
    d = jack_track(ppf, work)
    s, vp, rnd = d.s, d.vp, d.ctrl + 0x160
    st = d.step(8, 0)
    vp.call_fn(d.vfn(st, 0x10), st, 1, 240)  # one beat
    vp.call_fn(d.vfn(st, 0x10), st, 6, 60)
    s.pad(0, 19, hold_ms=40, after_ms=200)
    s.touch(9)
    s.run_ms(350)
    s.tap(BTN_BOT, after_ms=200)
    s.knob(9, 40, after_ms=250)
    s.knob(9, -2, after_ms=320)
    vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 1))
    for seed in range(100):
        vp.w32(rnd + 0x10, seed)
        vp.w32((vp.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        ticks = vp.call_fn(vp.r32(vp.r32(rnd)), rnd, st, 1, 240)
        if 440 <= ticks <= 700:
            break
    assert 440 <= ticks <= 700 and d.param(8, 0, 1) == 240, ticks
    print('Seed', seed, 'length preview', ticks, 'original', d.param(8, 0, 1))
    events = []

    def jack(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5) and pkt[4] == 0:
            events.append((4 if pkt[0] == 4 and pkt[7] else 5, pkt[6], cpu.audio_blocks))

    def play():
        events.clear()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=1150)
        pair = events.copy()
        print('Jack', pair, 'through audio block', vp.audio_blocks)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=200)
        assert [x[:2] for x in pair] == [(4, 60), (5, 60)], pair
        return pair[1][2] - pair[0][2]
    vp.hook_addr(JACK, jack)
    hle.enable_audio(vp)
    vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 0))
    plain = play()
    assert abs(plain - 44100 / (2 * 128)) <= 2, plain
    vp.mu.mem_write(rnd + 0x30, struct.pack('<f', 1))
    vp.w32(rnd + 0x10, seed)
    before = play()
    s.tap(4, after_ms=250)
    assert d.param(8, 0, 1) == ticks, (ticks, d.param(8, 0, 1))
    after = play()
    target = ticks * 44100 / (240 * 2 * 128)  # 120 bpm, 240 ticks per quarter
    print('Ticks', ticks, 'expected blocks', target, 'preview', before, 'applied', after)
    assert abs(before - target) <= 2 and abs(after - before) <= 1
    print('PASS Jack Note Off follows the preview and applied duration')


if __name__ == '__main__':
    work = Path(os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-length'))
    work.mkdir(parents=True, exist_ok=True)
    run(sys.argv[1], work)
