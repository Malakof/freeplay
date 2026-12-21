#!/usr/bin/env python3
"""Test WAVs (`make_wavs`), `link_symbol` and the boot constants, shared by the vdev suites. (Its own test, the 0.1
Slice preview widget, was dropped on 2026-11-27: the Slice engine is `vdev_slicer.py`, the Start / End page
`vdev_startend.py`.)

Was:

Boots the patched image with WAV files on the card (or restores the cached boot snapshot), loads
break120.wav into the sample pool with the stock "Load Files or Folders" browser, places 16 trigs
on track 1, holds them, opens Menu > Samples > Slice and walks x4 .. x64 / = Steps. Checks:
  * the slice panel exists only while the Slice submenu is open (our vtable in the display
    manager's table); the stock item list is hidden meanwhile and shown again afterwards,
  * the white key tiles (Points, To Folder) and the count strip (4 8 16 32 64 Steps),
  * the frame contains the waveform columns and N+1 slice markers for the highlighted count,
  * the texts (sample name, length, track/steps, slices),
  * the top key opens the Points editor in the same panel (tiles Delete / Apply, with Shift
    Clear / To Folder) and Back returns to the counts; neither key ever runs a Slice,
  * Back destroys it; the encoder click on x16 slices the steps and also destroys it.
Screenshots of every state go to --out (these are the images used in cfw/README.md).

This is the plain Slice panel a unit shows when the appended code is missing (an updater that drops the new
records): with it, Samples > Slice is the redesigned screen (vdev_slicer.py). The test therefore boots without
the appended records (VPLAY_DROP_APPENDED=1, set here) and keeps its own boot snapshot (.noext).

usage: vdev_sliceview.py <patched.ppf> [--snap BOOT.snap] [--wavdir DIR] [--out DIR]
"""
import argparse
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, BTN_ENTER  # noqa: E402

BOOT_MS = 23000
DISP_TABLE, DISP_SLOTS = 0x08, 50
SCR_DISP, SCR_LIST_SLOT = 0x04, 0x3c
W_W = 0x24
WAVES = ('break120.wav', 'break_st.wav', 'longpad.wav')
ITEMS = ['x4', 'x8', 'x16', 'x32', 'x64', '= Steps']


def make_wavs(d):
    """Deterministic test loops (one bar at 120 BPM: kicks, snares, hats), mono + stereo + a pad."""
    import numpy as np
    import wave
    os.makedirs(d, exist_ok=True)
    sr, beat = 44100, 0.5
    n = int(sr * beat * 4)
    out = np.zeros(n)
    rng = np.random.default_rng(1)

    def add(at, sig):
        i0 = int(at * sr)
        seg = out[i0:i0 + len(sig)]
        seg += sig[:len(seg)]

    def kick():
        tt = np.arange(int(0.35 * sr)) / sr
        return np.sin(2 * np.pi * np.cumsum(50 + 120 * np.exp(-tt * 30)) / sr) * np.exp(-tt * 9)

    def snare():
        tt = np.arange(int(0.25 * sr)) / sr
        return (rng.standard_normal(len(tt)) * 0.6 + np.sin(2 * np.pi * 190 * tt) * 0.5) * np.exp(-tt * 18)

    def hat(a):
        tt = np.arange(int(0.06 * sr)) / sr
        return rng.standard_normal(len(tt)) * a * np.exp(-tt * 70)
    e = beat / 2
    for k in range(8):
        add(k * e, hat(0.2 if k % 2 else 0.3))
    for at in (0, 3 * e, 4.5 * e, 5 * e):
        add(at, kick())
    for at in (2 * e, 6 * e):
        add(at, snare())
    out /= np.max(np.abs(out)) * 1.05
    mono = (out * 32767).astype('<i2')

    def write(name, data, ch):
        with wave.open(os.path.join(d, name), 'wb') as w:
            w.setnchannels(ch)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes(data.tobytes())
    write(WAVES[0], mono, 1)
    write(WAVES[1], np.stack([mono, np.roll(mono, 2000) // 2], 1).astype('<i2'), 2)
    t = np.arange(20 * sr) / sr
    write(WAVES[2], (np.sin(2 * np.pi * 110 * t) * np.minimum(1, t / 2) * np.exp(-t / 10) * 20000).astype('<i2'), 1)


def link_symbol(ppf, name):
    """a CFW symbol's address from the link map next to the .ppf; a two-image build (the universal Play file) has
    one map per image: the one of the board being emulated ($VPLAY_PROFILE)"""
    d = os.path.dirname(os.path.abspath(ppf))
    img = 'k66' if os.environ.get('VPLAY_PROFILE') == 'play-1.6.0-k66' else 'rt1062'
    mp = next((p for p in (os.path.join(d, f'link_{img}.map'), os.path.join(d, 'link.map')) if os.path.exists(p)))
    for ln in open(mp):
        p = ln.split()
        if len(p) == 2 and p[1] == name:
            return int(p[0], 16)
    raise KeyError(name)
