// The demo film: the 3D Play fed frame by frame from the take (the virtual Play's screen, its 160 pad LEDs and the
// moments a key, knob or pad was touched), with a camera path, captions (the site's own lines) and the screen inset.
// render.py serves the take at /film-data/ and calls __film.draw(f) per frame, then screenshots the page.
import { createPlay } from '../../js/play.js';
const FPS = 30, T0 = 600000;                       // frame f is drawn at T0 + f / FPS (ms): any time after the page's own
const $ = id => document.getElementById(id);
const man = await fetch('/film-data/man.json').then(r => r.json());
const N = man.frames.length, F = man.film;           // F: the take's direction (camera, cards, title / inset / end card)
const play = await createPlay($('play'), { model: '../../model/play.glb', screens: '../../screens', mobile: false });
play.run(false);

// camera: named shots (look-at point, view direction, radius to fit); the take's cams [frame, shot, ox] (ox: the model's
// shift, + right of the title, - left of the right-hand column). With the inset and the cards on the right the model
// has the left 60 %: wide shots, so every pad and knob that moves stays in view
const S = {
  hero:   { at: [0.004, 0, 0.006], dir: [0.34, 0.76, 0.58], r: 0.185 },
  top:    { at: [-0.03, 0.003, -0.04], dir: [0.1, 0.85, 0.52], r: 0.1 },        // screen, left keys, knobs, top pad rows
  slicer: { at: [-0.036, 0.003, -0.036], dir: [0.12, 0.84, 0.52], r: 0.1 },
  pads:   { at: [-0.03, 0.002, -0.024], dir: [0.1, 0.84, 0.54], r: 0.112 },
  place:  { at: [-0.046, 0.003, -0.036], dir: [0.06, 0.85, 0.52], r: 0.104 },
  play:   { at: [-0.022, 0.002, -0.02], dir: [0.14, 0.83, 0.54], r: 0.122 },
  grid:   { at: [-0.02, 0, 0.018], dir: [0.06, 0.92, 0.38], r: 0.15 },     // the whole pad grid, from above (the keyboard, the Matrix)
  wide:   { at: [0.0, 0, -0.004], dir: [0.26, 0.8, 0.54], r: 0.15 },
  knobs:  { at: [-0.004, 0.002, -0.032], dir: [0.06, 0.85, 0.52], r: 0.142 },
  right:  { at: [0.002, 0.002, -0.026], dir: [-0.06, 0.84, 0.54], r: 0.138 },
  end:    { at: [0.004, 0, 0.006], dir: [-0.16, 0.8, 0.58], r: 0.21 },
};
const CAM = F.cams.map(([f, s, ox]) => [f, typeof s === 'string' ? S[s] : s, ox]);
const ease = u => u * u * u * (u * (u * 6 - 15) + 10);   // smootherstep: every move starts and ends at rest
const lerp = (a, b, u) => a + (b - a) * u;
function cam(f) {
  let i = 0; while (i < CAM.length - 2 && f >= CAM[i + 1][0]) i++;
  const [f0, A, ox0] = CAM[i], [f1, B, ox1] = CAM[i + 1], u = ease(Math.min(1, Math.max(0, (f - f0) / Math.max(1, f1 - f0))));
  const at = A.at.map((v, k) => lerp(v, B.at[k], u)), dir = A.dir.map((v, k) => lerp(v, B.dir[k], u));
  return { shot: { at, dir, r: Math.exp(lerp(Math.log(A.r), Math.log(B.r), u)) }, ox: lerp(ox0, ox1, u) };
}

