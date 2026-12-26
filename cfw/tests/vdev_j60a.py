#!/usr/bin/env python3
"""J60a, B2R r1. Run in one private virtual boot per bank and scenario.

A 64-note fixture uses stock setters. All gestures use the emulated panel.
Compare stored data, published plan and stock preview, never audio output.
"""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

import boards
from unicorn.arm_const import UC_ARM_REG_SP
from vdev_jam import device, link_symbol, main, midi, vary_mode


def digest(data):
    return sha256(data).hexdigest()


def run(ppf, work):
    bank, case = sys.argv[2:4]
    assert bank in ('sample', 'midi') and case in ('four', 'controls')
    t = 8 if bank == 'midi' else 0
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    rnd = d.ctrl + b.CTRL_RND
    thin = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    assert thin and b.NUM_TRACKS == 16 and b.NUM_STEPS == 64
    read = lambda address, size: bytes(v.mu.mem_read(address, size))
    seed = lambda: v.r32(rnd + b.RND_SEED)
    dose = lambda: v.r32(rnd + b.RND_AMOUNT)
    byte = lambda address: read(address, 1)[0]
    save, hg, bg, shift = 4, b.BTN_TOP, b.BTN_BOT, b.BTN_SHIFT
    pct100 = 0x3f800000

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
        for word, in struct.iter_unpack('<I', v.eve.last_dl):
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
            fields.append((10, 0))
        for key, value in fields:
            v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, key, value)
    s.pad(0, b.SELECT_COL, hold_ms=44, after_ms=125)

    def grid():
        assert pv == v.r32(d.sel + b.SEL_PVIEW)
        return b''.join(read(pv+b.BUF_STEP0+k*b.BUF_TRACK_STRIDE, 64*b.BUF_STEP_SIZE) for k in range(16))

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
            return [v.call_fn(v.r32(v.r32(rnd)), rnd, st, b.SP_NOTE, n)
                    for n, st in zip(source, cells)]
        finally:
            v.w32(scratch, old)

    def stored():
        return [d.param(t, i, b.SP_NOTE) for i in range(64)]

    original, selection = grid(), pairs()
    assert len(selection) == 128 and set(zip(selection[::2], selection[1::2])) == {(t,i) for i in range(64)}
    assert stored() == source
    events, applies, rerolls = [], [], []
    v.hook_addr(link_symbol(ppf, 'cfw_rnd_apply') & ~1, lambda cpu: applies.append([seed(), dose()]))
    v.hook_addr(b.code('fw_rnd_reroll'), lambda cpu: rerolls.append(seed()))
    v.mu.ctl_flush_tb()
    evidence = dict(profile=b.profile, image=digest(Path(ppf).read_bytes()),
                    suite=digest(Path(__file__).read_bytes()), bank=bank, case=case, source=source,
                    original=digest(original), events=events, applies=applies, rerolls=rerolls)

    def check(label, kind='active', *, shot=False, data=None, selected=True):
        index = v.r32(thin + 4)
        assert index in (0, 1)
        plan = read(thin + 8 + index * 1040, 1040)
        pointer, draw, amount, mode = struct.unpack_from('<IIII', plan)
        values, src, context = plan[16:80], plan[80:144], plan[144:]
        keys, steps = pairs(), grid()
        mask = v.r32(d.sel + b.SEL_TRACKS) & 0xffff
        text = frame()
        rec = dict(label=label, ms=v.ms, seed=seed(), dose=dose(), mode=mode, published=amount,
                   plan=digest(plan), map=digest(values), grid=digest(steps), selected=len(keys)//2,
                   mask=mask, pairs=digest(keys), screen=text, applies=len(applies), rerolls=len(rerolls))
        events.append(rec)
        if shot:
            s.shot(str(work / (label+'.png')))
        print(label, seed(), hex(dose()), hex(amount), 'pairs', len(keys)//2, 'apply', len(applies),
              'rerolls', len(rerolls), 'grid', rec['grid'][:8], text, flush=True)
        assert not v.stopped and bool(byte(d.sel + b.SEL_SYNTH_BANK)) == bool(t)
        if selected:
            assert keys == selection and mask == 1 << t, rec
        assert steps == (original if data is None else data), rec
        if kind == 'active':
            assert (pointer, draw, amount, mode) == (pv, seed(), pct100, vary_mode(t))
            assert dose() == amount
            assert src == bytes(128 + n for n in source)
            assert context == bytes([t+1, 64]+[255]*8+[1]).ljust(len(context), b'\0')
            assert set(values) <= set(src)
            rec['notes'] = [n-128 for n in values]
            assert preview() == rec['notes'] and not v.stopped
        elif kind == 'zero':
            assert amount == 0 and abs(struct.unpack('<f', struct.pack('<I',dose()))[0]) < .005
            assert preview() == source and not v.stopped
        elif kind == 'off':
            assert not amount
        else:
            assert kind == 'observation'
        return plan

    touch(9)
    tap(bg)
    turn(40)
    tap(hg)
    turn(100)
    first = check('initial', shot=True)
    assert 'Vary' in frame() and 'RANDOMIZE100%' in frame()
    if case == 'four':
        last = first
        for n in range(4):
            previous, calls = seed(), len(rerolls)
            if n % 2 == 0:
                tap(bg)
                assert check(f'focus{n+1}') == last
                turn(1)
            else:
                button(shift, False)
                assert check(f'shift{n+1}') == last
                button(save, False, 105)
                newer = check(f'down{n+1}')
                a, z = (save, shift) if n == 1 else (shift, save)
                button(a, True, 86)
                assert check(f'up{n+1}') == newer
                button(z, True, 118)
            current = check(f'draw{n+1}', shot=n in (0, 3))
            assert 'Vary' in frame() and not applies and seed() != previous
            assert current[80:] == last[80:]
            assert current[16:80] != last[16:80]  # specific 64-note B2R witness
            assert rerolls[calls:] == [previous], (calls,rerolls)
            if n % 2:
                assert current == newer
            last = current
        fixed = seed()
        tap(hg)
        s.run_ms(185)
        assert check('held') == last
        turn(-100)
        check('zero', 'zero', shot=True)
        assert seed() == fixed and 'RANDOMIZE0%' in frame()
        turn(100)
        assert check('restored', shot=True) == last and not applies
        expected = [n-128 for n in last[16:80]]
        tap(save, wait=182)
        printed = grid()
        check('saved', 'off', shot=True, data=printed)
        assert applies == [[fixed,pct100]] and not dose() and seed() != fixed
        assert stored() == expected and printed != original
        changed = [i for i in range(64) if source[i] != expected[i]]
        delta = [j for j, (a, z) in enumerate(zip(original, printed)) if a != z]
        assert [j//b.BUF_STEP_SIZE for j in delta] == [64*t+i for i in changed]
        evidence['changed'] = changed
        tap(b.BTN_BACK)
        for key, row, name in [(b.BTN_BACK, original, 'undo'), (b.BTN_PERFORM, printed, 'redo')]:
            button(shift, False, 80)
            tap(key, wait=125)
            button(shift, True, 145)
            check(name, 'off', data=row, selected=False)
        assert len(applies) == 1
    else:
        tap(bg)
        assert check('bottom') == first
        turn(-1)
        check('neighbor', 'off', shot=True)
        assert ('Call & Response' if t else 'Start Scatter') in frame()
        turn(1)
        active = check('back-vary', shot=True)
        assert 'Vary' in frame() and active[16:80] != first[16:80]
        assert len({events[i]['seed'] for i in (0,2,3)}) == 3
        for start, end in [(hg,bg), (bg,hg)]:
            for reverse in [False, True]:
                label = f'combo-{start}-{int(reverse)}'
                button(start, False)
                button(end, False)
                assert check(label+'-down') == active
                a,z = (start,end) if reverse else (end,start)
                button(a, True)
                button(z, True, 92)
                assert check(label, shot=start==hg and not reverse) == active
        tap(b.BTN_BACK)
        check('home', 'zero', shot=True)
        assert not dose() and 'RANDOMIZE' not in frame()
        touch(1)
        check('note', 'observation', shot=True)
        tap(b.BTN_BACK)
        check('home-note','observation')
        touch(9)
        check('again','observation')
        tap(hg)
        turn(100)
        current = check('active-again')
        for n, key in enumerate([None, bg, bg, hg, hg]):
            button(shift, False)
            if key is not None:
                button(key, False)
                a, z = (key,shift) if n%2 else (shift,key)
                button(a, True)
                button(z, True, 140)
            else:
                button(shift, True, 130)
            check(f'shift-test-{n}', 'observation', selected=False, shot=n==1)
            if not pairs():
                s.pad(0,b.SELECT_COL,hold_ms=45,after_ms=100)
            tap(hg)
            turn(100)
            assert check(f'recovered-{n}') == current
        assert not applies
    assert not v.stopped
    (work / 'evidence.json').write_text(json.dumps(evidence, indent=1))
    print('PASS', b.profile, bank, case)
    return True


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    main(run)
