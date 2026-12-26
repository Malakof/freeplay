#!/usr/bin/env python3
"""J54. Locate the Start target read in the linked Sample trigger on a booted device."""
from vdev_jam import main, device, link_symbol
from vdev_midifx import BTN_PLAY, BTN_CLICK
from vdev_options import SUB_CURSOR, _submenu, row_index
import flows
from vdev_j65_pins import resident_sample
from unicorn.arm_const import UC_ARM_REG_R0
import boards
import hle


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    resident_sample(v, b, ppf)
    for row in (0, 1):
        for col in (0, 2):
            s.pad(row, col, hold_ms=32, after_ms=65)
            st = d.step(row, col)
            v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, b.SP_SAMPLE, 0)
    inst = [v.call_fn(link_symbol(ppf, 'cfw_mod_reader'), row) - b.INST_READER for row in (0, 1)]
    starts = [v.call_fn(d.vfn(i, 0x18), i, 8) for i in inst]
    # Fixed local square route on the first Sample track. The second
    # track shares the source without TRG. Only the panel changes depth.
    saved = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    v.mu.mem_write(saved + 20, bytes([4, 0, 1, 5, 100, 0, 0, 0]))
    v.mu.mem_write(saved + 56, bytes([50]))
    v.mu.mem_write(saved + 70, bytes([50]))
    v.call_fn(link_symbol(ppf, 'cfw_lfo_trigger'), 0, 1)
    before = bytes(v.mu.mem_read(saved, 2376))
    s.tap(BTN_CLICK, after_ms=150)
    for name in ('Jam', 'TRG Half'):
        delta = row_index(d, name) - v.r32(_submenu(d) + SUB_CURSOR)
        if delta:
            s.turn(delta, after_ms=100)
        s.tap(BTN_CLICK, after_ms=100)
    s.turn(1, after_ms=100)
    v.eve.cmd_log.clear()
    s.tap(BTN_CLICK, after_ms=180)
    print('TRG Half', d.texts()[-24:])
    s.shot(str(work/'half.png'))
    flows.close_menu(s)
    seen = []

    def note(cpu):
        target = cpu.mu.reg_read(UC_ARM_REG_R0)
        source = cpu.mu.mem_read(jam+71, 1)[0]
        flag = cpu.mu.mem_read(jam+1457, 1)[0]
        if target in starts:
            seen.append((starts.index(target), source, flag == 3, cpu.audio_blocks))

    print('starts', list(map(hex, starts)))
    v.hook_addr(link_symbol(ppf, 'cfw_mod_note') & ~1, note)
    hle.enable_audio(v)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=100)
    live = link_symbol(ppf, 'cfw_mod_live_t')
    first = v.call_fn(live, 4, 0)
    s.run_ms(330)
    third = v.call_fn(live, 4, 0)
    print('Filter offsets', first, third)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=100)
    print('Start reads', seen)
    assert [(row, source, half) for row, source, half, _ in seen] == [
        (0, 1, True), (1, 2, True), (0, 1, False), (1, 2, False)]
    assert seen[0][3] == seen[1][3] < seen[2][3] == seen[3][3]
    assert first and abs(third - first*2) <= 2
    assert bytes(v.mu.mem_read(saved, 2376)) == before
    print('PASS simultaneous Start reads within sequenced triggers and local depth restoration')
    return not v.stopped


if __name__ == '__main__':
    main(run)
