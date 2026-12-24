/* One selected MP4. Both contact strips and the catalogue are in motion.html. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const reels = JSON.parse($('reels').textContent);
  const video = $('movie'), grid = $('grid'), frameBox = $('frame'), range = $('scrub');
  const offline = location.protocol === 'file:';
  const base = offline ? 'https://weidu-cody.gzed9.chatgpt.site/motion.html' : location.href.split('#')[0];
  const all = reels.reduce((n,r) => n + r.frames, 0);
  const rows = Number(grid.dataset.rows), columns = Number(grid.dataset.cols);
  const num = n => String(n).padStart(2,'0');
  const clamp = (n,max) => Math.min(max,Math.max(0,Math.round(Number(n)||0)));
  const fileStem = reel => reel.file.replace(/\.mp4$/i,'');
  const pct = (index,count) => (count<=1 ? 0 : index*100/(count-1))+'%';
  const position = (col,row,w,h) => pct(col,w)+' '+pct(row,h);
  const sourceName = r => r.source.split(' · ')[0];
  const cards = [];
  let reel, frame = 0, current, loaded = false, owner = 0, moving = false, busy = false;
  let picked, exportFrame, lastURL;
  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text != null) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }
  function message(text) {
    $('result').textContent = text;
    $('manual').hidden = true;
  }
  // Permalinks never include a visitor's local file path.
  function hash() {
    return '#'+new URLSearchParams({reel: reel.file,frame:String(frame)}).toString();
  }
  function remember() {
    if (location.hash === hash()) return;
    try { history.replaceState(null,'',hash()); } catch { /* Copy still works in a sandbox. */ }
  }
  function selectFromURL() {
    const params = new URLSearchParams(location.hash.slice(1));
    const r = reels.find(v => v.file===params.get('reel')) || reels[0];
    choose(r, params.has('reel') || params.has('frame') ? clamp(params.get('frame'),r.frames-1) : 207);
  }
  function focusViewer() {
    $('screen').focus({preventScroll:true});
    const rect = $('screen').getBoundingClientRect();
    if (rect.top < 0 || rect.top + video.clientHeight + 100 > innerHeight) {
      $('screen').scrollIntoView({block:'start'});
    }
  }
  function expand(on) {
    if (on && moving) seek(frame);
    $('content').classList.toggle('expanded',on);
    $('expand').setAttribute('aria-pressed',String(on));
    $('expand').textContent = on ? 'Back to viewer ↑' : 'Full grid';
    if (on) $('library').scrollIntoView({block:'start'});
    else focusViewer();
  }
  function makeLibrary() {
    const sources = [...new Set(reels.map(sourceName))];
    sources.forEach(s => $('filter').add(new Option(s,s)));
    reels.forEach((r,i) => {
      const group = node('h3',null,'group');
      group.append(node('span',num(i+1)),r.title);
      grid.append(group);
      r.segments.forEach(s => {
        const mid = Math.floor((s.start+s.end)/2), idx = cards.length;
        const button = node('button',null,'scene'), thumb = node('span',null,'tile');
        thumb.style.backgroundSize = (100*columns)+'% '+(100*rows)+'%';
        thumb.style.backgroundPosition = position(idx%columns,Math.floor(idx/columns),columns,rows);
        thumb.append(node('span',s.start+'–'+s.end));
        button.append(thumb,node('b',s.title));
        button.title = s.description;
        button.setAttribute('aria-label',r.title+', '+s.title+', frame '+mid);
        button.addEventListener('click', () => {choose(r,mid); expand(false);});
        grid.append(button);
        const words = [r.source,r.title,r.description,r.file,s.title,s.description].join(' ').toLowerCase();
        cards.push({r,s,button,group,words});
      });
    });
    $('tally').textContent = reels.length+' reels · '+cards.length+' scenes · '+all.toLocaleString('en')+' frames';
    search();
  }
  function search() {
    const terms = $('query').value.toLowerCase().trim().split(/\s+/);
    const filter = $('filter').value;
    const shown = new Set();
    let hits = 0;
    cards.forEach(({button,group,r,words}) => {
      button.hidden = (filter && filter!==sourceName(r)) || !terms.every(t => words.includes(t));
      if (!button.hidden) {shown.add(group); hits++;}
    });
    cards.forEach(({group}) => {group.hidden = !shown.has(group);});
    $('hits').textContent = hits ? hits+(hits===1?' scene':' scenes')+' · '+shown.size+(shown.size===1?' reel':' reels') : 'No matching scenes';
    $('clear').hidden = !$('query').value && !filter;
    grid.scrollTop = 0;
  }
  function makeStrip() {
    const i = reels.indexOf(reel);
    $('strip').replaceChildren();
    for (let j=0; j<6; j++) {
      const n = Math.round((reel.frames-1)*j/5);
      const jump = node('button');
      jump.dataset.number = String(n);
      jump.title = 'Go to frame '+n;
      jump.setAttribute('aria-label',jump.title);
      jump.style.backgroundSize = '600% '+100*reels.length+'%';
      jump.style.backgroundPosition = position(j,i,6,reels.length);
      jump.addEventListener('click', () => seek(n));
      $('strip').append(jump);
    }
  }
  function enable() {
    $('prev').disabled = !loaded || frame===0;
    $('next').disabled = !loaded || frame>=reel.frames-1;
    [range,frameBox,$('play'),$('copy')].forEach(el => {el.disabled = !loaded;});
    $('save').disabled = !loaded || busy;
  }
  function display(n) {
    frame = clamp(n,reel.frames-1);
    if (document.activeElement !== frameBox) frameBox.value = frame;
    range.value = frame;
    range.setAttribute('aria-valuetext','Frame '+frame+' of '+(reel.frames-1));
    range.style.setProperty('--progress',pct(frame,reel.frames));
    Array.from($('strip').children).forEach(b=>b.classList.toggle('near',Number(b.dataset.number)===frame));
    const next = cards.find(c => c.r===reel && frame>=c.s.start && frame<=c.s.end);
    if (current!==next || !current) {
      if (current) current.button.removeAttribute('aria-current');
      current = next;
      if (current) current.button.setAttribute('aria-current','true');
      $('now').textContent = current ? current.s.title : reel.title;
      $('nowDetail').textContent = current ? current.s.description : reel.description;
      $('reelDetail').textContent = current ? reel.title+' · '+reel.description : '';
    }
    enable();
  }
  // Seek inside a frame so fractional times never fall on a previous boundary.
  function stamp(r,n) { return (n+.45)/r.fps; }
  function seek(n,write=true) {
    pause();
    display(n);
    if (loaded) video.currentTime = stamp(reel,frame);
    if (write) remember();
  }
  function choose(r,n) {
    message('');
    if (reel===r && !video.error) {seek(n);return;}
    owner++;
    pause();
    loaded=false;
    busy=false;
    picked=null;
    reel=r;
    $('load').hidden=false;
    $('load').textContent='Opening reel…';
    $('last').textContent='/ '+(r.frames-1);
    frameBox.max=range.max=r.frames-1;
    $('reel').href=r.file;
    $('reel').download=r.file;
    $('reel').title='Download '+r.file;
    $('offline').hidden=!offline;
    $('offline').textContent='Offline export · Choose '+r.file+' when asked to save a PNG. The file stays on your device.';
    video.setAttribute('aria-label','Silent reel · '+r.title);
    $('source').textContent=r.source+' · '+r.fps+' fps';
    makeStrip();
    display(n);
    video.src=r.file;
    video.load();
    remember();
  }
  video.addEventListener('loadedmetadata',()=>{
    const w=video.videoWidth,h=video.videoHeight;
    video.style.aspectRatio=w+' / '+h;
    $('source').textContent=reel.source+' · '+w+' × '+h+' · '+reel.fps+' fps';
    $('save').title='Save a '+w+' × '+h+' PNG';
    video.currentTime=stamp(reel,frame);
  });
  video.addEventListener('loadeddata',()=>{
    loaded=true;
    $('load').hidden=true;
    enable();
  });
  video.addEventListener('error',()=>{
    pause();
    loaded=false;
    enable();
    $('load').hidden=false;
    $('load').textContent='Could not open '+reel.file+'. Check the file is beside motion.html, or choose another reel.';
  });
  function playIcon() {
    $('play').setAttribute('aria-label',moving?'Pause reel':'Play reel');
    $('playmark').setAttribute('d',moving?'M5 3h5v18H5zM14 3h5v18h-5z':'M6 3v18l15-9Z');
  }
  function pause() {
    moving=false;
    video.pause();
    playIcon();
  }
  function tick() {
    if (!moving) return;
    const n=Math.floor(video.currentTime*reel.fps+0.0001);
    if (n!==frame) display(n);
    requestAnimationFrame(tick);
  }
  function toggle() {
    if (!loaded) return;
    if (moving) {seek(frame);return;}
    if (frame===reel.frames-1) seek(0);
    moving=true;
    playIcon();
    const token=owner;
    video.play().then(()=>{
      if(token===owner) tick();
    }).catch(e=>{
      if(token===owner && e.name!=='AbortError'){pause();message('Playback paused. Try the play button again.');}
    });
  }
  video.addEventListener('ended',()=>seek(reel.frames-1));
  video.addEventListener('pause',()=>{if(moving && !video.ended) seek(frame);});
  video.addEventListener('click',toggle);
  $('play').onclick=toggle;
  $('prev').onclick=()=>seek(frame-1);
  $('next').onclick=()=>seek(frame+1);
  range.oninput=()=>seek(range.value,false);
  range.onchange=remember;
  frameBox.onfocus=()=>{if(moving) seek(frame);};
  function setFrame() {
    seek(frameBox.value==='' ? frame : frameBox.value);
    frameBox.value=frame;
  }
  frameBox.onchange=setFrame;
  frameBox.onkeydown=e=>{if(e.key==='Enter') {setFrame();frameBox.select();}};
  document.addEventListener('keydown',e=>{
    if (!loaded || e.ctrlKey || e.metaKey || e.altKey || $('content').classList.contains('expanded')) return;
    if (e.target.matches('input,textarea,select,summary')) return;
    if (e.key==='ArrowLeft' || e.key==='ArrowRight') {
      e.preventDefault();seek(frame+(e.key==='ArrowLeft'?-1:1)*(e.shiftKey?10:1));
    } else if (e.code==='Space' && !e.target.closest('button,a')) {e.preventDefault();toggle();}
  });
  $('query').oninput=search;
  $('filter').onchange=search;
  $('clear').onclick=()=>{$('query').value='';$('filter').value='';search();};
  $('browse').onclick=()=>{$('library').scrollIntoView({block:'start'});$('query').focus({preventScroll:true});};
  $('expand').onclick=()=>expand(!$('content').classList.contains('expanded'));
  document.querySelectorAll('a[href="#screen"]').forEach(a=>{a.onclick=e=>{e.preventDefault();expand(false);};});
  $('copy').onclick=async()=>{
    seek(frame);
    const link=base+hash();
    try {
      await navigator.clipboard.writeText(link);
      message('Public link copied for frame '+frame+'.');
    } catch {
      message('Copy this link to share the frame.');
      $('manual').hidden=false;
      $('manual').value=link;
      $('manual').select();
    }
  };
  window.addEventListener('hashchange',()=>{if(location.hash.includes('reel='))selectFromURL();});

  function eventOnce(el,name) {
    return new Promise((resolve,reject)=>{
      const timer=setTimeout(fail,18000);
      function cleanup(){clearTimeout(timer);el.removeEventListener(name,done);el.removeEventListener('error',fail);}
      function done(){cleanup();resolve();}
      function fail(){cleanup();reject(new Error('The frame could not be decoded.'));}
      el.addEventListener(name,done);
      el.addEventListener('error',fail);
    });
  }
  // Offline, browsers protect local files from canvas export. Use a file
  // explicitly selected by the visitor and an object URL confined to this tab.
  async function save(n) {
    const r=reel, token=owner, tmp=picked ? URL.createObjectURL(picked) : '';
    const media=tmp ? document.createElement('video') : video;
    busy=true;enable();
    message('Preparing frame '+n+'…');
    try {
      if (tmp) {
        media.muted=true;media.playsInline=true;media.preload='auto';
        const ready=eventOnce(media,'loadedmetadata');
        media.src=tmp;
        await ready;
        if (media.videoWidth!==video.videoWidth || media.videoHeight!==video.videoHeight ||
            Math.abs(media.duration-r.frames/r.fps)>1/r.fps) throw new Error('Choose the original '+r.file+'.');
      }
      if (owner!==token) return;
      const ready=eventOnce(media,'seeked');
      media.currentTime=stamp(r,n);
      await ready;
      if (owner!==token) return;
      if (Math.floor(media.currentTime*r.fps)!==n || !media.paused) throw new Error('The frame changed. Pause and save again.');
      const canvas=document.createElement('canvas');
      canvas.width=media.videoWidth;
      canvas.height=media.videoHeight;
      canvas.getContext('2d').drawImage(media,0,0);
      const png=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));
      if (!png) throw new Error('PNG export failed.');
      if (owner!==token) return;
      if (lastURL) URL.revokeObjectURL(lastURL);
      lastURL=URL.createObjectURL(png);
      const a=node('a','Download again');
      a.href=lastURL;
      a.download='cody-'+fileStem(r)+'-'+String(n).padStart(4,'0')+'.png';
      message('Frame '+n+' · '+canvas.width+' × '+canvas.height+' PNG · ');
      $('result').append(a);
      a.click();
    } catch (e) {
      if (owner===token) message(e.name==='SecurityError'?'Your browser needs the original reel. Open the page locally and select the MP4.':e.message);
    } finally {
      if (tmp) {media.removeAttribute('src');media.load();URL.revokeObjectURL(tmp);}
      if (owner===token) {busy=false;enable();}
    }
  }
  $('save').onclick=()=>{
    seek(frame);
    exportFrame=frame;
    if (offline && !picked) {
      $('local').value='';
      $('local').click();
    } else save(frame);
  };
  $('local').onchange=()=>{
    const file=$('local').files[0];
    if (!file) return;
    if(file.name!==reel.file) {message('Select '+reel.file+' for this frame.');return;}
    picked=file;
    $('offline').hidden=true;
    save(exportFrame);
  };
  makeLibrary();
  selectFromURL();
})();
