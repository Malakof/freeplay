// The topic guide remains usable even if the demo fails to load.
import('./pulses.js?v=c25-generate').then(({ pulseMap, xyPath }) => {
  const phrase = document.querySelector('.phrase');
  const get = selector => phrase.querySelector(selector);
  const choices = [...phrase.querySelectorAll('.choices button')];
  const play = get('.listen'), fill = get('.fill'), tempo = get('.tempo input');
  const base = get('.original'), variation = get('.variation');
  const error = get('.audio-error');
  const density = get('.density input'), seed = get('.seed input');
  const grid = get('.xy'), generate = get('.generate'), hint = get('.generator-help');
  const patterns = new Map();
  let original, selected, position;
  let context, kick, player, held;

  function makePads(row) {
    for (let beat = 0; beat < 4; beat++) {
      const group = document.createElement('span');
      for (let i = 1; i <= 4; i++) {
        const step = beat * 4 + i;
        const pad = document.createElement('button');
        pad.type = 'button';
        pad.setAttribute('aria-label', (row === base ? 'Loop step ' : 'Fill step ') + step);
        pad.dataset.step = step;
        pad.tabIndex = step === 1 ? 0 : -1;
        pad.addEventListener('click', () => {
          const notes = row === base ? original : patterns.get(selected);
          if (notes.has(step)) notes.delete(step);
          else notes.add(step);
          // All sources sound alike. Keep edits while moving the last kick.
          if (!original.size) stop();
          draw();
        });
        group.append(pad);
      }
      row.append(group);
    }
    const pads = [...row.querySelectorAll('button')];
    row.addEventListener('focusin', e => {
      for (const pad of pads) pad.tabIndex = pad === e.target ? 0 : -1;
    });
    row.addEventListener('keydown', e => {
      const i = pads.indexOf(e.target);
      const next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: 15 }[e.key];
      if (!Number.isInteger(next)) return;
      e.preventDefault();
      pads[(next + 16) % 16].focus();
    });
    return pads;
  }
  const loopPads = makePads(base), fillPads = makePads(variation);
  function paint(row, pads, notes) {
    row.previousElementSibling.querySelector('span').textContent = notes.size + (notes.size === 1 ? ' hit' : ' hits');
    pads.forEach((pad, i) => {
      const hit = notes.has(i + 1);
      pad.toggleAttribute('data-hit', hit);
      pad.setAttribute('aria-pressed', hit);
      pad.textContent = hit ? i + 1 : '';
    });
  }
  function proposal(button) {
    const xy = button.dataset.mode === 'xy' ? position : null;
    const map = pulseMap(original, density.valueAsNumber, seed.valueAsNumber, xy);
    return new Set(map.flatMap((source, i) => source ? [i + 1] : []));
  }
  function same(a, b) {
    return a.size === b.size && [...a].every(step => b.has(step));
  }
  function rebuild() {
    for (const button of choices) patterns.set(button, proposal(button));
  }
  function updateSelected() {
    patterns.set(selected, proposal(selected));
    draw();
  }
  density.addEventListener('input', () => {
    rebuild();
    draw();
  });
  seed.addEventListener('input', updateSelected);
  // Display the pad in coordinate order, but advance in firmware knob order.
  for (let y = 0; y < 3; y++) {
    for (let x = 0; x < 3; x++) {
      const cell = document.createElement('button');
      const index = xyPath.findIndex(([a, b]) => a === x && b === y);
      cell.type = 'button';
      cell.setAttribute('role', 'radio');
      cell.textContent = x + ',' + y;
      cell.setAttribute('aria-label', 'X ' + x + ', Y ' + y);
      cell.dataset.index = index;
      cell.addEventListener('click', () => {
        position = index;
        updateSelected();
      });
      cell.addEventListener('keydown', e => {
        const direction = { ArrowRight: 1, ArrowLeft: -1, ArrowUp: -3, ArrowDown: 3 }[e.key];
        if (!direction) return;
        e.preventDefault();
        const next = grid.children[(3 * y + x + direction + 9) % 9];
        next.click();
        next.focus();
      });
      grid.append(cell);
    }
  }
  generate.addEventListener('click', () => {
    if (generate.getAttribute('aria-disabled') === 'true') return;
    // Generate is a website shortcut. Skip settings that sound identical
    // on a single kick, e.g. neighbouring XY positions at low density.
    const xy = selected.dataset.mode === 'xy';
    const current = patterns.get(selected);
    const count = xy ? xyPath.length : Number(seed.max);
    for (let i = 0; i < count; i++) {
      if (xy) position = (position + 1) % count;
      else seed.value = seed.valueAsNumber % count + 1;
      if (!same(current, proposal(selected))) break;
    }
    updateSelected();
  });
  function draw() {
    const notes = patterns.get(selected);
    const xy = selected.dataset.mode === 'xy';
    const empty = !original.size;
    const full = density.valueAsNumber === 16;
    const changed = button => !same(patterns.get(button), proposal(button));
    const edited = !empty && changed(selected);
    const setting = xy ? '(' + xyPath[position].join(', ') + ')' : 'Seed ' + seed.value;
    const label = selected.textContent + ' · ' + (edited ? 'Edited' : setting);
    get('.rhythm-label output').value = label;
    get('.density span').textContent = density.value + '/16';
    get('.seed span').textContent = seed.value;
    seed.setAttribute('aria-valuetext', seed.value === '0' ? '0, Stack' : seed.value);
    grid.hidden = !xy;
    get('.seed').hidden = xy;
    get('.generator').classList.toggle('with-xy', xy);
    for (const cell of grid.children) {
      const active = Number(cell.dataset.index) === position;
      cell.setAttribute('aria-checked', active);
      cell.tabIndex = active ? 0 : -1;
    }
    for (const control of [play, fill, density, seed, ...grid.children, ...fillPads]) control.disabled = empty;
    generate.setAttribute('aria-disabled', empty || (full && !edited));
    const tip = empty ? 'Add a hit to your loop to generate a fill.'
      : choices.some(changed) ? 'Seed, XY and Generate replace edits in this fill. Density resets both fills.'
      : full ? 'Every step is full. Lower Density to get a different rhythm.'
      : xy ? 'Pick a point on the grid or Generate the next groove.'
      : 'Seed 0 is the base rhythm. Each new seed moves one hit from it.';
    if (hint.textContent !== tip) hint.textContent = tip;
    choices.forEach(button => button.setAttribute('aria-pressed', button === selected));
    phrase.style.setProperty('--lit', selected.dataset.color);
    paint(base, loopPads, original);
    paint(variation, fillPads, empty ? new Set() : notes);
  }

  // A single short drum sound, generated locally once after a user gesture.
  function makeKick(audio) {
    const sound = audio.createBuffer(1, Math.ceil(audio.sampleRate * 0.26), audio.sampleRate);
    const samples = sound.getChannelData(0);
    for (let i = 0; i < samples.length; i++) {
      const t = i / audio.sampleRate;
      const phase = 2 * Math.PI * (54 * t + 2.4 * (1 - Math.exp(-65 * t)));
      const envelope = Math.min(1, t * 1200, (0.26 - t) * 100) * Math.exp(-17 * t);
      samples[i] = envelope * (0.43 * Math.sin(phase) + 0.08 * Math.sin(phase * 2));
    }
    return sound;
  }
  function stop(letRing = false) {
    held = null;
    fill.setAttribute('aria-pressed', false);
    play.textContent = 'Play';
    play.classList.remove('running');
    if (!player) return;
    clearTimeout(player.timeout);
    clearInterval(player.timer);
    player.cursor?.classList.remove('current');
    const previous = player;
    player = null;
    if (!letRing) {
      const now = context.currentTime;
      previous.gain.gain.setTargetAtTime(0, now, 0.003);
      for (const source of previous.sources) source.stop(now + 0.015);
    }
    setTimeout(() => {
      previous.gain.disconnect();
      if (!player && context.state === 'running') context.suspend().catch(() => {});
    }, letRing ? 280 : 30);
  }

  function advance(p, duration) {
    p.next += duration;
    p.step = (p.step + 1) % 16;
    if (p.remaining) p.remaining--;
  }

  // Schedule against the audio clock. Keep the lookahead shorter than one
  // sixteenth, even at 180 BPM, so edits affect the next unscheduled step.
  function tick() {
    const p = player;
    const now = context.currentTime;
    if (p.pending && p.pending.at <= now) {
      p.cursor?.classList.remove('current');
      p.cursor = p.pending.pad;
      p.cursor.classList.add('current');
      p.pending = null;
    }
    if (p.next > now + 0.04 || p.pending) return;
    const duration = 15 / Number(tempo.value);
    // Keep the beat phase after a delayed main-thread callback.
    while (p.next + duration <= now) advance(p, duration);
    const useFill = held || p.remaining > 0;
    if (!useFill && !p.loop) {
      if (now >= p.next) stop(true);
      return;
    }
    const at = Math.max(now, p.next);
    const notes = useFill ? patterns.get(selected) : original;
    if (notes.has(p.step + 1)) {
      const source = context.createBufferSource();
      source.buffer = kick;
      source.connect(p.gain);
      p.sources.add(source);
      source.onended = () => p.sources.delete(source);
      source.start(at);
    }
    fill.setAttribute('aria-pressed', Boolean(useFill));
    p.pending = { at, pad: (useFill ? fillPads : loopPads)[p.step] };
    advance(p, duration);
  }

  function audioFailed(p) {
    if (player !== p) return;
    stop();
    error.textContent = 'Audio unavailable. Allow sound in this browser and try again.';
  }
  async function unlock(p) {
    try {
      await context.resume();
      if (player !== p || p.timer || context.state !== 'running') return;
      clearTimeout(p.timeout);
      p.next = context.currentTime + 0.01;
      tick();
      p.timer = setInterval(tick, 16);
    } catch {
      audioFailed(p);
    }
  }
  function start(loop) {
    if (player) {
      player.remaining = 16;
      return;
    }
    error.textContent = '';
    const p = { loop, step: 0, remaining: loop ? 0 : 16, sources: new Set() };
    try {
      if (!context) {
        context = new AudioContext();
        context.addEventListener('statechange', () => {
          if (player?.timer && context.state !== 'running') stop();
        });
      }
      kick ??= makeKick(context);
      p.gain = context.createGain();
      p.gain.connect(context.destination);
    } catch {
      stop();
      error.textContent = 'This browser could not start audio. You can still edit the steps.';
      return;
    }
    player = p;
    play.textContent = 'Stop';
    play.classList.add('running');
    p.timeout = setTimeout(() => audioFailed(p), 3000);
    unlock(p);
  }
  function beginFill(id, startTime) {
    if (held) return;
    held = { id, start: startTime };
    fill.setAttribute('aria-pressed', true);
    start(false);
  }
  function release(id, endTime, cancel = false) {
    if (held?.id !== id) return;
    const momentary = cancel || endTime - held.start >= 250;
    held = null;
    if (!player || !momentary) return;
    player.remaining = 0;
    if (!player.loop) stop();
    else fill.setAttribute('aria-pressed', false);
  }
  play.addEventListener('click', () => player ? stop() : start(true));
  fill.addEventListener('pointerdown', e => {
    if (fill.disabled || e.button !== 0 || !e.isPrimary) return;
    fill.setPointerCapture(e.pointerId);
    beginFill(e.pointerId, e.timeStamp);
  });
  fill.addEventListener('pointerup', e => {
    // Some mobile browsers grant audio activation only on touch release.
    if (held?.id === e.pointerId && player && !player.timer) {
      unlock(player);
      if (e.timeStamp - held.start >= 250) error.textContent = 'Tap Play once to enable sound before holding Fill.';
    }
    release(e.pointerId, e.timeStamp);
  });
  fill.addEventListener('lostpointercapture', e => release(e.pointerId, e.timeStamp, true));
  fill.addEventListener('contextmenu', e => e.preventDefault());
  fill.addEventListener('keydown', e => {
    if (e.key !== ' ' && e.key !== 'Enter') return;
    e.preventDefault();
    if (!e.repeat) beginFill(e.key, e.timeStamp);
  });
  fill.addEventListener('keyup', e => {
    if (e.key !== ' ' && e.key !== 'Enter') return;
    e.preventDefault();
    release(e.key, e.timeStamp);
  });
  fill.addEventListener('blur', e => { if (typeof held?.id === 'string') release(held.id, e.timeStamp, true); });
  // Assistive technology may send a click without pointer or key events.
  fill.addEventListener('click', e => { if (!e.detail && !held) start(false); });
  tempo.addEventListener('input', () => get('.tempo span').textContent = tempo.value + ' BPM');
  for (const button of choices) button.addEventListener('click', () => {
    selected = button;
    draw();
  });
  function reset() {
    stop();
    original = new Set([1]);
    density.value = density.defaultValue;
    seed.value = seed.defaultValue;
    position = xyPath.length - 1;
    rebuild();
    selected = choices[0];
    tempo.value = tempo.defaultValue;
    get('.tempo span').textContent = tempo.value + ' BPM';
    error.textContent = '';
    draw();
  }
  get('.reset').addEventListener('click', reset);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') stop(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
  window.addEventListener('pagehide', () => stop());
  window.addEventListener('blur', () => stop());
  reset();
  phrase.hidden = false;
  new IntersectionObserver(([entry]) => { if (!entry.isIntersecting) stop(); }).observe(phrase);
}).catch(() => {
  document.querySelector('.phrase').replaceWith('The kick demo could not load. Reload to try again.');
});

