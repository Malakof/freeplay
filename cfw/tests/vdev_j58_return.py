#!/usr/bin/env python3
"""J58. Physical Save/Reset, Redo at zero, real refusals and a forced Save race.

--history --both-rows checks Type, Amount and both release orders for Shift
inside a refused Save. Add --midi to exercise the other bank.
--history --empty checks Redo after two no-op Saves at 1%.
--history --home-active checks Redo after closing an active preview and
saving a session from Home. --home-active checks the same return at 100%.
--history --reopen checks two visits to Vary by touch without any turns.
--held-touch keeps Randomize touched through Back, then turns it and saves.
Add --no-turn to release straight to Home and save the session instead.
--history --held-back checks Redo after two blocked Saves while touching
Randomize, one before its Hold event and one spanning its release.
Add --shift-hold to try Shift + Save while the finger stays on the knob.
--held-touch --no-turn --via-fill --hold releases Randomize inside Fill,
returns to Home with Back and stores a session. Add --recall to restore
the earlier session instead. --history --via-fill --hold checks that
the same detour followed by a Home Save also preserves pending Redo.
"""
import struct
import sys
import boards
from unicorn.arm_const import UC_ARM_REG_SP
from vdev_jam import device, link_symbol, main, midi
from vdev_midifx import BTN_SHIFT, BTN_BACK, BTN_BOT


