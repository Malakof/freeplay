"""build_rec.py output -> one sprite sheet per scene, so a page is one request and one texture.
rec/<scene>/{s000,p000..p023}.webp (screens captured as exact 2x pixel doubles) -> rec/<scene>/sheet.webp: native
320 x 240 frames in a grid of up to 5 columns, each cell edge-extended by PAD px so mipmaps don't bleed between frames.
Frame 0 = stopped, 1.. = playing, the same order as the rows of leds.png; a frame met before is not stored again
(rec.json: n frames in c cells, map = each frame's cell when they differ). Stills (README-style screenshots) become
one-frame scenes that borrow home's pad LEDs. Screensaver videos are left as they are. Safe to run twice.
usage: pack_rec.py <site dir>"""
import json, os, sys
from PIL import Image

W, H, PAD, COLS = 320, 240, 8, 5                    # keep in step with site/js/play.js
STILLS = {'arp': 'screens/arp.png', 'usb_audio': 'screens/usb_audio.png', 'cc_names': 'screens/cc_names.png',
          'synth': 'screens/synth.png', 'colours': '../screens/colours.png'}
site = sys.argv[1]; rec = os.path.join(site, 'screens', 'rec')
R = json.load(open(os.path.join(rec, 'rec.json')))

def cell(im):
    im = im.convert('RGB').resize((W, H), Image.NEAREST)
    c = im.resize((W + 2 * PAD, H + 2 * PAD), Image.NEAREST); c.paste(im, (PAD, PAD))
    return c

def sheet(frames, out):
    cols = min(COLS, len(frames)); rows = -(-len(frames) // cols)
    sh = Image.new('RGB', (cols * (W + 2 * PAD), rows * (H + 2 * PAD)))
    for i, f in enumerate(frames): sh.paste(cell(f), (i % cols * (W + 2 * PAD), i // cols * (H + 2 * PAD)))
    sh.save(out, lossless=True, method=6)

for k, e in list(R.items()):
    if 'stop' not in e: continue
    d = os.path.join(rec, k); names = [e['stop']] + e['play']
    uniq = list(dict.fromkeys(names))
    sheet([Image.open(os.path.join(d, n + '.webp')) for n in uniq], os.path.join(d, 'sheet.webp'))
    for n in uniq: os.remove(os.path.join(d, n + '.webp'))
    R[k] = {'n': len(names), 'c': len(uniq)}
    if len(uniq) < len(names): R[k]['map'] = [uniq.index(n) for n in names]
for k, src in STILLS.items():
    os.makedirs(os.path.join(rec, k), exist_ok=True)
    sheet([Image.open(os.path.join(site, src))], os.path.join(rec, k, 'sheet.webp'))
    R[k] = {'n': 1, 'leds': 'home'}
json.dump(R, open(os.path.join(rec, 'rec.json'), 'w'), separators=(',', ':'))
print(len(R), 'scenes,', sum(os.path.getsize(os.path.join(rec, k, f)) for k in R for f in os.listdir(os.path.join(rec, k))) // 1024, 'KB')
