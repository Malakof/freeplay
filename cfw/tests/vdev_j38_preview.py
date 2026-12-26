#!/usr/bin/env python3
"""Exercise the actual CC Mapping menu and its read-only Preview CC list."""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import struct
import tempfile
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
import boards
from vdev_jam import link_symbol, main
from vdev_slice import Device, boot_snapshot
import pyfat
from vdev_mod import BTN_CLICK, BTN_BACK, MIDI_ROW
from vdev_midifx import STOCK_HANDLER


FILE = '/Projects/cfwCC'
USERS = struct.pack('<II', 0x43434631, 255) + bytes(range(64))


def run(ppf, work):
    digest = hashlib.sha256(Path(ppf).read_bytes()).hexdigest()
    snap = work / f'{Path(ppf).name}.{digest[:10]}.boot.snap'
    if not snap.exists():
        boot_snapshot(ppf, str(snap))
    with tempfile.TemporaryDirectory(prefix='cc-panel-') as tmp:
        card = Path(tmp) / 'sd.img'
        shutil.copyfile(work / 'sd.img', card)
        with closing(pyfat.Fat32(card)) as fs:
            fs.write_file(FILE, USERS)
        os.environ['VPLAY_DIR'] = tmp
        d = Device(ppf, str(snap))
        print(d.vp.profile['name'], digest)
        try:
            d.s.run_ms(250)
            panel(d, ppf, work, card)
            with closing(pyfat.Fat32(card)) as fs:
                assert fs.read_file(FILE) == USERS[:-8] + bytes([127] * 8)
        finally:
            d.vp.card.f.close()
            os.environ['VPLAY_DIR'] = str(work)
    return True


def panel(d, ppf, work, card):
    s, v = d.s, d.vp
    b = boards.of(v)
    app = v.profile['app']
    ctrl = app + b.APP_CTRL
    table = v.r32(app + b.APP_PATMGR) + 0x201
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    sent = []

    def output(cpu):
        pkt = bytes(cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8))
        if pkt[0] in (4, 5, 6):
            sent.append(pkt.hex())

    v.hook_addr(STOCK_HANDLER, output)

    def state():
        return (bytes(v.mu.mem_read(table, 256)), bytes(v.mu.mem_read(save, 2376)),
                bytes(v.mu.mem_read(v.r32(ctrl + b.CTRL_DIRTY_A) + b.DIRTY_A_OFF, 1)),
                bytes(v.mu.mem_read(v.r32(ctrl + b.CTRL_DIRTY_B) + b.DIRTY_B_OFF, 1)))

    def click(after=320):
        v.eve.cmd_log.clear()
        s.tap(BTN_CLICK, after_ms=after)

    def shot(name, message):
        s.shot(str(work / (name + '.png')))
        print(name, d.texts()[-10:], flush=True)
        assert message in d.texts(), (name, message, d.texts()[-8:])
        assert d.menu_is_open() and state() == before and not sent

    # Synthetic maximum-width table on a private copy. No notes or transport.
    v.mu.mem_write(table, bytes([127] * 8))
    before = state()
    click(380)
    s.turn(-64, after_ms=150)
    s.turn(MIDI_ROW[v.profile['name']], after_ms=150)
    click()
    s.turn(-64, after_ms=150)
    click()
    s.turn(-64, after_ms=150)
    click()
    s.turn(-64, after_ms=150)
    v.eve.cmd_log.clear()
    s.turn(11, after_ms=230)
    shot('j38-menu', 'Preview CC')
    click()
    shot('j38-list', 'Current')
    click(150)
    shot('j38-current', ' '.join(['127'] * 8))
    s.run_ms(450)
    s.shot(str(work / 'j38-at-600.png'))
    s.turn(8, after_ms=180)
    click(150)
    shot('j38-user', '56 57 58 59 60 61 62 63')
    s.turn(16, after_ms=180)
    click(150)
    shot('j38-preset', '102 103 43 44 51 47 9 106')
    s.turn(64, after_ms=180)
    click(150)
    shot('j38-last', '74 71 73 75 76 77 72 79')
    s.turn(-64, after_ms=180)
    click(150)
    shot('j38-return', ' '.join(['127'] * 8))
    # Inject a single refused read-open at the Save click. The subsequent
    # exclusive creation must fail on the existing virtual FAT file.
    s.tap(BTN_BACK, after_ms=190)
    s.turn(-64, after_ms=150)
    s.turn(10, after_ms=180)
    click()
    s.turn(-64, after_ms=150)
    s.turn(7, after_ms=180)
    opens = []

    def deny_read(cpu):
        path = cpu.mu.reg_read(UC_ARM_REG_R1)
        if bytes(cpu.mu.mem_read(path, len(FILE) + 1)) == FILE.encode() + b'\0':
            opens.append(cpu.mu.reg_read(UC_ARM_REG_R2))
            if opens == [1]:
                cpu.mu.reg_write(UC_ARM_REG_R0, 0)
                cpu.mu.reg_write(UC_ARM_REG_PC, cpu.mu.reg_read(UC_ARM_REG_LR))

    v.hook_addr(b.code('fw_file_open'), deny_read)
    v.mu.ctl_flush_tb()
    click(180)
    shot('j38-refused', 'Card error: check file')
    assert opens == [1, 6], opens
    with closing(pyfat.Fat32(card)) as fs:
        assert fs.read_file(FILE) == USERS
    # Retry the same slot through the panel, then reopen the preview. Only
    # User 8 should have changed. The channel and the project stay untouched.
    s.turn(-64, after_ms=150)
    s.turn(10, after_ms=180)
    click()
    s.turn(-64, after_ms=150)
    s.turn(7, after_ms=180)
    click(180)
    shot('j38-saved', 'Saved as User 8')
    assert opens == [1, 6, 1, 2], opens
    s.turn(-64, after_ms=150)
    s.turn(11, after_ms=180)
    click()
    s.turn(-64, after_ms=150)
    s.turn(8, after_ms=180)
    click(150)
    shot('j38-saved-preview', ' '.join(['127'] * 8))
    assert opens == [1, 6, 1, 2, 1], opens
    for _ in range(7):
        if not d.menu_is_open():
            break
        s.tap(BTN_BACK, after_ms=170)
    assert not d.menu_is_open() and state() == before and not sent
    print('PASS Preview CC and back, current and effective numbers, refused then successful Save, no project edit or Jack message')


if __name__ == '__main__':
    main(run)
