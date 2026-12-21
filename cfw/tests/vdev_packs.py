"""Load Sample Pack preview (canvas 38, batch 48) on the virtual Play+: a card with two packs; under the pack list the
highlighted pack's folders, samples and size, and the memory it would add (a Mac zip's "__MACOSX" and "._x.wav" not
counted).
usage: vdev_packs.py image.ppf [shot dir]   (exit status 0 = all pass)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'vdev')]
from vdev_slice import Device
from vdev_sliceview import BOOT_MS, WAVES, make_wavs
import flows
ppf, out = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
work = os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-packs'); os.makedirs(work, exist_ok=True)
wavdir = work + '/wavs'
if not os.path.exists(wavdir): make_wavs(wavdir)
snap = os.path.join(work, 'boot.snap')
if not os.path.exists(snap):
    import stage
    w = {n: open(os.path.join(wavdir, n), 'rb').read() for n in WAVES}
    files = {f'/Samples/{n}': w[n] for n in WAVES}
    files.update({f'/Sample Packs/Dusty Breaks/{f}/{n}': w[n] for f in ('Kicks', 'Snares') for n in WAVES})
    files.update({f'/Sample Packs/Tiny/{n}': w[n] for n in WAVES[:1]})
    files.update({f'/Sample Packs/Dusty Breaks/{f}._{WAVES[0]}': b'\0' * 82 for f in ('Kicks/', '__MACOSX/Kicks/')})  # Mac zip extras
    stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True, sd_files=files)
d = Device(ppf, snap); s, vp = d.s, d.vp
res = []
def check(name, ok, detail=''):
    res.append(bool(ok)); print(f"{'PASS' if ok else 'FAIL'} {name}" + (f': {detail}' if detail and not ok else ''), flush=True)
flows.open_menu(s); s.run_ms(300); s.turn(-64, after_ms=200); s.turn(1, after_ms=200); s.tap(6, after_ms=500)
s.turn(1, after_ms=300); s.tap(6, after_ms=1500)                       # Samples > Load Sample Pack
vp.eve.cmd_log.clear(); s.turn(0, after_ms=600)
t = [x for x in d.texts() if 'folder' in x or 'MEMORY' in x]
check('Dusty Breaks: 2 folders, 6 samples, its MB; the memory line', t[:1] and t[0].startswith('2 folders, 6 samples, ') and t[0].endswith(' MB') and any(x.startswith('MEMORY ') for x in t), t)
if out:
    s.shot(out + '/packs.png')
vp.eve.cmd_log.clear(); s.turn(1, after_ms=600)
t = [x for x in d.texts() if 'folder' in x]
check('Tiny: 0 folders, 1 sample', t[:1] and t[0].startswith('0 folders, 1 sample, '), t)
print(f'{sum(res)}/{len(res)} passed')
sys.exit(0 if all(res) else 1)
