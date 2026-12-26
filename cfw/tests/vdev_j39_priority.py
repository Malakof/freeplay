#!/usr/bin/env python3
"""J39. Perform selection and real scene controls, with deterministic sequencer injections.

Scene records calls to the Jack handler without transmitting data. Manual audio ticks
keep the 32-event boundary reproducible. The saved images use the actual display.
"""
import hashlib
from pathlib import Path
import struct
from vdev_scene_echo import Scene, main


def run(ppf, work):
    print(Path(ppf).name, hashlib.sha256(Path(ppf).read_bytes()).hexdigest(), flush=True)
    x = Scene(ppf, work)
    s, v = x.s, x.vp
    x.capture_only = True
    v.w32(x.mx + 8, 12288)  # 96 blocks per beat
    saved = bytes(v.mu.mem_read(x.save, 2376))

    def shot(name, message):
        clock = v.r32(x.mx + 4)
        s.run_ms(170)
        # Foreground work republishes the project tempo. Restore the
        # controlled beat before issuing any more manual audio blocks.
        x.check(name + ' clock stopped', v.r32(x.mx + 4) == clock)
        v.w32(x.mx + 8, 12288)
        s.shot(str(work / (name + '.png')))
        chars = []
        for word, in struct.iter_unpack('<I', v.eve.last_dl):
            if word >> 24 == 0:
                break
            if word >> 30 == 2:
                chars.append(chr(word & 127))
        text = ''.join(chars)
        x.check(name, message in text, text)

    def start():
        x.msg(6, 123)
        x.tick()
        x.sent.clear()

    def fill(row, pitch):
        x.msg(4, pitch, 91, row)
        x.tick(2)
        x.msg(5, pitch)
        for i in range(32):
            x.msg(4, 72 + i, 80, 1 - row)
            x.tick()
            x.msg(5, 72 + i)
        x.sent.clear()

    def check_note(pitch, title):
        # Each isolated note is held for two manually clocked audio blocks.
        pair = [(kind, n, ch, t) for kind, n, _, ch, t in x.sent if kind in (4, 5)]
        print(title, pair, flush=True)
        x.check(title, [m[:3] for m in pair] == [(4, pitch, 0), (5, pitch, 0)]
                and (pair[1][3] - pair[0][3]) % (1 << 32) == 256, x.sent)

    start()
    fill(0, 36)
    x.pad(32)
    shot('protected', 'Loop 1/4')
    x.tick(95)
    x.pad(32, 1)
    check_note(36, 'protected bass with 32 competing attacks')
    x.msg(4, 57, 91, 0)
    x.tick(2)
    x.msg(5, 57)
    x.sent.clear()
    x.pad(32)
    shot('loop-short', 'Loop short')
    x.tick(95)
    x.pad(32, 1)
    check_note(57, 'short fresh capture after release')
    start()
    for i in range(33):
        x.msg(4, 45 + i, 80, 0)
        x.tick()
        x.msg(5, 45 + i)
    x.sent.clear()
    x.pad(32)
    shot('loss', 'Loop short')
    x.pad(40)
    shot('resize', 'Reverse 1/4')
    x.pad(32, 1)
    x.tick(95)
    x.pad(40, 1)
    x.check('retained 32 attacks after reverse', x.notes(4) == list(range(77, 45, -1)) and x.balanced(), x.sent)
    start()
    x.pad(32)
    shot('loop-empty', 'Loop empty')
    x.tick(95)
    x.pad(32, 1)
    x.check('Stop leaves no old fragment', not x.notes(4) and not x.notes(5), x.sent)
    s.pad(0, 19, hold_ms=50, after_ms=120)
    s.pad(1, 19, hold_ms=50, after_ms=120)
    x.check('select just MIDI 2', v.r32(x.d.sel + 12) == 512)
    v.w32(x.mx + 8, 12288)
    start()
    fill(1, 38)
    x.pad(40)
    x.tick(95)
    x.pad(40, 1)
    check_note(38, 'priority follows selection and reverse')
    x.check('project bytes unchanged', bytes(v.mu.mem_read(x.save, 2376)) == saved)
    return x.result()


if __name__ == '__main__':
    main(run)
