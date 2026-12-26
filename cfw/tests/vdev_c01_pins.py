#!/usr/bin/env python3
"""Compare Pulses in two fresh virtual boots, with --legacy for B2R only.

Compare pins.json between the two runs on each profile. The test drives ARM
handlers at rest. vdev_pulses.py covers real panel input, playback and Undo.
"""

from hashlib import sha256
import json
import sys

from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_R0

import boards
from vdev_jam import device, link_symbol, main, midi


def run(ppf, work):
    legacy = '--legacy' in sys.argv
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    midi(d)
    s.pad(0, 0, hold_ms=45, after_ms=105)
    pv = v.r32(d.sel + b.SEL_PVIEW)
    track = v.call_fn(d.vfn(pv, 0), pv, 8)
    steps = [d.step(8, i) for i in range(64)]
    s.pad(0, b.SELECT_COL, hold_ms=45, after_ms=150)
    v.inputs.button(b.BTN_SHIFT, 0)
    s.run_ms(65)
    j = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    assert j and v.r32(j) == pv and b.BUF_STEP_SIZE == 42
    p = j + 1492
    keep = p + 8
    mapping = keep + (64 if legacy else 8)
    body = mapping + 64
    action, led, source = (link_symbol(ppf, 'cfw_pulse_' + name)
                           for name in ('input', 'led', 'source'))
    messages, writes, records = [], [], []

    def read(address, n):
        return bytes(v.mu.mem_read(address, n))

    def toast(cpu):
        text = read(cpu.mu.reg_read(UC_ARM_REG_R0), 28).split(b'\0')[0]
        messages.append(text.decode('ascii'))

    def write(mu, access, addr, size, value, data):
        writes.append((addr - keep, size, value))

    v.hook_addr(link_symbol(ppf, 'cfw_toast'), toast)
    v.mu.hook_add(UC_HOOK_MEM_WRITE, write, begin=keep, end=mapping - 1)

    def pins():
        bits = read(keep, mapping - keep)
        if legacy:
            assert max(bits) <= 1
            return sum(value << i for i, value in enumerate(bits))
        return int.from_bytes(bits, 'little')

    def turn(knob, delta):
        messages.clear()
        writes.clear()
        assert v.call_fn(action, 2, knob, delta) == 1
        assert len(messages) == 1, (knob, delta, messages)
        if not legacy:
            assert read(j + 4004, 56) == bytes(56)
        assert before == read(steps[0], 64 * b.BUF_STEP_SIZE)
        trace.append((knob, delta, messages[0], pins(), read(p, 8).hex(), read(mapping, n).hex()))

    def snapshot():
        colours, routing = [], []
        for i, step in enumerate(steps):
            rgb = v.call_fn(led, 8, i)
            assert bool(rgb) == (i < n)
            colours.append(read(rgb, 3).hex() if rgb else None)
            src = v.call_fn(source, step)
            routing.append(steps.index(src) if src else None)
        assert not v.call_fn(led, 9, 0)
        trace.append((colours, routing))

    for mode in range(1, 5):
        v.w32(j + 1488, mode)
        for n in (1, 5, 8, 9, 63, 64):
            trace = []
            v.call_fn(d.vfn(track, 0x28), track, n)
            assert v.call_fn(d.vfn(track, b.TRACK_VT_LEN), track) == n
            # A locked step and a MIDI note below 12 must survive edits to
            # neighbouring pins, including across both sides of a byte.
            forced = {i for i in (6, 9, 55, 62) if i < n}
            for i, st in enumerate(steps):
                v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, int(i % 3 != 1 or i in forced))
                for key, value in ((6, 10 if i in (9, 55) else 48 + i % 12), (0, 58 + i)):
                    v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, key, value)
                mask = read(st + 0x29, 1)[0] & ~0x10
                v.mu.mem_write(st + 0x29, bytes([mask | (0x10 if i in (6, 62) else 0)]))
            before = read(steps[0], 64 * b.BUF_STEP_SIZE)
            expected = sum(1 << i for i in forced)
            turn(10, 1)
            assert read(p, 3) == bytes([1, 8, n]), trace
            assert pins() == expected, (hex(pins()), hex(expected), trace)
            snapshot()
            cursor = 0
            edges = sorted(i for i in {0, 1, 7, 8, 56, 63, n - 1} - forced if i < n)
            for delta, positions in ((1, edges), (-1, edges[::-1]), (1, edges[::2])):
                for i in positions:
                    if i != cursor:
                        turn(12, i - cursor)
                        cursor = i
                    turn(13, delta)
                    expected = expected | 1 << i if delta > 0 else expected & ~(1 << i)
                    assert pins() == expected
                    if not legacy:
                        # Only one byte store changes the cursor pin. Stores
                        # that reassert a protected neighbour leave it intact.
                        bit = 1 << (i % 8)
                        relevant = [x for x in writes if x[0] == i // 8]
                        assert relevant and all(size == 1 for _, size, _ in writes)
                        assert all(bool(value & bit) == (delta > 0) for _, _, value in relevant)
                turn(11, -1)
                snapshot()
            turn(14, 1)
            assert read(p, 1) == b'\x02', trace[-1]
            stored = []
            for i, src in enumerate(read(mapping, n)):
                if src:
                    row = read(body + 38 * i, 38)
                    assert row == read(steps[src - 1] + 4, 38)
                    stored.append((i, row.hex()))
            turn(14, -1)
            assert read(p, 1) == b'\0'
            records.append((mode, n, sha256(before).hexdigest(), trace, stored))
            print('PASS', mode, n, len(stored), len(trace))
    (work / 'pins.json').write_text(json.dumps(records, indent=1) + '\n')
    return not v.stopped


if __name__ == '__main__':
    main(run)
