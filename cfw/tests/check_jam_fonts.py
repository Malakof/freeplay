#!/usr/bin/env python3
"""Exercise the font guard with good and damaged streams, entirely in memory."""
import argparse
import json
from pathlib import Path
import struct
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import build  # noqa: E402
import verify  # noqa: E402


def check(target, directory):
    config = json.loads((Path(build.CFW) / 'targets' / target / 'target.json').read_text())
    stock = build.PPF(config['input'])
    image = build.PPF(str(directory / config['output']))
    for part in config['images']:
        board = part['name']
        name = 'link.map' if len(config['images']) == 1 else f'link_{board}.map'
        symbols = verify.read_map(directory / name)[0]
        build.check_fonts(stock, image, part, symbols)

        # A bigger window can round-trip in host zlib yet exceed the embedded
        # decoder's permitted distance. Only replace font 1 in the copy.
        start, end = build.stock_fonts(stock, part['fonts'])[1][0]
        raw = stock.read(start, end - start)
        compressor = zlib.compressobj(9, zlib.DEFLATED, -12, 9)
        long_refs = compressor.compress(raw) + compressor.flush()
        offset = symbols['cfw_font_zoff'] + 4
        capacity = struct.unpack('<I', image.read(offset, 4))[0]
        if len(long_refs) > capacity or zlib.decompress(long_refs, -12) != raw:
            raise RuntimeError('invalid long-distance test fixture')
        size = symbols['cfw_inter_zlen']
        inter = struct.unpack('<I', image.read(size, 4))[0]
        for label, changes in [
            ('stock font 1', {symbols['cfw_font_z']: long_refs, offset: struct.pack('<I', len(long_refs))}),
            ('Inter', {size: struct.pack('<I', inter - 2)}),
        ]:
            try:
                build.check_fonts(stock, image.patched(changes), part, symbols)
            except SystemExit as exc:
                if f'failed to reproduce {label}' not in str(exc):
                    raise
            else:
                raise RuntimeError(f'{board} accepted damaged {label}')
        print('PASS', target, board, 'original streams, overlong distance and truncated Inter')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plus', type=Path)
    parser.add_argument('play', type=Path)
    args = parser.parse_args()
    check('playplus-1.3.0', args.plus)
    check('play-1.6.0-k66', args.play)
