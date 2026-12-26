#!/usr/bin/env python3
"""J29. Compare CC123 during playback with Play-to-stop during a Motion hold.

Use a disposable existing boot snapshot and virtual card in VPLAY_DIR, matching
VPLAY_PROFILE and the supplied PPF and link map. No extra boot or audio stubs.
"""
import hashlib
from pathlib import Path
import struct
from unicorn import arm_const as a
import boards
import hle
from vdev_jam import main, link_symbol
from vdev_midifx import SCRATCH
from vdev_slice import Device


PORTS = ('jack', 'usb')
PAD = (1, 12)  # Cutoff 1/8, produces only 20..120
INITIAL, LATEST = (7, 125), (13, 121)


def callers(ppf, symbol):
    """Classify jam_stop calls by the linked call site, independently of messages."""
    rows = [s.split() for path in Path(ppf).parent.glob('link*.map')
            for s in path.read_text().splitlines() if 'cfw_' in s]
    result = {}
    for fn in ('cfw_mod_tick', 'cfw_mfx_msg'):
        base = symbol(fn) & ~1
        length, = [int(r[2], 16) for r in rows if r[0] == 'section' and r[3] == '.text.' + fn
                   and int(r[1], 16) == base]
        pc, = [int(r[1], 16) for r in rows if r[0] == 'reloc' and r[2:4] == ['THM_CALL', 'cfw_jam_stop']
               and base <= int(r[1], 16) < base + length]
        result[pc + 4] = fn
    return result


def verify(log):
    def events(name):
        return [r for r in log if r[4] == name]

    def packet(kind, port, note):
        return [r for r in events('driver') if r[5:9] == (port, 0, kind, note)]

    press = events('Play')
    pad = events('Motion')
    assert [r[5] for r in press] == [0, 1, 0, 1]
    assert [r[5] for r in pad] == [0, 1] * 3
    start, stop = press[0][0], press[2][0]
    control, = events('inject-CC123')
    a, b, c, d, e, f = [r[0] for r in pad]
    assert start < a < control[0] < b < c < stop < d < e < f
    assert len({r[5] for r in events('driver')}) == 2

    # Both active gates straddle the Play press. Check exact note pairs.
    notes = [r for r in events('driver') if r[7] in (4, 5)]
    assert len(notes) == 8
    for port, pitch in zip(PORTS, (60, 67)):
        on, = packet(4, port, pitch)
        off, = packet(5, port, pitch)
        next_on, = packet(4, port, pitch + 1)
        next_off, = packet(5, port, pitch + 1)
        assert on[9] == next_on[9] == 90
        assert start < on[0] < off[0] < control[0] < b < next_on[0] < c < stop < next_off[0] < d
        print('PASS notes', port, pitch, pitch + 1, 'last On, Play, Off', next_on[0], stop, next_off[0])

    cc123 = [r for r in events('driver') if r[7:9] == (6, 123)]
    assert [r[5:] for r in cc123 if r[0] < stop] == [('jack', 0, 6, 123, 0)]
    assert control[0] < cc123[0][0] < b
    stop_cc = [r for r in cc123 if r[0] > stop]
    if stop_cc:
        assert sorted(r[5:7] for r in stop_cc) == [(p, ch) for p in PORTS for ch in range(16)]
        assert stop_cc[-1][0] < d
    cancel = events('cancel')
    foreground, = [r for r in cancel if r[5] == 'cfw_mod_tick']
    incoming = [r for r in cancel if r[5] == 'cfw_mfx_msg']
    # Play+ also cancels through the internal synth input. Distinguish it
    # by the real cfw_mfx_msg flag, independently of the two driver hooks.
    messages = events('CC123')
    external = [r for r in messages if r[5] == 'external']
    internal = [r for r in messages if r[5] == 'synth']
    assert len(incoming) == len(messages) and len(external) == len(cc123)
    assert all(src[0] < call[0] for src, call in zip(messages, incoming))
    assert all(src[0] < out[0] and src[6] == out[6] for src, out in zip(external, cc123))
    assert all(stop < r[0] < d for r in internal)
    assert control[0] < incoming[0][0] < cc123[0][0]
    assert stop < foreground[0] < d
    assert all(r[7] != 6 or r[8] in (74, 123) for r in events('driver'))

    # Compare every CC74 at the drivers with its input or generated call.
    # Restorations are outside the 20..120 range of the chosen pad.
    observed = events('observed')
    assert [r[5:] for r in observed] == [(ch, 74, val) for pair in (INITIAL, LATEST)
                                         for ch, val in zip((0, 16), pair)]
    generated = events('generated')
    assert all(r[5] in (0, 16) and r[6:8] == (6, 74) for r in generated)
    assert all(start < r[0] < a or b < r[0] < c for r in observed)
    for route, port in enumerate(PORTS):
        source = sorted([r for r in observed + generated if r[5] == 16 * route])
        actual = packet(6, port, 74)
        assert len(source) == len(actual)
        for src, out in zip(source, actual):
            assert src[0] < out[0] and src[-1] == out[-1] and src[2] == out[2], (src, out)
    assert len([r for r in events('driver') if r[7:9] == (6, 74)]) == len(observed) + len(generated)
    assert all(a < r[0] < b or c < r[0] < d or e < r[0] for r in generated)
    for label, down, end, limit, expected in (
            ('CC123', a, control[0], b, INITIAL),
            ('Play', c, stop, d, LATEST),
            ('release', e, f, len(log), LATEST)):
        calls = [r for r in generated if down < r[0] < limit]
        restore = calls[-2:]
        assert [(r[5], r[-1]) for r in restore] == list(zip((0, 16), expected))
        assert end < restore[0][0] and restore[0][3] == restore[1][3]
        assert restore[0][3] > log[end][3]
        moves = calls[:-2]
        assert all(r[0] < end and 20 <= r[-1] <= 120 for r in moves)
        assert len(set(r[-1] for r in moves if r[0] < end)) >= 3
        assert [(r[3], r[-1]) for r in moves if r[5] == 0] == [(r[3], r[-1]) for r in moves if r[5] == 16]
        print('PASS', label, 'moves per port', len(moves) // 2, 'restore tick', restore[0][3],
              'values', expected, 'driver rows', [x[0] for x in events('driver')
                                                   if x[7:9] == (6, 74) and restore[0][0] < x[0] < limit])
    print('PASS panel Stop', stop, 'stock CC123 calls', len(stop_cc),
          'synth CC123 calls', len(internal), 'foreground cancellation', foreground[0])


