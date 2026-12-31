// Use independent photographs. Each setting has a shareable fragment.
(() => {
  const data=[
    ['front','whole-front','tall','front','mid','Face on, the blue temple is on your right. Look at where the shoulders end under each layer.'],
    ['left','whole-left','port','left','blue','Cody faces left. Check the blue crop above the ear, the length of the chin and the stance over the boots.'],
    ['back','whole-rear','away','rear','neck','From behind, the blue is on your left. Follow the longer lock on the right to the hood or wool collar.'],
    ['right','whole-right','starboard','right','lock','Cody faces right. Look for a short brushstroke under the eye and a pale lock that reaches the jaw.']
  ];
  const controls=['direction','framing'].map(id=>Array.from(document.getElementById(id).children));
  const figures=document.querySelectorAll('figure');
  const state=[0,0];
  function render(write){
    const [d,f]=state;
    const r=data[d];
    const urls=['angle-'+r[1+f*2]+'.webp',(f?'sky-':'move-')+r[2+f*2]+'.webp'];
    controls.forEach((group,g)=>group.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===state[g]))));
    figures.forEach((fig,i)=>{
      const [zoom,save]=fig.querySelectorAll('a');
      const img=fig.querySelector('img');
      const label='Cody at '+(i?45:28)+', '+r[0]+', '+(f?'head and shoulders':'full length');
      img.src=zoom.href=save.href=save.download=urls[i];
      img.alt=label;
      save.setAttribute('aria-label','Save '+label);
    });
    document.getElementById('cue').textContent=r[5];
    const hash='#'+r[0]+(f?'-face':'');
    if(write&&location.hash!==hash){
      try{history.replaceState(null,'',hash)}catch{location.hash=hash}
    }
  }
  controls.forEach((group,g)=>group.forEach((button,i)=>{
    button.addEventListener('click',()=>{state[g]=i;render(true)});
    button.addEventListener('keydown',e=>{
      const n=group.length;
      const dest={ArrowRight:(i+1)%n,ArrowLeft:(i+n-1)%n,Home:0,End:n-1};
      if(!Object.hasOwn(dest,e.key))return;
      e.preventDefault();
      group[dest[e.key]].focus();
      group[dest[e.key]].click();
    });
  }));
  function route(){
    const match=location.hash.match(/^#(front|left|back|right)(-face)?$/);
    state[0]=match?data.findIndex(r=>r[0]===match[1]):0;
    state[1]=Number(Boolean(match&&match[2]));
    render(false);
  }
  window.addEventListener('hashchange',route);
  route();
})();
