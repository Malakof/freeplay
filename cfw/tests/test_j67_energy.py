#!/usr/bin/env python3
"""Exercise the Energy attack gate with linked code and a synthetic trigger."""

from hashlib import sha256
from pathlib import Path
import sys

from test_j23_lfo import K66, PLUS, RT, Probe, SIZE


def check(root, profile):
    d = Probe(root, profile)
    saved = d.load()
    e, b = d.e, d.b
    j = d.call('cfw_jam_state')
    assert j
    image = root / (PLUS if profile == PLUS else K66)
    print(profile, sha256(next(image.glob('*.ppf')).read_bytes()).hexdigest())
    buf = 0x2001c000
    e.w32(j, buf)
    seen = []
    vt = e.fake_vtable({0x0c: (lambda *_: 1, 'is_on')})

    def trigger(cpu, step, ctx, *_):
        seen.append((step, ctx))
        return 0

    e.stub(b.sym('fw_trigger_step'), trigger)
    count = 0
    for level in range(9):
        e.w32(j+4132, level)
        for t in range(16):
            step = buf+t*b.BUF_TRACK_STRIDE+b.BUF_STEP0
            ctx = buf+t*b.BUF_TRACK_STRIDE+b.BUF_CTX
            e.w32(step, vt)
            bit = 1 << t
            for sequenced in (0, 1):
                e.write(j+1458, bytes((0, 0, 255, 255)))
                seen.clear()
                d.call('cfw_jam_trigger', step, ctx, 0, step, sequenced)
                admitted = not sequenced or not level or t % 8 < level
                assert seen == ([(step, ctx)] if admitted else []), (level, t, sequenced, seen)
                assert (e.r16s(j+1458) & 65535) == bit
                assert (e.r16s(j+1460) & 65535) == (65535 if admitted else 65535 ^ bit)
                count += 1
    d.call('settings_set', d.mod, 0)
    assert e.r32(j+4132) == 0
    assert bytes(e.mu.mem_read(d.save, SIZE)) == saved
    print('PASS', count, 'gate cases across both banks, neighbours, direct keys and project reset')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply a build root')
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