def exercise(d, ppf):
    s, v = d.s, d.vp
    b = boards.of(v)
    app = v.profile['app']
    seq = v.r32(app + b.APP_SEQ_PTR)
    log, drivers, devices = [], [], {}
    start = v.ms
    tick = 0

    def symbol(name):
        return link_symbol(ppf, name)

    def report(*event):
        row = (len(log), v.ms - start, getattr(v, 'audio_blocks', 0), tick, *event)
        log.append(row)
        print(*row)

    def status(phase, expected):
        actual = v.call_fn(d.vfn(seq, b.SEQ_VT_PLAYING), seq) & 1
        report(phase, 'playing', actual)
        assert not v.stopped and v.inputs.idle() and actual == expected, (v.stopped, v.inputs.queue, phase)
        assert v.r32(d.sel + b.SEL_TRACKS) == 0x300

    def hear(cpu, port):
        dev = cpu.mu.reg_read(a.UC_ARM_REG_R0)
        msg = bytes(cpu.mu.mem_read(cpu.mu.reg_read(a.UC_ARM_REG_R1), 8))
        if msg[0] not in (4, 5, 6):
            return
        assert devices.setdefault(port, dev) == dev
        packet = (port, msg[4], msg[0], msg[6], msg[7])
        drivers.append(packet)
        report('driver', *packet)

    def midi_entry(cpu):
        msg = cpu.mu.mem_read(cpu.mu.reg_read(a.UC_ARM_REG_R1), 8)
        if msg[0] == 6 and msg[6] == 123:
            synth = cpu.mu.reg_read(a.UC_ARM_REG_R3) & 1  # MFX_SYNTH
            report('CC123', 'synth' if synth else 'external', msg[4])

    def key(cpu):
        if cpu.mu.reg_read(a.UC_ARM_REG_R1) == b.BTN_PLAY:
            report('Play', cpu.mu.reg_read(a.UC_ARM_REG_R2))

    def pad(cpu):
        if cpu.mu.reg_read(a.UC_ARM_REG_R1) == PAD[0] * 20 + PAD[1]:
            report('Motion', cpu.mu.reg_read(a.UC_ARM_REG_R2))

    def audio(cpu):
        nonlocal tick
        tick += 1

    def values(cpu, kind, n):
        report(kind, *(cpu.mu.reg_read(a.UC_ARM_REG_R0 + i) for i in range(n)))

    def hold():
        v.inputs.pad(*PAD, 0)
        s.run_ms(68)

    def lift():
        v.inputs.pad(*PAD, 1)
        s.run_ms(42)

    # Synthetic sequencer fixtures. Use ordinary note trigs, not a forged
    # Jam source, generated CC, or a destination inserted into Jam memory.
    steps = []
    for row, dev in enumerate((0, 16)):
        for col, values_by_port, length in ((0, INITIAL, 8), (2, LATEST, 72)):
            t, st = 8 + row, d.step(8 + row, col)
            steps.append(st)
            assert not d.is_on(t, col)
            v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
            for k, x in [(0, 90), (1, length), (2, values_by_port[row]), (6, 60 + row * 7 + col // 2),
                         (9, dev), (10, 0), (18, 0), (19, 0)]:
                v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, k, x)
                assert d.param(t, col, k) == x
    save = v.call_fn(symbol('cfw_mod_save_data'))
    proj = v.r32(app + b.APP_PATMGR + b.PM_PROJECT)

    def state():
        return (bytes(v.mu.mem_read(save, 2376)), bytes(v.mu.mem_read(proj + b.PROJ_CC, 256)),
                [bytes(v.mu.mem_read(st, b.BUF_STEP_SIZE)) for st in steps])

    stop_sites = callers(ppf, symbol)
    for port in PORTS:
        v.hook_addr(b.code('fw_midi_' + port), lambda cpu, p=port: hear(cpu, p))
    v.hook_addr(symbol('cfw_mfx_msg'), midi_entry)
    v.hook_addr(symbol('cfw_in_button'), key)
    v.hook_addr(symbol('cfw_jam_pad'), pad)
    v.hook_addr(symbol('cfw_jam_audio'), audio)
    v.hook_addr(symbol('cfw_jam_stop'), lambda cpu: report(
        'cancel', stop_sites[cpu.mu.reg_read(a.UC_ARM_REG_LR) & ~1]))
    v.hook_addr(symbol('cfw_jam_cc'), lambda cpu: values(cpu, 'observed', 3))
    v.hook_addr(symbol('cfw_jam_send'), lambda cpu: values(cpu, 'generated', 4))
    v.mu.ctl_flush_tb()

    # Real queued panel events through the main loop, including both rows.
    v.inputs.button(b.BTN_SHIFT, 0)
    s.run_ms(24)
    s.tap(2, hold_ms=24, after_ms=24)
    v.inputs.button(b.BTN_SHIFT, 1)
    s.run_ms(24)
    assert v.mu.mem_read(d.sel + b.SEL_SYNTH_BANK, 1)[0] == 1
    for row in (0, 1):
        s.pad(row, 19, hold_ms=22, after_ms=30)
    s.tap(b.BTN_PERFORM, hold_ms=22, after_ms=60)
    status('setup', 0)
    assert not drivers
    original = state()
    hle.enable_audio(v)
    s.tap(b.BTN_PLAY, hold_ms=32, after_ms=39)
    status('started', 1)
    hold()
    status('first-hold', 1)

    # Positive control through the actual MIDI entry, on the Jack object
    # observed on the preceding sequencer notes. Do not touch the Play key.
    report('inject-CC123')
    saved = bytes(v.mu.mem_read(SCRATCH, 8))
    v.mu.mem_write(SCRATCH, struct.pack('<IBBBB', 6, 0, 0, 123, 0))
    v.call_fn(symbol('cfw_midi_jack'), devices['jack'], SCRATCH)
    v.mu.mem_write(SCRATCH, saved)
    s.run_ms(51)
    status('after-CC123', 1)
    lift()
    status('released-first', 1)
    deadline = v.ms + 260
    while not any(m[2:4] == (4, 68) for m in drivers) and v.ms < deadline:
        s.run_ms(10)
    status('second-notes', 1)
    hold()
    status('second-hold', 1)

    # Physical gesture in the emulator. Keep the pad down through Stop.
    s.tap(b.BTN_PLAY, hold_ms=32, after_ms=60)
    status('stopped', 0)
    s.run_ms(154)
    status('still-held', 0)
    lift()
    status('released-second', 0)
    hold()
    status('new-hold', 0)
    lift()
    status('released-third', 0)
    assert original == state()
    print('lost audio blocks', getattr(v, 'audio_lost', 0))
    print('devices', devices)
    assert len(set(devices.values())) == 2
    assert getattr(v, 'audio_lost', 0) == 0
    assert sum(r[4:6] == ('CC123', 'synth') for r in log) == (3 if b.profile == 'playplus-1.3.0' else 0)
    verify(log)
    print('PASS panel holds, CC123 control, transport Stop, fresh press and unchanged settings')
    return True


def run(ppf, work):
    image = Path(ppf)
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    snap = work / f'{image.name}.{digest[:10]}.boot.snap'
    assert snap.is_file(), 'Use a matching disposable copy of an existing boot snapshot.'
    d = Device(ppf, str(snap))
    try:
        print(d.vp.profile['name'], digest)
        return exercise(d, ppf)
    finally:
        d.vp.card.f.close()


if __name__ == '__main__':
    main(run)
