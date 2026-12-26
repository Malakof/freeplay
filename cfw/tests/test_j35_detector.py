#!/usr/bin/env python3
"""J35. Link the detector in a private Play test build and compare it with Play+.

Run from the root with the usual emulator environment:
    python3 cfw/tests/test_j35_detector.py BASELINE EXPERIMENT --build
Without --build, reuse the experiment. No production profile is changed.
"""

import argparse
from functools import partial
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch
from emu import Emu
from test_j32_cuts import PLUS, RT, K66, Slicer

PCM = 0x81800000


def link(out):
    source = Path('cfw/targets/play-1.6.0-k66/target.json')
    cfg = json.loads(source.read_text())
    target = out / source.parent.name
    if target.exists():
        raise SystemExit('Choose a fresh output directory')
    for profile in cfg['images']:
        sources = profile['fonts']['sources']
        if '../../src/beat.c' not in sources:
            sources.append('../../src/beat.c')
        profile['entry_points'].extend(('beat_scan_tick', 'beat_pick'))
    # Relative paths in the target resolve from its own directory.
    with tempfile.NamedTemporaryFile('w', dir=source.parent, suffix='.json') as f:
        json.dump(cfg, f)
        f.flush()
        subprocess.run([sys.executable, 'cfw/tools/build.py', f.name, '--out', str(target)], check=True)


def world(root, profile):
    with patch('emu_slice.Emu', partial(Emu, count_instructions=False)):
        d = Slicer(root, profile)
    d.e.mu.mem_map(PCM, 0x100000)
    return d


def manual(d, profile):
    if 'cfw_st_beat' in d.cfw:
        assert not d.e.call(d.cfw['cfw_st_beat'])
    else:
        assert 'beat_list' not in d.cfw
    before = d.image()
    d.tap(d.b.BTN_TOP)
    assert d.image() == before
    d.turn(1)
    cuts = d.cuts()
    assert cuts[0] > 2
    d.back()
    assert d.image() == before
    print('MANUAL', profile, cuts, flush=True)
    return cuts


def scan(d, rate, bars, channels):
    e = d.e
    frames = round(rate * 240 * bars / 170)
    count = 16 * bars
    x, y = PCM, PCM + 2 * frames if channels == 2 else PCM
    data = [bytearray(2 * frames) for _ in range(channels)]
    for k in range(count):
        start = round(k * frames / count)
        v = 2000 + k * 900
        for n in range(84):
            struct.pack_into('<h', data[k % channels], 2 * (start + n), v if n % 2 else -v)
    e.write(x, data[0])
    if channels == 2:
        e.write(y, data[1])
    state, cuts = e.alloc(156), e.alloc(64)
    states = []
    while e.r32(state) < frames:
        start = e.r32(state)
        done = e.call(d.cfw['beat_scan_tick'], state, x, y, frames, rate)
        assert e.r32(state) == min(frames, start + 8 * (rate // 172))
        assert bool(done) == (e.r32(state) == frames)
        states.append(bytes(e.mu.mem_read(state, 156)))
    sizes = []
    for level in range(1, 17):
        e.write(cuts, bytes(64))
        e.call(d.cfw['beat_pick'], state, level, cuts)
        sizes.append(e.r16s(cuts))
        states.append(bytes(e.mu.mem_read(cuts, 64)))
    assert sizes[-1] == count and 1 < sizes[0] < sizes[-1] and sizes == sorted(sizes)
    assert e.r16s(cuts + 2 * (count - 1)) > 30000
    return b''.join(states)


def check(base, experiment):
    devices = [world(base, PLUS)]
    for profile in (RT, K66):
        original, probe = world(base, profile), world(experiment, profile)
        assert 'beat_scan_tick' in probe.cfw
        assert 'beat_scan_tick' not in original.cfw or 'cfw_st_beat' in original.cfw
        assert manual(original, profile) == manual(probe, profile)
        devices.append(probe)
    for rate in (44100, 48000):
        for bars, channels in ((1, 2), (2, 1), (2, 2)):
            full = [scan(d, rate, bars, channels) for d in devices]
            assert full[0] == full[1] == full[2]
            print('PASS Play+ RT K66', rate, bars, channels, hashlib.sha256(full[0]).hexdigest(), flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('experiment', type=Path)
    parser.add_argument('--build', action='store_true')
    args = parser.parse_args()
    if args.build:
        link(args.experiment)
    check(args.base, args.experiment)
