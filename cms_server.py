#!/usr/bin/env python3
"""Local offline CMS for 余白. Standard-library only."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
import json, html, re, mimetypes, zipfile, io, shutil, datetime, os

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / 'cms-content'
UPLOADS = CONTENT / 'images'
ARTICLES = CONTENT / 'articles.json'
CATS = {
 'grammar': ('Grammar','文法','Japanese grammar, patterns, nuance, and natural usage.'),
 'vocabulary': ('Vocabulary','語彙','Vocabulary, meaning, nuance, register, and everyday wording.'),
 'kanji': ('Kanji','漢字','Kanji meanings, readings, components, and vocabulary.'),
 'resources': ('Study Resources','学習リソース','Tools, tutorials, dictionaries, study systems, and learning materials.'),
 'book-reviews': ('Book Reviews','本のレビュー','Reviews of Japanese-learning books, graded readers, and dictionaries.'),
 'reviews': ('TV & Movie Reviews','映画・ドラマのレビュー','Reviews of Japanese films and television, including language and dialogue.')
}
CONTENT.mkdir(exist_ok=True); UPLOADS.mkdir(exist_ok=True)
if not ARTICLES.exists(): ARTICLES.write_text('[]', encoding='utf-8')
def read_articles():
 try: return json.loads(ARTICLES.read_text(encoding='utf-8'))
 except Exception: return []
def save_articles(items): ARTICLES.write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
def slugify(s):
 s=re.sub(r'[^\w\- ]','',s.lower(),flags=re.UNICODE); return re.sub(r'[-\s]+','-',s).strip('-') or 'new-entry'
def esc(s): return html.escape(str(s or ''), quote=True)
def article_url(a): return f"/{a['category']}/{a['slug']}.html"
def card(a):
 cat=CATS[a['category']][0].upper(); url=article_url(a); image=a.get('image','')
 img=f'<img loading="lazy" src="{esc(image)}" alt="{esc(a.get("image_alt",""))}">' if image else '<div class="cms-no-image">余白</div>'
 search=esc(' '.join([a.get('title',''),a.get('description',''),cat]))
 return f'<article class="archive-card" data-search="{search}"><a class="entry-thumb" href="{url}">{img}</a><div class="entry-meta"><span>{esc(cat)}</span><span>{esc(a.get("date",""))}</span></div><h3><a href="{url}">{esc(a.get("title","Untitled"))}</a></h3><p>{esc(a.get("description",""))}</p><a class="read-more" href="{url}">READ ENTRY →</a></article>'
def article_page(a):
 cat, jp, desc=CATS[a['category']]; path=f"{a['category']}/{a['slug']}.html"
 image=f'<img class="article-hero" src="{esc(a["image"])}" alt="{esc(a.get("image_alt",""))}">' if a.get('image') else ''
 caption=f'<p class="article-caption">{esc(a.get("image_caption",""))}</p>' if a.get('image_caption') else ''
 body=a.get('body','<p>Start writing your article here.</p>')
 html_doc=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{esc(a.get('description',''))}"><title>{esc(a.get('title','Untitled'))} — 余白</title><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600&family=Noto+Serif+JP:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,500;8..60,600&display=swap" rel="stylesheet"><link rel="stylesheet" href="/styles.css"></head><body><div class="site-frame"><header class="masthead"><div class="masthead-top"><span>PERSONAL LANGUAGE JOURNAL — VOL. 01</span><span>A STUDY IN PROGRESS · EST. 2026</span></div><a class="site-title" href="/"><span class="site-title-jp">余白</span><span class="site-title-en">NOTES ON LEARNING JAPANESE</span></a><div class="masthead-bottom"><p>Language, learning, and the things noticed along the way.</p><button class="menu-button" aria-expanded="false" aria-controls="primary-nav">MENU <span>＋</span></button><nav id="primary-nav" class="primary-nav"><a href="/">HOME</a><a href="/grammar/">GRAMMAR</a><a href="/vocabulary/">VOCABULARY</a><a href="/kanji/">KANJI</a><a href="/resources/">STUDY RESOURCES</a><a href="/book-reviews/">BOOK REVIEWS</a><a href="/reviews/">TV & MOVIE REVIEWS</a></nav></div></header><main id="main"><div class="page-kicker" id="top"><span>ENTRY / 余白</span><span>{esc(jp)}</span><span>{esc(a.get('date',''))}</span></div><article class="article-page"><header class="article-header"><div class="entry-meta"><span>{esc(cat.upper())}</span><span>{esc(a.get('read_time',''))}</span></div><h1>{esc(a.get('title','Untitled'))}</h1><p class="article-deck">{esc(a.get('description',''))}</p><div class="article-byline">{esc(a.get('date',''))} · 余白 — NOTES ON LEARNING JAPANESE</div></header>{image}{caption}<div class="article-body">{body}</div><div class="article-bottom"><a href="/{a['category']}/">← BACK TO {esc(cat.upper())}</a><a href="/">HOME ↗</a></div></article></main><footer class="footer"><a class="footer-title" href="/">余白 <span>NOTES ON LEARNING JAPANESE</span></a><span>LANGUAGE, LEARNING, AND OBSERVATION</span><a href="#top">BACK TO TOP ↑</a></footer></div><script src="/script.js"></script></body></html>'''
 return html_doc

def card_date(markup):
 m=re.search(r'<div class="entry-meta"><span>.*?</span><span>(.*?)</span></div>',markup,re.S)
 return m.group(1).strip() if m else ''

def update_archive(base, category, items):
 p=base/category/'index.html'
 if not p.exists(): return
 s=p.read_text(encoding='utf-8')
 new=[a for a in items if a['category']==category]
 pattern=r'(<div class="archive-grid">)(.*?)(</div><p class="archive-empty")'
 m=re.search(pattern,s,re.S)
 if m:
  existing=re.findall(r'<article class="archive-card.*?</article>',m.group(2),re.S)
  combined=existing+[card(a) for a in new]
  combined.sort(key=card_date,reverse=True)
  normalized=[]
  for i,c in enumerate(combined):
   c=re.sub(r' class="archive-card(?: older-entry)?"(?: hidden)?', ' class="archive-card"', c, count=1)
   if i>=6: c=c.replace('class="archive-card"','class="archive-card older-entry" hidden',1)
   normalized.append(c)
  s=s[:m.start(2)]+''.join(normalized)+s[m.end(2):]
  s=re.sub(r'NEWEST FIRST · [^<]+',f'NEWEST FIRST · {len(combined):02d} ENTRIES',s)
 p.write_text(s,encoding='utf-8')

def update_home(base, items):
 p=base/'index.html'; s=p.read_text(encoding='utf-8')
 m=re.search(r'(<div class="home-recent-grid">)(.*?)(</div></section><section class="social-section")',s,re.S)
 if m:
  old=re.findall(r'<article class="archive-card.*?</article>',m.group(2),re.S)
  combined=old+[card(a) for a in items]
  combined.sort(key=card_date,reverse=True)
  s=s[:m.start(2)]+''.join(combined[:6])+s[m.end(2):]
 p.write_text(s,encoding='utf-8')

def build_export():
 tmp=ROOT/'_export';
 if tmp.exists(): shutil.rmtree(tmp)
 shutil.copytree(ROOT,tmp,ignore=shutil.ignore_patterns('cms_server.py','cms-content','admin.html','start.bat','README-CMS.txt','_export','*.zip'))
 items=[a for a in read_articles() if a.get('status')=='published']
 for a in items:
  folder=tmp/a['category']; folder.mkdir(exist_ok=True)
  (folder/(a['slug']+'.html')).write_text(article_page(a),encoding='utf-8')
  if a.get('image') and a['image'].startswith('/images/'):
   src=UPLOADS/a['image'].split('/')[-1]
   if src.exists():
    (tmp/'images').mkdir(exist_ok=True); shutil.copy2(src,tmp/'images'/src.name)
 for c in CATS: update_archive(tmp,c,items)
 update_home(tmp,items)
 # add minimal CSS for image-free cards and custom Japanese components
 css=tmp/'styles.css'; css.write_text(css.read_text(encoding='utf-8')+'\n.cms-no-image{height:100%;min-height:160px;display:grid;place-items:center;background:#f1f2f0;color:#777;font-family:serif;font-size:2rem}.article-body .jp-example{margin:2rem 0;padding:1.5rem;border-left:3px solid #222;background:#f5f5f3;font-family:"Noto Serif JP",serif}.article-body .cms-callout{margin:2rem 0;padding:1.25rem 1.5rem;border:1px solid #bbb;background:#fafafa}.article-body .cms-table{width:100%;border-collapse:collapse;margin:1.5rem 0}.article-body .cms-table td,.article-body .cms-table th{border:1px solid #ccc;padding:.7rem;text-align:left}\n',encoding='utf-8')
 return tmp

UI = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>余白 — Offline Publisher</title><style>
:root{--ink:#202321;--muted:#727875;--line:#d9ddda;--paper:#f8f9f7;--white:#fff;--accent:#304b43}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 Arial,sans-serif}.shell{min-height:100vh;display:grid;grid-template-columns:270px 1fr}.side{background:#f0f2ef;border-right:1px solid var(--line);padding:25px 18px;display:flex;flex-direction:column;gap:20px}.brand{font:34px Georgia,serif}.brand small{display:block;font:10px Arial;letter-spacing:2px;color:var(--muted);margin-top:4px}.btn{border:1px solid var(--ink);background:var(--ink);color:white;padding:10px 14px;cursor:pointer;font-weight:600}.btn.secondary{background:transparent;color:var(--ink)}.btn:disabled{opacity:.45;cursor:not-allowed}.navlabel{font-size:10px;letter-spacing:1.5px;color:var(--muted);margin:12px 0 7px}.item{display:block;width:100%;text-align:left;border:0;border-bottom:1px solid var(--line);background:transparent;padding:11px 5px;cursor:pointer;color:var(--ink)}.item.active{background:white;padding-left:10px;border-left:3px solid var(--accent)}.item small{display:block;color:var(--muted);margin-top:3px}.main{padding:30px clamp(18px,4vw,58px);max-width:1200px;width:100%;margin:auto}.top{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:28px}.top h1{font:30px Georgia,serif;margin:0}.status{font-size:12px;color:var(--muted)}.fields{display:grid;grid-template-columns:2fr 1fr 1fr;gap:14px;margin-bottom:15px}.field label{display:block;font-size:11px;letter-spacing:1px;color:var(--muted);margin-bottom:6px}.field input,.field select{width:100%;padding:11px;border:1px solid var(--line);background:white;font:inherit;color:var(--ink)}.field.wide{grid-column:1/-1}.editorbox{background:white;border:1px solid var(--line);margin-top:18px}.toolbar{display:flex;flex-wrap:wrap;gap:5px;padding:9px;border-bottom:1px solid var(--line);background:#f2f4f1}.tool{padding:7px 10px;border:1px solid var(--line);background:white;cursor:pointer}.tool:hover{background:#e7ebe7}.editable{min-height:440px;padding:28px clamp(18px,4vw,48px);outline:none;font:17px/1.8 Georgia,serif}.editable h2{font:26px Georgia;margin:1.8em 0 .5em}.editable h3{font:21px Georgia;margin:1.5em 0 .5em}.editable p{margin:0 0 1em}.editable blockquote,.editable .cms-callout{padding:18px 22px;border-left:3px solid #354d44;background:#f3f5f2;margin:1.4em 0}.editable .jp-example{padding:20px;border:1px solid #cbd2cd;background:#f7f8f6;margin:1.4em 0;font-family:serif}.editable table{border-collapse:collapse;width:100%;margin:1.5em 0}.editable td,.editable th{border:1px solid #bbb;padding:9px}.actions{display:flex;flex-wrap:wrap;gap:9px;align-items:center;margin:20px 0}.hint{font-size:12px;color:var(--muted)}.image-row{display:flex;gap:12px;align-items:end}.image-row .field{flex:1}.preview{background:white;border:1px solid var(--line);padding:25px;margin-top:20px}.preview h1{font:36px Georgia}.hidden{display:none!important}.empty{color:var(--muted);font-size:13px;padding:20px 5px}.toast{position:fixed;right:22px;bottom:22px;background:#202a25;color:white;padding:12px 18px;display:none;max-width:360px}.footer-note{margin-top:auto;font-size:11px;color:var(--muted);line-height:1.6}@media(max-width:780px){.shell{grid-template-columns:1fr}.side{border-right:0;border-bottom:1px solid var(--line);padding:16px}.side-list{display:flex;overflow:auto;gap:8px}.item{min-width:180px;border:1px solid var(--line);padding:9px}.main{padding:22px 15px}.fields{grid-template-columns:1fr 1fr}.fields .field:first-child{grid-column:1/-1}.top{align-items:flex-start;flex-direction:column}.editable{min-height:350px}}
</style></head><body><div class="shell"><aside class="side"><div class="brand">余白<small>OFFLINE PUBLISHER</small></div><button class="btn" id="new">＋ New article</button><div><div class="navlabel">YOUR ARTICLES</div><div class="side-list" id="list"><div class="empty">Loading articles…</div></div></div><div class="footer-note">LOCAL ONLY · YOUR CONTENT STAYS ON THIS COMPUTER<br>Export creates files for your Neocities site.</div></aside><main class="main"><div class="top"><div><h1 id="heading">Create an article</h1><div class="status" id="status">Unsaved draft</div></div><div class="actions" style="margin:0"><button class="btn secondary" id="preview">Preview</button><button class="btn secondary" id="export">Export website ZIP</button></div></div><div class="fields"><div class="field"><label>ARTICLE TITLE</label><input id="title" placeholder="e.g. The difference between は and が"></div><div class="field"><label>CATEGORY</label><select id="category"><option value="grammar">Grammar · 文法</option><option value="vocabulary">Vocabulary · 語彙</option><option value="kanji">Kanji · 漢字</option><option value="resources">Study Resources · 学習リソース</option><option value="book-reviews">Book Reviews · 本のレビュー</option><option value="reviews">TV & Movie Reviews · 映画・ドラマ</option></select></div><div class="field"><label>PUBLICATION DATE</label><input id="date" type="date"></div><div class="field wide"><label>SUBTITLE / DESCRIPTION</label><input id="description" placeholder="A short description shown on article cards and beneath the title"></div></div><div class="image-row"><div class="field"><label>HERO IMAGE</label><input type="file" id="image" accept="image/*"></div><div class="field"><label>IMAGE CAPTION</label><input id="caption" placeholder="Optional caption"></div></div><div class="field" style="margin-top:10px"><label>IMAGE ALT TEXT</label><input id="alt" placeholder="Briefly describe the image for accessibility"></div><section class="editorbox"><div class="toolbar">
<button class="tool" data-cmd="bold"><b>B</b></button><button class="tool" data-cmd="italic"><i>I</i></button><button class="tool" data-cmd="underline"><u>U</u></button><button class="tool" data-block="p">Paragraph</button><button class="tool" data-block="h2">H2</button><button class="tool" data-block="h3">H3</button><button class="tool" data-cmd="insertUnorderedList">• List</button><button class="tool" data-cmd="insertOrderedList">1. List</button><button class="tool" id="link">Link</button><button class="tool" id="quote">Quote</button><button class="tool" id="jp">＋ Japanese example</button><button class="tool" id="callout">＋ Callout</button><button class="tool" id="table">＋ Table</button><button class="tool" id="hr">Divider</button><button class="tool" id="clear">Clear formatting</button>
</div><div id="body" class="editable" contenteditable="true" spellcheck="true"><p>Begin writing your article here.</p></div></section><div class="actions"><button class="btn" id="save">Save draft</button><button class="btn secondary" id="publish">Save & mark published</button><button class="btn secondary" id="delete">Delete article</button><span class="hint">Formatting is saved as HTML and preserved in the exported page.</span></div><div class="preview hidden" id="previewBox"></div></main></div><div class="toast" id="toast"></div><script>
let articles=[],current=null,dirty=false;const $=id=>document.getElementById(id);const catName={grammar:'Grammar',vocabulary:'Vocabulary',kanji:'Kanji',resources:'Study Resources','book-reviews':'Book Reviews',reviews:'TV & Movie Reviews'};
async function api(path,opts={}){let r=await fetch(path,{headers:{'Content-Type':'application/json'},...opts});let d=await r.json();if(!r.ok)throw Error(d.error||'Request failed');return d}
function toast(s){$('toast').textContent=s;$('toast').style.display='block';setTimeout(()=>$('toast').style.display='none',3000)}
function renderList(){let el=$('list');el.innerHTML='';if(!articles.length){el.innerHTML='<div class="empty">No articles yet. Create your first one.</div>';return}articles.slice().sort((a,b)=>(b.date||'').localeCompare(a.date||'')).forEach(a=>{let b=document.createElement('button');b.className='item'+(current&&current.id===a.id?' active':'');b.innerHTML='<strong></strong><small></small>';b.querySelector('strong').textContent=a.title||'Untitled';b.querySelector('small').textContent=catName[a.category]+' · '+(a.status||'draft');b.onclick=()=>load(a);el.appendChild(b)})}
function blank(){current={id:'',title:'',category:'grammar',date:new Date().toISOString().slice(0,10),description:'',body:'<p>Begin writing your article here.</p>',image:'',image_alt:'',image_caption:'',status:'draft'};fill();renderList()}
function fill(){let a=current;$('title').value=a.title||'';$('category').value=a.category||'grammar';$('date').value=a.date||'';$('description').value=a.description||'';$('body').innerHTML=a.body||'<p></p>';$('caption').value=a.image_caption||'';$('alt').value=a.image_alt||'';$('image').value='';$('heading').textContent=a.id?'Edit article':'Create an article';$('status').textContent=(a.status==='published'?'Published':'Draft')+(a.id?' · '+a.slug:' · Unsaved');$('previewBox').classList.add('hidden');dirty=false;renderList()}
function load(a){current=JSON.parse(JSON.stringify(a));fill()}
function collect(){return {...current,title:$('title').value.trim(),category:$('category').value,date:$('date').value,description:$('description').value.trim(),body:$('body').innerHTML,image_caption:$('caption').value.trim(),image_alt:$('alt').value.trim()}}
async function save(status){let a=collect();a.status=status||a.status||'draft';if(!a.title){toast('Please enter an article title.');$('title').focus();return}if(!a.date){toast('Please choose a publication date.');return}try{current=await api('/api/save',{method:'POST',body:JSON.stringify(a)});articles=await api('/api/articles');fill();toast(status==='published'?'Article saved and marked published.':'Draft saved locally.')}catch(e){toast(e.message)}}
$('new').onclick=blank;$('save').onclick=()=>save('draft');$('publish').onclick=()=>save('published');$('delete').onclick=async()=>{if(!current.id){blank();return}if(!confirm('Delete this locally saved article?'))return;await api('/api/delete',{method:'POST',body:JSON.stringify({id:current.id})});articles=await api('/api/articles');blank();toast('Article deleted.')};
$('export').onclick=async()=>{try{await save(current.status||'draft');let r=await fetch('/api/export');if(!r.ok)throw Error('Export failed');let blob=await r.blob(),u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download='yohaku-neocities-export.zip';a.click();URL.revokeObjectURL(u);toast('Website export downloaded.')}catch(e){toast(e.message)}};
$('preview').onclick=()=>{let a=collect();let box=$('previewBox');box.innerHTML='<div class="status">ARTICLE PREVIEW · APPROXIMATE EDITOR VIEW</div><h1>'+escapeHtml(a.title||'Untitled')+'</h1><p>'+escapeHtml(a.description)+'</p><hr>'+a.body;box.classList.toggle('hidden')};function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
document.querySelectorAll('[data-cmd]').forEach(b=>b.onclick=()=>{document.execCommand(b.dataset.cmd,false,null);$('body').focus()});document.querySelectorAll('[data-block]').forEach(b=>b.onclick=()=>{document.execCommand('formatBlock',false,b.dataset.block);$('body').focus()});$('link').onclick=()=>{let u=prompt('Enter the link URL');if(u)document.execCommand('createLink',false,u)};$('quote').onclick=()=>document.execCommand('formatBlock',false,'blockquote');$('jp').onclick=()=>{let s=prompt('Japanese sentence or expression:','日本語の例文');if(s===null)return;let t=prompt('Reading (optional):','');let tr=prompt('Natural translation (optional):','');insertHtml('<div class="jp-example"><p><strong>'+escapeHtml(s)+'</strong></p>'+(t?'<p><small>'+escapeHtml(t)+'</small></p>':'')+(tr?'<p>'+escapeHtml(tr)+'</p>':'')+'</div><p><br></p>')};$('callout').onclick=()=>{let t=prompt('Callout text:');if(t)insertHtml('<aside class="cms-callout"><p>'+escapeHtml(t)+'</p></aside><p><br></p>')};$('table').onclick=()=>insertHtml('<table><tbody><tr><th>Heading</th><th>Heading</th></tr><tr><td>Content</td><td>Content</td></tr></tbody></table><p><br></p>');$('hr').onclick=()=>insertHtml('<hr><p><br></p>');$('clear').onclick=()=>document.execCommand('removeFormat');function insertHtml(h){$('body').focus();document.execCommand('insertHTML',false,h)}
$('image').onchange=async e=>{let f=e.target.files[0];if(!f)return;let fd=new FormData();fd.append('file',f);try{let r=await fetch('/api/image',{method:'POST',body:fd}),d=await r.json();if(!r.ok)throw Error(d.error);current.image=d.url;toast('Image copied into your local media library.')}catch(err){toast(err.message)}};
['title','category','date','description','caption','alt'].forEach(id=>$(id).addEventListener('input',()=>{dirty=true}));$('body').addEventListener('input',()=>dirty=true);
(async()=>{try{articles=await api('/api/articles');renderList();blank()}catch(e){toast(e.message)}})();window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
</script></body></html>'''

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args): pass
 def send(self,code,data,typ='application/json'):
  b=data if isinstance(data,bytes) else data.encode('utf-8'); self.send_response(code); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def do_GET(self):
  path=urlparse(self.path).path
  if path in ('/','/admin'): self.send(200,UI,'text/html; charset=utf-8')
  elif path=='/api/articles': self.send(200,json.dumps(read_articles(),ensure_ascii=False))
  elif path=='/api/export':
   tmp=build_export(); mem=io.BytesIO()
   with zipfile.ZipFile(mem,'w',zipfile.ZIP_DEFLATED) as z:
    for f in tmp.rglob('*'):
     if f.is_file(): z.write(f,f.relative_to(tmp))
   shutil.rmtree(tmp,ignore_errors=True); self.send(200,mem.getvalue(),'application/zip')
  else: self.send(404,json.dumps({'error':'Not found'}))
 def do_POST(self):
  path=urlparse(self.path).path
  if path=='/api/image':
   n=int(self.headers.get('Content-Length','0')); raw=self.rfile.read(n); boundary=self.headers.get('Content-Type','').split('boundary=')[-1].encode(); parts=raw.split(b'--'+boundary)
   try:
    part=next(x for x in parts if b'filename=' in x); head,content=part.split(b'\r\n\r\n',1); content=content.rsplit(b'\r\n',1)[0]; name=re.search(rb'filename="([^"]+)"',head).group(1).decode('utf-8','ignore'); suffix=Path(name).suffix.lower(); suffix=suffix if suffix in ('.jpg','.jpeg','.png','.gif','.webp','.svg') else '.jpg'; safe=re.sub(r'[^a-zA-Z0-9_-]','-',Path(name).stem)[:45] or 'image'; dest=UPLOADS/(safe+suffix); i=1
    while dest.exists(): dest=UPLOADS/(safe+f'-{i}'+suffix); i+=1
    dest.write_bytes(content); self.send(200,json.dumps({'url':'/images/'+dest.name}))
   except Exception as e: self.send(400,json.dumps({'error':'Could not upload image: '+str(e)}))
  elif path in ('/api/save','/api/delete'):
   try:
    data=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0')))); items=read_articles()
    if path.endswith('delete'):
     items=[a for a in items if a.get('id')!=data.get('id')]; save_articles(items); self.send(200,'{}'); return
    title=data.get('title','').strip(); category=data.get('category')
    if category not in CATS: raise ValueError('Choose a valid category.')
    slug=slugify(title); existing=next((a for a in items if a.get('id')==data.get('id') and data.get('id')),None)
    if any(a.get('category')==category and a.get('slug')==slug and (not existing or a.get('id')!=existing.get('id')) for a in items): slug+='-'+datetime.datetime.now().strftime('%H%M%S')
    obj={k:data.get(k,'') for k in ('title','category','date','description','body','image','image_alt','image_caption','status')}; obj['slug']=slug; obj['id']=existing['id'] if existing else datetime.datetime.now().strftime('%Y%m%d%H%M%S%f')
    if existing: items[items.index(existing)]=obj
    else: items.append(obj)
    save_articles(items); self.send(200,json.dumps(obj,ensure_ascii=False))
   except Exception as e: self.send(400,json.dumps({'error':str(e)}))
  else: self.send(404,json.dumps({'error':'Not found'}))

def main():
 server=ThreadingHTTPServer(('127.0.0.1',8765),Handler); print('\n余白 Offline Publisher is running.\nOpen http://127.0.0.1:8765 in your browser.\nClose this window to stop the publisher.\n');
 try: server.serve_forever()
 except KeyboardInterrupt: pass
 server.server_close()
if __name__=='__main__': main()
