"""The drive's TYPE per track (svf.c svf_pre, 2026-12-12) on the virtual Play+ / Play: one sample track playing with
Overdrive up, mod_save sat set per case (0 the stock drive = Overdrive+, 1..4 stock's Hard Clip, Soft Clip, Saturate,
Overdrive); the rendered master -> RMS, peak, the share of samples near the peak. Expect: every type sounds, each one
renders other samples than the stock drive, each within 4 dB of the stock drive's RMS (levelled: TYPE changes the
character, not the volume), track 2's type leaves track 1 alone (per track).
usage: vdev_drivetype.py image.ppf   (exit status 0 = all pass)"""
import os, sys, struct, math
TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # this checkout
sys.path[:0] = [TOP + '/cfw/tests', TOP + '/cfw/vdev', TOP + '/cfw/tools']
OUT = os.environ.get('DRV_OUT', '/tmp/vplay-drv')
os.makedirs(OUT, exist_ok=True)
os.environ.setdefault('VPLAY_DIR', OUT + '/vplay')
import vdev_audio as va
from vdev_slice import Device
from vdev_sliceview import BOOT_MS, WAVES, make_wavs, link_symbol

SAT = 2368       # offsetof(struct mod_save, sat) (slice.h)
ppf = sys.argv[1]
work = os.environ['VPLAY_DIR'] + '/audio'
os.makedirs(work, exist_ok=True)
wavdir = work + '/wavs'
if not all(os.path.exists(os.path.join(wavdir, n)) for n in WAVES):
    make_wavs(wavdir)
snap = os.path.join(work, 'boot.snap')
if not os.path.exists(snap):
    import stage
    files = {f'/Samples/{n}': open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
    stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
import flows, hle

fails = []


def check(name, ok, detail=''):
    print(f'  {"PASS" if ok else "FAIL"}  {name}' + (f'   [{detail}]' if not ok and detail else ''), flush=True)
    if not ok:
        fails.append(name)


def render(sat):
    """sat: the bytes for tracks 1, 2 (track 1 plays, its node's drive forced each block: Overdrive 80 % as stock sets
    it, (u + 16) x 8, make-up 96 / 256); the master's left channel"""
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    mu = vp.mu
    nm = vp.profile['name']
    IN_INST, DRIVE = (0x148, 0x50) if nm == 'playplus-1.3.0' else (0x140, 0x40)     # target.h / play160.h SVF_*
    POOL = vp.profile['app'] + 0x2540 + 4                                          # APP_ENGINE + 4: the instruments
    flows.load_samples(s, [0])
    s.pad(0, 0, hold_ms=40, after_ms=100)
    msd = vp.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert msd, 'no mod_save'
    hle.enable_audio(vp)

    def before(vp):
        inst = struct.unpack('<I', mu.mem_read(POOL, 4))[0]
        mu.mem_write(inst + IN_INST + DRIVE, struct.pack('<ii', (80 + 16) * 8, 96))
        mu.mem_write(msd + SAT, bytes(sat))
    blocks = va.capture(vp, before)
    s.tap(va.BTN_PLAY, hold_ms=40, after_ms=1200)
    return [v for b in blocks for v in struct.unpack('<256h', b)][0::2]


names = ['stock (Overdrive+)', 'Hard Clip', 'Soft Clip', 'Saturate', 'Overdrive']
res = {}
for ty in range(5):
    x = render([ty, 0])
    e = sum(v * v for v in x) / max(len(x), 1)
    pk = max((abs(v) for v in x), default=0)
    near = sum(1 for v in x if pk and abs(v) > 0.9 * pk) / max(len(x), 1)
    res[ty] = (x, math.sqrt(e), pk)
    print(f'  {names[ty]:20s} rms {math.sqrt(e):8.1f} peak {pk:6d} near-peak {near:.3f}', flush=True)
x2 = render([0, 1])
# (the first render of a run can end a block early: compare the samples all of them have)
lens = [len(x2)] + [len(res[t][0]) for t in res]
n = min(lens)
assert max(lens) - n <= 256, lens
x2 = x2[:n]
res = {t: (res[t][0][:n],) + res[t][1:] for t in res}
r0 = res[0][1]
check('every type sounds', all(res[t][1] > 200 for t in res), str([round(res[t][1]) for t in res]))
check('each type renders other samples than the stock drive', all(res[t][0] != res[0][0] for t in range(1, 5)))
check('the types differ from each other', len({tuple(res[t][0]) for t in res}) == 5)
check('levelled: each within 4 dB of the stock drive', all(abs(20 * math.log10(res[t][1] / r0)) < 4 for t in range(1, 5)),
      str([round(20 * math.log10(res[t][1] / r0), 1) for t in range(1, 5)]))
check("per track: track 2's type leaves track 1 (stock drive) as it was", x2 == res[0][0])
print(f'{5 - len(fails)}/5 passed', flush=True)
sys.exit(1 if fails else 0)
