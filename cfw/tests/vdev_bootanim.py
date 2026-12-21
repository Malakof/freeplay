"""The boot is stock's (user, 2026-12-01: the FreePlay animation moved to Settings > Firmware): from 1 s after power-on,
in 200 ms steps: some frame shows stock's start-up screen, the Polyend logo (sent by firmware.c from its compressed copy)
and nothing else but the loading bar and stock's version line, and the home follows.
usage: vdev_bootanim.py image.ppf   (exit status 0 = all pass)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'vdev')]
import stage  # noqa: E402
from session import Session  # noqa: E402
from PIL import Image  # noqa: E402

ppf = sys.argv[1]
if os.environ.get('VPLAY_PROFILE') == 'play-1.6.0-k66':
    # the virtual K66 restored from this 1 s snapshot never brings stock's display start-up up (stock 1.6.0 alike, 33 s
    # black, 2026-12-01; FreePlay's old boot animation drew on its own): its boot is covered by vdev_fwpage (a whole boot)
    print('SKIP the virtual K66 runs no stock display start-up from a snapshot (vdev_fwpage boots it whole)')
    print('0/0 passed')
    sys.exit(0)
work = os.environ.setdefault('VPLAY_DIR', '/tmp/vplay-bootanim')
os.makedirs(work, exist_ok=True)
snap = os.path.join(work, 'boot1000.snap')
if not os.path.exists(snap):
    stage.stage(ppf, None, snap, insns=1000 * 100_000, seconds=3600, quiet=True)
s = Session(snap, ppf=ppf)
seen = home = 0
for k in range(35):
    s.run_ms(200)
    p = os.path.join(work, 'f.png')
    s.shot(p)
    im = Image.open(p).convert('L').resize((320, 240))
    logo = sum(1 for v in im.crop((115, 65, 205, 155)).getdata() if v > 150)  # the logo's light disc
    other = sum(1 for i, v in enumerate(im.getdata()) if v > 60 and not (110 <= i % 320 < 210 and 60 <= i // 320 < 160)
                and not 180 <= i // 320 < 192 and not 215 <= i // 320 < 235)  # (the bar's row, stock's version line)
    top = sum(1 for v in im.crop((0, 218, 320, 240)).getdata() if v > 200)  # the white soft keys: the home is up
    seen |= logo > 3000 and other < 100 and top < 200
    home |= seen and top > 1500
res = [seen, home]
print(f"{'PASS' if seen else 'FAIL'} stock's logo screen after power-on")
print(f"{'PASS' if home else 'FAIL'} then the home")
print(f'{sum(res)}/{len(res)} passed')
sys.exit(0 if all(res) else 1)
