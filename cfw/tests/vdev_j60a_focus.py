#!/usr/bin/env python3
"""J60a, disambiguate HG/BG overlap from a neutral gesture with the next detent."""

from pathlib import Path
import json
import struct
import sys
import boards
from vdev_jam import device, link_symbol, main, midi, vary_mode
from vdev_j60a import digest


def run(ppf, work):
    bank, case = sys.argv[2:4]
    assert bank in ("sample", "midi") and case == "focus"
    t = 8 if bank == "midi" else 0
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    rnd = d.ctrl + b.CTRL_RND
    state = v.call_fn(link_symbol(ppf, "cfw_thin_state"))
    if t:
        midi(d)
        s.knob(2, -40, after_ms=100)
    for i in range(4):
        if i:
            s.knob(1, 2, after_ms=80)
        s.pad(0, i, hold_ms=35, after_ms=70)
    source = [d.param(t, i, b.SP_NOTE) for i in range(4)]
    assert len(set(source)) == 4
    s.pad(0, b.SELECT_COL, hold_ms=40, after_ms=95)
    pv = v.r32(d.sel + b.SEL_PVIEW)

    def grid():
        assert pv == v.r32(d.sel + b.SEL_PVIEW)
        return b"".join(
            bytes(v.mu.mem_read(pv + b.BUF_STEP0 + k * b.BUF_TRACK_STRIDE, 64 * b.BUF_STEP_SIZE))
            for k in range(16)
        )

    def pairs():
        base = v.r32(d.sel + b.SEL_PAIRS)
        assert v.r32(base + 0x800) == 64 and v.r32(d.sel + b.SEL_TRACKS) & 0xFFFF == 1 << t
        return bytes(v.mu.mem_read(base, 128))

    original, selection = grid(), pairs()
    assert set(zip(selection[::2], selection[1::2])) == {(t, i) for i in range(64)}
    calls, applies, events = [], [], []
    v.hook_addr(b.code("fw_rnd_reroll"), lambda cpu: calls.append(v.r32(rnd + b.RND_SEED)))
    v.hook_addr(link_symbol(ppf, "cfw_rnd_apply") & ~1, lambda cpu: applies.append(v.ms))
    v.mu.ctl_flush_tb()

    def check(label, shot=False):
        idx = v.r32(state + 4)
        assert idx in (0, 1)
        plan = bytes(v.mu.mem_read(state + 8 + idx * 1040, 1040))
        ptr, draw, amount, mode = struct.unpack_from("<IIII", plan)
        assert ptr == pv and mode == vary_mode(t)
        assert amount == v.r32(rnd + b.RND_AMOUNT) and draw == v.r32(rnd + b.RND_SEED)
        assert plan[80:144] == bytes(128 + n for n in source).ljust(64, b"\0")
        assert pairs() == selection and grid() == original and not applies and not v.stopped
        pct = round(100 * struct.unpack_from("<f", plan, 8)[0])
        events.append(
            dict(label=label, ms=v.ms, plan=digest(plan), seed=draw, percent=pct, rerolls=len(calls))
        )
        print(label, draw, pct, len(calls), flush=True)
        if shot:
            s.shot(str(work / (label + ".png")))
        return plan

    hg, bg = b.BTN_TOP, b.BTN_BOT
    s.touch(9, hold_ms=45, after_ms=85)
    s.tap(bg, hold_ms=35, after_ms=75)
    s.knob(9, 40, after_ms=110)
    s.tap(hg, hold_ms=35, after_ms=75)
    s.knob(9, 100, after_ms=117)
    active = check("initial")
    for first, last in [(hg, bg), (bg, hg)]:
        for i in (0, 1):
            label = ("type" if last == bg else "amount") + str(i)
            prior = v.r32(rnd + b.RND_SEED)
            before = len(calls)
            for key, up in [(first, 0), (last, 0), (first if i else last, 1), (last if i else first, 1)]:
                v.inputs.button(key, up)
                s.run_ms(57)
            assert check(label, shot=not i) == active and len(calls) == before
            s.knob(9, 1 if last == bg else -1, after_ms=135)
            changed = check(label + "-turn", shot=not i)
            if last == bg:
                assert (
                    calls[before:] == [prior] and events[-1]["percent"] == 100 and events[-1]["seed"] != prior
                )
                active = changed
            else:
                assert len(calls) == before and events[-1]["percent"] == 99 and events[-1]["seed"] == prior
                s.knob(9, 1, after_ms=130)
                assert check(label + "-restore") == active
    record = dict(
        profile=b.profile,
        image=digest(Path(ppf).read_bytes()),
        suite=digest(Path(__file__).read_bytes()),
        case=case,
        bank=bank,
        source=source,
        original=digest(original),
        selection=digest(selection),
        events=events,
        applies=applies,
        rerolls=calls,
    )
    (work / "evidence.json").write_text(json.dumps(record, indent=1))
    print("PASS", b.profile, bank, case)
    return True


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    main(run)
