#!/usr/bin/env python3
"""J64. Menu, Randomize, Run, Previous, Save and Undo on a fresh boot.

Use --sample for the Sample bank. Only fixture setup calls stock setters.
The default MIDI case checks both the plan and the virtual Jack driver.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_jam import device, link_symbol, main, midi
from vdev_length import JACK
from vdev_midifx import BTN_CLICK
from vdev_options import SUB_CURSOR, _submenu, row_index


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    t = 0 if '--sample' in sys.argv else 8
    jam = v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    x = v.call_fn(link_symbol(ppf, 'cfw_thin_state'))
    saved = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert jam and x and saved and not v.r32(jam+4020)
    rnd = d.ctrl+b.CTRL_RND
    top, bottom = b.BTN_TOP, b.BTN_BOT
    history = []

    def data(addr, n):
        return bytes(v.mu.mem_read(addr, n))

    def screen():
        text = []
        for (u,) in struct.iter_unpack('<I', v.eve.last_dl):
            if not u >> 24:
                break
            if u >> 30 == 2:
                text.append(chr(u & 127))
        return ''.join(text)

    def shot(name):
        text = screen()
        history.append(dict(name=name, ms=v.ms, panel=text))
        print(name, text, flush=True)
        s.shot(str(work/(name+'.png')))
        return text

    def tap(key, after=95):
        s.tap(key, hold_ms=38, after_ms=after)

    def button(key, up):
        v.inputs.button(key, int(up))
        s.run_ms(40)

    def chord():
        button(bottom, False)
        button(top, False)
        v.inputs.encoder(1)
        s.run_ms(35)
        button(bottom, True)
        button(top, True)
        s.run_ms(100)

    def previous():
        button(top, False)
        s.turn(1, after_ms=90)
        button(top, True)
        s.run_ms(95)

    def turn(delta):
        s.knob(9, delta, after_ms=150)

    def grid():
        return b''.join(data(d.step(i, 0), 64*b.BUF_STEP_SIZE) for i in range(16))

    def selection():
        ptr = v.r32(d.sel+b.SEL_PAIRS)
        assert v.r32(ptr+b.PAIRS_COUNT) == 64
        return data(ptr, 128)

    settings = data(saved, 2376)
    tap(BTN_CLICK)
    for label in ('Jam', 'Vary Links'):
        target = row_index(d, label)
        distance = target-v.r32(_submenu(d)+SUB_CURSOR)
        if distance:
            s.turn(distance, after_ms=95)
        assert v.r32(_submenu(d)+SUB_CURSOR) == target
        tap(BTN_CLICK)
    s.turn(1, after_ms=95)
    tap(BTN_CLICK, 165)
    assert v.r32(jam+4020) == 1 and data(saved, 2376) == settings
    text = shot('links-menu')
    assert 'Vary Links' in text and 'On' in text
    tap(b.BTN_BACK)
    tap(b.BTN_BACK, 150)
    assert not d.menu_is_open()
    if t:
        midi(d)
        s.knob(2, -40, after_ms=100)
    s.pad(0, 0, hold_ms=35, after_ms=100)
    pv = v.r32(d.sel+b.SEL_PVIEW)
    track = v.call_fn(d.vfn(pv, 0), pv, t)
    source = (48, 48, 55, 60)*4
    n = len(source)
    v.call_fn(d.vfn(track, 0x28), track, n)
    assert v.call_fn(d.vfn(track, b.TRACK_VT_LEN), track) == n
    for i, pitch in enumerate(source):
        st = d.step(t, i)
        v.call_fn(d.vfn(st, b.STEP_VT_SET_ON), st, 1)
        fields = [(b.SP_NOTE, pitch), (b.SP_VOLUME, (80 if t else 6400)+i)]
        if t:
            fields.extend([(b.SP_CHORD, 0), (b.SP_DEVICE, 0), (1, 16)])
        for k, value in fields:
            v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, k, value)
    s.pad(0, b.SELECT_COL, hold_ms=40, after_ms=115)
    original, pairs = grid(), selection()
    assert set(zip(pairs[::2], pairs[1::2])) == {(t, i) for i in range(64)}
    calls = []
    v.hook_addr(link_symbol(ppf, 'cfw_rnd_apply') & ~1, lambda cpu: calls.append(cpu.ms))
    v.mu.ctl_flush_tb()

    def plan(label):
        active = data(x+8+v.r32(x+4)*1040, 1040)
        view, seed, amount, mode = struct.unpack_from('<IIII', active)
        assert view == pv and mode > 11 and amount == v.r32(rnd+b.RND_AMOUNT) == 0x3f800000
        assert seed == v.r32(rnd+b.RND_SEED) and active[208] == 1
        assert active[80:80+n] == bytes(a+128 for a in source)
        row = tuple(a-128 if a else z for a, z in zip(active[16:16+n], source))
        assert source != row and row[0] == source[0] and row[-1] == source[-1]
        assert Counter(zip(row, row[1:]+row[:1])) == Counter(zip(source, source[1:]+source[:1]))
        assert grid() == original and selection() == pairs and not calls
        assert data(saved, 2376) == settings
        history.append(dict(name=label, ms=v.ms, row=row, seed=seed))
        print(label, row, seed, flush=True)
        return seed, row

    s.touch(9, hold_ms=40, after_ms=95)
    tap(bottom)
    turn(40)
    tap(top)
    turn(1)
    assert 0 < v.r32(rnd+b.RND_AMOUNT) < 0x3f800000
    turn(99)
    first = plan('initial')
    text = shot('links')
    assert 'LINKS' in text and 'Vary' in text
    chord()
    assert plan('run') == first and 'Vary Run' in shot('links-run')
    chord()
    assert plan('freeze') == first and 'Vary Run' not in screen()
    tap(bottom)
    turn(1)
    tap(top)
    second = plan('reroll')
    assert second[0] != first[0] and 'Vary B' in screen()
    previous()
    assert plan('previous') == first and 'Vary A' in shot('links-a')
    previous()
    assert plan('current') == second and 'Vary B' in shot('links-b')
    previous()
    assert plan('return') == first
    events = []
    if t:
        def listen(cpu):
            packet = data(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
            if packet[0] in (4, 5) and packet[4] == 0:
                events.append((packet[0], packet[6], packet[7]))
        v.hook_addr(JACK, listen)
        hle.enable_audio(v)
        tap(b.BTN_PLAY, 2070)
        tap(b.BTN_PLAY, 170)
        attacks, held = [], set()
        for kind, pitch, velocity in events:
            if kind == 4 and velocity:
                assert pitch not in held
                held.add(pitch)
                attacks.append((pitch, velocity))
            else:
                held.remove(pitch)
        assert not held and len(attacks) >= n
        assert attacks == [(first[1][i % n], 80+i % n) for i in range(len(attacks))], attacks
        assert plan('played') == first
    tap(4, 230)
    assert len(calls) == 1 and not v.r32(rnd+b.RND_AMOUNT)
    assert tuple(d.param(t, i, b.SP_NOTE) for i in range(n)) == first[1]
    result = grid()
    changed = [i for i in range(n) if source[i] != first[1][i]]
    assert [i//b.BUF_STEP_SIZE for i, (a, z) in enumerate(zip(original, result)) if a != z] == [
        t*64+i for i in changed]
    tap(b.BTN_BACK)
    for key, expected in ((b.BTN_BACK, original), (b.BTN_PERFORM, result)):
        button(b.BTN_SHIFT, False)
        tap(key, 140)
        button(b.BTN_SHIFT, True)
        s.run_ms(130)
        assert grid() == expected
    assert v.r32(jam+4020) == 1 and data(saved, 2376) == settings and len(calls) == 1
    evidence = dict(profile=b.profile, image=digest(Path(ppf).read_bytes()), track=t, events=events,
                    suite=digest(Path(__file__).read_bytes()), history=history, changed=changed,
                    original=digest(original), result=digest(result), settings=digest(settings), calls=calls)
    (work/'evidence.json').write_text(json.dumps(evidence, indent=1))
    print('PASS Links, Run, Previous, Save, Undo, Redo', b.profile, t, len(events))
    return not v.stopped


if __name__ == '__main__':
    main(run)
