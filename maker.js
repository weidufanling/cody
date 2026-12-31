/* Cody Studio · No upload service. The AudioContext is the playback clock. */
'use strict';
const $ = id => document.getElementById(id);
const ambient=document.createElement("canvas");ambient.width=18;ambient.height=32;
const canvas=$('monitor'), ctx=canvas.getContext('2d',{alpha:false});
const clamp=(v,a,b)=>Math.max(a,Math.min(v,b)), snap=x=>Math.round(x*1000)/1000;
const fmt=t=>Math.floor(t/60)+':'+String(Math.floor(t)%60).padStart(2,'0')+'.'+Math.floor(t*10+.001)%10;
const demo = [
 [0,4,.35,'A question'],[2.875,13,2.6,'The glimmer'],[4.75,12,.1,'An offer'],
 [8,5,0,'Through the door'],[10,1,5.05,'Find the light'],[12,2,1.15,'Run'],
 [14,2,5.22,'The leap'],[16,9,.2,'The handoff'],[20,10,2.6,'The joke lands']
];
const casts={
 signal:[4,13,12,5,1,2,9,11,7,13,8,10],
 city:[0,1,4,2,6,7,5,1,2,4],
 night:[6,7,4,5,8,7,5,4],
 table:[13,8,10,11,12,5,9,4,13,8,10]
};
const names=['The red arrives','Through the arch','Crossing','Reunion','The glance','Smoke','Coffee','Neon','The booth','Headphones','The joke','White city','The key','Claudia'];
const baseOffsets=[3.65,.8,1.1,3,.35,.1,1.5,1.1,1,0,1,.7,.1,1.2];
let duration=24, position=0, selected=0, track='signal.mp3', song=null, music=null, ac, node, zero, playing=false;
let cuts=[], cues=[], peaks=demoWave, undo=null, tall=false, exporting=false, loading=false;
let bpm=120, phase=0, rhythm=[], strength=[], frameTask=0, ticket=0, recording, capture, downloadURL, active=null;
const localTakes=[], videos=new Map(), memo=new Map();
const all=()=>reels.concat(localTakes);
const media=s=>all()[s.src];
function shot(start,src,offset=0,idea=''){
 return {start:snap(start),src,offset,idea,caption:'',anchor:src===1 ? .04 : .5,fit:[2,3,9,10,11,12].includes(src)};
}
const end=i=>cuts[i+1]?.start??duration;
const span=i=>end(i)-cuts[i].start;
function idx(t){
 let a=0,b=cuts.length;
 while(b-a>1){const m=(a+b)>>1;if(cuts[m].start<=t)a=m;else b=m}
 return a;
}
function bounds(i){
 const s=cuts[i],d=media(s).duration;
 const maxIn=Math.max(0,d-Math.min(span(i),d));
 const rate=media(s).own?1:Math.max(.25,Math.min(s.speed||1,(d-s.offset)/span(i)));
 return {rate,maxIn};
}
function say(s){$('message').textContent=s}
function fail(e){say(e?.message||'Unable to read this file. Try a different format.')}
function enableEdit(){
 const busy=loading||exporting;
 for(const el of document.querySelectorAll('main button,main input,main select')){
  if(el.id!=='cancel')el.disabled=busy;
 }
 $('undo').disabled=!undo||busy;
 $('begin').disabled=selected===0||busy;
 $('cancel').hidden=!exporting;
}
function busy(flag){loading=flag;enableEdit()}
function control(){
 $('start').hidden=playing||exporting||position>.01;
 $('play').setAttribute('aria-label',playing?'Pause':'Play');
 $('play').querySelector('path').setAttribute('d',playing?'M5 4h5v16H5ZM14 4h5v16h-5Z':'M6 3v18l15-9Z')
}
function pane(single){
 for(const [id,on] of [['mix',!single],['clip',single]]){
  $(id).setAttribute('aria-pressed',on);$(id+'pane').hidden=!on
 }
}
function summary(){
 $('project').textContent=$('title').value.trim()||track;
 $('count').textContent=cuts.length+' '+(cuts.length===1?'shot':'shots');
 $('tune').textContent=(song?'Local audio':'Original instrumental')+' · '+bpm+' BPM';
 $('time').max=duration;$('length').textContent=fmt(duration);
}
function inspector(){
 const s=cuts[selected],m=media(s),d=span(selected);
 $('which').textContent='Shot '+(selected+1)+' · '+d.toFixed(2)+' s';
 $('source').value=s.src;$('caption').value=s.caption;$('framing').value=s.fit?'fit':'fill';$('pan').value=s.anchor*100;
 $('begin').disabled=selected===0||exporting||loading;
 $('begin').value=s.start;$('begin').min=selected?snap(cuts[selected-1].start+.25):0;$('begin').max=snap(end(selected)-.25);
 $('trim').max=snap(Math.max(0,m.duration-(m.own?d:.25)));$('trim').value=s.offset;
 $('shotnote').textContent=m.own?'Your take · silent picture over your song.':(s.idea||m.title)+' · '+(bounds(selected).rate<.999?'Slow motion':'Normal speed');
}
function clock(){
 $('clock').textContent=fmt(position);$('time').value=position;
 const p=position/duration*railWidth();
 $('needle').style.transform='translateX('+p+'px)';
 const r=$('rail');
 if(playing&&(p-r.scrollLeft>r.clientWidth-5||p<r.scrollLeft))r.scrollLeft=Math.max(0,p-30);
}
function select(i){
 if(i!==selected){
  $('shots').children[selected]?.setAttribute('aria-pressed',false);
  selected=i;
  $('shots').children[selected]?.setAttribute('aria-pressed',true);
  inspector();
 }
}
function railWidth(){return Math.max($('rail').clientWidth,Math.min(100000,cuts.length*76))}
function sizeRail(){
 const width=railWidth(), wave=$('wave'), c=wave.getContext('2d');
 wave.width=Math.min(width,10000);wave.height=74;wave.style.width=width+'px';
 $('shots').style.width=width+'px';
 c.fillStyle='#80bab3';
 for(let j=0;j<wave.width;j+=3){
  const start=Math.floor(j/wave.width*peaks.length),n=Math.max(start+1,Math.floor((j+3)/wave.width*peaks.length));
  let v=0;for(let k=start;k<Math.min(n,peaks.length);k++)v=Math.max(v,peaks[k]);
  const h=Math.max(2,Math.sqrt(v/100)*69);c.fillRect(j,(74-h)/2,2,h);
 }
 c.fillStyle='#fff8';for(const s of cuts)c.fillRect(s.start/duration*wave.width,0,1,74);
 clock()
}
function timeline(){
 summary();
 $('source').replaceChildren(...all().map((m,i)=>new Option(m.own?m.file:names[i],String(i))));
 $('shots').replaceChildren(...cuts.map((s,i)=>{
  const el=document.createElement('button'),label=document.createElement('small'),m=media(s);
  el.style.flex=span(i)+' 1 0%';el.style.boxSizing='border-box';
  if(!m.own)el.style.backgroundImage='url('+m.pic+')';
  const title='Shot '+(i+1)+' · '+(s.idea||m.title)+' · '+fmt(s.start);
  el.title=title;el.setAttribute('aria-label',title);el.setAttribute('aria-pressed',i===selected);
  el.onclick=()=>{if(loading||exporting)return;pane(true);seek(s.start)};
  label.textContent=i+1;el.append(label);return el;
 }));
 sizeRail();inspector();enableEdit();control();
}
function layout(vertical){
 tall=vertical;canvas.width=tall?720:1280;canvas.height=tall?1280:720;
 $('wide').setAttribute('aria-pressed',!tall);$('tall').setAttribute('aria-pressed',tall);
 canvas.parentElement.classList.toggle('portrait',tall);
}
function saveBefore(){
 undo={cuts:cuts.map(s=>({...s})),cues:cues.map(c=>({...c})),bpm,phase,position};$('undo').disabled=false
}
function revoke(){
 if(downloadURL)URL.revokeObjectURL(downloadURL);downloadURL=null;$('result').hidden=true;
}
const sources=new Map();
function clipURL(m){
 if(m.own)return Promise.resolve(m.url);
 if(!sources.has(m.file)){
  const load=fetch(m.file).then(r=>{
   if(!r.ok)throw Error('Could not load '+m.file+'. Check your connection.');
   return r.blob();
  }).then(blob=>URL.createObjectURL(new Blob([blob],{type:'video/mp4'})));
  sources.set(m.file,load.catch(e=>{sources.delete(m.file);throw e}));
 }
 return sources.get(m.file)
}
function resetMedia(){
 for(const v of videos.values()){v.pause();v.removeAttribute('src');v.load()}
 videos.clear();memo.clear();active=null
}
function clearTakes(){for(const m of localTakes)URL.revokeObjectURL(m.url);localTakes.length=0}
function resetDemo(){
 stop();resetMedia();clearTakes();revoke();
 song=music=undo=null;track='signal.mp3';bpm=120;duration=24;peaks=demoWave;phase=0;rhythm=[];strength=[];position=selected=0;cues=[];
 $('title').value='Signal';$('tempo').value=120;$('pace').value='auto';$('world').value='signal';
 layout(false);pane(false);cuts=demo.map(a=>shot(...a));$('poster').hidden=false;timeline();
 say('Play Signal, or drop an audio file here. Your files stay on this device.');
}
function context(){
 if(!ac)ac=new AudioContext();
 return ac
}
async function readAudio(file){
 const bytes=file?await file.arrayBuffer():await fetch('signal.mp3').then(r=>{if(!r.ok)throw Error('Could not load Signal.');return r.arrayBuffer()});
 return context().decodeAudioData(bytes)
}
/* Estimate a pulse with the positive change in short-window RMS. Score candidate lags,
   then find a grid origin. Keep the original transients for local phrase cuts. */
