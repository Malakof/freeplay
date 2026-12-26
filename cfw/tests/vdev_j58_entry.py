#!/usr/bin/env python3
"""J58. Vary on real grid and Live Rec trigs using the panel on MIDI track 1.

Run with a clean virtual boot and private VPLAY_DIR for each profile.
No step setters, forced seed, transport shortcut or project files.
"""
import struct

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R3, UC_ARM_REG_SP
from vdev_jam import device, link_symbol, main, midi


def check_reset(screen):
    # A bare "0%" would also match 100%. Wait until the toast has gone.
    assert 'Source changed' not in screen and 'Vary' in screen and 'RANDOMIZE0%' in screen, screen


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    mode = v.r32(d.ctrl + b.CTRL_STEP_MODE)
    rnd = d.ctrl + b.CTRL_RND
    seq = link_symbol(ppf, 'cfw_seq_playing')
    affected = link_symbol(ppf, 'cfw_rnd_live')
    track, row, chord = 8, 0, 14
    keys, sent = [], []

    def tap(key, after=75):
        s.tap(key, hold_ms=35, after_ms=after)

    def knob(k, delta):
        s.knob(k, delta, after_ms=95)

    def rec():
        return v.mu.mem_read(mode + b.MODE_LIVE_REC, 1)[0]

    def playing():
        return v.call_fn(seq, v.profile['app'])

    def selection():
        return v.r32(d.sel + b.SEL_TRACKS) & 0xffff

    def frame():
        # Current display list, including reused header fragments. Looking for
        # "Live Rec" in the command history would also match the inactive key.
        chars = []
        for w, in struct.iter_unpack('<I', v.eve.last_dl):
            if w >> 24 == 0:  # DISPLAY. Older frames can survive beyond this.
                break
            if w >> 30 == 2:
                chars.append(chr(w & 127))
        return ''.join(chars)

    def grid():
        start = v.r32(d.sel + b.SEL_PVIEW) + b.BUF_STEP0
        return {(t, i): bytes(v.mu.mem_read(start + t*b.BUF_TRACK_STRIDE + i*b.BUF_STEP_SIZE, b.BUF_STEP_SIZE))
                for t in range(b.NUM_TRACKS) for i in range(b.NUM_STEPS)}

    def active():
        return {k for k, data in grid().items() if data[b.STEP_MASK + 3] & 128}

    def check(i, note, ch=0):
        st = d.step(track, i)
        mask = int.from_bytes(v.mu.mem_read(st + b.STEP_MASK, 4), 'little')
        assert mask & (1 << b.SP_NOTE) and mask & (1 << b.SP_CHORD) and not mask & b.MASK_CXTL
        values = tuple(d.param(track, i, k) for k in (b.SP_DEVICE, b.SP_NOTE, b.SP_CHORD))
        assert d.is_on(track, i) and note >= 12 and values == (0, note, ch), (i, note, values)

    def head():
        pv = v.r32(d.sel + b.SEL_PVIEW)
        return v.r32(pv + b.BUF_PLAYHEAD + track*b.BUF_TRACK_STRIDE)

    def key(cpu):
        keys.append((cpu.mu.reg_read(UC_ARM_REG_R1), cpu.mu.reg_read(UC_ARM_REG_R3), rec(), head()))

    def driver(cpu, port):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5):
            sent.append((port, m[4], m[6], int(m[0] == 4 and m[7] != 0)))

    def next_empty():
        # Stay clear of quantization boundaries. Check the actual playhead
        # at both keyboard events below, separately from the step written.
        prev = head()
        for _ in range(220):
            s.run_ms(5)
            i = head()
            if i != prev and (track, i) not in active():
                return i
            prev = i
        raise AssertionError('no free step')

    def strike(col, armed, ch=0):
        i = next_empty() if armed else None
        n = 36 + col
        before = grid()
        keys.clear()
        sent.clear()
        s.pad(7, col, hold_ms=45, after_ms=64)
        assert [x[:3] for x in keys] == [(n, 1, armed), (n, 0, armed)], keys
        for pitch in ([n, n+4, n+7] if ch else [n]):
            assert [x for x in sent if x[2] == pitch] == [('jack', 0, pitch, 1), ('jack', 0, pitch, 0)], sent
        assert selection() == 1 << track and rec() == armed
        changed = {k for k, data in grid().items() if data != before[k]}
        if not armed:
            assert not changed, changed
            return
        assert keys[0][3] == keys[1][3] == i, (keys, i)
        assert changed == {(track, i)} and not before[track, i][b.STEP_MASK + 3] & 128, changed
        check(i, n, ch)
        if not ch:
            notes[i] = n
        print('Live Rec head and only changed step', i, 'Note', n, 'Chord lock', ch, 'Jack 1', flush=True)
        return i

    def vary():
        before = grid()
        s.touch(9, hold_ms=55, after_ms=120)
        tap(b.BTN_BOT)
        knob(9, 40)
        tap(b.BTN_TOP)
        knob(9, 100)
        assert 'Vary' in frame() and '100%' in frame(), frame()
        first = d.step(track, 0)
        chosen = {i for i in range(b.NUM_STEPS)
                  if v.call_fn(affected, rnd, first + i*b.BUF_STEP_SIZE, b.SP_NOTE, 0)}
        assert chosen == set(notes), (chosen, notes)
        assert before == grid()
        return chosen

    v.hook_addr(b.code('fw_kb_note'), key)
    v.hook_addr(b.code('fw_midi_jack'), lambda cpu: driver(cpu, 'jack'))
    if b.profile.startswith('playplus'):
        v.hook_addr(b.code('fw_synth_in'), lambda cpu: driver(cpu, 'synth'))
    v.mu.ctl_flush_tb()
    midi(d)
    # Free Device entry before placing any trigs. Holding one trig would
    # only edit its own Device and could leave keyboard input on a synth.
    knob(2, -40)
    assert 'Jack Channel 1' in frame(), frame()
    s.pad(row, 0, hold_ms=35, after_ms=70)
    knob(1, 12)
    knob(7, 3)
    s.pad(row, chord, hold_ms=35, after_ms=70)
    knob(7, -3)
    knob(1, -10)
    s.pad(row, 1, hold_ms=35, after_ms=70)
    check(chord, 72, 3)
    notes = {0: 60, 1: 62}
    for i, n in notes.items():
        check(i, n)
    s.pad(row, b.SELECT_COL, hold_ms=35, after_ms=86)
    assert selection() == 1 << track
    tap(b.BTN_VIEW)
    tap(b.BTN_VIEW)
    hle.enable_audio(v)
    tap(b.BTN_PLAY, 142)
    assert playing() and not rec()
    tap(b.BTN_BACK, 95)  # close the Note knob view
    assert playing() and not rec() and 'REC' not in frame(), frame()
    s.shot(str(work / 'before-rec.png'))
    strike(2, 0)
    print('PASS Back closed Note, keyboard sent Jack events without recording', flush=True)
    tap(b.BTN_BACK, 95)  # arm from home
    assert playing() and rec() == 1 and 'REC' in frame(), frame()
    s.shot(str(work / 'live-rec.png'))
    strike(4, 1)
    strike(6, 1)

    # Live Rec can remain armed with the Randomize page up. A new source
    # pitch invalidates the plan without rewriting the newly recorded note.
    vary()
    assert playing() and rec() and 'REC' in frame(), frame()
    s.shot(str(work / 'armed-vary.png'))
    late = strike(9, 1)
    assert 'Source changed' in frame() and not v.r32(rnd + b.RND_AMOUNT), frame()
    assert not any(v.call_fn(affected, rnd, d.step(track, i), b.SP_NOTE, 0) for i in notes)
    s.shot(str(work / 'source-changed.png'))
    print('PASS Source changed, effective amount zero, display', frame(), flush=True)
    s.run_ms(1550)
    check(late, 45)
    s.shot(str(work / 'after-change.png'))
    reset_screen = frame()
    print('After 1550 ms', reset_screen, flush=True)
    tap(b.BTN_BACK)  # close Randomize
    assert playing() and rec()
    tap(b.BTN_BACK)  # disarm
    tap(b.BTN_PLAY)
    tap(b.BTN_VIEW)
    assert not playing() and not rec() and selection() == 1 << track

    # Change the free entry chord with no track selected. This must not
    # turn earlier notes into chords when entering the keyboard again.
    s.pad(row, b.SELECT_COL, hold_ms=35, after_ms=80)
    assert not selection()
    knob(7, 3)
    assert 'Major' in frame(), frame()
    s.shot(str(work / 'major.png'))
    s.pad(row, b.SELECT_COL, hold_ms=35, after_ms=80)
    tap(b.BTN_VIEW)
    tap(b.BTN_VIEW)
    tap(b.BTN_PLAY, 142)
    tap(b.BTN_BACK, 95)  # close Chord
    assert playing() and not rec()
    tap(b.BTN_BACK, 95)
    assert playing() and rec() and 'REC' in frame(), frame()
    major = strike(10, 1, 3)
    tap(b.BTN_BACK)
    tap(b.BTN_PLAY)
    tap(b.BTN_VIEW)
    assert not playing() and not rec() and selection() == 1 << track
    check(major, 46, 3)
    check(chord, 72, 3)
    for i, n in notes.items():
        check(i, n)
    stored = {i: d.param(track, i, b.SP_NOTE) for i in notes}
    assert len(stored) == 5 and stored == notes
    before = grid()
    chosen = vary()
    s.shot(str(work / 'entry-vary.png'))
    # The modulator's fifth argument is the stock action flag, here zero.
    proposal = {}
    for i, n in stored.items():
        st = d.step(track, i)
        v.w32((v.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        proposal[i] = v.call_fn(v.r32(v.r32(rnd)), rnd, st, b.SP_NOTE, n)
    assert set(proposal.values()) <= set(stored.values())
    assert before == grid()
    print('source', stored, 'eligible', sorted(chosen), 'preview', proposal, flush=True)
    tap(4, 210)  # Save
    assert not v.r32(rnd + b.RND_AMOUNT) and not v.stopped
    for (t, i), data in grid().items():
        old = before[t, i]
        if t == track and i in notes:
            check(i, proposal[i])
            assert sum(x != y for x, y in zip(old, data)) == int(notes[i] != proposal[i]), i
        else:
            assert data == old, (t, i)
    check(chord, 72, 3)
    check(major, 46, 3)
    print('PASS Vary Save matches preview, both grid and Live Rec Major untouched', flush=True)
    tap(b.BTN_BACK, 180)
    v.inputs.button(b.BTN_SHIFT, 0)
    s.run_ms(90)
    tap(b.BTN_BACK, 160)
    v.inputs.button(b.BTN_SHIFT, 1)
    s.run_ms(145)
    assert grid() == before and not v.stopped
    print('PASS Undo restored all 1024 step payloads', flush=True)
    # Check the earlier frame last so an outdated label does not hide a
    # regression in chord eligibility, Save or Undo on the same take.
    check_reset(reset_screen)
    print('PASS Randomize shows 0% after the recorded source changes')
    return True


if __name__ == '__main__':
    main(run)
