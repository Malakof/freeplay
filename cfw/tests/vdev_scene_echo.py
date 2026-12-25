#!/usr/bin/env python3
"""J7. Perform controls, sequencer and Jack. Deterministic stress at accelerated tempo."""
from collections import Counter
import struct
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0
from vdev_midifx import K66, DEV_VT, STOCK_HANDLER, SCRATCH, BTN_PLAY, MFX_PTR
from vdev_jam import device, midi, jack, main, link_symbol
import hle


class Scene:
    def __init__(self, ppf, work):
        d = self.d = device(ppf, work)
        self.s, self.vp = s, vp = d.s, d.vp
        self.results, self.sent = [], []
        self.capture_only = False
        self.fn = lambda name: link_symbol(ppf, 'cfw_' + name) | 1
        self.tick_fn = self.fn('mfx_tick')
        self.state = vp.call_fn(self.fn('jam_state'))
        self.mx = vp.r32(vp.profile['cfw_ram'] + MFX_PTR)
        self.save = vp.call_fn(self.fn('mod_save_data'))
        base = 0x1fff0000 if K66 else 0x20000000
        data = bytes(vp.mu.mem_read(base, 0x40000 if K66 else 0x80000))
        self.dev = base + data.index(struct.pack('<I', DEV_VT))
        midi(d)
        jack(d, 0, 60)
        jack(d, 1, 67)
        s.pad(0, 19, hold_ms=40, after_ms=120)
        s.tap(9, after_ms=150)
        self.check('Perform, only MIDI 1 selected', vp.r32(d.sel + 12) == 256)

        def output(cpu):
            m = cpu.mu.mem_read(cpu.mu.reg_read(UC_ARM_REG_R1), 8)
            if m[0] in (4, 5, 6):
                self.sent.append((m[0], m[6], m[7], m[4], cpu.r32(self.mx + 4)))

            if self.capture_only:  # no UART IRQ while call_fn drives the audio clock
                cpu.mu.reg_write(UC_ARM_REG_R0, 0)
                cpu.mu.reg_write(UC_ARM_REG_PC, cpu.mu.reg_read(UC_ARM_REG_LR))
        vp.hook_addr(STOCK_HANDLER, output)

    def check(self, title, ok, info=None):
        self.results.append(bool(ok))
        print(('PASS ' if ok else 'FAIL ') + title, '' if ok else info, flush=True)

    def tick(self, n=1):
        for _ in range(n):
            self.vp.call_fn(self.tick_fn)

    def pad(self, k, action=0):
        self.vp.call_fn(self.fn('in_pad'), self.d.listener, k % 8 * 20 + 10 + k // 8, action, 0)
        self.tick()

    def msg(self, kind, n, v=0, row=None, ch=0):
        vp = self.vp
        vp.mu.mem_write(self.state + 71, bytes([0 if row is None else row + 9]))
        vp.mu.mem_write(SCRATCH, struct.pack('<IBBBB', kind, ch, 0, n, v))
        vp.call_fn(self.fn('midi_jack'), self.dev, SCRATCH)
        vp.mu.mem_write(self.state + 71, bytes([0]))

    def notes(self, kind):
        return [ev[1] for ev in self.sent if ev[0] == kind]

    def balanced(self):
        return Counter(self.notes(4)) == Counter(self.notes(5))

    def result(self):
        print(f'{sum(self.results)}/{len(self.results)} passed')
        return all(self.results)


def run(ppf, work):
    x = Scene(ppf, work)
    s, vp = x.s, x.vp
    original = bytes(vp.mu.mem_read(x.save + 588, 128))
    hle.enable_audio(vp)
    vp.inputs.pad(0, 10, 0)
    s.run_ms(160)
    s.shot(str(work / 'perform-echo.png'))
    s.tap(BTN_PLAY, hold_ms=40, after_ms=510)
    vp.inputs.pad(0, 10, 1)
    s.run_ms(110)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=110)
    x.check('three delays on MIDI 1, MIDI 2 stays dry', sorted(x.notes(4)) == [60]*4+[67]
            and x.balanced(), (x.notes(4), x.notes(5)))
    x.capture_only = True
    vp.w32(x.mx + 8, 1536)
    repeats = [3, 3, 3, 3, 4, 4, 6, 2, 3, 3, 4, 4, 6, 6, 4, 8]
    pitch = [0]*8 + [12, -12, 7, 12, 1, -1, 0, 5]
    for k in range(16):
        x.sent.clear()
        x.pad(k)
        x.msg(4, 60, 80, 0)
        x.msg(5, 60)
        x.tick(54)
        x.pad(k, 1)
        want = [60 + pitch[k] * (i % 2 if k == 11 else i) for i in range(repeats[k]+1)]
        x.check(f'preset {k+1} and release', x.notes(4) == want and x.balanced(), x.sent[:10])
    for stop in (False, True):
        x.sent.clear()
        x.pad(0)
        for n in range(36, 52):
            x.msg(4, n, 90, 0)
            x.msg(5, n)
        x.tick(3)
        if stop:
            x.msg(6, 123)
            x.tick()
        else:
            x.pad(0, 1)
        count = len(x.sent)
        x.tick(12)
        x.check('12 voices full, ' + ('Stop' if stop else 'release'), len(x.notes(4)) == 28
                and x.balanced() and len(x.sent) == count, (x.notes(4), x.notes(5)))
        if stop:
            x.pad(0, 1)
    x.check('permanent settings intact', bytes(vp.mu.mem_read(x.save + 588, 128)) == original)
    return x.result()


if __name__ == '__main__':
    main(run)