function analyse(buffer){
 const sr=buffer.sampleRate,n=Math.ceil(buffer.duration*100),x=buffer.getChannelData(0),y=buffer.numberOfChannels>1?buffer.getChannelData(1):x;
 let last=0,high=0;const flux=new Float32Array(n),amp=new Float32Array(n);
 for(let i=0;i<n;i++){
  let sq=0,count=0;
  for(let j=Math.floor(i*sr/100);j<Math.min(x.length,(i+1)*sr/100);j+=3){sq+=x[j]*x[j]+y[j]*y[j];count++}
  const v=Math.sqrt(sq/Math.max(count,1));
  high=Math.max(high,v);amp[i]=v;flux[i]=Math.max(0,v-last);last=v;
 }
 if(high<.00001)throw Error('This track appears silent. Choose a recording with sound.');
 let best=0,lag=50;
 for(let m=32;m<=88;m++){
  let score=0;
  for(let i=m;i<n;i++)score+=flux[i]*(flux[i-m]+.5*(flux[i-m*2]||0)+.45*(flux[i-m*4]||0)+.3*(flux[i-m*8]||0));
  score*=1-.002*Math.abs(m-50);if(score>best){best=score;lag=m}
 }
 best=0;let offset=0;
 for(let i=0;i<lag;i++){
  let score=0;for(let j=i;j<n;j+=lag)score+=flux[j]+.5*(flux[j-1]||0)+.5*(flux[j+1]||0);
  if(score>best){best=score;offset=i}
 }
 return {bpm:Math.round(60000/lag)/10,phase:offset/100,rhythm:flux,strength:amp,peaks:Array.from(amp,v=>Math.round(v/high*100))}
}
function closestPulse(time,beat){
 const a=Math.round(time*100),w=Math.min(13,Math.round(beat*20));let best=0,t=time;
 for(let j=a-w;j<=a+w;j++){
  const value=rhythm[j]*(1-.7*Math.abs(j-a)/w);
  if(value>best){best=value;t=j/100}
 }
 return t
}
function arrange(){
 const world=casts[$('world').value],beat=60/bpm,pace=$('pace').value;
 const mean=strength.length?strength.reduce((a,b)=>a+b,0)/strength.length:0;
 const board=[];let t=0,grid=phase,i=0;
 while(t<duration){
  let src=world[i%world.length],round=Math.floor(i/world.length),m=reels[src];
  let beats=Number(pace)||4;
  if(pace==='auto'&&mean){
   let energy=0;
   for(let j=0;j<50;j++)energy+=strength[Math.floor(t*100)+j]||0;
   beats=energy>mean*72?2:energy<mean*33?8:4;
  }
  grid+=beat*beats;
  let next=closestPulse(grid,beat);
  if(next>=duration-.38)next=duration;
  if(next-t>m.duration*1.55){next=t+Math.max(beat,Math.floor(m.duration/beat)*beat);grid=next}
  next=snap(Math.min(duration,next));
  const room=Math.max(0,m.duration-(next-t)-.06);
  let start=round?((round*1.13+baseOffsets[src])%Math.max(.01,room)):baseOffsets[src];
  board.push(shot(t,src,snap(Math.min(room,start))));
  if(next>=duration-.001)break;
  t=next;i++;
 }
 cuts=board;position=selected=0;$('rail').scrollLeft=0;timeline();
}
async function importSong(f){
 if(!f||exporting||loading)return;
 if(f.size>200000000){say('For recordings over 200 MB use the desktop renderer.');return}
 stop();busy(true);say('Listening for the pulse…');
 try{
  const buffer=await readAudio(f);
  if(buffer.duration<1||buffer.duration>900)throw Error('Choose between 1 second and 15 minutes. For longer files, use the desktop tools.');
  const r=analyse(buffer);
  resetMedia();clearTakes();revoke();undo=null;cues=[];song=f;track=f.name;music=buffer;duration=buffer.duration;
  ({bpm,phase,rhythm,strength,peaks}=r);$('tempo').value=bpm;$('title').value=track.replace(/\.[^.]+$/,'').slice(0,60);
  pane(false);arrange();say('Estimated '+bpm+' BPM. Adjust the tempo and recut if the pulse feels off.');
 }catch(e){fail(e)}finally{busy(false)}
 if(song===f)seek(0);
}
/* Each boundary gets a prepared media element. Back-to-back uses of the same
   reel have separate decoders, so cueing the next in point cannot seek the first. */
