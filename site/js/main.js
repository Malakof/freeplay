// Page glue: reveal on scroll, nav state, and (when WebGL is there and motion is welcome) the 3D Play following the
// sections: the card nearest the focus line is lit, the model glides to its shot and shows its screens.
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const acts = $$('[data-act]');
const narrow = matchMedia('(max-width: 860px)');
const touch = matchMedia('(pointer: coarse)').matches;   // phones and tablets: lighter rendering

const reveal = new IntersectionObserver(es => es.forEach(e => e.isIntersecting && e.target.classList.add('in')), { threshold: 0.15 });
$$('.step').forEach(el => reveal.observe(el));

const nav = $('.nav');
const onNav = () => nav.classList.toggle('solid', scrollY > 24);
addEventListener('scroll', onNav, { passive: true }); onNav();

const webgl = (() => { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch { return false; } })();
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

// the screensaver switch: a radio group; the pill slides under the chosen one
const seg = $('.seg');
const segPill = () => {
  const on = seg.querySelector('[aria-checked=true]'), b = seg.querySelector('b');
  b.style.width = on.offsetWidth + 'px'; b.style.transform = `translateX(${on.offsetLeft}px)`;
};

if (webgl && !still && !new URLSearchParams(location.search).has('poster')) {
  const start = () => import('./play.js').then(m => m.createPlay($('#play'), {
    model: 'site/model/play.glb', screens: 'site/screens', mobile: narrow.matches || touch,
  })).then(play => {
    // wide: the model right of the text column; narrow: the stage is a band of its own above the copy
    const layout = () => play.layout(narrow.matches ? { ox: 0, oy: 0 }
      : { ox: Math.min(0.26, Math.max(0.2, (0.07 * innerWidth + Math.min(520, 0.4 * innerWidth)) / (2 * innerWidth) + 0.015)), oy: 0 });
    addEventListener('resize', layout); layout();
    let queued = false, lit = null, actNow = 'hero', actT = 0;
    const setAct = name => {        // a section's screens come up once the scroll rests there a moment: a fast jump across the page doesn't decode every one
      clearTimeout(actT);
      if (name !== actNow) actT = setTimeout(() => { actNow = name; play.act(name); }, 90);
    };
    const stage = $('.stage'), catalog = $('#controls');
    let running;
    const sync = () => {
      queued = false;
      const frame = stage.getBoundingClientRect(), panel = catalog.getBoundingClientRect();
      const visible = frame.bottom > 0 && frame.top < innerHeight &&
        (panel.top > frame.top || panel.bottom < frame.bottom);
      if (running !== visible) play.run(running = visible);
      if (!visible) return;
      // wide: card centres meet the middle of the screen; narrow: card headings meet the upper part under the band
      const n = narrow.matches, top = n ? $('.stage').getBoundingClientRect().bottom : 0, mid = n ? top + (innerHeight - top) * 0.25 : innerHeight / 2;
      const cs = acts.map(a => { const b = a.getBoundingClientRect(); return n ? b.top + 70 : b.top + b.height / 2; });
      let i = cs.findIndex(c => c > mid) - 1, a, b, f = 0;
      if (i < -1) i = acts.length - 1;
      if (i < 0) a = b = acts[0];
      else if (i >= acts.length - 1) a = b = acts[acts.length - 1];
      else { a = acts[i]; b = acts[i + 1]; f = (mid - cs[i]) / (cs[i + 1] - cs[i]); }
      const e = f * f * (3 - 2 * f), on = f < 0.5 ? a : b;
      play.view(a.dataset.act, b.dataset.act, e); setAct(on.dataset.act);
      if (f > 0.3) play.prefetch(b.dataset.act);          // the next section's pages are decoded before it arrives
      if (on !== lit) { lit?.classList.remove('on'); on.classList.add('on'); lit = on; document.body.classList.toggle('past-hero', on !== acts[0]); document.body.classList.toggle('outro', on.dataset.act === 'outro'); }
    };
    const queue = () => queued || (queued = true, requestAnimationFrame(sync));
    addEventListener('scroll', queue, { passive: true }); addEventListener('resize', queue); sync();
    new ResizeObserver(queue).observe(catalog);
    requestAnimationFrame(() => requestAnimationFrame(() => { document.body.classList.add('live'); segPill(); }));

    seg.addEventListener('click', e => {
      const btn = e.target.closest('button'); if (!btn) return;
      seg.querySelectorAll('button').forEach(x => x.setAttribute('aria-checked', x === btn));
      segPill(); play.saver(btn.dataset.saver);
    });
    seg.addEventListener('keydown', e => {                 // arrow keys move along the group, as in any radio group
      const bs = [...seg.querySelectorAll('button')], i = bs.indexOf(document.activeElement);
      if (i < 0 || !/^Arrow(Left|Right)$/.test(e.key)) return;
      const nb = bs[(i + (e.key === 'ArrowRight' ? 1 : bs.length - 1)) % bs.length]; nb.focus(); nb.click(); e.preventDefault();
    });
    addEventListener('resize', segPill);
    window.__play = play;
  }).catch(err => console.warn('3D view off:', err));
  (window.requestIdleCallback || (f => setTimeout(f, 200)))(start, { timeout: 1500 });
}
