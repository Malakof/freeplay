"""Render the demo film: film.html drawn frame by frame (Playwright WebKit, 1920 x 1080), then H.264 + the take's audio.
usage: render.py <take dir (man.json, frames/, audio.wav if not silent)> <out dir> [frames to save, e.g. 0,75,300 (look-dev: no film)]
Needs: playwright (webkit), encode_h264 (../encode_h264.swift) and mux (mux.swift, here) built next to this file or on
PATH, afconvert (macOS)."""
import functools, http.server, os, subprocess, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
TAKE, OUT = map(os.path.abspath, sys.argv[1:3])
os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)

class H(http.server.SimpleHTTPRequestHandler):      # the site at /, the take at /film-data/
    def translate_path(self, path):
        if path.startswith('/film-data/'): return os.path.join(TAKE, path[len('/film-data/'):].split('?')[0])
        return super().translate_path(path)
    def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=SITE))
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{srv.server_port}/site/tools/film/film.html'

with sync_playwright() as p:
    b = p.webkit.launch(); pg = b.new_page(viewport={'width': 1920, 'height': 1080}, device_scale_factor=1)
    log = []; pg.on('console', lambda m: log.append(f'{m.type}: {m.text}')); pg.on('pageerror', lambda e: log.append(f'err: {e}'))
    pg.goto(url); pg.wait_for_function('window.__film && window.__film.ready', timeout=120000)
    n = pg.evaluate('__film.n'); pick = sorted(map(int, sys.argv[3].split(','))) if len(sys.argv) > 3 else range(n)
    t = time.time()
    for f in range(0, max(pick) + 1):              # every frame drawn from 0 (the springs need the history)
        pg.evaluate('f => __film.draw(f)', f)
        if f in pick: pg.screenshot(path=os.path.join(OUT, 'frames', f'f{f:04d}.png'))
        if f % 100 == 0: print('frame', f, f'{time.time() - t:.0f} s', flush=True)
    print('\n'.join(log[-12:])); b.close()
if len(sys.argv) > 3: sys.exit(0)

def tool(name):
    for d in (HERE, os.path.join(HERE, '..')):
        if os.path.exists(os.path.join(d, name)): return os.path.join(d, name)
    return name
v, m4a, final = os.path.join(OUT, 'video.mp4'), os.path.join(OUT, 'audio.m4a'), os.path.join(OUT, 'freeplay_demo.mp4')
subprocess.run([tool('encode_h264'), os.path.join(OUT, 'frames'), '30', v, '7000000'], check=True)
if not os.path.exists(os.path.join(TAKE, 'audio.wav')):     # a silent take (a preview): the video alone
    os.replace(v, final); print('->', final, '(silent)'); sys.exit(0)
subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '256000', os.path.join(TAKE, 'audio.wav'), m4a], check=True)
subprocess.run([tool('mux'), v, m4a, final], check=True)
print('->', final)