function waited(el,type,run){
 return new Promise((resolve,reject)=>{
  const timer=setTimeout(bad,45000);
  function cleanup(){clearTimeout(timer);el.removeEventListener(type,ok);el.removeEventListener('error',bad)}
  function ok(){cleanup();resolve(el)}
  function bad(){cleanup();reject(Error('A clip could not load. Check the connection or use a compatible MP4.'))}
  el.addEventListener(type,ok,{once:true});el.addEventListener('error',bad,{once:true});
  try{run()}catch(e){cleanup();reject(e)}
 })
}
function slot(i){return cuts[i].src+'-'+(i%2)}
function movie(i){
 const key=slot(i),m=media(cuts[i]);
 if(!memo.has(key)){
  const v=document.createElement('video');v.preload='auto';v.muted=true;v.playsInline=true;
  videos.set(key,v);
  const task=clipURL(m).then(url=>waited(v,'loadeddata',()=>{v.src=url;v.load()}));
  memo.set(key,task.catch(e=>{memo.delete(key);throw e}));
 }
 return memo.get(key)
}
function sourceTime(i,t){
 const s=cuts[i],m=media(s);
 return clamp(s.offset+(t-s.start)*bounds(i).rate,0,Math.max(0,m.duration-1/m.fps))
}
async function ready(i,t,token){
 const v=await movie(i);
 if(token!==ticket)return null;
 const target=sourceTime(i,t);
 if(v.seeking||Math.abs(v.currentTime-target)>.012){
  await waited(v,'seeked',()=>{v.currentTime=target})
 }
 return token===ticket?v:null
}
function words(text,x,y,max,fontSize,alignment='center'){
 ctx.save();ctx.textAlign=alignment;ctx.textBaseline='bottom';ctx.fillStyle='#fff7e6';
 ctx.shadowColor='rgba(0,0,0,.85)';ctx.shadowBlur=16;ctx.shadowOffsetY=3;
 ctx.font=(alignment==='left'?'italic ':'600 ')+fontSize+'px '+(alignment==='left'?'Georgia,serif':'Arial,sans-serif');
 const parts=text.trim().split(/\s+/),lines=[''];
 for(const word of parts){
  let k=lines.length-1;
  if(lines[k]&&ctx.measureText(lines[k]+' '+word).width>max)lines.push(word);
  else lines[k]+=(lines[k]?' ':'')+word;
 }
 lines.slice(0,3).reverse().forEach((l,k)=>ctx.fillText(l,x,y-k*fontSize*1.12,max));ctx.restore()
}
function draw(v,i,t){
 if(!v||v.readyState<2)return;
 const w=canvas.width,h=canvas.height,m=cuts[i],a=v.videoWidth,b=v.videoHeight;
 const cover=Math.max(w/a,h/b), contain=Math.min(w/a,h/b);
 ctx.fillStyle='#071416';ctx.fillRect(0,0,w,h);
 if(m.fit&&cover/contain>1.03){
  const bg=ambient.getContext('2d'),scale=Math.max(ambient.width/a,ambient.height/b);
  bg.drawImage(v,(ambient.width-a*scale)/2,(ambient.height-b*scale)/2,a*scale,b*scale);
  ctx.save();ctx.globalAlpha=.42;ctx.drawImage(ambient,0,0,w,h);ctx.restore();
  ctx.drawImage(v,(w-a*contain)/2,(h-b*contain)/2,a*contain,b*contain);
 }else ctx.drawImage(v,(w-a*cover)*m.anchor,(h-b*cover)/2,a*cover,b*cover);
 const title=$('title').value.trim(), caption=m.caption||cues.find(q=>q.start<=t&&t<q.end)?.text;
 if(title&&i===0&&t<3.5){
  ctx.save();ctx.globalAlpha=clamp((Math.min(3.5,end(0))-t)*5,0,1);
  words(title,w*.065,h*(caption ? .69 : .915),w*.87,Math.min(tall?84:100,Math.round(w*2.7/Math.max(8,title.length))+20),'left');ctx.restore()
 }
 if(caption)words(caption,w*.5,h*.9,w*.88,tall?35:36);
 $('poster').hidden=true;
}
async function seek(t){
 if(exporting||loading)return;
 stop();position=clamp(t,0,duration);const i=idx(position);select(i);control();clock();
 const token=++ticket;
 try{const v=await ready(i,position,token);if(v)draw(v,i,position)}
 catch(e){if(token===ticket)fail(e)}
}
function leave(){
 cancelAnimationFrame(frameTask);
 if(node){node.onended=null;try{node.stop()}catch{}node.disconnect();node=null}
 for(const v of videos.values())v.pause();
 active=null;playing=false;ticket++;control();
}
function stop(){if(!exporting)leave()}
function finish(cancelled=false,detail=''){
 leave();
 if(recording&&recording.state!=='inactive'){
  recording.discard=cancelled;recording.reason=detail;recording.stop()
 }else{
  exporting=false;enableEdit();
  if(detail)say(detail)
 }
}
function tick(token){
 if(token!==ticket||!playing)return;
 position=clamp(ac.currentTime-zero,0,duration);clock();
 const i=idx(position);select(i);
 const v=videos.get(slot(i));
 if(v&&v.readyState>=2){
  const target=sourceTime(i,position);
  if(active!==i){
   if(active!==null)videos.get(slot(active))?.pause();
   active=i;v.playbackRate=bounds(i).rate;
   if(!v.seeking&&Math.abs(v.currentTime-target)>.055)v.currentTime=target;
   v.play().catch(e=>{if(playing&&active===i&&e.name!=='AbortError')finish(true,'Playback was blocked. Tap Play to try again.')});
   if(i+1<cuts.length)ready(i+1,cuts[i+1].start,token).catch(e=>{if(token===ticket)finish(true,e.message)});
  }else if(!v.seeking&&Math.abs(v.currentTime-target)>.12)v.currentTime=target;
  draw(v,i,position)
 }
 if(exporting)$('render').textContent='Recording '+Math.floor(100*position/duration)+'%';
 frameTask=requestAnimationFrame(()=>tick(token))
}
function recorder(){
 if(!window.MediaRecorder||!canvas.captureStream)throw Error('This browser cannot record the canvas. Use the downloadable FFmpeg kit.');
 const mime=['video/mp4;codecs=avc1.42E01F,mp4a.40.2','video/webm;codecs=vp9,opus','video/webm;codecs=vp8,opus','video/mp4','video/webm'].find(t=>MediaRecorder.isTypeSupported(t));
 if(!mime)throw Error('No supported video encoder. Save the edit for the desktop renderer.');
 const bus=ac.createMediaStreamDestination();node.connect(bus);
 capture=canvas.captureStream(30);capture.addTrack(bus.stream.getAudioTracks()[0]);
 const r=new MediaRecorder(capture,{mimeType:mime,videoBitsPerSecond:6500000,audioBitsPerSecond:192000}),data=[];
 r.ondataavailable=e=>{if(e.data.size)data.push(e.data)};
 r.onerror=()=>{finish(true,'The encoder stopped. Save the edit and render it on desktop.')};
 r.onstop=()=>{
  if(playing){r.discard=true;leave()}
  capture.getTracks().forEach(t=>t.stop());recording=capture=null;exporting=false;
  $('render').textContent='Export video';enableEdit();control();
  if(!r.discard&&data.length){
   const ext=mime.includes('mp4')?'mp4':'webm';
   const blob=new Blob(data,{type:mime.split(';')[0]});
   downloadURL=URL.createObjectURL(blob);
   const a=$('result');a.href=downloadURL;a.download=filename()+'-'+(tall?'vertical':'wide')+'.'+ext;
   a.textContent='Save '+ext.toUpperCase();a.hidden=false;
   say('Ready · '+(blob.size/1e6).toFixed(1)+' MB. Save your video before changing the edit.');
   a.focus();
  }else say(r.reason||'Export cancelled. Your edit is still here.');
 };
 r.start(1000);return r
}
async function play(save=false){
 if(exporting||loading)return;
 if(playing&&!save){stop();return}
 stop();const token=++ticket;
 if(save||position>=duration-.05)position=0;
 const i=idx(position);select(i);clock();
 if(save&&document.hidden){say('Keep this tab visible to export.');return}
 if(location.protocol==='file:'){say('Open the live editor or serve the kit over localhost. See Start here for offline instructions.');return}
 try{
  busy(true);say('Cueing the picture and sound…');
  const a=context();await a.resume();
  if(!music)music=await readAudio(song);
  if(token!==ticket)return;
  const needed=[...new Map(cuts.slice(i).map((_,j)=>[slot(i+j),i+j])).values()];
  let done=0;
  const preload=async()=>{while(needed.length&&token===ticket){
   const k=needed.shift();await movie(k);say('Ready · '+(++done)+' clips loaded');
  }};
  await Promise.all([preload(),preload(),preload()]);
  const v=await ready(i,position,token);if(!v)return;
  if(i+1<cuts.length)await ready(i+1,cuts[i+1].start,token);
  if(token!==ticket)return;
  draw(v,i,position);
  node=a.createBufferSource();node.buffer=music;node.connect(a.destination);
  let ext='';
  if(save){revoke();exporting=true;recording=recorder();ext=recording.mimeType.split(';')[0].split('/')[1]}
  node.onended=()=>{if(token===ticket){position=duration;clock();finish();if(!save)say('End of cut. Press Play to start again.')}};
  busy(false);playing=true;control();zero=a.currentTime-position;
  node.start(0,position);
  say(save?'Recording '+ext.toUpperCase()+' in real time. Keep this tab visible.':'Playing · press Space to pause.');
  tick(token);
 }catch(e){
  if(capture&&!recording)capture.getTracks().forEach(t=>t.stop());
  finish(true,e.message);busy(false);fail(e)
 }
}
function filename(){return ($('title').value||'cody').replace(/[^a-z0-9_-]+/gi,'-').slice(0,70)||'cody'}
function exportText(name,data,type='text/plain'){
 const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');
 a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
function plan(){
 return {version:1,song:track,openTitle:$('title').value,duration,bpm,phase,portrait:tall,beats:Array.from({length:Math.max(0,Math.ceil((duration-phase)*bpm/60))},(_,i)=>snap(phase+60*i/bpm)),lyrics:cues,shots:cuts.map((s,i)=>{
  const m=media(s),file=m.own?'turn-to-camera.mp4':m.file;
  const action=m.action,framing=[2,3,6,9,10,11,12].includes(s.src)?'wide':'close';
  const angle=studioAngle(([2,6].includes(s.src)?'front':s.src===11?'rear':s.src===4?'left-turn':'auto'),action);
  const refs=s.src===13?['move-playback.webp','bird-company.webp']:studioRefs(28,angle,framing,action);
  return {id:i+1,start:s.start,end:end(i),title:s.idea||m.title,action,angle,refs,
   prompt:s.src===13?'Reverse angle on Claudia. '+action:'Cody at 28. '+action+' Keep the short blue temple on Cody’s left and the long platinum lock on the right. Hold the final expression for the reverse angle.',
   file,take:m.own?m.file:null,takeOffset:m.own?s.offset:0,offset:m.own?0:s.offset,
   speed:bounds(i).rate,anchor:s.anchor,fit:s.fit,caption:s.caption}
 })};
}
function reopen(p){
 if(!p||p.version!==1||!Number.isFinite(p.duration)||Math.abs(p.duration-duration)>.08||String(p.song).split(/[\\/]/).at(-1)!==track)throw Error('Load the matching song first. Use Reset demo for signal.mp3.');
 if(!Array.isArray(p.shots)||!p.shots.length||p.shots.length>4000)throw Error('Invalid shot list.');
 const board=p.shots.map((s,i)=>{
  const n=all().findIndex(m=>m.file===(s.take||s.file)&&!!m.own===!!s.take);
  if(n<0)throw Error('Missing clip. For custom shots, load each matching take once, then reopen this edit.');
  const off=s.take?s.takeOffset:s.offset;
  if(![s.start,s.end,off].every(Number.isFinite)||off<0||off>=all()[n].duration||s.end-s.start<.055||Math.abs(s.start-(i?p.shots[i-1].end:0))>.002)throw Error('Check the shot timings.');
  return {...shot(s.start,n,off,String(s.title||'').slice(0,120)),speed:Number.isFinite(s.speed)?clamp(s.speed,.25,1):1,anchor:clamp(Number.isFinite(s.anchor)?s.anchor:.5,0,1),fit:!!s.fit,caption:String(s.caption||'').slice(0,96)};
 });
 if(board[0].start!==0||Math.abs(p.shots.at(-1).end-duration)>.08)throw Error('The timing needs to cover the whole song.');
 const lines=validateCues(p.lyrics||[]);
 checkBoard(board);stop();revoke();undo=null;cuts=board;cues=lines;selected=position=0;
 bpm=Number.isFinite(p.bpm)?clamp(p.bpm,35,250):120;phase=Number.isFinite(p.phase)?clamp(p.phase,0,1):0;
 $('tempo').value=bpm;$('title').value=String(p.openTitle||'').slice(0,60);
 layout(!!p.portrait);timeline();seek(0);say('Edit loaded. Check the cuts before exporting.')
}
function checkBoard(board){
 board.forEach((s,i)=>{
  const d=(board[i+1]?.start??duration)-s.start,m=media(s);
  if(d<.05||s.offset<0||m.duration-s.offset+.003<d*(m.own?1:.25))throw Error('Shot '+(i+1)+' needs more footage. Shorten it or move the in point earlier.');
 })
}
function validateCues(lines){
 if(!Array.isArray(lines)||lines.length>5000)throw Error('Check the caption file.');
 const valid=lines.map(q=>{
  if(!Number.isFinite(q.start)||!Number.isFinite(q.end)||q.start<0||q.end<=q.start||typeof q.text!=='string')throw Error('Check the caption times.');
  return {start:q.start,end:Math.min(q.end,duration),text:q.text.trim().slice(0,180)}
 }).filter(q=>q.start<duration&&q.text).sort((a,b)=>a.start-b.start);
 for(let i=1;i<valid.length;i++)if(valid[i].start<valid[i-1].end)throw Error('Two captions overlap. Give each line its own time.');
 return valid;
}
function parseLines(raw){
 const lines=raw.replace(/\r/g,'').trim().split('\n'),result=[];
 function seconds(s){return s.replace(',','.').split(':').reduce((a,n)=>a*60+Number(n),0)}
 lines.forEach((l,i)=>{
  const m=l.match(/^\s*([\d:.,]+)\s*-->\s*([\d:.,]+)/);
  if(m){
   let text='';for(let j=i+1;j<lines.length&&lines[j].trim();j++)text+=' '+lines[j];
   result.push({start:seconds(m[1]),end:seconds(m[2]),text:text.replace(/<[^>]*>/g,'')});
  }else{
   const times=[...l.matchAll(/\[(\d+:\d+(?:[.,]\d+)?)\]/g)];
   for(const t of times)result.push({start:seconds(t[1]),text:l.replace(/\[[^\]]*\]/g,'').trim()});
  }
 });
 result.sort((a,b)=>a.start-b.start);
 for(let i=0;i<result.length;i++)if(result[i].end==null)result[i].end=Math.min(result[i].start+5,result[i+1]?.start??duration);
 const valid=validateCues(result.filter(x=>x.start<duration&&x.end>x.start));
 if(!valid.length)throw Error('No timed lines found. Use LRC, SRT or WebVTT matched to the song.');
 return valid
}
function asTime(t){
 const ms=Math.round(t*1000);
 return [Math.floor(ms/3600000),Math.floor(ms/60000)%60,Math.floor(ms/1000)%60].map(n=>('0'+n).slice(-2)).join(':')+','+String(ms%1000).padStart(3,'0')
}
function captions(){
 const list=[];
 cuts.forEach((s,i)=>{
  const parts=s.caption?[{start:s.start,end:end(i),text:s.caption}]:cues.filter(q=>q.end>s.start&&q.start<end(i));
  for(const q of parts){
   const start=Math.max(q.start,s.start),to=Math.min(q.end,end(i)),prev=list.at(-1);
   if(prev&&prev.text===q.text&&prev.end===start)prev.end=to;
   else list.push({start,end:to,text:q.text})
  }
 });
 if(!list.length){say('Add a shot caption or load timed lyrics first.');return}
 exportText(filename()+'.srt',list.map((c,i)=>(i+1)+'\n'+asTime(c.start)+' --> '+asTime(c.end)+'\n'+c.text+'\n').join('\n'));
}
function change(fn,jump=false){
 if(loading||exporting)return;
 stop();const old=undo;saveBefore();
 try{
  fn(cuts[selected]);checkBoard(cuts);
  if(jump)position=cuts[selected].start;
  selected=idx(position);revoke();timeline();seek(position);say('Edit updated. Select another shot or play from here.');
 }catch(e){cuts=undo.cuts;selected=idx(position);undo=old;timeline();fail(e)}
}
function fileInput(button,input,fn){
 $(button).onclick=()=>$(input).click();
 $(input).onchange=async e=>{
  const f=e.target.files[0];e.target.value='';
  if(f&&!exporting&&!loading){try{await fn(f)}catch(err){fail(err)}}
 };
}
fileInput('add','audio',importSong);
fileInput('lrc','lyrics',async f=>{
 if(f.size>2000000)throw Error('Use a caption file under 2 MB.');
 const lines=parseLines(await f.text());change(()=>{cues=lines});say(lines.length+' timed lines loaded. Shot captions override them.')
});
fileInput('load','editfile',async f=>{
 if(f.size>12000000)throw Error('Choose an edit under 12 MB.');
 reopen(JSON.parse(await f.text()))
});
fileInput('replace','take',async f=>{
 stop();busy(true);const v=document.createElement('video'),url=URL.createObjectURL(f);
 try{
  v.muted=true;v.playsInline=true;await waited(v,'loadeddata',()=>{v.src=url;v.load()});
  if(!Number.isFinite(v.duration)||v.duration<.055)throw Error('Choose a video take with a valid duration.');
  if(localTakes.some(x=>x.file===f.name))throw Error('A take with that name is already in Source. Select it there.');
  localTakes.push({own:true,file:f.name,url,duration:v.duration,fps:30,title:f.name,action:'Check the performance against the original vocal.'});
  busy(false);
  if(v.duration+.002<span(selected)){
   timeline();say('Take added to Source. Choose a shorter shot, split this one or open your saved edit.');return
  }
  change(s=>{s.src=all().length-1;s.offset=0;s.speed=1;s.idea='';s.fit=true},true)
 }catch(e){URL.revokeObjectURL(url);fail(e)}finally{busy(false)}
});
$('source').onchange=()=>change(s=>{s.src=Number($('source').value);s.speed=1;s.offset=0;s.idea='';s.fit=[2,3,9,10,11,12].includes(s.src);s.anchor=s.src===1 ? .04 : .5},true);
$('caption').onchange=()=>change(s=>s.caption=$('caption').value.trim());
$('begin').onchange=()=>change(s=>{
 const x=$('begin').valueAsNumber;
 if(!selected||!Number.isFinite(x)||x<Number($('begin').min)||x>Number($('begin').max))throw Error('Keep the cut between the neighbouring shots.');
 s.start=snap(x)
},true);
$('trim').onchange=()=>change(s=>{
 const x=$('trim').valueAsNumber;if(!Number.isFinite(x)||x<0)throw Error('Enter an in point in seconds.');
 s.offset=snap(x)
},true);
$('framing').onchange=()=>change(s=>s.fit=$('framing').value==='fit');
$('pan').onchange=()=>change(s=>{s.anchor=Number($('pan').value)/100;s.fit=false});
$('split').onclick=()=>{
 if(position-cuts[selected].start<.25||end(selected)-position<.25){say('Move the playhead at least a quarter second inside this shot.');return}
 change(s=>{
  s.speed=bounds(selected).rate;
  const start=snap(position);
  const part={...s,start,offset:snap(s.offset+(start-s.start)*s.speed)};
  cuts.splice(selected+1,0,part);
  position=part.start
 })
};
$('mix').onclick=()=>pane(false);$('clip').onclick=()=>{pane(true);inspector()};
$('title').oninput=()=>{summary();revoke();if(!playing)seek(position)};
for(const id of ['wide','tall'])$(id).onclick=()=>{stop();revoke();layout(id==='tall');seek(position)};
$('prev').onclick=()=>seek(cuts[Math.max(0,selected-1)].start);
$('next').onclick=()=>seek(cuts[Math.min(cuts.length-1,selected+1)].start);
$('time').oninput=()=>seek(Number($('time').value));
$('wave').onclick=e=>seek(duration*e.offsetX/$('wave').clientWidth);
$('play').onclick=$('start').onclick=()=>play();
$('render').onclick=()=>play(true);
$('cancel').onclick=()=>finish(true);
$('reset').onclick=resetDemo;
$('save').onclick=()=>{exportText('plan.json',JSON.stringify(plan(),null,2),'application/json');say('Saved the timing and filenames. Keep your original song and takes with this edit.')};
$('cues').onclick=captions;
$('brief').onclick=()=>exportText(filename()+'-shots.txt',plan().shots.map(s=>[s.id+'. '+s.title+' · '+fmt(s.start)+' – '+fmt(s.end),s.take||s.file,'In '+(s.take?s.takeOffset:s.offset).toFixed(3)+' s',s.prompt,'Adult studio references · '+s.refs.join(', '),s.caption].join('\n')).join('\n\n'));
$('recut').onclick=()=>{
 const v=$('tempo').valueAsNumber;
 if(!Number.isFinite(v)||v<35||v>250){say('Set a tempo between 35 and 250 BPM.');return}
 stop();saveBefore();revoke();bpm=v;arrange();seek(0);say('New cut. Undo edit brings the previous sequence back.')
};
$('undo').onclick=()=>{
 if(!undo)return;
 stop();revoke();({position,cuts,cues,phase,bpm}=undo);selected=idx(position);undo=null;
 $('tempo').value=bpm;timeline();seek(position);say('Previous cut restored.')
};
document.addEventListener('keydown',e=>{
 if(e.target.closest('input,button,select,a,textarea')||e.metaKey||e.ctrlKey||e.altKey)return;
 if(e.code==='Space'){e.preventDefault();play()}
 if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();seek(position+(e.key==='ArrowRight'?1:-1)/24)}
});
document.addEventListener('visibilitychange',()=>{
 if(document.hidden&&exporting)finish(true,'Recording stopped when the tab was hidden. Keep it visible during export.');
 else if(document.hidden&&playing)stop()
});
window.addEventListener('dragover',e=>e.preventDefault());
window.addEventListener('drop',e=>{e.preventDefault();importSong(e.dataTransfer.files[0])});
window.addEventListener('resize',sizeRail);
resetDemo();
