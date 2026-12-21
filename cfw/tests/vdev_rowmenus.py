"""Canvas 45 / 46 on the virtual Play+ (menu.c, batch 39-40): Scales like the FX editor (keyboard, boxes ROOT / SCALE /
FILTER; encoder moves, click edits, click on FILTER flips it), note numbers beside note names (Fill Config), the Polyphony voices
strip and the Model card (Synth 1). usage: vdev_rowmenus.py image.ppf [shots_dir]   (exit status 0 = all pass)"""
import os, sys
TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # this checkout
sys.path[:0] = [TOP + '/cfw/tests', TOP + '/cfw/vdev', TOP + '/cfw/tools']
os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-rowmenus')
from vdev_sliceview import BOOT_MS
import stage, flows
from session import Session

ppf, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
work = os.environ['VPLAY_DIR']
os.makedirs(work, exist_ok=True)
snap = work + '/boot.snap'
if not os.path.exists(snap):
    stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True)
res, texts, last = [], [], []


def check(name, ok, detail=''):
    res.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)


def session(path):
    global s
    s = Session(snap, ppf=ppf)
    e = s.vp.eve
    o = e.text
    e.text = lambda x, y, f, op, t: (texts.append((y, x, t)), o(x, y, f, op, t))[1]
    s.run_ms(300)
    flows.open_menu(s)
    for i in path:
        flows.enter_item(s, i, after_ms=500)


def shown(act=None, ms=400):
    texts.clear()
    if act:
        act()
    else:
        s.turn(0, after_ms=ms)
    s.run_ms(ms)
    last[:] = sorted(texts)
    return [t for y, x, t in last if y > 24]


def after(t, k):  # our page's value under its label
    return t[t.index(k) + 1] if k in t and t.index(k) + 1 < len(t) else None


def box(k):  # a v3 box's value: the text under its label, same x
    lab = [(y, x) for y, x, s_ in last if s_ == k and y > 140]
    if not lab:
        return None
    y0, x0 = lab[-1]
    v = [(y, s_) for y, x, s_ in last if x == x0 and y > y0]
    return min(v)[1] if v else None


def shot(n):
    if out:
        s.shot(f'{out}/{n}.png')


PLAY = os.environ.get('VPLAY_PROFILE', '').startswith('play-1.6')  # the Play: no Synths row, no synth rows
session([4 if PLAY else 5])                           # Scales (File Samples LFO Matrix [Synths] Scales MIDI Settings)
t = shown()
shot('scales')
check('Scales page: boxes ROOT / SCALE / FILTER', all(k in t for k in ('ROOT', 'SCALE', 'FILTER')), t)
s.turn(5, after_ms=300)                               # to the last box: FILTER
t = shown(lambda: s.tap(6, after_ms=300))
check('click on FILTER: Off -> On', box('FILTER') == 'On', t)
s.turn(-5, after_ms=300)                              # ROOT
s.tap(0, after_ms=300)                                # edit it (stock's option edit)
t = shown(lambda: s.turn(1, after_ms=300))
check('ROOT edited: C -> C#', box('ROOT') == 'C#', t)
s.tap(0, after_ms=300)                                # done
s.tap(3, after_ms=300)                                # the bottom key: SCALE, edit it
t = shown(lambda: s.turn(2, after_ms=300))
check('bottom key: SCALE edited, not Chromatic any more', box('SCALE') not in (None, 'Chromatic'), t)
shot('scales_type')

session([6 if PLAY else 7, 7])                        # Settings > Fill Config
flows.enter_item(s, 1, after_ms=400)                  # Kick Note: edit
t = shown(lambda: s.turn(1, after_ms=300))
note = [x for x in t if x.startswith('<')]
check('Fill Config: note name with its number', note and any(x.isdigit() for x in t), t)
shot('fill')

