#!/usr/bin/env python3
"""Compare the website's 16-step source maps to the linked ARM Fill handlers.

Run with Node 22.7+ and the normal firmware test environment:
python3 cfw/tests/test_site_pulses.py BUILD_ROOT
"""
import json
from pathlib import Path
import subprocess
import sys

from test_j61_publication import Fixture, PLUS, RT, K66

SITE = Path(__file__).resolve().parents[2] / 'site/js/pulses.js'


def browser_maps(source):
    script = """
import { pulseMap } from './pulses.js';
const source = new Set(JSON.parse(process.argv[1]));
const rows = [];
for (let n = 1; n <= 16; n++) {
  for (let seed = 0; seed <= 128; seed++) rows.push(pulseMap(source, n, seed));
  for (let xy = 0; xy < 9; xy++) rows.push(pulseMap(source, n, 2, xy));
}
console.log(JSON.stringify(rows));
"""
    result = subprocess.check_output(
        ['node', '--input-type=module', '-e', script, json.dumps(source)], cwd=SITE.parent)
    return list(map(bytes, json.loads(result)))


def check(root, profile, source, expected):
    f = Fixture(root, profile)
    for i in range(16):
        f.e.w32(f.step(0, i) + 4, int(i + 1 in source))
    rows = f.rows()
    count = 0
    for density in range(1, 17):
        for mode, settings in [('Fill Mutate', 129), ('Fill XY', 9)]:
            f.select(f.modes.index(mode))
            f.prepare(16, False, density, 0)
            if mode == 'Fill XY':
                f.knob(11, -64)
            for setting in range(settings):
                if setting:
                    f.knob(11, 1)
                actual = f.read(f.p + 16, 16)
                assert actual == expected[count], (profile, source, density, mode, setting, actual, expected[count])
                count += 1
            f.knob(14, -1)
    assert count == len(expected) and rows == f.rows()
    print('PASS', profile, source, count, 'source maps')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Supply one build root and keep assertions enabled')
    for sample_row in [[1], [3, 5, 9, 14]]:
        maps = browser_maps(sample_row)
        for board in (PLUS, RT, K66):
            check(Path(sys.argv[1]), board, sample_row, maps)
