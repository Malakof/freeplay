"""capture_screens.py output -> site/screens/rec/<scene>/<frame>.webp + leds.png (160 x N, one row per frame) + rec.json;
then run pack_rec.py. usage: build_rec.py <capture dir> <rec dir> <encoder: encode_h264 (encode_h264.swift) or an ffmpeg with libx264>
Screensavers: a 20 fps H.264 loop whose last second dissolves into its first, so it loops without a jump. The
slicer_demo take: 30 fps, its last half second dissolving into its first; it keeps its cues and k (the first clean frame:
where the site starts it)."""
import os, json, sys, shutil, subprocess, tempfile
FF = sys.argv[3]
from PIL import Image
K = 20                                              # frames dissolved at the loop's seam
src, dst = sys.argv[1], sys.argv[2]
shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
man = json.load(open(os.path.join(src, 'man.json')))
rec, total = {}, 0
for k, e in man.items():
    os.makedirs(os.path.join(dst, k))
    def put(sub, n, tag):
        Image.open(os.path.join(src, k, sub, n + '.png')).convert('RGB').save(os.path.join(dst, k, tag + n + '.webp'), lossless=True, method=6)
        return tag + n
    out = {}
    if 'stop' in e:
        out['stop'] = put('s', e['stop'], 's')
        out['play'] = [put('p', n, 'p') for n in e['play']]
    else:                                           # a screensaver (20 fps) or a take (its own rate) as H.264 (plays everywhere)
        take = 'demo' in e
        fps, K = (e['fps'], e['fps'] // 2) if take else (20, 20)
        fr = [Image.open(os.path.join(src, k, n + '.png')).convert('RGB') for n in e['demo' if take else 'loop']]
        N = len(fr) - K                             # frame j < K: the tail's frame N + j fading into frame j
        with tempfile.TemporaryDirectory() as tmp:
            for j in range(N):
                im = Image.blend(fr[N + j], fr[j], (j + 0.5) / K) if j < K else fr[j]
                im.save(os.path.join(tmp, f'f{j:03d}.png'))
            mp4 = os.path.join(dst, k, 'loop.mp4')
            if os.path.basename(FF).startswith('encode_h264'): subprocess.run([FF, tmp, str(fps), mp4, '550000' if take else '450000'], check=True, stdout=subprocess.DEVNULL)
            else: subprocess.run([FF, '-loglevel', 'error', '-y', '-framerate', str(fps), '-i', os.path.join(tmp, 'f%03d.png'), '-c:v', 'libx264',
                                  '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'veryslow', '-tune', 'animation', '-movflags', '+faststart', mp4], check=True)
        out['video'] = 'loop.mp4'; out['n'] = N
        if take: out.update(fps=fps, k=K, ev=[c for c in e['ev'] if c[0] < N])
        e['leds'] = e['demo_leds' if take else 'loop_leds'][:N]
    rows = ([e['stop_leds']] + e['play_leds']) if 'stop' in e else e['leds']
    im = Image.new('RGB', (160, len(rows)))
    im.putdata([tuple(px) for row in rows for px in row])
    im.save(os.path.join(dst, k, 'leds.png'), optimize=True)
    rec[k] = out
    total += sum(os.path.getsize(os.path.join(dst, k, f)) for f in os.listdir(os.path.join(dst, k)))
json.dump(rec, open(os.path.join(dst, 'rec.json'), 'w'), separators=(',', ':'))
print(len(rec), 'scenes,', total // 1024, 'KB')
