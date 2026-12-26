#!/usr/bin/env python3
"""Edit both slots on the panel, then trace withdrawal with a held side pad."""
from hashlib import sha256
from pathlib import Path
import json
import sys
import boards
import hle
from vdev_jam import device, link_symbol, main, midi, BTN_PLAY


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    mgr = d.ctrl-b.APP_CTRL+b.APP_PATMGR+b.PM_VARIATIONS
    midi(d)
    pv = v.r32(jam)
    tr = v.call_fn(d.vfn(pv, 0), pv, 8)
    mode = v.r32(d.ctrl+b.CTRL_STEP_MODE)
    cases = []
    assert v.call_fn(d.vfn(tr, b.TRACK_VT_LEN), tr) == 16

    def index():
        return v.call_fn(d.vfn(tr, 0x64), tr)

    def state():
        return [v.r32(mode+f) for f in (b.MODE_MUTE, b.MODE_MUTE+4, b.MODE_VARIATION_ROWS)] + [
            v.r32(d.sel+b.SEL_TRACKS)]

    def pending():
        return (v.r32(mgr+0xa8) >> 8) & 1

    def snapshot(label, slot, expected):
        assert index() == slot
        steps = [i for i in range(64) if d.is_on(8, i)]
        assert steps == expected, (label, steps)
        digest = sha256(v.mu.mem_read(d.step(8, 0), 64*b.BUF_STEP_SIZE)).hexdigest()
        print(label, slot+1, steps, digest, flush=True)
        return digest

    def tap(col, row=0):
        s.pad(row, col, hold_ms=35, after_ms=53)

    tap(0)
    original = snapshot('V1 written', 0, [0])
    tap(18)
    tap(1)
    tap(18)
    tap(3)
    v2 = snapshot('V2 written', 1, [3])
    tap(18)
    tap(0)
    tap(18)
    assert snapshot('Read V1', 0, [0]) == original
    tap(1)
    v1 = snapshot('V1 edited', 0, [0, 1])
    tap(18)
    hle.enable_audio(v)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=55)
    for col in (16, 17, 18, 19):
        tap(1)
        assert pending() and index() == 0
        baseline = state()
        v.inputs.pad(1, col, 0)
        s.run_ms(35)
        held = state()
        v.inputs.pad(0, 0, 0)
        s.run_ms(35)
        armed = v.r32(jam+4024)
        assert armed == 1 << (4+col-16) and v.r32(jam+4028) & 0x8000
        v.inputs.pad(0, 0, 1)
        s.run_ms(35)
        remains = pending()
        v.inputs.pad(1, col, 1)
        s.run_ms(35)
        after = state()
        if after != baseline:
            tap(col, 1)
        item = [col, baseline, held, armed, remains, after, state()]
        print('Side', item, flush=True)
        cases.append(item)
        # On the control image each adjacent side pad toggled only
        # its own function for MIDI 2. Require the exact same effect.
        want = baseline.copy()
        want[col-16] ^= 1 << 9
        assert held == after == want and state() == baseline
        assert index() == 0 and remains and pending()
        assert not v.r32(jam+4024) and not (v.r32(jam+4028) & 0x8000)
        tap(0)
        assert index() == 0 and not pending()
    tap(1)
    assert pending()
    tap(0)
    assert not pending() and index() == 0
    s.tap(BTN_PLAY, hold_ms=35, after_ms=85)
    assert snapshot('V1 after withdrawal and Stop', 0, [0, 1]) == v1
    tap(1)
    assert snapshot('V2 requested again', 1, [3]) == v2
    tap(18)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=55)
    tap(4)
    changed = snapshot('V2 edited during playback', 1, [3, 4])
    tap(18)
    tap(0)
    assert pending()
    s.tap(BTN_PLAY, hold_ms=35, after_ms=85)
    assert snapshot('V1 intact', 0, [0, 1]) == v1
    s.tap(BTN_PLAY, hold_ms=35, after_ms=55)
    tap(1)
    assert pending()
    tap(0)
    assert not pending() and index() == 0
    tap(1)
    assert pending()
    s.run_ms(1820)
    assert snapshot('Edited V2 after requeue', 1, [3, 4]) == changed
    tap(0)
    assert pending()
    tap(1)
    assert index() == 1 and not pending()
    s.tap(BTN_PLAY, hold_ms=35, after_ms=85)
    assert snapshot('Edited V2 after withdrawal', 1, [3, 4]) == changed
    tap(0)
    assert snapshot('Edited V1 after requeue', 0, [0, 1]) == v1
    tap(1)
    assert snapshot('Edited V2 restored', 1, [3, 4]) == changed
    tap(18)
    report = dict(profile=b.profile, image=sha256(Path(ppf).read_bytes()).hexdigest(),
                  suite=sha256(Path(__file__).read_bytes()).hexdigest(), cases=cases,
                  rows=[original, v1, v2, changed])
    (work/'evidence.json').write_text(json.dumps(report, indent=1))
    print('PASS edits, withdrawal, requeue, Stop, all four side controls. Requests preserved', [r[4] for r in cases])
    return not v.stopped


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Run without -O and supply a patched PPF')
    main(run)
