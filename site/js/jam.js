// The stopped emulator examples are independent of the optional WebGL tour.
(() => {
  const phrase = document.querySelector('.phrase');
  const buttons = [...phrase.querySelectorAll('button')];
  const pads = Array.from({ length: 16 }, (_, i) => {
    const pad = document.createElement('i');
    pad.textContent = i + 1;
    phrase.querySelector('.pads').append(pad);
    return pad;
  });
  function showRhythm(choice) {
    const hits = choice.dataset.hits.split(',').map(Number);
    buttons.forEach(button => button.setAttribute('aria-pressed', button === choice));
    pads.forEach((pad, i) => pad.toggleAttribute('data-hit', hits.includes(i + 1)));
    phrase.style.setProperty('--lit', choice.dataset.color);
    phrase.querySelector('output').value = hits.length === 1
      ? 'Step 1 · Written kick'
      : 'Steps ' + hits.join(', ') + ' · ' + choice.dataset.setting;
  }
  buttons.forEach(button => button.addEventListener('click', () => showRhythm(button)));
  showRhythm(buttons[0]);
  phrase.hidden = false;

  // Without JS these are plain links to the seven complete sections.
  const links = [...document.querySelectorAll('.selector a')];
  const controls = document.getElementById('controls');
  function selectBank(active) {
    for (const link of links) {
      document.getElementById(link.hash.slice(1)).hidden = link !== active;
      if (link === active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
  }
  function followHash() {
    const link = links.find(a => a.hash === location.hash);
    if (!link) return;
    selectBank(link);
    controls.scrollIntoView({ behavior: 'instant' });
  }
  links.forEach(link => link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
    event.preventDefault();
    selectBank(link);
    history.replaceState(null, '', link.hash);
  }));
  selectBank(links[0]);
  addEventListener('hashchange', followHash);
  addEventListener('load', followHash);
})();
