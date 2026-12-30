// Side labels follow Cody. Both sittings stay in their original orientation.
(() => {
  const host = document.getElementById('age-views');
  if (!host) return;
  const angles = [
    ['front', 'seventy', 'Front', 'Facing the lens, Cody’s blue temple appears on your right. The longer lock falls on your left.'],
    ['left', 'near', 'Left', 'Cody’s left side carries the blue temple, the painted turn around the eye and a separate cheek stripe.'],
    ['right', 'far', 'Right', 'On Cody’s right, look for the long lock, a short stroke under the eye and a trace of red along the jaw.'],
    ['rear', 'nape', 'Back', 'From the back, look for blue on your left and the longer lock on your right. Follow the hairline at the nape.']
  ];
  const el = (tag, parent, text) => {
    const n = document.createElement(tag);
    if (text) n.textContent = text;
    parent.append(n);
    return n;
  };
  const title = el('h2', host, 'Forty-two years apart');
  title.id = 'sitting-title';
  host.setAttribute('role','region');
  host.setAttribute('aria-labelledby', title.id);
  const bar = el('div', host);
  bar.className = 'view-choices';
  bar.setAttribute('role', 'group');
  bar.setAttribute('aria-label', 'Choose a matching angle');
  const pair = el('div',host);
  pair.className = 'sitting-pair';
  const cards = [28,70].map(age => {
    const figure = el('figure',pair);
    const picture = el('a',figure);
    const image = el('img',picture);
    image.width = 1024;
    image.height = 1536;
    image.loading = 'lazy';
    const foot = el('figcaption',figure);
    el('span',foot,'Age '+age);
    const download = el('a',foot,'Save');
    return {age,picture,image,download};
  });
  const note = el('p', host);
  note.setAttribute('role','status');
  const hint = el('small',host, 'Open either portrait at full size. These are two AI interpretations of Cody. Camera framing and brushwork vary between sittings.');
  const hashFor = i => '#age-'+angles[i][0];
  function select(i, update) {
    const [young, older, side, text] = angles[i];
    buttons.forEach((button,j) => button.setAttribute('aria-pressed',String(i===j)));
    for (const {age,picture,image,download} of cards) {
      const path = age===28 ? 'angle-'+young+'.webp' : 'wheel-'+older+'.webp';
      const who = 'Cody at '+age+' · '+side.toLowerCase()+' view';
      image.alt = who;
      image.src = path;
      picture.href = path;
      download.href = path;
      download.download = path;
      download.setAttribute('aria-label', 'Save '+who);
    }
    note.textContent = text;
    if (update && location.hash !== hashFor(i)) {
      try { history.replaceState(null,'',hashFor(i)); }
      catch { location.hash = hashFor(i); }
    }
  }
  const buttons = angles.map((view,i) => {
    const b = el('button',bar,view[2]);
    b.type='button';
    b.addEventListener('click',()=>select(i,true));
    b.addEventListener('keydown', e => {
      if (!['ArrowLeft','ArrowRight','Home','End'].includes(e.key)) return;
      e.preventDefault();
      const j = e.key==='Home'?0:e.key==='End'?angles.length-1:
        (i+(e.key==='ArrowLeft'?-1:1)+angles.length)%angles.length;
      buttons[j].focus();
      select(j,true);
    });
    return b;
  });
  function followLink() {
    const i = angles.findIndex((_,j)=>hashFor(j)===location.hash);
    if (i!==-1) {
      select(i,false);
      host.scrollIntoView({block:'start'});
    }
  }
  select(0,false);
  followLink();
  window.addEventListener('hashchange',followLink);
})();
