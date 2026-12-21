#!/usr/bin/env python3
"""The timing measurement build (CFW_MEASURE=1: PlayPlus_Timing.ppf / PolyendPlay_Timing.ppf, src/measure.c) on the
virtual Play+ / Play RT. It boots (the snapshot runs to 23 s: the kernels at 10 s, the card test at 12 s, the file
from 15 s), turns the audio clock on, plays 8 s, stops, and /FreePlay/timing.txt must have every part filled in: the clock, the core and MPU
setup, every kernel whose memory is there, each path stopped and the audio / main-loop paths playing, the card test
without errors, the scratch file deleted, the file written again every 5 s. The file is the virtual device's side of
the calibration (docs/DEBUG_PLAN.md step 0): saved next to the image as timing_vdev.txt.

usage: vdev_measure.py <PlayPlus_Timing.ppf | PolyendPlay_Timing.ppf>   (exit status 0 = all pass)
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from vdev_slice import Device, boot_snapshot  # noqa: E402
import hle  # noqa: E402
import sdcard  # noqa: E402

BTN_PLAY = 8
CORE = ('alu_dep', 'alu_ind', 'mul_dep', 'udiv_dep', 'branch', 'call', 'fadd_dep', 'fmla_dep', 'fdiv_dep', 'fsqrt_dep',
        'code_warm', 'code_cold', 'ld_dtcm', 'st_dtcm', 'ld_heap', 'ld_heap_cold', 'st_heap', 'ld_ocram', 'ld_ocram_cold',
        'ld_flash', 'ld_flash_cold', 'stride_flash')   # (stride_ocram, the pool kernels: only where that memory is)
PATHS = ('audio_render', 'audio_block', 'main_pass', 'main_stock', 'screen_refresh')
KV = re.compile(r'(\w+)=(0x[0-9a-f]+|\d+)')


def parse(text):
    out = {'kernel': {}, 'path': {}, 'card': {}, 'clock': {}, 'addr': {}, 'head': ''}
    for line in text.splitlines():
        w = line.split()
        if not w:
            continue
        kv = {k: int(v, 0) for k, v in KV.findall(line)}
        if w[0] == 'FreePlay':
            out['head'] = line
            out['files'] = kv.get('file', 0)
        elif w[0] == 'kernel':
            out['kernel'][w[1]] = kv
        elif w[0] == 'path':
            out['path'][(w[1], w[2])] = kv
        elif w[0] in ('card', 'clock', 'addr'):
            out[w[0]] = kv
    return out


def main():
    ppf = sys.argv[1]
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'measure')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    snap = os.path.join(work, os.path.basename(ppf) + '.snap')
    if not os.path.exists(snap):
        boot_snapshot(ppf, snap)
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    hle.enable_audio(vp)   # (the audio clock: the callback the render paths time, and what runs the sequencer)
    s.tap(BTN_PLAY, hold_ms=40, after_ms=8000)   # playing: the files at 25 and 30 s
    s.tap(BTN_PLAY, hold_ms=40, after_ms=6000)   # stopped again: the file at 35 s
    raw = sdcard.read_file(vp.card.path, '/FreePlay/timing.txt')
    results = []

    def check(name, ok, detail=''):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    check('/FreePlay/timing.txt written', raw is not None)
    if raw is None:
        print(f'{sum(results)}/{len(results)} passed')
        return 1
    text = raw.decode('ascii', 'replace')
    with open(os.path.join(os.path.dirname(os.path.abspath(ppf)), 'timing_vdev.txt'), 'w') as f:
        f.write(text)
    t = parse(text)
    board = 'playplus-1.3.0' if 'playplus' in vp.profile['name'] else 'play-1.6.0-rt'
    check('the head names the board and the build', t['head'].startswith('FreePlay timing ' + board) and
          'build=0x' in t['head'], t['head'])
    check('written again every 5 s (at least 5 files by 35 s)', t.get('files', 0) >= 5, f"file={t.get('files')}")
    cpm = t['clock'].get('cycles_per_ms', 0)
    check('the clock: cycles a millisecond over at least 1 s', cpm > 0 and t['clock'].get('over_ms', 0) >= 1000,
          str(t['clock']))
    bad = [k for k in CORE if not (0 < t['kernel'].get(k, {}).get('best', 0) <= t['kernel'].get(k, {}).get('worst', 0))]
    check(f'every core and memory kernel timed ({len(CORE)}), best <= worst', not bad, f'missing / wrong {bad}')
    ks = ', '.join(f"{k} {v.get('best')}" for k, v in t['kernel'].items())
    print(f'     kernels (best cycles): {ks}', flush=True)
    print(f"     addr: {', '.join(f'{k} {v:#x}' for k, v in t['addr'].items())}", flush=True)
    stopped = [p for p in PATHS if t['path'].get((p, 'stopped'), {}).get('n', 0) == 0]
    check('every path seen while stopped', not stopped, f'none for {stopped}')
    playing = [p for p in PATHS[:4] if t['path'].get((p, 'playing'), {}).get('n', 0) == 0]
    check('the audio and main-loop paths seen while playing', not playing, f'none for {playing}')
    order = [k for k, v in t['path'].items() if v.get('n') and not v.get('min', 0) <= v.get('max', 0)]
    check('min <= max on every path', not order, str(order))
    c = t['card']
    check('the card test: 64 KB written and read back, no errors',
          c.get('errors') == 0 and c.get('write_cycles', 0) > 0 and c.get('read_cycles', 0) > 0, str(c))
    check('its scratch file deleted', sdcard.read_file(vp.card.path, '/FreePlay/timing.bin') is None)
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
