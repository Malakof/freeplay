#!/usr/bin/env python3
"""Compare the ARM Pulses map with an independent density model on a Sample row.

Usage: python3 cfw/tests/test_j62_stack.py BUILD_ROOT
No boot, SD or audio playback. The row, steps, pad refresh and toast use a synthetic fixture.
"""

from pathlib import Path
import sys

from test_j23_lfo import K66, PLUS, RT, Probe


def priority(size):
    # Interleave halves, quarters and eighths of the remaining timeline.
    order = [0]
    for width in (2, 4, 8, 16, 32, 64):
        order += [i + 64 // width for i in order]
    return list(dict.fromkeys(i * size // 64 for i in order)) if size else []


def check(root, profile):
    d = Probe(root, profile)
    d.load()
    e, b = d.e, d.b
    j = d.call('cfw_jam_state')
    assert j
    p = j + 1492
    buf = 0x2001c000
    e.w32(j, buf)
    start = buf + b.BUF_STEP0
    messages = []

    def toast(cpu, text, *_):
        messages.append(cpu.cstr(text))

    e.stub(d.sym['cfw_toast'], toast)
    vt = e.fake_vtable({0x0c: (lambda cpu, step, *_: cpu.r32(step + 4), 'is_on')})

    def read(address, n):
        return bytes(e.mu.mem_read(address, n))

    def apply(knob, delta):
        d.call('distribute', j, knob, delta & 0xffffffff)
        assert read(p, 1) == b'\1'
        return read(p + 16, length)

    # Feed the actual menu callback one mode at a time. Follow can only
    # play the pinned note here. Moving past it should restore the draft.
    length = 16
    track = e.alloc(8)
    # This fixture has a synthetic track vtable outside the stock code region.
    e.stub(d.sym['cfw_step_ok'], lambda cpu, obj, *_: int(obj == track))
    e.w32(track, e.fake_vtable({b.TRACK_VT_LEN: (lambda *_: length, 'track_length')}))
    e.w32(buf, e.fake_vtable({b.PV_VT_TRACK: (lambda *_: track, 'track')}))
    e.w32(b.sym('fw_app_obj') + b.APP_CTRL + b.CTRL_SEL + b.SEL_PVIEW, buf)
    e.stub(d.sym['cfw_colors_refresh_pads'], lambda *_: 0)
    field = e.alloc(4)
    e.w32(field, 1488)
    for i in range(64):
        st = start + i * b.BUF_STEP_SIZE
        e.w32(st, vt)
        e.w32(st + 4, int(i == 0))

    def mode(value):
        e.w32(j + 1488, value)
        d.call('option_changed', field)

    for original, sequence in ((1, [2, 3, 4, 5, 6, 5, 4, 3, 2, 1]),
                               (5, [4, 3, 2, 1, 2, 3, 4, 5])):
        e.w32(j + 1488, original)
        e.write(p, bytes([1, 0, length, 1, 0, 0, 0x21, 0]) + bytes(8))
        apply(13, 1)
        initial = apply(10, 4)
        counts = []
        for value in sequence:
            mode(value)
            assert read(p, 1) == bytes([1])
            assert read(p + 6, 1)[0] & 63 == 0x21
            plan = read(p + 16, length)
            counts.append(sum(bool(x) for x in plan))
            if value in (3, 4):
                assert plan == bytes([1]) + bytes(15)
            if value == 6:
                # A fourth-turn Auto Fill is active. Only a manual Fill
                # may borrow the extra hits of this Fill Stack preview.
                extra = start + b.BUF_STEP_SIZE
                for manual in (0, 1, 0):
                    e.write(j + 1464, bytes([manual, 16, 1, 0]))
                    result = d.call('cfw_pulse_source', extra)
                    assert result == (start if manual else extra)
                e.write(j + 1464, bytes(4))
        assert counts == [1 if v in (3, 4) else 5 for v in sequence], counts
        assert read(p + 16, length) == initial
        for state in (2, 3):
            e.write(p, bytes([state]))
            stored = read(p, 2512)
            for value in sequence:
                mode(value)
                assert read(p, len(stored)) == stored
        e.write(p, bytes([1]))
        mode(3)
        apply(10, 1)
        assert read(p + 3, 1)[0] == 1
        mode(0)
        assert read(p, 1) == bytes(1)
    print('PASS', profile, 'menu transit, contact bits, Fill Stack, pending copies, edit in Follow')

    cases = 0
    for length in range(1, 65):
        for pinned in (set(), {0, length - 1}):
            hits = {i for i in range(length) if i % 3 == 0}
            if pinned and length > 1:
                hits.discard(length - 1)
            for i in range(64):
                st = start + i * b.BUF_STEP_SIZE
                e.w32(st, vt)
                e.w32(st + 4, int(i in hits))
            initial = read(start, 64 * b.BUF_STEP_SIZE)
            locked = len(pinned & hits)
            free = sorted(set(range(length)) - pinned)
            count = len(free)
            order = priority(count)
            assert sorted(order) == list(range(count))
            for style, rotation in ((5, 0), (5, 1), (6, 0), (6, 1)):
                e.w32(j + 1488, style)
                e.write(p, bytes([0, 0, length, len(hits), 0, 0, 0, 0]))
                e.write(p + 8, sum(1 << i for i in pinned).to_bytes(8, 'little'))
                e.write(p + 16, b'\xff' * 64)
                apply(10, -64)
                if rotation:
                    apply(11, 1)
                before = {}
                for delta, sweep in ((1, range(count + 1)), (-1, range(count, -1, -1))):
                    last = None
                    for k in sweep:
                        plan = apply(10, 0 if last is None else delta)
                        assert read(p + 6, 1)[0] == 0x80
                        assert messages[-1] == f'Stack {locked + k}', messages[-1]
                        chosen = {free[(i + rotation) % count] for i in order[:k]} | (pinned & hits)
                        expected = bytes((i + 1 if i in hits else 1) if i in chosen else 0
                                         for i in range(length))
                        assert plan == expected, (profile, length, pinned, rotation, k, plan, expected)
                        assert read(p + 16 + length, 64 - length) == b'\xff' * (64 - length)
                        assert read(p + 3, 1)[0] == k + locked
                        if last is not None:
                            assert len(chosen ^ last) == 1
                        if delta < 0:
                            assert before[k] == plan
                        else:
                            before[k] = plan
                        last = chosen
                        cases += 1
                assert read(start, len(initial)) == initial
                assert read(j + 4004, 56) == bytes(56)
    print('PASS', profile, cases, 'maps, lengths 1 to 64, two rotations, pins, exact return')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply one build root')
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
