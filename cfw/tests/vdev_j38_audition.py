#!/usr/bin/env python3
"""Reproduce the stopped Filter audition from an empty pad using listener calls only.

Companion trial to vdev_j38_banks.py. It uses a disposable, profile-matched copy of an existing
snapshot and virtual card. No step, mask, project table or file content injection.
"""
from pathlib import Path
import hashlib
import os
import shutil
import tempfile
from unicorn import arm_const as a
import boards
import hle
from vdev_jam import main, link_symbol
from vdev_slice import Device


def run(ppf, work):
    image = Path(ppf)
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    snap = work / f'{image.name}.{digest[:10]}.boot.snap'
    assert snap.is_file()
    with tempfile.TemporaryDirectory(prefix='cc-audition-') as tmp:
        shutil.copyfile(work / 'sd.img', Path(tmp) / 'sd.img')
        os.environ['VPLAY_DIR'] = tmp
        try:
            d = Device(ppf, str(snap))
            try:
                exercise(d, ppf, digest)
            finally:
                d.vp.card.f.close()
        finally:
            os.environ['VPLAY_DIR'] = str(work)
    return True


def exercise(d, ppf, digest):
    v = d.vp
    b = boards.of(v)
    print(b.profile, digest)
    app = v.profile['app']
    base = v.r32(app + b.APP_PATMGR + b.PM_PROJECT) + b.PROJ_CC
    initial = bytes(v.mu.mem_read(base, 256))
    assert initial[0] == 74
    seq = v.r32(app + b.APP_SEQ_PTR)
    locks, sent = [], []

    def hear(cpu, port):
        m = bytes(cpu.mu.mem_read(cpu.mu.reg_read(a.UC_ARM_REG_R1), 8))
        sent.append((port, m[4], m[0], m[6], m[7]))

    for port in ('jack', 'usb'):
        v.hook_addr(b.code('fw_midi_' + port), lambda cpu, p=port: hear(cpu, p))
    v.hook_addr(link_symbol(ppf, 'cfw_mod_lock'), lambda cpu: locks.append(
        (cpu.mu.reg_read(a.UC_ARM_REG_R0), cpu.mu.reg_read(a.UC_ARM_REG_R1))))
    v.mu.ctl_flush_tb()
    hle.enable_audio(v)
    callback = v.irq_handlers[v.profile.get('audio_irq', 0)]

    def event(slot, x, y):
        li = v.inputs.listener
        v.call_fn(d.vfn(li, v.inputs.slots[slot] * 4), li, x, y, 0)
        assert not v.stopped, v.stopped

    def tap(key, slot='button'):
        for up in (0, 1):
            event(slot, key, up)

    def verify(label, num_blocks, cutoff, selection, playing, messages, count):
        for _ in range(num_blocks):
            callback(v)
            v.service_irqs()
            assert not v.stopped, v.stopped
        print(label, 'blocks', num_blocks, 'mask', hex(v.r32(st + b.STEP_MASK)),
              'locks', [t for t, _ in locks], 'events', sent)
        assert (v.call_fn(d.vfn(seq, b.SEQ_VT_PLAYING), seq) & 255) == playing
        assert bytes(v.mu.mem_read(base, 256)) == initial
        assert d.is_on(8, 0) and v.r32(st + b.STEP_MASK) & b.MASK_CXTL
        assert [d.param(8, 0, k) for k in (9, 2, 18, 19)] == [0, cutoff, 0, 0]
        assert v.r32(d.sel + b.SEL_TRACKS) == selection and not d.menu_is_open()
        assert locks == [(8, st)] * count
        if label == 'Stop':
            assert sorted(m[:4] for m in sent) == [(p, c, 6, 123) for p in ('jack', 'usb') for c in range(16)]
        else:
            assert sent == messages, (messages, sent)
        locks.clear()
        sent.clear()

    def cc(value):
        return [('jack', 0, 6, 74, value)]

    notes = [('jack', 0, k, 60, 100) for k in (4, 5)]
    event('button', b.BTN_SHIFT, 0)
    tap(2)
    event('button', b.BTN_SHIFT, 1)
    st = d.step(8, 0)
    assert not d.is_on(8, 0)
    event('pad', 0, 0)
    event('knob', 2, -40)
    event('knob', 11, 7)
    tap(b.BTN_CLICK)
    event('pad', 0, 1)
    verify('Add lock', 48, 7, 0, 0, 2 * cc(7) + notes, 1)
    tap(b.BTN_BACK)
    verify('Back', 3, 7, 0, 0, [], 0)
    tap(b.BTN_PLAY)
    verify('Play', 12, 7, 0, 1, cc(7), 1)
    tap(b.BTN_PLAY)
    verify('Stop', 12, 7, 0, 0, [], 0)
    tap(19, 'pad')
    verify('Select', 12, 7, 256, 0, [], 0)
    event('knob', 11, 1)
    verify('Filter +1', 48, 8, 256, 0, 2 * cc(8) + notes, 1)
    tap(19, 'pad')
    verify('Deselect', 12, 8, 0, 0, [], 0)
    tap(b.BTN_PLAY)
    verify('Play', 12, 8, 0, 1, cc(8), 1)
    tap(b.BTN_PLAY)
    verify('Stop', 12, 8, 0, 0, [], 0)
    lock = bytes(v.mu.mem_read(st, b.BUF_STEP_SIZE))
    event('knob', 11, 1)
    # Device was set on the held step only. Leave the unselected
    # keyboard at its own default. We monitor external drivers only.
    unselected = [] if b.profile == 'playplus-1.3.0' else cc(0) + notes
    verify('Unselected filter +1', 48, 8, 0, 0, unselected, 0)
    assert lock == bytes(v.mu.mem_read(st, b.BUF_STEP_SIZE))
    print('PASS Listener-built lock-only step, single CC on playback, separate stopped audition')


if __name__ == '__main__':
    main(run)
