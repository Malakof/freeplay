"""Use existing boot to observe Vary or One Shot into knob 5, plus a lone Shift control."""

from pathlib import Path
import hashlib
from vdev_jam import main, device, link_symbol
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
import boards


def run(ppf, work):
    sha = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    assert (work / f"{Path(ppf).name}.{sha[:10]}.boot.snap").is_file()
    d = device(ppf, work)
    b, s, v = boards.of(d.vp), d.s, d.vp
    stock = []
    observed = []

    def record(target):
        def hit(cpu):
            target.append((cpu.mu.reg_read(UC_ARM_REG_R1), cpu.mu.reg_read(UC_ARM_REG_R2)))

        return hit

    v.hook_addr(link_symbol(ppf, "cfw_in_button"), record(observed))
    v.hook_addr(b.sym("fw_in_button"), record(stock))

    def event(k, edge):
        v.inputs.button(k, edge)
        s.run_ms(75)

    def selection():
        return v.r32(d.sel + b.SEL_TRACKS) & 65535, v.r32(v.r32(d.sel + b.SEL_PAIRS) + 0x800)

    def show(label):
        print(label, d.tiles(), d.texts()[-6:], selection(), stock, observed, flush=True)

    s.pad(0, 0, hold_ms=35, after_ms=80)
    mismatches = []
    for source in ("vary", "start", "control"):
        if selection() == (0, 0):
            s.pad(0, b.SELECT_COL, hold_ms=42, after_ms=88)
        assert selection() == (1, 64), selection()
        if source == "vary":
            s.touch(9, hold_ms=45, after_ms=100)
            s.tap(b.BTN_BOT, hold_ms=35, after_ms=75)
            s.knob(9, 40, after_ms=95)
            assert "Vary" in " ".join(d.texts())
        elif source == "start":
            s.touch(7, hold_ms=45, after_ms=140)
            assert d.tiles() == ["START", "END"]
        stock.clear()
        observed.clear()
        if source != "control":
            event(b.BTN_TOP, 0)
        s.touch(5, hold_ms=42, after_ms=155)
        event(b.BTN_SHIFT, 0)
        show("before " + source)

        def expect(name, actual, expected):
            if actual != expected:
                mismatches.append((source, name, actual, expected))

        t, h = b.BTN_TOP, b.BTN_SHIFT
        seq = [(t, 0), (h, 0), (t, 1), (h, 1)] if source != "control" else [(h, 0), (h, 1)]
        target = [(h, 0)] if source == "start" else seq
        expect("selected", selection(), (1, 64))
        expect("page", d.tiles(), ["SPEED", "SWING"])
        expect("callback before", observed[:], seq[: len(seq) // 2])
        expect("stock before", stock[:], target[: len(seq) // 2])
        if source != "control":
            event(b.BTN_TOP, 1)
        event(b.BTN_SHIFT, 1)
        show("after " + source)
        assert not v.stopped
        expect("callback", observed[:], seq)
        expect("stock", stock[:], target)
        expect("selection", selection(), (1, 64) if source == "start" else (0, 0))
        expect("page after", d.tiles(), ["SPEED", "SWING"] if source == "start" else ["TEMPO", "SWING"])
    assert not mismatches, mismatches
    return True


if __name__ == "__main__":
    main(run)
