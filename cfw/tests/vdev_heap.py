#!/usr/bin/env python3
"""Stock's heap never runs out (Play+ / Play RT). Stock's operator new, when an allocation comes back empty, lights all
160 pads red and stops in a loop (the user's Play, 2026-12-02: the timing image held 4 KB of the RT's stock heap and
Settings froze it so). This boots the image, walks every menu (each top-level item entered, scrolled to its end, left),
Settings twice, and counts the allocations that came back empty (fw_alloc_failed in symbols.ld, with the caller).
Then the user's Play (2026-12-12: all pads red on every sample load): the heap the device does not have taken first
(DEVICE_LESS), Menu > Samples > Load Files, a folder of BIG_N long-named WAVs opened (stock lists it into the heap), one
loaded. Last, the heap left: 256-byte blocks taken from stock's allocator (fw_alloc_raw) until it refuses or PROBE_MAX is
reached (the state is spent after that; at least HEAP_MIN must be left). The cap matters: on the Play+ the heap grows up
in DTCM toward the stack with nothing between, so draining it ran into the stack (~61 KB in) and wrecked the run.

usage: vdev_heap.py <image.ppf>   (exit status 0 = all pass)
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'vdev'))
sys.path.insert(0, HERE)
from unicorn import arm_const as A  # noqa: E402
from vdev_slice import Device, boot_snapshot  # noqa: E402
import boards  # noqa: E402
import flows  # noqa: E402

# The devices boot with this much more of stock's heap in use than the vdev: the timing image's 4 KB block sat at
# 0x200388c8 on the user's Play and 0x200365b8 here, 0x2004d450 / 0x2004ced0 on the Play+ (docs/notes/timing).
DEVICE_LESS = {'playplus-1.3.0': 1408, 'play-1.6.0-rt': 8976}
BIG_N = 240             # the folder's WAVs (the user's card: 242 entries in one folder)
# what must be left after all that: the RT's heap ends at a fixed address (its sbrk limit, raised by target.json from
# 0x20039c1c to 0x2004e600); the Play+'s grows toward the stack (~61 KB in: the probe stops well short of it)
HEAP_MIN = {'playplus-1.3.0': 12 * 1024, 'play-1.6.0-rt': 32 * 1024}
PROBE_MAX = {'playplus-1.3.0': 16 * 1024, 'play-1.6.0-rt': 48 * 1024}
BIG = 'Big Folder'
SHOWS = {'Matrix': 'RATE'}   # (a text the screen draws when it is not the item's name: the Matrix's last cell, "Rate";
                            # its "LFO" header is no proof: the menu list redrawn underneath says "LFO" too)
MENUS = {'playplus-1.3.0': ('File', 'Samples', 'LFO', 'Matrix', 'Synths', 'Scales', 'MIDI', 'Settings'),
         'play-1.6.0-rt': ('File', 'Samples', 'LFO', 'Matrix', 'Scales', 'MIDI', 'Settings')}


def main():
    ppf = [a for a in sys.argv[1:] if not a.startswith('--')][0]
    work = os.path.join(os.environ.setdefault('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'heap')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    snap = os.path.join(work, os.path.basename(ppf) + '.big.snap')
    if not os.path.exists(snap):
        fr = 100   # (tiny WAVs: the listing is what costs the heap)
        wav = (b'RIFF' + struct.pack('<I', 36 + fr * 2) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 44100, 88200, 2, 16)
               + b'data' + struct.pack('<I', fr * 2) + bytes(fr * 2))
        boot_snapshot(ppf, snap, {f'/Samples/{BIG}/Long Sample Name For The Heap {i:03d}.wav': wav for i in range(BIG_N)})
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    B = boards.of(vp)
    failed = []

    def empty(vp, *a):   # (the wrapper pushed r4-r7, lr and took 12 bytes: the caller's return address at sp + 0x1c)
        failed.append((vp.ms, hex(vp.r32(vp.mu.reg_read(A.UC_ARM_REG_SP) + 0x1c))))
    vp.hook_addr(B.sym('fw_alloc_failed'), empty)
    results = []

    def check(name, ok, detail=''):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)

    names = MENUS[vp.profile['name']]
    s.run_ms(500)
    for i, nm in enumerate(names + ('Settings',)):
        before, opened = len(failed), False
        k = names.index(nm) if nm == 'Settings' else i
        try:
            flows.open_menu(s)
            flows.enter_item(s, k, after_ms=600)
            shown = ' '.join(d.texts()[-40:]).upper()
            opened = SHOWS.get(nm, nm).upper() in shown and (nm in SHOWS or flows.current_screen(s) == 'menu')
            s.turn(64, after_ms=600)   # (to its last row: every row built)
            flows.close_menu(s)
        except Exception as e:
            failed.append((vp.ms, f'exception {e}'))
        check(f'Menu > {nm}: opened, every allocation served', opened and len(failed) == before,
              f'opened {opened}, empty allocations {failed[before:][:4]}')
    bd = vp.profile['name']
    k = 0
    while k * 256 < DEVICE_LESS[bd] and vp.call_fn(B.sym('fw_alloc_raw'), 0, 256):
        k += 1
    before, nrows = len(failed), 0
    try:
        flows.open_menu(s)
        flows.enter_item(s, flows.MENU_SAMPLES)
        flows.enter_item(s, flows.SAMPLES_LOAD_FILES, after_ms=1500)
        br = vp.r32(vp.r32(d.listener + 8) + 8)   # (the browser screen: +0x60 rows, +0x68 their names; browser.c)
        s.turn(1, after_ms=400)                   # "/.." -> the folder
        s.tap(flows.BTN_ENTER, after_ms=2000)     # (the top key on a folder: open it)
        nrows = vp.r32(br + 0x60)
        s.turn(BIG_N // 2, after_ms=600)
        s.tap(flows.BTN_SOFT3, after_ms=800)      # Load Wav, <Add New Folder>, Auto Name, confirm (flows.load_samples)
        s.turn(12, after_ms=300)
        s.tap(flows.BTN_ENTER, after_ms=800)
        s.tap(flows.BTN_SOFT3, after_ms=500)
        s.tap(flows.BTN_ENTER, after_ms=4000)
        flows.close_menu(s)
    except Exception as e:
        failed.append((vp.ms, f'exception {e}'))
    check(f'{DEVICE_LESS[bd]} bytes less heap (the device): a folder of {BIG_N} WAVs listed, one loaded, every '
          'allocation served', nrows == BIG_N + 1 and len(failed) == before, f'rows {nrows}, empty allocations {failed[before:][:4]}')
    n, cap = 0, PROBE_MAX[bd]
    while n < cap // 256 and vp.call_fn(B.sym('fw_alloc_raw'), 0, 256):
        n += 1
    left = f'at least {cap}' if n * 256 >= cap else f'about {n * 256}'
    check(f'heap left after all that at least {HEAP_MIN[bd]} bytes', n * 256 >= HEAP_MIN[bd], f'{left} bytes')
    print(f'     heap left: {left} bytes (256-byte blocks)', flush=True)
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
