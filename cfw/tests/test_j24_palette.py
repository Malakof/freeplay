#!/usr/bin/env python3
"""Compare ARM LED decisions to J19. Simulated colours do not qualify hardware."""
import sys
from pathlib import Path
from test_j23_lfo import Probe, PLUS, RT, K66


def read_roles(probe, palette=None):
    e, b = probe.e, probe.b
    probe.load()
    j = probe.call('cfw_jam_state')
    assert j
    # Offsets checked against clang's ARM record layout in jam.h.
    if palette is not None:
        assert e.r32(j + 4072) == 0
        e.w32(j + 4072, palette)
    roles = {}

    def colour(fn, *args):
        p = probe.call('cfw_' + fn + '_led', *args)
        return tuple(e.mu.mem_read(p, 3)) if p else None

    e.w32(j + 1472, 1)
    e.w32(j + 1480, 1)
    e.w32(j + 1484, 1)
    roles['up'], roles['down'], roles['pitch'] = (colour('line', 0, i) for i in range(3))
    assert colour('line', 1, 0) is None
    e.w32(j + 1476, 1)
    assert colour('line', 0, 0) is None
    e.write(j + 1492, bytes([1, 8, 5, 2, 0, 0, 0, 1]))
    # J19 has a byte per pin. The candidate packs steps 2 and 3 into bits.
    if palette is None:
        e.write(j + 1500, bytes([0, 0, 1, 1, 0]))
        mapping = 1564
    else:
        e.write(j + 1500, bytes([0b1100]))
        mapping = 1508
    e.write(j + mapping, bytes([0, 2, 3, 0, 0]))
    for i, name in enumerate(('cursor', 'hit', 'pin', 'rest', 'gap')):
        roles[name] = colour('pulse', 8, i)
    assert colour('pulse', 9, 0) is None and colour('pulse', 8, 5) is None
    ctrl, grid, perform = probe.app + b.APP_CTRL, 0x2001c000, 0x2001d000
    e.w32(ctrl + b.CTRL_MODE, perform)
    e.w32(ctrl + b.CTRL_MODE + 0x24, perform)
    e.w32(ctrl + b.CTRL_STEP_MODE, grid)
    for bank, name in enumerate(('sample', 'midi')):
        e.write(j + 68, bytes([1, 0, bank]))
        e.w32(grid + b.MODE_MUTE, 0)
        roles[name] = colour('jam', ctrl, 0)
        assert colour('jam', ctrl, 1) is None
        e.w32(grid + b.MODE_MUTE, 1 << (8 * bank))
        roles[name + '_dim'] = colour('jam', ctrl, 0)
    if palette is None:
        roles.update(moved=(0, 203, 173), lock=(0, 41, 35))
    else:
        roles.update(moved=colour('preview', 0), lock=colour('preview', 1))
    assert all(roles.values()), roles
    return roles


def main():
    if not __debug__:
        raise SystemExit('Run without -O')
    before, after = map(Path, sys.argv[1:])
    for profile in (PLUS, RT, K66):
        old = read_roles(Probe(before, profile))
        for mode in (0, 1, 2, 0xffffffff):
            rgb = read_roles(Probe(after, profile), mode)
            if mode not in (1, 2):
                assert rgb == old, (rgb, old)
                continue
            assert rgb['cursor'] == (255, 255, 255) and rgb['gap'] == (0, 0, 0)
            for hi, lo in [('pin','rest'), ('up','down'), ('sample','sample_dim'),
                           ('midi','midi_dim'), ('moved','lock')]:
                assert max(rgb[hi]) >= 5 * max(rgb[lo]) > 0, (hi, lo, rgb)
            # Distinct primary components on the alternative axis. This checks
            # the LED commands, not physical luminance or perceived contrast.
            for a, b in [('pin','hit'), ('sample','midi'), ('up','pitch')]:
                if mode == 1:
                    assert abs(rgb[a][2] - rgb[b][2]) >= 200
                else:
                    assert abs(rgb[a][0] - rgb[b][0]) >= 200
        print('PASS', profile, 'default matches J19, two alternatives, invalid index, mute, locks and preview')


if __name__ == '__main__':
    main()