(() => {
  // All topics remain readable as ordinary sections without JavaScript.
  const controls = document.getElementById('controls');
  const links = [...controls.querySelectorAll('.selector a')];
  const search = controls.querySelector('input');
  const status = controls.querySelector('output');
  const normalize = text => text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '');
  const groups = [...controls.querySelectorAll('.bank')].map(bank => {
    const category = links.find(link => link.hash === '#' + bank.id).textContent;
    const topics = [...bank.querySelectorAll('dt')].map(title => {
      const detail = title.nextElementSibling;
      return { title, detail, text: normalize([category, title.dataset.lots, title.textContent, detail.textContent].join(' ')) };
    });
    return { bank, topics };
  });
  const total = groups.reduce((sum, group) => sum + group.topics.length, 0);
  let active = links[0];
  function filter() {
    const words = normalize(search.value).trim().split(/\s+/).filter(Boolean);
    const current = words.length ? '#all' : active.hash;
    for (const link of links) {
      if (link.hash === current) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
    let count = 0;
    for (const { bank, topics } of groups) {
      const included = current === '#all' || current === '#' + bank.id;
      let hits = 0;
      for (const { title, detail, text } of topics) {
        const match = included && words.every(word => text.includes(word));
        title.hidden = detail.hidden = !match;
        if (match) hits++;
      }
      bank.hidden = !hits;
      count += hits;
    }
    status.value = count ? count + ' of ' + total + ' topics' : 'No matches. Try “slice” or “MIDI”.';
  }
  function select(link) {
    active = link;
    search.value = '';
    filter();
  }
  function followHash(scroll = false) {
    const link = links.find(a => a.hash === location.hash);
    if (!link) return;
    select(link);
    if (scroll) controls.scrollIntoView({ behavior: 'instant' });
  }
  for (const link of document.querySelectorAll('a[href^="#bank-"], .selector a[href="#all"]')) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
      event.preventDefault();
      if (controls.contains(link)) {
        select(link);
        history.replaceState(null, '', link.hash);
      } else {
        if (link.hash !== location.hash) history.pushState(null, '', link.hash);
        followHash(true);
        active.focus({ preventScroll: true });
      }
    });
  }
  search.addEventListener('input', filter);
  controls.querySelector('.lookup').hidden = false;
  controls.querySelector('#all').hidden = false;
  filter();
  addEventListener('hashchange', () => followHash());
  followHash(true);
})();
