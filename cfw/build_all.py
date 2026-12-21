#!/usr/bin/env python3
"""Build, verify and stage every CFW target into cfw/release/ (the SD card's /FreePlay files in release/sd/).

usage: python3 cfw/build_all.py        (needs clang; ld.lld optional for the cross-check)"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools'))
os.environ['CFW_RELEASE'] = '1'  # the public images: no development features (CFW_SELFTEST); set before build reads it
import build  # noqa: E402  (its flags, and so the build ID, include CFW_RELEASE)

TARGETS = ['playplus-1.3.0', 'play-1.6.0-k66']   # play-1.6.0-k66 = the universal Play file (K66 + RT)

if __name__ == '__main__':
    rel = os.path.join(HERE, 'release')
    os.makedirs(rel, exist_ok=True)
    for t in TARGETS:
        out = build.build(os.path.join(HERE, 'targets', t, 'target.json'))
        for p in (out, out[:-4] + '.md', out[:-4] + '.patch.json'):
            shutil.copy2(p, rel)
        os.makedirs(os.path.join(rel, 'sd'), exist_ok=True)
        for n in json.load(open(out[:-4] + '.patch.json'))['sd']:   # (the modules next to the image)
            shutil.copy2(build.SD_COMMON.get(n, os.path.join(os.path.dirname(out), n)), os.path.join(rel, 'sd', n))
    print(f'release files in {rel}')
