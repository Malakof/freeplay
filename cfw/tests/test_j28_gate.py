#!/usr/bin/env python3
"""J28a. Linked ARM duration and ownership tests. Pass a build root.

The virtual panel test separately exercises the real Perform card and Jack.
"""

from pathlib import Path
import sys
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE, PROJECT, WORKSPACE, NAME


SOURCE, CYCLES, STYLES, TURNS = 71, 1428, 1432, 1448
EPOCH, HOLD, DOWN, ATTACK = 4052, 4056, 4057, 4059


def reset(root, profile):
    p = Probe(root, profile)
    e, b = p.e, p.b
    ram = b.sym("cfw_ram")
    e.stub(b.sym("fw_display_start"), lambda *_: 0)
    e.w32(ram + 128, 0x2001D000)
    e.w32(ram + 49, 0x55555555)
    p.call("cfw_boot_display", 0, 0, 0, 0, 0)
    assert e.r32(ram + 128) == 0 and not e.r8(ram + 49)
    slot = e.alloc(4)
    e.stub(p.sym["cfw_pages_slot"], lambda *_: slot)
    e.w32(slot, 0)
    allocated = []

    def poisoned(cpu, size, *args):
        allocated.append(size)
        assert size == 9980
        e.write(p.mod, bytes([0xA5]) * size)
        return p.mod

    e.stub(p.sym.get("cfw_state_new", b.sym("fw_operator_new")), poisoned)
    p.files = {}
    p.playing = False
    e.w32(b.sym("fw_millis"), 32000)
    e.write(p.project + b.PROJ_NAME, b"check".ljust(32, b"\0"))
    p.call("cfw_mod_tick", p.app)
    j = p.call("cfw_jam_state")
    assert len(allocated) == 1 and j == p.mod + 5184 and bytes(e.mu.mem_read(j + 4052, 8)) == bytes(8), (
        allocated,
        j,
        p.mod,
    )
    print(profile, "PASS warm boot clears old page pointer, new mod allocation", allocated, "gate bytes all zero")


