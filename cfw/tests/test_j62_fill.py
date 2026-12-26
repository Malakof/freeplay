#!/usr/bin/env python3
"""Check manual and automatic Fill at the two consumers of a Pulses preview.

Usage: python3 cfw/tests/test_j62_fill.py BUILD_ROOT
The fixture supplies a sample row and records calls to the stock trigger.
"""

from pathlib import Path
import sys

from test_j23_lfo import K66, PLUS, RT, Probe


def check(root, profile):
    d = Probe(root, profile)
    d.load()
    e, b = d.e, d.b
    j = d.call('cfw_jam_state')
    assert j
    buf = 0x2001c000
    e.w32(j, buf)
    start = buf + b.BUF_STEP0
    extra = start + b.BUF_STEP_SIZE
    vt = e.fake_vtable({0x0c: (lambda cpu, step, *_: cpu.r32(step + 4), 'is_on')})
    for step in (start, extra):
        e.w32(step, vt)
        e.w32(step + 4, int(step == start))
    calls = []

    def trigger(cpu, step, ctx, *_):
        calls.append((step, ctx))
        return 0

    e.stub(b.sym('fw_trigger_step'), trigger)
    # Live map on row zero, with the original sound repeated on step two.
    p = j + 1492
    e.write(p, bytes([1, 0, 16, 2]) + bytes(12) + bytes([1, 1]))
    checks = 0
    for gate in (3, 4):
        # Encode Fill / No Fill as in vdev_j57_fill.py.
        code = 0x1f000 + gate
        e.write(start + 37, bytes([code & 255]))
        e.write(start + 40, bytes([(code >> 3) & 224, ((code >> 11) & 15) | ((code >> 10) & 96)]))
        assert d.call('cfw_gate_of', start) == gate
        for mode in range(1, 7):
            e.w32(j + 1488, mode)
            for manual in (0, 1):
                for auto in (0, 1):
                    e.write(j + 1464, bytes([manual, 16, auto, 0]))
                    manual_only = mode in (2, 4, 6)
                    source = d.call('cfw_pulse_source', extra)
                    assert source == (extra if manual_only and not manual else start)
                    for sequenced in (0, 1):
                        calls.clear()
                        d.call('cfw_jam_trigger', start, buf + b.BUF_CTX, 0, start, sequenced)
                        fill = manual or (auto and sequenced and not manual_only)
                        expected = [(start, buf + b.BUF_CTX)] if bool(fill) == (gate == 3) else []
                        assert calls == expected, (gate, mode, manual, auto, sequenced, calls)
                        checks += 1
    print('PASS', profile, checks, 'Fill and No Fill decisions across all six modes')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply one build root')
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
