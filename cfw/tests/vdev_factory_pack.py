#!/usr/bin/env python3
"""Play+ pack check using an existing clean boot snapshot and a private copy of its virtual SD.

With cfw/tests, cfw/vdev and cfw/tools on PYTHONPATH, run
python3 cfw/tests/vdev_factory_pack.py firmware.ppf <clean.boot.snap> "Sample Packs/<pack>"
The input folder and boot SD are read-only. No factory samples ship with this test.
"""
import argparse
from collections import Counter
import hashlib
import io
import os
from pathlib import Path
import shutil
import tempfile
import wave

import boards
import flows
import pyfat
from vdev_slice import Device


def shape(source):
    with wave.open(source, 'rb') as w:
        return w.getnframes(), w.getnchannels()


def workspace(fs, path, cluster):
    for name, _, attr, child, _ in fs._entries(cluster):
        if name in ('.', '..'):
            continue
        p = path + '/' + name
        if attr & pyfat.ATTR_DIR:
            if p.lower().startswith('/workspace'):
                yield from workspace(fs, p, child)
        elif p.lower().startswith('/workspace/samples/') and name.lower().endswith('.wav'):
            yield shape(io.BytesIO(fs.read_file(p)))


def pool(v):
    b = boards.of(v)
    ptr = v.r32(v.r32(v.profile['app'] + b.APP_PATMGR) + 0x418)
    for i in range(b.POOL_SLOTS):
        entry = v.r32(ptr + 4) + i * b.POOL_ENTRY_SIZE
        start, end = v.r32(entry), v.r32(entry + 4)
        if start != end:
            yield v.r32(entry + 12), (end - start) // 4


def run(image, snap, pack, work):
    sha = hashlib.sha256(image.read_bytes()).hexdigest()
    if sha[:10] not in snap.name:
        raise ValueError('Snapshot and firmware do not match')
    os.environ['VPLAY_DIR'] = str(work)
    card = work / 'sd.img'
    shutil.copyfile(snap.parent / 'sd.img', card)
    fs = pyfat.Fat32(str(card))
    expected = Counter()
    try:
        packs = fs._lookup('/Sample Packs')
        if packs is not None and any(row[0] not in ('.', '..') for row in fs._entries(packs)):
            raise ValueError('Use a clean virtual SD without other packs')
        for f in sorted(pack.rglob('*')):
            if f.suffix.lower() != '.wav' or f.name.startswith('.') or not f.is_file():
                continue
            expected[shape(str(f))] += 1
            fs.write_file('/Sample Packs/' + f.relative_to(pack.parent).as_posix(), f.read_bytes())
    finally:
        fs.close()
    if not expected:
        raise ValueError('No WAV files')
    d = Device(str(image), str(snap))
    s, v = d.s, d.vp
    s.run_ms(260)
    flows.open_menu(s)
    s.turn(-64, after_ms=140)
    s.turn(1, after_ms=150)
    s.tap(6, after_ms=250)
    s.turn(1, after_ms=200)
    s.tap(6, after_ms=1000)
    print(sha, pack.name, d.texts()[-10:])
    v.card_log = []
    s.tap(9, after_ms=300)
    n, quiet = len(v.card_log), 0
    for _ in range(600):
        s.run_ms(500)
        quiet, n = (quiet + 1 if len(v.card_log) == n else 0), len(v.card_log)
        if quiet >= 4 or v.stopped:
            break
    if v.stopped or quiet < 4:
        raise RuntimeError('Stopped or timed out loading the pack')
    actual = Counter(pool(v))
    fs = pyfat.Fat32(str(card))
    try:
        copies = Counter(workspace(fs, '', fs.root))
    finally:
        fs.close()
    print('WAV, pool, workspace', sum(expected.values()), sum(actual.values()), sum(copies.values()))
    print('Missing (frames, channels)', expected - actual)
    return expected == actual == copies


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('image', 'snap', 'pack'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='factory-playplus-') as tmp:
        ok = run(args.image, args.snap, args.pack, Path(tmp))
    raise SystemExit(0 if ok else 1)
