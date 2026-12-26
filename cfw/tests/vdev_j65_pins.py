#!/usr/bin/env python3
"""J65a. Vary, pin a repeated original slice, shuffle, undo and redo both edits.

Use a fresh VPLAY_DIR with the matching VPLAY_PROFILE. Inject the test sample,
initial step values and a final sample rename. Gestures go through the panel, including
the refusal paths. Read the actual engine preview, display list and step bytes.
"""

import hashlib
import io
import json
import struct
import time
import wave

import boards
import hle
import viewer
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_SP

from vdev_beat import fixture, FRAMES, HITS as ATTACKS
from vdev_jam import main, device, link_symbol
from vdev_slicer import (
    BTN_BACK,
    BTN_BOT,
    BTN_CLICK,
    BTN_PERFORM,
    BTN_PLAY,
    BTN_SHIFT,
    BTN_TOP,
    MAX,
    RD_ACTIVE,
    RD_END,
    RD_START,
    SE_KNOB,
    edges,
    equal,
)
from vdev_menutree import cstr

HITS = (0, 4, 8, 12, 14)
ORIG = (1, 2, 3, 4, 2)
PITCH = (48, 52, 55, 60, 64)
SLC6 = 0x534C4336
SAVE = 4


def digest(data):
    return hashlib.sha256(data).hexdigest()


def expected_row(take, hits, *, notes=None, bounds=None):
    """Both fixtures have locked Start/End from PLACE on each active hit.
    Rebuild the expected 64-step row from only the fields the edit owns.
    Offsets include the four-byte vtable, as in test_j32_cuts.py.
    """
    assert len(take) == 64 * 42
    assert (notes is None) != (bounds is None)
    updated = bytearray(take)
    for j, i in enumerate(hits):
        if notes is not None:
            updated[i * 42 + 0x1F] = notes[j]
        else:
            struct.pack_into('<HH', updated, i * 42 + 0x12, *bounds[j])
    return bytes(updated)


def resident_sample(v, b, ppf):
    """Populate a fresh virtual pool directly. No SD browser or import is under test."""
    pool = v.call_fn(link_symbol(ppf, 'cfw_app_pool'), v.profile['app'])
    assert pool
    entry = v.r32(pool + b.POOL_ENTRIES)
    pcm = v.r32(pool + b.POOL_DATA)
    meta = v.r32(pool + b.POOL_META)
    assert entry and meta and pcm and v.r32(pool + b.POOL_USED) == pcm
    assert v.r32(pool + b.POOL_CAP) > FRAMES and not v.r32(entry + b.ENT_FRAMES)
    with wave.open(io.BytesIO(fixture(FRAMES, ATTACKS, mono=True))) as w:
        raw = w.readframes(FRAMES)
        assert len(raw) == FRAMES * 2 and w.getframerate() == 44100
    channels = v.call_fn(b.sym('fw_operator_new'), 4)
    assert channels
    v.w32(channels, pcm)
    v.mu.mem_write(pcm, raw)
    v.w32(pool + b.POOL_USED, pcm + len(raw))
    v.mu.mem_write(entry, struct.pack('<IIIIf', channels, channels + 4, channels + 4, FRAMES, 44100) + b'Attacks\0')
    v.w32(meta, 0)
    v.w32(meta + b.POOL_FOLDERS, 1)
    v.mu.mem_write(meta + b.POOL_NAMES, b'Test\0')
    return entry


def enable_audio(v):
    # A pending IRQ can overlap the next simulated block. Keep stopped edits
    # separate from playback. This clock is neither a codec nor a DMA model.
    hle.enable_audio(v)
    losses = []

    def observe(cpu):
        if cpu.audio_lost > len(losses):
            losses.append((cpu.ms, cpu.audio_blocks, hex(cpu.pc()), cpu.nvic_enabled(cpu.profile.get('audio_irq', 0))))
            print('loss-tick', losses[-1])

    v.periodic.append(observe)


