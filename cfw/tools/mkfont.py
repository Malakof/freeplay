#!/usr/bin/env python3
"""Convert Inter (cfw/fonts/InterVariable.ttf) into EVE L4 fonts for FreePlay: one file (cfw/fonts/fonts.bin), built into each image (build.py: its compressed copy, inter.c).

usage: mkfont.py [--ttf cfw/fonts/InterVariable.ttf] [--out cfw/fonts/fonts.bin] [--preview PNG]

The file is a RAM_G image the CFW copies to the display chip at FONT_BASE once per boot (ui.c), then registers
each font with CMD_SETFONT2 (legacy metric block, first character 32):

  header (little endian)
    u32 magic 'FPF1', u32 base (RAM_G address of the image), u32 size (bytes of the image), u32 count
    count x { u32 handle, u32 metric (RAM_G address of its 148-byte metric block), u32 first char, u32 height }
  image (size bytes, a multiple of 4)
    per font: metric block {u8 width[128]; u32 format (2 = L4); u32 stride; u32 cell width; u32 cell height;
    u32 RAM_G address of the first glyph}, then the glyphs (char 32..127, stride x height bytes each, high nibble =
    left pixel)

Characters 32..126 are ASCII; 127 is drawn as a middle dot (the mockups' "·").

RAM_G use (measured on the virtual Play+, RE_NOTES "Foundations"): stock fonts 0..0x38000, widget display-list
caches at 0x7A120 + slot * 0x2000 for 50 slots (to 0xDE120). FreePlay's fonts live at 0xE0000..0xFF000."""
import argparse
import os
import struct

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CFW = os.path.dirname(HERE)
FONT_BASE = 0xE0000
FONT_LIMIT = 0xFF000
FIRST, LAST = 32, 127
MAGIC = 0x31465046  # "FPF1"

# (name, handle, pixel size, weight): the sizes the mockups use (design/canvas, 320 x 240 px)
FONTS = [
    ('s', 2, 12, 700),    # the smallest readable size on the device (hardware test 2026-11-19): labels, chips, rows
    ('m', 3, 16, 800),    # row values, top bar title, key labels
    ('l', 4, 20, 800),    # page titles, emphasis
    ('xl', 5, 26, 800),   # big values ("perfect" on the device)
]


def char_of(c):
    return '·' if c == 127 else chr(c)


def load(ttf, px, weight):
    f = ImageFont.truetype(ttf, px)
    try:
        axes = f.get_variation_axes()
        vals = []
        for a in axes:
            n = a.get('name', b'')
            n = n.decode() if isinstance(n, bytes) else str(n)
            if 'eight' in n:
                vals.append(weight)
            elif 'ptical' in n:
                vals.append(max(a['minimum'], min(a['maximum'], px)))
            else:
                vals.append(a.get('default', a['minimum']))
        f.set_variation_by_axes(vals)
    except OSError:
        pass  # a static font: its own weight
    return f


def render(ttf, px, weight):
    """Glyph cells for one size: (widths[128], cell w, cell h, [L8 images])."""
    f = load(ttf, px, weight)
    asc, desc = f.getmetrics()
    h = asc + desc
    adv = {}
    boxes = {}
    for c in range(FIRST, LAST + 1):
        adv[c] = max(1, round(f.getlength(char_of(c))))
        boxes[c] = f.getbbox(char_of(c))
    # the cell must hold the ink (some glyphs reach left of the pen or past their advance)
    left = max(0, -min(b[0] for b in boxes.values()))
    w = max(max(adv.values()), max(b[2] for b in boxes.values())) + left
    w += w & 1  # L4: two pixels per byte
    imgs = {}
    for c in range(FIRST, LAST + 1):
        im = Image.new('L', (w, h), 0)
        ImageDraw.Draw(im).text((left, 0), char_of(c), font=f, fill=255)
        imgs[c] = im
    widths = [0] * 128
    for c in range(FIRST, LAST + 1):
        widths[c] = adv[c]
    return widths, w, h, imgs, left


def l4(im):
    w, h = im.size
    px = im.load()
    out = bytearray()
    for y in range(h):
        for x in range(0, w, 2):
            a = (px[x, y] + 8) * 15 // 255
            b = (px[x + 1, y] + 8) * 15 // 255 if x + 1 < w else 0
            out.append((min(a, 15) << 4) | min(b, 15))
    return bytes(out)


def build(ttf):
    image = bytearray()
    entries = []
    previews = []
    for name, handle, px, weight in FONTS:
        widths, w, h, imgs, left = render(ttf, px, weight)
        stride = w // 2
        metric = FONT_BASE + len(image)
        glyphs = metric + 148
        blk = bytearray(bytes(widths))
        blk += struct.pack('<5I', 2, stride, w, h, glyphs)
        for c in range(FIRST, LAST + 1):
            blk += l4(imgs[c])
        while len(blk) % 4:
            blk.append(0)
        image += blk
        entries.append((handle, metric, FIRST, h))
        previews.append((name, px, weight, w, h, len(blk), imgs, widths, left))
    if FONT_BASE + len(image) > FONT_LIMIT:
        raise SystemExit(f'fonts take {len(image)} bytes: past {FONT_LIMIT:#x}')
    hdr = struct.pack('<4I', MAGIC, FONT_BASE, len(image), len(entries))
    for e in entries:
        hdr += struct.pack('<4I', *e)
    return hdr + bytes(image), previews


def preview(previews, path):
    sample = 'FILTER Q 30% Low-pass 900 Hz  0123456789 -12 dB  Sample Start 1/16 · Pattern 1'
    H = sum(p[4] + 6 for p in previews) + 8
    out = Image.new('RGB', (320, H), (0, 0, 0))
    y = 4
    for name, px, weight, w, h, size, imgs, widths, left in previews:
        x = 4
        for ch in sample:
            c = 127 if ch == '·' else ord(ch)
            if x + widths[c] > 316:
                break
            g = imgs[c]
            out.paste((255, 255, 255), (x - left, y), g)
            x += widths[c]
        y += h + 6
    out = out.resize((640, H * 2), Image.NEAREST)
    out.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ttf', default=os.path.join(CFW, 'fonts', 'InterVariable.ttf'))
    ap.add_argument('--out', default=os.path.join(CFW, 'fonts', 'fonts.bin'))
    ap.add_argument('--preview')
    a = ap.parse_args()
    blob, previews = build(a.ttf)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'wb') as f:
        f.write(blob)
    for name, px, weight, w, h, size, *_ in previews:
        print(f'{name:3} {px:2} px w{weight}: cell {w} x {h}, {size} bytes')
    print(f'wrote {a.out}: {len(blob)} bytes (RAM_G {FONT_BASE:#x}..{FONT_BASE + len(blob) - 16 - 16 * len(previews):#x})')
    if a.preview:
        preview(previews, a.preview)
        print('preview', a.preview)


if __name__ == '__main__':
    main()
