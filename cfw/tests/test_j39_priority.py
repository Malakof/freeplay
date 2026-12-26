#!/usr/bin/env python3
"""Compare Loop retention, delayed releases and capture messages before and after J39.

Run with two build roots. No boot, hardware or SD access is required.
"""
from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PRIMASK
from test_j23_lfo import Probe, PLUS, RT, K66, SIZE


def offsets(profile):
    fields = ('buf source request active mute classic write frozen loop_rows loop_gap_at loop_gap loop_cue '
              'loop_priority vary_links variation_tap variation_keys session_room gate_epoch hist').split()
    root = Path(__file__).resolve().parents[1]
    target = root / 'targets' / {PLUS: PLUS, RT: 'play-1.6.0/rt1062', K66: 'play-1.6.0/k66'}[profile]
    expr = ','.join(f'__builtin_offsetof(struct jam, {key})' for key in fields)
    code = '#include "jam.h"\nunsigned offsets[] = {' + expr + ',sizeof(struct loop_note),sizeof(struct jam)};\n'
    cmd = [os.getenv('CC', 'clang'), '--target=arm-none-eabi',
           '-mcpu=' + ('cortex-m4' if profile == K66 else 'cortex-m7'), '-mthumb', '-fshort-enums',
           '-DCFW_RELEASE', '-I' + str(root / 'src'), '-I' + str(target), '-x', 'c', '-S', '-emit-llvm', '-', '-o', '-']
    ir = subprocess.check_output(cmd, input=code, text=True)
    words = re.findall(r'i32 (\d+)', next(line for line in ir.splitlines() if line.startswith('@offsets =')))
    assert len(words) == len(fields) + 2 and int(words[-2]) == 16 and int(words[-1]) <= 4120
    return dict(zip(fields, map(int, words)))


