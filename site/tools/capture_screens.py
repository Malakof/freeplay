"""(Run with the private repo's vdev: python -I -B capture_screens.py <vdev tree> <FreePlay .ppf> <out dir> [scene,scene])
Website replay set: per scene the screen + all 160 pad LEDs, stopped (1 frame) and playing (24 frames over one 16-step
loop at 120 BPM, from the Play press). Scenes already in <out dir>/man.json and not captured again are kept.
The project: a full 8-track pattern, notes locked on the melodic tracks (the screensavers are sown from it).
Chance: the three pairs on track 1's trigs, each page with step 1 held (the page shows the held trig's pairs).
Screensavers: 15 s in, 400 frames at 50 ms while stopped.
slicer_demo: one take at 30 fps, locked to the display's own 30 Hz redraw (so the playhead moves evenly): knob 7 picks
2 -> 16 slices, PLACE One per step writes them to the steps, Play: the playhead walks slices 1 to 16, twice. Its cues
(frame, model part, detents; 0 = a press) let the site turn the knob and press the keys on the model in step."""
import os, sys, hashlib, json
DBG, PPF, OUT = sys.argv[1:4]
ONLY = set(sys.argv[4].split(',')) if len(sys.argv) > 4 else None
sys.path[:0] = [os.path.join(DBG, 'cfw/vdev'), os.path.join(DBG, 'cfw/tests')]
from vdev_slice import Device
from vdev_sliceview import BOOT_MS, WAVES, make_wavs
from viewer import leds
import flows, hle, boards, stage
work = os.environ['VPLAY_DIR']
snap = os.path.join(work, 'site.wav.boot.snap')
LONG = 'longtrack.wav'                            # 12 s: 4 bars at 80 BPM, played at 40 BPM over 32 steps (long_demo); streamed

def make_long(path):                               # a pad, then hats, then the beat and a bass: the waveform tells the story
    import numpy as np, wave
    sr, beat = 44100, 0.75; n = int(sr * beat * 16); t = np.arange(n) / sr; out = np.zeros(n); rng = np.random.default_rng(5)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    for b, chord in enumerate(([57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 60], [55, 59, 62, 65])):
        i0, i1 = int(b * 4 * beat * sr), int((b + 1) * 4 * beat * sr); tt = t[i0:i1] - t[i0]
        env = np.minimum(1, tt / 0.6) * np.exp(-tt * 0.15)
        out[i0:i1] += 0.42 * env * sum(np.sin(2 * np.pi * hz(m) * tt) + 0.3 * np.sin(4 * np.pi * hz(m) * tt) for m in chord) / 4
        if b >= 2: out[i0:i1] += 0.22 * np.sign(np.sin(2 * np.pi * hz(chord[0] - 24) * tt)) * np.exp(-(tt % (2 * beat)) * 2.5)
    def hit(at, sig):
        i = int(at * sr); out[i:i + len(sig)] += sig[:n - i]
    k = np.arange(int(0.35 * sr)) / sr
    for q in range(4, 32):                         # 8ths from bar 2
        hit(q * beat / 2, 0.16 * np.diff(rng.normal(size=1500), prepend=0) * np.exp(-np.arange(1500) / 300))
    for q in range(8, 16):                         # the beat from bar 3
        hit(q * beat, 0.6 * np.sin(2 * np.pi * (50 * k + 60 * (1 - np.exp(-k * 25)) / 25)) * np.exp(-k * 9))
        if q % 2: hit(q * beat, 0.35 * rng.normal(size=len(k)) * np.exp(-k * 18))
    out *= 0.9 / np.abs(out).max()
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((out * 32767).astype('<i2').tobytes())

