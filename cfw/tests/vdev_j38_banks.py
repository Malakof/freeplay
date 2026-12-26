#!/usr/bin/env python3
"""Characterise CC bank collisions in a disposable, already booted virtual project.

Use a profile-matched VPLAY_DIR with sd.img and the matching *.boot.snap.
The test calls real listener methods and audio callbacks directly, without
wall-clock scheduling. It requires the observed stock remaps as controls.
"""
from contextlib import closing
from hashlib import sha256
import os
from pathlib import Path
import shutil
import struct
import tempfile

from unicorn import UC_HOOK_MEM_WRITE, arm_const as arm
import boards
import hle
import pyfat
from vdev_jam import link_symbol, main
from vdev_mod import MIDI_ROW
from vdev_slice import Device


# Project slots run Cutoff, Resonance, Attack, Decay, Reverb, Delay, Drive, Bit Depth.
SLOT_KEYS = (2, 3, 13, 14, 8, 7, 5, 4)
ORIGINAL = bytes(range(32, 40))
SECOND = bytes(range(48, 56))
USB = bytes(range(80, 88))
BANKS = (bytes(range(64, 72)), ORIGINAL[1:] + ORIGINAL[:1], bytes([93, 93] + [255] * 6), ORIGINAL)
DEVICES = {8: 0, 9: 0, 10: 1, 11: 16}
STORE = '/Projects/cfwCC'


