// Three independent sittings. The same framing controls work on all of them.
(() => {
  const root = document.getElementById('three-ages');
  if (!root) return;
  const ages = [28,45,70];
  const angles = [
    ['front','Front','angle-front','sky-mid','wheel-seventy','Look for blue above the ear on your right. The short stroke under the other eye sometimes breaks in two.'],
    ['left','Left','angle-left','sky-blue','wheel-near','Follow the red from Cody’s left brow to the nose. There’s a separate mark lower down the cheek.'],
    ['right','Right','angle-right','sky-lock','wheel-far','On Cody’s right, the longer lock and the disc move independently. Look for the fine red line on the jaw.'],
    ['back','Back','angle-rear','sky-neck','wheel-nape','From behind, the blue is on your left. Look for the longer white lock on your right.']
  ];
  const el = (tag, parent, text) => {
    const node = document.createElement(tag);
    if (text) node.textContent=text;
    parent.append(node);
    return node;
  };
  const h = el('h2',root,'Cody at 28, 45 and 70');
  h.id='seventeen-years';
  root.setAttribute('aria-labelledby',h.id);
  root.setAttribute('role','region');
  const bar=el('div',root);
  bar.setAttribute('role','group');
  bar.setAttribute('aria-label','Choose an angle');
  bar.className='turn-bar';
  const row=el('div',root);
  row.className='turn-row';
  const cards = ages.map(age=>{
    const fig=el('figure',row);
    const link=el('a',fig);
    link.className='turn-photo';
    const img=el('img',link);
    img.width=1024;
    img.height=1536;
    img.loading='lazy';
    const caption=el('figcaption',fig);
    el('strong',caption,String(age));
    const save=el('a',caption,'Save');
    return {img,link,save,age};
  });
  const closeups=el('div',root);
  closeups.className='turn-bar turn-detail';
  closeups.setAttribute('role','group');
  closeups.setAttribute('aria-label','Compare details');
  const note=el('p',root);
  note.setAttribute('role','status');
  const footer=el('small',root,'Select any portrait to open it at full resolution. Each sitting is separately generated. Framing and brushwork vary.');
  const links=el('p',root);
  for(const [i,name] of ['Studio','Bird fare','Freewheel'].entries()){
    if(i) links.append(' · ');
    el('a',links,name).href=['angles.html','BIRD.html','FREEWHEEL.html#age-front'][i];
  }
  const controls=(parent,names,onpick)=>names.map((name,i)=>{
    const b=el('button',parent,name);
    b.type='button';
    b.addEventListener('click',()=>onpick(i));
    b.addEventListener('keydown',e=>{
      if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;
      e.preventDefault();
      const j=e.key==='Home'?0:e.key==='End'?names.length-1:(i+(e.key==='ArrowLeft'?-1:1)+names.length)%names.length;
      parent.children[j].focus();
      onpick(j);
    });
    return b;
  });
  const mark=(buttons,index)=>buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===index)));
  const details=['Portrait','Hair','Eye line','Jaw'];
  const presets=controls(closeups,details,selectDetail);
  const buttons=controls(bar,angles.map(a=>a[1]),i=>select(i,true));
  let selected=0,detail=0;
  function selectDetail(i) {
    detail=i;
    mark(presets,i);
    const [name]=angles[selected];
    const x=name==='right'?66:name==='left'?34:50;
    row.style.setProperty('--turn-zoom',i===0?'1':'1.85');
    row.style.setProperty('--turn-focus',(i===2?x:50)+'% '+[50,8,39,76][i]+'%');
  }
  function select(i,update) {
    selected=i;
    const a=angles[i];
    mark(buttons,i);
    presets[2].textContent=i===3?'Ears':'Eye line';
    presets[3].textContent=i===3?'Nape':'Jaw';
    cards.forEach(({img,link,save,age},j)=>{
      const src=a[j+2]+'.webp';
      const alt='Cody at '+age+' · '+a[1].toLowerCase()+' view';
      img.alt=alt;
      img.src=src;
      link.href=src;
      save.download=src;
      save.href=src;
      save.setAttribute('aria-label','Save '+alt);
    });
    note.textContent=a[5];
    selectDetail(detail);
    const hash='#view-'+a[0];
    if (update && location.hash!==hash){
      try{history.replaceState(null,'',hash);}catch{location.hash=hash;}
    }
  }
  function follow(){
    const i=angles.findIndex(a=>location.hash==='#view-'+a[0]);
    if(i>=0){select(i,false);root.scrollIntoView({block:'start'});}
  }
  select(0,false);
  follow();
  window.addEventListener('hashchange',follow);
})();
