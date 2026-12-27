"""Audit curated Naver links. RSS must never add or edit a public article."""
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
from html.parser import HTMLParser
from email.utils import parsedate_to_datetime
from datetime import timezone,timedelta
import html,re,json,time
ROOT=Path(__file__).resolve().parent
FEED='https://rss.blog.naver.com/shin_hansol.xml'
LIMIT=4000000
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def fetch():
 for attempt in range(3):
  try:
   with urlopen(Request(FEED,headers={'User-Agent':'OrbitlawRSS/1.0 (+https://orbitlaw.co.kr/)'}),timeout=22) as r:
    if urlsplit(r.geturl()).hostname!='rss.blog.naver.com':raise ValueError('unexpected feed host')
    return r.read(LIMIT+1)
  except OSError:
   if attempt==2:raise
   time.sleep(3*(attempt+1))
class Text(HTMLParser):
 def __init__(self):
  super().__init__();self.parts=[];self.skipped=False
 def handle_starttag(self,tag,attrs):
  if tag in ('script','style','iframe'):self.skipped=True
 def handle_endtag(self,tag):
  if tag in ('script','style','iframe'):self.skipped=False
 def handle_data(self,s):
  if not self.skipped:self.parts.append(s)
def plain(s):
 p=Text();p.feed(html.unescape(s or ''));p.close()
 return ' '.join(' '.join(p.parts).replace('\u200b','').split())
def summary(text):
 text=re.sub(r'^\s*(?:\[?(?:사건\s*)?핵심\s*요약\]?\s*|사건의 요지\s*|Q[.]\s*)+','',text)
 text=re.split(r'(?:https?://|[0-9]{2,3}-[0-9]{3,4}-[0-9]{4}|[\w.-]+@[\w.-]+)',text)[0].strip()
 ends=[m.end() for m in re.finditer(r'[.?!。](?=\s|$)',text[:161]) if 26<=m.end()<=160]
 if ends:return text[:ends[-1]]
 return text if len(text)<=160 else text[:157].rsplit(' ',1)[0]+'…'
def norm(s):return re.sub(r'[\s\u200b#·_\-]','',s).lower()
RULES={
 'electronic-finance':'전자금융거래법 전금법 장집 접근매체 통장대여 대포통장 계좌대여 통장양도 장대여',
 'labor':'부당해고 근로자성 근로계약 직장내괴롭힘 임금체불 노동청 퇴직금 소청 징계 노동위원회 근로감독관 노무 해고예고',
 'injury':'산재 산업재해 업무상재해 요양불승인 장해급여 근로복지공단 업무상질병 보험금 사고부담금 의료과실 의료소송 후유장해 치료비 교통사고',
 'business':'공사대금 법인등기 공동주택 집합건물 입주자대표 건설분쟁 기업자문 하도급 기업법무 가맹계약 동업계약 영업금지 납품대금 위탁관리 상가임대차 보조금환수',
 'civil':'대여금 채권추심 강제집행 가압류 가처분 지급명령 전세권 보증금 임대차 차용증 청구이의 사해행위 채무부존재 명도 약정금 손해배상 임대인',
 'criminal':'형사 형사공탁 피의자 경찰조사 검찰조사 구속 영장 체포 압수수색 무죄 상해죄 사기죄 횡령죄 집행유예 불송치 고소장 음주운전 공범 특수폭행 보이스피싱 증인신문 경찰출석 수사기관 형사소송'
}
def classify(title,tags):
 t=norm(title);labels=norm(' '.join(tags))
 if any(w in t+labels for w in RULES['electronic-finance'].split()):return ['electronic-finance','criminal']
 scores={k:sum(5 if w in t else 2 if w in labels else 0 for w in v.split()) for k,v in RULES.items()}
 order=sorted(scores,key=scores.get,reverse=True)
 if not scores[order[0]] or scores[order[0]]==scores[order[1]]:return []
 return [order[0]]
def kind(category,title):
 s=norm(category)
 if s in ('변호사일기','일기','변호사의일기') or norm(title).startswith('[변호사일기]'):return '변호사 일기'
 if re.search('수행사례|성공사례|승소사례',s) or re.match(r'^\[(수행|성공|승소)사례',norm(title)):return '수행사례'
 if '실무쟁점' in s:return '실무쟁점'
 return '블로그'
