"""Decimator check on the virtual Play+ (svf.c, batch 36): one sample track playing, the Bit Depth value set through the
stock setter's entry (now cfw_crush_bits) every block, mod_save crush set (its third field, the old erode, is a spare since 2026-12-05); the rendered master -> mean hold
length (runs of equal samples), RMS, HF ratio. Expect: off ~1, bits 12 (rate 1/4) ~4, bits 4 (1/64) ~64.
usage: vdev_decimate.py image.ppf [case,...]   case = BITS[:CRUSH[:ERODE]]   (default: 16,14,12,8,4,16:8,12:0:100)"""
import os, sys, struct, math
TOP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # this checkout
sys.path[:0] = [TOP + '/cfw/tests', TOP + '/cfw/vdev', TOP + '/cfw/tools']
OUT = os.environ.get('DEC_OUT', '/tmp/vplay-dec')
os.makedirs(OUT, exist_ok=True)
os.environ.setdefault('VPLAY_DIR', OUT + '/vplay')
import vdev_audio as va
from vdev_slice import Device
from vdev_sliceview import BOOT_MS, WAVES, make_wavs, link_symbol

READER = 0xd8  # the sample reader in the instrument; the setter and the engine come from the build / the profile
CRUSH = 52 + 4 * 8 * 14 + 40 + 16 + 16           # offsetof(struct mod_save, crush); erode = + 8
ppf = sys.argv[1]
cases = (sys.argv[2] if len(sys.argv) > 2 else '16,14,12,8,4,16:8').split(',')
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
res = {}
for case in cases:
    p = [int(v) for v in case.split(':')] + [0, 0]
    bits, crush, erode = p[0], p[1], p[2]
    d = Device(ppf, snap)
    s, vp = d.s, d.vp
    mu = vp.mu
    SETTER, POOL = link_symbol(ppf, 'cfw_crush_bits') | 1, vp.profile['app'] + 0x2540 + 4  # (in place of stock's setter)
    flows.load_samples(s, [0])
    s.pad(0, 0, hold_ms=40, after_ms=100)
    msd = vp.call_fn(link_symbol(ppf, 'cfw_mod_save_data'))
    assert msd, 'no mod_save'
    hle.enable_audio(vp)
    call = vp.call_fn

    def before(vp):
        inst = struct.unpack('<I', mu.mem_read(POOL, 4))[0]
        call(SETTER, inst + READER, bits)
        mu.mem_write(msd + CRUSH, bytes([crush])), mu.mem_write(msd + CRUSH + 8, bytes([erode]))
    blocks = va.capture(vp, before)
    s.tap(va.BTN_PLAY, hold_ms=40, after_ms=1500)
    x = [v for b in blocks for v in struct.unpack('<256h', b)][0::2]
    loud = [i for i in range(1, len(x)) if abs(x[i]) > 200]
    runs, n = [], 1
    for i in range(1, len(x)):
        if x[i] == x[i - 1]:
            n += 1
        else:
            if abs(x[i - 1]) > 200:
                runs.append(n)
            n = 1
    e = sum(v * v for v in x) or 1
    dd = sum((x[i] - x[i - 1]) ** 2 for i in range(1, len(x)))
    hold = sum(runs) / len(runs) if runs else 0
    low = len({v & 0xff for v in x if abs(v) > 200})
    res[case] = hold
    va.write_wav(f'{OUT}/dec_{case.replace(":", "_")}.wav', blocks)
    print(f'{case:10s} hold {hold:6.2f} rms {math.sqrt(e / len(x)):8.1f} hf {dd / e:.4f} low-byte values {low} loud {len(loud)}',
          flush=True)
