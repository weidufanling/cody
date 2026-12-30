/* The full book index is embedded so a downloaded collection works offline. */
(() => {
  'use strict';
  const el = id => document.getElementById('book-' + id);
  const books = JSON.parse(el('data').textContent).filter(book => book.pages.length);
  const shelf = el('index');
  const pageList = books.flatMap((book, chapter) =>
    book.pages.map((page, number) => ({ book, chapter, page, number })));
  const index = new Map(pageList.map(({page}, i) => [page.id, i]));
  const pad = n => String(n).padStart(2, '0');
  const local = location.protocol === 'file:';
  const base = local
    ? 'https://weidu-cody.gzed9.chatgpt.site/books.html'
    : location.href.split(/[?#]/)[0];
  const shareURL = () => base + '#' + current.page.id;
  let current, position;
  function element(tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function pictureLink(page, label) {
    const a = element('a');
    a.href = '#' + page.id;
    a.setAttribute('aria-label', label);
    a.title = label;
    const preview = element('img');
    preview.alt = '';
    preview.loading = 'lazy';
    preview.decoding = 'async';
    preview.fetchPriority = 'low';
    smallPicture(preview, page.file);
    a.append(preview);
    return a;
  }
  function plainClick(event) {
    return event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey;
  }
  function showShelf() {
    if (!el('shelf').childElementCount) {
      for (const [i, book] of books.entries()) {
        const a = pictureLink(book.pages[0], 'Read ' + book.title + ' from page one');
        a.append(element('small', pad(i + 1) + ' / ' + book.pages.length +
            (book.pages.length === 1 ? ' page' : ' pages')), element('strong', book.title));
        a.onclick = event => {
          if (!plainClick(event)) return;
          event.preventDefault();
          shelf.close();
          goto(index.get(book.pages[0].id), true);
        };
        el('shelf').append(a);
      }
    }
    Array.from(el('shelf').children).forEach((link, i) => {
      if (current.chapter === i) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    });
    shelf.showModal();
    shelf.scrollTop = 0;
  }
  function showStrip(book) {
    el('strip').replaceChildren();
    book.pages.forEach((page, i) => {
      const a = pictureLink(page, 'Page ' + (i + 1) + ' · ' + page.title);
      a.append(element('span', pad(i + 1)));
      a.onclick = event => {
        if (!plainClick(event)) return;
        event.preventDefault();
        goto(index.get(page.id), true);
      };
      el('strip').append(a);
    });
  }
  function resetMessages() {
    for (const target of ['notice','prompt-status']) el(target).textContent = '';
    for (const target of ['link-manual','prompt-manual']) el(target).hidden = true;
  }
  function draw(i) {
    const before = current;
    position = i;
    current = pageList[i];
    const {book, chapter, page, number} = current;
    const atEnd = i === pageList.length - 1;
    const finalPage = number === book.pages.length - 1;
    if (!before || before.book !== book) {
      el('series').textContent = 'Picture stories · ' + pad(chapter + 1) + ' / ' + pad(books.length);
      el('title').textContent = book.title;
      el('childhood').hidden=book.id!=='thunder';
      el('origin').hidden=book.id!=='thunder';
      el('rink').hidden=!['pair','lap','return'].includes(book.id);
      el('references').hidden=book.id==='thunder'||!!book.refs;
      showStrip(book);
    }
    document.title = page.title + ' · ' + book.title + ' · Cody by Silicon Chimp';
    el('art').alt = page.alt;
    el('art').src = page.file;
    el('open').href = page.file;
    el('download').href = page.file;
    if (!local) el('download').download = page.file.split('/').pop();
    el('page').textContent = 'Page ' + pad(number + 1) + ' of ' + pad(book.pages.length);
    el('page-title').textContent = page.title;
    el('line').textContent = page.line;
    const original=el('originals'), refs=page.refs || book.refs || [];
    original.hidden=!refs.length;
    original.replaceChildren('References ');
    refs.forEach((src,n)=>{
      if(!/^[a-z0-9-]+\.(png|webp|jpe?g)$/i.test(src))return;
      const a=element('a',src);a.href=src;if(n)original.append(' · ');original.append(a);
    });
    el('prompt').textContent = page.prompt;
    el('details').open = false;
    el('prev').disabled = i === 0;
    el('prev').title = number || !i ? 'Previous page (left arrow)' : 'Last page of ' + pageList[i-1].book.title;
    el('next-label').textContent = atEnd ? 'Read again' : finalPage ? 'Next story' : 'Next page';
    el('next-arrow').textContent = '';
    el('next').title = atEnd ? 'Return to page one of this story' : finalPage ?
      'Start ' + pageList[i+1].book.title : 'Next page (right arrow)';
    Array.from(el('strip').children).forEach((a, n) => {
      if (n === number) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    resetMessages();
    el('sheet').hidden = false;
  }
  function goto(i, focusTitle = false) {
    if (i < 0 || i >= pageList.length) return;
    const bookChanged = current.book !== pageList[i].book;
    const hash = '#' + pageList[i].page.id;
    if (location.hash !== hash) {
      try { history.pushState(null, '', hash); }
      catch { location.hash = hash; }
    }
    draw(i);
    if (focusTitle || bookChanged || (document.activeElement === el('prev') && i === 0)) {
      el('title').focus({preventScroll:true});
    }
    if (el('sheet').getBoundingClientRect().top < -5 || bookChanged) {
      el('title').scrollIntoView({block:'start'});
    }
  }
  function locate() {
    const id = location.hash.slice(1);
    if (id === 'main' && current) return;
    const i = index.get(id) ?? Math.max(0, pageList.findIndex(obj => obj.book.id === id));
    if (shelf.open) shelf.close();
    if (position !== i) draw(i);
  }
  async function copy(text, prompt = false) {
    const selection = current;
    const notice = el(prompt ? 'prompt-status' : 'notice');
    resetMessages();
    try {
      await navigator.clipboard.writeText(text);
      if (current === selection) notice.textContent = prompt ? 'Prompt copied.' : 'Page link copied.';
    } catch {
      if (current !== selection) return;
      const box = el(prompt ? 'prompt-manual' : 'link-manual');
      box.value = text;
      box.hidden = false;
      box.focus();
      box.select();
      notice.textContent = 'Copy the selected text.';
    }
  }
  if (!pageList.length) {
    el('contents').hidden = true;
    el('title').textContent = 'No stories in this edition.';
    return;
  }
  if (local) {
    // Local files are already on the reader’s device. Browser download
    // attributes are ignored across separate file origins in some engines.
    const picture = el('download');
    picture.removeAttribute('download');
    picture.target = '_blank';
    picture.rel = 'noopener';
    picture.textContent = 'Full size';
    picture.title = 'Open the full picture in a new tab to save a copy';
  }
  el('contents').onclick = showShelf;
  el('close').onclick = () => shelf.close();
  el('prev').onclick = () => goto(position - 1);
  el('next').onclick = () => goto(position === pageList.length - 1 ?
    index.get(current.book.pages[0].id) : position + 1);
  el('link').onclick = () => copy(shareURL());
  el('copy-prompt').onclick = () => copy(current.page.prompt, true);
  if (typeof navigator.share === 'function') {
    el('share').hidden = false;
    el('share').onclick = async () => {
      try {
        await navigator.share({title:document.title, text:current.page.line, url:shareURL()});
      } catch (error) {
        if (error.name !== 'AbortError') el('notice').textContent = 'Use Copy link to share this page.';
      }
    };
  }
  document.addEventListener('keydown', e => {
    if (shelf.open || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey ||
        e.target.matches('input,textarea,select,[contenteditable]')) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      e.preventDefault();
      goto(position + (e.key === 'ArrowRight' ? 1 : -1));
    }
  });
  let start = null, swipedAt = -Infinity;
  const open = el('open');
  open.addEventListener('touchstart', event => {
    start = event.touches.length === 1 ? event.touches[0] : null;
  },{passive:true});
  open.addEventListener('touchcancel', () => {start = null;},{passive:true});
  open.addEventListener('touchend', event => {
    if (!start || !event.changedTouches.length) return;
    const dx = event.changedTouches[0].clientX - start.clientX;
    const dy = event.changedTouches[0].clientY - start.clientY;
    start = null;
    if (Math.abs(dx) < 46 || Math.abs(dx) < 1.6 * Math.abs(dy)) return;
    swipedAt = performance.now();
    goto(position + (dx < 0 ? 1 : -1));
  },{passive:true});
  open.addEventListener('click',event=>{
    if (event.detail && performance.now() - swipedAt < 450) event.preventDefault();
  });
  document.querySelector('a[href="#main"]')?.addEventListener('click', event => {
    event.preventDefault();
    el('title').focus();
  });
  addEventListener('hashchange',locate);
  locate();
})();