def get_rows(data,config=None):
 if not data or len(data)>LIMIT or b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():raise ValueError('invalid XML')
 root=ET.fromstring(data.decode('utf-8-sig'));ch=root.find('channel')
 if ch is None or urlsplit(ch.findtext('link','')).hostname!='blog.naver.com' or urlsplit(ch.findtext('link','')).path.rstrip('/')!='/shin_hansol':raise ValueError('wrong blog')
 config=config if config is not None else read('settings.json')
 curated={i['id']:i for i in read('blog.json')}
 baseline=set(config['baseline']);omit=set(config['exclude']);manual=config['overrides']
 result=[];seen=set();dates=[]
 for el in ch.findall('item'):
  url=urlsplit(el.findtext('link',''))
  m=re.fullmatch(r'/shin_hansol/([0-9]{9,14})/?',url.path)
  if not m or url.scheme not in ('http','https') or url.hostname!='blog.naver.com' or el.findtext('author','shin_hansol').strip()!='shin_hansol':raise ValueError('unexpected post source')
  idx=m[1]
  if idx in seen:continue
  seen.add(idx)
  stamp=parsedate_to_datetime(el.findtext('pubDate')).astimezone(timezone(timedelta(hours=9)))
  dates.append(stamp.date().isoformat())
  cat=plain(el.findtext('category'));title=plain(el.findtext('title'))[:220]
  if not title:raise ValueError('empty title')
  tags=list(dict.fromkeys(x.strip(' #')[:60] for x in plain(el.findtext('tag')).split(',') if x.strip(' #')))
  k=kind(cat,title)
  if idx in omit or '홈페이지제외' in map(norm,tags) or re.search('월간궤도|공지사항|비공개',norm(cat)) or '월간궤도' in norm(title):continue
  old=curated.get(idx)
  if idx in baseline and not old:continue
  if not old and not re.search('변호사노트|실무쟁점|수행사례|승소사례|성공사례|일기|지난글|법률정보',norm(cat)):continue
  # Older exports carried "original" and "topics". Current links are keyed by ID.
  same=old and plain(old.get('original') or old['title'])==title
  topics=old.get('topics') if same else None
  if topics is None:topics=classify(title,tags)
  if idx in manual:topics=manual[idx]
  if not isinstance(topics,list) or set(topics)-set(RULES):raise ValueError('unknown topic')
  if k=='변호사 일기':topics=[]
  hints=old['tags'] if same else []
  tags=list(dict.fromkeys([*tags,*[s for s in hints if s in ('전금법','업무폰')]]))
  extract=(old.get('summary') if same else '') or summary(plain(el.findtext('description')))
  result.append(dict(id=idx,title=old['title'] if same else title,kind=k,date=stamp.date().isoformat(),sort=stamp.isoformat(),summary=extract,topics=topics,match=old['match'] if old else '',tags=tags))
 if not dates:raise ValueError('empty public feed')
 # Only explicitly curated older posts survive a rolling feed. A gap inside the feed hides the post.
 if len(seen)>=50:
  for i in curated.values():
   if i['id'] not in seen|omit and i['date']<min(dates):
    result.append(dict(i,sort=i['date'],outside_feed=True,topics=i.get('topics',classify(i['title'],i['tags'])),summary=i.get('summary',''),kind='수행사례' if i['match'].startswith('case-') else '실무쟁점' if i['match'] else '블로그'))
 if not result:raise ValueError('no applicable posts, inspect feed and categories before deployment')
 return sorted(result,key=lambda i:i['sort'],reverse=True)

def audit(data,links):
 """Report live IDs, separately from old links outside the rolling window."""
 rows=get_rows(data)
 live={r['id']:r for r in rows if not r.get('outside_feed')}
 found=set(live)&set(links)
 missing=set(links)-found
 if any(live[k]['match'] and live[k]['match']!=links[k] for k in found):
  raise ValueError('Naver link mismatch')
 print(f'Naver RSS: {len(found)}/{len(links)} curated links in feed, {len(missing)} outside or unavailable. No automatic imports.')
 return found
