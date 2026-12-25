#!/usr/bin/env python3
"""Compare Unicorn instruction callbacks in isolated Jam audio and MIDI paths, never CPU time.
Run with a matching link map, VPLAY_PROFILE and a fresh VPLAY_DIR per image/board.
"""
from itertools import groupby
import struct

from unicorn import UC_HOOK_CODE, arm_const as arm

import boards
from vdev_jam import device, link_symbol, main
from vdev_midifx import K66, MFX_PTR, PLAY
from vdev_usbaudio import U_REC, USB_PTR

SCRATCH = 0x0ffe1000  # private virtual page beyond vplay.ISR_RET
ON, OFF, CC = 4, 5, 6
ECHO = 1 << 31 | 2 | 7 << 13 | 12 << 24  # 8 repeats, 1/16, no pitch change or fade


def run(ppf, work):
    if not __debug__:
        raise SystemExit("Run without -O so probe checks remain enabled")
    v = device(ppf, work).vp
    v.mu.mem_map(SCRATCH, 4096)
    mx = v.r32(v.profile['cfw_ram'] + MFX_PTR)
    settings = v.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    msg = link_symbol(ppf, 'cfw_mfx_msg')
    tick = link_symbol(ppf, 'cfw_mfx_tick')
    board = boards.of(v)
    sink = board.sym('fw_midi_jack')
    millis = board.sym('fw_millis')
    reader = v.call_fn(link_symbol(ppf, 'cfw_mod_reader'), 0)
    mod = link_symbol(ppf, 'cfw_mod_block')
    assert settings and v.call_fn(link_symbol(ppf, 'cfw_jam_state'))
    assert reader and not any(v.mu.mem_read(settings + 52, 4 * 8 * 14))  # mod_save.amt
    assert mx and v.r32(mx) == 0x4d465831 and not (v.r32(mx + 12) or v.r32(mx + 20))
    v.w32(mx + 8, 22050)
    v.w32(settings + 588, 0)  # mod_save.mfx[0]
    sent = []
    trace = []

    def step(mu, pc, _size, _):
        if pc == (sink & ~1):  # Replace the output driver. No UART work here.
            assert not (mu.reg_read(arm.UC_ARM_REG_CPSR) & 128)
            sent.append(tuple(mu.mem_read(mu.reg_read(arm.UC_ARM_REG_R1), 8)))
            mu.reg_write(arm.UC_ARM_REG_R0, 0)
            mu.reg_write(arm.UC_ARM_REG_PC, mu.reg_read(arm.UC_ARM_REG_LR))
            return
        trace.append(bool(mu.reg_read(arm.UC_ARM_REG_CPSR) & 128))

    # call_fn runs synchronously. A snapshot can pause inside a masked region.
    # Give all synthetic entries the same unmasked state, then discard the VM.
    cpsr = v.mu.reg_read(arm.UC_ARM_REG_CPSR)
    v.mu.reg_write(arm.UC_ARM_REG_CPSR, cpsr & ~128)
    v.mu.hook_add(UC_HOOK_CODE, step)
    v.mu.ctl_flush_tb()  # include blocks already translated during boot

    def call(label, fn, *args):
        trace.clear()
        before = v.r32(mx + 4)
        result = v.call_fn(fn, *args, max_insns=100000)
        assert not v.stopped and trace and not trace[0] and not trace[-1], (v.stopped, label)
        assert v.r32(mx + 4) == before + (128 if fn == tick else 0)
        if label:
            masked = [len(list(g)) for flag, g in groupby(trace) if flag]
            print(f'{label:23} {len(trace):5} callbacks, {sum(masked):4} masked {masked}')
        return result

    def event(label, kind, pitch, velocity=0, taken=0):
        v.mu.mem_write(SCRATCH, struct.pack('<IBBBB', kind, 0, 0, pitch, velocity))
        # Non-null device token, unused by our sink. No stock forwarding.
        result = call(label, msg, SCRATCH + 8, SCRATCH, sink, 0)
        assert result == taken

    call(None, tick)  # settle any boot reset
    call('tick before MIDI', tick)
    event('plain On', ON, 60, 100)
    event('plain Off, no history', OFF, 60)
    call('tick after MIDI', tick)
    v.w32(settings + 588, ECHO)
    for pitch in (60, 62, 64):
        event(f'On + Echo {pitch}', ON, pitch, 100, 1)
        event(None, OFF, pitch)
    assert [(m[0], m[6], m[7]) for m in sent] == [(ON, n, 100) for n in (60, 62, 64)]
    call('tick 32 pending', tick)
    # Skip 42 uneventful blocks. Delay is 5512 frames, first due at block 44.
    v.w32(mx + 4, v.r32(mx + 4) + 42 * 128)
    call('tick first repeats', tick)
    assert [(m[0], m[6]) for m in sent[3:]] == [(ON, 60), (ON, 62)]
    event('CC123 with 2 sounding', CC, 123)
    assert [(m[0], m[6]) for m in sent[5:]] == [(OFF, 60), (OFF, 62)]
    call('tick after CC123', tick)
    call('tick settled', tick)
    assert len(sent) == 7

    # Synthetic reader calls, no audio rendering. Warm the playhead entry, then
    # compare the same reader with and without a due LFO update.
    call(None, mod, reader)
    v.w32(millis, v.r32(millis) + 3)
    call('LFO update, unmapped', mod, reader)
    call('no LFO update', mod, reader)

    # All four LFO bits, including a negative amount, on the last track/target.
    any_amt = link_symbol(ppf, 'any_amt')
    assert v.r32(settings - 4) in (0x4d4f4431, 0x4d4f4432)  # cfw_mod.magic right before mod_save
    for mask in range(16):
        for lfo in range(4):
            addr = settings + 52 + (lfo * 8 + 7) * 14 + 13
            v.mu.mem_write(addr, struct.pack('b', (-22 if lfo & 1 else 22) if mask >> lfo & 1 else 0))
        assert call(None, any_amt, settings - 4, 7, 13) == bool(mask)
    print('PASS 16 LFO masks')

    # Fixed positive and negative samples, no host input. K66 meters the main
    # pair, RT and Play+ read interleaved stems. Check levels and dry output.
    mix = link_symbol(ppf, 'cfw_usb_mix')
    usb = v.r32(v.profile['cfw_ram'] + USB_PTR)
    assert usb and v.r32(usb) == 0x55534231
    channels = 2 if K66 else 22 if PLAY else 28
    dry = struct.pack('<h', 1) * 128 + struct.pack('<h', -2) * 128
    v.mu.mem_write(SCRATCH, dry)
    if not K66:
        stems = board.USBD_STEMS if PLAY else board.sym('fw_usb_stems')
        frame = b''.join(struct.pack('<hh', i - 1, -i) for i in range(2, channels + 1, 2))
        v.mu.mem_write(stems, frame * 128)
    v.mu.mem_write(usb + 4, bytes(512))  # hl, hr
    v.mu.mem_write(usb + U_REC - 32, bytes(32))  # pk
    for meters in (0, 1):
        v.mu.mem_write(usb + U_REC, bytes([0, 1, meters]))  # rec, fetched, meters
        assert call(f'USB mix, meters {meters}', mix, SCRATCH, SCRATCH + 256, 128) == 1
        assert v.mu.mem_read(SCRATCH, 512) == dry
        levels = struct.unpack('<16H', v.mu.mem_read(usb + U_REC - 32, 32))
        assert levels[:channels // 2] == tuple(meters * i for i in range(2, channels + 1, 2))
    return True


if __name__ == '__main__':
    main(run)
