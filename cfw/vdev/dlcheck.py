"""Frame checks on what the renderer drew (VPLAY_DLCHECK=<dir>: eve_render records every draw of a frame, each
screenshot's frame is checked here). Flags, per frame:
  cut      a glyph partly outside the screen or its scissor (text cut off)
  overlap  two glyphs that are not neighbours in the list share ink (text over text)
  line     a line's ink over a glyph's ink (a marker, a cut, a frame through text)
  edge     a rect that covers part of a glyph's ink, not all of it (a box edge through text)
  hidden   a glyph covered entirely by an opaque rect drawn after it (text drawn, then painted over)
  centre   one line of text in a box (an opaque rect 10..32 px high drawn before it) whose space above the tallest ink
           and below the baseline differ by 4 px or more (lowercase-only lines skipped) (text not centred in its chip / row)
Writes <dir>/dlcheck.jsonl (one line per checked frame with issues: the suite's VPLAY_DIR, frame number, issues) and
<dir>/<n>.png (the frame at 2x, issues boxed red). A tool for the eye: some hits are meant (review them).
"""
import json
import os

import numpy as np

MIN_PX = 3      # shared ink pixels for a hit
GLYPH_MAX = 40  # a bitmap larger than this either way is a picture, not a glyph


def _ov(a, b):
    """shared ink pixels of two records (kind, x, y, mask, ...)"""
    ax, ay, am = a[1], a[2], a[3]
    bx, by, bm = b[1], b[2], b[3]
    x0, y0 = max(ax, bx), max(ay, by)
    x1, y1 = min(ax + am.shape[1], bx + bm.shape[1]), min(ay + am.shape[0], by + bm.shape[0])
    if x1 <= x0 or y1 <= y0:
        return 0
    return int((am[y0 - ay:y1 - ay, x0 - ax:x1 - ax] & bm[y0 - by:y1 - by, x0 - bx:x1 - bx]).sum())


def _bbox(r):
    return (r[1], r[2], r[1] + r[3].shape[1], r[2] + r[3].shape[0])


def analyze(rec):
    gl = [(i, r) for i, r in enumerate(rec) if r[0] == 'g' and r[3].any()]
    issues = []
    for i, g in gl:
        if g[5]:
            issues.append(('cut', _bbox(g)))
    for k, (i, g) in enumerate(gl):
        for j, h in gl[k + 1:]:
            if j - i > 1 and _ov(g, h) >= MIN_PX:
                issues.append(('overlap', _bbox(g), _bbox(h)))
    for i, r in enumerate(rec):
        if r[0] not in ('l', 'r') or not r[4]:
            continue
        for j, g in gl:
            n = _ov(r, g)
            if n < MIN_PX:
                continue
            if r[0] == 'l':
                issues.append(('line', _bbox(g), _bbox(r)))
            elif n < int(g[3].sum()):
                issues.append(('edge', _bbox(g), _bbox(r)))
            elif i > j:
                issues.append(('hidden', _bbox(g), _bbox(r)))
    for i, r in enumerate(rec):
        if r[0] != 'r' or not r[4]:
            continue
        x0, y0, x1, y1 = _bbox(r)
        if not 10 <= y1 - y0 <= 32 or x1 - x0 < 12:
            continue
        ink = []  # (top, bottom) of each glyph drawn after the box, whole inside it
        for j, g in gl:
            if j > i:
                gx0, gy0, gx1, gy1 = _bbox(g)
                rows = np.nonzero(g[3].any(axis=1))[0]
                t, b = gy0 + int(rows[0]), gy0 + int(rows[-1]) + 1
                if gx0 >= x0 and gx1 <= x1 and t >= y0 and b <= y1:
                    ink.append((t, b, g))
        if len(ink) < 2 or max(t for t, b, g in ink) >= min(b for t, b, g in ink):
            continue  # not one line of text
        bs = [b for t, b, g in ink]
        base = max(set(bs), key=bs.count)  # the baseline: the most common ink bottom (descenders below it)
        hs = sorted(b - t for t, b, g in ink if b == base)
        if hs[-1] * 4 < hs[len(hs) // 2] * 5:
            continue  # no capital or ascender ("caps"): its top is not the line's
        top = min(t for t, b, g in ink)
        if abs((top - y0) - (y1 - base)) >= 4:  # (4: a rect's bounds hold its antialiased edge)
            issues.append(('centre', _bbox(ink[0][2]), (x0, y0, x1, y1)))
    return issues


def report(rec, img, frame, words=0):
    """words: the display list's length (eve_render: each new biggest past 1700 of the chip's 2048)"""
    d = os.environ.get('VPLAY_DLCHECK')
    if not d:
        return
    issues = analyze(rec) if rec else []
    if not issues and not words:
        return
    os.makedirs(d, exist_ok=True)
    seen, out = set(), []
    for it in issues:
        key = (it[0],) + tuple(it[1])
        if key not in seen:
            seen.add(key)
            out.append(it)
    from PIL import Image, ImageDraw
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGB').resize((640, 480), Image.NEAREST)
    dr = ImageDraw.Draw(im)
    for it in out:
        x0, y0, x1, y1 = it[1]
        dr.rectangle((2 * x0 - 2, 2 * y0 - 2, 2 * x1 + 1, 2 * y1 + 1), outline=(255, 0, 0))
    n = len([f for f in os.listdir(d) if f.startswith(f'{os.getpid()}_')])
    name = f'{os.getpid()}_{n:03d}.png'
    im.save(os.path.join(d, name))
    with open(os.path.join(d, 'dlcheck.jsonl'), 'a') as f:
        f.write(json.dumps({'png': name, 'dir': os.environ.get('VPLAY_DIR', ''), 'frame': frame, 'words': words,
                            'issues': [[it[0]] + [list(map(int, b)) for b in it[1:]] for it in out]}) + '\n')
