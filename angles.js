/* A stays fixed while B moves through the sheet. No network access is required. */
(() => {
  'use strict';
  const el = name => document.getElementById('pt-' + name);
  const data = JSON.parse(el('data').textContent);
  const count = data.length;
  if (!count) return;
  const workspace = el('workspace');
  const compare = el('compare');
  const panes = el('panes');
  const buttons = [];
  const sections = new Map();
  const zoomButtons = Array.from(document.querySelectorAll('.pt-zoom button'));
  const pad = x => String(x).padStart(2, '0');
  const clamp = x => Math.max(-1, Math.min(1, x));
  const small = matchMedia('(max-width: 900px)');
  const slot = (i, label) => label + ' · ' + data[i].title;
  let pinned = -1, current = 0, zoom = 1, x = 0, y = 0;

  function node(tag, text) {
    const elem = document.createElement(tag);
    if (text !== undefined) elem.textContent = text;
    return elem;
  }
  function select(i) {
    if (i === pinned) swap();
    else {
      current = i;
      render();
    }
    if (small.matches) {
      compare.focus({preventScroll:true});
      compare.scrollIntoView({block:'start'});
    }
  }
  function makeSheet() {
    data.forEach((item, i) => {
      if (!sections.has(item.group)) {
        const list = node('div');
        list.className = 'pt-strip';
        sections.set(item.group, list);
        el('list').append(node('h3', item.group), list);
      }
      const button = node('button');
      button.type = 'button';
      const img = node('img');
      img.alt = '';
      img.loading = 'lazy';
      img.decoding = 'async';
      img.src = item.file;
      button.append(img, node('span', item.title));
      button.addEventListener('click', () => select(i));
      buttons.push(button);
      sections.get(item.group).append(button);
    });
    el('total').textContent = count + (count === 1 ? ' view' : ' views');
    compare.hidden = count < 2;
    el('prev').hidden = el('next').hidden = count < 2;
    workspace.hidden = false;
  }

  // Normalised coordinates synchronise panning across different aspect ratios.
  function extent(img) {
    const w = img.clientWidth, h = img.clientHeight;
    const fit = Math.min(w / (img.naturalWidth || 1), h / (img.naturalHeight || 1));
    return [Math.max(0, (img.naturalWidth * fit * zoom - w) / 2),
            Math.max(0, (img.naturalHeight * fit * zoom - h) / 2)];
  }
  function move() {
    for (const img of panes.querySelectorAll('img')) {
      const [dx, dy] = extent(img);
      img.style.transform = 'translate(' + x*dx + 'px,' + y*dy + 'px) scale(' + zoom + ')';
    }
  }
  function scale(z) {
    zoom = z;
    if (z === 1) x = y = 0;
    zoomButtons.forEach(b => b.setAttribute('aria-pressed', Number(b.dataset.scale) === zoom));
    workspace.classList.toggle('pt-magnified', z > 1);
    el('hint').textContent = z > 1
      ? 'Drag to inspect the image, or hold Shift and use the arrow keys. Fit resets the view.'
      : pinned >= 0
      ? 'A stays pinned. Pick another photograph for B, or use the left and right keys.'
      : 'Choose a view from the sheet. Pin it to compare two photographs side by side.';
    move();
  }
  function drag(frame, img) {
    let start;
    frame.onpointerdown = e => {
      if (zoom === 1 || !e.isPrimary || e.button !== 0) return;
      start = {x, y, left:e.clientX, top:e.clientY, id:e.pointerId};
      frame.setPointerCapture(e.pointerId);
    };
    frame.onpointermove = e => {
      if (!start || e.pointerId !== start.id) return;
      const [dx, dy] = extent(img);
      if (dx) x = clamp(start.x + (e.clientX - start.left) / dx);
      if (dy) y = clamp(start.y + (e.clientY - start.top) / dy);
      move();
    };
    frame.onlostpointercapture = frame.onpointercancel = frame.onpointerup = () => { start = null; };
  }
  async function copy(item, button) {
    const text = item.caption;
    const manual = el('manual');
    manual.hidden = true;
    try {
      await navigator.clipboard.writeText(text);
      if (button.isConnected) el('message').textContent = 'Copied the caption for ' + item.title + '.';
    } catch {
      if (!button.isConnected) return;
      manual.value = text;
      manual.hidden = false;
      manual.focus();
      manual.select();
      el('message').textContent = 'The caption is selected. Use your device’s Copy command.';
    }
  }
  function picture(i, label) {
    const item = data[i];
    const card = el('pane').content.firstElementChild.cloneNode(true);
    const frame = card.querySelector('.pt-frame');
    const img = card.querySelector('img');
    const title = label ? slot(i, label) : item.title;
    frame.setAttribute('aria-label', title);
    frame.setAttribute('aria-describedby','pt-hint');
    img.alt = item.alt;
    img.onload = move;
    img.src = item.file;
    drag(frame, img);
    card.querySelector('.kicker').textContent =
      (label ? label + ' · ' : '') + item.group + ' / ' + pad(i + 1);
    card.querySelector('h2').textContent = item.title;
    card.querySelector('.pt-caption').textContent = item.caption;
    const download = card.querySelector('a');
    download.href = item.file;
    download.download = item.file;
    download.setAttribute('aria-label','Download ' + title);
    const button = card.querySelector('button');
    button.setAttribute('aria-label','Copy caption for ' + title);
    button.onclick = () => copy(item, button);
    return card;
  }
  function render(write = true) {
    const paired = pinned >= 0;
    workspace.classList.toggle('pt-paired', paired);
    el('manual').hidden = true;
    el('message').textContent = '';
    compare.setAttribute('aria-pressed', paired);
    compare.title = paired ? 'Keep B as the single view' : 'Keep this picture on the left while browsing others';
    compare.querySelector('span').textContent = paired ? 'End comparison' : 'Pin & compare';
    el('swap').hidden = !paired;
    el('count').textContent = pad(current + 1) + ' / ' + pad(count);
    el('prev').hidden = el('next').hidden = count < (paired ? 3 : 2);
    if (paired) panes.replaceChildren(picture(pinned, 'A'), picture(current, 'B'));
    else panes.replaceChildren(picture(current, ''));
    buttons.forEach((b, i) => {
      b.setAttribute('aria-pressed', i === current || i === pinned);
      if (paired && (i === current || i === pinned)) b.dataset.slot = i === pinned ? 'A' : 'B';
      else delete b.dataset.slot;
      b.setAttribute('aria-label', (i === pinned ? 'Swap pinned A with B, ' :
        paired && i === current ? 'B, ' : '') + data[i].title);
    });
    const pair = paired ? [pinned, current] : [current];
    el('live').textContent = paired ? slot(pinned, 'A') + '. ' + slot(current, 'B') : data[current].title;
    scale(zoom);
    if (write) {
      const hash = '#' + pair.map(i => encodeURIComponent(data[i].id)).join('~');
      try { history.replaceState(null, '', hash); }
      catch { if (location.hash !== hash) location.hash = hash; }
    }
  }
  function restore() {
    const ids = location.hash.slice(1).split('~').slice(0,2);
    const [one, two] = ids.map(id => data.findIndex(item => encodeURIComponent(item.id) === id));
    pinned = one >= 0 && two >= 0 && one !== two ? one : -1;
    current = pinned >= 0 ? two : Math.max(0, one);
    render(false);
  }
  function step(n) {
    let i = (current + n + count) % count;
    if (i === pinned) i = (i + n + count) % count;
    if (current !== i) { current = i; render(); }
  }
  function swap() {
    if (pinned < 0) return;
    [pinned, current] = [current, pinned];
    render();
  }
  function toggle() {
    if (count < 2) return;
    if (pinned >= 0) pinned = -1;
    else { pinned = current; current = (current + 1) % count; }
    render();
  }
  compare.onclick = toggle;
  el('prev').onclick = () => step(-1);
  el('next').onclick = () => step(1);
  el('swap').onclick = swap;
  zoomButtons.forEach(b => b.onclick = () => scale(Number(b.dataset.scale)));
  document.addEventListener('keydown', e => {
    if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.target.closest('input, textarea, select, [contenteditable]')) return;
    if (e.key === 'Escape' && zoom !== 1) scale(1);
    else if (e.key === 'Escape' && pinned >= 0) { toggle(); compare.focus(); }
    else if (e.shiftKey && zoom > 1 && /^Arrow(Left|Right|Up|Down)$/.test(e.key)) {
      if (e.key === 'ArrowLeft') x = clamp(x + .2);
      if (e.key === 'ArrowRight') x = clamp(x - .2);
      if (e.key === 'ArrowUp') y = clamp(y + .2);
      if (e.key === 'ArrowDown') y = clamp(y - .2);
      move();
    } else if (!e.shiftKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
      const inPane = panes.contains(e.target);
      step(e.key === 'ArrowLeft' ? -1 : 1);
      if (inPane) panes.lastElementChild.querySelector('.pt-frame').focus({preventScroll:true});
    } else return;
    e.preventDefault();
  });
  window.addEventListener('hashchange', restore);
  window.addEventListener('resize', move);
  window.addEventListener('beforeprint', () => {
    for (const img of el('list').querySelectorAll('img')) img.loading = 'eager';
  });
  makeSheet();
  restore();
})();