def exercise(root, profile, before):
    folder = root / (PLUS if profile == PLUS else K66)
    image = folder / ('PlayPlus_FreePlay.ppf' if profile == PLUS else 'PolyendPlay_FreePlay.ppf')
    print(profile, 'control' if before else 'candidate', hashlib.sha256(image.read_bytes()).hexdigest())
    p = Probe(root, profile)
    p.load()
    e, b = p.e, p.b
    j = p.call('cfw_jam_state')
    assert j
    at = {k: j + v for k, v in offsets(profile).items()}
    assert at['vary_links'] == j + 4020 and at['variation_tap'] == j + 4024 and at['variation_keys'] == j + 4028
    assert at['session_room'] == j + 4030 and at['gate_epoch'] == j + 4052
    app, mode, grid, buf = p.app, 0x20024000, 0x20026000, 0x20028000
    ctrl = app + b.APP_CTRL
    sel = ctrl + b.CTRL_SEL
    del e.stubs[p.sym['cfw_jam_main'] & ~1], e.stubs[p.sym['cfw_jam_stop'] & ~1]
    e.stub(p.sym['cfw_iso_watch'], lambda *_: 0)
    e.stub(p.sym['cfw_refresh_side'], lambda *_: 0)
    e.stub(b.sym('fw_sel_footer'), lambda *_: 0)
    e.stub(b.sym('fw_sel_track'), lambda cpu, target, row, state, *_:
           cpu.w32(target + b.SEL_TRACKS, (cpu.r32(target + b.SEL_TRACKS) & ~(1 << row)) | (state << row)))
    sent, warnings = [], []
    e.stub(p.sym['cfw_jam_send'], lambda cpu, ch, kind, n, vel: sent.append((ch, kind, n, vel)) or 0)
    e.stub(p.sym['cfw_toast'], lambda cpu, text, *_: warnings.append(cpu.cstr(text)) or 1)
    original = bytes(e.mu.mem_read(p.save, SIZE))
    e.write(at['session_room'], bytes(range(2)))
    e.w32(at['buf'], buf)
    e.w32(ctrl + b.CTRL_MODE, mode)
    e.w32(ctrl + b.CTRL_MODE + 0x24, mode)
    e.w32(ctrl + b.CTRL_STEP_MODE, grid)
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    e.w32(sel + b.SEL_TRACKS, 0x100)
    beat = 12288

    def publish():
        p.call('cfw_jam_main', j, app, buf)

    def tick(now, length=beat):
        p.call('cfw_jam_audio', now, length)

    def reset():
        p.call('cfw_jam_stop')
        tick(0)
        e.w8(at['write'], 0)
        e.w32(sel + b.SEL_TRACKS, 0x100)
        publish()
        sent.clear()
        warnings.clear()

    def record(row, note, now, ch=0, length=beat):
        e.w8(at['source'], 9 + row)
        p.call('cfw_jam_route', ch, note, 98, now, length)
        e.w8(at['source'], 0)

    def off(note, now, ch=0):
        p.call('cfw_loop_off', j, ch, note, now)

    def history():
        h = [struct.unpack('<IIBBBBBBBB', e.mu.mem_read(at['hist'] + i * 16, 16)) for i in range(32)]
        pos = e.r8(at['write'])
        return [r for r in h[pos:] + h[:pos] if r[4]]

    def measured(row, note, now):
        counts = [0, 0]

        def count(mu, address, size, data):
            counts[0] += 1
            counts[1] += int(mu.reg_read(UC_ARM_REG_PRIMASK) != 0)

        hook = e.mu.hook_add(UC_HOOK_CODE, count)
        try:
            record(row, note, now)
        finally:
            e.mu.hook_del(hook)
        return counts

    def freeze(rows, now, pad=33, serial=1):
        e.w32(sel + b.SEL_TRACKS, rows << 8)
        e.w32(at['request'], (serial << 16) | (rows << 8) | pad)
        tick(now)
        return e.r8(at['loop_rows'])

    def release(now):
        e.w32(at['request'], 0)
        tick(now)
        assert Counter((ch, n) for ch, k, n, _ in sent if k == 4) == Counter((ch, n) for ch, k, n, _ in sent if k == 5)
        assert not e.r8(at['frozen']) and not e.r8(at['loop_rows'])

    reset()
    record(0, 36, 128)
    off(36, 256)
    for i in range(31):
        record(1, 60 + i, 384 + 128 * i)
    assert len(history()) == 32
    cost = measured(1, 91, 4352)
    assert (history()[0][3] == 36) != before
    assert freeze(1, 4480) == (0 if before else 1)
    publish()
    if not before:
        assert not warnings and e.r8(at['loop_gap']) == 2, warnings
    for i in range(1, 97):
        tick(4480 + 128 * i)
    release(17000)
    assert [n for _, k, n, _ in sent if k == 4] == ([] if before else [36])
    print(profile, 'control' if before else 'priority', 'selected bass plus 32 neighbors', sent, 'instructions, masked', cost)
    if before:
        return

    reset()
    for i in range(32):
        record(1 if i == 31 else 0, i, 100 + i)
    cost = measured(0, 32, 132)
    assert [x[3] for x in history()] == [*range(31), 32]
    print(profile, '31-entry move, instructions and masked instructions', cost)
    cost = measured(1, 80, 133)
    assert [x[3] for x in history()] == [*range(31), 32]
    print(profile, 'all protected, neighbor refused, instructions and masked instructions', cost)
    record(0, 33, 134)
    assert [x[3] for x in history()] == [*range(1, 31), 32, 33]
    for row in (0, 1):
        for edge in (0, 1):
            assert p.call('cfw_jam_select', app + b.APP_LISTENER, 19 + 20 * row, edge)
    assert e.r8(at['loop_priority']) == 2
    record(1, 81, 134)
    assert history()[-1][3] == 81 and history()[0][3] == 2
    record(0, 82, 135)
    assert history()[-2][3] == 81
    record(0, 83, beat + 136)
    assert history()[-1][3] == 83
    assert freeze(2, beat + 137) == 0
    publish()
    assert warnings == ['Loop empty'], warnings
    release(beat + 138)
    reset()
    assert not e.r8(at['loop_gap'])
    record(0, 60, 120)
    off(60, 120)
    record(0, 60, 120)
    record(1, 61, 120, 16)
    for i in range(29):
        record(0, 70 + i, 120)
    record(1, 61, 121, 16)
    off(60, 300)
    assert [r[1] for r in history() if r[3] == 60] == [180, 0]
    assert history()[-1][1] == 0
    off(61, 500, 16)
    assert history()[-1][1] == 379
    assert freeze(1, 128) == 1
    assert freeze(1, 256, 41, 2) == 1
    release(384)
    publish()
    assert not warnings
    record(0, 49, 512)
    freeze(1, 640)
    publish()
    assert warnings == ['Loop short']
    release(768)
    reset()
    for i in range(33):
        record(1 if i else 0, 40 + i, i + 1, length=0)
    assert len(history()) == 32 and history()[0][3] == 41
    reset()
    record(0, 81, 0xffffff80)
    for i in range(32):
        record(1, i, 128)
    assert history()[0][3] == 81
    e.w32(at['classic'], 1)
    publish()
    assert not e.r8(at['loop_priority'])
    e.w32(at['classic'], 0)
    e.w8(sel + b.SEL_SYNTH_BANK, 0)
    publish()
    assert not e.r8(at['loop_priority'])
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    publish()
    assert e.r8(at['loop_priority']) == 1
    e.w32(ctrl + b.CTRL_MODE, grid)
    publish()
    assert not e.r8(at['loop_priority'])
    e.w32(ctrl + b.CTRL_MODE, mode)
    for base in (0x007fff80, 0xffffff80):
        for age in (beat, beat + 128):
            reset()
            record(0, 29, base)
            for k in range(32):
                record(0, 30 + k, (base + 128) & 0xffffffff)
            assert e.r8(at['loop_gap']) == 1
            assert freeze(1, (base + age) & 0xffffffff) == 1
            publish()
            assert warnings == (['Loop short'] if age == beat else []), warnings
            assert freeze(1, (base + age + 128) & 0xffffffff, 41, 2) == 1
            publish()
            assert warnings == (['Loop short'] if age == beat else [])
            release((base + age + 256) & 0xffffffff)
    print(profile, 'PASS exact beat, block and sample wrap, no warning on resize')
    for pad in (33, 40):
        reset()
        for k in range(32):
            record(0, k, 128)
        record(1, 84, 640)  # refused neighbor
        assert e.r8(at['loop_gap']) == 2
        e.w32(sel + b.SEL_TRACKS, 512)
        publish()
        record(1, 85, 2048)
        assert freeze(2, 2176, pad) == 2
        publish()
        assert warnings == (['Loop short'] if pad == 33 else []), warnings
        release(2304)
    print(profile, 'PASS refused row after selection change, short cut excludes earlier gap')
    reset()
    for k in range(32):
        record(0, k, 128)
    record(1, 70, 256)
    tick(384)
    tick(384 + beat)
    assert not e.r8(at['loop_gap'])
    now = 256 + 65536 * 128
    record(1, 71, now)
    assert freeze(2, now + 128) == 2
    publish()
    assert not warnings
    release(now + 256)
    # Eight four-note chords in one block, against a full ring of priority notes.
    reset()
    for k in range(31):
        record(0, k, 128)
    record(1, 31, 128)
    costs = [measured(i // 4, 32 + i, 256) for i in range(32)]
    assert history()[-1][3] == 35 and e.r8(at['loop_gap']) == 255
    assert freeze(255, 384) == 1
    publish()
    assert warnings == ['Loop short'], (warnings, e.r16s(at['loop_cue']), e.r32(at['request']))
    for i in range(1, 120):
        tick(384 + 128 * i)
    release(384 + 120 * 128)
    assert {n for _, k, n, _ in sent if k == 4} == {*range(3, 31), *range(32, 36)}
    print(profile, 'eight rows x four attacks, total, masked total, longest mask', sum(c[0] for c in costs),
          sum(c[1] for c in costs), max(c[1] for c in costs))
    # The longest individual shift is not the largest cumulative workload.
    # This ordering moves the same protected 16 entries sixteen times.
    reset()
    for k in range(32):
        record(k // 16, 36 + k, 128 if k < 16 else 256)
    costs = [measured(0, 68 + k, 384) for k in range(16)]
    expected = [*range(36, 52), *range(68, 84)]
    assert [r[3] for r in history()] == expected and e.r8(at['loop_gap']) == 2
    assert freeze(1, 512) == 1
    publish()
    assert not warnings
    for i in range(1, 120):
        tick(512 + 128 * i)
    release(512 + 120 * 128)
    assert sorted(n for _, k, n, _ in sent if k == 4) == expected
    print(profile, '16 old + 16 other + 16 new, total, masked total, longest mask', sum(c[0] for c in costs),
          sum(c[1] for c in costs), max(c[1] for c in costs))

    # Synthetic upper bound for 32 calls, independent of the number of
    # voices a row can actually produce. One eviction per call can move
    # all 31 protected entries again. Check every FIFO across a full wrap.
    reset()
    for k in range(31):
        record(0, k, 128)
    record(1, 31, 256)
    costs = []
    for k in range(32):
        costs.append(measured(1, 32 + k, 384))
        assert [r[3] for r in history()] == [*range(31), 32 + k]
        assert e.r8(at['loop_gap']) == 2
    assert freeze(1, 512) == 1
    publish()
    assert not warnings
    for i in range(1, 120):
        tick(512 + 128 * i)
    release(512 + 120 * 128)
    assert sorted(n for _, k, n, _ in sent if k == 4) == list(range(31))
    print(profile, '31 protected + 32 replacements, total, masked total, longest mask',
          sum(c[0] for c in costs), sum(c[1] for c in costs), max(c[1] for c in costs))

    # The per-port cap must still hold while all 32 voices get turns.
    for tempo in (beat, 22050):
        reset()
        for k in range(32):
            record(0, 36 + k, 128, length=tempo)
        e.w32(at['request'], 0x10128)  # row one, Loop 1/128
        sounding, attacks = set(), Counter()
        for i in range(96):
            start = len(sent)
            tick(512 + i * 128, tempo)
            assert e.r8(at['loop_rows']) == 1
            assert sum(k == 4 for _, k, _, _ in sent[start:]) <= 2
            for ch, kind, n, _ in sent[start:]:
                assert ch == 0 and 36 <= n < 68
                if kind == 4:
                    assert n not in sounding
                    sounding.add(n)
                    attacks[n] += 1
                else:
                    assert kind == 5
                    sounding.remove(n)
        assert all(e.r8(at['hist'] + 16 * k + 14) != 255 for k in range(32))
        start = len(sent)
        release(512 + 96 * 128)
        assert {n for _, k, n, _ in sent[start:] if k == 5} == sounding
        assert len(attacks) == 32 and max(attacks.values()) - min(attacks.values()) <= 1
        assert sum(attacks.values()) == (192 if tempo == beat else 190)
        print(profile, 'PASS Loop 1/128, samples per beat, eligible, sounded, skipped, attacks, released at exit',
              tempo, 32, len(attacks), 32 - len(attacks), sum(attacks.values()), len(sounding))
    reset()
    e.w32(sel + b.SEL_TRACKS, 768)
    publish()
    for k in range(32):
        record(0 if k != 1 else 1, 36 + k, 128)
    e.w32(grid + b.MODE_MUTE, 512)
    publish()
    assert e.r8(at['mute']) == 2 and e.r8(at['loop_priority']) == 3
    record(1, 68, 256)
    record(0, 69, 256)
    assert [r[3] for r in history()] == [36, *range(38, 68), 69]
    assert e.r8(at['loop_gap']) == 2
    print(profile, 'PASS selected muted row loses priority and cannot add attacks')
    assert original == bytes(e.mu.mem_read(p.save, SIZE)) and bytes(e.mu.mem_read(at['session_room'], 2)) == bytes(range(2))
    print(profile, 'PASS priority, eviction, same-block selection, Off pairing, wrap, release, recapture, empty, Stop, project bytes')


def transition(root, profile):
    """Use the real project switch and audio release path with the foreground editor open."""
    from test_j44_sets import Sets
    p = Sets(root, profile)
    p.start({}, False)
    e, b = p.e, p.b
    j = p.call('cfw_jam_state')
    at = {k: j + v for k, v in offsets(profile).items()}
    ctrl = p.app + b.APP_CTRL
    sel = ctrl + b.CTRL_SEL
    mode, grid = 0x20024000, 0x20026000
    del e.stubs[p.sym['cfw_jam_main'] & ~1]
    e.stub(p.sym['cfw_iso_watch'], lambda *_: 0)
    e.w32(ctrl + b.CTRL_MODE, mode)
    e.w32(ctrl + b.CTRL_MODE + 0x24, mode)
    e.w32(ctrl + b.CTRL_STEP_MODE, grid)
    e.w8(sel + b.SEL_SYNTH_BANK, 1)
    e.w32(sel + b.SEL_TRACKS, 0x100)
    p.tick()
    sent = []
    e.stub(p.sym['cfw_jam_send'], lambda cpu, ch, kind, n, vel: sent.append((ch, kind, n, vel)) or 0)
    p.call('cfw_jam_audio', 0, 12288)
    assert e.r8(at['loop_priority']) == 1
    e.w8(at['source'], 9)
    p.call('cfw_jam_route', 2, 55, 96, 128, 12288)
    e.w8(at['source'], 10)
    for k in range(32):
        p.call('cfw_jam_route', 2, k, 96, 256, 12288)
    e.w8(at['source'], 0)
    e.w32(at['request'], 0x10321)
    p.call('cfw_jam_audio', 12416, 12288)
    assert e.r8(at['frozen']) and e.r8(at['loop_rows']) == 3
    assert e.r8(at['loop_gap']) == 2 and e.r16s(at['loop_cue'])
    assert sent == [(2, 4, 55, 96)], sent
    # Change to the grid before opening another project. Never deliver a stale toast.
    e.w32(ctrl + b.CTRL_MODE, grid)
    e.w32(sel + b.SEL_TRACKS, 0)
    p.warnings.clear()
    p.switch('Factory')
    assert not p.warnings and sent == [(2, 4, 55, 96)]
    assert not e.r8(at['loop_priority']) and not e.r32(at['request'])
    assert not e.r8(at['loop_rows']) and e.r8(at['frozen'])
    for now in (12544, 12672):
        p.call('cfw_jam_audio', now, 12288)
    assert sent == [(2, 4, 55, 96), (2, 5, 55, 0)], sent
    assert not e.r8(at['loop_gap']) and not e.r16s(at['loop_cue']) and not e.r8(at['frozen'])
    assert not any(e.r8(at['hist'] + 16 * i + 10) for i in range(32))
    e.w32(at['request'], 0x20121)
    p.call('cfw_jam_audio', 12800, 12288)
    assert not e.r8(at['loop_rows']) and len(sent) == 2
    print(profile, 'PASS project open while frozen, one deferred release, no old attack, gap or message')


if __name__ == '__main__':
    for target in (PLUS, RT, K66):
        exercise(Path(sys.argv[1]), target, True)
        exercise(Path(sys.argv[2]), target, False)
        transition(Path(sys.argv[2]), target)
