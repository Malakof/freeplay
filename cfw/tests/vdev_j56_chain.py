#!/usr/bin/env python3
"""J56. One-row Chain through real menu and variation pads, with Jack events.

Use a separate fresh virtual boot for each profile. The two fixtures use
stock methods directly. Every variation choice and control uses the panel.
"""

from vdev_midifx import BTN_BACK, BTN_CLICK
from vdev_options import row_index, _submenu, SUB_CURSOR
from hashlib import sha256

import boards
from vdev_jam import device, link_symbol, main, midi
from vdev_line_periods import Trace, SAVE_SIZE, BTN_PLAY


def run(ppf, work, weighted=False):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert jam and save
    saved = bytes(v.mu.mem_read(save, SAVE_SIZE))
    for _ in range(3):
        s.turn(100, after_ms=70)
    midi(d)
    pv = v.r32(jam)
    tracks = [v.call_fn(d.vfn(pv, 0), pv, 8+t) for t in (0, 1)]
    mode = v.r32(d.ctrl+b.CTRL_STEP_MODE)
    lengths = (5, 6) if weighted else (15, 16)

    def index(t):
        return v.call_fn(d.vfn(tracks[t], 0x64), tracks[t])

    def setrow(t, pitch):
        n = lengths[1 if weighted and pitch == 67 else t]
        track = tracks[t]
        v.call_fn(d.vfn(track, 0x28), track, n)
        assert v.call_fn(d.vfn(track, b.TRACK_VT_LEN), track) == n
        for i in range(int(weighted), n):
            st = d.step(8+t, i)
            v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
            for k, x in ((9, t), (10, 0), (6, pitch), (0, 80+i), (1, 8)):
                v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, k, x)

    def row(t):
        return sha256(v.mu.mem_read(d.step(8+t, 0), 64*b.BUF_STEP_SIZE)).hexdigest()

    def pad(t, col):
        s.pad(t, col, hold_ms=35, after_ms=80)


    def goto(label):
        wanted = row_index(d, label)
        diff = wanted - v.r32(_submenu(d) + SUB_CURSOR)
        if diff:
            s.turn(diff, after_ms=75)
        assert v.r32(_submenu(d) + SUB_CURSOR) == wanted

    def tap(key):
        s.tap(key, hold_ms=35, after_ms=75)

    # Fill both slots through the unmodified track API before arming.
    setrow(0, 60)
    first = row(0)
    pad(0, 18)
    pad(0, 1)
    setrow(0, 67)
    second = row(0)
    pad(0, 0)
    assert row(0) == first
    tap(BTN_CLICK)
    goto('Jam')
    tap(BTN_CLICK)
    goto('Chain')
    tap(BTN_CLICK)
    s.turn(4 if weighted else 1, after_ms=100)
    tap(BTN_CLICK)
    print('menu', d.texts()[-10:])
    s.shot(str(work / 'chain-menu.png'))
    tap(BTN_BACK)
    tap(BTN_BACK)
    assert not d.menu_is_open()
    if not v.r32(mode + b.MODE_VARIATION_ROWS) & 256:
        pad(0, 18)
    pad(0, 1)
    assert index(0) == 1 and row(0) == second
    pad(0, 0)
    assert index(0) == 0 and row(0) == first
    print('armed', d.texts()[-6:])
    s.shot(str(work / 'chain-ready.png'))

    mgr = d.ctrl - b.APP_CTRL + b.APP_PATMGR + b.PM_VARIATIONS
    trace = Trace(d, ppf, jam)

    def check(title, slot, queued):
        action = v.mu.mem_read(d.step(8, 0)-16, 1)[0]
        now = index(0)
        pending = v.r32(mgr + 0xa8) & 256
        print(title, now, action, pending, list(v.mu.mem_read(jam+4120,16)), d.texts()[-3:])
        assert slot == now and row(0) == (first, second)[slot]
        assert action == (3 if queued else 0) and bool(pending) == queued

    tap(BTN_PLAY)
    if weighted:
        # The first draw keeps V1 and the second chooses V2. Each
        # variation has an empty first step. V2 has one extra step.
        for turn in range(1, 9):
            check(f'Turn {turn}', 0, turn == 8)
            s.run_ms(187 if turn & 1 else 188)
        check('V2 after the second draw', 1, False)
        s.run_ms(210)
        check('V2 continues', 1, False)
        tap(BTN_PLAY)
        pitches = [p for _, c, p, vel in trace.events if c == 0 and vel]
        assert pitches[:32] == [60]*32 and set(pitches[32:]) == {67}, pitches
        trace.finish(work, 'weighted')
        assert bytes(v.mu.mem_read(save, SAVE_SIZE)) == saved
        print('PASS 1:3, two draws, 5 and 6 steps, rests on step one, Jack, settings')
        return not v.stopped
    check('V2 queued on first turn', 0, True)
    s.run_ms(555)
    check('V1 queued on second turn', 1, True)
    s.run_ms(563)
    check('V2 queued on third turn', 0, True)
    pad(0, 0)
    check('tap withdraws', 0, False)
    s.run_ms(550)
    check('chain yields to the player', 0, False)
    tap(BTN_PLAY)
    pitches = [p for _, c, p, vel in trace.events if c == 0 and vel]
    trace.finish(work, 'chain')
    assert pitches[:45] == [60]*15 + [67]*15 + [60]*15 and set(pitches[45:]) == {60}, pitches
    assert bytes(v.mu.mem_read(save, SAVE_SIZE)) == saved
    print('PASS 15 steps, alternate both ways, manual priority, Jack, settings')
    return not v.stopped


if __name__ == '__main__':
    import sys
    main(lambda image, work: run(image, work, '--weighted' in sys.argv))