def run(ppf, work):
    via = '--via-fill' in sys.argv
    history = '--history' in sys.argv
    no_turn = '--held-touch' in sys.argv and '--no-turn' in sys.argv
    if via and (history == no_turn or '--held-back' in sys.argv):
        raise ValueError('Use --via-fill with --history or --held-touch --no-turn')
    if '--recall' in sys.argv and not (no_turn and via):
        raise ValueError('Use --recall with --held-touch --no-turn --via-fill')
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    rnd = d.ctrl + 0x160
    pairs = v.r32(d.sel + 4)

    row = 8 if '--midi' in sys.argv else 0
    if row:
        midi(d)
        s.knob(2, -40, after_ms=110)

    def shot(name):
        s.shot(str(work / (name + '.png')))
        chars = []
        for word, in struct.iter_unpack('<I', v.eve.last_dl):
            if word >> 24 == 0:
                break
            if word >> 30 == 2:
                chars.append(chr(word & 127))
        txt = ''.join(chars)
        print(name, txt, 'dose', hex(v.r32(rnd+48)), 'seed', v.r32(rnd+16), flush=True)
        return txt

    def grid():
        start = v.r32(d.sel + b.SEL_PVIEW) + b.BUF_STEP0
        return tuple(bytes(v.mu.mem_read(start + t * b.BUF_TRACK_STRIDE, 64 * b.BUF_STEP_SIZE))
                     for t in range(16))

    def notes():
        return tuple(d.param(row, i, 6) for i in range(4))

    def preview():
        v.w32((v.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        return tuple(v.call_fn(v.r32(v.r32(rnd)), rnd, d.step(row, i), 6, n)
                     for i, n in enumerate(notes()))

    def shift(btn):
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(80)
        s.tap(btn, hold_ms=55, after_ms=140)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(260)

    def save_then_shift(release_shift_first):
        first, last = (BTN_SHIFT, 4) if release_shift_first else (4, BTN_SHIFT)
        for key, edge in ((4, 0), (BTN_SHIFT, 0), (first, 1), (last, 1)):
            v.inputs.button(key, edge)
            s.run_ms(95)
        count = v.r32(pairs + 0x800)
        print('Save down first, Shift up first', release_shift_first, 'selected steps', count)
        assert count == 64

    def release_touch():
        if via:
            ui = v.r32(d.ctrl - b.APP_CTRL + b.APP_LISTENER + b.LISTENER_UI)
            s.tap(1, hold_ms=60, after_ms=215)  # Fill
            shot('fill-before-release')
            assert v.r32(ui + b.UI_CUR_SCREEN) == v.r32(ui + b.UI_FILL_SCREEN)
        if '--hold' in sys.argv:
            v.inputs.touch(9, 2)
            s.run_ms(120)
        v.inputs.touch(9, 1)
        s.run_ms(120)
        if via:
            assert v.r32(ui + b.UI_CUR_SCREEN) == v.r32(ui + b.UI_FILL_SCREEN)
            s.tap(BTN_BACK, hold_ms=53, after_ms=200)
            assert v.r32(ui + b.UI_CUR_SCREEN) != v.r32(ui + b.UI_FILL_SCREEN)
        knob = v.r32(d.ctrl + b.CTRL_KNOB)
        print('active knob after release', knob)
        assert knob == (9 if via else 1)

    def vary():
        s.pad(0, 19, hold_ms=55, after_ms=150)
        assert v.r32(pairs + 0x800) == 64
        s.touch(9, after_ms=160)
        s.tap(BTN_BOT, after_ms=110)
        s.knob(9, 40, after_ms=235)
        s.tap(0, after_ms=100)
        s.knob(9, 100, after_ms=220)

    # Enter the phrase using only front-panel events. Leave the pattern
    # page before establishing the reference for the Reset control.
    s.pad(0, 0, hold_ms=45, after_ms=140)
    if '--one' in sys.argv:
        before = grid()
        vary()
        msg = shot('one-pitch')
        assert not v.r32(rnd + 48) and 'RANDOMIZE0%' in msg and 'Need two pitches' in msg
        s.run_ms(1550)
        assert 'RANDOMIZE0%' in shot('one-pitch-clear') and before == grid()
        return not v.stopped
    for i in range(1, 4):
        s.knob(1, 2, after_ms=115)
        s.pad(0, i, hold_ms=45, after_ms=125)
    s.tap(BTN_BACK, after_ms=200)
    ref = notes()
    original = grid()
    print('base pitches', ref)
    assert len(set(ref)) >= 2
    if '--history' in sys.argv:
        shift(BTN_BACK)
        undone = grid()
        assert undone != original
        shot('previous-edit')
        s.pad(0, 19, hold_ms=55, after_ms=150)
        assert v.r32(pairs + 0x800) == 64
        s.touch(9, after_ms=160)
        s.tap(BTN_BOT, after_ms=110)
        s.knob(9, -60 if '--stock' in sys.argv else 60, after_ms=235)
        calls = []
        v.hook_addr(link_symbol(ppf, 'cfw_rnd_apply'), lambda cpu: calls.append(cpu.r32(rnd + 48)))
        control = '--control' in sys.argv
        stock = '--stock' in sys.argv
        if '--both-rows' in sys.argv:
            assert not stock and not control
            ui = v.r32(d.ctrl - b.APP_CTRL + b.APP_LISTENER + b.LISTENER_UI)
            screen = v.r32(ui + b.UI_CUR_SCREEN)
            assert v.mu.mem_read(screen + b.PSCR_ACTIVE, 1)[0] == 1
            assert not v.r32(rnd + 48)
            s.tap(4, hold_ms=45, after_ms=200)
            assert 'Vary 0% - No edit' in shot('type-zero')
            assert not calls and grid() == undone
            save_then_shift(True)
            assert not calls and grid() == undone
            if '--chord' in sys.argv:
                seed = v.r32(rnd + 16)
                # The amount is zero. A complete Run chord inside a
                # refused Save must neither arm Run nor erase Redo.
                v.inputs.button(4, 0)
                for key in (BTN_BOT, 0):
                    s.run_ms(32)
                    v.inputs.button(key, 0)
                s.run_ms(32)
                v.inputs.encoder(1)
                for key in (0, BTN_BOT, 4):
                    s.run_ms(32)
                    v.inputs.button(key, 1)
                s.run_ms(110)
                state = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
                assert state and v.mu.mem_read(state + 2094, 1)[0] != 3
                assert not calls and grid() == undone
                # Save owns its own release. The click still edits Amount.
                assert 'RANDOMIZE1%' in shot('after-click') and v.r32(rnd + 16) == seed
                v.inputs.encoder(-1)
                s.run_ms(1600)
                cleared = shot('after-return')
                assert 'RANDOMIZE0%' in cleared and v.r32(rnd + 16) == seed
                assert 'Vary 0% - No edit' not in cleared
                assert not calls and grid() == undone
        s.tap(0, after_ms=130)
        text = shot('before-zero')
        assert 'RANDOMIZE0%' in text and ('Vary' not in text) == ('--stock' in sys.argv)
        if '--empty' in sys.argv:
            assert not stock and not control
            s.knob(9, 1, after_ms=180)
            for i in range(2):
                s.tap(4, hold_ms=45, after_ms=200)
                assert 'Vary no edit' in shot('empty-redo-' + str(i))
                assert not calls and grid() == undone
        elif not control:
            if '--shift-during' in sys.argv or '--both-rows' in sys.argv:
                save_then_shift(False)
            elif '--shift-inside' in sys.argv:
                save_then_shift(True)
            else:
                s.tap(4, hold_ms=45, after_ms=220)
            msg = shot('zero')
            if not stock:
                assert 'Vary 0% - No edit' in msg and 'Randomization applied' not in msg
        assert calls == ([0] if stock and not control else []), calls
        assert grid() == undone
        home = '--home-active' in sys.argv
        if home:
            s.knob(9, 100, after_ms=210)
            assert v.r32(rnd + 48) == 0x3f800000 and 'Vary' in shot('before-back')
        held = '--held-back' in sys.argv
        if held or via:
            assert not home and not stock and not control
            s.knob(9, 100, after_ms=175)
            assert v.r32(rnd + 48) == 0x3f800000 and 'Vary' in shot('hold-preview')
            seed = v.r32(rnd + 16)
            v.inputs.touch(9, 0)
            s.run_ms(65)
        s.tap(BTN_BACK, after_ms=210)
        if via:
            release_touch()
            assert 'RANDOMIZE' not in shot('released-home') and not v.r32(rnd + 48)
            s.tap(4, hold_ms=45, after_ms=210)
            assert 'Session saved' in shot('hold-session') and not calls and grid() == undone
            assert v.r32(pairs + 0x800) == 64 and v.r32(rnd + 16) == seed
        if held:
            assert 'RANDOMIZE' not in shot('hold-home') and not v.r32(rnd + 48)
            s.tap(4, hold_ms=45, after_ms=125)
            assert 'Release Randomize' in shot('hold-refused') and not calls and grid() == undone
            if '--shift-hold' in sys.argv:
                s.run_ms(1650)
                assert 'Release Randomize' not in shot('hold-cleared')
                shift(4)
                assert 'Release Randomize' in shot('refused-shift') and not calls and grid() == undone
                assert v.r32(pairs + 0x800) == 64
            v.inputs.touch(9, 2)
            s.run_ms(1650)
            assert 'Release Randomize' not in shot('after-hold')
            v.inputs.button(4, 0)
            s.run_ms(125)
            assert 'Release Randomize' in shot('hold-refused-again') and not calls
            v.inputs.touch(9, 1)
            s.run_ms(65)
            for edge in (2, 1):
                v.inputs.button(4, edge)
                s.run_ms(100)
            assert not calls and grid() == undone and v.r32(pairs + 0x800) == 64
            assert 'Session saved' not in shot('hold-released') and not v.r32(rnd + 48)
            s.tap(4, hold_ms=45, after_ms=210)
            assert 'Session saved' in shot('hold-session') and not calls and grid() == undone
            assert not v.r32(rnd + 48) and v.r32(rnd + 16) == seed
        if home:
            assert not v.r32(rnd + 48) and 'RANDOMIZE' not in shot('active-home')
            s.tap(4, hold_ms=50, after_ms=220)
            assert 'Session saved' in shot('session-home') and not calls and grid() == undone
        if '--reopen' in sys.argv:
            assert not home and not stock and not control
            for press in (True, False):
                s.run_ms(1650)  # let the previous refusal or session toast expire
                cleared = shot('before-contact-' + str(press))
                assert 'Session saved' not in cleared and 'Vary 0% - No edit' not in cleared
                s.touch(9, after_ms=165)
                assert not v.r32(rnd + 48) and 'RANDOMIZE0%' in shot('reopened-' + str(press))
                if press:
                    s.tap(4, hold_ms=50, after_ms=180)
                    assert 'Vary 0% - No edit' in shot('reopen-zero')
                s.tap(BTN_BACK, after_ms=175)
                s.tap(4, hold_ms=50, after_ms=195)
                assert 'Session saved' in shot('reopen-saved-' + str(press))
                assert not calls and grid() == undone and v.r32(pairs + 0x800) == 64
        shift(9)
        shot('redo-previous')
        print('Redo restored previous edit', grid() == original, 'still undone', grid() == undone)
        # A stock zero-dose Save still invalidates Redo. Vary leaves the
        # previous edit available, as in the control that skipped Save.
        assert grid() == (undone if stock and not control else original)
        return not v.stopped

    if not any(flag in sys.argv for flag in ('--race', '--empty', '--zero')):
        s.tap(4, hold_ms=45, after_ms=220)
        assert 'Session saved' in shot('bookmark')
        assert grid() == original
        if '--recall' in sys.argv:
            bookmarked = original
            s.pad(0, 6, hold_ms=47, after_ms=165)
            original = grid()
            assert original != bookmarked and ref == notes()
    vary()
    msg = shot('vary')
    seed = v.r32(rnd + 16)
    assert 'Vary' in msg and '100%' in msg and grid() == original
    heard = preview()
    assert heard != ref
    if '--held-touch' in sys.argv:
        calls = []
        v.hook_addr(link_symbol(ppf, 'cfw_rnd_apply'), lambda cpu: calls.append(cpu.r32(rnd + 48)))
        v.inputs.touch(9, 0)
        s.run_ms(95)
        assert 'RANDOMIZE100%' in shot('touch-down') and not calls
        s.tap(BTN_BACK, hold_ms=42, after_ms=165)
        assert 'RANDOMIZE' not in shot('touch-home') and not v.r32(rnd + 48)
        assert grid() == original and preview() == ref and not calls
        if '--no-turn' in sys.argv:
            release_touch()
            released = shot('released-home')
            assert 'RANDOMIZE' not in released and 'Session saved' not in released
            if '--recall' in sys.argv:
                assert grid() == original
                shift(4)
                assert 'Session recalled' in shot('released-recalled') and not calls
                assert not v.r32(rnd + 48) and grid() == bookmarked
                print('PASS Back, release in Fill, Shift + Save recalled the original session')
                return not v.stopped
            s.tap(4, hold_ms=42, after_ms=220)
            assert 'Session saved' in shot('released-saved') and not calls
            assert not v.r32(rnd + 48) and v.r32(rnd + 16) == seed
            assert v.r32(pairs + 0x800) == 64 and grid() == original
            print('PASS Back while touching Randomize, release, Session saved')
            return not v.stopped
        s.knob(9, 100, after_ms=135)
        shot('touch-turn')
        v.inputs.touch(9, 1)
        s.run_ms(120)
        text = shot('touch-up')
        now = preview()
        assert grid() == original and v.r32(rnd + 16) == seed
        print('released', text, 'grid', grid() == original, 'preview', now, 'heard', heard, flush=True)
        s.tap(4, hold_ms=42, after_ms=220)
        saved = shot('touch-saved')
        print('Save', calls, notes(), flush=True)
        assert 'RANDOMIZE100%' in text and 'Vary' in text and now == heard
        assert 'Randomization applied' in saved and calls == [0x3f800000]
        assert notes() == heard and not v.r32(rnd + 48)
        written = grid()
        s.tap(BTN_BACK, after_ms=160)
        shift(BTN_BACK)
        assert grid() == original
        shift(9)
        assert grid() == written and calls == [0x3f800000]
        print('PASS Back while touching Randomize, turn, release, Save, Undo and Redo')
        return not v.stopped
    if '--home-active' in sys.argv or '--save-first' in sys.argv:
        calls = []
        v.hook_addr(link_symbol(ppf, 'cfw_rnd_apply'), lambda cpu: calls.append(cpu.r32(rnd + 48)))
        if '--home-active' in sys.argv:
            s.tap(BTN_BACK, after_ms=210)
            assert 'RANDOMIZE' not in shot('active-home') and not v.r32(rnd + 48)
            assert preview() == ref and v.r32(rnd + 16) == seed and grid() == original
            assert v.r32(pairs + 0x800) == 64
            s.tap(4, hold_ms=50, after_ms=220)
            assert 'Session saved' in shot('session-home') and not calls and grid() == original
            s.touch(9, after_ms=160)
            s.tap(0, after_ms=100)
            s.knob(9, 100, after_ms=220)
            assert preview() == heard and v.r32(rnd + 16) == seed
            print('PASS Back stopped Vary, Home Save stored the session, dose restored the draw')
            return not v.stopped
        else:
            v.inputs.button(4, 0)
            s.run_ms(90)
            print('Save before Shift', calls, notes(), heard)
            assert calls == [0x3f800000] and notes() == heard
            v.inputs.button(BTN_SHIFT, 0)
            s.run_ms(75)
            v.inputs.button(4, 1)
            s.run_ms(90)
            v.inputs.button(BTN_SHIFT, 1)
            s.run_ms(210)
        text = shot('active-written')
        print('apply calls', calls, 'written', notes(), 'expected', heard)
        assert calls == [0x3f800000] and 'Session saved' not in text
        assert notes() == heard and grid() != original and not v.r32(rnd + 48)
        if '--save-first' in sys.argv:
            s.tap(BTN_BACK, after_ms=205)
        shift(BTN_BACK)
        assert grid() == original
        shift(9)
        assert notes() == heard
        print('PASS active Save committed Vary once, Undo and Redo matched')
        return not v.stopped
    if '--home' in sys.argv or '--shift' in sys.argv:
        calls = []
        v.hook_addr(link_symbol(ppf, 'cfw_rnd_apply'), lambda cpu: calls.append(cpu.r32(rnd + 48)))
        if '--home' in sys.argv:
            s.knob(9, -100, after_ms=210)
            s.tap(BTN_BACK, after_ms=210)
            shot('home-before')
            s.tap(4, hold_ms=50, after_ms=220)
            text = shot('home-after')
            assert 'Session saved' in text and not v.r32(rnd + 48)
            assert not calls
        else:
            v.inputs.button(BTN_SHIFT, 0)
            s.run_ms(90)
            v.inputs.button(4, 0)
            s.run_ms(75)
            first, last = (BTN_SHIFT, 4) if '--reverse' in sys.argv else (4, BTN_SHIFT)
            v.inputs.button(first, 1)
            s.run_ms(90)
            v.inputs.button(last, 1)
            s.run_ms(210)
            shot('after-both')
            assert not calls and v.r32(rnd+16) != seed and v.r32(pairs + 0x800) == 64
        print('apply calls', calls, 'selection', v.r32(pairs + 0x800))
        assert grid() == original
        return not v.stopped

    if '--empty' in sys.argv or '--zero' in sys.argv:
        calls = []
        v.hook_addr(link_symbol(ppf, 'cfw_rnd_apply'), lambda cpu: calls.append(cpu.r32(rnd + 48)))
        writes = []
        v.hook_addr(d.vfn(d.step(row, 0), 16) & ~1, lambda cpu: writes.append(True))
        s.knob(9, -100, after_ms=165)
        zero = '--zero' in sys.argv
        if not zero:
            s.knob(9, 1, after_ms=195)
        dose = v.r32(rnd + 48)
        print('rounded zero' if zero else 'one percent', hex(dose))
        assert preview() == ref
        for press in range(2):
            s.tap(4, hold_ms=45, after_ms=200)
            text = shot('save-neutral-' + str(press))
            assert ('RANDOMIZE0%' if zero else 'RANDOMIZE1%') in text
            assert ('Vary 0% - No edit' if zero else 'Vary no edit') in text
            assert 'No Redo' not in text and 'Randomization applied' not in text and not calls
            assert not writes and grid() == original
            assert v.r32(rnd + 48) == dose and v.r32(rnd + 16) == seed
        s.knob(9, 100, after_ms=225)
        assert preview() == heard
        s.tap(4, hold_ms=45, after_ms=200)
        assert writes and notes() == heard
        s.tap(BTN_BACK, after_ms=210)
        shift(BTN_BACK)
        assert grid() == original
        shift(9)
        assert notes() == heard
        print('PASS two neutral Saves, same draw at 100%, print, Undo and Redo')
        return not v.stopped

    if '--race' in sys.argv:
        # Force a different selection *at* dispatch of the physical button,
        # after publication. This does not claim normal knob timing can do so.
        calls = []

        def switch(cpu):
            calls.append(cpu.r32(pairs + 0x800))
            if len(calls) == 1:
                cpu.w32(pairs + 0x800, 63)

        v.hook_addr(link_symbol(ppf, 'cfw_rnd_apply'), switch)
        s.tap(4, hold_ms=45, after_ms=180)
        text = shot('refused')
        print('injected', calls, 'grid unchanged', original == grid())
        assert calls == [64] and grid() == original
        assert not v.r32(rnd+48) and v.r32(rnd+16) == seed
        assert 'Source changed' in text and 'RANDOMIZE0%' in text
        s.tap(4, hold_ms=45, after_ms=200)
        text = shot('second-save')
        assert calls == [64]
        assert 'RANDOMIZE0%' in text and 'Vary 0% - No edit' in text and 'Randomization applied' not in text
        assert v.r32(rnd+16) == seed and not v.r32(rnd+48) and grid() == original
        v.w32(pairs + 0x800, 64)
        s.knob(9, 1, after_ms=200)
        assert 'RANDOMIZE1%' in shot('one-click')
        s.knob(9, 99, after_ms=220)
        print('restored', heard, preview())
        assert preview() == heard and grid() == original and v.r32(rnd+16) == seed
        s.knob(9, -100, after_ms=165)
        s.tap(BTN_BACK, after_ms=205)
        # Stock records Randomize before dispatch. Count empty entries
        # and verify that the preceding edit remains reachable.
        for n in range(1, 5):
            shift(BTN_BACK)
            shot('undo-' + str(n))
            if grid() != original:
                break
        print('Undo count to previous edit', n)
        assert n == 2 and grid() != original
        for i in range(n):
            shift(9)
            shot('redo-' + str(i+1))
            assert grid() == original
        print('PASS two refusals, previous edit and both Redo operations')
        return not v.stopped

    s.tap(4, hold_ms=45, after_ms=230)
    shot('printed')
    printed = grid()
    print('written pitches', notes())
    assert notes() != ref and printed != original
    s.tap(BTN_BACK, after_ms=210)
    # Back releases Randomize. Compare with an explicit Note touch.
    if '--wait' in sys.argv:
        s.run_ms(2500)
    if '--note' in sys.argv or '--clear' in sys.argv:
        s.touch(1, after_ms=180)
        s.tap(BTN_BACK, after_ms=215)
    if '--clear' in sys.argv:
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(100)
        v.inputs.button(BTN_SHIFT, 1)
        s.run_ms(245)
    assert grid() == printed
    print('selection before reset', v.r32(pairs + 0x800))
    shot('home')
    shift(4)
    text = shot('reset')
    reset = grid()
    print('after Shift + Save', notes(), 'original', reset == original, 'printed', reset == printed)
    assert 'Session recalled' in text and reset == original
    return not v.stopped


if __name__ == '__main__':
    main(run)
