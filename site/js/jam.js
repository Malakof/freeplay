// The stopped emulator examples are independent of the optional WebGL tour.
(() => {
  const phrase = document.querySelector('.phrase');
  const buttons = [...phrase.querySelectorAll('button')];
  function drawSteps(row, hits) {
    row.replaceChildren();
    for (let beat = 0; beat < 4; beat++) {
      const group = document.createElement('span');
      for (let i = 1; i <= 4; i++) {
        const step = beat * 4 + i;
        const pad = document.createElement('i');
        if (hits.includes(step)) {
          pad.dataset.hit = '';
          pad.textContent = step;
        }
        group.append(pad);
      }
      row.append(group);
    }
  }
  drawSteps(phrase.querySelector('.original'), [1]);
  const variation = phrase.querySelector('.variation');
  function showRhythm(choice) {
    const hits = choice.dataset.hits.split(',').map(Number);
    buttons.forEach(button => button.setAttribute('aria-pressed', button === choice));
    const label = choice.textContent + ' · ' + choice.dataset.setting;
    drawSteps(variation, hits);
    variation.setAttribute('aria-label', label + ', kicks on steps ' + hits.join(', '));
    phrase.style.setProperty('--lit', choice.dataset.color);
    phrase.querySelector('output').value = label;
  }
  buttons.forEach(button => button.addEventListener('click', () => showRhythm(button)));
  showRhythm(buttons[0]);
  phrase.hidden = false;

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
