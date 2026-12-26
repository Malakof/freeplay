"""c02-p2. Cycle degree and Fall 3 over a live Vary A/B comparison with overlapping gates."""

import sys
import json
import hashlib
import struct
from pathlib import Path
import boards
import hle
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
from vdev_jam import main, link_symbol
from vdev_length import jack_track, JACK
from vdev_scale import NAMES, TSC
from vdev_cycles_grid import CYCLES, STYLES, TURNS, VISIT
from vdev_line_periods import LINE


def walk(pitch, n):
    if not n:
        return pitch
    step = 1 if n > 0 else -1
    choices = [i for i in range(pitch + step, 128 if n > 0 else 11, step) if i % 12 in (0, 2, 4, 5, 7, 9, 11)]
    return choices[abs(n) - 1] if len(choices) >= abs(n) else pitch


def run(ppf, work):
    sham = "--sham" in sys.argv
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)

    def read(address, size):
        return bytes(v.mu.mem_read(address, size))

    def byte(address):
        return read(address, 1)[0]

    def call(name):
        return v.call_fn(link_symbol(ppf, name))

    def hook(name, f):
        v.hook_addr(link_symbol(ppf, name) & ~1, f)

    jam, thin, ms = map(call, ["cfw_jam_state", "cfw_thin_state", "cfw_mod_save_data"])
    buf = v.r32(jam)
    rnd = d.ctrl + b.CTRL_RND
    pairs = v.r32(d.sel + b.SEL_PAIRS)

    def seed():
        return v.r32(rnd + b.RND_SEED)

    def amount():
        return v.r32(rnd + b.RND_AMOUNT)

    def plan():
        return read(thin + 8 + v.r32(thin + 4) * 1040, 1040)

    def name():
        p = plan()
        if not int.from_bytes(p[8:12], "little"):
            return "saved"
        return "A" if p == first else "B" if p == second else "foreign"

    def frame():
        text = []
        for (u,) in struct.iter_unpack("<I", v.eve.last_dl):
            if not u >> 24:
                break
            if u >> 30 == 2:
                text.append(chr(u & 127))
        return "".join(text)

    def tap(key, hold=38, wait=91):
        s.tap(key, hold_ms=hold, after_ms=wait)

    def selected():
        return read(pairs, 128) if v.r32(pairs + 0x800) == 64 else b""

    def grid():
        return b"".join(read(buf + b.BUF_STEP0 + t * b.BUF_TRACK_STRIDE, 64 * b.BUF_STEP_SIZE) for t in range(16))

    def stored():
        return [d.param(8, i, 6) for i in range(4)]

    major = next(i for i in range(39) if read(v.r32(NAMES + 4 * i), 5).lower() == b"major")
    v.mu.mem_write(ms + TSC + 8, bytes([major + 1]))
    v.mu.mem_write(ms + TSC + 24, bytes([1]))
    v.w32(jam + CYCLES, 1)
    v.w32(jam + LINE, 1)
    v.w32(jam + LINE + 12, 2)
    for i, style in enumerate([9, 10, 11, 12]):
        v.w32(jam + STYLES + 4 * i, style)
    source = [48, 60, 72, 84]
    for t in range(16):
        tr = v.call_fn(d.vfn(buf, 0), buf, t)
        v.call_fn(d.vfn(tr, 0x28), tr, 4)
        assert v.call_fn(d.vfn(tr, b.TRACK_VT_LEN), tr) == 4
    cells = [d.step(8, i) for i in range(4)]
    for i, st in enumerate(cells):
        v.call_fn(d.vfn(st, 8), st, 1)
        for k, x in [(0, 80 + i), (1, 96), (6, source[i]), (9, 0), (10, 0)]:
            v.call_fn(d.vfn(st, 16), st, k, x)
        assert d.param(8, i, 1) == 96
    assert stored() == source
    s.pad(0, 19, hold_ms=50, after_ms=160)
    original = grid()
    selection = selected()
    assert len(selection) == 128 and set(zip(selection[::2], selection[1::2])) == {(8, i) for i in range(64)}
    s.touch(9, after_ms=150)
    tap(b.BTN_BOT)
    s.knob(9, 40, after_ms=230)
    tap(b.BTN_TOP)
    s.knob(9, 100, after_ms=230)
    first = plan()
    tap(b.BTN_BOT)
    s.knob(9, 1, after_ms=125)
    tap(b.BTN_TOP)
    second = plan()
    print("panel B", frame(), first[16:20], second[16:20], flush=True)
    assert "Vary B" in frame() and first[16:20] != second[16:20]
    assert first[80:] == second[80:] and first[80:84] == bytes(128 + n for n in source)
    assert amount() == 0x3F800000 and selected() == selection and grid() == original
    maps = {k: [i - 128 for i in p[16:20]] for k, p in [("A", first), ("B", second)]}
    seeds = {k: int.from_bytes(p[4:8], "little") for k, p in [("A", first), ("B", second)]}
    assert seeds["A"] != seeds["B"] and seed() == seeds["B"]
    print("maps", maps, "seeds", seeds)
    if sham:
        # Keep the draw and discard only its predecessor. Use exactly the same
        # press, rotary and release events during playback in both arms.
        s.knob(9, -100, after_ms=125)
        assert not int.from_bytes(plan()[8:12], "little")
        s.knob(9, 100, after_ms=125)
    else:
        s.run_ms(250)
    assert plan() == second and seed() == seeds["B"] and amount() == 0x3F800000
    visits = []

    def visit(cpu):
        tr, index = cpu.mu.reg_read(UC_ARM_REG_R0), cpu.mu.reg_read(UC_ARM_REG_R1)
        if tr == buf + 0x10 + 8 * b.BUF_TRACK_STRIDE:
            visits.append((cpu.audio_blocks, index))

    v.hook_addr(VISIT[v.profile["name"]], visit)
    events = []
    reads = []
    writes = []
    applies = []
    screens = []
    rerolls = []

    def pitch(cpu):
        st = cpu.mu.reg_read(UC_ARM_REG_R0)
        if st in cells and cpu.mu.reg_read(UC_ARM_REG_R1) == 6 and byte(jam + 71) == 9:
            assert byte(jam + 1457) == 1
            reads.append(
                (
                    cpu.audio_blocks,
                    cells.index(st),
                    byte(jam + TURNS),
                    cpu.mu.reg_read(UC_ARM_REG_R2),
                    name(),
                    seed(),
                )
            )

    def jack(cpu):
        msg = read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if msg[0] in (4, 5):
            events.append(
                (
                    cpu.audio_blocks,
                    msg[4],
                    msg[6],
                    msg[7] if msg[0] == 4 else 0,
                    name(),
                    byte(jam + TURNS),
                    msg.hex(),
                )
            )

    def change(mu, access, addr, size, value, data):
        writes.append(
            (
                v.audio_blocks,
                seed(),
                value,
                v.r32(b.sym("fw_edit_lock_depth")),
                v.irq_blocked(v.profile.get("audio_irq", 0)) or not v.nvic_enabled(v.profile.get("audio_irq", 0)),
            )
        )

    hook("cfw_line_param", pitch)
    hook("cfw_rnd_apply", lambda cpu: applies.append((cpu.audio_blocks, name(), seed())))
    v.hook_addr(b.code("fw_rnd_reroll"), lambda cpu: rerolls.append((cpu.audio_blocks, seed())))
    v.hook_addr(JACK, jack)
    hle.enable_audio(v)
    addr = rnd + b.RND_SEED
    v.mu.hook_add(UC_HOOK_MEM_WRITE, change, begin=addr, end=addr)
    v.mu.ctl_flush_tb()
    tap(b.BTN_PLAY, 35, 20)
    for idx, side in enumerate("BBB" if sham else "ABA"):
        v.inputs.button(b.BTN_TOP, 0)
        s.run_ms(55)
        s.turn(1, after_ms=95)
        v.inputs.button(b.BTN_TOP, 1)
        s.run_ms(90)
        label = frame()
        screens.append((v.audio_blocks, label, name()))
        print("gesture", idx, side, name(), label, writes, reads[-2:], events[-3:], flush=True)
        assert name() == side and seed() == seeds[side]
        assert ("No previous" if sham else "Vary " + side) in label, label
        assert selected() == selection and grid() == original and not applies and not rerolls
        if idx < 2:
            s.run_ms(260)
    saved = "B" if sham else "A"
    assert len(writes) == (0 if sham else 3)
    swap_writes = writes.copy()
    s.run_ms(180)
    tap(4, 45, 190)
    assert not amount() and len(applies) == 1 and applies[0][1:] == (saved, seeds[saved]), applies
    print("save", applies, "stored", stored(), "grid", maps[saved])
    assert stored() == maps[saved]
    delta = [i for i, (before, after) in enumerate(zip(original, grid())) if before != after]
    assert [i // b.BUF_STEP_SIZE for i in delta] == [
        8 * 64 + i for i in range(4) if source[i] != maps[saved][i]
    ], delta
    s.run_ms(2010)
    stop = v.audio_blocks
    tap(b.BTN_PLAY, 35, 400)
    print("reads", reads, "events", events, "writes", writes, "stop", stop, flush=True)
    proof = dict(
        profile=b.profile,
        sha256=hashlib.sha256(Path(ppf).read_bytes()).hexdigest(),
        sham=sham,
        source=source,
        maps=maps,
        seeds=seeds,
        jack=events,
        entry=reads,
        swaps=swap_writes,
        apply=applies,
        rerolls=rerolls,
        stop=stop,
        screens=screens,
        stored=stored(),
        visits=visits,
    )
    (work / "active.json").write_text(json.dumps(proof, indent=1) + "\n")
    assert not v.stopped
    ons = [e for e in events if e[3]]
    assert len(ons) == len(reads) >= 27
    assert visits == [(r[0], r[1]) for r in reads], (visits, reads)
    for i, (e, r) in enumerate(zip(ons, reads)):
        time, index, turn, value, choice, initial = r
        assert index == i % 4 and turn == i // 4 % 4 + 1
        assert choice in maps or choice == "saved"
        side = choice if choice != "saved" else saved
        if choice != "saved":
            assert initial == seeds[side]
        assert value == maps[side][index]
        expected = walk(walk(value, (1, -1, 2, -2)[turn - 1]), (0, -1, -2, 0)[index])
        assert e[:6] == (time, 0, expected, 80 + index, choice, turn), (i, e, r, expected)
    assert len([r for r in reads if r[4] == "saved"]) >= 16
    for t, *_ in swap_writes:
        last = [r for r in reads if r[0] < t][-1]
        assert len({maps["A"][last[1]], maps["B"][last[1]], source[last[1]]}) == 3, last
    held = {}
    spans = []
    for t, ch, n, x, *_ in events:
        k = (ch, n)
        if x:
            assert k not in held
            held[k] = t
        else:
            assert k in held
            start = held.pop(k)
            spans.append((start, t, n, t - start))
    print("spans", spans, flush=True)
    assert not held
    for start, end, pitch, length in spans:
        if start + 70 < stop:
            assert 67 <= length <= 71, (start, end, pitch, length)
    for t, old, new, lock, masked in swap_writes:
        assert old != new and lock == 1 and masked
        assert any(start < t < end and 67 <= length <= 71 for start, end, _, length in spans), (t, spans)
    assert any(start < applies[0][0] < end and 67 <= length <= 71 for start, end, _, length in spans)
    print("PASS", b.profile, "sham", sham, "notes", len(ons), "swaps", len(swap_writes), "save", saved)
    return True


if __name__ == "__main__":
    main(run)
