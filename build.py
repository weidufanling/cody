"""Rebuild Cody's static pages and checksums. For maintainers only."""
import json, hashlib, subprocess, html, os, base64, re
from pathlib import Path
import markdown
import cody
root=Path(__file__).resolve().parent
os.chdir(root)
def get(name):
 return Path(name).read_text(encoding='utf-8')
def put(name,s):
 Path(name).write_text(s,encoding='utf-8')
nav='''<a class="skip" href="#main">Skip to content</a><header class="wrap"><a class="brand" href="index.html">Cody</a><nav><a href="STORY.html">Story</a><a href="index.html#gallery">Gallery</a><a href="angles.html">Studio</a><a href="motion.html">Motion</a><a href="maker.html">Video</a><a href="index.html#library">Guide</a></nav><a class="gold" href="https://jam.weidufanling.au/">Jam Room</a></header>'''
foot='''<footer class="wrap"><span>© Weidu Fanling &nbsp; · &nbsp; <a href="CREDITS.html">Credits &amp; use</a> &nbsp; · &nbsp; <a href="https://github.com/weidufanling/cody">GitHub</a></span><span>Claudia by <a href="https://claudia.gallery/">anabology</a> &nbsp; · &nbsp; AI-assisted</span></footer>'''
def page(name,title,body,art='dream.jpeg'):
 header=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#081619"><title>{html.escape(title)} · Cody by Weidu Fanling</title><meta name="description" content="Meet Cody. Read how Claudia and Cody found each other, step through 14 silent reels and make a scene of your own."><meta property="og:image" content="https://weidu-cody.gzed9.chatgpt.site/{art}"><link rel="stylesheet" href="site.css"></head>'''
 if name=='FREEWHEEL.html' and all((root/f).is_file() for f in ('ages.css','ages.js')):
  header=header.replace('Meet Cody. Read how Claudia and Cody found each other, step through 14 silent reels and make a scene of your own.','At seventy, Claudia and Cody go looking for a sound on an old recording. Enter a story in photographs and compare four portraits taken forty-two years apart.')
  header=header.replace('</head>','<link rel="stylesheet" href="ages.css"><script defer src="ages.js"></script></head>')
 if name in ('LAMP.html','BOWL.html','KITE.html','SHIFT.html','AIR.html','LANE.html','FIN.html','CRUMB.html','TROT.html','AISLE.html'):
  subject=cody.DATA['history'][name[:-5].lower()]['scope']
  header=header.replace('Meet Cody. Read how Claudia and Cody found each other, step through 14 silent reels and make a scene of your own.',html.escape(subject)+' A story in photographs with prompts and pose references.')
 if name=='EPOCH.html':
  header=header.replace('Meet Cody. Read how Claudia and Cody found each other, step through 14 silent reels and make a scene of your own.','Meet the two Claudias. Follow Cody across worlds and explore the science and fiction behind Dead Air.')
 if name=='TIDE.html':
  subject=cody.DATA['history']['tide']['scope']
  header=header.replace('Meet Cody. Read how Claudia and Cody found each other, step through 14 silent reels and make a scene of your own.',html.escape(subject)+' A story in photographs with prompts and pose references.')
 if name=='SPIN.html':
  header=header.replace('Meet Cody. Read how Claudia and Cody found each other, step through 14 silent reels and make a scene of your own.','In a Chicago laundromat Claudia puts two red socks in the dryer. Cody goes to Western Australia to fetch the other one. A story in photographs with prompts and pose references.')
 if name=='MOVE.html':
  header=header.replace('Meet Cody. Read how Claudia and Cody found each other, step through 14 silent reels and make a scene of your own.','Cody needs a hand with a mattress. Claudia arrives in the best suit she owns. A story in photographs with prompts and pose references.')
 if name=='SKY.html':
  header=header.replace('Meet Cody. Read how Claudia and Cody found each other, step through 14 silent reels and make a scene of your own.','Claudia has spent thirty-five years wishing on the same star. Cody has borrowed the keys to an observatory. A story in photographs with prompts and pose references.')
  if all((root/f).is_file() for f in ('turn.css','turn.js')):
   header=header.replace('</head>','<link rel="stylesheet" href="turn.css"><script defer src="turn.js"></script></head>')
 if name=='BIRD.html':
  header=header.replace('Meet Cody. Read how Claudia and Cody found each other, step through 14 silent reels and make a scene of your own.','Cody has a ferry to catch and a two-person black swan to pick up. Claudia has a race to call. A story in photographs with prompts and pose references.')
 if name in photo_pages:
  header=header.replace('</head>','<script defer src="after.js"></script></head>')
  for photo in json.loads(get(photo_pages[name])):
   src='src="'+photo['file']+'"'
   body=body.replace(src,src+' width="%d" height="%d"'%(photo['width'],photo['height']))
 if name=='PAIR.html':
  header=header.replace('</head>', '<link rel="stylesheet" href="rink.css"><script defer src="rink.js"></script></head>')
  body=body.replace('<main class="page"', '<main class="page rink-story"').replace('<h2 id="the-bend">','<div id="rink" hidden></div><h2 id="the-bend">')
  assert body.count('id="rink"')==1
 put(name,header+'<body>'+nav+body+foot+'</body></html>\n')
