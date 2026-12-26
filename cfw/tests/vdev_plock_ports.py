"""One fixed ramp followed by a silent bank 2 filter lock. Record all driver packets."""

import sys

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R1 as R1
from unicorn.arm_const import UC_ARM_REG_R2 as R2
from vdev_jam import device, link_symbol, main


def run(ppf, work):
    d = device(ppf, work)
    v, s = d.vp, d.s
    b = boards.of(v)
    synth = "--synth" in sys.argv
    typ = 6 if "--six" in sys.argv else 7
    port = "fw_synth_in" if synth else "fw_midi_usb"
    print("port", port, typ)
    t = 8
    stream = v.r32(d.sel + b.SEL_PVIEW)
    row = v.call_fn(d.vfn(stream, 0), stream, t)
    v.call_fn(d.vfn(row, 0x28), row, 2)
    assert v.call_fn(d.vfn(row, b.TRACK_VT_LEN), row) == 2
    for i in [0, 1]:
        q = d.step(t, i)
        assert not d.is_on(t, i)
        v.call_fn(d.vfn(q, b.STEP_VT_SET_ON), q, 1)
        for k, x in [
            (0, 80),
            (1, 12),
            (2, 53 if i else 79),
            (6, 60 + i * 6),
            (9, 32 if synth else 16),
            (10, 0),
            (18, 0),
            (19, 0),
        ] + ([] if i else [(16, typ), (17, 4)]):
            v.call_fn(d.vfn(q, b.STEP_VT_SET_PARAM), q, k, x)
            assert d.param(t, i, k) == x, (k, x, d.param(t, i, k))
        extra = bytes([0, 0, 0, i, 0, 0, 0, 0])
        v.mu.mem_write(d.out_word, extra)
        v.call_fn(link_symbol(ppf, "cfw_cx_put"), q, d.out_word)
        v.mu.mem_write(d.out_word, bytes(8))
        v.call_fn(link_symbol(ppf, "cfw_cx_get"), q, d.out_word)
        assert bytes(v.mu.mem_read(d.out_word, 8)) == extra

    def saved():
        return bytes(v.mu.mem_read(d.step(t, 0), b.BUF_STEP_SIZE * 2))

    events = []
    locks = []

    def record(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(R1), 8)
        if pkt[0] in (4, 5, 6) and (pkt[0] != 6 or pkt[6] != 123):
            events.append((cpu.audio_blocks, int(pkt[0]), int(pkt[4]), int(pkt[6]), int(pkt[7])))

    def lock(cpu):
        assert cpu.mu.reg_read(R1) == q
        r = cpu.mu.reg_read(R2)
        locks.append((cpu.audio_blocks, cpu.mu.mem_read(r + 1, 1)[0]))

    v.hook_addr(b.code(port), record)
    v.hook_addr(link_symbol(ppf, "cfw_mod_lock") & ~1, lock)
    v.mu.ctl_flush_tb()
    hle.enable_audio(v)
    s.run_ms(40)
    assert not events
    pre = saved()
    s.tap(b.BTN_PLAY, hold_ms=30, after_ms=936)
    s.tap(b.BTN_PLAY, hold_ms=33, after_ms=160)
    print("Locks", locks, "Events", events)
    assert not v.stopped and pre == saved() and len(locks) == 4
    assert all(r in (9, 10) for n, r in locks)
    assert all(
        [(k, p, x) for block, k, channel, p, x in events if block == n and k in (4, 6)]
        == [(6, 105 if synth else 74, 53)]
        for n, _ in locks
    ), events
    ons = [p for _, k, c, p, x in events if k == 4 and x]
    offs = [p for _, k, c, p, x in events if k == 5 or (k == 4 and not x)]
    assert ons == offs and len(ons) >= 4 and set(ons) == {60}, events
    print("PASS 4 locks, expected controller, no new attack, note ends balanced, grid unchanged")
    return True


if __name__ == "__main__":
    main(run)
