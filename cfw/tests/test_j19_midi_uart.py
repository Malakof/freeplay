#!/usr/bin/env python3
"""K66 only. Verify a burst of 48 releases reaches the emulated UART4.

VPLAY_PROFILE=play-1.6.0-k66 python3 cfw/tests/test_j19_midi_uart.py <patched.ppf>
Use a matching link map. IRQs drain between calls, never inside a burst.
"""
from unicorn import UC_HOOK_MEM_WRITE

from vdev_jam import main
from vdev_midi_overlap import CC, FX, JACK, Midi, OFF, ON
from vdev_midifx import K66

UART4_DATA = 0x400ea007


class JackUart(Midi):
    def __init__(self, ppf, work):
        super().__init__(ppf, work)
        self.tx = bytearray()
        self.expected = bytearray()
        self.v.service_irqs()
        self.v.mu.hook_add(UC_HOOK_MEM_WRITE, lambda mu, access, addr, size, val, ud: self.tx.append(val & 255),
                           begin=UART4_DATA, end=UART4_DATA)

    def driver(self, cpu, m):
        # Observe the stock driver's input and let the driver run to completion.
        status = {ON: 0x90, OFF: 0x80, CC: 0xb0}[m[0]]
        self.expected.extend((status | m[4], m[6], m[7]))

    def call(self, fn, *args):
        super().call(fn, *args)
        self.v.service_irqs()
        assert not self.v.stopped, self.v.stopped
        assert self.tx == self.expected, (len(self.tx), len(self.expected), self.tx[-9:], self.expected[-9:])


def run(ppf, work):
    if not K66:
        raise ValueError('This test requires VPLAY_PROFILE=play-1.6.0-k66')
    midi = JackUart(ppf, work)
    # Keep the new inputs one octave below and disjoint from the old notes.
    pitches = [*range(48, 60), *range(72, 76)]
    held = [pitch for pitch in pitches for _ in range(2)]
    for stop in (False, True):
        midi.v.w32(midi.save + 588, FX)
        for i in range(0, len(held), 8):
            for pitch in held[i:i + 8]:
                midi.msg(JACK, ON, pitch, 95)
            midi.tick(1)
            midi.msg(JACK, CC, 123)
            midi.expect((JACK, ON, held[i]), (JACK, OFF, held[i]), (JACK, CC, 123))

        midi.v.w32(midi.save + 588, FX & ~1)  # Echo only
        for pitch in pitches:
            midi.msg(JACK, ON, pitch - 12, 80)
            midi.msg(JACK, OFF, pitch - 12)
            midi.expect((JACK, ON, pitch - 12), (JACK, OFF, pitch - 12))
        midi.tick(16)
        midi.expect(*[(JACK, ON, pitch) for pitch in pitches])

        start = len(midi.tx)
        for pitch in held:
            midi.msg(JACK, OFF, pitch, 95)
        midi.tick(3 if stop else 7)
        midi.expect()
        burst = [(JACK, OFF, pitch) for pitch in pitches for _ in range(3)]
        if stop:
            midi.msg(JACK, CC, 123)
            burst.append((JACK, CC, 123))
        else:
            midi.tick(1)
        midi.expect(*burst)
        size = len(midi.tx) - start
        assert size == len(burst) * 3, size
        midi.tick(16)
        midi.expect()
        print('PASS 48 releases', 'before CC123' if stop else 'at gate end', size, 'UART4 bytes')
    return True


if __name__ == '__main__':
    main(run)
