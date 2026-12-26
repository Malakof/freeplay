#!/usr/bin/env python3
"""Pair left-key events through the linked listener, page dispatcher and Slicer.

Run with a three-profile build root. Page changes are injected, screen lookup
and unrelated handlers are substitutes, and a spy replaces stock key input.
No physical input, boot or project storage is needed.
"""
from functools import partial
from pathlib import Path
import struct
import sys
from unittest.mock import patch

from emu import Emu
from test_j32_cuts import Slicer, PLUS, RT, K66
from test_j34_beat import impulses

ROWS, SE, SAMPLE = 9, 11, 12
PAGE, LFO = 3, 5


def check(root, profile):
    with patch('emu_slice.Emu', partial(Emu, count_instructions=False)):
        d = Slicer(root, profile)
    b, e, c = d.b, d.e, d.cfw
    ram = d.fw['cfw_ram']
    g, widget, disp, menu, ui, scr = (0x20028000 + n * 256 for n in (0, 4, 5, 6, 7, 8))
    assert abs(g - d.P['param_offsets']) >= 4096
    e.write(g, bytes(4096))
    e.w32(g, 0x50414732)
    e.w32(g + 296, d.app)
    e.w8(g + 340, 1)
    e.w32(ram + 128, g)
    e.w32(ram + 8, 0x56494557)
    e.w32(ram + 16, widget)
    e.w32(ram + 20, disp)
    e.w8(ram + 49, PAGE)
    e.w8(ram + 51, 1)
    e.w8(ram + 136, 12)
    e.w32(widget + b.WG_FLAGS, b.WG_VISIBLE)
    e.w32(ui + b.UI_MENU_SCREEN, menu)
    for app in (d.app, b.sym('fw_app_obj')):
        e.w32(app + b.APP_LISTENER + b.LISTENER_UI, ui)
    e.w32(d.app + b.APP_CTRL + b.CTRL_MODE, 0x20028B00)
    del e.stubs[c['cfw_pages_slot'] & ~1]
    d.slots = g + 268
    e.w32(d.slots + 4, d.mod)
    assert e.call(c['cfw_pages_slot'], 3, 0) == d.slots + 12
    mx = e.call(c['cfw_mod_ui'])
    assert mx and e.call(c['cfw_thin_state']) == d.mod + 3088

    def replace(name, value=0):
        if name in c:
            e.stub(c[name], lambda *_: value, name)

    for name in ('cfw_ram_check', 'cfw_home_track', 'cfw_tcol_input', 'cfw_about_input',
                 'cfw_colors_input', 'cfw_usb_input', 'cfw_patch_input', 'cfw_art_input',
                 'cfw_menu_input', 'cfw_browser_input', 'cfw_tap_key', 'cfw_is_step_grid',
                 'cfw_iso_input', 'cfw_chance_input', 'cfw_fill_screen'):
        replace(name)
    replace('cfw_ext_ok', 1)
    replace('cfw_view_alive', 1)
    replace('cfw_param_screen', scr)
    pcm = 0x71400000 if profile == K66 else 0x81800000
    reserve = 0x71F3EE80 if profile == K66 else 0x81900000
    e.mu.mem_map(pcm, 0x20000)
    e.mu.mem_map(reserve & ~4095, 0xC1000)
    e.w32(ram + 160, reserve)
    e.w32(reserve, 0x5354524D)
    n = 62259
    e.write(pcm, impulses(n, 16, 1)[0])
    table = e.alloc(8)
    e.w32(d.entries + b.ENT_CH_BEGIN, table)
    e.w32(d.entries + b.ENT_CH_END, table + 4)
    e.w32(table, pcm)
    e.write(d.entries + b.ENT_NAME, b'Mono\0')
    e.w32(d.entries + b.ENT_FRAMES, n)
    e.write(d.entries + b.ENT_RATE, struct.pack('<f', 44100))
    stock = []
    listener = d.app + b.APP_LISTENER
    e.stub(d.fw['fw_in_button'], lambda _, l, k, v, m: stock.append((l, k, v, m)) or 0)
    keys = (b.BTN_TOP, b.BTN_BOT)
    down, hold, up = b.IN_PRESS, b.IN_HOLD, b.IN_RELEASE

    def page(which):
        e.w8(ram + 49, PAGE)
        e.w8(g + 4, which)
        e.w32(d.app + b.APP_CTRL + b.CTRL_KNOB, 9 if which == ROWS else 7)
        assert bool(e.call(c['cfw_vary_page'])) == (which == ROWS)

    def send(k, v):
        e.call(c['cfw_in_button'], listener, k, v, 17)
        assert not d.irq_masked and not d.lock_violations and not e.r32(d.fw['fw_edit_lock_depth'])

    def trace(k, *edges):
        return [(listener, k, v, 17) for v in edges]

    def fresh(start):
        assert not e.r8(ram + 47), ('stale keys', e.r8(ram + 47))
        e.w8(ram + 50, 0)
        e.w8(mx, 0)
        e.w8(mx + 4, 0)
        e.call(c['cfw_slicer_unlatch'])
        d.reset()
        page(start)
        stock.clear()
        return d.image()

    def tail(k):
        send(k, hold)
        send(k, up)

    def verify(expected, before, where):
        assert stock == expected, (where, stock, expected)
        assert d.image() == before and not d.undos()
        assert not e.r8(ram + 47), (where, 'stale keys', e.r8(ram + 47))

    def latch():
        e.w8(ram + 50, 1)
        send(b.BTN_TOP, down)
        send(b.BTN_TOP, up)
        e.w8(ram + 50, 0)
        assert e.call(c['cfw_slicer_state']) & 2

    for k in keys:
        for old in (ROWS, SAMPLE, SE):
            for new in (SE, ROWS, SAMPLE):
                before = fresh(old)
                send(k, down)
                page(new)
                tail(k)
                verify(trace(k, down, hold, up) if old == ROWS else [], before, (k, old, new))
        for shift in (0, 1):
            before = fresh(SE)
            latch()
            send(k, down)
            assert not e.call(c['cfw_slicer_state']) & 2
            e.w8(ram + 50, shift)
            page(ROWS)
            tail(k)
            verify([], before, ('ENGINE', k, shift))
        before = fresh(SE)
        e.w8(ram + 50, 1)
        send(b.BTN_TOP, down)
        e.w8(ram + 50, 0)
        page(ROWS)
        tail(b.BTN_TOP)
        verify([], before, 'Shift lifted before ENGINE')
        before = fresh(ROWS)
        send(k, down)
        page(SE)
        if k == b.BTN_BOT:
            latch()
        e.w8(ram + 50, 1)
        tail(k)
        verify(trace(k, down, hold, up), before, ('stock to shifted ENGINE', k))
    print(profile, 'page crossings and ENGINE PASS', flush=True)

    for source in (ROWS, SAMPLE, SE):
        before = fresh(source)
        send(b.BTN_BOT, down)
        e.w8(ram + 49, LFO)
        tail(b.BTN_BOT)
        assert not e.r8(mx) and not e.r8(mx + 4)
        verify(trace(b.BTN_BOT, down, hold, up) if source == ROWS else [], before, ('to LFO', source))
        send(b.BTN_BOT, down)
        assert e.r8(mx + 4)
        tail(b.BTN_BOT)
        assert e.r8(mx) == 1 and not e.r8(mx + 4)
    print(profile, 'only a local Bottom tap opens Matrix PASS', flush=True)

    for k in keys:
        for busy, held in ((0, 0), (1, 0), (0, 1)):
            before = fresh(ROWS)
            send(k, down)
            page(SE)
            d.held = held
            e.w8(ram + 46, busy)
            if busy:
                e.w32(d.entries + b.ENT_CH_BEGIN, 0x91000000)
            send(k, hold)
            e.w8(ram + 46, 0)
            e.w32(d.entries + b.ENT_CH_BEGIN, table)
            send(k, up)
            verify(trace(k, down, hold, up), before, ('pool/held', k, busy, held))
        before = fresh(ROWS)
        send(k, down)
        page(SE)
        e.w8(ram + 46, 1)
        send(k, down)
        e.w8(ram + 46, 0)
        page(ROWS)
        tail(k)
        verify(trace(k, down), before, ('lost stock release', k))
        before = fresh(SE)
        send(k, down)
        page(ROWS)
        send(k, down)
        tail(k)
        verify(trace(k, down, hold, up), before, ('lost Slicer release', k))
        before = fresh(ROWS)
        send(k, down)
        e.w32(ram + 0x5C, 0x80000000)
        send(k, down)
        assert e.r32(ram + 0x5C) == (k + 1) << 24
        page(SE)
        tail(k)
        assert not e.r32(ram + 0x5C)
        verify(trace(k, down), before, ('wake press', k))
    print(profile, 'busy pool, held step, lost releases and screensaver PASS', flush=True)

    for order in (keys, keys[::-1]):
        before = fresh(ROWS)
        for k in keys:
            send(k, down)
        page(SE)
        for k in order:
            tail(k)
        verify([trace(k, down)[0] for k in keys] + [t for k in order for t in trace(k, hold, up)],
               before, ('two stock keys', order))
        before = fresh(ROWS)
        send(b.BTN_BOT, down)
        page(SE)
        send(b.BTN_TOP, down)
        assert e.call(c['cfw_slicer_state']) & 1
        for k in order:
            tail(k)
        verify(trace(b.BTN_BOT, down, hold, up), before, ('Beat', order))
        send(b.BTN_BOT, down)
        send(b.BTN_BOT, up)
        assert not e.call(c['cfw_slicer_state']) & 1
        verify(trace(b.BTN_BOT, down, hold, up), before, 'Cancel')
    before = fresh(SE)
    d.tap(b.BTN_BOT, shift=True)
    d.turn(3)
    sl = e.r32(d.slots + 12)
    assert e.r8(sl + 8) == 4  # PLACE, Shuffle
    send(b.BTN_BOT, down)
    assert e.r8(sl + 10) and e.r8(ram + 47) == 8
    tail(b.BTN_BOT)
    page(ROWS)
    send(b.BTN_BOT, down)
    page(SE)
    assert e.r8(ram + 47) == 16  # a stock hold is not a pin
    tail(b.BTN_BOT)
    verify(trace(b.BTN_BOT, down, hold, up), before, 'PLACE')
    print(profile, 'both release orders, Beat and PLACE PASS', flush=True)

    # Feed the real Vary observers. Use sample-bank Vary with a matching
    # published full-amount plan, then check the Previous and Run gestures.
    thin = d.mod + 3088
    side = thin + 2094
    sel = d.app + b.APP_CTRL + b.CTRL_SEL
    e.w8(sel + b.SEL_SYNTH_BANK, 0)
    vary = 20  # Sample Vary after Invert and Start Scatter
    e.w8(ram + 136, vary)
    e.w8(ram + 137, 1)
    for app in (d.app, b.sym('fw_app_obj')):
        rnd = app + b.APP_CTRL + b.CTRL_RND
        e.w32(rnd + b.RND_SEL, sel)
        e.w32(rnd + 0x0C, 9)  # RND_TYPE in rnd.c
        e.w32(rnd + b.RND_SEED, 12345)
        e.w32(rnd + b.RND_AMOUNT, 0x3F800000)
        assert e.call(c['cfw_rnd_own'], rnd)
        assert e.call(c['cfw_thin_amount'], rnd) == 100
        e.w8(ram + 136, vary - 1)  # Start Scatter must not arm Vary.
        assert not e.call(c['cfw_thin_amount'], rnd)
        e.w8(ram + 136, vary)
    e.write(thin + 8, struct.pack('<4I', e.r32(sel + b.SEL_PVIEW), 12345, 0x3F800000, vary))
    for order in (keys, keys[::-1]):
        before = fresh(ROWS)
        e.w8(side, 0)
        e.w8(side + 1, 0)
        send(b.BTN_BOT, down)
        assert e.r8(side + 1) == 2
        send(b.BTN_TOP, down)
        assert e.r8(side + 1) == 3
        assert not e.call(c['cfw_pages_input'], b.IN_ENC, 0, 1)
        assert e.r8(side + 1) == 4
        for k in order:
            send(k, up)
        assert e.r8(side) == 3 and not e.r8(side + 1)
        verify([trace(k, down)[0] for k in keys[::-1]] + [trace(k, up)[0] for k in order],
               before, 'Run')
    before = fresh(ROWS)
    e.w8(side, 2)
    send(b.BTN_TOP, down)
    assert e.r16s(side - 2)
    assert not e.call(c['cfw_pages_input'], b.IN_ENC, 0, 1)
    send(b.BTN_TOP, up)
    assert e.r8(side) == 2 and e.r8(side + 1) == 1
    verify(trace(b.BTN_TOP, down, up), before, 'Previous')
    print(profile, 'Run both release orders and Previous observers PASS', flush=True)

    # One Shot claims Top. Holding that key into Tempo before pressing
    # Shift must not turn Shift up into a stock tap that clears selection.
    e.stubs.pop(c['cfw_tap_key'] & ~1, None)
    title = 0x20029F00
    e.stub(c['cfw_page_title'], lambda *_: title)
    e.write(title, b'Tempo\0')
    for key in keys:
        for held in (False, True):
            fresh(SE)
            e.w8(d.save + 532, 0)  # One Shot
            before = d.image()
            send(key, down)
            assert not stock and not e.r8(ram + 47)
            e.w8(g + 4, 5)  # PG_TEMPO
            send(b.BTN_SHIFT, down)
            assert e.r8(ram + 50) == 1
            if held:
                send(key, hold)
            send(key, up)
            assert e.r8(ram + 50) == 3
            send(b.BTN_SHIFT, up)
            assert not e.r8(ram + 50)
            verify(trace(b.BTN_SHIFT, down), before, ('Shift after One Shot', key, held))
            stock.clear()
            send(b.BTN_SHIFT, down)
            send(b.BTN_SHIFT, up)
            verify(trace(b.BTN_SHIFT, down, up), before, 'next lone Shift tap')
    print(profile, 'One Shot to Tempo, Shift combination and next lone Shift tap PASS', flush=True)


