"""Stage the existing public repository in a fresh directory. Never push commits."""
from pathlib import Path
import hashlib,os,re,shutil,subprocess,sys,urllib.request
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urlsplit
ROOT=Path.cwd().resolve()
OUT=ROOT/'_site'
def required(path):
 if not path.is_file() or not path.resolve().is_relative_to(ROOT) or path.is_symlink():raise ValueError('missing or linked file: '+str(path))
class Links(HTMLParser):
 def __init__(self):
  super().__init__();self.urls=[];self.ids=set()
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.add(a['id'])
  if tag=='a' and a.get('href'):self.urls.append(a['href'])
  if tag=='img' and a.get('src'):self.urls.append(a['src'])
def stage():
 if OUT.exists():raise ValueError('Use a clean checkout without _site')
 for f in ['CNAME','index.html','sitemap.xml','robots.txt','lawyer.png']:required(ROOT/f)
 if (ROOT/'CNAME').read_text().strip().lower() not in ('orbitlaw.co.kr','www.orbitlaw.co.kr'):raise ValueError('Check CNAME')
 args=sys.argv[1:]
 if os.getenv('GITHUB_ACTIONS')=='true' and not args:args=['--rss','live']
 subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('build.py')),str(ROOT),str(OUT),*args],check=True)
 tracked=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
 for rel in filter(None,tracked):
  if rel.startswith(('_','.')) or rel.split('/')[0] in ('maintenance','law1st'):continue
  if rel.endswith('.html') and (not (OUT/rel).exists()) and not re.fullmatch(r'naver[a-z0-9]+[.]html',rel):continue
  f=ROOT/rel
  if rel not in ('CNAME','robots.txt','BingSiteAuth.xml') and f.suffix.lower() not in ('.html','.png','.jpg','.jpeg','.webp','.gif','.svg','.js','.css','.ico','.pdf','.woff2','.webmanifest','.ttf','.woff','.avif'): continue
  required(f)
  if not (OUT/rel).exists():
   (OUT/rel).parent.mkdir(exist_ok=True,parents=True)
   shutil.copy2(f,OUT/rel)
 docs={}
 for f in OUT.glob('*.html'):
  if not re.fullmatch(r'(guide|about|index|issues?|questions?|cases?|insight|practice|reading|diary)(-[a-z0-9-]+)?\.html',f.name):continue
  parser=Links();parser.feed(f.read_text());docs[f.name]=parser
 for name,p in docs.items():
  for link in p.urls:
   u=urlsplit(link)
   if u.scheme or u.netloc:continue
   dest=u.path.lstrip('/') or name
   if not (OUT/dest).is_file():raise ValueError('missing asset: '+dest)
   if u.fragment and dest in docs and u.fragment not in docs[dest].ids and not name.startswith('insight'):raise ValueError('broken anchor: '+link)
 for e in ET.parse(OUT/'sitemap.xml').findall('.//{*}loc'):
  if (urlsplit(e.text).path.lstrip('/') or 'index.html') not in docs:raise ValueError(e.text)
 from indexnow import prepare,plan
 key=os.getenv('ORBIT_INDEXNOW_KEY','')
 prepare(OUT,key)
 h=hashlib.sha256()
 for f in sorted(OUT.rglob('*')):
  if f.is_file():h.update(f.relative_to(OUT).as_posix().encode()+b'\0'+hashlib.sha256(f.read_bytes()).digest())
 token=h.hexdigest()
 (OUT/'orbit-version.txt').write_text(token+'\n')
 changed=True
 if os.getenv('GITHUB_EVENT_NAME')=='schedule':
  try:
   with urllib.request.urlopen('https://orbitlaw.co.kr/orbit-version.txt',timeout=15) as r:changed=r.read(128).strip()!=token.encode()
  except OSError:pass
 if os.getenv('GITHUB_OUTPUT'):
  import json
  urls=[]
  if key and changed:
   try:urls=plan(OUT)
   except (ValueError,OSError,AttributeError):print('::warning::IndexNow comparison unavailable. No notification.')
  if key:print('IndexNow changed URLs:',len(urls))
  with open(os.environ['GITHUB_OUTPUT'],'a') as f:
   print('changed='+str(changed).lower(),file=f)
   print('revision='+token,file=f)
   print('urls='+json.dumps(urls),file=f)
 print('Site verified. Deploy:',changed)
if __name__=='__main__':stage()
