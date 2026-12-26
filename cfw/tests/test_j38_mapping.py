#!/usr/bin/env python3
"""Measure a factory preset against a lock-only step in a disposable virtual project."""
from unicorn.arm_const import UC_ARM_REG_R1
import boards
from vdev_jam import device, jack, main, midi
from vdev_mod import BTN_CLICK, BTN_BACK, MIDI_ROW
from vdev_midifx import BTN_PLAY, STOCK_HANDLER
import hle


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    proj = v.r32(v.profile['app'] + b.APP_PATMGR)
    table = proj + 0x201
    grid = v.r32(v.profile['app'] + b.APP_CTRL + b.CTRL_STEP_MODE)
    mute = grid + b.MODE_MUTE
    midi(d)
    jack(d, 0, 60)
    original = bytes(range(32, 40))
    factory = bytes([102, 103, 43, 44, 51, 47, 9, 106])
    v.mu.mem_write(table, original)
    neighbours = bytes(v.mu.mem_read(table + 8, 31 * 8))
    step = d.step(8, 0)
    for i, key in enumerate((8, 7, 5, 4, 2, 3, 13, 14)):
        v.call_fn(d.vfn(step, 0x10), step, key, 51 + i)
        assert d.param(8, 0, key) == 51 + i
    v.mu.mem_write(step + b.STEP_MASK + 3, bytes([v.mu.mem_read(step + b.STEP_MASK + 3, 1)[0] | (b.MASK_CXTL >> 24)]))
    locked = bytes(v.mu.mem_read(step, b.BUF_STEP_SIZE))
    assert d.is_on(8, 0)
    sent = []

    def output(cpu):
        pkt = bytes(cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8))
        if pkt[0] in (4, 5) or (pkt[0] == 6 and pkt[6] != 123):
            sent.append((pkt[0], pkt[4], pkt[6], pkt[7]))

    v.hook_addr(STOCK_HANDLER, output)
    hle.enable_audio(v)

    def play(label, mapping, muted=False):
        if bool(v.r32(mute) & 256) != muted:
            s.pad(0, 16, hold_ms=50, after_ms=150)
        assert v.r32(mute) == (256 if muted else 0)
        sent.clear()
        s.tap(BTN_PLAY, hold_ms=35, after_ms=175)
        s.tap(BTN_PLAY, hold_ms=35, after_ms=155)
        print(label, 'muted', muted, 'Jack', sent, flush=True)
        assert v.r32(mute) == (256 if muted else 0)
        assert bytes(v.mu.mem_read(table, 8)) == mapping
        assert bytes(v.mu.mem_read(step, b.BUF_STEP_SIZE)) == locked
        assert bytes(v.mu.mem_read(table + 8, 31 * 8)) == neighbours
        assert len(sent) == 8 and all(kind == 6 and ch == 0 for kind, ch, _, _ in sent), sent
        assert sorted(cc for _, _, cc, _ in sent) == sorted(mapping), sent
        return sorted((value, mapping.index(cc)) for _, _, cc, value in sent)

    baseline = play('original', original)
    muted_before = play('original', original, True)
    sent.clear()
    s.tap(BTN_CLICK, after_ms=360)
    s.turn(-64, after_ms=170)
    s.turn(MIDI_ROW[v.profile['name']], after_ms=170)
    s.tap(BTN_CLICK, after_ms=320)
    s.turn(-64, after_ms=170)
    s.tap(BTN_CLICK, after_ms=320)
    s.turn(-64, after_ms=170)
    s.tap(BTN_CLICK, after_ms=320)
    s.turn(-64, after_ms=170)
    s.turn(9, after_ms=170)
    s.tap(BTN_CLICK, after_ms=360)
    s.turn(15, after_ms=170)
    s.tap(BTN_CLICK, after_ms=320)
    print('factory selection', list(v.mu.mem_read(table, 8)), 'messages', sent, flush=True)
    assert bytes(v.mu.mem_read(table, 8)) == factory
    assert v.r32(mute) == 256
    for _ in range(6):
        if not d.menu_is_open():
            break
        s.tap(BTN_BACK, after_ms=210)
    assert not d.menu_is_open() and not sent
    assert play('factory', factory, True) == muted_before
    assert play('factory', factory) == baseline
    # Return the private fixture to the original table directly. This checks
    # the effect of the eight bytes, not a menu restore command.
    v.mu.mem_write(table, original)
    assert play('restored', original) == baseline
    print('PASS eight CCs remapped, lock bytes unchanged, direct restore, muted messages', len(muted_before))
    return True


if __name__ == '__main__':
    main(run)
