#!/usr/bin/env python3
"""Check one seeded USB pair, the host mix and both FX inputs without a host."""
import hashlib
from itertools import product
from pathlib import Path
import struct
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def run(root, profile):
    image, = (root / (PLUS if profile == PLUS else K66)).glob('*.ppf')
    print(profile, hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    p.load()
    e, b = p.e, p.b
    saved = bytes(e.mu.mem_read(p.save, SIZE))
    channels = {PLUS: 28, RT: 22, K66: 2}[profile]
    usb, mix, fx, node, table = [e.alloc(n) for n in (4096, 512, 256, 8, 8)]
    ram = b.sym('cfw_ram')
    e.write(usb, bytes(4096))
    e.w32(usb, 0x55534231)
    e.w32(ram + 0x98, usb)
    e.w32(node, table)
    e.write(fx, bytes(256))
    if profile != K66:
        stems = b.sym('fw_usb_stems') if profile == PLUS else b.USBD_STEMS
        if profile == RT and not any(lo <= stems <= hi for lo, hi, _ in e.mu.mem_regions()):
            e.mu.mem_map(stems, 8192)  # RT fixed output buffer outside the small settings fixture
        packed = struct.pack('<' + 'h' * channels, 0, 0, 511, -511, *([0] * (channels - 4))) * 128
        e.write(stems, packed)
    for dry, stream, through, reverb, delay in product((0, 511), (False, True), (0, 100), (0, 50), (0, 50)):
        left, right = (8192, 4096) if stream else (0, 0)
        e.w32(ram + 0x94, through | reverb << 8 | delay << 16)
        e.write(usb + 4, struct.pack('<h', left) * 128 + struct.pack('<h', right) * 128)
        e.write(usb + 796, bytes(32))
        e.write(usb + 828, bytes([0, 1, 1, 0, 0]))
        e.write(mix, struct.pack('<h', dry) * 256)
        e.write(fx, struct.pack('<h', dry) * 128)
        observed = []
        for rev, send in ((True, reverb), (False, delay)):
            e.w32(table, b.sym('fw_fx_reverb_entry') if rev else 0)
            out = p.call('cfw_usb_fx_in', node, fx)
            expected = dry + ((left + right) * (send * 656 >> 9) >> 8)
            observed.append(e.r16s(out))
            assert bytes(e.mu.mem_read(out, 256)) == struct.pack('<h', expected) * 128
        assert p.call('cfw_usb_mix', mix, mix + 256, 128)
        assert not p.call('cfw_usb_mix', mix, mix + 256, 128)
        for channel, sample in enumerate((left, right)):
            expected = dry + (sample if through else 0)
            assert bytes(e.mu.mem_read(mix + channel * 256, 256)) == struct.pack('<h', expected) * 128
        if profile != K66:
            assert bytes(e.mu.mem_read(stems, len(packed))) == packed
        levels = [e.r16s(usb + 796 + 2 * k) for k in range(16 if profile == PLUS else 13)]
        pre = [dry] + [0] * 10 if profile == K66 else [0, 511] + [0] * (channels // 2 - 2)
        assert levels == pre + [left, right], levels
        if stream and through == 0:
            print(profile, 'dry', dry, 'Through 0, sends', reverb, delay, 'FX inputs', observed)
    assert bytes(e.mu.mem_read(p.save, SIZE)) == saved
    print(profile, 'PASS 32 synthetic blocks, channels', channels, 'saved project settings unchanged')


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        run(Path(sys.argv[1]), target)
