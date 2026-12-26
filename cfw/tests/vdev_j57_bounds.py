#!/usr/bin/env python3
"""Count virtual instructions and check all fourth-pass boundaries without playback."""
from unicorn import UC_HOOK_CODE
import boards
from vdev_jam import device, link_symbol, main
from vdev_midifx import PLAY


def run(ppf, work):
    d = device(ppf, work)
    v = d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    buf = v.r32(jam)
    grid = link_symbol(ppf, 'cfw_auto_grid')
    audio = link_symbol(ppf, 'cfw_jam_audio')
    first = d.step(0, 0)
    ctx = buf + b.BUF_CTX
    length = v.call_fn(d.vfn(buf, 0), buf, 0) + (0xc0 if PLAY else 0xcc)

    def arm(n):
        v.w32(length, n)
        v.w32(jam + 4076, 1)
        v.mu.mem_write(jam + 1465, b'\xff')

    def check(n, rank):
        observed = bytes(v.mu.mem_read(jam + 1465, 3))
        assert observed[0] == n, (n, rank, observed)
        assert bool(observed[1] & 1) == (rank % (4 * n) >= 3 * n), (n, rank, observed)
        assert v.mu.mem_read(jam + 4082, 1)[0] == (rank + 1) % (4 * n)

    def count(label, fn, *args):
        seen = 0

        def mark(*_):
            nonlocal seen
            seen += 1

        hook = v.mu.hook_add(UC_HOOK_CODE, mark)
        try:
            v.call_fn(fn, *args, max_insns=100000)
        finally:
            v.mu.hook_del(hook)
        print(label, seen, 'instructions')
        assert not v.stopped and seen

    v.call_fn(audio, 128, 8192)
    count('idle block', audio, 256, 8192)
    count('idle step', grid, first, ctx)
    arm(64)
    count('first grid', grid, first, ctx)
    check(64, 0)
    count('steady block', audio, 384, 8192)
    count('steady step', grid, d.step(0, 1), ctx)
    check(64, 1)

    # CC123 may arrive without a transport stop. Even at identical first
    # steps it cannot reset the pattern counters and arm a new fourth pass.
    scratch = 0x0ffe1000
    v.mu.mem_map(scratch, 4096)
    v.w32(scratch, 6)
    v.w32(scratch + 4, 123 << 16)
    msg = link_symbol(ppf, 'cfw_mfx_msg')
    assert not v.call_fn(msg, scratch + 8, scratch, b.sym('fw_midi_jack'), 0)
    v.call_fn(audio, 512, 8192)
    v.call_fn(grid, first, ctx)
    assert not v.mu.mem_read(jam + 1465, 1)[0], 'CC123 silently restarted Auto Fill'
    print('PASS CC123 with no stopped foreground cannot restart on step 1')

    arm(16)
    assert not v.call_fn(msg, scratch + 8, scratch, b.sym('fw_midi_jack'), 0)
    v.call_fn(audio, 576, 8192)
    assert v.mu.mem_read(jam + 1465, 1)[0] == 255
    v.call_fn(grid, first, ctx)
    check(16, 0)
    print('PASS pending CC123 preserves an independently armed count')

    for n in (1, 2, 3, 5, 15, 16, 63, 64):
        arm(n)
        for i in range(4 * n + 1):
            v.call_fn(grid, d.step(0, i % n), ctx)
            check(n, i)
        print('PASS reference', n, 'steps, turn four and wrap')

    for pos, offset in [(1, 0), (0, 1), (0, -b.BUF_TRACK_STRIDE), (0, 16 * b.BUF_TRACK_STRIDE)]:
        arm(16)
        v.call_fn(grid, d.step(0, pos), ctx + offset)
        assert not v.mu.mem_read(jam + 1465, 1)[0]
    for n in (0, 65, 0xffffffff):
        arm(n)
        v.call_fn(grid, first, ctx)
        assert not v.mu.mem_read(jam + 1465, 1)[0]
    print('PASS refuse mid-pattern start, invalid context and invalid reference length')
    arm(16)
    v.call_fn(grid, first, ctx)
    check(16, 0)
    for offset, value in [(0x5c - (0xc0 if PLAY else 0xcc), 0x40000000), (0x58, 1)]:
        before = v.r32(length + offset)
        v.w32(length + offset, value)
        v.call_fn(audio, 640, 8192)
        assert not v.mu.mem_read(jam + 1465, 1)[0], offset
        v.w32(length + offset, before)
        arm(16)
        v.call_fn(grid, first, ctx)
        check(16, 0)
    print('PASS changing the speed multiplier or queuing a variation cancels the count')
    for i, n in [(14, 17), (15, 15)]:
        v.w32(length + i * b.BUF_TRACK_STRIDE, n)
    v.call_fn(audio, 768, 8192)
    assert not v.mu.mem_read(jam + 1465, 1)[0]
    print('PASS two opposite length changes with constant total fall back to manual')
    return not v.stopped


if __name__ == '__main__':
    main(run)