def exercise(d, ppf):
    v = d.vp
    b = boards.of(v)
    app = v.profile['app']
    base = v.r32(app + b.APP_PATMGR + b.PM_PROJECT) + b.PROJ_CC
    mute = v.r32(app + b.APP_CTRL + b.CTRL_STEP_MODE) + b.MODE_MUTE
    seq = v.r32(app + b.APP_SEQ_PTR)
    sent, locks, actions = [], [], []

    # As in test_j19_midi_uart.py, K66 needs the pending UART IRQs
    # serviced between blocks. Check actual emulated Jack bytes there.
    k66 = b.profile == 'play-1.6.0-k66'
    tx, wire = bytearray(), bytearray()
    v.service_irqs()
    if k66:
        uart4 = 0x400ea007
        v.mu.hook_add(UC_HOOK_MEM_WRITE, lambda mu, access, addr, size, val, ud: tx.append(val & 255),
                      begin=uart4, end=uart4)

    def hear(cpu, port):
        msg = bytes(cpu.mu.mem_read(cpu.mu.reg_read(arm.UC_ARM_REG_R1), 8))
        sent.append((port, msg[4], msg[0], msg[6], msg[7]))
        if k66 and port == 'jack':
            wire.extend(({4: 0x90, 5: 0x80, 6: 0xb0}[msg[0]] | msg[4], msg[6], msg[7]))

    for port in ('jack', 'usb'):
        v.hook_addr(b.code('fw_midi_' + port), lambda cpu, p=port: hear(cpu, p))
    for name in ('inv_preview', 'inv_load'):
        v.hook_addr(link_symbol(ppf, name), lambda cpu, n=name:
                    actions.append((n, cpu.r32(cpu.mu.reg_read(arm.UC_ARM_REG_R0)))))
    v.hook_addr(link_symbol(ppf, 'cfw_mod_lock'), lambda cpu: locks.append(
        (cpu.mu.reg_read(arm.UC_ARM_REG_R0), cpu.mu.reg_read(arm.UC_ARM_REG_R1))))
    v.mu.ctl_flush_tb()
    hle.enable_audio(v)
    block = v.irq_handlers[v.profile.get('audio_irq', 0)]

    def event(slot, x, y):
        listener = v.inputs.listener
        v.call_fn(d.vfn(listener, 4 * v.inputs.slots[slot]), listener, x, y, 0)
        assert not v.stopped, v.stopped

    def tap(key, slot='button'):
        for up in (0, 1):
            event(slot, key, up)

    def advance(count):
        for _ in range(count):
            block(v)
            v.service_irqs()
            assert not v.stopped, v.stopped
        assert tx == wire, (len(tx), len(wire), tx[-12:], wire[-12:])
        assert not v.stopped, v.stopped

    def select(track):
        tap((track - 8) * 20 + 19, 'pad')
        advance(12)
        assert not sent and not locks, (locks, sent)

    def turn(n):
        event('encoder', 0, n)

    def snapshot():
        return {t: bytes(v.mu.mem_read(st, b.BUF_STEP_SIZE)) for t, st in steps.items()}

    def table():
        return bytes(v.mu.mem_read(base, 256))

    event('button', b.BTN_SHIFT, 0)
    tap(2)
    event('button', b.BTN_SHIFT, 1)
    assert v.mu.mem_read(d.sel + b.SEL_SYNTH_BANK, 1)[0] == 1
    for ch, row in ((0, ORIGINAL), (1, SECOND), (16, USB)):
        v.mu.mem_write(base + ch * 8, row)
    initial = table()
    steps = {t: d.step(t, 0) for t in DEVICES}
    values = {t: list(range(24 + (t - 8) * 16, 32 + (t - 8) * 16)) for t in steps}
    for t, st in steps.items():
        v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
        fields = [(0, 80), (1, 12), (6, 60), (9, DEVICES[t]), (10, 0), (18, 0), (19, 0)]
        for key, x in fields + list(zip(SLOT_KEYS, values[t])):
            v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, key, x)
            assert d.param(t, 0, key) == x
        v.w32(st + b.STEP_MASK, v.r32(st + b.STEP_MASK) | b.MASK_CXTL)
        assert d.is_on(t, 0)
    original_steps = snapshot()
    latent = steps[9] + b.STEP_MASK
    v.w32(latent, v.r32(latent) & 0x7fffffff)
    assert not d.is_on(9, 0)

    def menu(index, preview=False):
        assert not d.menu_is_open() and not actions and not sent
        before, rows = snapshot(), table()
        for row in (MIDI_ROW[b.profile], 0, 0, 11 if preview else 9, index + int(preview)):
            tap(b.BTN_CLICK)
            assert d.menu_is_open()
            turn(-64)
            if row:
                turn(row)
        tap(b.BTN_CLICK)
        assert actions == [('inv_preview' if preview else 'inv_load', index)], actions
        actions.clear()
        for _ in range(6):
            if not d.menu_is_open():
                break
            tap(b.BTN_BACK)
        advance(12)
        assert not d.menu_is_open() and not sent and not locks, (locks, sent)
        resolved = bytes(n if n < 128 else rows[i] for i, n in enumerate(BANKS[index]))
        assert table() == (rows if preview else resolved + rows[8:])
        assert before == snapshot()
        print('Preview' if preview else 'Load', index + 1, list(table()[:8]), 'silent')

    def expected(t, row):
        dev = DEVICES[t]
        mapping = {0: row, 1: SECOND, 16: USB}[dev]
        return [('usb' if dev >= 16 else 'jack', dev % 16, 6, cc, value)
                for cc, value in zip(mapping, values[t])]

    def play(label, row, active, muted):
        assert not sent and not locks
        assert table() == row + initial[8:]
        before = snapshot()
        assert v.r32(mute) == (256 if muted else 0)
        # Play+ can defer the first active block until callback eight.
        tap(b.BTN_PLAY)
        advance(12)
        assert v.call_fn(d.vfn(seq, b.SEQ_VT_PLAYING), seq) & 255
        live = [t for t in steps if t != 9 or active]
        assert sorted(locks) == [(t, steps[t]) for t in live], locks
        want = [m for t in live for m in expected(t, row)]
        print(label, 'muted', muted, 'port/channel/type/CC/value', sent)
        assert sorted(sent) == sorted(want), (sent, want)
        sent.clear()
        locks.clear()
        tap(b.BTN_PLAY)
        advance(12)
        assert not v.call_fn(d.vfn(seq, b.SEQ_VT_PLAYING), seq) & 255
        # Isolate the stock transport's all-notes-off calls from bank changes.
        assert not locks and sorted(m[:4] for m in sent) == [
            (port, ch, 6, 123) for port in ('jack', 'usb') for ch in range(16)], sent
        sent.clear()
        assert before == snapshot() and table() == row + initial[8:]
        assert v.r32(mute) == (256 if muted else 0) and not v.stopped

    play('Original', ORIGINAL, False, False)
    tap(16, 'pad')
    menu(0, True)
    play('Preview', ORIGINAL, False, True)
    menu(0)
    play('Disjoint', BANKS[0], False, True)
    v.w32(latent, v.r32(latent) | 0x80000000)
    assert d.is_on(9, 0) and original_steps == snapshot()
    play('Reactivated', BANKS[0], True, True)
    menu(1)
    play('Rotation', BANKS[1], True, True)
    menu(2)
    play('Duplicate and skips', bytes([93, 93]) + BANKS[1][2:], True, True)
    menu(3)
    tap(16, 'pad')
    play('Restore', ORIGINAL, True, False)
    assert original_steps == snapshot()
    print('PASS Silent menus and intact steps, changed CC destinations, other channels stable')

    # Deselect the old track before selecting the next one.
    for t in (8, 10, 11):
        select(t)
        assert v.r32(d.sel + b.SEL_TRACKS) == 1 << t
        select(t)
        assert v.r32(d.sel + b.SEL_TRACKS) == 0
    assert original_steps == snapshot() and table() == initial
    print('PASS Separate track selection alone, silent and unchanged on Jack and USB')

    # Selection is additive. Model an attempted switch, then a single-track edit.
    for track, selected in ((8, {8}), (10, {8, 10}), (8, {10})):
        before = snapshot()
        select(track)
        assert before == snapshot() and table() == initial
        assert v.r32(d.sel + b.SEL_TRACKS) == sum(1 << t for t in selected)
        event('knob', 11, 1)
        assert not sent, sent
        for t in selected:
            values[t][0] += 1
        for t in steps:
            assert [d.param(t, 0, k) for k in SLOT_KEYS] == values[t]
            assert d.param(t, 0, 9) == DEVICES[t]
        assert {t for t in steps if before[t] != snapshot()[t]} == selected
        # A stopped knob edit can queue an audition. Keep it separate
        # from the Select gesture and the next Play.
        advance(24)
        print('Filter +1', sorted(selected), [x[0] for x in values.values()], 'audition', sent)
        if len(selected) == 1:
            t, = selected
            ch = DEVICES[t]
            assert locks == [(t, steps[t])]
            assert sorted(sent[:-2]) == sorted(2 * expected(t, ORIGINAL)), sent
            assert sent[-2:] == [('jack', ch, kind, 60, 80) for kind in (4, 5)], sent
        else:
            assert not locks and not sent, (locks, sent)
        locks.clear()
        sent.clear()
    select(10)
    assert v.r32(d.sel + b.SEL_TRACKS) == 0
    play('After manual edits', ORIGINAL, True, False)
    if k66:
        print('PASS K66 emulated UART4', len(tx), 'bytes', sha256(tx).hexdigest())
    print('PASS Separate channel edits and unsafe additive selection on the stopped grid')


def run(ppf, work):
    digest = sha256(Path(ppf).read_bytes()).hexdigest()
    snap = work / f'{Path(ppf).name}.{digest[:10]}.boot.snap'
    assert snap.is_file(), 'This test requires an existing matching boot snapshot.'
    users = struct.pack('<II', 0x43434631, 15) + b''.join(BANKS) + bytes(32)
    with tempfile.TemporaryDirectory(prefix='cc-banks-') as tmp:
        card = Path(tmp) / 'sd.img'
        shutil.copyfile(work / 'sd.img', card)
        with closing(pyfat.Fat32(card)) as fs:
            fs.write_file(STORE, users)
        os.environ['VPLAY_DIR'] = tmp
        d = Device(ppf, str(snap))
        try:
            print(d.vp.profile['name'], digest)
            exercise(d, ppf)
        finally:
            d.vp.card.f.close()
            os.environ['VPLAY_DIR'] = str(work)
        with closing(pyfat.Fat32(card)) as fs:
            assert fs.read_file(STORE) == users
    return True


if __name__ == '__main__':
    main(run)
