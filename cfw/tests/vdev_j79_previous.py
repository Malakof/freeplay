#!/usr/bin/env python3
"""J79. Run one fresh virtual boot per bank and scenario.

A 64-note fixture uses stock setters. All gestures use the emulated panel.
The playback case checks the emulated MIDI Jack. No rendered audio is used.
"""

from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

import boards
import viewer
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_SP
from vdev_jam import device, link_symbol, main, midi, vary_mode


def digest(data):
    return sha256(data).hexdigest()


def run(ppf, work):
    bank = 'midi' if '--midi' in sys.argv or '--play' in sys.argv else 'sample'
    case = 'contexts' if '--contexts' in sys.argv else 'play' if '--play' in sys.argv else 'compare'
    t = 8 if bank == 'midi' else 0
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    rnd = d.ctrl + b.CTRL_RND
    thin = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    assert thin and b.NUM_TRACKS == 16 and b.NUM_STEPS == 64

    def read(address, size):
        return bytes(v.mu.mem_read(address, size))

    def seed():
        return v.r32(rnd + b.RND_SEED)

    def dose():
        return v.r32(rnd + b.RND_AMOUNT)

    def byte(address):
        return read(address, 1)[0]

    save, hg, bg, shift = 4, b.BTN_TOP, b.BTN_BOT, b.BTN_SHIFT
    pct100 = 0x3F800000

    def button(key, up, wait=55):
        v.inputs.button(key, int(up))
        s.run_ms(wait)

    def tap(key, duration=38, wait=91):
        s.tap(key, hold_ms=duration, after_ms=wait)

    def touch(knob):
        s.touch(knob, hold_ms=38, after_ms=100)

    def turn(delta):
        s.knob(9, delta, after_ms=125)

    def frame():
        chars = []
        for (word,) in struct.iter_unpack('<I', v.eve.last_dl):
            if word >> 24 == 0:
                break
            if word >> 30 == 2:
                chars.append(chr(word & 127))
        return ''.join(chars)

    if t:
        midi(d)
        s.knob(2, -40, after_ms=110)
    s.pad(0, 0, hold_ms=45, after_ms=105)
    pv = v.r32(d.sel + b.SEL_PVIEW)
    track = v.call_fn(d.vfn(pv, 0), pv, t)
    v.call_fn(d.vfn(track, 0x28), track, 64)
    assert v.call_fn(d.vfn(track, b.TRACK_VT_LEN), track) == 64
    cells = [d.step(t, i) for i in range(64)]
    source = [48, 52, 55, 60] * 16
    for i, st in enumerate(cells):
        v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
        fields = [(6, source[i]), (0, (80 if t else 6400) + i % 4), (20, i % 4)]
        if t:
            fields.extend([(b.SP_CHORD, 0), (b.SP_DEVICE, 0)])
        for key, value in fields:
            v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, key, value)
    s.pad(0, b.SELECT_COL, hold_ms=44, after_ms=125)

    def grid():
        assert pv == v.r32(d.sel + b.SEL_PVIEW)
        return b''.join(
            read(pv + b.BUF_STEP0 + k * b.BUF_TRACK_STRIDE, 64 * b.BUF_STEP_SIZE) for k in range(16)
        )

    def pairs():
        base = v.r32(d.sel + b.SEL_PAIRS)
        count = v.r32(base + 0x800)
        assert count <= 1024
        return read(base, 2 * count)

    def preview():
        # Set the stock modulator's fifth argument (action flag) on its scratch stack.
        scratch = (v.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7
        old = v.r32(scratch)
        try:
            v.w32(scratch, 0)
            return [v.call_fn(v.r32(v.r32(rnd)), rnd, st, b.SP_NOTE, n) for n, st in zip(source, cells)]
        finally:
            v.w32(scratch, old)

    def stored():
        return [d.param(t, i, b.SP_NOTE) for i in range(64)]

    original, selection = grid(), pairs()
    assert len(selection) == 128 and set(zip(selection[::2], selection[1::2])) == {(t, i) for i in range(64)}
    assert stored() == source
    events, applies, rerolls = [], [], []
    v.hook_addr(link_symbol(ppf, 'cfw_rnd_apply') & ~1, lambda cpu: applies.append([seed(), dose()]))
    v.hook_addr(b.code('fw_rnd_reroll'), lambda cpu: rerolls.append(seed()))
    v.mu.ctl_flush_tb()
    evidence = dict(
        profile=b.profile,
        image=digest(Path(ppf).read_bytes()),
        suite=digest(Path(__file__).read_bytes()),
        bank=bank,
        case=case,
        source=source,
        original=digest(original),
        events=events,
        applies=applies,
        rerolls=rerolls,
    )

    def check(label, kind='active', *, shot=False, data=None, selected=True):
        index = v.r32(thin + 4)
        assert index in (0, 1)
        plan = read(thin + 8 + index * 1040, 1040)
        pointer, draw, amount, mode = struct.unpack_from('<IIII', plan)
        values, src, context = plan[16:80], plan[80:144], plan[144:]
        keys, steps = pairs(), grid()
        mask = v.r32(d.sel + b.SEL_TRACKS) & 0xFFFF
        text = frame()
        rec = dict(
            label=label,
            ms=v.ms,
            seed=seed(),
            dose=dose(),
            mode=mode,
            published=amount,
            plan=digest(plan),
            map=digest(values),
            grid=digest(steps),
            selected=len(keys) // 2,
            mask=mask,
            pairs=digest(keys),
            screen=text,
            applies=len(applies),
            rerolls=len(rerolls),
        )
        events.append(rec)
        if shot:
            s.shot(str(work / (label + '.png')))
        print(
            label,
            seed(),
            hex(dose()),
            hex(amount),
            'pairs',
            len(keys) // 2,
            'apply',
            len(applies),
            'rerolls',
            len(rerolls),
            'grid',
            rec['grid'][:8],
            text,
            flush=True,
        )
        assert not v.stopped and bool(byte(d.sel + b.SEL_SYNTH_BANK)) == bool(t)
        if selected:
            assert keys == selection and mask == 1 << t, rec
        assert steps == (original if data is None else data), rec
        if kind == 'active':
            assert (pointer, draw, amount, mode) == (pv, seed(), pct100, vary_mode(t))
            assert dose() == amount
            assert src == bytes(128 + n for n in source)
            assert context == bytes([t + 1, 64] + [255] * 8 + [1]).ljust(len(context), b'\0')
            assert set(values) <= set(src)
            rec['notes'] = [n - 128 for n in values]
            assert preview() == rec['notes'] and not v.stopped
        elif kind == 'zero':
            assert amount == 0 and abs(struct.unpack('<f', struct.pack('<I', dose()))[0]) < 0.005
            assert preview() == source and not v.stopped
        elif kind == 'off':
            assert not amount
        else:
            assert kind == 'partial'
            assert pointer == pv and amount == dose() and draw == seed()
            assert 0 < amount < pct100 and mode == vary_mode(t)
            assert preview() == [n - 128 if n else orig for n, orig in zip(values, source)]
        return plan

    def leds():
        pixels = viewer.leds(v)
        assert len(pixels) == 160
        return pixels

    def stock():
        # The randomizer through Amount, apart from the one active seed.
        return (
            read(rnd, b.RND_SEED) + read(rnd + b.RND_SEED + 4, b.RND_AMOUNT - b.RND_SEED),
            read(d.ctrl + b.CTRL_UNDO, b.CTRL_KNOB - b.CTRL_UNDO),
        )

    def reroll():
        tap(bg)
        prior, calls = seed(), len(rerolls)
        turn(1)
        assert seed() != prior and rerolls[calls:] == [prior] and not applies
        tap(hg)
        assert 'Vary B' in frame(), frame()

    def gesture():
        button(hg, False)
        s.turn(1, after_ms=95)
        button(hg, True, 90)

    def toggle(label, side, expected, shot=False):
        before, calls, prior, pixels = stock(), len(rerolls), seed(), leds()
        writes = []
        irq, depth = v.profile.get('audio_irq', 0), b.sym('fw_edit_lock_depth')

        def observe(mu, access, addr, size, value, user):
            masked = v.irq_blocked(irq) or not v.nvic_enabled(irq)
            writes.append((addr, value, v.r32(depth), bool(masked)))

        # Watch physical writes to the seed and publication index while the
        # input is handled. Other foreground ticks also publish an index.
        addresses = (rnd + b.RND_SEED, thin + 4)
        hooks = [v.mu.hook_add(UC_HOOK_MEM_WRITE, observe, begin=a, end=a) for a in addresses]
        try:
            v.mu.ctl_flush_tb()
            gesture()
        finally:
            for hook in hooks:
                v.mu.hook_del(hook)
            v.mu.ctl_flush_tb()
        print('publication', writes, flush=True)
        assert [x[1] for x in writes if x[0] == addresses[0]] == [seed()]
        assert all(level == 1 and masked for _, _, level, masked in writes)
        j = next(i for i, x in enumerate(writes) if x[0] == addresses[0])
        assert writes[j + 1][0] == addresses[1]
        assert prior != seed() and len(rerolls) == calls and not applies
        assert stock() == before, 'Randomize fields or Undo changed'
        assert leds() == pixels, 'Pad or sidebar LEDs changed'
        assert check(label, shot=shot) == expected
        assert 'Vary ' + side in frame(), frame()

    touch(9)
    tap(bg)
    turn(40)
    tap(hg)
    turn(100)
    first = check('initial')
    assert 'Vary' in frame() and 'RANDOMIZE100%' in frame()
    if case == 'compare':
        reroll()
        second = check('second')
        assert first[16:80] != second[16:80]
        assert first[80:] == second[80:]
        toggle('previous', 'A', first, True)
        toggle('current', 'B', second, True)
        toggle('previous-again', 'A', first)
        assert not applies
        expected = [n - 128 for n in first[16:80]]
        fixed = seed()
        tap(save, wait=182)
        printed = grid()
        check('saved', 'off', data=printed)
        assert applies == [[fixed, pct100]] and not dose() and seed() != fixed
        assert stored() == expected and printed != original
        changed = [i for i in range(64) if source[i] != expected[i]]
        delta = [j for j, (a, z) in enumerate(zip(original, printed)) if a != z]
        assert [j // b.BUF_STEP_SIZE for j in delta] == [64 * t + i for i in changed]
        tap(b.BTN_BACK)
        for key, row, name in [(b.BTN_BACK, original, 'undo'), (b.BTN_PERFORM, printed, 'redo')]:
            button(shift, False, 80)
            tap(key, wait=125)
            button(shift, True, 145)
            check(name, 'off', data=row, selected=False)
        assert len(applies) == 1
    elif case == 'contexts':
        before, pixels = stock(), leds()
        gesture()
        assert check('no-previous', shot=True) == first
        assert 'No previous' in frame() and stock() == before and pixels == leds()
        reroll()
        second = check('rerolled')
        for duration in (40, 790, 35, 38):
            tap(hg, duration, 52)
        turn(1)
        s.turn(1, after_ms=95)
        assert check('ordinary-turns') == second
        # Starting below the hard stop cannot arm a comparison. Neither
        # can changing rows, moving the dose or releasing a held key.
        turn(-8)
        check('lower', 'partial')
        button(hg, False)
        s.turn(10, after_ms=105)
        s.turn(1, after_ms=95)
        button(hg, True)
        assert check('arrived') == second
        tap(bg)
        gesture()
        assert check('from-type') == second
        button(hg, False)
        s.turn(1, after_ms=95)
        s.turn(1, after_ms=95)
        button(hg, True)
        assert check('once') == first
        turn(-100)
        check('zero', 'zero')
        assert 'RANDOMIZE0%' in frame() and 'Vary A' not in frame() and 'Vary B' not in frame()
        turn(100)
        gesture()
        assert check('redose') == first and 'No previous' in frame()
        for i in range(2):
            # Real Shift + Save, including both release orders. Reroll
            # replaces the older entry and never applies an edit.
            prior, calls = seed(), len(rerolls)
            tap(bg)
            button(shift, False)
            button(save, False, 105)
            a, z = (save, shift) if i else (shift, save)
            button(a, True, 86)
            button(z, True, 105)
            tap(hg)
            assert rerolls[calls:] == [prior] and not applies
            newest = check('shift-save-' + str(i))
            assert newest != first and 'Vary B' in frame()
            toggle('return-' + str(i), 'A', first)
            toggle('again-' + str(i), 'B', newest)
            first = newest
        tap(b.BTN_BACK)
        assert 'RANDOMIZE' not in frame() and not dose()
        check('home', 'zero', shot=True)
        assert not byte(thin + 2094)
        touch(9)
        tap(hg)
        turn(100)
        gesture()
        assert check('returned') == first and 'No previous' in frame()
        reroll()
        tap(bg)
        turn(-1)
        check('other-type', 'off')
        assert ('Call & Response' if t else 'Start Scatter') in frame()
        turn(1)
        tap(hg)
        before = check('vary-again')
        gesture()
        assert check('after-type') == before and 'No previous' in frame()
        reroll()
        s.pad(1, b.SELECT_COL, hold_ms=45, after_ms=120)
        check('another-track', 'off', selected=False)
        assert not dose() and len(pairs()) == 256
        s.pad(1, b.SELECT_COL, hold_ms=45, after_ms=110)
        tap(hg)
        turn(100)
        before = check('single')
        gesture()
        assert check('after-track') == before and 'No previous' in frame()
        reroll()
        st = cells[63]
        v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, b.SP_NOTE, 61)
        edited = grid()
        assert edited != original
        s.run_ms(115)
        check('source-64', 'off', data=edited)
        assert 'Source changed' in frame() and not dose()
        v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, b.SP_NOTE, source[63])
        turn(100)
        before = check('source-restored')
        gesture()
        assert check('after-source') == before and 'No previous' in frame()
        # Shift and Shift + top keep the original deselection behaviour
        # on each release order. Never use them to compare draws.
        for n, other in enumerate([None, hg, hg]):
            button(shift, False)
            if other is None:
                button(shift, True, 95)
            else:
                button(other, False)
                a, z = (shift, other) if n == 1 else (other, shift)
                button(a, True)
                button(z, True, 110)
            check('shift-' + str(n), 'off', selected=False)
            assert not pairs() and not dose()
            s.pad(0, b.SELECT_COL, hold_ms=45, after_ms=95)
            tap(hg)
            turn(100)
            assert check('shift-restored-' + str(n)) == before
        reroll()
        button(shift, False)
        tap(2)
        button(shift, True, 145)
        assert bool(byte(d.sel + b.SEL_SYNTH_BANK)) != bool(t)
        assert not dose() and not applies and grid() == original
    elif case == 'play':
        from collections import Counter
        import hle
        from unicorn.arm_const import UC_ARM_REG_R1

        assert t and all(d.param(t, i, b.SP_DEVICE) == 0 for i in range(64))
        reroll()
        second = check('rerolled')
        messages = []
        hle.enable_audio(v)
        seq = link_symbol(ppf, 'cfw_seq_playing')

        def listen(cpu):
            packet = read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
            if packet[0] in (4, 5) and not packet[4]:
                active = read(thin + 8 + v.r32(thin + 4) * 1040, 1040)
                assert active in (first, second)
                assert seed() == struct.unpack_from('<I', active, 4)[0]
                messages.append((int(active == second), packet[6], 1 if packet[0] == 4 and packet[7] else -1))

        v.hook_addr(b.code('fw_midi_jack'), listen)
        v.mu.ctl_flush_tb()
        tap(b.BTN_PLAY, 40, 230)
        assert v.call_fn(seq, v.profile['app'])
        for label, expected in [('A', first), ('B', second)]:
            gesture()
            assert check('playing-' + label) == expected
            assert 'Vary ' + label in frame()
            s.run_ms(148)
        tap(b.BTN_PLAY, 40, 180)
        assert not v.call_fn(seq, v.profile['app'])
        assert check('stopped') == second
        held = Counter()
        attacks = []
        print('Jack', messages, flush=True)
        for side, pitch, delta in messages:
            held[pitch] += delta
            assert held[pitch] >= 0
            if delta > 0:
                assert pitch == (first, second)[side][16 + len(attacks)] - 128
                attacks.append(side)
        assert not any(held.values()) and len(attacks) >= 6
        assert attacks[0] == attacks[-1] == 1 and 0 in attacks and not applies
        evidence['jack'] = messages

    assert not v.stopped
    (work / 'evidence.json').write_text(json.dumps(evidence, indent=1))
    print('PASS', b.profile, bank, case)
    return True


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