if not os.path.exists(snap):                       # one-off: boot the image with the test WAVs on the card
    wavdir = os.path.join(work, 'wavs')
    if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES): make_wavs(wavdir)
    if not os.path.exists(os.path.join(wavdir, LONG)): make_long(os.path.join(wavdir, LONG))
    files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES + (LONG,)}
    print('booting (one-off) ...', flush=True)
    stage.stage(PPF, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
TOP, BOT, CLICK, BACK, PLAY, PERF, SHIFT, VIEW = 0, 3, 6, 7, 8, 9, 10, 11
GRID = ['x..xx.x.x..xx.x.',                # track 1: the break (8 trigs)
        '....x.......x..x', 'x.x.x.x.x.x.x.xx', '..x...x...x...xx',
        'x..x..x.x..x..x.', '..x.x...x.x.x...', 'x.....x.x.....x.', '...x.......x..x.']
NOTES = {4: [0, 3, 5, 0, 7, 3], 5: [7, 5, 3, 2, 0], 6: [0, 4, 7, 4], 7: [12, 7, 3]}   # semitones per trig, step order
SAMPLE = {1: 1, 2: 1, 3: 1, 4: 1, 5: 2, 6: 1, 7: 2}   # pool slot per track: 0 break120 (track 1 only), 1 break_st, 2 longpad
CHANCE = ((5, 2), (13, 3), (7, 7))                 # knob 4 detents per pair (chance, action): 50% Chance + Rnd Note,
                                                   # Play 1 | Skip 3 + Rnd Octave Up, 30% Chance + Humanize
man_path = os.path.join(OUT, 'man.json')
man = json.load(open(man_path)) if os.path.exists(man_path) else {}
d = s = vp = None

def boot(samples=(0, 1, 2), rows=range(8)):        # a fresh device: the samples in the pool, the rows' trigs
    global d, s, vp
    d = Device(PPF, snap); s, vp = d.s, d.vp
    s.run_ms(200)
    flows.load_samples(s, list(samples))           # a sample of its own per track: on track 1's pages only its playhead moves
    trigs(rows)
    hle.enable_audio(vp)

def trigs(rows, notes=True):                        # tap the rows' trigs in (or out again: a tap on a trig clears it)
    for r in rows:
        for c, ch in enumerate(GRID[r]):
            if ch == 'x': s.pad(r, c, hold_ms=40, after_ms=50)
        if notes and r in SAMPLE:                  # the trigs' sample (step param 9), as Slice > To Folder's test sets it
            for c in [c for c, ch in enumerate(GRID[r]) if ch == 'x']:
                st = d.step(r, c); vp.call_fn(d.vfn(st, 0x10), st, 9, SAMPLE[r])
        if notes and r in NOTES:                   # hold a trig + turn Note: its note
            for c, n in zip([c for c, ch in enumerate(GRID[r]) if ch == 'x'], NOTES[r]):
                if n: d.hold(r, [c]); s.run_ms(150); s.knob(1, n, after_ms=150); d.release(r, [c]); s.run_ms(200)

def save(key, ent):
    man[key] = ent
    json.dump(man, open(man_path, 'w'))

def shot(key, i, seen):                            # frame i of key: its PNG, or the earlier frame it repeats
    p = os.path.join(OUT, key, f'{i:03d}.png'); s.shot(p)
    h = hashlib.md5(open(p, 'rb').read()).hexdigest()
    if h in seen: os.remove(p)
    else: seen[h] = f'{i:03d}'
    return seen[h]

def grab(key, n, ms):                              # n frames, ms apart on average (whole ms, no drift)
    os.makedirs(os.path.join(OUT, key), exist_ok=True)
    seen, imgs, pads = {}, [], []
    for i in range(n):
        imgs.append(shot(key, i, seen)); pads.append(leds(vp))
        if ms: s.run_ms(round((i + 1) * ms) - round(i * ms))
    return imgs, pads

def scene(key, setup=None, teardown=None, play=True, frames=24):
    if setup: setup()
    if ONLY and key not in ONLY:
        if teardown: teardown()
        return
    s.run_ms(400)
    si, sl = grab(key + '/s', 1, 0)
    ent = {'stop': si[0], 'stop_leds': sl[0]}
    if play:
        vp.inputs.button(PLAY, 0); s.run_ms(40); vp.inputs.button(PLAY, 1)
        ent['play'], ent['play_leds'] = grab(key + '/p', frames, 2000 / frames)
        s.tap(PLAY, hold_ms=40, after_ms=400)
    if teardown: teardown()
    save(key, ent)
    print(key, len(set(ent.get('play', []))), flush=True)

def select(want):          # exactly these tracks selected (bit per track), as vdev_perform.py does it
    for _ in range(10):
        m = vp.r32(d.sel + 0x0c) & 0xffff
        if m == want: return
        if m == 0:
            trs = [r for r in range(8) if want >> r & 1]
            for r in trs: d.hold(r, [19])
            for r in reversed(trs): d.release(r, [19])
        else:
            r = ((m ^ want) & -(m ^ want)).bit_length() - 1
            d.hold(r, [19]); d.release(r, [19])
        s.run_ms(250)
    print('select: wanted', hex(want), 'have', hex(vp.r32(d.sel + 0x0c) & 0xffff), flush=True)

def shift_key(btn):
    vp.inputs.button(SHIFT, 0); s.run_ms(80); s.tap(btn, after_ms=400); vp.inputs.button(SHIFT, 1); s.run_ms(300)

def pair(btn):                                     # the Chance page: Shift + top / bottom key = the previous / next pair
    vp.inputs.button(SHIFT, 0); s.run_ms(100); vp.inputs.button(SHIFT, 2); s.run_ms(60)
    s.tap(btn, after_ms=300); vp.inputs.button(SHIFT, 1); s.run_ms(400)

def engine_slice():                                # Start / End: Shift + top (ENGINE), encoder +1 = Slice, Back = main
    s.touch(7); s.run_ms(300); vp.inputs.button(SHIFT, 0); s.run_ms(80); s.tap(TOP, after_ms=300)
    s.turn(1, after_ms=300); vp.inputs.button(SHIFT, 1); s.run_ms(400); s.tap(BACK, after_ms=400)

EXTRA = {'chance1', 'chance2', 'chance3', 'slicer_demo', 'mod_demo', 'sound_demo', 'long_demo', 'colour_demo', 'song', 'hero_song'}
if not ONLY or ONLY - EXTRA:
    boot()
    # track 1 selected everywhere, except Master Volume (tracks 1-4). LFO 1 -> Filter on track 1 first.
    select(1)
    s.tap(CLICK, after_ms=500); s.turn(-64, after_ms=300); s.turn(2, after_ms=200); s.tap(CLICK, after_ms=600)
    vp.inputs.button(BOT, 0); s.run_ms(80); vp.inputs.button(BOT, 2); s.run_ms(80)
    s.touch(11, hold_ms=120, after_ms=150)
    vp.inputs.button(BOT, 1); s.run_ms(300)
    scene('lfo', setup=lambda: s.run_ms(2500))           # the "Filter: LFO 1" toast clears first
    scene('matrix', setup=lambda: s.tap(BOT, after_ms=300), teardown=lambda: s.tap(BACK, after_ms=300))
    s.tap(BACK, after_ms=500); s.tap(BACK, after_ms=500)
    select(1)
    scene('home', setup=lambda: s.tap(BACK, after_ms=400))
    scene('k0', setup=lambda: (select(0b1111), s.touch(0)), teardown=lambda: select(1))
    for k in range(1, 15):
        scene(f'k{k}', setup=lambda k=k: s.touch(k))
    s.tap(BACK, after_ms=400)
    scene('menu', setup=lambda: s.tap(CLICK, after_ms=600), teardown=lambda: s.tap(BACK, after_ms=500))
    scene('perform', setup=lambda: (s.tap(PERF, after_ms=500), select(1)))
    for col in range(0, 16, 2):
        scene(f'perf{col}', setup=lambda col=col: d.hold(3, [col]), teardown=lambda col=col: (d.release(3, [col]), s.run_ms(300)))
    s.tap(PERF, after_ms=500); select(1)
    # track 1 sliced (On my trigs), as the screensavers were sown from it
    trigs(range(1, 8), notes=False)
    engine_slice(); shift_key(BOT)
    if d.tiles() != ['PLACE']: shift_key(BOT)
    s.tap(CLICK, after_ms=600); s.run_ms(400); s.tap(BACK, after_ms=500)
    trigs(range(1, 8))                             # the whole pattern again: the screensavers are sown from it
    B = boards.of(vp); ram = vp.profile['cfw_ram']
    for style, name in ((1, 'life'), (2, 'cascade'), (3, 'pipes')):
        key = 'saver_' + name
        vp.w32(ram + 0x64, style)
        vp.w32(ram + 0x50, vp.r32(B.sym('fw_millis')) - 125000)
        s.run_ms(15000)                            # well under way: the grid sown, the stack built, pipes grown
        if not ONLY or key in ONLY:
            imgs, pads = grab(key, 400, 50)
            save(key, {'loop': imgs, 'loop_leds': pads})
            print(key, len(set(imgs)), flush=True)
        s.tap(BACK, after_ms=400)

if not ONLY or ONLY & {'chance1', 'chance2', 'chance3'}:
    boot(); select(1)
    s.touch(4); s.run_ms(400)
    row = [c for c, ch in enumerate(GRID[0]) if ch == 'x']
    d.hold(0, row); s.run_ms(300)                  # every trig of track 1 held: the pairs go to each
    def detents(n):                                # one detent at a time (pairs 2 / 3 take a detent per turn)
        for _ in range(n): s.knob(4, 1, after_ms=150)
    for i, (c, a) in enumerate(CHANCE):
        if i: pair(BOT)
        detents(c); s.tap(BOT, after_ms=300); detents(a); s.tap(TOP, after_ms=300)
        t = d.texts(); j = max(k for k, x in enumerate(t) if x.startswith('CHANCE '))
        print(' '.join(t[j:j + 4]), flush=True)          # e.g. CHANCE 2 Play 1 | Skip 3 ACTION 2 Rnd Octave Up
    d.release(0, row); s.run_ms(400)
    pair(TOP); pair(TOP)
    d.hold(0, [0])                                 # step 1 held through all three (an unedited release deletes the trig)
    for i in range(3):
        scene(f'chance{i + 1}', setup=lambda i=i: i and pair(BOT))
    d.release(0, [0])

FAST = int(os.environ.get('FAST', 0))              # a dry run: a frame shot every FAST only (to check a take)

class Cues(dict):                                  # a take's inputs by frame, with the model part each one moves
    def at(self, f, fn, part=None, det=0): self.setdefault(f, []).append((fn, part, det))
    def key(self, f, b, part, n=4):                # a tap: down for n frames
        self.at(f, lambda: vp.inputs.button(b, 0), part); self.at(f + n, lambda: vp.inputs.button(b, 1))
    def shift(self, f, b, part):                   # Shift + a key (Shift goes down first and up last, as a hand does it)
        self.at(f, lambda: vp.inputs.button(SHIFT, 0), SHIFT_PART); self.at(f + 3, lambda: vp.inputs.button(SHIFT, 2))
        self.key(f + 6, b, part); self.at(f + 14, lambda: vp.inputs.button(SHIFT, 1))
    def enc(self, f, d): self.at(f, lambda: vp.inputs.encoder(d), 'encoder', d)
    def click(self, f): self.key(f, CLICK, 'encoder', 2)
    def knob(self, f, k, d): self.at(f, lambda: vp.inputs.knob(k, d), f'knob_{k}', d)
    def touch(self, f, k):                         # a knob touched: its page
        self.at(f, lambda: vp.inputs.touch(k, 0), f'knob_{k}'); self.at(f + 3, lambda: vp.inputs.touch(k, 1))
    def pad(self, f, r, c, n=5):                   # a pad tapped; held: n frames, pressed again on the model while held
        self.at(f, lambda: vp.inputs.pad(r, c, 0), f'pad_r{r}_c{c}'); self.at(f + n, lambda: vp.inputs.pad(r, c, 1))
        for g in range(f + 8, f + n - 2, 8): self.at(g, lambda: None, f'pad_r{r}_c{c}')
    def home(self, f):                             # Back, only off home (on home Back is Live Rec): a press, its cue only if pressed
        st = []
        def dn():
            if d.tiles() == HOME: return False
            vp.inputs.button(BACK, 0); st.append(1)
        self.at(f, dn, 'key_soft_0'); self.at(f + 4, lambda: st and vp.inputs.button(BACK, 1))
    def note(self, f, what): self.at(f, lambda: print(f'  {f:3d} {what}:', d.tiles(), d.texts()[-14:], flush=True))
HOME = ['LFO', 'SAMPLE']                          # home's key tiles
SHIFT_PART = 'key_menu_5'                          # the six keys right of the knobs: Fill Patterns / Save Copy / View Shift

def menu_lfo():                                    # Menu > LFO (Menu remembers its row: count from the top)
    s.tap(CLICK, after_ms=500); s.turn(-64, after_ms=300); s.turn(2, after_ms=200); s.tap(CLICK, after_ms=600)

def film(key, n, cues, wake):                      # n frames at 30 fps between the display's redraws; cues {frame: [(input, part, detents)]}
    os.makedirs(os.path.join(OUT, key), exist_ok=True)
    swaps = []; hook = lambda *a: swaps.append(vp.ms)
    vp.eve.on_swap.append(hook); wake(); vp.eve.on_swap.remove(hook)   # (an idle screen never redraws: never wait for one,
    if swaps:                                      # the screensaver would come first) the redraws' 30 Hz grid, from the wake's
        ph = max(range(34), key=lambda p: sum(1 for t in swaps if round(t % (100 / 3)) == p))
        s.run_ms(1 + round((ph + 16 - vp.ms) % (100 / 3)))   # half way to the next redraw
    seen, imgs, pads, ev = {}, [], [], []
    for i in range(n):
        for fn, part, det in cues.get(i, ()):
            if fn() is not False and part: ev.append([i, part, det])
        if FAST and i % FAST: imgs.append(imgs[-1] if imgs else '000'); pads.append(pads[-1] if pads else leds(vp))
        else: imgs.append(shot(key, i, seen)); pads.append(leds(vp))
        s.run_ms(round((i + 1) * 100 / 3) - round(i * 100 / 3))
    return imgs, pads, ev

if not ONLY or 'slicer_demo' in ONLY:
    boot(samples=(0,), rows=())
    s.pad(0, 0, hold_ms=40, after_ms=300)          # one trig on track 1: the track gets the break
    engine_slice(); s.turn(-6, after_ms=600)       # the Slicer, 16 -> 2 slices
    print('before the take:', d.tiles(), flush=True)
    btn = lambda b, v: lambda: vp.inputs.button(b, v)
    cue = {}
    add = lambda f, fn, part=None, det=0: cue.setdefault(f, []).append((fn, part, det))
    for j in range(6):                             # knob 7: 3, 4, 6, 8, 12, 16 slices
        add(24 + 10 * j, lambda: vp.inputs.knob(7, 1), 'knob_7', 1)
    add(100, lambda: print('slices:', next(t[i + 1] for t in [d.texts()] for i in range(len(t) - 1, -1, -1) if t[i] == 'SLICES'), flush=True))
    add(110, btn(SHIFT, 0)); add(113, btn(BOT, 0), 'key_left_1'); add(116, btn(BOT, 1)); add(120, btn(SHIFT, 1))   # PLACE
    add(140, lambda: vp.inputs.encoder(1), 'encoder', 1)        # Like the sample
    add(160, lambda: vp.inputs.encoder(1), 'encoder', 1)        # One per step
    add(190, btn(CLICK, 0), 'encoder'); add(192, btn(CLICK, 1))  # written to the steps
    add(215, btn(PLAY, 0), 'key_soft_1'); add(217, btn(PLAY, 1))
    add(337, btn(PLAY, 0), 'key_soft_1'); add(339, btn(PLAY, 1))  # two loops, stop
    imgs, pads, ev = film('slicer_demo', 360, cue, wake=lambda: s.touch(7, after_ms=500))   # (the Slicer stays up)
    save('slicer_demo', {'demo': imgs, 'demo_leds': pads, 'ev': ev, 'fps': 30})
    print('slicer_demo', len(set(imgs)), 'tiles', d.tiles(), flush=True)
if not ONLY or 'mod_demo' in ONLY:                # LFO 1's shape, then the pad Matrix: LFO 1 -> Filter + Pan, LFO 2 ->
    boot(); select(1)                              # Reverb + LFO 1's rate; back on LFO 1, its rate now wobbles
    s.tap(PLAY, hold_ms=40, after_ms=1500); menu_lfo(); s.run_ms(1500)
    print('before the take:', d.tiles(), d.texts()[-10:], flush=True)
    c = Cues()
    c.enc(30, 1); c.click(44); c.enc(62, 1); c.enc(86, 1); c.click(108)      # SHAPE: Sine -> Tri -> Ramp Up
    c.note(120, 'shape')
    c.key(132, BOT, 'key_left_1'); c.note(150, 'matrix')                     # Map tapped: the Matrix on the pads
    c.pad(165, 0, 0, 58); c.pad(180, 4, 7); c.pad(200, 2, 5)                 # hold LFO 1, tap Filter, Pan
    c.pad(250, 2, 0, 58); c.pad(265, 0, 11); c.pad(285, 4, 13)               # hold LFO 2, tap Reverb, LFO 1's rate
    c.note(320, 'patched')
    c.key(336, BACK, 'key_soft_0'); c.shift(360, TOP, 'key_left_0')          # the LFO view, back to LFO 1
    c.note(400, 'lfo 1')
    imgs, pads, ev = film('mod_demo', 440, c, wake=lambda: s.run_ms(400))
    if not FAST: save('mod_demo', {'demo': imgs, 'demo_leds': pads, 'ev': ev, 'fps': 30})
    print('mod_demo', len(set(imgs)), flush=True)

if not ONLY or 'sound_demo' in ONLY:              # the Filter page, a slow LFO swaying the cutoff: TYPE LP -> HP -> BP ->
    boot(); select(1)                              # Bipolar -> LP, then SLOPE 12 -> 24 -> 12 dB, each on its key
    menu_lfo()
    vp.inputs.button(BOT, 0); s.run_ms(80); vp.inputs.button(BOT, 2); s.run_ms(80)      # Map held: knob 11 = Filter, 50 %
    s.touch(11, hold_ms=120, after_ms=150); s.knob(11, -30, after_ms=200)               # ... turned down to a gentle amount
    vp.inputs.button(BOT, 1); s.run_ms(300)
    s.tap(CLICK, after_ms=200); s.turn(-18, after_ms=200); s.tap(CLICK, after_ms=300)  # RATE 40 -> 22 (0.34 Hz)
    print('lfo:', d.texts()[-16:], flush=True)
    s.tap(BACK, after_ms=500); s.tap(BACK, after_ms=500)
    s.touch(11, after_ms=400); shift_key(TOP); s.turn(-4, after_ms=300); s.tap(TOP, after_ms=300)  # TYPE: LP (clamped)
    s.knob(11, -20, after_ms=300); s.tap(BOT, after_ms=200); s.turn(12, after_ms=300); s.tap(TOP, after_ms=300)
    print('filter:', d.tiles(), d.texts()[-14:], flush=True)
    s.tap(PLAY, hold_ms=40, after_ms=1500)
    c = Cues()
    c.shift(24, TOP, 'key_left_0'); c.note(50, 'type')                       # TYPE taken
    c.enc(66, 1); c.enc(126, 1); c.enc(186, 1)                               # HP, BP, Bipolar
    c.enc(246, -1); c.enc(252, -1); c.enc(258, -1); c.note(275, 'back to LP')
    c.shift(290, BOT, 'key_left_1'); c.enc(320, 1); c.note(340, '24 dB'); c.enc(380, -1)   # SLOPE 24, then 12
    c.key(404, BOT, 'key_left_1'); c.key(424, TOP, 'key_left_0'); c.note(440, 'main')   # tapped again: CUTOFF / Q, CUTOFF
    imgs, pads, ev = film('sound_demo', 450, c, wake=lambda: s.touch(11, after_ms=400))
    if not FAST: save('sound_demo', {'demo': imgs, 'demo_leds': pads, 'ev': ev, 'fps': 30})
    print('sound_demo', len(set(imgs)), flush=True)
if not ONLY or 'long_demo' in ONLY:               # a 12 s sample (streamed from the card) played once through on Start/End:
    boot(samples=(3,), rows=())                    # one trig, track length 32 at 40 BPM = the sample's 12 s (64 steps:
                                                   # this image's Start/End runs out of display list)
    s.pad(0, 0, hold_ms=40, after_ms=300)
    s.touch(5, after_ms=400); s.turn(-80, after_ms=400); print('tempo:', d.texts()[-8:], flush=True)   # (no track selected: Tempo)
    select(1)                                      # (Track Length works on the selected tracks)
    s.touch(10, after_ms=400); s.turn(16, after_ms=400); print('length:', d.texts()[-8:], flush=True)
    s.touch(7, after_ms=600); print('before the take:', d.tiles(), d.texts()[-8:], flush=True)
    c = Cues()
    c.key(12, PLAY, 'key_soft_1'); c.note(200, 'half way'); c.key(378, PLAY, 'key_soft_1')
    imgs, pads, ev = film('long_demo', 395, c, wake=lambda: s.touch(7, after_ms=400))
    if not FAST: save('long_demo', {'demo': imgs, 'demo_leds': pads, 'ev': ev, 'fps': 30})
    print('long_demo', len(set(imgs)), flush=True)

if not ONLY or 'colour_demo' in ONLY:             # Settings > Track Colors while the pattern plays: track 1's colour on the
    boot(); select(1); s.tap(PLAY, hold_ms=40, after_ms=800)     # encoder, track 4's and 6's (select pads), Stock on, off
    s.tap(CLICK, after_ms=500); s.turn(-64, after_ms=300); s.turn(7, after_ms=200); s.tap(CLICK, after_ms=600)
    s.turn(64, after_ms=300); print('settings:', d.texts()[-6:], flush=True); s.tap(CLICK, after_ms=800)
    print('before the take:', d.tiles(), d.texts()[-10:], flush=True)
    c = Cues()
    c.enc(30, 1); c.enc(50, 1); c.enc(70, 1); c.note(90, 'track 1')
    c.pad(110, 3, 19); c.enc(132, 2); c.enc(152, 2); c.note(170, 'track 4')
    c.pad(190, 5, 19); c.enc(212, -1); c.enc(230, -1); c.note(250, 'track 6')
    c.key(275, BOT, 'key_left_1'); c.note(300, 'stock'); c.key(335, BOT, 'key_left_1'); c.note(360, 'colours')
    imgs, pads, ev = film('colour_demo', 380, c, wake=lambda: s.run_ms(400))
    if not FAST: save('colour_demo', {'demo': imgs, 'demo_leds': pads, 'ev': ev, 'fps': 30})
    print('colour_demo', len(set(imgs)), flush=True)
if not ONLY or 'song' in ONLY:                     # And more: the whole pattern playing while a hand tours the device, a page
    boot(); select(1)                              # every few seconds, as the self test does (a slow LFO on track 1's Filter)
    menu_lfo()
    vp.inputs.button(BOT, 0); s.run_ms(80); vp.inputs.button(BOT, 2); s.run_ms(80)
    s.touch(11, hold_ms=120, after_ms=150); s.knob(11, -30, after_ms=200); vp.inputs.button(BOT, 1); s.run_ms(300)
    s.tap(CLICK, after_ms=200); s.turn(-18, after_ms=200); s.tap(CLICK, after_ms=300)
    s.tap(BACK, after_ms=500); s.tap(BACK, after_ms=500)
    s.touch(11, after_ms=400); shift_key(TOP); s.turn(-4, after_ms=300); s.tap(TOP, after_ms=300); s.knob(11, -20, after_ms=300)
    s.tap(BACK, after_ms=500); print('before the take:', d.tiles(), flush=True)
    c = Cues()
    c.key(6, PLAY, 'key_soft_1')                                            # home, the pattern starts
    c.touch(130, 11)                                                        # Filter: the slow LFO sways it
    c.touch(240, 3)                                                         # Reverb, turned up
    for f in range(262, 330, 10): c.knob(f, 3, 5)
    c.touch(360, 0)                                                         # Master: the VU
    c.touch(460, 7)                                                         # Start / End: the playhead
    c.touch(570, 11)                                                        # Filter once more
    c.key(680, BACK, 'key_soft_0'); c.note(760, 'home')                     # home again
    imgs, pads, ev = film('song', 780, c, wake=lambda: s.run_ms(400))
    if not FAST: save('song', {'demo': imgs, 'demo_leds': pads, 'ev': ev, 'fps': 30})
    print('song', len(set(imgs)), flush=True)
if not ONLY or 'hero_song' in ONLY:                # the header: home playing, a tour (Filter with its LFO, the LFO and the pad
    boot(); select(1)                              # Matrix, Reverb, Master, Start / End, the isometric keyboard), home again. 900
    menu_lfo()                                     # frames = 15 pattern loops, and home ends as it began (cords only to what
    vp.inputs.button(BOT, 0); s.run_ms(80); vp.inputs.button(BOT, 2); s.run_ms(80)     # home doesn't show, Reverb back to
    s.touch(11, hold_ms=120, after_ms=150); s.knob(11, -30, after_ms=200); vp.inputs.button(BOT, 1); s.run_ms(300)   # 0): a
    s.tap(CLICK, after_ms=200); s.turn(-18, after_ms=200); s.tap(CLICK, after_ms=300)                       # seamless loop
    s.tap(BACK, after_ms=500); s.tap(BACK, after_ms=500)
    s.touch(11, after_ms=400); shift_key(TOP); s.turn(-4, after_ms=300); s.tap(TOP, after_ms=300); s.knob(11, -20, after_ms=300)
    s.tap(BACK, after_ms=500); s.tap(PLAY, hold_ms=40, after_ms=2500); print('before the take:', d.tiles(), flush=True)
    c = Cues()
    c.touch(75, 11); c.note(170, 'filter')                                  # Filter: the slow LFO sways it
    c.home(180); c.click(196); c.note(206, 'menu'); c.click(214); c.note(240, 'lfo')   # Menu (on its LFO row), LFO 1
    c.key(250, BOT, 'key_left_1'); c.note(262, 'matrix')                    # Map: the Matrix on the pads
    c.pad(270, 0, 0, 40); c.pad(285, 4, 5)                                  # hold LFO 1 (its Filter cord), tap Reso
    c.pad(330, 2, 0, 40); c.pad(345, 4, 13); c.note(385, 'patched')         # hold LFO 2, tap LFO 1's Rate
    for f in range(395, 460, 13): c.home(f)                                 # LFO, Menu, home
    c.note(455, 'home')
    c.touch(460, 3)                                                         # Reverb, swept up and back down
    for f in range(478, 530, 10): c.knob(f, 3, 5)
    for f in range(550, 620, 10): c.knob(f, 3, -5)
    c.note(620, 'reverb'); c.touch(630, 0); c.note(690, 'master')           # Master: the VU
    c.touch(705, 7); c.note(760, 'start/end')                               # Start / End: the playhead
    c.home(770); c.note(778, 'home')
    c.key(782, VIEW, 'key_menu_4'); c.key(794, VIEW, 'key_menu_4'); c.note(806, 'iso')   # View twice: the isometric keyboard
    for j, (r, col) in enumerate([(7, 0), (6, 1), (5, 3), (4, 3), (5, 6), (6, 4), (7, 3), (7, 0)]): c.pad(810 + 8 * j, r, col, 6)
    c.key(885, VIEW, 'key_menu_4'); c.note(900, 'home again')               # View: the plain grid
    imgs, pads, ev = film('hero_song', 915, c, wake=lambda: s.run_ms(400))
    if not FAST: save('hero_song', {'demo': imgs, 'demo_leds': pads, 'ev': ev, 'fps': 30})
    print('hero_song', len(set(imgs)), flush=True)
print('done', flush=True)
