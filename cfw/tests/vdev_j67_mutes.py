#!/usr/bin/env python3
"""J67. Six Mute pads and two bank changes during real Jack playback.

Use a clean virtual boot, matching link map and a private VPLAY_DIR.
Only the four MIDI fixtures use direct writes. All gestures use the panel.
No sample sound, Program Change, stage timing or hardware is inferred.
"""

import hashlib
import json
from pathlib import Path

import boards
import hle
from unicorn.arm_const import UC_ARM_REG_R1
from vdev_jam import device, link_symbol, main
from vdev_length import JACK
from vdev_midifx import BTN_PLAY, BTN_SHIFT
from vdev_mod import SAVE_SIZE


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(ppf, work):
    d = device(ppf, work)
    s, v = d.s, d.vp
    b = boards.of(v)
    mode = v.r32(d.ctrl+b.CTRL_STEP_MODE)
    save = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert mode and save
    for ch in range(4):
        for col in range(16):
            st = d.step(8+ch, col)
            v.call_fn(d.vfn(st, 8), st, 1)
            for field, value in [(9, ch), (10, 0), (0, 82+10*ch), (1, 20), (6, 60+ch), (2, 42+col)]:
                v.call_fn(d.vfn(st, 16), st, field, value)

    heads = [d.step(t, 0) for t in range(16)]
    def payload():
        return b''.join(v.mu.mem_read(p, b.BUF_STEP_SIZE*64) for p in heads) + bytes(v.mu.mem_read(save, SAVE_SIZE))

    def state():
        return (v.mu.mem_read(d.sel+b.SEL_SYNTH_BANK, 1)[0], v.r32(mode+b.MODE_MUTE) & 65535,
                v.r32(mode+0x120) & 65535, v.r32(mode+b.MODE_VARIATION_ROWS) & 65535,
                v.r32(d.sel+b.SEL_TRACKS), v.r32(v.r32(d.sel+4)+0x800))

    events, windows = [], []
    def listen(cpu):
        pkt = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
        if pkt[0] in (4, 5, 6, 7):
            events.append((cpu.audio_blocks, pkt[0], pkt[4], pkt[6], pkt[7]))

    def stable(name, start, want):
        assert state() == (*want, 0, 0, 0), (name, state(), want)
        assert payload() == original, name
        # Ignore the first 40 ms of the gesture, including note tails.
        # Every complete window spans at least one 125 ms step at 120 BPM.
        assert v.audio_blocks-start >= 59
        groups = {}
        for block, kind, ch, p, value in reversed(events):
            if block <= start+14:
                break
            if (kind == 4 and value) or (kind == 6 and p == 74):
                cc, notes = groups.setdefault(block, ([], []))
                if kind == 4:
                    assert p == 60+ch and value == 82+10*ch
                    notes.append(ch)
                else:
                    cc.append((ch, value))
        _, muted, solo = want
        audible = [ch for ch in range(4) if (1 << (8+ch)) & ~muted & (solo or 65535)]
        assert groups, (name, start, v.audio_blocks)
        for cc, notes in groups.values():
            assert sorted(notes) == audible, (name, notes, audible, groups)
            assert sorted(ch for ch, _ in cc) == [0, 1, 2, 3], (name, cc)
            assert len({value for _, value in cc}) == 1
        windows.append(dict(action=name, ms=v.ms, start=start, end=v.audio_blocks,
                            bank=want[0], mute=muted, solo=solo, verified=sorted(groups), audible=audible))
        print(name, v.ms, want, audible, len(groups), flush=True)

    def toggle(row, want, col=16):
        start = v.audio_blocks
        s.pad(row, col, hold_ms=35, after_ms=160)
        stable(('Mute' if col == 16 else 'Solo')+' '+str(1+row+8*want[0]), start, want)

    def bank(want, shift_first=False):
        start = v.audio_blocks
        v.inputs.button(BTN_SHIFT, 0)
        s.run_ms(32)
        v.inputs.button(2, 0)
        s.run_ms(32)
        for key in ((BTN_SHIFT, 2) if shift_first else (2, BTN_SHIFT)):
            v.inputs.button(key, 1)
            s.run_ms(50)
        s.run_ms(42)
        stable('release Shift '+('first' if shift_first else 'last'), start, want)

    original = payload()
    assert state() == (0,)*6
    v.hook_addr(JACK, listen)
    hle.enable_audio(v)
    start = getattr(v, "audio_blocks", 0)
    s.tap(BTN_PLAY, hold_ms=35, after_ms=190)
    stable('Play', start, (0, 0, 0))
    begin = v.ms
    for i, mask in enumerate((1, 3, 7)):
        toggle(i, (0, mask, 0))
    bank((1, 7, 0))
    for i, mask in enumerate((0x107, 0x307, 0x707)):
        toggle(i, (1, mask, 0))
    bank((0, 0x707, 0), True)
    elapsed = v.ms-begin
    for i, mask in enumerate((0x706, 0x704, 0x700)):
        toggle(i, (0, mask, 0))
    bank((1, 0x700, 0))
    for i, mask in enumerate((0x600, 0x400, 0)):
        toggle(i, (1, mask, 0))
    bank((0, 0, 0), True)
    bank((1, 0, 0))
    toggle(1, (1, 512, 0))
    toggle(2, (1, 512, 1024), 17)
    toggle(1, (1, 512, 1536), 17)
    toggle(2, (1, 512, 512), 17)
    toggle(1, (1, 512, 0), 17)
    toggle(1, (1, 0, 0))
    s.tap(BTN_PLAY, hold_ms=35, after_ms=180)
    active, pairs = set(), 0
    for block, kind, ch, note, velocity in events:
        if kind == 4 and velocity:
            assert (ch, note) not in active
            active.add((ch, note))
        elif kind in (4, 5):
            active.remove((ch, note))
            pairs += 1
    assert pairs and not active
    for col in range(16, 20):
        s.pad(4, col, hold_ms=35, after_ms=70)
        assert state()[col-15] == 1 << 12, (col, state())
        s.pad(4, col, hold_ms=35, after_ms=70)
        assert state() == (1, 0, 0, 0, 0, 0)
    # A held pad toggles once. Two short presses with a short gap restore it.
    v.inputs.pad(5, 16, 0)
    s.run_ms(70)
    v.inputs.pad(5, 16, 2)
    s.run_ms(380)
    v.inputs.pad(5, 16, 1)
    s.run_ms(85)
    assert state() == (1, 8192, 0, 0, 0, 0)
    for mask in (0, 8192, 0):
        s.pad(5, 16, hold_ms=35, after_ms=35)
        assert state() == (1, mask, 0, 0, 0, 0)
    assert payload() == original
    report = dict(suite=digest(Path(__file__).read_bytes()), image=digest(Path(ppf).read_bytes()),
                  profile=b.profile, windows=windows, events=events, note_pairs=pairs, elapsed_ms=elapsed,
                  start_payload=digest(original), end_payload=digest(payload()), restored=state())
    (work/'evidence.json').write_text(json.dumps(report, indent=1))
    print('PASS six mutes, two bank changes, ten presses', elapsed, 'ms, Jack note pairs', pairs)
    return not v.stopped


if __name__ == '__main__':
    main(run)
