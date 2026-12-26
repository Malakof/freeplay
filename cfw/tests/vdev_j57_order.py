#!/usr/bin/env python3
"""J57a on the virtual Play. Use a fresh clone per invocation.

vdev_j57_order.py IMAGE.ppf [--long|--64|--refuse|--changes|--restart]
Default: early/late steps, Repeat and fast restart. --long: references 1
and 16 over 15 against 16. --64: 257 ranks including Repeat at both
ends of a 64-step row. --refuse: speed, length, Reverse and Perform.
--changes: keyboard, Live Rec, variation and pattern changes. Only the
option, track and note fixtures are written directly. The transport runs
the stock scheduler. Gate output and menu gestures have separate tests.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import boards
from trace_fill_order import hook_triggers
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
from vdev_jam import main, link_symbol, device
from vdev_midifx import BTN_BACK, BTN_BOT, BTN_PLAY, PLAY
import hle


# Transient fields of struct jam, never read from the saved project.
AUTO_LEN, AUTO_REF, AUTO_STARTED = 1465, 4076, 4080
BTN_PAT, BTN_PERFORM, BTN_VIEW = 2, 9, 11


def stopped_observer(v, ppf):
    # Observe the actual return of the transport query inside the edit
    # lock, before the foreground writes READY. Its result is independent
    # of the Auto Fill state, unlike testing auto_len before and after Play.
    main_pc = link_symbol(ppf, 'auto_arm') & ~1
    fields = [line.split() for path in Path(ppf).parent.glob('link*.map')
              for line in path.read_text().splitlines() if 'auto_arm' in line or 'cfw_seq_playing' in line]
    size, = (int(r[2], 16) for r in fields if r[0] == 'section' and r[3] == '.text.auto_arm'
             and int(r[1], 16) == main_pc)
    sites = sorted(int(r[1], 16) for r in fields if r[0] == 'reloc' and r[2:4] == ['THM_CALL', 'cfw_seq_playing']
                   and main_pc <= int(r[1], 16) < main_pc + size)
    assert len(sites) == 2, sites
    stops = []

    def result(cpu):
        if not (cpu.mu.reg_read(UC_ARM_REG_R0) & 1):
            stops.append(getattr(cpu, 'audio_blocks', 0))

    v.hook_addr(sites[1] + 4, result)
    return stops


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    j = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    buf = v.r32(j)
    stride = b.BUF_TRACK_STRIDE
    tracks = [v.call_fn(d.vfn(buf, 0), buf, t) for t in range(16)]
    pm = v.profile['app'] + b.APP_PATMGR
    seq = v.r32(v.profile['app'] + b.APP_SEQ_PTR)
    log = []
    pending = []
    phase = 'boot'

    def playing():
        return bool(v.call_fn(d.vfn(seq, b.SEQ_VT_PLAYING), seq) & 1)

    def length():
        return v.mu.mem_read(j + AUTO_LEN, 1)[0]

    def snapshot():
        return (bytes(v.mu.mem_read(j + AUTO_LEN, 3)),
                bytes(v.mu.mem_read(j + AUTO_STARTED, 18)))

    def incoming(cpu, site, caller):
        st = cpu.mu.reg_read(UC_ARM_REG_R0)
        ctx = cpu.mu.reg_read(UC_ARM_REG_R1)
        t, rest = divmod(ctx - buf - b.BUF_CTX, stride)
        i, rem = divmod(st - ctx + b.BUF_CTX - b.BUF_STEP0, b.BUF_STEP_SIZE)
        assert not pending, pending
        pending.append((site, t if not rest else -1, i if not rem and 0 <= i < 64 else -1,
                        ctx, caller, snapshot()))

    def after(cpu):
        # The real grid wrapper has already advanced state. Sample before
        # stock can change the playhead or enter a subsequent track.
        site, t, i, ctx, caller, before = pending.pop()
        state, rows = snapshot()
        if site != 'grid':
            assert (state, rows) == before, (phase, site, before, state, rows)
        log.append((phase, cpu.audio_blocks, site, t, i, state[0], int.from_bytes(state[1:], 'little'),
                    int.from_bytes(rows[:2], 'little'), rows[2:].hex(), ctx, caller, before[0][0]))

    hook_triggers(v, ppf, incoming, require_split=True)
    v.hook_addr(link_symbol(ppf, 'cfw_jam_trigger') & ~1, after)

    def set_size(t, n):
        tr = tracks[t]
        v.call_fn(d.vfn(tr, 0x28), tr, n)
        assert v.call_fn(d.vfn(tr, b.TRACK_VT_LEN), tr) == n

    def note(t, step, shift=0, repeat=0):
        st = d.step(t, step)
        v.call_fn(d.vfn(st, 8), st, 1)
        for key, value in [(0, 94), (1, 24), (6, 48 + t), (9, 0), (20, shift), (16, repeat), (17, 1)]:
            v.call_fn(d.vfn(st, 0x10), st, key, value)
        assert d.is_on(t, step) and d.param(t, step, 20) == shift

    def tap(key, ms=65):
        s.tap(key, hold_ms=35, after_ms=ms)

    def pad(row, col, ms=70):
        s.pad(row, col, hold_ms=40, after_ms=ms)

    def arm(ref):
        assert not playing() and v.r32(j) == buf
        v.w32(j + AUTO_REF, ref)
        s.run_ms(50)
        assert length() == 255, (phase, 'arm', length())

    def start(label, ref=1, ms=62):
        nonlocal phase
        phase = label
        arm(ref)
        first = len(log)
        tap(BTN_PLAY, ms)
        assert playing() and len(log) > first and 1 <= length() <= 64, (label, length())
        assert v.r32(j + AUTO_REF) == ref
        return first

    def stop():
        tap(BTN_PLAY)
        assert not playing() and not pending

    def verify(first, lengths, n, last_rank, repeat=False, shifted=False):
        # Rank is independent of playhead ordering, event+10, and the CFW
        # counters under test. Every physical step consumes exactly one.
        counts = Counter()
        due = {}
        events = Counter()
        for row in log[first:]:
            label, block, site, t, i, size, mask, started, positions, *_ = row
            if site == 'step':
                continue
            assert 0 <= t < 16 and size == n, row
            if site == 'grid':
                due[t, counts[t]] = block
                counts[t] += 1
            rank = counts[t] - 1
            events[site, t, rank] += 1
            assert rank >= 0 and i == rank % lengths[t], (rank, row)
            assert started & (1 << t), row
            assert bool(mask & (1 << t)) == (rank // n % 4 == 3), (rank, row)
            assert bytes.fromhex(positions)[t] == (rank + 1) % (4 * n), (rank, row)
        assert len(counts) == 16 and min(counts.values()) > last_rank, (phase, counts)
        if repeat:
            for t in ((9, 15) if n == 64 else (9,)):
                for rank in (3*n - 1, 3*n, 4*n - 1, 4*n):
                    assert events['repeat', t, rank] == 2, (phase, rank, events['repeat', t, rank])
        if shifted:
            for rank in (3*n, 4*n) if last_rank >= 4*n else (3*n,):
                assert due[8, rank] < due[0, rank] < due[15, rank], (phase, rank, due)
        if not shifted and last_rank >= 4 * n:
            for rank in (3*n - 1, 3*n, 4*n - 1, 4*n):
                assert len({due[t, rank] for t in range(16)}) == 1, (phase, rank)
                print(phase, 'rank', rank, 'grid block', due[15, rank], 'Fill', rank // n % 4 == 3)
        print('PASS', phase, 'length', n, 'grid', sum(counts.values()),
              'repeat', sum(k for (site, _, _), k in events.items() if site == 'repeat'),
              'first Fill blocks', [due[t, 3*n] for t in (0, 8, 15)] if last_rank >= 3*n else [], flush=True)

    def order():
        nonlocal phase
        if '--long' in sys.argv or '--64' in sys.argv:
            # Turn project tempo up to 400 BPM without changing any track speed.
            for _ in range(3):
                s.turn(100, after_ms=70)
        if '--64' in sys.argv:
            sizes = [64] * 16
            sizes[7] = 15
            for t, n in enumerate(sizes):
                set_size(t, n)
            for t in (9, 15):
                for i in (0, 63):
                    note(t, i, repeat=1)
            first = start('ref-64', 16, 9850)
            verify(first, sizes, 64, 256, repeat=True)
            stop()
            return
        if '--long' in sys.argv:
            sizes = [15] + [16] * 15
            set_size(0, 15)
            for ref in (1, 16):
                n = sizes[ref - 1]
                first = start(f'ref-{ref}', ref, 4 * n * 38 + 60)
                verify(first, sizes, n, 4*n)
                stop()
            return
        observed = stopped_observer(v, ppf)
        for t in range(16):
            set_size(t, 2)
        # Fill-only step on sample 1. Its stock call must occur on turn 4
        # and stay absent at restart, including the shortest restart.
        sample = d.step(0, 0)
        v.call_fn(d.vfn(sample, 8), sample, 1)
        v.mu.mem_write(sample + b.STEP_CX2, b'\x03')
        v.mu.mem_write(sample + b.STEP_MASK + 3, b'\xee')  # on, Gate 0x1f003
        assert d.is_on(0, 0) and v.call_fn(link_symbol(ppf, 'cfw_gate_of'), sample) == 3
        accents = []

        def stock(cpu):
            if cpu.mu.reg_read(UC_ARM_REG_R0) == sample:
                accents.append((phase, cpu.audio_blocks))

        v.hook_addr(b.code('fw_trigger_step'), stock)
        note(8, 0, -9)
        note(15, 0, 9)
        for i in range(2):
            note(9, i, repeat=1)
        first = start('micro-repeat', 16, 1100)
        verify(first, [2] * 16, 2, 8, repeat=True, shifted=True)
        assert observed and len(accents) == 1, (observed, accents)
        assert accents[0][1] == next(row[1] for row in log if row[3] == 0 and row[6] & 1)
        for label, wait, play_ms in [('fast-restart', 1, 850), ('stop-during-fill', 1, 1100),
                                      ('normal-restart', 65, 1100)]:
            if label == 'stop-during-fill':
                assert v.mu.mem_read(j + AUTO_LEN + 1, 1)[0] & 1
            observed.clear()
            s.tap(BTN_PLAY, hold_ms=wait, after_ms=wait)
            assert not playing()
            prior = len(observed)
            if label == 'fast-restart':
                assert prior == 0, 'foreground already armed before the quick Play press'
            phase = label
            first, hits = len(log), len(accents)
            tap(BTN_PLAY, play_ms)
            assert playing() and len(log) > first
            print(label, 'stops before Play', prior, 'confirmed stops', observed,
                  'first grid', log[first][:8], flush=True)
            assert observed and log[first][-1] == 255 and length() == 2, log[first]
            assert not log[first][6] and len(accents) == hits + 1, (accents, log[first])
            assert accents[-1] == (label, next(row[1] for row in log[first:] if row[3] == 0 and row[6] & 1))
            verify(first, [2] * 16, 2, 6 if play_ms < 1000 else 8, shifted=True)
        stop()

    def restart():
        # Dispatch straight to the linked input hook. No foreground tick
        # can run between release and the next press. The stopped Live Rec
        # flag is a fixture so this also exercises hosts that disarm on Stop.
        nonlocal phase
        mode = v.r32(d.ctrl + b.CTRL_STEP_MODE)
        listener = v.profile['app'] + b.APP_LISTENER
        button = link_symbol(ppf, 'cfw_in_button')
        observed = stopped_observer(v, ppf)
        for t in range(16):
            set_size(t, 2)
        v.w32(j + AUTO_REF, 1)
        for rec in (1, 0):
            phase = 'restart-live-rec' if rec else 'restart-no-tick'
            assert not playing()
            v.mu.mem_write(mode + b.MODE_LIVE_REC, bytes([rec]))
            v.mu.mem_write(j + AUTO_LEN, bytes(3))
            observed.clear()
            first = len(log)
            assert not observed and not length()
            v.call_fn(button, listener, BTN_PLAY, b.IN_PRESS, 0)
            assert bool(observed) == (not rec) and length() == (0 if rec else 255), (phase, observed, length())
            v.call_fn(button, listener, BTN_PLAY, b.IN_RELEASE, 0)
            s.run_ms(240 if rec else 1120)
            assert playing() and len(log) > first
            if rec:
                assert not length() and all(not row[5] and not row[6] for row in log[first:])
            else:
                assert log[first][-1] == 255
                verify(first, [2] * 16, 2, 8)
                # No foreground tick between the four edges. Play+ may
                # dispatch the transport change on its audio callback.
                observed.clear()
                for running in (False, True):
                    for edge in (b.IN_PRESS, b.IN_RELEASE):
                        v.call_fn(button, listener, BTN_PLAY, edge, 0)
                    if not running:
                        for _ in range(16):
                            if not playing():
                                break
                            v.irq_handlers[v.profile.get('audio_irq', 0)](v)
                        assert not playing() and not observed, (playing(), observed)
                assert len(observed) == 1 and length() == 255, (observed, length())
                begin = len(log)
                s.run_ms(200)
                assert playing() and len(log) > begin and log[begin][-1] == 255 and length() == 2
                verify(begin, [2] * 16, 2, 0)
                scratch = 0x0ffe1000
                v.mu.mem_map(scratch, 4096)
                v.w32(scratch, 6)
                v.w32(scratch + 4, 123 << 16)
                assert not v.call_fn(link_symbol(ppf, 'cfw_mfx_msg'), scratch + 8, scratch,
                                     b.sym('fw_midi_jack'), 0)
                s.run_ms(275)
                assert playing() and not length()
                print('PASS immediate Stop and Play, CC123 while running', flush=True)
            print('PASS', phase, 'stopped queries', observed, 'initial grid', log[first][:8], flush=True)
            stop()

    def rejected():
        assert playing() and length() == 0, (phase, length(), log[-1:])
        first = len(log)
        s.run_ms(145)
        assert len(log) > first and all(not row[5] for row in log[first:]), (phase, log[first:first+2])
        print('PASS', phase, 'manual until Stop', flush=True)
        stop()

    def refuse():
        nonlocal phase
        for t, tr in enumerate(tracks):
            set_size(t, 3)
            v.call_fn(d.vfn(tr, 0xc), tr, 2, 1)
        phase = 'uniform double speed'
        arm(1)
        tap(BTN_PLAY)
        assert log and all(not row[5] for row in log)
        for tr in tracks:
            v.call_fn(d.vfn(tr, 0xc), tr, 1, 1)
        rejected()
        tr = tracks[15]
        start('slower non-reference')
        v.call_fn(d.vfn(tr, 0xc), tr, 1, 2)
        s.run_ms(45)
        assert length() == 0
        v.call_fn(d.vfn(tr, 0xc), tr, 1, 1)
        rejected()
        start('runtime direction flag')
        v.mu.mem_write(tr + 0x60, b'\x01')
        s.run_ms(40)
        assert length() == 0
        v.mu.mem_write(tr + 0x60, b'\x00')
        rejected()
        for t in (0, 15):
            start(f'resize track {t+1}')
            set_size(t, 2)
            if t:
                set_size(14, 4)  # Keep the sum constant on two non-reference tracks.
            s.run_ms(40)
            assert length() == 0
            set_size(t, 3)
            set_size(14, 3)
            rejected()
        pad(0, 19)
        assert v.r32(d.sel + b.SEL_TRACKS) == 1
        start('Reverse')
        s.touch(10, hold_ms=55, after_ms=80)
        tap(BTN_BOT)
        s.knob(10, 1, after_ms=80)
        tr = tracks[0]
        assert v.call_fn(d.vfn(tr, 0x20), tr) == 1 and length() == 0
        s.knob(10, -1, after_ms=80)
        assert v.call_fn(d.vfn(tr, 0x20), tr) == 0
        rejected()
        tap(BTN_BACK)
        tap(BTN_PERFORM)
        start('Perform Rearrange')
        override = v.r32(tr + (0xb4 if PLAY else 0xc0)) + 0x164
        v.inputs.pad(3, 6, 0)
        s.run_ms(92)
        assert v.mu.mem_read(override, 1)[0] and length() == 0
        v.inputs.pad(3, 6, 1)
        s.run_ms(65)
        # Stock can latch Rearrange after a short tap. Check Jam's
        # rejection both on release and after explicitly leaving Perform.
        release = bytes(v.mu.mem_read(override, 2))
        assert length() == 0
        tap(BTN_PERFORM)
        print('Rearrange override on release/exit', release.hex(),
              bytes(v.mu.mem_read(override, 2)).hex(), flush=True)
        rejected()

    def changes():
        nonlocal phase
        for t in range(16):
            set_size(t, 3)
        pad(0, 0)
        pad(0, 19)
        tap(BTN_VIEW)
        tap(BTN_VIEW)
        first = start('keyboard')
        pad(7, 0)
        assert any(r[2] == 'step' for r in log[first:]) and length() == 3
        verify(first, [3] * 16, 3, 0)
        phase = 'Live Rec'
        tap(BTN_BACK)
        assert length() == 0
        first = len(log)
        pad(7, 4)
        assert any(r[2] == 'step' and r[4] >= 0 for r in log[first:])
        tap(BTN_BACK)
        rejected()
        tap(BTN_VIEW)
        pad(0, 18)
        start('variation')
        pad(0, 1, 445)
        assert v.call_fn(d.vfn(tracks[0], 0x64), tracks[0]) == 1
        assert v.r32(j) == buf and v.r32(pm + b.PM_PLAYING) == 0
        rejected()
        pad(0, 0, 170)
        pad(0, 18)
        tap(BTN_PAT)
        first = start('pattern')
        pad(0, 1, 540)
        new = v.r32(j)
        assert new != buf and v.r32(pm + b.PM_PLAYING) == 1
        group = [r for r in log[first:] if r[9] == new + b.BUF_CTX]
        assert group and not group[0][5], group[:1]
        rejected()

    hle.enable_audio(v)
    try:
        if '--restart' in sys.argv:
            restart()
        elif '--refuse' in sys.argv:
            refuse()
        elif '--changes' in sys.argv:
            changes()
        else:
            order()
        assert not pending and not v.stopped
        return True
    finally:
        with (work / 'j57-order.json').open('w') as f:
            json.dump(log, f)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) < 2 or sys.argv[2:] not in ([], ['--long'], ['--64'], ['--refuse'], ['--changes'], ['--restart']):
        raise SystemExit('Run without -O: vdev_j57_order.py IMAGE.ppf [--long|--64|--refuse|--changes|--restart]')
    main(run)
