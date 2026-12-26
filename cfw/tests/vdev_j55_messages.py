#!/usr/bin/env python3
"""Check both HAND refusal messages on the virtual panel.

Use a separate boot for each run. The second case supplies a synthetic
pending voice in the emulator. No address is read through that pointer.
"""
import struct
import boards
from vdev_jam import main, device, link_symbol


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    s.pad(2, 19, hold_ms=50, after_ms=140)
    s.tap(b.BTN_TOP, after_ms=250)
    ui = v.call_fn(link_symbol(ppf, 'cfw_mod_ui'))
    saved = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    s.tap(b.BTN_BOT, after_ms=220)
    pending = saved - 4 + 9972  # cfw_mod.hand_voice, layout checked in mod.c
    assert ui and saved and not v.r32(pending)
    initial = bytes(v.mu.mem_read(saved, 2376))
    assert initial[24] == 100

    def refuse(label, message):
        v.inputs.button(b.BTN_SHIFT, 0)
        s.run_ms(115)
        s.tap(b.BTN_TOP, after_ms=110)
        v.inputs.button(b.BTN_SHIFT, 1)
        s.run_ms(90)
        text = []
        for (u,) in struct.iter_unpack('<I', v.eve.last_dl):
            if not u >> 24:
                break
            if u >> 30 == 2:
                text.append(chr(u & 127))
        screen = ''.join(text)
        print(label, screen, flush=True)
        s.shot(str(work / (label + '.png')))
        assert not v.stopped and message in screen
        assert not any(v.mu.mem_read(ui + 14, 2))
        assert bytes(v.mu.mem_read(saved, 2376)) == initial

    refuse('hand-depth', 'HAND: check Depth and routes')
    s.run_ms(2000)
    v.mu.mem_write(pending, struct.pack('<I', 1))
    refuse('hand-wait', 'Waiting for prior voice')
    assert v.r32(pending) == 1
    v.mu.mem_write(pending, bytes(4))
    print('PASS default Depth and pending voice, settings unchanged')
    return True


if __name__ == '__main__':
    main(run)