gallery=json.loads(get('gallery.json'))
books=cody.read_books()
# Keep initial loading independent of the number of full-size artworks.
# A preview bundle is a small local script so it also works in an offline copy.
groups={}
for book in books:
 for i,item in enumerate(book["pages"]):
  groups[item["file"]]=book["id"]+"-"+str(i//12)
paths={}
for j,item in enumerate(json.loads(get('angles.json'))):
 if item['file'] in groups: raise ValueError(item['file'])
photo_pages={key.upper()+'.html':s['index'] for key,s in cody.PHOTO_SETS.items()}
collections={s['category']:s['prefix'] for s in cody.PHOTO_SETS.values()}
for category,prefix in collections.items():
 for i,p in enumerate(p for p in gallery if p['category']==category):
  paths.setdefault('proof-'+prefix+'-'+str(i//12)+'.js',[]).append(p['file'])
for g in gallery:
 if g['category'] in collections: continue
 key=groups.get(g["file"],"studio" if g["category"]=="Studio" else "library")
 paths.setdefault("proof-"+key+".js",[]).append(g["file"])
lookup={}
for chunk,files in paths.items():
 previews={}
 for file in files:
  cody.local_file(file)
  data=subprocess.check_output([os.environ.get("FF","ffmpeg"),"-v","error","-i",file,"-vf","scale=448:-2","-frames:v","1","-quality","75","-c:v","libwebp","-f","webp","-"])
  previews[file]="data:image/webp;base64,"+base64.b64encode(data).decode()
  lookup[file]=chunk
 put(chunk,'Object.assign(codyPreviews,'+json.dumps(previews)+');\n')
put("previews.js","const previewFiles="+json.dumps(lookup)+";\n"+get("preview-loader.in"))
home=get('home.in').replace('GALLERY_DATA',json.dumps(gallery,ensure_ascii=False).replace('<','\\u003c')).replace('<script src="site.js"','<script src="previews.js" defer></script><script src="site.js"')
home=home.replace("GALLERY_COUNT",str(len(gallery))).replace("BOOK_COUNT",str(len(books))).replace("STORY_ART_COUNT",str(len(groups)))
page("index.html","The character, the story and the pictures",home,"pair-04.webp")
page('books.html','Picture stories',get('books.in').replace('BOOKSDATA',json.dumps(books,ensure_ascii=False).replace('<','\\u003c')),books[0]['pages'][0]['file'])
page('GALLERY.html','Picture index','<main class="page" id="main"><h1>Picture index</h1><ol>'+''.join('<li><a href="'+g['file']+'">'+html.escape(g['title'])+'</a> · '+html.escape(g['alt'])+'</li>' for g in gallery)+'</ol></main>')
for file in sorted(root.glob('*.md')):
 if file.name in ('README.md','SKILL.md'): continue
 raw=get(file)
 doc=markdown.markdown(raw,extensions=['fenced_code','tables','toc','sane_lists'])
 doc=re.sub(r'href="([A-Z]+)\.md(?=[#"])',r'href="\1.html',doc)
 doc=doc.replace('https://weidu-cody.gzed9.chatgpt.site/books.html','books.html').replace('https://weidu-cody.gzed9.chatgpt.site/FREEWHEEL.html','FREEWHEEL.html')
 doc=doc.replace('MOTION.html','frame-guide.html').replace('README.html','index.html').replace('<img ','<img loading="lazy" ')
 title=raw.splitlines()[0].lstrip('# ').replace('*','')
 if file.name in ('STORY.md','PAIR.md'):doc=doc.replace('<p>','<p class="read">')
 page(("frame-guide" if file.stem=="MOTION" else file.stem)+'.html',title,'<main class="page" id="main">'+doc+'<hr><a href="index.html#library">All guides</a></main>',{"LAMP":cody.DATA["history"]["lamp"]["cover"], "BOWL":cody.DATA["history"]["bowl"]["cover"], "KITE":cody.DATA["history"]["kite"]["cover"], "SHIFT":cody.DATA["history"]["shift"]["cover"], "AIR":cody.DATA["history"]["air"]["cover"], "EPOCH":cody.DATA["history"]["air"]["cover"], "LANE":cody.DATA["history"]["lane"]["cover"], "FIN":cody.DATA["history"]["fin"]["cover"], "CRUMB":cody.DATA["history"]["crumb"]["cover"], "TROT":cody.DATA["history"]["trot"]["cover"], "AISLE":cody.DATA["history"]["aisle"]["cover"], "TIDE":cody.DATA["history"]["tide"]["cover"], "SPIN":"spin-porthole.webp", "MOVE":"move-suit.webp", "SKY":"sky-signal.webp", "BIRD":"bird-company.webp", "FREEWHEEL":"wheel-duet.webp", "AFTER":"after-dock.webp", "PAIR":"pair-04.webp", "RINK":"pair-06.webp", "THUNDER":"thunder-01.webp"}.get(file.stem,"laugh.jpg"))
portraits = json.loads(get('angles.json'))
assert portraits and len({p['id'] for p in portraits}) == len(portraits)
assert len({p['file'] for p in portraits}) == len(portraits)
for p in portraits:
 assert re.fullmatch(r'[a-z0-9-]+', p['id'])
 assert p['group'] in ('Head', 'Body', 'Expression', 'Detail')
 assert all(p[k].strip() for k in ('title', 'alt', 'caption'))
 cody.local_file(p['file'])
page('angles.html', 'Cody in detail', get('angles.in').replace('PORTRAIT_DATA', json.dumps(portraits, ensure_ascii=False).replace('<','\\u003c')), portraits[0]['file'])

assets={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(root.iterdir()) if f.is_file() and not f.name.startswith('.') and f.name!='manifest.json'}
put('manifest.json',json.dumps(assets,indent=2)+'\n')
print(len(assets)+1,'kit files')
