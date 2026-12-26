#!/usr/bin/env python3
"""Real panel P-Lock, Chance Action, controller and Jack output, in a clean VM.

Run with a clean private VPLAY_DIR, VPLAY_PROFILE and a release PPF.
Default case uses the panel exclusively. --long sets only the initial gate
to span both controls. No imported projects or audio capture.
"""
import struct
import sys

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_jam import main, device, midi, link_symbol
from vdev_slice import BTN_MENU


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    hle.enable_audio(v)
    midi(d)
    s.knob(2, -40, after_ms=78)  # Free Device = Jack, channel 1
    s.pad(0, 0, hold_ms=27, after_ms=61)
    sustained = '--long' in sys.argv
    if sustained:
        first = d.step(8, 0)
        v.call_fn(d.vfn(first, 16), first, 1, 200)
        assert d.param(8, 0, 1) == 200
    steps = {d.step(8, i): i for i in range(3)}
    assert len(steps) == 3
    source = d.step(8, 2)
    events = []
    calls = []

    def frame(name):
        s.shot(str(work / (name + '.png')))
        chars = []
        for word, in struct.iter_unpack('<I', v.eve.last_dl):
            if word >> 24 == 0:
                break
            if word >> 30 == 2:
                chars.append(chr(word & 127))
        txt = ''.join(chars)
        print(name, txt, flush=True)
        return txt

    def tap(key):
        s.tap(key, hold_ms=27, after_ms=48)

    def hold(i):
        v.inputs.pad(0, i, 0)
        s.run_ms(40)

    def lift(i):
        v.inputs.pad(0, i, 1)
        s.run_ms(62)

    def action(delta, name):
        s.touch(4, hold_ms=27, after_ms=64)
        tap(b.BTN_BOT)
        s.knob(4, delta, after_ms=84)
        txt = frame(name)
        assert 'ACTION 1' in txt and 'CHANCE 1' in txt

    def stored():
        return bytes(v.mu.mem_read(source, b.BUF_STEP_SIZE))

    def verify(i, a, locked):
        step = d.step(8, i)
        m = int.from_bytes(v.mu.mem_read(step + b.STEP_MASK, 4), 'little')
        assert steps[step] == i and m & (1 << b.SP_CHANCE) and m & (1 << b.SP_ACTION)
        assert bool(m & b.MASK_CXTL) == locked and d.is_on(8, i) and not d.menu_is_open()
        values = tuple(d.param(8, i, k) for k in (b.SP_DEVICE, b.SP_NOTE, b.SP_CHANCE, b.SP_ACTION, b.SP_FILTER))
        print('Step', i + 1, hex(m), values, flush=True)
        assert values == (0, 60 + i * 3, 0, a, 7 * i)

    def jack(cpu):
        packet = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if packet[0] in (4, 5, 6) and (packet[0] != 6 or packet[6] != 123):
            events.append((cpu.audio_blocks, packet[0], packet[4], packet[6], packet[7]))

    def watch(cpu, tag):
        st, k = cpu.mu.reg_read(UC_ARM_REG_R0), cpu.mu.reg_read(UC_ARM_REG_R1)
        if tag == 'lock':
            st, k = k, st
        if st in steps and (tag != 'read' or k in (b.SP_CHANCE, b.SP_ACTION, b.SP_NOTE)):
            calls.append((cpu.audio_blocks, steps[st], tag, k))

    def play(label):
        before = stored()
        s.run_ms(135)  # drain any held-pad audition before transport
        print(label, 'before Play', v.audio_blocks, 'calls', calls, 'Jack', events, flush=True)
        events.clear()
        calls.clear()
        s.tap(b.BTN_PLAY, hold_ms=30, after_ms=398)
        s.tap(b.BTN_PLAY, hold_ms=30, after_ms=68)
        print(label, 'calls', calls, 'Jack', events, flush=True)
        assert not v.stopped and stored() == before and not d.menu_is_open()
        assert all(m[2] == 0 for m in events)
        notes = [m[3] for m in events if m[1] == 4 and m[4]]
        offs = [m[3] for m in events if m[1] == 5 or m[1] == 4 and not m[4]]
        controls = [m[3:] for m in events if m[1] == 6]
        locks = [(i, k) for _, i, name, k in calls if name == 'lock']
        reads = [i for _, i, name, k in calls if name == 'read' and k == b.SP_NOTE]
        actions = [(i, k) for _, i, name, k in calls if name == 'action']
        assert sorted(notes) == sorted(offs) and notes[0] == 60 and reads[0] == 0, (notes, offs)
        if sustained:
            # The first controller change and the second must both reach a held voice.
            end = next(t for t, k, _, n, x in events if n == 60 and (k == 5 or k == 4 and not x))
            assert all(t < end for t, k, _, _, _ in events if k == 6), events
        print(label, 'notes', notes, 'offs', offs, 'CC', controls, 'locks', locks, 'Note reads', reads, 'actions', actions, flush=True)
        return notes, controls, locks, reads, actions

    for tag, fn in (('read', 'cfw_seq_param'), ('lock', 'cfw_mod_lock'), ('action', 'cfw_chance_act')):
        v.hook_addr(link_symbol(ppf, fn) & ~1, lambda cpu, t=tag: watch(cpu, t))
    v.hook_addr(b.code('fw_midi_jack'), jack)
    v.mu.ctl_flush_tb()
    tap(b.BTN_BACK)
    for i in (1, 2):
        hold(i)
        s.knob(1, i * 3, after_ms=56)
        s.knob(11, i * 7, after_ms=48)
        if i == 2:
            action(1, 'random-note')
        tap(BTN_MENU)
        lift(i)
        verify(i, i - 1, True)
        tap(b.BTN_BACK)
    assert 'P-Lock added' in frame('added')
    locked = stored()
    original = play('Rnd Note locked')

    hold(2)
    action(-1, 'play-step')
    lift(2)
    verify(2, 0, True)
    tap(b.BTN_BACK)
    plain = play('Play Step locked')

    hold(2)
    action(1, 'restored')
    tap(BTN_MENU)
    lift(2)
    verify(2, 1, False)
    tap(b.BTN_BACK)
    assert 'P-Lock off' in frame('off')
    released = stored()
    assert int.from_bytes(locked, 'little') ^ int.from_bytes(released, 'little') == b.MASK_CXTL << (8 * b.STEP_MASK)
    unmarked = play('Rnd Note ordinary')
    expected_cc = [(74, 7), (74, 14)]
    assert plain[:4] == ([60], expected_cc, [(1, 8), (2, 8)], [0])
    assert (2, 0) in plain[4]
    assert len(unmarked[0]) == 2 and unmarked[1:4] == (expected_cc, [(1, 8)], [0, 2])
    assert (2, 1) in unmarked[4]
    print('PASS ordinary Rnd Note, both controllers, P-Lock off, Play Step workaround', flush=True)
    assert (2, 1) in original[4]
    assert original[:4] == plain[:4], original
    print('PASS Lock-only Rnd Note has no Note read, no attack, no duplicate CC', flush=True)
    return True


if __name__ == '__main__':
    main(run)
