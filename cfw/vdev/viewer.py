#!/usr/bin/env python3
"""Live viewer for the virtual Play+ / Play: runs a .ppf in the emulator and serves its screen and controls as a
local web page (http://localhost:8765) laid out like the Play+ panel (viewer.html), pads lit with the firmware's
LED colours (Play+). Watch it, or play it: keys, mouse on pads / knobs / keys. Nothing leaves the Mac.

usage: viewer.py <image.ppf> [--snap S] [--port 8765] [--audio]
  First run boots the image once and keeps a boot snapshot under
  $VPLAY_DIR/viewer; later runs start from it in seconds. Rebuilt image = new snapshot (named after the file's hash).

Keys: Space Play, Shift (held) Shift, Q / A the keys left of the screen (top / bottom), Enter encoder click,
Esc / Backspace Back, M Menu, Left / Right encoder, S the third soft key. Mouse: click pads, wheel over a knob turns
it (click it to touch). The emulator runs slower than the unit: fine for looks and flow, not for timing."""
import argparse
import hashlib
import http.server
import io
import json
import os
import sys
import threading
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'tools')]
BOOT_MS = 23000

# the six keys right of the knobs: label, Shift label, button id (listener slot 1)
RIGHT_KEYS = [('Fill', 'Delete', 1), ('Patterns', 'Audio / MIDI', 2), ('Save', 'Reset', 4), ('Copy', 'Paste', 5),
              ('View', 'Master FX', 11), ('Shift', '', 10)]
# app -> the LED strip object: the WS2812 frame the LED DMA sends is at *(strip+8), 0x30 bytes per LED (a byte a bit,
# 7 = 1, 0x3f = 0, MSB first; green at +0, red at +0x10, blue at +0x20). The Play+ / RT's LED object (fw_led_set's
# r0) is the strip itself; the K66's holds it at +0x2b0 (its setter 0x4dc4 ends in strip.set(0x6cd4)).
LED_OBJ = {0x20018c18: 0x20004d80, 0x2000aa68: 0x20002180, 0x1fff44a8: 0x1fff3744 + 0x2b0}


def page():
    import json
    html = open(os.path.join(HERE, 'viewer.html')).read()
    return html.replace('<script>', '<script>const RIGHT=' + json.dumps(RIGHT_KEYS) + ';', 1).encode()


def leds(vp, n=160):
    """[[r, g, b]] of the n pad LEDs (row * 20 + column) as the frame holds them now: what the device shows, after the
    brightness setting and the blink phase (a suite's hook on fw_led_set sees only the colour asked for)"""
    obj = LED_OBJ.get(vp.profile.get('app'))
    if not obj:
        return []
    raw = bytes(vp.mu.mem_read(vp.r32(obj + 8), n * 0x30))

    def ch(o):
        v = 0
        for i in range(1, 9):
            v = (v << 1) | (raw[o + i] == 7)
        return v
    return [[ch(k * 0x30 + 0x10), ch(k * 0x30), ch(k * 0x30 + 0x20)] for k in range(n)]


class Shared:
    def __init__(self):
        self.lock = threading.Lock()
        self.png = b''
        self.inputs = []
        self.status = 'booting'
        self.leds = b'[]'


def serve(sh, port):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, body, ctype):
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            if u.path == '/':
                self.send(page(), 'text/html; charset=utf-8')
            elif u.path == '/jobs':
                import progress
                self.send(json.dumps(progress.jobs()).encode(), 'application/json')
            elif u.path == '/leds':
                self.send(sh.leds, 'application/json')
            elif u.path == '/frame.png':
                with sh.lock:
                    png = sh.png
                self.send(png, 'image/png')
            elif u.path == '/st':
                self.send(sh.status.encode(), 'text/plain')
            elif u.path == '/in':
                a = {k: int(v[0]) for k, v in urllib.parse.parse_qs(u.query).items()}
                with sh.lock:
                    sh.inputs.append(a)
                self.send(b'ok', 'text/plain')
            else:
                self.send_error(404)

    http.server.ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()


def boot_snapshot(ppf, snap):
    if os.path.exists(snap):
        return
    import stage
    print('booting the image once (a few minutes) ...', flush=True)
    stage.stage(ppf, None, snap, insns=BOOT_MS * 100_000, seconds=3600, quiet=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ppf')
    ap.add_argument('--snap')
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--audio', action='store_true', help='run the audio clock (playback moves; slower)')
    a = ap.parse_args()
    work = os.path.join(os.environ.get('VPLAY_DIR', os.path.join('/tmp', 'vplay-' + str(os.getuid()))), 'viewer')
    os.makedirs(work, exist_ok=True)
    os.environ['VPLAY_DIR'] = work
    sh = Shared()
    threading.Thread(target=serve, args=(sh, a.port), daemon=True).start()
    print(f'viewer: http://localhost:{a.port}', flush=True)
    h = hashlib.sha256(open(a.ppf, 'rb').read()).hexdigest()[:12]
    snap = a.snap or os.path.join(work, f'{h}.boot.snap')
    boot_snapshot(a.ppf, snap)
    from session import Session
    s = Session(snap, ppf=a.ppf)
    vp = s.vp
    if a.audio:
        import hle
        hle.enable_audio(vp)
    inp, eve = vp.inputs, vp.eve
    if eve.renderer is None:  # the renderer isn't in the snapshot: draw the display list it holds
        eve.swap()
    frames, t0, emu_ms0, last = 0, time.time(), vp.ms, -1
    while True:
        with sh.lock:
            todo, sh.inputs = sh.inputs, []
        for e in todo:  # b/s button, pr/pc/s pad, k/d knob turn, t knob touch, e encoder
            if 'b' in e:
                inp.button(e['b'], e['s'])
            elif 'pr' in e:
                inp.pad(e['pr'], e['pc'], e['s'])
            elif 'k' in e:
                inp.knob(e['k'], e['d'])
            elif 't' in e:
                inp.touch(e['t'], 0)
                inp.touch(e['t'], 1)
            elif 'e' in e:
                inp.encoder(e['e'])
        try:
            s.run_ms(33)
        except RuntimeError as x:  # the firmware stopped (fault): keep the last frame up and say why
            sh.status = f'stopped: {x}'
            print(sh.status, flush=True)
            while True:
                time.sleep(1)
        r = eve.renderer
        if r and eve.swaps != last:  # only a new frame is encoded
            last = eve.swaps
            im = r.image(1)
            duty = min(eve.reg('PWM_DUTY') & 0xff, 128)
            if duty < 128:
                im = im.point(lambda v: v * duty // 128)
            b = io.BytesIO()
            im.save(b, 'PNG')
            with sh.lock:
                sh.png = b.getvalue()
            frames += 1
        try:
            sh.leds = json.dumps(leds(vp)).encode()
        except Exception:
            pass
        dt = time.time() - t0
        if dt >= 1.0:
            sh.status = f'running at {(vp.ms - emu_ms0) / dt / 10:.0f}% of real time, {frames} new frames/s' + \
                        (' (audio on)' if a.audio else '')
            frames, t0, emu_ms0 = 0, time.time(), vp.ms


if __name__ == '__main__':
    main()
