"""Rebuild Cody's static pages and checksums. For maintainers only."""
import json, hashlib, subprocess, html, os, base64, re
from pathlib import Path
import markdown
root=Path(__file__).resolve().parent
os.chdir(root)
def get(name):
 return Path(name).read_text(encoding='utf-8')
def put(name,s):
 Path(name).write_text(s,encoding='utf-8')
nav='''<a class="skip" href="#main">Skip to content</a><header class="wrap"><a class="brand" href="index.html">Cody</a><nav><a href="STORY.html">Story</a><a href="index.html#gallery">Gallery</a><a href="motion.html">Motion</a><a href="index.html#make">Make</a><a href="index.html#library">Guide</a></nav><a class="gold" href="https://jam.weidufanling.au/">Jam Room</a></header>'''
foot='''<footer class="wrap"><span>© Silicon Chimp &nbsp; · &nbsp; <a href="CREDITS.html">Credits &amp; use</a> &nbsp; · &nbsp; <a href="https://github.com/weidufanling/cody">GitHub</a></span><span>Claudia by <a href="https://claudia.gallery/">anabology</a> &nbsp; · &nbsp; AI-assisted</span></footer>'''
def page(name,title,body,art='dream.jpeg'):
 header=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#081619"><title>{html.escape(title)} · Cody by Silicon Chimp</title><meta name="description" content="Meet Cody. Read how Claudia and Cody found each other, step through 14 silent reels and make a scene of your own."><meta property="og:image" content="https://weidu-cody.gzed9.chatgpt.site/{art}"><link rel="stylesheet" href="site.css"></head>'''
 put(name,header+'<body>'+nav+body+foot+'</body></html>\n')
gallery=json.loads(get('gallery.json'))
previews={}
for g in gallery:
 data=subprocess.check_output([os.environ.get('FF','ffmpeg'),'-v','error','-i',g['file'],'-vf','scale=480:-2','-frames:v','1','-quality','76','-c:v','libwebp','-f','webp','-'])
 previews[g['file']]='data:image/webp;base64,'+base64.b64encode(data).decode()
put('previews.js','const previews='+json.dumps(previews)+';\n')
home=get('home.in').replace('GALLERY_DATA',json.dumps(gallery,ensure_ascii=False).replace('<','\\u003c')).replace('<script src="site.js"','<script src="previews.js" defer></script><script src="site.js"')
page('index.html','The character, the story and the pictures',home)
books=json.loads(get('books.json'))
page('books.html','Picture stories',get('books.in').replace('BOOKSDATA',json.dumps(books,ensure_ascii=False).replace('<','\\u003c')),books[0]['pages'][0]['file'])
page('GALLERY.html','Picture index','<main class="page" id="main"><h1>Picture index</h1><ol>'+''.join('<li><a href="'+g['file']+'">'+html.escape(g['title'])+'</a> · '+html.escape(g['alt'])+'</li>' for g in gallery)+'</ol></main>')
for file in sorted(root.glob('*.md')):
 if file.name in ('README.md','SKILL.md'): continue
 raw=get(file)
 doc=markdown.markdown(raw,extensions=['fenced_code','tables','toc','sane_lists'])
 doc=re.sub(r'href="([A-Z]+)\.md(?=[#"])',r'href="\1.html',doc)
 doc=doc.replace('https://weidu-cody.gzed9.chatgpt.site/books.html','books.html')
 doc=doc.replace('MOTION.html','frame-guide.html').replace('README.html','index.html').replace('<img ','<img loading="lazy" ')
 title=raw.splitlines()[0].lstrip('# ').replace('*','')
 if file.name=='STORY.md':doc=doc.replace('<p>','<p class="read">')
 page(("frame-guide" if file.stem=="MOTION" else file.stem)+'.html',title,'<main class="page" id="main">'+doc+'<hr><a href="index.html#library">All guides</a></main>','laugh.jpg')
assets={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(root.iterdir()) if f.is_file() and not f.name.startswith('.') and f.name!='manifest.json'}
put('manifest.json',json.dumps(assets,indent=2)+'\n')
print(len(assets)+1,'kit files')
