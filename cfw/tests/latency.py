#!/usr/bin/env python3
"""How long common interactions take on the virtual Play+ / Play, input to screen and input to pads.

For each action the firmware's own input handler runs from the listener (as a real press / turn would), and this
counts, exactly (a block hook with per-block instruction counts):
  * CPU instructions from the handler's start to the first display swap after it (the frame that shows it),
  * the bytes sent to the EVE display chip meanwhile (SPI: real bus time = bytes * 8 / SPI clock),
  * CPU instructions to the next pad-LED frame transfer (Play+ / Play RT) and the frames sent.
The vdev has no bus, flash or cache timing: instructions are CPU work, SPI bytes are bus work; together they
compare builds (stock vs FreePlay) and point at the hot spots. Not a stopwatch on the hardware.

usage: latency.py <ppf> <boot.snap> [--json OUT]   (VPLAY_PROFILE selects the board, as for every vdev test)
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS  # noqa: E402
from unicorn import UC_HOOK_BLOCK  # noqa: E402


class Meter:
    def __init__(self, vp):
        self.vp = vp
        self.md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
        self.ninsn = {}
        self.count = 0
        self.armed = False
        vp.mu.hook_add(UC_HOOK_BLOCK, self._blk)
        e = vp.eve
        self.swaps = []          # instruction count at each swap
        self.spi = 0
        orig_swap, orig_spi = e.swap, e.spi

        def swap():
            if self.armed:
                self.swaps.append(self.count)
            return orig_swap()

        def spi(bus, word, tcr):
            if self.armed and e.tx is not None:
                self.spi += 1
            return orig_spi(bus, word, tcr)
        e.swap = swap
        e.spi = spi
        # the K66 board calls e.spi from k66dev's device function: route through the wrapper there too
        if getattr(vp, 'k66', False):
            dev = vp.spi[2].device

            def dev2(bus, word, pushr):
                if self.armed and e.tx is not None:
                    self.spi += 1
                return dev(bus, word, pushr)
            vp.spi[2].device = dev2
        self.leds = []
        a = vp.profile.get('led_dma_start')
        if a:
            prev = vp.addr_hooks.get(a & ~1)

            def led(vp_):
                if self.armed:
                    self.leds.append(self.count)
                if prev:
                    prev(vp_)
            vp.hook_addr(a, led)

    def _blk(self, mu, addr, size, _):
        if not self.armed:
            return
        n = self.ninsn.get(addr)
        if n is None:
            n = sum(1 for _ in self.md.disasm(bytes(mu.mem_read(addr, size)), addr)) or 1
            self.ninsn[addr] = n
        self.count += n

    def run(self, s, start, ms=250):
        """start() queues the input; measure from the moment the handler begins"""
        vp = self.vp
        self.swaps, self.leds, self.spi, self.count = [], [], 0, 0
        self.armed = True
        start()
        t0 = vp.ms
        while vp.ms - t0 < ms and not (self.swaps and (self.leds or not vp.profile.get('led_dma_start'))):
            s.run_ms(1)
        s.run_ms(5)
        self.armed = False
        return dict(insns_to_screen=self.swaps[0] if self.swaps else None,
                    insns_to_pads=self.leds[0] if self.leds else None,
                    eve_bytes=self.spi, swaps=len(self.swaps), led_frames=len(self.leds),
                    sim_ms=vp.ms - t0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('snap')
    ap.add_argument('--json')
    a = ap.parse_args()
    from session import Session
    s = Session(a.snap, ppf=a.ppf)
    vp = s.vp
    s.run_ms(300)
    m = Meter(vp)
    res = {}

    def act(name, fn, settle=400):
        res[name] = m.run(s, fn)
        print(f'{name:28s} {res[name]}', flush=True)
        s.run_ms(settle)

    inp = vp.inputs
    act('knob turn (Filter page)', lambda: (inp.touch(11, 0), inp.knob(11, 1)))
    inp.touch(11, 1)
    s.run_ms(200)
    act('knob turn (same page again)', lambda: inp.knob(11, 1))
    act('knob turn (Volume page)', lambda: inp.knob(6, -1))
    act('step pad press (trig on)', lambda: inp.pad(0, 3, 0))
    act('step pad release', lambda: inp.pad(0, 3, 1))
    act('Play', lambda: inp.button(8, 0))
    inp.button(8, 1)
    s.run_ms(300)
    act('Stop', lambda: inp.button(8, 0))
    inp.button(8, 1)
    s.run_ms(300)
    act('Menu open (encoder click)', lambda: (inp.button(6, 0), inp.button(6, 1)))
    act('menu scroll (encoder)', lambda: inp.encoder(1))
    act('enter submenu', lambda: (inp.button(0, 0), inp.button(0, 1)))
    act('Back', lambda: (inp.button(7, 0), inp.button(7, 1)))
    if a.json:
        json.dump(res, open(a.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