def run(root, profile):
    p = Probe(root, profile)
    e, b = p.e, p.b
    saved = p.load()
    j = p.call("cfw_jam_state")
    assert j and not any(e.mu.mem_read(j + EPOCH, 8))
    # Restore the linked Jam handlers after the project loader fixture.
    for name in ("cfw_jam_main", "cfw_jam_stop"):
        del e.stubs[p.sym[name] & ~1]
    app = b.sym("fw_app_obj")
    ctrl = app + b.APP_CTRL
    sel = ctrl + b.CTRL_SEL
    grid, perform, pairs, step = 0x20024000, 0x20024800, 0x20025000, 0x20026000
    buf = e.alloc(16 * b.BUF_TRACK_STRIDE + 512)
    e.w32(j, buf)
    e.w32(ctrl + b.CTRL_MODE, perform)
    e.w32(ctrl + b.CTRL_MODE + 0x24, perform)
    e.w32(ctrl + b.CTRL_STEP_MODE, grid)
    e.w32(perform, e.fake_vtable({b.MODE_VT_SIDE_REFRESH: (lambda *_: 0, "redraw")}))
    e.w32(sel + b.SEL_PAIRS, pairs)
    e.w32(sel + b.SEL_PVIEW, buf)
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    e.w32(step, e.fake_vtable({b.STEP_VT_IS_ON: (lambda *_: 1, "is on")}))
    # The card check reads the real page, screen identity and widget text.
    ram, page, ui = b.sym("cfw_ram"), 0x20027000, 0x20028000
    p.call("cfw_ram_check")
    e.w8(ram + 51, 1)  # view.ext, valid extension
    e.w32(ram + 128, page)
    e.w8(ram + 49, 3)  # view.wmode = WMODE_PAGE
    e.w32(page, 0x50414732)
    e.w8(page + 4, 14)  # PG_PERF
    e.w32(page + 296, app)
    e.w32(page + 48, e.string("Preset"))
    e.w32(page + 56, e.string("Not selected"))
    e.w32(app + b.APP_LISTENER + b.LISTENER_UI, ui)
    e.w32(ui + b.UI_CUR_SCREEN, perform)
    e.w32(ui + b.UI_PERF_SCREEN, perform)
    assert p.call("cfw_gate_page")
    e.stub(p.sym["cfw_iso_watch"], lambda *_: 0)
    attacks = []
    e.stub(b.sym("fw_trigger_step"), lambda *_: attacks.append((e.r8(j + SOURCE), e.r8(j + ATTACK))))

    def event(val, kind=b.IN_KEY, key=b.BTN_BOT):
        return p.call("cfw_gate_input", kind, key, val)

    def select(t):
        e.w32(sel + b.SEL_TRACKS, 1 << t)
        e.w32(pairs + b.PAIRS_COUNT, 64)
        e.write(pairs, b"".join(bytes([t, k]) for k in range(64)))

    def state(hold, down):
        assert (e.r8(j + HOLD), e.r8(j + DOWN)) == (hold, down)

    def start(t):
        select(t)
        assert event(b.IN_PRESS)
        state(0x20 | (t - 7), 1)

    def finish():
        assert event(b.IN_HOLD) and event(b.IN_RELEASE)
        state(0, 0)
        assert not event(b.IN_RELEASE)

    def tick():
        p.call("cfw_jam_main", j, app, buf)

    start(8)
    # A release waking the saver goes to whoever received the press.
    # Drive activity() itself, including its early-return wake path.
    saver = ram + 0x5C
    e.w32(saver, 1 << 31)
    tick()
    state(0, 1)
    assert p.call("activity", b.IN_KEY, b.BTN_BOT, b.IN_RELEASE)
    assert not e.r32(saver)
    state(0, 0)
    for kind, key in ((b.IN_PAD, 8), (b.IN_TOUCH, 5), (b.IN_KEY, b.BTN_BOT)):
        e.w32(saver, 1 << 31)
        assert not p.call("activity", kind, key, b.IN_RELEASE)
        assert not e.r32(saver)
        state(0, 0)
    print(profile, "linked wake routes the matching release and leaves stock releases alone")
    start(8)
    # Execute the linked project/workspace writer against the in-memory file
    # fixture with the effect still active. Count writes to exclude stale files.
    e.trace.clear()
    assert p.call("save", p.mod)
    state(0x21, 1)
    assert sum(label == hex(b.sym("fw_file_write")) for label, _ in e.trace) == 3
    assert p.files[PROJECT] == saved and p.files[WORKSPACE] == NAME + saved
    # Reload both saved streams in turn with the key still down. Change one
    # live byte first so the reader must really restore the saved contents.
    for workspace in (False, True):
        state(0x21, 1)
        e.w8(p.save + 4, saved[4] ^ 1)
        e.trace.clear()
        if workspace:
            assert p.call("load_ws", p.mod, p.project + b.PROJ_NAME)
        else:
            # colors.c also has a static load(). Match the object name.
            name = {PLUS: "link.map", RT: "link_rt1062.map", K66: "link_k66.map"}[profile]
            lines = (root / (PLUS if profile == PLUS else K66) / name).read_text().splitlines()
            load, = (int(line.split()[1], 16) for line in lines
                     if line.startswith("section ") and " .text.load " in line and line.endswith("_mod.o"))
            e.call(load | 1, p.mod, 0)  # OPEN_PROJECT
        assert sum(label == hex(b.sym("fw_file_read")) for label, _ in e.trace) == 1
        assert bytes(e.mu.mem_read(p.save, SIZE)) == saved
        state(0, 1)
        assert not event(1, b.IN_ENC)
        state(0, 1)
        finish()
        start(8)
    p.call("settings_set", p.mod, 0)
    state(0, 1)
    finish()
    assert p.files[PROJECT] == saved and p.files[WORKSPACE] == NAME + saved
    print(profile, "save during hold, two reloads, no rearm until a fresh press")
    for t in range(8, 16):
        start(t)
        tick()
        for delta, f in ((0, 2), (-12, 1), (2, 3), (11, 4), (-2, 2)):
            assert event(delta, b.IN_ENC)
            state((f << 4) + t - 7, 1)
            for track in (0, t, 8 + (t - 7) % 8):
                ctx = buf + track * b.BUF_TRACK_STRIDE + b.BUF_CTX
                for seq in (0, 1):
                    p.call("cfw_jam_trigger", step, ctx, 0, step, seq)
                    assert attacks[-1] == (track + 1, f if seq and track == t else 0)
                    assert not e.r8(j + ATTACK) and not e.r8(j + SOURCE)
        finish()
    assert len(attacks) == 240
    print(profile, "240 source, row, factor and attack snapshots")
    select(8)
    for addr, value, width in (
        (sel + b.SEL_TRACKS, 0, 4),
        (sel + b.SEL_TRACKS, 768, 4),
        (sel + b.SEL_SYNTH_BANK, 0, 1),
        (pairs + b.PAIRS_COUNT, 63, 4),
        (pairs + 126, 9, 1),
        (pairs + 127, 62, 1),
        (grid + 0x18, 1, 1),
        (grid + b.MODE_LIVE_REC, 1, 1),
        (ctrl + b.CTRL_MODE, grid, 4),
        (j + 84, 0x0101, 4),
        (j + 80, 1, 1),
        (j, 0, 4),
        (j + 1376, 1, 4),
        (page + 4, 10, 1),
        (page + 48, e.string("Loop"), 4),
        (page + 56, e.string("1"), 4),
        (ram + 49, 8, 1),
        (ram + 50, 1, 1),
        (ui + b.UI_CUR_SCREEN, grid, 4),
        (ram + 46, 1, 1),
        (ram + 0x5C, 1 << 31, 4),
        (pairs + 127, 64, 1),
    ):
        old = bytes(e.mu.mem_read(addr, width))

        def disturb():
            e.write(addr, value.to_bytes(width, "little"))

        disturb()
        assert not event(b.IN_PRESS) and not event(b.IN_RELEASE)
        e.write(addr, old)
        start(8)
        disturb()
        tick()
        e.write(addr, old)
        state(0, 1)
        assert not event(1, b.IN_ENC)
        finish()
    start(8)
    p.call("cfw_jam_main", j, app, buf + 4)
    e.w32(j, buf)
    state(0, 1)
    finish()
    start(8)
    e.w32(app + b.APP_PATMGR + b.PM_PLAYING, 1)
    tick()
    state(0, 1)
    finish()
    start(8)
    e.w32(app + b.APP_PATMGR + b.PM_PLAYING, 2)
    p.call("cfw_jam_trigger", step, buf + 8 * b.BUF_TRACK_STRIDE + b.BUF_CTX, 0, step, 1)
    assert attacks[-1] == (9, 0)
    state(0, 1)
    finish()
    select(8)
    e.w8(pairs + 1, 63)
    e.w8(pairs + 127, 0)
    assert event(b.IN_PRESS)
    state(0x21, 1)
    finish()
    # C02 keeps the row when Bottom goes up before Shift. Restore the
    # listener flags after Shift down and exercise both real key-up hooks.
    listener = app + b.APP_LISTENER
    seen = []
    e.stub(p.sym.get("cfw_state_new", b.sym("fw_operator_new")), lambda cpu, size, *_: cpu.alloc(size))
    e.w32(e.r32(perform) + b.SCR_VT_BUTTON,
          e.fake_fn(lambda cpu, obj, key, edge, mod: seen.append((obj, key, edge, mod)) or 0, "button"))
    start(8)
    assert not event(b.IN_PRESS, b.IN_KEY, b.BTN_SHIFT)
    state(0, 1)
    e.w8(ram + 50, 1)
    e.w8(listener + b.LISTENER_SHIFT, 1)
    p.call("cfw_in_button", listener, b.BTN_BOT, b.IN_RELEASE, 0)
    state(0, 0)
    assert e.r8(ram + 50) == 3
    p.call("cfw_in_button", listener, b.BTN_SHIFT, b.IN_RELEASE, 0)
    assert seen == [(perform, b.BTN_SHIFT, b.IN_RELEASE, 0)]
    assert not e.r8(ram + 50) and not e.r8(listener + b.LISTENER_SHIFT)
    assert e.r32(sel + b.SEL_TRACKS) == 256 and e.r32(pairs + b.PAIRS_COUNT) == 64
    print(profile, "linked releases preserve the C02 Bottom-up then Shift-up selection")
    start(8)
    p.call("cfw_jam_stop")
    assert not event(1, b.IN_ENC)
    state(0, 1)
    finish()
    start(8)
    # Lose the bottom release, switch page and turn before the next tick.
    e.w32(ui + b.UI_CUR_SCREEN, grid)
    assert not event(1, b.IN_ENC)
    e.w32(ui + b.UI_CUR_SCREEN, perform)
    assert not event(-1, b.IN_ENC)
    state(0, 1)
    finish()
    for kind, key in [(b.IN_PAD, i) for i in range(160)] + [(b.IN_KEY, b.BTN_BACK), (b.IN_TOUCH, 6), (b.IN_KNOB, 6)]:
        start(8)
        assert not event(1 if kind == b.IN_KNOB else b.IN_PRESS, kind, key)
        state(0, 1)
        finish()
    print(profile, "invalid selections, mode, page, pattern, Stop, all pads and release ownership")
    count = 0
    e.w8(j + SOURCE, 9)
    e.w8(j + TURNS, 1)
    for style in range(14):
        e.w32(j + CYCLES, int(style != 13))
        e.w32(j + STYLES, style if style != 13 else 1)
        for f, eighths in enumerate((8, 6, 4, 2, 1)):
            e.w8(j + ATTACK, f)
            for length in (-1, 0, 1, 2, 3, 5, 59, 120, 135, 1919, 1920, 3839, 3840, 3841):
                expected = length
                if 0 < length <= 3840:
                    if style in (1, 5, 7):
                        expected = max(1, length // 2)
                    elif style in (2, 6, 8):
                        expected = min(3840, length * 2)
                    expected = max(1, expected * eighths // 8)
                assert p.signed("cfw_cycle_param", 1, length) == expected
                count += 1
            vel = 56 if style in (3, 5, 8) else 104 if style in (4, 6, 7) else 80
            assert p.signed("cfw_cycle_param", 0, 80) == vel
            assert p.signed("cfw_cycle_param", 6, 60) == 60
    assert bytes(e.mu.mem_read(p.save, SIZE)) == saved
    print(profile, "PASS", count, "gate cases after Cycles, velocity, pitch and unchanged settings")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Keep assertions enabled")
    for board in (PLUS, RT, K66):
        reset(Path(sys.argv[1]), board)
        run(Path(sys.argv[1]), board)
