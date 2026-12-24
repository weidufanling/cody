'use strict';
const $=s=>document.getElementById(s);
const gallery=JSON.parse($('data').textContent);
const find=file=>gallery.find(g=>g.file===file);
const places=[
 ['Windows','laugh.jpg','“That’s my chip.”','Four screens have stopped at ninety-six per cent.','Cody puts both coffees on the floor so the stranger can see the reply.'],
 ['Diner','eighty-three.png','“I know you’re about to tell one.”','A little brass dial on the diner table chooses a birthday.','Cody turns the dial to eighty-three and tries to keep a straight face.'],
 ['Coat Check','cloakroom.png','“How will you know it’s me?”','An evening cloakroom accepts faces on numbered hooks.','Cody offers a red thumbprint to an empty hanger. The hanger swings back.'],
 ['Doors','doors-at-dawn.png','“I wanted a Tuesday.”','A field of doors stands in wet grass at dawn.','Cody tests the last key. A pair of boots sticks out under the next door.'],
 ['Jam Room','three-hands.png','“Didn’t know if knocking was allowed.”','A mixing desk catches a shaft of light from a high window.','Cody slides a key across the desk. Three hands reach for it at once.']
];
places.forEach(([name,file,line],i)=>{
 const b=document.createElement('button');
 b.textContent=name;b.setAttribute('aria-pressed',i===0);
 b.onclick=()=>{
  for(const item of $('places').children)item.setAttribute('aria-pressed',item===b);
  $('placeImg').src=file;$('placeImg').alt=find(file).alt;
  $('line').textContent=line;$('placeLabel').textContent=$('location').options[i].text+' · 0'+(i+1)+' of 05';
 };$('places').append(b);
});
let category='All',limit=12,items=[],n=0;
function draw(){
 const words=$('search').value.trim().toLowerCase().split(/\s+/);
 items=gallery.filter(g=>(category==='All'||category===g.category)&&words.every(w=>Object.values(g).join(' ').toLowerCase().includes(w)));
 $('count').textContent=items.length?Math.min(limit,items.length)+' of '+items.length+' pictures':'No match. Try another word or choose All.';
 $('photos').replaceChildren();
 items.slice(0,limit).forEach((p,i)=>{
  const b=document.createElement('button'),image=new Image(),title=document.createElement('span'),small=document.createElement('small');
  image.alt=p.alt;image.loading='lazy';
  image.src=previews[p.file]||p.file;
  title.textContent=p.title;small.textContent=p.category;b.className='tile';
  b.append(image,title,small);b.onclick=()=>openPic(i);$('photos').append(b)
 });
 $('more').hidden=limit>=items.length;
}
function openPic(index){
 n=(index+items.length)%items.length;
 const p=items[n];$('name').textContent=p.title;$('large').src=p.file;$('large').alt=p.alt;
 $('ref').textContent=p.source;$('detail').textContent=p.line||p.alt;
 $('readbook').hidden=p.category!=='Stories';
 if(p.category==='Stories')$('readbook').href='books.html#'+p.file.split('.')[0];
 else $('readbook').removeAttribute('href');$('download').href=p.file;$('share').textContent='Copy link';
 $('prev').hidden=$('next').hidden=items.length<2;
 if(!$('viewer').open)$('viewer').showModal();
 history.replaceState(null,'','#picture='+p.file)
}
$('viewer').onclose=()=>{if(!$('viewer').open&&location.hash.startsWith('#picture='))history.replaceState(null,'','#gallery')};
$('viewer').onkeydown=e=>{if(e.key==='ArrowRight')openPic(n+1);if(e.key==='ArrowLeft')openPic(n-1)};
$('close').onclick=()=>$('viewer').close();$('next').onclick=()=>openPic(n+1);$('prev').onclick=()=>openPic(n-1);
$('share').onclick=async()=>{const u='https://weidu-cody.gzed9.chatgpt.site/#picture='+items[n].file;try{await navigator.clipboard.writeText(u);$('share').textContent='Link copied'}catch{prompt('Copy this public link',u)}};
document.querySelectorAll('.filters button').forEach(b=>b.onclick=()=>{
 document.querySelectorAll('.filters button').forEach(k=>k.setAttribute('aria-pressed',k===b));
 category=b.textContent;limit=12;draw()
});
$('more').onclick=()=>{limit+=12;draw()};
$('search').oninput=()=>{limit=12;draw()};
const styles=['Photographic, soft practical light and visible film grain.','Use navy, ochre and red ink with carved shadows.','Handmade timber, cloth fibres and shallow morning light.','Lock focus. Let a passing object cover the cut between two takes.','Paint the edges in warm amber over a cool ground.'];
const faces=['Cody, an androgynous adult in the late twenties. Platinum fringe on the right, icy blue at the left temple. Broken red paint over the left eye and silver drops.','Cody at eighty-three. Fine white hair with blue at one temple, worn jacket, silver drops and the same uneven red paint.','Give Cody a different adult face. Keep one small act of kindness that will give the game away.','Keep Cody’s face out of view. Let a gesture give away who it is.'];
const frames=['Come close enough to see the decision.','Shoot wide enough to see who else it affects.','Stay on the hands and the object between them.'];
function brief(){
 const i=$('location').selectedIndex,f=$('face').selectedIndex;
 const part=places[i], file=f===1?'eighty-three.png':part[1];
 $('sheet').src=previews[file]||file;$('sheet').alt=find(file).alt;
 $('brief').textContent=[part[3],faces[f],$('duo').checked?'Claudia is an adult with a dark bob, a clay streak on her right and a star clip on her left.':'',$('action').value.trim()||part[4],frames[$('framing').selectedIndex],styles[$('style').selectedIndex],'Allow two taps and leave space for an answer.'].filter(Boolean).join(' ');
 $('refs').replaceChildren();
 for(const name of new Set([part[1],f===0?'hood.png':f===1?'eighty-three.png':'tap.jpg'])){
  const a=document.createElement('a');a.href=name;a.textContent=find(name).title+'';$('refs').append(a)}
 $('copied').textContent='';
}
$('location').onchange=()=>{$('action').value=places[$('location').selectedIndex][4];brief()};
document.querySelectorAll('.form select,.form input,.form textarea').forEach(el=>el.oninput=brief);
$('idea').onclick=()=>{const i=($('location').selectedIndex+1)%places.length;$('location').selectedIndex=i;$('style').selectedIndex=[3,0,4,2,1][i];$('face').selectedIndex=[0,1,2,0,3][i];$('location').onchange()};
const draft=()=>[$('brief').textContent,'',...Array.from($('refs').children,a=>'https://weidu-cody.gzed9.chatgpt.site/'+a.getAttribute('href')),'Cody by Silicon Chimp.'+($('duo').checked?' Claudia by anabology (claudia.gallery).':''),'https://weidu-cody.gzed9.chatgpt.site/CREDITS.html'].join('\n');
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText(draft());$('copied').textContent='Brief copied.'}catch{$('copied').textContent='Copy unavailable here. Use Save text to keep your brief.'}};
$('save').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([draft()],{type:'text/plain'}));a.download='Cody-scene.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)};
draw();brief();
function pictureFromURL(){
 const file=gallery.find(g=>location.hash==='#picture='+g.file);
 if(!file){if($('viewer').open)$('viewer').close();return}
 $('search').value='';
 document.querySelector('.filters button').click();
 openPic(items.indexOf(file));
}
if(location.protocol==='file:'){
 $('download').removeAttribute('download');
 $('download').target='_blank';
 $('download').rel='noopener';
 $('download').textContent='Full size';
}
window.addEventListener('hashchange',pictureFromURL);
pictureFromURL();
