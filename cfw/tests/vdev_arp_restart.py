#!/usr/bin/env python3
"""Round-trip old and extended ARP / Echo settings through the virtual SD card and a cold boot.

Use a separate, fresh VPLAY_DIR for each profile and image. No hardware access.
"""
import hashlib
import os
from pathlib import Path
import struct
import sys
import tempfile

from vdev_midifx import Device, boot_snapshot, BTN_TOP, BTN_BOT, BTN_CLICK
from vdev_slice import BOOT_MS
from vdev_sliceview import link_symbol
import sdcard
import stage


def run(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    snap = str(work / f'{Path(ppf).name}.{sha[:10]}.boot.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    vp = d.vp
    d.s.run_ms(300)
    print(vp.profile['name'], sha)
    edit = link_symbol(ppf, 'cfw_mfx_input')
    data = link_symbol(ppf, 'cfw_mod_save_data')
    off = 588  # struct mod_save.mfx (channel settings)
    base = vp.call_fn(data) + off
    expected = []
    for mode, rate in enumerate((0, 1, 2, 5, 6, 6, 6)):
        # Open ARP, switch it on, set Mode and Rate with the normal editor.
        ch = mode
        for kind, key, delta in ((1, BTN_TOP, 0), (1, BTN_CLICK, 0),
                                 (4, 0, 1), (1, BTN_CLICK, 0), (4, 0, mode), (1, BTN_CLICK, 0),
                                 (4, 0, 1), (1, BTN_CLICK, 0), (4, 0, rate - 2), (1, BTN_TOP, 0)):
            handled = vp.call_fn(edit, ch, kind, key, delta & 0xffffffff)
            assert handled == 1, (ch, kind, key, delta)
        word = vp.r32(base + 4 * ch)
        stored_mode = ((word >> 2) & 3) | (((word >> 29) & 1) << 2)
        assert word & 1 and (word >> 4) & 7 == rate and stored_mode == mode, (ch, hex(word))
        if mode in (4, 6):
            # Add both new presets on channels already using the high ARP mode bit.
            style = 1 if mode == 4 else 2
            for kind, key, delta in ((1, BTN_BOT, 0), (1, BTN_CLICK, 0), (4, 0, 5),
                                     (1, BTN_CLICK, 0), (4, 0, style), (1, BTN_CLICK, 0), (1, BTN_BOT, 0)):
                assert vp.call_fn(edit, ch, kind, key, delta) == 1
            fields = (25 << 24 | 2 << 20 | 3 << 13) if style == 1 else (12 << 24 | 10 << 20 | 1 << 16 | 3 << 13)
            word = (word & ~0x1fffe000) | 2 | fields
            assert vp.r32(base + 4 * ch) == word
        expected.append(word)
    packed = struct.pack('<7I', *expected)
    print('PASS editor', [hex(w) for w in expected])
    d.s.run_ms(2300)
    vp.card.f.close()
    saved = sdcard.read_file(vp.card.path, '/workspace/cfwMod')
    assert saved and saved[32 + off:32 + off + len(packed)] == packed
    print('PASS seven channels written to the workspace')
    reboot = str(work / 'restart.snap')
    _, why = stage.stage(ppf, None, reboot, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, keep_sd=True)
    assert why is None, why
    fresh = Device(ppf, reboot)
    fresh.s.run_ms(300)
    got = bytes(fresh.vp.mu.mem_read(fresh.vp.call_fn(data) + off, len(packed)))
    assert got == packed, (got.hex(), packed.hex())
    print('PASS all seven ARP words including both Echo presets restored after power cycle')
    print('3/3 passed')


if __name__ == '__main__':
    if 'VPLAY_DIR' in os.environ:
        work = Path(os.environ['VPLAY_DIR'])
        work.mkdir(parents=True, exist_ok=True)
        run(sys.argv[1], work)
    else:
        with tempfile.TemporaryDirectory() as name:
            os.environ['VPLAY_DIR'] = name
            run(sys.argv[1], Path(name))
