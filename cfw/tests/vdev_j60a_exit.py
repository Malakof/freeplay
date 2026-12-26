#!/usr/bin/env python3
"""J60a, short exit probes from four consecutive notes entered on the panel.

No setters or forced seed. Drive the virtual transport for a short window.
Measure the emulated Jack driver only. A silent sample fixture is intentional.
"""

from pathlib import Path
import json
import struct
import sys
import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_jam import device, link_symbol, main, midi, vary_mode
from vdev_j60a import digest


def run(ppf, work):
    bank, case = sys.argv[2:4]
    assert bank in ("sample", "midi") and case == "exits"
    t = 8 if bank == "midi" else 0
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    rnd = d.ctrl + b.CTRL_RND
    thin = v.call_fn(link_symbol(ppf, "cfw_thin_state"))
    seq = link_symbol(ppf, "cfw_seq_playing")
    assert thin and b.NUM_TRACKS == 16 and b.NUM_STEPS == 64
    hg, bg = b.BTN_TOP, b.BTN_BOT

    def read(address, n):
        return bytes(v.mu.mem_read(address, n))

    def tap(key, duration=38, wait=80):
        s.tap(key, hold_ms=duration, after_ms=wait)

    def frame():
        chars = []
        for (word,) in struct.iter_unpack("<I", v.eve.last_dl):
            if word >> 24 == 0:
                break
            if word >> 30 == 2:
                chars.append(chr(word & 127))
        return "".join(chars)

    def notes():
        return [d.param(t, i, b.SP_NOTE) for i in range(4)]

    if t:
        midi(d)
        s.knob(2, -40, after_ms=120)
    for i in range(4):
        if i:
            s.knob(1, 2, after_ms=76)
        s.pad(0, i, hold_ms=40, after_ms=80)
    source = notes()
    assert len(set(source)) == 4 and all(d.is_on(t, i) for i in range(4))
    if t:
        assert all(d.param(t, i, k) == 0 for i in range(4) for k in (b.SP_DEVICE, b.SP_CHORD))
    s.pad(0, b.SELECT_COL, hold_ms=45, after_ms=120)
    pv = v.r32(d.sel + b.SEL_PVIEW)

    def grid():
        assert pv == v.r32(d.sel + b.SEL_PVIEW)
        return b"".join(
            read(pv + b.BUF_STEP0 + k * b.BUF_TRACK_STRIDE, 64 * b.BUF_STEP_SIZE) for k in range(16)
        )

    def pairs():
        base = v.r32(d.sel + b.SEL_PAIRS)
        count = v.r32(base + 0x800)
        assert count <= 1024
        return read(base, 2 * count)

    original, selection = grid(), pairs()
    assert len(selection) == 128 and set(zip(selection[::2], selection[1::2])) == {(t, i) for i in range(64)}
    events, applies, messages = [], [], []
    v.hook_addr(link_symbol(ppf, "cfw_rnd_apply") & ~1, lambda cpu: applies.append(v.ms))
    v.mu.ctl_flush_tb()
    evidence = dict(
        profile=b.profile,
        image=digest(Path(ppf).read_bytes()),
        suite=digest(Path(__file__).read_bytes()),
        bank=bank,
        case=case,
        source=source,
        original=digest(original),
        events=events,
        applies=applies,
        jack=messages,
    )
    s.touch(9, hold_ms=45, after_ms=90)
    tap(bg)
    s.knob(9, 40, after_ms=114)
    tap(hg)
    s.knob(9, 100, after_ms=133)
    fixed = v.r32(rnd + b.RND_SEED)

    def check(label, *, shot=False, data=None, two=False):
        index = v.r32(thin + 4)
        assert index in (0, 1)
        plan = read(thin + 8 + index * 1040, 1040)
        ptr, draw, amount, mode = struct.unpack_from("<IIII", plan)
        keys, steps = pairs(), grid()
        now = v.r32(rnd + b.RND_SEED)
        dose = v.r32(rnd + b.RND_AMOUNT)
        mask = v.r32(d.sel + b.SEL_TRACKS) & 0xFFFF
        text = frame()
        events.append(
            dict(
                label=label,
                ms=v.ms,
                seed=now,
                dose=dose,
                published=amount,
                plan=digest(plan),
                grid=digest(steps),
                selected=len(keys) // 2,
                mask=mask,
                pairs=digest(keys),
                screen=text,
            )
        )
        print(
            label, now, hex(dose), hex(amount), "pairs", len(keys) // 2, digest(steps)[:8], text, flush=True
        )
        if shot:
            s.shot(str(work / (label + ".png")))
        assert not applies and not v.stopped and now == fixed and notes() == source
        assert steps == (original if data is None else data)
        if two:
            assert len(keys) == 256 and mask == 3 << t and not dose and not amount
            assert set(zip(keys[::2], keys[1::2])) == {(k, i) for k in (t, t + 1) for i in range(64)}
        else:
            assert keys == selection and mask == 1 << t
        if label in ("initial", "playing", "after-two"):
            assert amount == 0x3F800000, (label, amount)
        if label.startswith("filter-"):
            assert not dose and not amount, (label, dose, amount)
        if amount:
            assert (ptr, draw, amount, mode) == (pv, fixed, 0x3F800000, vary_mode(t))
            assert dose == amount and plan[80:144] == bytes(128 + n for n in source).ljust(64, b"\0")
            assert set(plan[16:20]) <= set(plan[80:84]) and not any(plan[20:80])
        return plan

    first = check("initial")
    assert "Vary" in frame() and v.r32(rnd + b.RND_AMOUNT) == 0x3F800000
    for name, key in [("bg", bg), ("hg", hg)]:
        tap(key)
        assert check(name + "-single") == first
        tap(key, 710)
        assert check(name + "-hold") == first
        tap(key, 35, 40)
        tap(key, 35)
        assert check(name + "-double") == first

    hle.enable_audio(v)
    assert not v.call_fn(seq, v.profile["app"])

    def jack(cpu):
        msg = read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if msg[0] in (4, 5):
            messages.append([cpu.audio_blocks, msg[4], msg[6], int(msg[0] == 4 and msg[7] != 0)])

    s.run_ms(95)
    v.hook_addr(b.code("fw_midi_jack"), jack)
    v.mu.ctl_flush_tb()
    tap(b.BTN_PLAY, 40, 327)
    assert v.call_fn(seq, v.profile["app"])
    assert check("playing", shot=True) == first
    tap(b.BTN_PLAY, 40, 146)
    assert not v.call_fn(seq, v.profile["app"])
    check("stopped", shot=True)
    evidence["audio_lost"] = getattr(v, "audio_lost", 0)
    attacks = [pitch for _, _, pitch, on in messages if on]
    print("Jack", messages, flush=True)
    if t:
        assert len(attacks) >= 2 and attacks == [n - 128 for n in first[16 : 16 + len(attacks)]]
    else:
        assert not attacks
    s.pad(1, b.SELECT_COL, hold_ms=45, after_ms=150)
    check("two-tracks", two=True, shot=True)
    s.pad(1, b.SELECT_COL, hold_ms=45, after_ms=130)
    tap(hg)
    s.knob(9, 100, after_ms=120)
    assert check("after-two") == first
    s.touch(11, hold_ms=40, after_ms=110)
    check("filter-touch", shot=True)
    s.knob(11, 3, after_ms=167)
    filtered = grid()
    check("filter-move", shot=True, data=filtered)
    delta = [j for j, (a, z) in enumerate(zip(original, filtered)) if a != z]
    evidence["filter_changed_steps"] = sorted({j // b.BUF_STEP_SIZE for j in delta})
    assert all(j // b.BUF_STEP_SIZE // 64 == t for j in delta)
    s.run_ms(360)
    check("filter-idle", data=filtered)
    assert not applies and not v.stopped
    (work / "evidence.json").write_text(json.dumps(evidence, indent=1))
    print("PASS", b.profile, bank, case)
    return True


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    main(run)
