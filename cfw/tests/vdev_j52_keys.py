"""Direct keyboard and Live Rec against actual virtual transport.

--unison plays a shifted 39 under a held key at 40. Compare with
--unison --baseline on a build without degrees, using an explicit 40.
"""

import sys
import hle
import boards
from vdev_jam import main, link_symbol, device, midi
from vdev_midifx import BTN_BACK, BTN_PLAY
from vdev_cycles_grid import CYCLES, STYLES, TURNS, VIEW
from trace_fill_order import hook_triggers
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
from collections import Counter

# Physical trigger context, sampled at the entrance to the Cycle pitch path.
SOURCE, GRID_PITCH = 71, 1457


def run(ppf, work):
    d = device(ppf, work)
    v, s = d.vp, d.s
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, "cfw_jam_state"))
    buf = v.r32(jam)
    midi(d)
    s.knob(2, -40, after_ms=120)
    clash = "--unison" in sys.argv
    baseline = "--baseline" in sys.argv
    assert not baseline or clash
    v.w32(jam + CYCLES, 9)
    for i in range(4):
        v.w32(jam + STYLES + 4 * i, 0 if baseline else 9)  # Up 1 for every pass

    def styles():
        return [v.r32(jam + STYLES + 4 * i) for i in range(4)]

    for i in range(8, 16):
        tr = v.call_fn(d.vfn(buf, 0), buf, i)
        v.call_fn(d.vfn(tr, 0x28), tr, 2)
    if clash:
        st = d.step(8, 0)
        v.call_fn(d.vfn(st, 8), st, 1)
        for k, x in [(0, 80), (1, 60), (6, 40 if baseline else 39), (9, 0), (10, 0)]:
            v.call_fn(d.vfn(st, 16), st, k, x)
    s.pad(0, 19, hold_ms=45, after_ms=75)
    for _ in range(2):
        s.tap(VIEW, hold_ms=35, after_ms=80)
    keys = []
    events = []

    def hear(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5):
            events.append((getattr(cpu, "audio_blocks", 0), int(pkt[6]), int(pkt[7]) if pkt[0] == 4 else 0))

    def keyboard(cpu):
        keys.append(
            (getattr(cpu, "audio_blocks", 0), cpu.mu.reg_read(UC_ARM_REG_R1), cpu.mu.reg_read(UC_ARM_REG_R3))
        )

    v.hook_addr(b.code("fw_kb_note"), keyboard)
    v.hook_addr(b.code("fw_midi_jack"), hear)

    def trigger(cpu, site, _caller):
        if site == "step":
            print("direct at", getattr(cpu, "audio_blocks", 0), "turns", list(cpu.mu.mem_read(jam + TURNS, 8)))

    hook_triggers(v, ppf, trigger, require_split=True)
    reads = []

    def pitch(cpu):
        if cpu.mu.reg_read(UC_ARM_REG_R1) == b.SP_NOTE:
            def byte(offset):
                return cpu.mu.mem_read(jam + offset, 1)[0]
            reads.append((cpu.audio_blocks, byte(SOURCE), byte(GRID_PITCH),
                          byte(TURNS), cpu.mu.reg_read(UC_ARM_REG_R2)))

    if not baseline:
        v.hook_addr(link_symbol(ppf, "cfw_line_param") & ~1, pitch)
    hle.enable_audio(v)

    def stored():
        return [(t, i, d.param(t, i, 6)) for t in range(8, 16) for i in (0, 1) if d.is_on(t, i)]

    mode = v.r32(d.ctrl + b.CTRL_STEP_MODE)

    def rec():
        return v.mu.mem_read(mode + b.MODE_LIVE_REC, 1)[0]

    if clash:
        v.inputs.pad(7, 4, 0)
        s.run_ms(95)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=175)
        v.inputs.pad(7, 4, 1)
        s.run_ms(170)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=180)
        print("held key, grid at unison", keys, events, stored())
        assert not v.stopped and stored() == [(8, 0, 40 if baseline else 39)]
        assert len(keys) == 2
        if not baseline:
            print("pitch entries", reads)
            assert [(at, value + grid) for at, src, grid, turn, value in reads] == [
                (at, n) for at, n, x in events if x
            ], (reads, events)
            assert [r[2] for r in reads] == [0, 1, 1]
        assert [(n, x) for t, n, x in events] == [(40, 100), (40, 0)] + [(40, 80), (40, 0)] * 2, events
        assert events[1][0] == events[2][0] < keys[-1][0]
        assert all(41 <= events[i+1][0] - events[i][0] <= 44 for i in (2, 4))
        return True
    for phase in ("idle", "play", "record", "stop"):
        if phase in ("play", "stop"):
            s.tap(BTN_PLAY, hold_ms=35, after_ms=90)
        if phase == "record":
            s.tap(BTN_BACK, hold_ms=35, after_ms=100)
            if not rec():
                s.tap(BTN_BACK, hold_ms=35, after_ms=180)

        assert bool(rec()) == (phase == "record"), (phase, rec())
        start = len(events)
        s.pad(7, 4, hold_ms=385 if phase == "record" else 42, after_ms=90)
        if phase == "record":
            s.tap(BTN_BACK, hold_ms=35, after_ms=420)
        print("styles", styles(), "pitch entries", reads)
        assert styles() == [9] * 4
        print(phase, "keys", keys, "Jack", events, "stored", stored())
        assert not v.stopped and any(n == 40 and x for t, n, x in events[start:])
    assert Counter(n for t, n, x in events if x) == Counter(n for t, n, x in events if not x)
    # Match the raw pitch reader to every Jack attack. The key stays at
    # 40 during active passes 1 and 3. The two sequenced replays read 40
    # from that same track but emit 41. The stopped key has a fresh context.
    assert [(at, n) for at, n, x in events if x] == [
        (at, value + grid) for at, src, grid, turn, value in reads
    ], (events, reads)
    assert [(src, grid, turn, value) for at, src, grid, turn, value in reads[:5]] == [
        (9, 0, 0, 40), (9, 0, 1, 40), (9, 0, 3, 40), (9, 1, 1, 40), (9, 1, 2, 40)
    ], reads
    assert reads[-1][2:] == (0, 0, 40), reads
    assert len(keys) == 8 and stored() == [(8, 1, 40)], (keys, stored())
    expected = [(40, 100), (40, 0)] * 3 + [(41, 100), (41, 0), (41, 100), (40, 100), (40, 0), (41, 0)]
    assert [(n, x) for t, n, x in events] == expected, events
    return True


if __name__ == "__main__":
    main(run)
