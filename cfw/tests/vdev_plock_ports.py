"""One fixed ramp followed by a silent bank 2 filter lock. Use --synth --lfo for J30."""

import sys

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R1 as R1
from unicorn.arm_const import UC_ARM_REG_R2 as R2
from vdev_jam import device, link_symbol, main


def run(ppf, work):
    d = device(ppf, work)
    v, s = d.vp, d.s
    b = boards.of(v)
    synth = "--synth" in sys.argv
    lfo = "--lfo" in sys.argv
    assert not lfo or synth and b.profile == "playplus-1.3.0"
    typ = 6 if "--six" in sys.argv else 7
    port = "fw_synth_in" if synth else "fw_midi_usb"
    print("port", port, typ)
    t = 8
    stream = v.r32(d.sel + b.SEL_PVIEW)
    row = v.call_fn(d.vfn(stream, 0), stream, t)
    v.call_fn(d.vfn(row, 0x28), row, 2)
    assert v.call_fn(d.vfn(row, b.TRACK_VT_LEN), row) == 2
    for i in [0, 1]:
        q = d.step(t, i)
        assert not d.is_on(t, i)
        v.call_fn(d.vfn(q, b.STEP_VT_SET_ON), q, 1)
        for k, x in [
            (0, 80),
            (1, 12),
            (2, 53 if i else 79),
            (6, 60 + i * 6),
            (9, 32 if synth else 16),
            (10, 0),
            (18, 0),
            (19, 0),
        ] + ([] if i else [(16, typ), (17, 4)]):
            v.call_fn(d.vfn(q, b.STEP_VT_SET_PARAM), q, k, x)
            assert d.param(t, i, k) == x, (k, x, d.param(t, i, k))
        extra = bytes([0, 0, 0, i, 0, 0, 0, 0])
        v.mu.mem_write(d.out_word, extra)
        v.call_fn(link_symbol(ppf, "cfw_cx_put"), q, d.out_word)
        v.mu.mem_write(d.out_word, bytes(8))
        v.call_fn(link_symbol(ppf, "cfw_cx_get"), q, d.out_word)
        assert bytes(v.mu.mem_read(d.out_word, 8)) == extra

    def saved():
        return bytes(v.mu.mem_read(d.step(t, 0), b.BUF_STEP_SIZE * 2))

    events = []
    locks = []

    def record(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(R1), 8)
        if pkt[0] in (4, 5, 6) and (pkt[0] != 6 or pkt[6] != 123):
            events.append((cpu.audio_blocks, int(pkt[0]), int(pkt[4]), int(pkt[6]), int(pkt[7])))

    def lock(cpu):
        assert cpu.mu.reg_read(R1) == q
        r = cpu.mu.reg_read(R2)
        locks.append((cpu.audio_blocks, cpu.mu.mem_read(r + 1, 1)[0]))

    if synth and not lfo and "--menu" in sys.argv:
        import flows
        from vdev_options import row_index, _submenu, SUB_CURSOR
        flows.open_menu(s)
        for i in (4, 0):
            flows.enter_item(s, i)
        label = "LFO1 Filter Locks"
        delta = row_index(d, label) - v.r32(_submenu(d) + SUB_CURSOR)
        s.turn(delta, after_ms=265)
        assert label in d.texts()[-24:], d.texts()[-24:]
        s.shot(str(work / "j30-menu.png"))
        assert flows.close_menu(s)

    if lfo:
        from vdev_synthrand import Synth, SYNTHMGR, STR, STOCK_ITEMS
        import struct
        syn = Synth(d, 0)
        get = link_symbol(ppf, "cfw_patch_get")
        n = len(syn.params())

        def patch():
            return [v.call_fn(get, syn.patch(), i, 0) for i in range(n)], syn.modified()

        initial = patch()
        if "--menu" in sys.argv:
            import flows
            flows.open_menu(s)
            for i in (4, 0, STOCK_ITEMS+1):
                flows.enter_item(s, i)
            assert "LFO1 until Stop" in d.texts(), d.texts()[-10:]
            s.shot(str(work / "j30-armed.png"))
            assert flows.close_menu(s)
        else:
            ctx = SYNTHMGR - b.APP_SYNTHMGR + 0x4460
            v.mu.mem_write(STR, struct.pack("<I", ctx))
            v.call_fn(link_symbol(ppf, "inv_macro"), STR)
        state = v.call_fn(link_symbol(ppf, "cfw_mod_save_data"))
        # Square at full depth. Sample the live phase in the callback below.
        v.mu.mem_write(state + 20, bytes([4, 1, 40, 4, 100, 1, 0, 0]))
        out = v.call_fn(link_symbol(ppf, "cfw_mod_ui")) - 20
        waves = {}

        def sample(cpu):
            waves[cpu.audio_blocks] = struct.unpack("<i", cpu.mu.mem_read(out, 4))[0]

        v.hook_addr(link_symbol(ppf, "cfw_macro_word") & ~1, sample)

    v.hook_addr(b.code(port), record)
    v.hook_addr(link_symbol(ppf, "cfw_mod_lock") & ~1, lock)
    v.mu.ctl_flush_tb()
    hle.enable_audio(v)
    s.run_ms(40)
    assert not events
    pre = saved()
    s.tap(b.BTN_PLAY, hold_ms=30, after_ms=936)
    s.tap(b.BTN_PLAY, hold_ms=33, after_ms=160)
    print("Locks", locks, "Events", events)
    assert not v.stopped and pre == saved() and len(locks) == 4
    assert all(r in (9, 10) for n, r in locks)
    if lfo:
        print("LFO1", waves)
        assert patch() == initial, "VAP values or modified flag changed"
        assert all(abs(waves[k]) >= 32765 for k, _ in locks)
        returns = [x for block, typ, ch, cc, x in events
                   if block > locks[-1][0] and (typ, ch, cc) == (6, 0, 105)]
        assert returns == [53], returns
    assert all(
        [(k, p, x) for block, k, channel, p, x in events if block == n and k in (4, 6)]
        == [(6, 105 if synth else 74, 53 if not lfo else 77 if waves[n] > 0 else 29)]
        for n, _ in locks
    ), events
    ons = [p for _, k, c, p, x in events if k == 4 and x]
    offs = [p for _, k, c, p, x in events if k == 5 or (k == 4 and not x)]
    assert ons == offs and len(ons) >= 4 and set(ons) == {60}, events
    print("PASS 4 locks, expected controller, no new attack, note ends balanced, grid unchanged")
    return True


if __name__ == "__main__":
    main(run)
