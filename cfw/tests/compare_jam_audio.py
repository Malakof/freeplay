#!/usr/bin/env python3
"""Compare two local pairs of Play+ and universal Play builds. No SD or boot required."""
import argparse
from itertools import product
from pathlib import Path
import random
import struct
import sys

from unicorn import arm_const as arm

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'vdev'))
import boards  # noqa: E402
import hle  # noqa: E402
from vplay import VPlay  # noqa: E402

SCRATCH = 0x0ffe1000  # private virtual page beyond vplay.ISR_RET
FRAMES = 128
GUARD = b'?' * 16


def probe(root, profile, channels):
    """Call the actual linked Thumb functions on identical inputs in both images."""
    plus, k66 = channels == 28, channels == 2
    image = root / ('PlayPlus_FreePlay.ppf' if plus else 'PolyendPlay_FreePlay.ppf')
    symbols = root / ('link.map' if plus else 'link_k66.map' if k66 else 'link_rt1062.map')
    syms = {row[1]: int(row[0], 16) for line in symbols.read_text().splitlines()
            if len(row := line.split()) == 2 and row[0].startswith('0x')}
    v = VPlay(str(image), base=profile['base'])
    v.mu.reg_write(arm.UC_ARM_REG_SP, 0x2002f000 if k66 else 0x2005f000)
    board = boards.Board(profile['name'])
    read, write = v.mu.mem_read, v.mu.mem_write
    v.mu.mem_map(SCRATCH, 0x10000)
    mod, usb, block, ring = [SCRATCH + off for off in (0, 0x5000, 0x7000, 0x8000)]
    v.w32(mod, 0x4d4f4432 if 'cfw_lfo_trigger' in syms else 0x4d4f4431)
    for track, target, mask in product(range(8), range(14), range(16)):
        for lfo, amount in enumerate((-128, 127, -1, 1)):
            addr = mod + 4 + 52 + (lfo * 8 + track) * 14 + target
            write(addr, struct.pack('b', amount if mask & (1 << lfo) else 0))
        got = v.call_fn(syms['any_amt'], mod, track, target)
        assert not v.stopped and got == bool(mask), (image, track, target, mask, got, v.stopped)

    rng = random.Random(784552)

    def noise(length):
        samples = [-32768, 32767, 0, 1, -1] + [rng.randint(-32768, 32767) for _ in range(length - 5)]
        rng.shuffle(samples)
        return struct.pack(f'<{length}h', *samples)

    v.w32(usb, 0x55534231)
    v.w32(profile['cfw_ram'] + 0x98, usb)
    if not k66:
        stems = board.sym('fw_usb_stems') if plus else board.USBD_STEMS
    for rec, option, thru, level in product(range(4), range(4), (0, 50, 100), (0, 63, 64, None)):
        v.w32(profile['cfw_ram'] + 0x94, thru | (option << 24))
        host = noise(256) if level is None else struct.pack('<h', level) * 256
        dry = noise(256)
        if not k66:
            write(stems, noise(channels * FRAMES))
        gain = thru * 656 >> 8
        expected = [max(-32768, min(32767, a + ((b * gain) >> 8)))
                    for a, b in zip(struct.unpack('<256h', dry), struct.unpack('<256h', host))]
        for free, meters in product((0, 127, 128, 256), (0, 1)):
            write(block, dry)
            write(usb + 4, host)
            write(ring - 16, GUARD + b'?' * 1024 + GUARD)
            write(usb + 772, struct.pack('<6I', ring, 256, 498, 498 - 256 + free, 2, 344))
            write(usb + 796, bytes(32))
            write(usb + 828, bytes([rec, 1, meters]))
            result = v.call_fn(syms['cfw_usb_mix'], block, block + 256, FRAMES)
            case = rec, option, thru, level, free, meters
            assert result == 1 and not v.stopped, (image, case, v.stopped)
            assert read(ring - 16, 16) == read(ring + 1024, 16) == GUARD, case
            assert read(usb + 4, 512) == host, case
            assert read(block, 512) == struct.pack('<256h', *expected), case
            yield case, read(block, 512), read(usb, 832), read(ring, 1024)


def main():
    if not __debug__:
        raise SystemExit('Run without -O so comparison checks remain enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('before_plus', 'before_play', 'after_plus', 'after_play'):
        parser.add_argument(name, type=Path, help='build directory including symbol maps')
    args = parser.parse_args()
    for profile, channels in [(hle.PLAYPLUS_130, 28), (hle.PLAY_160_RT, 22), (hle.PLAY_160_K66, 2)]:
        before = args.before_plus if channels == 28 else args.before_play
        after = args.after_plus if channels == 28 else args.after_play
        count = 0
        for a, b in zip(probe(before, profile, channels), probe(after, profile, channels), strict=True):
            assert a == b, (profile['name'], 'USB mismatch', a[0])
            count += 1
        assert count == 1536
        print('PASS', profile['name'], '1792 LFO combinations and', count, 'USB blocks')


if __name__ == '__main__':
    main()