// overlays: in over 14 frames (fade + rise), out over 10. Cards: {in, out, kick, title, body, items [[name, line]],
// tags, hl [[frame, tag index]]: the tag lit from that frame (the device's own choice at that moment)}
const vis = (f, a, b, rin = 14, rout = 10) => Math.max(0, Math.min(1, (f - a) / rin, (b - f) / rout));
$('hk').textContent = 'FreePlay 1.0, fully free and open source'; $('ht').textContent = 'A little more Play.';
$('hp').textContent = 'Custom firmware for the Polyend Play and the Play+.';
$('ok').textContent = 'FreePlay 1.0, fully free and open source'; $('ou').textContent = 'github.com/sloppyjoo/freeplay';
const show = (el, o, dy = 0, dx = 0) => { el.style.opacity = o; el.style.transform = `translate(${dx}px, ${dy}px)`; };
const esc = t => String(t).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' })[c]);
let capOn = -1, hlOn = -2;
function overlay(f) {
  $('black').style.opacity = Math.max(0, 1 - f / 10);
  const [h0, h1] = F.hero, h = vis(f, h0 + 2, h1, 12, 12);
  $('hero').style.opacity = h; $('hero').style.transform = `translateY(calc(-50% + ${(1 - h) * 26}px))`;
  show($('logo'), vis(f, h1 + 2, F.outro + 14, 16, 12));
  const c = F.cards.findIndex(k => f >= k.in && f < k.out + 10);
  if (c !== capOn) {
    capOn = c; hlOn = -2;
    if (c >= 0) {
      const k = F.cards[c];
      $('ck').textContent = k.kick || ''; $('ct').textContent = k.title || ''; $('ct').style.display = k.title ? '' : 'none';
      $('cb').textContent = k.body || ''; $('cb').style.display = k.body ? '' : 'none';
      $('ci').innerHTML = (k.items || []).map(([n, l]) => `<div><b>${esc(n)}</b><span>${esc(l)}</span></div>`).join('');
      $('cg').innerHTML = (k.tags || []).map(x => `<i>${esc(x)}</i>`).join(''); $('cg').style.display = (k.tags || []).length ? '' : 'none';
    }
  }
  if (c >= 0) {
    const k = F.cards[c]; let on = -1;
    for (const [g, j] of k.hl || []) if (f >= g) on = j;
    if (on !== hlOn) { hlOn = on; [...$('cg').children].forEach((el, j) => el.classList.toggle('on', j === on)); }
  }
  const o = c >= 0 ? vis(f, F.cards[c].in, F.cards[c].out) : 0;
  show($('cap'), o, (1 - o) * 24);
  const ins = Math.max(0, ...F.inset.map(([a, b]) => vis(f, a, b, 16, 14)));
  show($('inset'), ins, 0, (1 - ins) * 70); $('col').style.opacity = ins;
  const e = vis(f, F.outro, N + 99, 22, 1);
  $('outro').style.opacity = e; $('outro').style.transform = `scale(${0.97 + 0.03 * e})`;
}

// the take's frames: one image at a time (the last kept: most frames repeat)
let lastName = null, lastImg = null;
async function img(name) {
  if (name !== lastName) { lastImg = await createImageBitmap(await fetch(`/film-data/frames/${name}.png`).then(r => r.blob())); lastName = name; }
  return lastImg;
}
const leds = f => { const a = new Uint8Array(640); man.leds[f].forEach(([r, g, b], j) => a.set([r, g, b, 255], j * 4)); return a; };
const scr = $('scr').getContext('2d');
const DET = F.det || {};                         // per knob: a detent's angle on the model (long turns would spin round)

window.__film = {
  n: N,
  async draw(f) {
    const im = await img(man.frames[f]);
    play.film.feed(im, leds(f)); scr.drawImage(im, 0, 0);
    for (const [g, name, d] of man.cues) if (g === f) play.film.cue(name, d * (DET[name] || 1));
    for (const [a, b, name] of man.holds) if (f >= a && f < b) play.film.cue(name, 0);
    const c = cam(f); play.layout({ ox: c.ox, oy: 0 }); play.peek(c.shot);
    overlay(f);
    play.film.frame(T0 + f * 1000 / FPS);
    return f;
  },
};
{ const im = await img(man.frames[0]);              // settle: the screen fades in, the springs come to rest
  for (let k = 40; k > 0; k--) { play.film.feed(im, leds(0)); play.peek(cam(0).shot); play.layout({ ox: cam(0).ox, oy: 0 }); play.film.frame(T0 - k * 1000 / FPS); } }
window.__film.ready = true;
