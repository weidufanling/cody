'use strict';
const $=s=>document.getElementById(s);
const gallery=JSON.parse($('data').textContent);
const byFile=new Map(gallery.map(pic=>[pic.file,pic]));
const find=file=>byFile.get(file);
const places=[
 ['Windows','laugh.jpg','“That’s my chip.”','Four screens have stopped at ninety-six per cent.','Cody puts both coffees on the floor so the stranger can see the reply.'],
 ['Diner','eighty-three.png','“I know you’re about to tell one.”','A little brass dial on the diner table chooses a birthday.','Cody turns the dial one year at a time and tries to keep a straight face.'],
 ['Coat Check','cloakroom.png','“How will you know it’s me?”','An evening cloakroom accepts faces on numbered hooks.','Cody offers a red thumbprint to an empty hanger. The hanger swings back.'],
 ['Doors','doors-at-dawn.png','“I wanted a Tuesday.”','A field of doors stands in wet grass at dawn.','Cody tests the last key. A pair of boots sticks out under the next door.'],
 ['Jam Room','three-hands.png','“Didn’t know if knocking was allowed.”','A mixing desk catches a shaft of light from a high window.','Cody slides a key across the desk. Three hands reach for it at once.']
];
places.forEach(([name,file,line],i)=>{
 const b=document.createElement('button');
 b.textContent=name;b.setAttribute('aria-pressed',i===0);
 b.onclick=()=>{
  for(const item of $('places').children)item.setAttribute('aria-pressed',item===b);
  smallPicture($('placeImg'),file);$('placeImg').alt=find(file).alt;
  $('line').textContent=line;$('placeLabel').textContent=$('location').options[i].text+' · 0'+(i+1)+' of 05';
 };$('places').append(b);
});
// Build a search index once. Loading more pictures leaves existing tiles in place.
const pageSize=12;
const wordsForSearch=s=>s.toLowerCase().replace(/[’']/g,'').replace(/[-_.]/g,' ');
const textIndex=gallery.map(p=>wordsForSearch(Object.values(p).join(' ')));
const filters=Array.from(document.querySelectorAll('#gallery .filters button'));
const photos=$('photos'),viewer=$('viewer'),storageKey='weidufanling.cody.favourites.v1';
const favourites=new Set();
let persistent=true;
try {
 // Older copies used a different studio prefix. Keep their favourites intact.
 const current=localStorage.getItem(storageKey);
 const previous=current===null && Object.keys(localStorage).find(key=>key.endsWith('.cody.favourites.v1'));
 const saved=JSON.parse(current??(previous?localStorage.getItem(previous):null)??'[]');
 if(Array.isArray(saved))for(const file of saved)if(byFile.has(file))favourites.add(file);
 if(previous && favourites.size)localStorage.setItem(storageKey,JSON.stringify([...favourites]));
} catch {persistent=false}
let filter=filters[0],items=[],n=0,refreshFavourites=false,fromLink=false;
const onlyFavourites=()=>filter===$('favourites');
const favouriteNote=()=>persistent?'Favourites stay in this browser.':'Storage unavailable. Favourites last until you close or reload this page.';
function collectionStatus(){
 $('total').textContent=favourites.size;
 $('favourite-note').hidden=!onlyFavourites()&&persistent;
 $('favourite-note').textContent=favouriteNote();
 $('reset').hidden=filter===filters[0]&&!$('search').value;
 const matches=items.length;
 $('count').textContent=matches
  ? photos.childElementCount+' of '+matches+(matches===1?' picture':' pictures')
  : onlyFavourites()&&!favourites.size?'Tap a heart on a picture to keep it here.':'No matches. Try another word or clear the filters.';
 $('more').hidden=photos.childElementCount>=matches;
}
function mark(button,p){
 const chosen=favourites.has(p.file);
 button.setAttribute('aria-pressed',chosen);
 button.setAttribute('aria-label','Favourite · '+p.title);
 button.title=chosen?'Remove from favourites':'Add to favourites';
}
function toggleFavourite(i){
 const p=items[i],file=p.file;
 if(favourites.has(file))favourites.delete(file);
 else favourites.add(file);
 try {localStorage.setItem(storageKey,JSON.stringify([...favourites]));persistent=true}
 catch {persistent=false}
 if(viewer.open){
  mark($('keep'),p);
  $('viewer-note').textContent=(favourites.has(file)?'Added to favourites. ':'Removed from favourites. ')+favouriteNote();
 }
 // Keep the viewer order stable while flipping through a collection.
 if(onlyFavourites()){
  if(!viewer.open)return refreshList(i);
  refreshFavourites=true;
 }
 const card=photos.children[i];
 if(card)mark(card.lastElementChild,p);
 collectionStatus();
}
function refreshList(i){
 const shown=photos.childElementCount;
 draw(shown);
 const card=photos.children[Math.min(i,photos.childElementCount-1)];
 (card?card.lastElementChild:$('reset')).focus();
}
function appendCards(amount){
 const first=photos.childElementCount;
 const batch=document.createDocumentFragment();
 for(let i=first;i<Math.min(items.length,first+amount);i++){
  const p=items[i],card=document.createElement('div');
  const b=document.createElement('button'),image=new Image(),title=document.createElement('span'),small=document.createElement('small');
  card.className='picture';
  b.className='tile';b.setAttribute('aria-haspopup','dialog');
  image.alt=p.alt;image.loading='lazy';image.decoding='async';
  image.setAttribute("data-photo",p.file);
  smallPicture(image,p.file);
  title.textContent=p.title;
  small.textContent=p.category==='Stories'?p.source.split(' · ')[0]:p.category;
  b.append(image,title,small);b.onclick=()=>openPic(i);
  const heart=document.createElement('button');
  heart.className='collect';heart.append($('heart').content.cloneNode(true));
  mark(heart,p);heart.onclick=()=>toggleFavourite(i);
  card.append(b,heart);batch.append(card);
 }
 photos.append(batch);collectionStatus();
}
function draw(amount=pageSize){
 const words=wordsForSearch($('search').value).trim().split(/\s+/).filter(Boolean);
 const all=filter===filters[0],saved=onlyFavourites(),category=filter.textContent;
 items=gallery.filter((p,i)=>(all||(saved?favourites.has(p.file):p.category===category))&&words.every(w=>textIndex[i].includes(w)));
 photos.replaceChildren();appendCards(amount);
}
function choose(button){
 filter=button;
 for(const b of filters)b.setAttribute('aria-pressed',b===filter);
 draw();
}
const collections=filters.filter(b=>b.id && b.id!=='favourites');
const namedFilter=()=>collections.find(b=>'#'+b.id===location.hash);
const collectionFor=p=>collections.find(b=>b.textContent.trim()===p.category);
for(const b of filters)b.onclick=()=>{
 choose(b);
 if(collections.includes(b))setHash('#'+b.id);
 else if(namedFilter())setHash('#gallery');
};
$('reset').onclick=()=>{if(namedFilter())setHash('#gallery');$('search').value='';choose(filters[0]);$('search').focus()};
$('search').oninput=()=>draw();
$('more').onclick=()=>{
 const first=photos.childElementCount;
 appendCards(pageSize);
 photos.children[first]?.firstElementChild.focus();
};
$('keep').append($('heart').content.cloneNode(true));
$('keep').onclick=()=>toggleFavourite(n);
function setHash(hash){
 if(location.hash!==hash)try {history.replaceState(null,'',hash)}catch{location.hash=hash}
}
function openPic(index){
 if(!items.length)return;
 n=(index+items.length)%items.length;
 const p=items[n],story=p.category==='Stories';
 $('name').textContent=p.title;
 $('large').alt=p.alt;$('large').src=p.file;
 $('original').href=p.file;$('original').setAttribute('aria-label','Open full size in a new tab · '+p.title);
 $('ref').textContent=p.source;$('detail').textContent=p.line||p.alt;
 const studio=p.category==='Studio',after=!!collectionFor(p);
 $('readbook').hidden=!story&&!studio&&!after;
 $('readbook').textContent=studio?'Compare in studio':after?'Photo & prompt':'Story & prompt';
 if(story)$('readbook').href='books.html#'+p.file.replace(/\.webp$/,'');
 else if(after)$('readbook').href=collectionFor(p).id.toUpperCase()+'.html#'+p.file.slice(0,-5);
 else if(studio)$('readbook').href='angles.html#'+p.file.slice(6,-5);
 else $('readbook').removeAttribute('href');
 $('download').href=p.file;
 mark($('keep'),p);
 $('share').textContent='Copy link';$('manual-link').hidden=true;$('viewer-note').textContent='';
 $('position').textContent=(n+1)+' of '+items.length;
 $('prev').hidden=$('next').hidden=items.length<2;
 if(!viewer.open)viewer.showModal();
 setHash('#picture='+p.file);
}
viewer.onclose=()=>{
 if(viewer.open)return;
 if(location.hash.startsWith('#picture='))setHash(collections.includes(filter)?'#'+filter.id:'#gallery');
 if(refreshFavourites){refreshFavourites=false;refreshList(n)}
 if(fromLink&&(namedFilter()||location.hash==='#gallery'))$('gallery').scrollIntoView();
 fromLink=false;
};
viewer.onkeydown=e=>{
 if(e.altKey||e.ctrlKey||e.metaKey||e.target===$('manual-link'))return;
 if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
  e.preventDefault();openPic(n+(e.key==='ArrowRight'?1:-1));
 }
};
$('close').onclick=()=>viewer.close();
$('next').onclick=()=>openPic(n+1);$('prev').onclick=()=>openPic(n-1);
$('share').onclick=async()=>{
 const current=items[n],u='https://weidu-cody.gzed9.chatgpt.site/#picture='+current.file;
 try {
  await navigator.clipboard.writeText(u);
  if(items[n]===current)$('share').textContent='Link copied';
 } catch {
  if(items[n]!==current||!viewer.open)return;
  const input=$('manual-link');
  input.value=u;input.hidden=false;input.focus();input.select();
  $('viewer-note').textContent='Copy the selected link.';
 }
};
const styles=['Photographic, soft practical light and visible film grain.','Use navy, ochre and red ink with carved shadows.','Handmade timber, cloth fibres and shallow morning light.','Lock focus. Let a passing object cover the cut between two takes.','Paint the edges in warm amber over a cool ground.'];
const variants={
 '83':'Cody at eighty-three. Fine white hair with blue at one temple, worn jacket, silver drops and the same uneven red paint.',
 new:'Give Cody a different adult face. Keep one small act of kindness that will give the game away.',
 hidden:'Keep Cody’s face out of view. Let a gesture give away who it is.'
};
const frames=['Come close enough to see the decision.','Shoot wide enough to see who else it affects.','Stay on the hands and the object between them.'];
function brief(){
 const part=places[$('location').selectedIndex], age=$('face').value;
 const framing=$('framing').selectedIndex, action=$('action').value.trim()||part[4];
 const view=studioAngle($('shot-angle').value,action), sitting=STUDIO_SHOTS[age];
 const face=sitting ? 'Cody is an androgynous adult aged '+age+'. '+sitting.identity+
  ' Blue at the left temple, longer pale lock on the right. Broken red paint over the left eye and a separate cheek slash. Short brush mark under the right eye. Silver discs inside thin hoops.' : variants[age];
 const refs=studioRefs(age,view,framing===1?'wide':'close',action);
 if (framing===2 && age==='28') refs.unshift('angle-cuff.webp');
 if (!refs.length) refs.push(age==='83'?'eighty-three.png':'tap.jpg');
 const sheet=$('sheet');
 smallPicture(sheet,refs[0]);sheet.alt=find(refs[0]).alt;
 sheet.style.objectFit='contain';sheet.style.aspectRatio='3/2';
 $('brief').textContent=[part[3],face,$('duo').checked?'Claudia is an adult with a dark bob, a clay streak on her right and a star clip on her left.':'',
  view!=='front'||$('shot-angle').value!=='auto'?ANGLE_LABELS[view]+'.':'',
  action,frames[framing],styles[$('style').selectedIndex],'Allow two taps and leave space for an answer.'].filter(Boolean).join(' ');
 $('refs').replaceChildren();
 if (sitting) {
  const note=document.createElement('p');
  note.textContent='References at '+age+' · '+ANGLE_LABELS[view]+'. '+(age==='70'&&framing===1?
   'Use the portrait for the face and the location shot for scale.':'Start with the nearest angle. Keep the same wardrobe across shots.');
  $('refs').append(note);
 }
 for(const name of new Set(refs)){
  const a=document.createElement('a');a.href=name;a.textContent=find(name).title;$('refs').append(a)}
 $('copied').textContent='';
}
$('location').onchange=()=>{$('action').value=places[$('location').selectedIndex][4];brief()};
document.querySelectorAll('.form select,.form input,.form textarea').forEach(el=>el.oninput=brief);
$('idea').onclick=()=>{const i=($('location').selectedIndex+1)%places.length;$('location').selectedIndex=i;$('style').selectedIndex=[3,0,4,2,1][i];$('face').selectedIndex=[0,1,2,4,5][i];$('shot-angle').value='auto';$('location').onchange()};
const draft=()=>[$('brief').textContent,'',...Array.from($('refs').querySelectorAll('a'),a=>'https://weidu-cody.gzed9.chatgpt.site/'+a.getAttribute('href')),'Cody by Weidu Fanling.'+($('duo').checked?' Claudia by anabology (claudia.gallery).':''),'https://weidu-cody.gzed9.chatgpt.site/CREDITS.html'].join('\n');
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText(draft());$('copied').textContent='Brief copied.'}catch{$('copied').textContent='Copy unavailable here. Use Save text to keep your brief.'}};
$('save').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([draft()],{type:'text/plain'}));a.download='Cody-scene.txt';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)};
brief();
function pictureFromURL(){
 if(namedFilter()){
  if(viewer.open)viewer.close();
  $('search').value='';
  choose(namedFilter());
  $('gallery').scrollIntoView();
  return;
 }
 const p=location.hash.startsWith('#picture=')&&find(location.hash.slice(9));
 if(!p){
  if(viewer.open)viewer.close();
  if(location.hash==='#gallery'&&collections.includes(filter)){
   $('search').value='';
   choose(filters[0]);
  }
  return;
 }
 if(viewer.open&&items[n]===p)return;
 $('search').value='';
 choose(collectionFor(p)||filters[0]);
 fromLink=true;
 openPic(items.indexOf(p));
}
if(location.protocol==='file:'){
 $('download').removeAttribute('download');
 $('download').target='_blank';
 $('download').rel='noopener';
 $('download').textContent='Full size';
}
window.addEventListener('hashchange',pictureFromURL);
pictureFromURL();
if(!viewer.open)draw();
