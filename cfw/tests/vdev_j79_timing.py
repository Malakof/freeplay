#!/usr/bin/env python3
"""J79. Separate panel presses, back-to-back events and forced foreground ticks."""
from hashlib import sha256
from pathlib import Path
import struct
import json

import boards
from vdev_jam import device, link_symbol, main


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    rnd = d.ctrl + b.CTRL_RND
    thin = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    pages = link_symbol(ppf, 'cfw_pages_input')
    tick = link_symbol(ppf, 'cfw_thin_tick')
    clock = b.sym('fw_millis')
    top = b.BTN_TOP
    events = []

    def read(address, n):
        return bytes(v.mu.mem_read(address, n))

    def plan():
        index = v.r32(thin + 4)
        assert index in (0, 1)
        p = read(thin + 8 + index * 1040, 1040)
        assert struct.unpack_from('<II', p, 4) == (v.r32(rnd + b.RND_SEED), 0x3f800000)
        return p

    def snapshot():
        pairs = v.r32(d.sel + b.SEL_PAIRS)
        assert v.r32(pairs + 0x800) == 64 and v.r32(d.sel + b.SEL_TRACKS) & 0xffff == 1
        pv = v.r32(d.sel + b.SEL_PVIEW)
        grid = b''.join(read(pv + b.BUF_STEP0 + t*b.BUF_TRACK_STRIDE, 64*b.BUF_STEP_SIZE) for t in range(16))
        return grid, read(pairs, 128), read(d.ctrl + b.CTRL_UNDO, b.CTRL_KNOB - b.CTRL_UNDO)

    for i in range(4):
        if i:
            s.knob(1, 2, after_ms=70)
        s.pad(0, i, hold_ms=35, after_ms=80)
    s.pad(0, b.SELECT_COL, hold_ms=42, after_ms=88)
    s.touch(9, hold_ms=45, after_ms=85)
    s.tap(b.BTN_BOT, hold_ms=35, after_ms=75)
    s.knob(9, 40, after_ms=95)
    s.tap(top, hold_ms=35, after_ms=75)
    s.knob(9, 100, after_ms=117)
    a = plan()
    s.tap(b.BTN_BOT, hold_ms=35, after_ms=75)
    s.knob(9, 1, after_ms=112)
    s.tap(top, hold_ms=35, after_ms=75)
    z = plan()
    assert a != z
    base = snapshot()

    def check(label, expected):
        p = plan()
        events.append((label, 'A' if p == a else 'B' if p == z else '?', v.r32(clock)))
        print(*events[-1], flush=True)
        assert p == expected and snapshot() == base and not v.stopped

    # These three controls use the listener. Two encoder events without
    # a wait can still be separated by a foreground update in stock.
    s.tap(top, hold_ms=45, after_ms=45)
    s.turn(1, after_ms=100)
    check('tap-then-turn', z)
    v.inputs.button(top, 0)
    s.run_ms(40)
    v.inputs.button(top, 2)
    s.run_ms(30)
    s.turn(1, after_ms=95)
    v.inputs.button(top, 1)
    s.run_ms(75)
    check('hold-event', z)
    v.inputs.button(top, 0)
    s.run_ms(45)
    v.inputs.encoder(1)
    v.inputs.encoder(1)
    v.inputs.button(top, 1)
    s.run_ms(136)
    current = plan()
    assert current in (a, z)
    check('two-queued', current)

    # Deliver the same edges to the page handler, fixing exactly when
    # ticks run. No stock handler or hardware debounce in this section.
    def event(kind, key, value):
        assert not v.call_fn(pages, kind, key, value)

    def update():
        v.call_fn(tick, thin, rnd)

    saved_ms = v.r32(clock)
    stamp = saved_ms | 1
    try:
        for i, (name, delay, second, switches) in enumerate((
            ('before-timeout', 749, None, True),
            ('timeout-inclusive', 750, None, True),
            ('after-timeout', 751, None, False),
            ('two-before-tick', 40, 'same', False),
            ('two-across-tick', 40, 'next', True),
            ('touch-before-tick', 40, 'touch', False),
            ('two-at-once', 40, 'delta', False),
        )):
            at = stamp + i*1000
            v.w32(clock, at)
            event(b.IN_KEY, top, b.IN_PRESS)
            v.w32(clock, at + delay)
            update()
            event(b.IN_ENC, 0, 2 if second == 'delta' else 1)
            if second == 'next':
                update()
            if second in ('same', 'next'):
                event(b.IN_ENC, 0, 1)
            if second == 'touch':
                event(b.IN_TOUCH, 9, b.IN_PRESS)
            event(b.IN_KEY, top, b.IN_RELEASE)
            update()
            if switches:
                current = z if current == a else a
            check(name, current)
    finally:
        v.w32(clock, saved_ms)
        update()

    # With four hits, one percent chooses no sites. Save refuses the
    # edit, keeps the draw available and releases the comparison.
    s.knob(9, -99, after_ms=112)
    same = v.r32(rnd + b.RND_SEED)
    s.tap(4, hold_ms=42, after_ms=150)
    assert v.r32(rnd + b.RND_SEED) == same and snapshot()[:2] == base[:2]
    s.knob(9, 100, after_ms=110)
    v.inputs.button(top, 0)
    s.run_ms(45)
    s.turn(1, after_ms=112)
    v.inputs.button(top, 1)
    s.run_ms(85)
    assert plan() == current and snapshot()[:2] == base[:2] and not v.stopped
    print('refused-save', same)
    result = dict(profile=b.profile, image=sha256(Path(ppf).read_bytes()).hexdigest(),
                  suite=sha256(Path(__file__).read_bytes()).hexdigest(), events=events)
    (work / 'evidence.json').write_text(json.dumps(result, indent=1))
    print('PASS', b.profile, 'timing')
    return True


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