def project_check(root, profile):
    # Suspend Open at the entry to the linked settings installer. The nested
    # input uses a separate stack below the saved frame. This tests pairing
    # across a project load, not whether the panel normally dispatches there.
    from unicorn import UC_HOOK_CODE
    from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP
    from emu import RET, EmuError
    from test_j23_lfo import Probe

    p = Probe(root, profile)
    default = p.load()
    e, b, symbols = p.e, p.b, p.sym
    ram = b.sym('cfw_ram')
    page = 0x20024000
    del e.stubs[symbols['cfw_pages_slot'] & ~1]
    e.w32(page, 0x50414732)
    e.w32(page + 296, p.app)
    e.w8(page + 340, 1)
    e.w32(ram + 128, page)
    e.w32(page + 272, p.mod)
    e.w32(ram + 8, 0x56494557)
    e.w8(ram + 49, PAGE)
    e.w8(ram + 51, 1)
    e.w32(p.app + b.APP_CTRL + b.CTRL_MODE, 0x20028B00)
    e.stub(symbols['cfw_state_make'], Slicer.allocate)
    for name in ('cfw_ram_check', 'cfw_tcol_input', 'cfw_about_input', 'cfw_colors_input',
                 'cfw_usb_input', 'cfw_patch_input', 'cfw_art_input', 'cfw_menu_input',
                 'cfw_browser_input', 'cfw_tap_key', 'cfw_is_step_grid', 'cfw_iso_input',
                 'cfw_chance_input', 'cfw_home_track', 'cfw_held_steps'):
        if name in symbols:
            e.stub(symbols[name], lambda *_: 0)
    if 'cfw_ext_ok' in symbols:
        e.stub(symbols['cfw_ext_ok'], lambda *_: 1)
    listener = p.app + b.APP_LISTENER
    stock = []
    e.stub(b.sym('fw_in_button'), lambda _, l, k, v, m: stock.append((k, v)) or 0)
    installer = symbols['settings_set'] & ~1
    count = 0
    j = p.call('cfw_jam_state')
    assert j and len(default) == 2376

    def send(k, v):
        p.call('cfw_in_button', listener, k, v, 0)

    for k in (b.BTN_TOP, b.BTN_BOT):
        for start in (ROWS, SAMPLE):
            for during in (False, True):
                count += 1
                name = 'Keys' + str(count)
                data = default[:4] + bytes([20 + count]) + default[5:]
                p.files['/Projects/cfwMod.' + name] = data
                e.w8(page + 4, start)
                stock.clear()
                if not during:
                    send(k, b.IN_PRESS)
                    assert e.r16s(j + 4028) == 1 << k
                e.w32(p.project + 0x18, 0)
                e.write(p.project + b.PROJ_NAME, name.encode().ljust(32, b'\0'))
                e.w32(b.sym('fw_millis'), 33000 + 2000 * count)
                hook = e.mu.hook_add(UC_HOOK_CODE, lambda mu, *_: mu.emu_stop(), begin=installer, end=installer)
                try:
                    p.call('cfw_mod_tick', p.app)
                except EmuError as err:
                    assert 'did not return' in str(err) and e.mu.reg_read(UC_ARM_REG_PC) == installer
                else:
                    raise AssertionError('Open never called settings_set')
                e.mu.hook_del(hook)
                ctx, top = e.mu.context_save(), e.stack_top
                e.stack_top = (e.mu.reg_read(UC_ARM_REG_SP) - 128) & ~7
                if during:
                    send(k, b.IN_PRESS)
                    assert e.r16s(j + 4028) == 1 << k
                e.stack_top = top
                e.mu.context_restore(ctx)
                e.mu.emu_start(installer | 1, RET, count=2000000)
                assert e.mu.reg_read(UC_ARM_REG_PC) & ~1 == RET
                assert e.mu.reg_read(UC_ARM_REG_SP) == top
                assert not e.r16s(j + 4028)  # variation lock is project-local
                assert e.mu.mem_read(p.save, len(data)) == data
                e.w8(page + 4, SE if start == ROWS else ROWS)
                send(k, b.IN_HOLD)
                send(k, b.IN_RELEASE)
                expected = [(k, v) for v in (b.IN_PRESS, b.IN_HOLD, b.IN_RELEASE)] if start == ROWS else []
                assert stock == expected and not e.r8(ram + 47), (count, stock, expected)
                assert not e.r16s(j + 4028) and e.mu.mem_read(p.save, len(data)) == data
    print(profile, count, 'Open before/during key pairings and exact settings PASS', flush=True)