def run(ppf, work):
    start = time.monotonic()
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    v.audio_lost = 0

    def mem(ptr, n):
        return bytes(v.mu.mem_read(ptr, n))

    def sym(name):
        return link_symbol(ppf, name)

    pushes, messages, allocations = [], [], []

    def allocate(cpu):
        if cpu.mu.reg_read(UC_ARM_REG_R2) == SLC6:
            allocations.append((cpu.mu.reg_read(UC_ARM_REG_R0), cpu.mu.reg_read(UC_ARM_REG_R1)))

    def pushed(cpu):
        p = cpu.mu.reg_read(UC_ARM_REG_R1)
        pushes.append(mem(p, 20).split(b'\0')[0].decode('latin1') if p else '')

    v.hook_addr(sym('cfw_state_make'), allocate)
    v.hook_addr(b.code('fw_undo_push'), pushed)
    v.hook_addr(sym('cfw_toast'), lambda cpu: messages.append(cstr(cpu, cpu.mu.reg_read(UC_ARM_REG_R0))))
    entry = resident_sample(v, b, ppf)
    saved = v.call_fn(sym('cfw_mod_save_data'))
    thin = v.call_fn(sym('cfw_thin_state'))
    assert saved and thin == saved - 4 + 3088
    playing = sym('cfw_seq_playing')
    reader = sym('cfw_mod_reader')
    rnd = d.ctrl + 0x160
    assert v.r32(rnd + 4) == d.sel
    pairs = v.r32(d.sel + 4)
    size = b.BUF_STEP_SIZE

    def button(k, down, ms=75):
        v.inputs.button(k, int(not down))
        s.run_ms(ms)

    def chord(k):
        button(BTN_SHIFT, True)
        s.tap(k, hold_ms=50, after_ms=135)
        button(BTN_SHIFT, False, 120)

    def values(k):
        return tuple(d.param(0, i, k) for i in HITS)

    def bounds():
        return tuple(zip(values(b.SP_START), values(b.SP_END)))

    def picture():
        return mem(d.step(0, 0), 64 * size), mem(saved, 2376)

    def shot(name):
        s.shot(str(work / (name + '.png')))

    def glyphs():
        # Stop at DISPLAY. Command history can include a previous toast or
        # several Stop labels even when the frame already shows Shuffle.
        result = []
        for (word,) in struct.iter_unpack('<I', v.eve.last_dl):
            if word >> 24 == 0:
                break
            if word >> 30 == 2:
                result.append(chr(word & 127))
        return ''.join(result)

    def event(stage, **kw):
        raw, settings = picture()
        record = dict(
            stage=stage,
            virtual_ms=v.ms,
            wall_s=round(time.monotonic() - start, 2),
            steps=digest(raw),
            settings=digest(settings),
            notes=values(b.SP_NOTE),
            edges=bounds(),
            tiles=d.tiles(),
            display=glyphs(),
            pushes=pushes[push0:],
            messages=messages[msg0:],
            blocks=getattr(v, 'audio_blocks', 0),
            lost=v.audio_lost,
            **kw,
        )
        print(json.dumps(record, ensure_ascii=False))
        assert not v.stopped

    def home():
        s.tap(BTN_BACK, after_ms=185)
        print('home', d.tiles(), d.texts()[-8:])
        assert d.tiles() == ['LFO', 'SAMPLE'] and not d.menu_is_open()

    # Put five hits on the pads. Use stock setters for slot, note and the
    # repeated second slice. Only panel gestures change steps from now on.
    for i, n in zip(HITS, PITCH):
        s.pad(0, i, hold_ms=35, after_ms=80)
        st = d.step(0, i)
        for k, x in ((b.SP_SAMPLE, 0), (b.SP_NOTE, n)):
            v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, k, x)
    assert values(b.SP_SAMPLE) == (0,) * 5 and values(b.SP_NOTE) == PITCH
    assert tuple(i for i in range(64) if d.is_on(0, i)) == HITS
    s.touch(SE_KNOB, after_ms=220)
    assert d.tiles() == ['START', 'END']
    button(BTN_SHIFT, True)
    s.tap(BTN_TOP, after_ms=100)
    s.turn(1, after_ms=145)
    button(BTN_SHIFT, False)
    s.tap(BTN_BACK, after_ms=180)
    assert d.tiles() == ['SLICES', 'CUT']
    s.turn(-2, after_ms=180)
    chord(BTN_BOT)
    assert d.tiles() == ['PLACE']
    s.tap(BTN_CLICK, after_ms=210)
    table = {i: edges(equal(8), i - 1) for i in range(1, 5)}
    wanted = tuple(table[i] for i in ORIG)
    st = d.step(0, HITS[-1])
    for param, value in zip((b.SP_START, b.SP_END), wanted[1]):
        v.call_fn(d.vfn(st, b.STEP_VT_SET_PARAM), st, param, value)
    assert bounds() == wanted and values(b.SP_NOTE) == PITCH
    assert len(allocations) == 1
    slot, length = allocations[0]
    addr = v.r32(slot)
    assert addr % 8 == 0 and v.r32(addr) == SLC6 and length == (912 if 'plus' in v.profile['name'] else 664)
    assert addr + length <= saved - 4 or saved - 4 + 9920 <= addr
    home()
    push0, msg0 = len(pushes), len(messages)
    a = picture()
    event('A', slicer=length, address=hex(addr), step_size=size)

    # Query the five live notes. The getter takes a zero fifth argument.
    def preview():
        v.w32((v.mu.reg_read(UC_ARM_REG_SP) - 0x80) & ~7, 0)
        return tuple(v.call_fn(v.r32(v.r32(rnd)), rnd, d.step(0, i), b.SP_NOTE, n) for i, n in zip(HITS, PITCH))

    def select(row):
        s.pad(row, 19, hold_ms=45, after_ms=145)
        count = v.r32(pairs + 0x800)
        assert count <= 1024
        raw = mem(pairs, count * 2)
        return set(zip(raw[::2], raw[1::2]))

    assert select(0) == {(0, i) for i in range(64)}
    s.touch(9, after_ms=215)
    s.tap(BTN_BOT, after_ms=120)
    s.knob(9, 40, after_ms=220)
    event('Vary-type', frame=d.texts()[-10:])
    assert preview() == PITCH and d.texts()[-2:] == ['RANDOMIZE TYPE', 'Vary']
    s.tap(BTN_TOP, after_ms=100)
    s.knob(9, 100, after_ms=225)
    plan = preview()
    seed = v.r32(rnd + 16)
    event('Vary-preview', frame=d.texts()[-10:], seed=seed, proposal=plan)
    assert plan != PITCH and set(plan) <= set(PITCH) and picture() == a
    assert v.r32(rnd + 48) == 0x3F800000 and len(pushes) == push0
    assert 'RANDOMIZE100%' in glyphs() and 'Vary' in glyphs()
    s.knob(9, -100, after_ms=160)
    assert 0 <= struct.unpack('<f', mem(rnd + 48, 4))[0] < 0.005
    assert preview() == PITCH and picture() == a
    s.knob(9, 100, after_ms=180)
    assert preview() == plan and v.r32(rnd + 16) == seed and picture() == a
    s.tap(SAVE, after_ms=275)
    mid = picture()
    event('B', proposal=plan)
    assert values(b.SP_NOTE) == plan and bounds() == wanted and not v.r32(rnd + 48)
    assert mid[1] == a[1] and mid[0] != a[0]
    assert pushes[push0:] == ['Randomize']
    assert mid[0] == expected_row(a[0], HITS, notes=plan)
    home()
    if v.r32(pairs + 0x800):
        assert not select(0)
    s.touch(SE_KNOB, after_ms=230)
    event('Slicer-after-Vary')
    assert d.tiles() == ['SLICES', 'CUT'] and picture() == mid
    enable_audio(v)

    def led():
        return [sum(c) for c in viewer.leds(v)[:16]]

    def check(name, mask, blocked=False, original=False):
        count = mask.bit_count()
        expect = [
            'PLACE',
            'Original' if original else 'Need two free' if blocked else 'Shuffle',
            'TRIGS',
            f'5  Pins {count}' if count else '5',
        ]
        raw = mem(addr + length - 84, 64)
        ids = tuple(raw[i] for i in HITS)
        visible = ORIG if original else ids
        frame = ''.join(map(str, visible)) + ''.join(expect)
        event(
            name,
            expected_frame=frame,
            command_tail=d.texts()[-6:],
            assignment=ids,
            flags=list(mem(addr + length - 10, 2)),
            mask=v.r32(addr + length - 8),
            levels=led(),
            seed=v.r32(addr + length - 20),
        )
        assert d.tiles() == ['REROLL', 'PLACE'] and frame + 'Perform' in glyphs(), (frame, glyphs())
        assert not d.menu_is_open()
        if not original:
            assert not mem(v.profile['cfw_ram'] + 47, 1)[0] and not any(mem(addr + 20, 16))
        assert mem(addr + 8, 1) == b'\x04' and v.r32(slot) == addr
        assert mem(addr + length - 10, 10) == struct.pack('<BBQ', count, blocked, mask)
        assert sorted(ids) == sorted(ORIG) and sum(x > 0 for x in raw) == 5
        assert all(ids[j] == k for j, k in enumerate(ORIG) if mask & (1 << (k - 1)))
        assert (ids == ORIG) == blocked
        assert picture() == mid and len(pushes) == push0 + 1
        return ids

    def begin():
        chord(BTN_BOT)
        s.turn(3, after_ms=205)
        check('opening', 0)

    def verify_voice():
        rd = v.call_fn(reader, 0)
        got = v.r32(rd + RD_START), v.r32(rd + RD_END)
        assert mem(rd + RD_ACTIVE, 1)[0] and got == tuple(x * FRAMES // MAX for x in wanted[1]), got
        print('original-reader', got)

    begin()
    lit = led()
    button(BTN_BOT, True)
    v.inputs.pad(0, 4, 0)
    s.run_ms(65)
    verify_voice()
    button(BTN_BOT, False)
    v.inputs.pad(0, 4, 1)
    s.run_ms(185)
    check('pin-pad5', 2)
    assert not mem(v.call_fn(reader, 0) + RD_ACTIVE, 1)[0]
    dim = led()
    assert all(0 < dim[i] < lit[i] if i in (4, 14) else dim[i] == lit[i] for i in range(16))
    button(BTN_BOT, True, 110)
    check('original', 2, original=True)
    shot('original')
    s.pad(0, 14, hold_ms=40, after_ms=50)
    verify_voice()
    button(BTN_BOT, False, 120)
    check('unpin-pad15', 0)
    assert led() == lit
    button(BTN_BOT, True)
    for i in (4, 8, 12):
        pre = v.audio_lost
        s.pad(0, i, hold_ms=40, after_ms=90)
        print('saturation-pad', i + 1, 'ms', v.ms, 'lost', v.audio_lost - pre)
        assert v.audio_lost == pre
    print('bottom-release', v.ms, v.audio_lost)
    button(BTN_BOT, False, 155)
    check('saturated', 14, True)
    frozen = mem(addr + length - 84, 84)
    for key in (BTN_CLICK, BTN_TOP):
        s.tap(key, hold_ms=50, after_ms=145)
        check('refused-click' if key == BTN_CLICK else 'refused-reroll', 14, True)
        assert mem(addr + length - 84, 84) == frozen
    shot('blocked')
    s.tap(BTN_BACK, after_ms=180)
    event('cancel')
    assert d.tiles() == ['SLICES', 'CUT'] and picture() == mid and not mem(addr + 8, 1)[0]
    begin()
    assert led() == lit
    button(BTN_BOT, True)
    s.pad(0, 14, hold_ms=40, after_ms=100)
    button(BTN_BOT, False, 110)
    current = check('pin-pad15', 2)
    assert led() == dim
    for i in range(3):
        s.tap(BTN_TOP, hold_ms=50, after_ms=125)
        last, current = current, check(f'reroll-{i + 1}', 2)
        assert current != last
    shot('pins')
    before_play = v.audio_blocks, v.audio_lost
    s.tap(BTN_PLAY, after_ms=185)
    assert v.call_fn(playing, v.profile['app'])
    assert check('running', 2) == current
    s.tap(BTN_CLICK, after_ms=205)
    final = picture()
    event('C', proposal=current)
    assert pushes[push0 + 1 :] == ['Shuffle'] and v.call_fn(playing, v.profile['app'])
    assert final[1] == mid[1] and values(b.SP_NOTE) == plan
    expected = tuple(table[i] for i in current)
    assert bounds() == expected and expected != wanted
    assert final[0] == expected_row(mid[0], HITS, bounds=expected)
    s.tap(BTN_PLAY, after_ms=185)
    assert not v.call_fn(playing, v.profile['app'])
    home()
    assert picture() == final
    event('stopped-home')
    assert v.audio_blocks > before_play[0] and v.audio_lost == before_play[1]

    def history(name, key, target):
        button(BTN_SHIFT, True)
        base = d.step(0, 0)
        assert picture() != target
        t, start_i = v.ms, v.icount
        blocks, lost = v.audio_blocks, v.audio_lost
        observed = []

        def monitor(cpu):
            if not observed and mem(base, size * 64) == target[0] and mem(saved, 2376) == target[1]:
                observed.append((cpu.ms - t, cpu.icount - start_i))
            if cpu.ms - t >= 60:
                cpu.stopped = '_ok'

        v.inputs.button(key, 0)
        v.run(10**10, on_chunk=monitor)
        assert v.stopped == '_ok', v.stopped
        v.stopped = None
        button(key, False, 160)
        button(BTN_SHIFT, False, 140)
        event(name, first_match_ms_insns=observed, delta_blocks=v.audio_blocks - blocks, delta_lost=v.audio_lost - lost)
        return bool(observed) and picture() == target

    matches = [
        history('undo-Shuffle', BTN_BACK, mid),
        history('undo-Vary', BTN_BACK, a),
        history('redo-Vary', BTN_PERFORM, mid),
        history('redo-Shuffle', BTN_PERFORM, final),
    ]
    assert all(matches), matches
    assert v.audio_blocks > 0
    print('Stopped edits and previews, lost blocks', v.audio_lost)
    print('PASS Vary + Shuffle, two Undo and two Redo')
    assert len(allocations) == 1 and v.r32(slot) == addr
    assert v.call_fn(sym('cfw_mod_save_data')) == saved and v.call_fn(sym('cfw_thin_state')) == thin
    assert not v.stopped

    # Start another preview from the final state. A held bottom key
    # must consume the click, and a renamed source must reject the next one.
    def released():
        assert not mem(v.profile['cfw_ram'] + 47, 1)[0]  # view.slicer_keys, after pool_busy
        assert not any(mem(addr + 20, 16))  # all four words of slicer.down
        assert not d.menu_is_open() and picture() == final

    number = len(pushes)
    s.touch(SE_KNOB, after_ms=230)
    chord(BTN_BOT)
    s.turn(3, after_ms=205)
    button(BTN_BOT, True)
    s.pad(0, 4, hold_ms=40, after_ms=95)
    assert v.r32(addr + length - 8) == 2
    s.tap(BTN_CLICK, hold_ms=55, after_ms=125)
    button(BTN_BOT, False)
    assert messages[-1] == 'Release pads' and mem(addr + 8, 1) == b'\x04'
    released()
    event('release-refusal')
    v.mu.mem_write(entry + b.ENT_NAME, b'Changed\0')
    s.tap(BTN_CLICK, hold_ms=55, after_ms=175)
    assert messages[-1] == 'Source changed' and not mem(addr + 8, 1)[0]
    assert len(pushes) == number
    released()
    event('source-refusal')
    print('PASS held click, source refusal, both key tails')
    return not v.stopped


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(run)
