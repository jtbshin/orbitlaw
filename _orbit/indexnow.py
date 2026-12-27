"""Optional IndexNow. Never sends without --send and a verified live manifest."""
import hashlib,json,os,re,sys,time
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from xml.etree import ElementTree as ET
BASE='https://orbitlaw.co.kr/'
def digest(site):
 result={}
 for entry in ET.parse(site/'sitemap.xml').findall('.//{*}loc'):
  u=entry.text
  if not re.fullmatch(r'https://orbitlaw[.]co[.]kr/(?:[a-z0-9-]+[.]html)?',u):raise ValueError('Unexpected public URL')
  path=site/(u[len(BASE):] or 'index.html')
  result[u]=hashlib.sha256(path.read_bytes()).hexdigest()
 return result
def prepare(site,key):
 if not key:return
 if not re.fullmatch('[a-fA-F0-9]{32,64}',key):raise ValueError('Use a dedicated public IndexNow verification value of 32 to 64 hex digits')
 (site/(key+'.txt')).write_text(key)
 (site/'orbit-pages.json').write_text(json.dumps(digest(site),sort_keys=True))
def delta(old,new):
 return sorted(u for u in set(old)|set(new) if old.get(u)!=new.get(u) and re.fullmatch(r'https://orbitlaw[.]co[.]kr/(?:[a-z0-9-]+[.]html)?',u))
def download(path):
 with urlopen(Request(BASE+path,headers={'Cache-Control':'no-cache'}),timeout=12) as r:
  if r.geturl()!=BASE+path:raise ValueError('Check the canonical host')
  return r.read(1000000)
def plan(site):
 new=json.loads((site/'orbit-pages.json').read_text())
 try:old=json.loads(download('orbit-pages.json'))
 except HTTPError as ex:
  if ex.code!=404:raise
  old={}
 return delta(old,new)
def publish(key,urls,token):
 if not re.fullmatch('[a-fA-F0-9]{32,64}',key) or not re.fullmatch('[a-f0-9]{64}',token):raise ValueError('invalid deployment')
 if not urls:return
 if not all(re.fullmatch(r'https://orbitlaw[.]co[.]kr/(?:[a-z0-9-]+[.]html)?',u) for u in urls):raise ValueError('unexpected host')
 for i in range(8):
  try:
   suffix='?revision='+token+'&attempt='+str(i)
   if download('orbit-version.txt'+suffix).decode().strip()==token and download(key+'.txt'+suffix).decode().strip()==key:break
  except OSError:pass
  if i<7:time.sleep(12)
 else:raise ValueError('Deployment or public key has not reached the site. No submission.')
 payload=json.dumps(dict(host='orbitlaw.co.kr',key=key,keyLocation=BASE+key+'.txt',urlList=urls)).encode()
 with urlopen(Request('https://api.indexnow.org/indexnow',data=payload,headers={'Content-Type':'application/json; charset=utf-8'}),timeout=20) as r:
  if r.status not in (200,202):raise ValueError('Unexpected IndexNow status')
  note=f'IndexNow HTTP {r.status} · {len(urls)} URL(s)'
  print(note)
  if os.getenv('GITHUB_STEP_SUMMARY'):
   with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as log:print(note,file=log)
if __name__=='__main__':
 if sys.argv[1:]!=['--send']:raise SystemExit('Requires explicit --send after deployment')
 publish(os.environ['ORBIT_INDEXNOW_KEY'],json.loads(os.environ['ORBIT_URLS']),os.environ['ORBIT_REV'])