def lfo_check(root, profile):
    # Reopen through the actual menu update, with a synthetic display and
    # a real mod tick on either side of the press. No frame-rate assumption.
    from test_j23_lfo import Probe, AMOUNT

    p = Probe(root, profile)
    default = p.load()
    e, b, symbols = p.e, p.b, p.sym
    ram = b.sym('cfw_ram')
    mx = p.call('cfw_mod_ui')
    menu, sub, disp, slots, widget = (0x20024000 + i * 256 for i in range(5))
    e.w32(ram + 8, 0x56494557)
    e.w8(ram + 51, 1)
    e.w32(menu + b.SCR_DISP, disp)
    e.w32(menu + b.SCR_SUBMENU, sub)
    e.w8(menu + b.SCR_VISIBLE, 1)
    e.w32(sub + b.SUBMENU_BUILDER, symbols['cfw_menu_build_lfo'])
    e.w32(disp, e.fake_vtable({b.DISP_CREATE: (lambda *_: 0, 'create'),
                               b.DISP_SHOW: (lambda *_: 0, 'show')}))
    e.w32(disp + b.DISP_TABLE, slots)
    e.w32(slots, widget)
    e.w32(p.app + b.APP_CTRL + b.CTRL_SEL + b.SEL_TRACKS, 1)
    e.stub(b.sym('fw_menu_screen_update'), lambda *_: 0)
    e.stub(b.sym('fw_menu_back'), lambda *_: 0)
    for symbol in ('cfw_lfo_due', 'cfw_slots_show', 'cfw_menu_toast'):
        e.stub(symbols[symbol], lambda *_: 0)
    e.stubs[symbols['cfw_view_alive'] & ~1] = (lambda *_: e.r8(ram + 49) == LFO, 'LFO visible')
    if 'cfw_ext_ok' in symbols:
        e.stub(symbols['cfw_ext_ok'], lambda *_: 1)

    def tick():
        e.w32(b.sym('fw_millis'), e.r32(b.sym('fw_millis')) + 20)
        p.call('cfw_mod_tick', p.app)

    def enter(tick_away=True, matrix=False):
        e.w8(ram + 49, PAGE)
        if tick_away:
            tick()
            assert not e.r8(mx + 6)
        p.call('cfw_menu_screen_update', menu)
        assert e.r8(ram + 49) == LFO and e.r8(mx) == int(matrix)
        assert e.r32(mx + 28) == menu and not e.r8(mx + 4)

    def key(edge, k=b.BTN_BOT):
        assert p.call('cfw_lfo_input', b.IN_KEY, k, edge)

    for early in (False, True):
        enter()
        if not early:
            tick()
        key(b.IN_PRESS)
        assert e.r8(mx + 4)
        tick()
        assert e.r8(mx + 6) and e.r8(mx + 4)
        key(b.IN_RELEASE)
        assert not e.r8(mx + 4) and e.r8(mx) == 1
    for tick_away in (False, True):
        enter()
        tick()
        key(b.IN_PRESS)
        key(b.IN_PRESS, b.BTN_BACK)
        assert e.r8(mx + 4)
        enter(tick_away)
        tick()
        key(b.IN_RELEASE)
        assert not e.r8(mx + 4) and not e.r8(mx)
    assert e.mu.mem_read(p.save, len(default)) == default
    enter()
    key(b.IN_PRESS)
    tick()
    assert p.call('cfw_lfo_input', b.IN_KNOB, 1, 1)
    key(b.IN_RELEASE)
    assert not e.r8(mx + 4) and not e.r8(mx)
    assert e.mu.mem_read(p.save, len(default)) == default[:AMOUNT + 2] + bytes([50]) + default[AMOUNT + 3:]
    print(profile, 'Map before/after first tick, re-entry and mapped knob PASS', flush=True)

    # Test the first control event of the new panel with a different old
    # focus. A touch on an unmapped target sets it to +50, and a touch on
    # a mapped target clears it. Only the newly selected row may change.
    def select(mask):
        for app in (p.app, b.sym('fw_app_obj')):
            e.w32(app + b.APP_CTRL + b.CTRL_SEL + b.SEL_TRACKS, mask)

    for old, new in ((0, 29), (48, 0), (48, 29), (0, 0)):
        for early in (False, True):
            select(1)
            enter()
            tick()
            select(2)
            a = bytearray(default)
            a[AMOUNT + 2], a[AMOUNT + 16] = old, new
            e.write(p.save, bytes(a))
            enter()
            if not early:
                tick()
            key(b.IN_PRESS)
            assert p.call('cfw_lfo_input', b.IN_TOUCH, 1, b.IN_PRESS)
            tick()
            assert p.call('cfw_lfo_input', b.IN_TOUCH, 1, b.IN_RELEASE)
            key(b.IN_RELEASE)
            a[AMOUNT + 16] = 0 if new else 50
            actual = bytes(e.mu.mem_read(p.save, len(default)))
            print(profile, 'early Map', early, old, new, '->', actual[AMOUNT + 2], actual[AMOUNT + 16], flush=True)
            assert actual == bytes(a), (old, new, early, actual[AMOUNT + 2], actual[AMOUNT + 16])
    print(profile, 'same target before and after the first tick PASS', flush=True)

    # With no selected Sample rows, retain the previous focus. Otherwise
    # a turn must edit every selected row, even on a direct Matrix entry
    # and even if the previous panel closed without a background tick.
    for matrix in (False, True):
        for selected in (0, 2, 3):
            for early in (False, True):
                select(1)
                enter()
                tick()
                select(selected)
                builder = 'cfw_menu_build_matrix' if matrix else 'cfw_menu_build_lfo'
                e.w32(sub + b.SUBMENU_BUILDER, symbols[builder])
                a = bytearray(default)
                a[AMOUNT + 2], a[AMOUNT + 16] = 28, 62
                e.write(p.save, bytes(a))
                enter(tick_away=False, matrix=matrix)
                assert e.r8(mx + 9) == (selected or 1)
                if not early:
                    tick()
                if not matrix:
                    key(b.IN_PRESS)
                assert p.call('cfw_lfo_input', b.IN_KNOB, 1, 3)
                tick()
                if not matrix:
                    key(b.IN_RELEASE)
                for row in (0, 1):
                    if (selected or 1) & (1 << row):
                        a[AMOUNT + 2 + 14 * row] += 3
                assert bytes(e.mu.mem_read(p.save, len(default))) == bytes(a), (matrix, selected, early)
                e.w32(sub + b.SUBMENU_BUILDER, symbols['cfw_menu_build_lfo'])
    # Force only the opened flag low. This tests focus recovery in the
    # tick handler without simulating a page change or a new Map tap.
    select(2)
    e.w8(mx + 6, 0)
    e.w8(mx + 9, 1)
    tick()
    assert e.r8(mx + 6) and e.r8(mx + 9) == 2
    print(profile, '12 LFO and Matrix turns, previous focus, two rows and tick fallback PASS', flush=True)

    # Keep an unrouted Motion pad held across a change to the LFO page.
    # A quick Map tap straddling the first tick must reach Matrix and must
    # consume the Shift combination without forwarding a selection clear.
    listener = p.app + b.APP_LISTENER
    ctrl = p.app + b.APP_CTRL
    sel = ctrl + b.CTRL_SEL
    mode = 0x20028B00
    e.w32(ctrl + b.CTRL_MODE, mode)
    e.w32(ctrl + b.CTRL_STEP_MODE, 0x20028D00)
    e.w32(ctrl + b.CTRL_MODE + 0x24, mode)
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    select(256)
    e.w8(ram + 49, PAGE)
    tick()
    pads, buttons, messages, warnings = [], [], [], []
    for name in ('cfw_ram_check', 'cfw_debug_input', 'cfw_tcol_input', 'cfw_about_input',
                 'cfw_colors_input', 'cfw_usb_input', 'cfw_patch_input', 'cfw_art_input',
                 'cfw_menu_input', 'cfw_browser_input', 'cfw_tap_key', 'cfw_is_step_grid',
                 'cfw_iso_input', 'cfw_chance_input', 'cfw_home_track', 'cfw_held_steps',
                 'cfw_pages_input'):
        if name in symbols:
            e.stub(symbols[name], lambda *_: 0)
    e.stub(symbols['cfw_toast'], lambda cpu, ptr, *_: warnings.append(cpu.cstr(ptr)) or 1)
    e.stub(b.sym('fw_in_pad'), lambda _, l, k, v, m: pads.append((k, v)) or 0)
    e.stub(b.sym('fw_in_button'), lambda _, l, k, v, m: buttons.append((k, v)) or 0)
    for port in ('jack', 'usb'):
        e.stub(b.sym('fw_midi_' + port), lambda _, address, data, *_a: messages.append(data) or 0)
    mfx = e.alloc(4096)
    e.write(mfx, bytes(4096))
    e.w32(mfx, 0x4D465831)
    e.w32(mfx + 8, 22050)
    e.w32(ram + 0x9C, mfx)

    def audio():
        for _ in range(8):
            p.call('cfw_mfx_tick')

    before = bytes(e.mu.mem_read(p.save, len(default)))
    p.call('cfw_in_pad', listener, 32, b.IN_PRESS, 0)
    assert warnings == ['No MIDI route'], warnings
    audio()
    enter()
    p.call('cfw_in_button', listener, b.BTN_BOT, b.IN_PRESS, 0)
    assert e.r8(mx + 4)
    p.call('cfw_in_button', listener, b.BTN_SHIFT, b.IN_PRESS, 0)
    audio()
    tick()
    p.call('cfw_in_button', listener, b.BTN_BOT, b.IN_RELEASE, 0)
    assert e.r8(mx) == 1 and not e.r8(mx + 4)
    p.call('cfw_in_button', listener, b.BTN_SHIFT, b.IN_RELEASE, 0)
    p.call('cfw_in_pad', listener, 32, b.IN_RELEASE, 0)
    audio()
    assert e.r32(mfx + 4) == 24 * 128  # audio time is measured in frames
    assert not pads and buttons == [(b.BTN_SHIFT, b.IN_PRESS)], (pads, buttons)
    assert not messages and e.r32(sel + b.SEL_TRACKS) == 256
    assert bytes(e.mu.mem_read(p.save, len(default))) == before
    print(profile, 'refused Motion, early Map with Shift, Matrix open and settings intact PASS', flush=True)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Pass a build root and keep assertions enabled')
    for board in (PLUS, RT, K66):
        check(Path(sys.argv[1]), board)
        project_check(Path(sys.argv[1]), board)
        lfo_check(Path(sys.argv[1]), board)
