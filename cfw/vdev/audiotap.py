"""The Play's audio output as the codec gets it: every block the audio routine writes into one half of the codec
buffer; a write hook notes which, and after the block (hle audio_taps) that half is appended to .frames.
halves: (address of half 0, half 1), each `n` stereo s16 frames."""
import struct
from unicorn import UC_HOOK_MEM_WRITE


class CodecTap:
    def __init__(self, vp, halves, n=128):
        self.vp, self.halves, self.n = vp, halves, n
        self.size = n * 4
        lo, hi = min(halves), max(halves) + self.size
        self.touched = set()
        self.frames = []                # (L, R)
        self.blocks = []                # (ms, half)
        vp.mu.hook_add(UC_HOOK_MEM_WRITE, self._w, begin=lo, end=hi - 1)
        vp.audio_taps = getattr(vp, 'audio_taps', []) + [self.tap]

    def _w(self, mu, access, addr, size, value, _):
        for i, h in enumerate(self.halves):
            if h <= addr < h + self.size:
                self.touched.add(i)

    def tap(self, vp):
        t, self.touched = self.touched, set()
        if len(t) != 1:
            self.blocks.append((vp.ms, None if not t else tuple(sorted(t))))
            return
        h = t.pop()
        self.blocks.append((vp.ms, h))
        raw = struct.unpack(f'<{2 * self.n}h', bytes(vp.mu.mem_read(self.halves[h], self.size)))
        self.frames += list(zip(raw[0::2], raw[1::2]))
