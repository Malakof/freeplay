#!/usr/bin/env python3
"""J38. Exercise Send CC on a virtual Jack channel, with the original driver."""

from contextlib import closing
import os
from pathlib import Path
import shutil
import tempfile
import pyfat
import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_jam import device, link_symbol, main
from vdev_midifx import BTN_BACK, BTN_CLICK, BTN_PLAY, STOCK_HANDLER
from vdev_mod import MIDI_ROW
from vdev_j38_preview import FILE, USERS
from vdev_options import _submenu, SUB_CURSOR, row_index


def select(d, label):
    wanted = row_index(d, label)
    sub = _submenu(d)
    delta = wanted - d.vp.r32(sub + SUB_CURSOR)
    if delta:
        d.s.turn(delta, after_ms=140)
    assert d.vp.r32(sub + SUB_CURSOR) == wanted


def record(d):
    sent = []

    def output(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5, 6):
            sent.append((pkt[0], pkt[4], pkt[6], pkt[7]))

    d.vp.hook_addr(STOCK_HANDLER, output)
    hle.enable_audio(d.vp)
    return sent


def step_on(d, col, velocity, pitch):
    b = boards.of(d.vp)
    step = d.step(8, col)
    d.vp.call_fn(d.vfn(step, b.STEP_VT_SET_ON), step, 1)
    for k, x in [(9, 0), (10, 0), (0, velocity), (1, 24), (6, pitch)]:
        d.vp.call_fn(d.vfn(step, b.STEP_VT_SET_PARAM), step, k, x)


def run(ppf, work):
    with tempfile.TemporaryDirectory(prefix='cc-bank-') as tmp:
        card = Path(tmp) / 'sd.img'
        shutil.copyfile(work / 'sd.img', card)
        with closing(pyfat.Fat32(card)) as fs:
            fs.write_file(FILE, USERS)
        os.environ['VPLAY_DIR'] = tmp
        d = device(ppf, work)
        try:
            return panel(d, ppf, work)
        finally:
            d.vp.card.f.close()
            os.environ['VPLAY_DIR'] = str(work)


def panel(d, ppf, work):
    s, v = d.s, d.vp
    b = boards.of(v)
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    table = v.r32(v.profile['app'] + b.APP_PATMGR) + 0x201
    v.mu.mem_write(table, bytes(range(8)))
    step_on(d, 0, 100, 60)
    sent = record(d)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=200)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=250)
    print('Discovery', sent[:4])
    assert any(pkt[:2] == (4, 0) for pkt in sent)
    sent.clear()

    def state():
        return bytes(v.mu.mem_read(table, 256)), bytes(v.mu.mem_read(save, 2376))

    def click():
        v.eve.cmd_log.clear()
        s.tap(BTN_CLICK, hold_ms=40, after_ms=200)

    before = state()
    click()
    s.turn(-64, after_ms=150)
    s.turn(MIDI_ROW[v.profile['name']], after_ms=150)
    for _ in range(3):
        click()
        s.turn(-64, after_ms=150)
    select(d, 'Send CC')
    click()
    select(d, 'Control')
    click()
    s.turn(4, after_ms=180)
    click()
    print('Controller', d.texts()[-10:])
    s.shot(str(work / 'j38-send.png'))
    assert 'CC102' in d.texts()
    select(d, 'Send 64')
    assert not sent and state() == before
    click()
    print('Action', d.texts()[-10:], sent)
    s.shot(str(work / 'j38-queued.png'))
    assert 'Queue Jack 1 CC102 = 64' in d.texts() and sent == [(6, 0, 102, 64)]
    v.mu.mem_write(table+2, bytes([102]))
    click()
    assert 'In CC Mapping' in d.texts() and len(sent) == 1
    v.mu.mem_write(table+2, bytes([2]))
    select(d, 'Control')
    click()
    s.turn(32, after_ms=150)
    click()
    print('Upper limit', d.texts()[-10:])
    assert 'CC105' in d.texts()
    s.tap(BTN_BACK, after_ms=180)
    for name in ('Load Preset', 'Save Preset', 'Preview CC'):
        select(d, name)
        click()
        print(name, d.texts()[-10:])
        assert 'User 1' in d.texts()
        s.tap(BTN_BACK, after_ms=180)
    assert state() == before and len(sent) == 1
    print('PASS silent browsing, one Jack CC, conflict refused, unchanged mappings and settings')
    return not v.stopped


if __name__ == '__main__':
    main(run)
