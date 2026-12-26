#!/usr/bin/env python3
"""Compare A/B on the Play+ Synth Randomize menu in a fresh virtual project.

Use a separate VPLAY_DIR with a fresh boot for this exact image. Parameter
readback uses each patch's own raw-value getter. The playback, edit and
identity refusal checks use the linked callbacks directly.
"""
import hle
import struct
import flows
from vdev_jam import main, device, link_symbol
from vdev_synthrand import Synth, STOCK_ITEMS, SYNTHMGR, STR
from vdev_midifx import BTN_PLAY


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    assert v.profile['name'] == 'playplus-1.3.0'
    syn = Synth(d, 0)
    store = v.r32(SYNTHMGR+0xcb4)
    v.mu.mem_write(STR, struct.pack('<II', STR+8, 6) + b'PatchA' + bytes(10))
    v.call_fn(v.r32(v.r32(store)+0x10), store, STR, syn.patch())

    def invoke(name, *args):
        return v.call_fn(link_symbol(ppf, name), *args)

    def raw():
        patch = syn.patch()
        n = (v.r32(patch+0x58) - v.r32(patch+0x54)) // 0x38
        assert 0 < n <= 128
        return tuple(invoke('cfw_patch_get', patch, i, 0) for i in range(n))

    def press(index, label):
        v.eve.cmd_log.clear()
        flows.enter_item(s, index, after_ms=240)
        text = d.texts()
        print(label, text[-6:], flush=True)
        assert any(label in t for t in text), text[-12:]

    hle.enable_audio(v)
    s.run_ms(40)
    flows.open_menu(s)
    for index in (4, 0, STOCK_ITEMS):
        flows.enter_item(s, index, after_ms=220)
    assert 'Compare A-B' in d.texts()
    s.shot(str(work/'j78-compare.png'))
    press(4, 'No A/B pair')
    press(2, 'params changed')
    running = raw()
    s.tap(BTN_PLAY, hold_ms=40, after_ms=225)
    assert invoke('cfw_seq_playing', SYNTHMGR - 0x270C)
    press(4, 'Stop first')
    assert raw() == running
    s.tap(BTN_PLAY, hold_ms=40, after_ms=220)
    assert not invoke('cfw_seq_playing', SYNTHMGR - 0x270C)
    invoke('cfw_rand_reset')
    press(4, 'No A/B pair')
    assert raw() == running
    print('PASS transport and project reset')
    for index, name in enumerate(('Subtle', 'Medium', 'Wild')):
        a = raw()
        press(index, 'params changed')
        b = raw()
        assert a != b
        syn.clear_modified()
        press(4, 'A / Original')
        assert syn.modified() and raw() == a
        if index == 1:
            s.shot(str(work/'j78-a.png'))
        press(4, 'B / Variation')
        assert raw() == b
        if index == 1:
            s.shot(str(work/'j78-b.png'))
        press(3, 'Undone')
        assert raw() == a
        print('PASS', name, 'A/B and Undo', len(a), flush=True)
    press(1, 'params changed')
    patch = syn.patch()
    bits = struct.unpack('<I', struct.pack('<f', 0.173))[0]
    cutoff = next(i for i, par in enumerate(syn.params()) if 'Cutoff' in par[0])
    before = raw()
    invoke('cfw_patch_set', patch, cutoff, 8, bits)
    edited = raw()
    assert before != edited
    press(4, 'Patch changed')
    assert raw() == edited
    press(4, 'No A/B pair')
    press(3, 'Nothing to undo')
    assert raw() == edited

    press(1, 'params changed')
    s.tap(7, after_ms=310)
    flows.enter_item(s, 1, after_ms=480)
    s.tap(6, after_ms=630)
    replacement = raw()
    flows.enter_item(s, STOCK_ITEMS)
    press(4, 'Patch changed')
    assert raw() == replacement
    print('PASS later knob edit and patch load', hex(patch), hex(syn.patch()), flush=True)
    return not v.stopped


if __name__ == '__main__':
    main(run)
