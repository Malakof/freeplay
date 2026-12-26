#!/usr/bin/env python3
"""J44. Exercise project transitions through the panel and stock MIDI drivers.

IMAGE.ppf: leave a latched chord via File > New.
IMAGE.ppf --open: leave the latched chord and reopen the saved pattern.
IMAGE.ppf --loop: keep Loop down and reopen the saved, unmuted pattern.
Use a clean virtual boot and a separate, private VPLAY_DIR for each run.
"""
import sys
import boards
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R3
from vdev_jam import main, link_symbol
from vdev_length import jack_track
from vdev_midifx import BTN_PLAY, PLAY
from vdev_options import row_index
from vdev_projdir import FOLDER
import hle


def run(ppf, work):
    d = jack_track(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    latch = jam + 1420

    def string(addr):
        return bytes(v.mu.mem_read(addr, 32)).split(b'\0')[0].decode('latin1')

    def project():
        p = v.r32(v.profile['app'] + b.APP_PATMGR)
        return string(p + b.PROJ_NAME), string(p + b.PROJ_DIR), v.r32(p + 0x18)

    def state(tag):
        print(tag, getattr(v, 'audio_blocks', 0), project(), 'latch', v.r32(latch),
              'loop', loop(), 'bank', v.mu.mem_read(d.sel + b.SEL_SYNTH_BANK, 1)[0],
              'menu', d.menu_is_open(), 'text', d.texts()[-6:], flush=True)

    def loop():
        # jam.h: frozen, loop_len, loop_rows, reset_history, mute.
        return tuple(v.mu.mem_read(jam + 859, 5))

    def file_menu(item):
        s.tap(6, hold_ms=32, after_ms=70)
        s.turn(-64, after_ms=45)
        s.tap(0, hold_ms=32, after_ms=80)
        s.turn(-64, after_ms=45)
        if item:
            s.turn(item, after_ms=45)

    def wait_project(folder, operation):
        for _ in range(55):
            name, path, op = project()
            if path == folder and op == operation:
                s.run_ms(500)
                for _ in range(4):
                    if not d.menu_is_open():
                        break
                    s.tap(7, hold_ms=32, after_ms=70)
                return name
            s.run_ms(80)
        state('timeout')
        raise AssertionError(folder)

    # A distinctive target on an initially empty virtual card.
    st = d.step(8, 0)
    v.call_fn(d.vfn(st, 0x10), st, 6, 69)
    if '--loop' in sys.argv:
        v.call_fn(d.vfn(st, 0x10), st, 9, 0)
    v.call_fn(d.vfn(st, 0x10), st, 1, 24)
    state('before Save')
    assert project()[1] == '/' and not loop()[-1]
    file_menu(2)
    s.tap(0, hold_ms=40, after_ms=250)
    s.tap(9, hold_ms=40, after_ms=90)
    s.tap(9, hold_ms=40, after_ms=90)
    s.tap(0, hold_ms=40, after_ms=450)
    state('requested Save')
    saved = wait_project('/Projects', 1)
    state('saved')
    assert saved and d.is_on(8, 0) and d.param(8, 0, 6) == 69

    sent = []

    def listen(cpu, port):
        m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if m[0] in (4, 5) and m[4] == 0:
            sent.append((cpu.audio_blocks, port, m[6], 4 if m[0] == 4 and m[7] else 5, m[7]))

    v.hook_addr(b.code('fw_midi_jack'), lambda cpu: listen(cpu, 0))
    if not PLAY:
        v.hook_addr(b.code('fw_synth_in'), lambda cpu: listen(cpu, 32))

    def select_saved():
        view = v.r32(FOLDER[b.profile] - 0x28 + 4)
        num, arr = v.r32(view + 0x38), v.r32(view + 0x58)
        assert 0 < num <= 40, num
        rows = [string(v.r32(arr + 4 * i)) for i in range(num)]
        s.turn(rows.index('/' + saved) - v.r32(view + 0x34), after_ms=80)
        state('selected')

    def perform():
        hle.enable_audio(v)
        s.run_ms(40)
        # Edit the active pattern then reopen the saved copy by name.
        s.pad(0, 3, hold_ms=40, after_ms=90)
        s.pad(0, 3, hold_ms=40, after_ms=90)
        st = d.step(8, 0)
        v.call_fn(d.vfn(st, 0x10), st, 6, 60)
        v.call_fn(d.vfn(st, 0x10), st, 9, 0)
        assert d.is_on(8, 0) and d.param(8, 0, 6) == 60 and not d.is_on(8, 3)
        s.pad(0, 19, hold_ms=40, after_ms=100)
        s.tap(9, after_ms=150)
        state('Perform')
        assert v.r32(d.sel + 12) == 256
        sent.clear()
        s.tap(BTN_PLAY, hold_ms=50, after_ms=220)
        v.inputs.pad(0, 14, 0)
        s.run_ms(660)
        state('Loop')
        print(sent, flush=True)
        assert loop() == (1, 96, 1, 0, 0)
        assert sum(k == 4 and n == 60 for _, _, n, k, _ in sent) >= 2
        file_menu(1)
        state('File > Open')
        s.tap(0, hold_ms=40, after_ms=220)
        state('requested Open')
        s.tap(3, hold_ms=40, after_ms=250)  # No
        state('No')
        select_saved()
        assert loop() == (1, 96, 1, 0, 0)  # still frozen as Open is pressed
        s.tap(9, hold_ms=40, after_ms=180)
        assert wait_project('/Projects', 0) == saved
        state('opened')
        print(sent, flush=True)
        assert d.is_on(8, 0) and d.param(8, 0, 6) == 69
        assert not loop()[0] and loop()[2:] == (0, 0, 0)
        v.inputs.pad(0, 14, 1)
        s.run_ms(180)
        assert [(port, n, k) for _, port, n, k, _ in sent] == [(0, 60, 4), (0, 60, 5)] * (len(sent) // 2)
        sent.clear()
        s.tap(BTN_PLAY, hold_ms=40, after_ms=650)
        s.tap(BTN_PLAY, hold_ms=40, after_ms=180)
        print('replay', sent, flush=True)
        assert [(port, n, k) for _, port, n, k, _ in sent] == [(0, 69, 4), (0, 69, 5)]
        assert not v.stopped
        print('PASS Open Project cleared frozen Loop and played the unmuted target row')
        return True

    if '--loop' in sys.argv:
        return perform()
    s.tap(6, hold_ms=40, after_ms=80)
    for label in ('Jam', 'ARP Latch'):
        index = row_index(d, label)
        s.turn(-64, after_ms=50)
        if index:
            s.turn(index, after_ms=60)
        s.tap(0, hold_ms=40, after_ms=90)
    s.turn(1, after_ms=60)
    s.tap(0, hold_ms=40, after_ms=100)
    state("Latch enabled")
    for _ in range(5):
        if not d.menu_is_open():
            break
        s.tap(7, hold_ms=32, after_ms=80)
    assert v.r32(latch) == 1
    # Match the known channel ARP fixture in vdev_latch.
    for offset in ([588] if PLAY else [588, 1332]):
        v.w32(save + offset, 0x80000a21)
    s.pad(0, 19, hold_ms=40, after_ms=160)
    s.knob(2, -40, after_ms=140)
    for _ in range(2):
        s.tap(11, after_ms=140)
    indicated = v.call_fn(link_symbol(ppf, 'cfw_latch_route'))
    # The Play+ isometric keyboard uses Synth 1 even when DEVICE indicates
    # Jack for the selected step. Verify actual events at the stock driver.
    route = 0 if PLAY else 32
    print('Latch route', indicated, 'expected driver', route)
    assert indicated == 0, indicated
    keys = []

    def key(cpu):
        keys.append((cpu.audio_blocks, cpu.mu.reg_read(UC_ARM_REG_R1), cpu.mu.reg_read(UC_ARM_REG_R3)))

    v.hook_addr(b.code('fw_kb_note'), key)
    hle.enable_audio(v)
    s.run_ms(40)
    for action in (0, 1):
        for col in (0, 2, 4):
            v.inputs.pad(7, col, action)
            s.run_ms(40)
    s.run_ms(80)
    released = v.audio_blocks
    s.run_ms(460)
    state('latched')
    print('keys', keys, 'driver', sent, flush=True)
    assert {n for block, port, n, k, vel in sent if block >= released and port == route and k == 4} == {36, 38, 40}
    assert [k for _, _, k in keys] == [1, 1, 1]
    # Menu itself releases Latch. Press it while a generated note sounds.
    for _ in range(40):
        if sent[-1][3] == 4 and v.audio_blocks - sent[-1][0] <= 5:
            break
        s.run_ms(4)
    start = v.audio_blocks
    print('Menu block', start, sent[-1], flush=True)
    assert sent[-1][3] == 4
    before_menu = len(sent)
    reopening = "--open" in sys.argv
    file_menu(int(reopening))
    # A real Note Off at the driver, on the same route as the pending On.
    assert len(sent) == before_menu + 1 and sent[-1][1:4] == (route, sent[-2][2], 5), sent
    assert sent[-1][0] - sent[-2][0] < 26  # shortened before its normal 60% gate
    state('File > Open' if reopening else 'File > New')
    print(keys[-4:], sent[-4:], flush=True)
    s.tap(0, hold_ms=40, after_ms=200)
    state('requested Open' if reopening else 'requested New')
    if project()[1] != '/' and project()[2] == 1:
        s.tap(3, hold_ms=40, after_ms=240)
    if reopening:
        select_saved()
        s.tap(9, hold_ms=40, after_ms=180)
        assert wait_project('/Projects', 0) == saved
        state('opened')
        assert d.is_on(8, 0) and d.param(8, 0, 6) == 69
    else:
        wait_project('/', 2)
        state('new')
        assert not d.is_on(8, 0)
    print('keys', keys, 'driver', sent, flush=True)
    assert not v.r32(latch)
    assert all(v.r32(save + offset) == 0 for offset in ([588] if PLAY else [588, 1332]))
    assert sorted((n, k) for _, n, k in keys) == [(n, k) for n in (36, 38, 40) for k in (0, 1)]
    count = len(sent)
    s.run_ms(620)
    assert len(sent) == count, sent[count:]
    for n in (36, 38, 40):
        kinds = [k for _, port, note, k, _ in sent if note == n and port == route]
        assert kinds and kinds == [4, 5] * (len(kinds) // 2), (n, kinds)
    print('PASS Menu released the latched chord, driver events balanced,',
          'Open' if reopening else 'New', 'Project reset Latch', flush=True)

    return True


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) < 2 or sys.argv[2:] not in ([], ['--loop'], ['--open']):
        raise SystemExit('Run without -O: vdev_j44_transition.py IMAGE.ppf [--loop|--open]')
    main(run)