session([1])                                          # Samples: Delete Unused Samples asks first (batch 46)
s.turn(3, after_ms=300)
t = shown(lambda: s.tap(0, after_ms=300))
check('Delete Unused: the first press asks', 'Press again to delete' in t, t)
t = shown(lambda: s.tap(0, after_ms=3000))
check('Delete Unused: the second deletes and reports', any(x.startswith('Freed ') or x == 'No unused samples' for x in t), t)
# File > Export: the preview of what each export writes (batch 47; the Play: 10 stems)
session([0, 4])
t = shown(lambda: s.turn(0, after_ms=300))
check('Export Pattern Master: 1 file and where', any(x.startswith('1 file, about') for x in t) and any(x.startswith('/Export/') for x in t), t)
# its size: the longest track at its speed (stock's export: length x num / den, track vtable +0x04 / +0x18 / +0x1c) at
# the tempo, + 1.1 s, 16-bit stereo; track 2 set to twice as slow by stock's setter (vtable +0x0c: (track, den, num))
import struct
import boards
vp = s.vp
pv = vp.r32(vp.profile['app'] + 0x38 + 0x2c + 0x5c)                     # ctrl + CTRL_SEL + SEL_PVIEW
trks = [vp.call_fn(vp.r32(vp.r32(pv)), pv, k) for k in range(16)]
vf = lambda trk, o, *a: vp.call_fn(vp.r32(vp.r32(trk) + o), trk, *a)   # noqa: E731
vf(trks[1], 0x0c, 1, 2)
bpm = struct.unpack('<f', vp.mu.mem_read(vp.r32(vp.profile['app'] + boards.of(vp).APP_PATMGR) + 0x1f0, 4))[0]
speed = (vf(trks[1], 0x18), vf(trks[1], 0x1c))
steps = max(vf(k, 4) * vf(k, 0x18) / vf(k, 0x1c) for k in trks if vf(k, 0x1c))
kb = int((steps * 15.0 / bpm + 1.1) * 172.27)
want = f'1 file, about {((kb * 10 + 512) >> 10) // 10}.{((kb * 10 + 512) >> 10) % 10} MB'
t = shown(lambda: s.turn(0, after_ms=300))
check('Export Pattern Master: the size at the tracks\' speeds (track 2 at 2/1)', speed == (2, 1) and want in t,
      f'speed {speed} want {want!r} {[x for x in t if "about" in x]}')
t = shown(lambda: s.turn(1, after_ms=300))
check('Export Pattern Stems: its files', any(x.startswith(('10' if PLAY else '13') + ' files, about') for x in t), t)
session([5 if PLAY else 6, 0])  # MIDI > CC Mapping as a grid (batch 49)
t = shown(lambda: s.turn(1, after_ms=300))
check('CC Mapping: the channel grid and the open channel', 'JACK 1-16' in t and 'Jack channel 2' in t and 'CC 74' in t, t)
if not PLAY:  # Settings > Enter USB Storage Mode, our screen (the Play has no USB storage mode)
    session([7])
    t = shown(lambda: flows.enter_item(s, 8, after_ms=800))
    check('USB storage: our quiet screen', 'USB storage' in t and 'The card is open on the computer.' in t, t)
    wmode = lambda: s.vp.mu.mem_read(s.vp.profile['cfw_ram'] + 0x08 + 0x29, 1)[0]   # noqa: E731 cfw_view.wmode
    w0 = wmode()
    t = shown(lambda: s.tap(7, after_ms=1500))    # Back: out of USB Storage Mode (cfw_usb_screen_hide closes our view)
    check('USB storage: Back leaves it, the Settings list again', w0 == 13 and wmode() == 8 and 'Enter USB Storage Mode' in t
          and 'USB storage' not in t, f'wmode {w0} -> {wmode()} {t[:6]}')
if PLAY:
    print(f'{sum(res)}/{len(res)} passed')
    sys.exit(0 if all(res) else 1)
session([4, 0])                                       # Synths > Synth 1
flows.enter_item(s, 2, after_ms=400)                  # Polyphony: edit
shot('poly')
check('Polyphony edit draws (rows shift)', 'Polyphony' in shown(), '')
session([4, 0])
flows.enter_item(s, 0, after_ms=400)                  # Model: edit -> the card
t = shown()
shot('model')
check('Model card: engines and the note', 'Changing the model loads its init patch.' in t and 'Percussion' in t, t)
print(f'{sum(res)}/{len(res)} passed')
sys.exit(0 if all(res) else 1)
