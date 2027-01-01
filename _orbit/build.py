"""Build a reviewable static overlay from a local Orbitlaw site. Python 3.10+."""
import publish
import argparse, json, re, html, copy
from pathlib import Path
from html.parser import HTMLParser
from xml.etree import ElementTree
from collections import defaultdict

here = Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument("source",type=Path)
parser.add_argument("output",type=Path)
parser.add_argument('--rss',help='Audit a local XML file or fetch the live feed (live). Never republish feed entries.')
args=parser.parse_args()
src,out=args.source.resolve(),args.output.resolve()
if src==out or (out.exists() and any(out.iterdir())): raise SystemExit('별도의 빈 출력 폴더를 지정하세요.')
topics=json.loads((here/'topics.json').read_text())
BASE='https://orbitlaw.co.kr/'
LAW='https://www.law1st.co.kr/content/sub02_5'
E=html.escape
def url(name):return BASE+('' if name=='index' else name+'.html')
def norm(s):return ' '.join(s.split())
def encode(x):return json.dumps(x,ensure_ascii=False,indent=2).replace('</','<\\/')
ld_re=re.compile(r'<script type="application/ld\+json">(.*?)</script>',re.S)
def clean(s):
 return re.sub(r'<!-- Orbit start [a-z]+ -->.*?<!-- Orbit end -->','',s,flags=re.S)
def block(k,s):return f'<!-- Orbit start {k} -->'+s+'<!-- Orbit end -->'
def add(s,at,value):
 if s.count(at)!=1:raise ValueError('삽입 위치 확인 '+at)
 return s.replace(at,value+at,1)
class Info(HTMLParser):
 def __init__(self,s):
  self.site_tags=[]
  super().__init__(); self.title='';self.desc='';self.active=False;self.canonical='';self.feed(s)
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if (tag=='link' and 'icon' in (a.get('rel') or '').lower().split()) or (tag=='meta' and a.get('property')=='og:site_name'):
   self.site_tags.append(self.get_starttag_text())
  if tag=='title':self.active=True
  if tag=='meta' and a.get('name')=='description':self.desc=a.get('content','')
  if tag=='link' and a.get('rel')=='canonical':self.canonical=a['href']
 def handle_endtag(self,tag):
  if tag=='title':self.active=False
 def handle_data(self,s):
  if self.active:self.title+=s
groups={'case':('수행사례','cases'),'issue':('실무 쟁점','issues'),'insight':('월간 궤도','insight')}
lists={file:label for label,file in groups.values()}
groups['question']=('법률질문','questions')
names=['index',*lists]
# Only files in the public sitemap or explicitly designated for publication are eligible.
urls=[e.text for e in ElementTree.parse(src/'sitemap.xml').findall('.//{*}loc')]
if any(not u.startswith(BASE) for u in urls):raise ValueError('다른 도메인 확인')
refs=defaultdict(list)
for slug,t in topics.items():
 for entry in t['docs']:
  n=entry.split('#')[0]
  if not re.fullmatch('(case|insight|issue|question)-[0-9]+',n):raise ValueError(n)
  refs[n].append(slug)
  if url(n) not in urls:urls.append(url(n))
def topic(slug):return 'practice-'+slug
for u in urls:
 n=u[len(BASE):].removesuffix('.html') or 'index'
 if n in ["reading","diary","questions"] or n in names or n in map(topic,topics):continue
 if not re.fullmatch('(case|insight|issue|question)-[0-9]+',n):raise ValueError('새 URL 유형 확인 '+n)
 names.append(n)
for f in src.glob('insight-*.html'):
 if re.fullmatch('insight-00[1-7]',f.stem) and f.stem not in names:names.append(f.stem)
legacy=set(names)
posts=publish.discover(src,names,topics,refs,url)
raw={k:clean((src/(k+'.html')).read_text()) for k in names}
if 'id="orbit-v2"' in raw["index"]:raise SystemExit("개편 전 원본 폴더로 실행하세요. 사용법은 README 참고")
ga=re.search(r'<script async src="https://www.googletagmanager.com/gtag/.*?</script>\s*<script>.*?</script>',raw['index'],re.S)[0]
for n,p in posts.items():raw[n]=publish.normalize(n,raw[n],p,url,ga)
info={k:Info(s) for k,s in raw.items()}
if any(v.canonical!=url(k) for k,v in info.items()):raise ValueError('대표 URL 불일치')
indexLD=json.loads(ld_re.search(raw['index'])[1])
office,person,website=indexLD['@graph']
assert person['@id']==BASE+'#shinhansol'
profiles=json.loads((here/'profiles.json').read_text())
maps=profiles['individual_google_maps']
if maps and not maps.startswith(('https://www.google.com/maps','https://maps.app.goo.gl/','https://maps.google.com/')):raise ValueError('개인 프로필 링크 확인')
person['sameAs']=list(dict.fromkeys([*person['sameAs'],LAW,profiles['lawtalk']]+([maps] if maps else [])))
person['url']=url('about')
person['knowsAbout']=['형사 변호','전자금융거래법','대여금','강제집행','기업 자문','노동','산재','손해배상','이혼','상간자 손해배상','상속']
office['address']['postalCode']='42029'
# Keep the site's individual practitioner and local practice separate from the shared brand.
def ident(obj):return {'@id':obj['@id']}
def crumb(chain):
 return {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i,'name':label,'item':url(k)} for i,(k,label) in enumerate(chain,1)]}
def attach(s,items):
 return add(s,'</head>',block('graph','<script type="application/ld+json">'+encode({'@context':'https://schema.org','@graph':items})+'</script>'))
# Related reading is bidirectional. Existing hand-written links take priority.
reading_links=defaultdict(list)
for post,details in posts.items():
 for target in details['meta'].get('orbit-related','').split():
  if target not in posts or target==post:
   raise ValueError('Check related article: '+post+' -> '+target)
  for a,b in ((post,target),(target,post)):
   if b not in reading_links[a]:reading_links[a].append(b)

def listing_title(n,title):
 if n.startswith('case-') and ' — ' in title:
  a,b=title.split(' — ',1)
  return '<span class="split-name">'+E(a)+'<span> — '+E(b)+'</span></span>'
 return E(title)

def related_groups(docs):
 rows=[]
 for kind,heading in [('case','수행사례'),('issue','실무쟁점'),('question','법률질문'),('insight','월간 궤도')]:
  entries=[e for e in docs if e.startswith(kind+'-')]
  if entries:
   rows.append(f'<div class="article-set"><h3>{heading} <small>{len(entries)}편</small></h3><div>'+''.join(doclink(e) for e in entries)+'</div></div>')
 return ''.join(rows)

def doclink(entry):
 n,_,anchor=entry.partition('#')
 if n.startswith('question-'):
  old=posts[n]['meta'].get('orbit-anchor','')
  if old and not re.fullmatch(r'faq-[a-z0-9-]+',old):raise ValueError('Invalid anchor: '+old)
  attrs=f' id="{old}" style="scroll-margin-top:24px"' if old else ''
  return f'<a{attrs} href="{n}.html">{E(posts[n]["title"])} →</a>'
 name=('압수된 휴대폰을 돌려받는 법 · 월간 궤도 제7호' if anchor else re.sub('^\\[.*?\\] *','',info[n].title.split('|')[0].strip()))
 return '<a href="'+n+'.html'+('#'+anchor if anchor else '')+'">'+listing_title(n,name)+'</a>'
def cross(n):
 related=refs.get(n,[])
 if not related:return block('back','<aside class="read-next"><a href="about.html">신한솔 변호사</a> · <a href="reading.html">글 모아보기</a><br></aside>')
 links=''.join(f'<a href="{topic(slug)}.html">{E(topics[slug]["name"])} 안내 →</a>' for slug in related)
 return block('back','<aside class="read-next"><a href="about.html">신한솔 변호사</a> · 대구 로퍼스트법률사무소'+links+'</aside>')
result={}
for n,s in raw.items():
 data=info[n]; chain=[('index','신한솔 변호사')]
 if n=='index':
  s=ld_re.sub(lambda m:'<script type="application/ld+json">\n'+encode(indexLD)+'\n</script>',s,count=1)
  s=s.replace('기업법무·민사소송 업무와','기업법무·민사소송·이혼·상간·상속 업무와')

  result[n]=s;continue
 if n.startswith('insight'):
  result[n]=add(s,'</head>','<meta name="robots" content="noindex,follow">');continue
 if n in lists:
  main={'@type':'CollectionPage','name':lists[n],'url':url(n),'isPartOf':ident(website)}
 else:
  typ=n.split('-')[0];label,file=groups[typ];chain.append((file,label))
  m=ld_re.search(s)
  if m:
   prior=json.loads(m[1])
   if prior.get('@type')!='Article' or prior['author']['@id']!=person['@id']:raise ValueError('기존 글 스키마 확인 '+n)
   main=None
  else:
   main={'@type':'Article','headline':data.title.split('|')[0].strip(),'author':ident(person),'publisher':ident(office),'mainEntityOfPage':url(n),'url':url(n),'description':data.desc,'inLanguage':'ko-KR'}
  s=add(s,'</body>',cross(n))
 chain.append((n,posts[n]['title'] if n.startswith('question-') else data.title.split('|')[0].strip()))
 result[n]=attach(s,[person,office,website,crumb(chain)]+([main] if main else []))
template=(here/'practice.tpl').read_text()

for slug,t in topics.items():
 n=topic(slug);label=t['name'];title=t.get('title','대구 '+label+' | 신한솔 변호사')
 related=''.join('<a href="'+topic(x)+'.html">'+E(topics[x]['name'])+' →</a>' for x in t['also'])
 values=dict(title=title,ga=ga,desc=E(t['lead']),url=url(n),label=E(label if label!=t['heading'] else '신한솔 변호사'),heading=E(t['heading']).replace('\n','<br>'),sections=''.join('<section><h2>'+E(a)+'</h2><p>'+E(b)+'</p></section>' for a,b in t['sections']),links=related_groups(t['docs']),related=related,profile=LAW)
 page=re.sub(r'@@(\w+)@@',lambda m:values[m[1]],template)
 service={'@type':'Service','name':label,'serviceType':label,'provider':ident(person),'areaServed':'대구광역시','url':url(n),'description':t['lead']}
 result[n]=attach(page,[person,office,website,service,crumb([('index','신한솔 변호사'),(n,label)])])
# Never replace an unmanaged public file when a topic slug is already in use.
for slug in topics:
 old=src/(topic(slug)+'.html')
 if old.exists() and '<!-- Orbit practice -->' not in old.read_text():raise ValueError(str(old))
# Only explicitly linked posts. Publication and navigation are independent of Naver RSS.
blog=json.loads((here/'blog.json').read_text())
naver='https://blog.naver.com/shin_hansol/'
by_page={}
post_ids=set()
for entry in blog:
 key=entry['match']
 if not re.fullmatch(r'(case|issue)-[0-9]+', key) or key not in result or key in by_page:raise ValueError(key)
 if not re.fullmatch('[0-9]{9,14}',entry['id']) or entry['id'] in post_ids:raise ValueError('Check linked post')
 by_page[key]=entry
 post_ids.add(entry['id'])
# Include articles without a Naver version, too.
articles=[]
for n,p in posts.items():
 entry=dict(match=n,title=p['title'],kind=groups[n.split('-')[0]][0].replace(' ',''),tags=p['tags'],date=p['date'])
 if n in by_page:
  entry.update(by_page[n])
  entry['title']=p['title']
 elif p['meta'].get('orbit-naver') or p['nav']:
  source=p['meta'].get('orbit-naver') or p['nav'][0]
  if not re.fullmatch(re.escape(naver)+r'[0-9]{9,14}/?',source):raise ValueError('Check original Naver post '+n)
  entry['id']=source.rstrip('/').split('/')[-1]
  if entry['id'] in post_ids:raise ValueError('Duplicate Naver post '+n)
  post_ids.add(entry['id'])
  by_page[n]=entry
 articles.append(entry)
if args.rss:
 import feed
 links={a['id']:a['match'] for a in articles if a.get('id')}
 if args.rss=='live':
  try:feed.audit(feed.fetch(),links)
  except (OSError,ValueError,ElementTree.ParseError,TypeError,OverflowError) as ex:
   print('::warning::Naver RSS unavailable or invalid ('+type(ex).__name__+'). Curated links unchanged.')
 else:feed.audit(Path(args.rss).read_bytes(),links)
articles.sort(key=lambda a:(a['date'] or ('' if a['match'] in legacy else '9999'),posts[a['match']]['number'],a['match']),reverse=True)
def menu(mobile=False):
 pairs=[('#about','변호사 소개'),('#expertise','업무 분야'),('issues.html','실무쟁점'),('cases.html','수행사례'),('questions.html','법률질문')]
 if mobile:pairs.append(('reading.html','글 모아보기'))
 c=' onclick="closeMenu()"' if mobile else ''
 links=[f'<a href="{u}"{c}>{label}</a>' for u,label in pairs]
 links.append('<a class="'+('mobile' if mobile else 'nav')+'-cta" href="#contact"'+c+'>상담·선임 문의</a>')
 return ''.join(a if mobile else '<li>'+a+'</li>' for a in links)
def part(s,start,end,repl):
 i=s.index(start);j=s.index(end,i);return s[:i]+repl+s[j:]
s=result['index']
s=part(s,'<ul class="nav-links">','</ul>','<ul class="nav-links">'+menu())
s=part(s,'<div class="nav-mobile-menu"','</div>','<div class="nav-mobile-menu" id="mobileMenu">'+menu(True))
s=s.replace('id="hamburger"','id="hamburger" aria-label="메뉴 열기 또는 닫기" aria-controls="mobileMenu" aria-expanded="false"').replace("btn.classList.toggle('open');","btn.classList.toggle('open');btn.setAttribute('aria-expanded',String(menu.classList.contains('open')));").replace("document.getElementById('hamburger').classList.remove('open');","document.getElementById('hamburger').classList.remove('open');document.getElementById('hamburger').setAttribute('aria-expanded','false');").replace("btn.classList.remove('open');","btn.classList.remove('open');btn.setAttribute('aria-expanded','false');")
s=s.replace('1:1 사전 진단 신청</a>','상담 예약 및 선임 문의</a>')
profile_html='<a href="'+LAW+'">로퍼스트법률사무소 변호사 소개 ↗</a><a href="'+naver[:-1]+'">네이버 블로그 ↗</a><a href="'+E(profiles['lawtalk'])+'">로톡 프로필 ↗</a>'
if maps:profile_html+='<a href="'+E(maps)+'">구글 지도 ↗</a>'
toggle=re.search(r'<button class="about-toggle-btn"[^>]*>.*?</button>',s)[0]
s=s.replace(toggle,toggle+block('bio','<div class="profile-more">'+profile_html+'</div>'))
guides=[
 ('criminal','조사 출석을 요구받았거나 재판을 앞두고 있다면, 진술과 기록을 어느 순서로 확인할지 살펴봅니다.','electronic-finance','전자금융거래법 · 계좌 전달과 알선'),
 ('labor','사직과 해고를 가르는 대화, 실제 근무 방식, 징계 사유와 소명자료를 함께 살펴봅니다.','issue-001','헤어디자이너의 퇴직금과 근로자성'),
 ('injury','일하다 다친 경위와 진료기록, 공단 결정서나 보험사가 보낸 청구서를 대조합니다.','issue-002','음주운전 사고부담금과 상해 인정 여부'),
 ('business','계약서와 실제 거래가 달랐던 지점부터 미수금 회수와 강제집행까지 검토합니다.','civil','대여금 · 계약과 강제집행'),
 ('family','협의이혼 · 조정이혼 · 재산분할 · 상간자 손해배상 · 상속재산분할 · 유류분','issue-004',info['issue-004'].title.split('|')[0].strip())]
featured={'criminal':'question-004','labor':'question-006','injury':'question-007','business':'question-009','family':'question-014'}
cards=''
for i,(k,copy,sub,cap) in enumerate(guides,1):
 dest=topic(sub) if sub in topics else sub
 name=E(topics[k]['name'])
 key='실무쟁점' if dest.startswith('issue-') else '세부 업무'
 q=featured[k]
 if q not in topics[k]['docs']:raise ValueError('Check featured question: '+q)
 cards+=f"""<div class="expertise-card" id="field-{k}">
 <p class="expertise-num">{i:02}</p>
 <h3 class="expertise-name"><button type="button" aria-expanded="false" aria-controls="detail-{k}">{name}</button><a href="{topic(k)}.html">{name}</a></h3>
 <div class="expertise-desc" id="detail-{k}"><span class="expertise-copy">{E(copy)}</span>
 <div class="field-list"><a href="{dest}.html"><small>{key}</small><span>{E(cap)}</span></a>
 <a href="{q}.html"><small>법률질문</small><span>{E(posts[q]['title'])}</span></a></div>
 <a class="field-view" href="{topic(k)}.html">{name} →</a></div></div>"""
s=part(s,'<div class="expertise-grid','</section>','<div class="expertise-grid fade-up">'+cards+'</div></div>')
s=part(s,'// 전문 분야 아코디언','</script>',"""document.querySelectorAll('.expertise-card').forEach(c=>{
 const b=c.querySelector('button');
 c.addEventListener('click',e=>{
  if(innerWidth>768||e.target.closest('a'))return;
  b.setAttribute('aria-expanded',String(c.classList.toggle('active')));
 });
});
""")
cases=s[s.index('<section id="cases">'):s.index('</section>',s.index('<section id="cases">'))+10]
notes='<section id="practical"><div class="practical-bridge fade-up"><div><p class="section-label">Practice Notes</p><h2 class="section-title" style="color:var(--burgundy);margin-bottom:0">실무 쟁점</h2></div><div class="practical-side">'
for a in [x for x in articles if x['match'].startswith('issue-')][:3]:
 n=a['match']
 category=E({'issue-001':'노동','issue-002':'보험','issue-003':'임대차','issue-004':'상속'}.get(n,a['kind']))
 notes+=f'<a href="{n}.html" class="practical-latest"><span class="practical-latest-meta">{category}</span><span class="practical-latest-title">'+E(info[n].title.split('|')[0].strip())+'</span></a>'
notes+='<a href="issues.html" class="practical-link">실무 쟁점 전체 보기 →</a></div></div></section>'
questions=[dict(href=a['match']+'.html',title=a['title'],label=posts[a['match']]['label'],desc=posts[a['match']]['desc'],tags=a['tags']) for a in articles if a['match'].startswith('question-')]
questions.extend(publish.inline_questions(topics))
links='<section id="questions"><div class="section-inner"><p class="section-label">Questions &amp; Answers</p><h2 class="section-title">법률질문</h2><div class="insight-list fade-up">'
shown={n+'.html' for n in featured.values()}
for q in [q for q in questions if q['href'] not in shown][:3]:
 links+=f'<a class="insight-item" href="{E(q["href"])}"><span class="insight-date">{E(q["label"])}</span><span class="insight-title">{E(q["title"])}</span><span class="insight-arrow">→</span></a>'
links+='</div><div class="paper-bottom"><a class="practical-link" href="questions.html">법률질문 전체 보기 →</a><div id="reading"><a href="reading.html">수행사례 · 실무쟁점 · 법률질문 통합 검색 →</a></div></div></div></section>'
s=part(s,'<!-- PRACTICAL ISSUES -->','<section id="contact">',notes+cases+links)
s=s.replace('사전<br>진단','상담<br>문의').replace('1:1 사전진단','상담 문의')
s=s.replace('신한솔 변호사 | 대구<','대구 신한솔 변호사 | 로퍼스트법률사무소<').replace('신한솔 변호사 | 대구"','대구 신한솔 변호사 | 로퍼스트법률사무소"')
s=add(s,'</head>','<style id="orbit-v2">'+(here/'ui.css').read_text()+'</style><noscript><style>.fade-up{opacity:1;transform:none}</style></noscript>')
s=s.replace('/* ── INSIGHT (월간궤도) ── */','')
result['index']=s
for k,t in topics.items():
 n=topic(k)
 result[n]=result[n].replace('<section><h2>관련 글</h2></section>','')
def story(a):
 chips=''.join('<button class="tag" type="button" data-tag="'+E(tag)+'">#'+E(tag)+'</button>' for tag in a['tags'])
 n=a['match']
 anchor='post-'+a['id'] if a.get('id') else n
 detail='<span style="display:block;color:#595451;font-size:14px;line-height:1.75;margin-top:4px">'+E(info[n].desc)+'</span>'
 return '<article class="story" id="'+anchor+'"><small>'+E(a['kind'])+'</small><a href="'+n+'.html">'+listing_title(n,a['title'])+' →'+detail+'</a>'+chips+'</article>'
def question_story(q):
 chips=''.join(f'<button class="tag" type="button" data-tag="{E(tag)}">#{E(tag)}</button>' for tag in q['tags'] if tag!=q['label'])
 return f'<article class="story"><small>{E(q["label"])}</small><a href="{E(q["href"])}">{E(q["title"])} →<span class="excerpt">{E(q["desc"])}</span></a>{chips}</article>'
for n,label in [('reading','글 모아보기'),('questions','법률질문')]:
 if (src/(n+'.html')).exists():raise ValueError('경로 확인 '+n)
 groups2=(here/'find.tpl').read_text()
 if n=='questions':
  lead='형사사건과 민사소송, 기업 자문, 노동·산재 및 이혼·상간·상속에 관한 질문에 신한솔 변호사가 답합니다.'
  groups2=groups2.replace('제목 · 본문 미리보기 · 태그 검색','법률질문 검색').replace('형사공탁, 차용증, 퇴직금 등','경찰조사, 차용증, 산재 등')
 else:
  lead='수행사례와 실무쟁점, 법률질문을 함께 찾아보실 수 있습니다.'
  groups2+='<section class="group"><h2>수행사례와 실무쟁점</h2>'+''.join(story(a) for a in articles if not a['match'].startswith('question-'))+'</section>'
 groups2+='<section class="group" aria-label="법률질문">'+('<h2>법률질문</h2>' if n=='reading' else '')+''.join(question_story(q) for q in questions)+'</section>'
 vals=dict(ga=ga,url=url(n),title=label+' | 신한솔 변호사',desc=lead,heading=label,label='신한솔 변호사',profile=LAW)
 page=re.sub('<main>.*?</main>',lambda m:'<main>'+groups2+'</main>',template,flags=re.S)
 page=re.sub(r'@@(\w+)@@',lambda m:vals.get(m[1],m[0]),page)
 result[n]=attach(page,[person,office,website,{'@type':'CollectionPage','name':label,'url':url(n),'isPartOf':ident(website)},crumb([('index','신한솔 변호사'),(n,label)])])
import guide
guide.build((result,src,template,ga,LAW,naver,profiles,person,office,website,attach,crumb,url,ident,add))
summary=publish.enhance(result,topics,articles,posts,add)
categories=set(re.findall(r'data-category="([^"]+)"',result['cases']))
result['cases']=re.sub(r'<button class="filter-btn"[^>]*>([^<]+)</button>',lambda m:m[0] if m[1] in categories else '',result['cases'])
def footlinks(n):
 rows=[]
 for group in [
  [('index.html','첫 화면'),('about.html','신한솔 변호사'),('index.html#expertise','업무 분야')],
  [('cases.html','수행사례'),('issues.html','실무쟁점'),('questions.html','법률질문'),('reading.html','글 모아보기')],
  [('guide-criminal-lawyer.html','선임 안내'),('guide-fees.html','비용과 범위'),('index.html#contact','상담·선임 문의')]]:
  rows.append('<div>'+''.join(f'<a href="{u}">{label}</a>' for u,label in group if u!=n+'.html')+'</div>')
 return '<div class="foot-links" role="navigation" aria-label="둘러보기">'+''.join(rows)+'</div>'

for n,s in result.items():
 if not n.startswith('insight') and n!='index':
  s=s.replace('href="index.html#about"','href="about.html"')
 if n not in ('reading','diary') and n in legacy:
  s=s.replace('성공 사례','수행사례').replace('성공사례','수행사례').replace('Case Results','Selected Cases').replace('실무 쟁점','실무쟁점')
 if n in legacy:s=re.sub(r'(?:1:1 *)?사전 *진단(?: *신청(?:하기)?)?', '상담 예약 및 선임 문의',s)
 if n in posts:
  bl=by_page.get(n)
  if n.startswith('question-'):
   s=add(s,'</body>','<nav aria-label="법률질문 목록" style="margin:24px auto;max-width:760px;padding:0 5%"><a href="questions.html">← 법률질문 전체 보기</a></nav>')
  extras=('<a href="'+naver+bl['id']+'">네이버 원문 읽기 ↗</a><br>' if bl and naver+bl['id'] not in s else '')
  if '<!-- Orbit start back -->' in s:
   m=re.search(r'<!-- Orbit start back -->.*?<!-- Orbit end -->',s,re.S)[0]
   s=s.replace(m,'')
   recommended=[]
   for dest in reading_links[n]:
    if f'href="{dest}.html"' in s:continue
    title=E(posts[dest]['title'])
    recommended.append(f'<a href="{dest}.html">{title} →</a>')
   if recommended:
    extras+='<div><strong>함께 읽을 글</strong>'+''.join(recommended)+'</div>'
   m=m.replace('</aside>',extras+'</aside>').replace('#274354','#611e21')
   pos=next((mark for mark in ['<div class="case-cta">','<div class="cta">','<section class="cta">','<footer','</body>'] if mark in s),'</body>')
   s=s.replace(pos,m.replace('href="index.html#about"','href="about.html"')+pos,1)
 if n!='index' and not n.startswith('insight'):
  s=add(s,'</body>',footlinks(n))
  s=add(s,'</head>','<style>'+(here/'secondary.css').read_text()+'</style>')
 if n in ('index','cases'):
  s=add(s,'</head>','<style>'+(here/'cards.css').read_text()+'</style>')
 if n.startswith('insight'):s=raw[n].replace('</head>','<meta name="robots" content="noindex,follow"></head>').replace('1:1 사전 진단 신청하기','상담 예약 및 선임 문의')
 result[n]=s

out.mkdir(parents=True,exist_ok=True)
publish.render(result,topics,articles,posts,refs,person,office,website,url,add,encode,out,summary)
campaign_tag='<script src="campaign.js"></script>'
(out/'campaign.js').write_bytes((src/'campaign.js').read_bytes())
naver_tag='<script defer src="naver-conversion.js"></script>'
(out/'naver-conversion.js').write_bytes((src/'naver-conversion.js').read_bytes())
(out/'favicon.png').write_bytes((src/'favicon.png').read_bytes())
# Apply the homepage favicon and site name to both templates and older articles.
site_tags='\n'.join(info['index'].site_tags)+'\n'
for n,s in result.items():
 if n!='index':
  head,body=s.split('</head>',1)
  for tag in Info(head).site_tags:head=head.replace(tag,'')
  s=head+site_tags+'</head>'+body
 if campaign_tag not in s:s=add(s,'</head>',campaign_tag+'\n')
 if naver_tag not in s:s=add(s,'</head>',naver_tag+'\n')
 result[n]=s
# Publish without analytics on the notice page itself. Add the footer after rendering
# so the notice is not included in article text, schema, search or inquiry forms.
(out/'privacy.html').write_bytes((here/'privacy.html').read_bytes())
privacy_link='<a href="privacy.html" style="font-size:13px;font-weight:700;color:#eee9e1;text-decoration:underline;text-underline-offset:3px">개인정보 처리방침</a>'
for n,s in result.items():
 if n=='index' and '<div class="footer-right">' in s:
  s=s.replace('<div class="footer-right">','<div class="footer-right">'+privacy_link+'<br>',1)
 elif '<div class="foot-links" role="navigation" aria-label="둘러보기">' in s:
  marker='<div class="foot-links" role="navigation" aria-label="둘러보기"><div>'
  s=s.replace(marker,marker+privacy_link,1)
 if 'href="privacy.html"' not in s:
  s=add(s,'</body>','<div style="background:#302e2c;padding:16px 20px 32px;text-align:center">'+privacy_link+'</div>')
 result[n]=s
import presentation
presentation.apply(result, articles, posts, topics, refs, guides, featured, out)
for n,s in result.items():(out/(n+'.html')).write_text(s)
urls=[url(n) for n in result if not n.startswith("insight")]
(out/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{E(u)}</loc></url>\n' for u in urls)+'</urlset>\n')
# Disable stale links from curated article pages if the source was removed.
active=post_ids
for n,s in result.items():
 if n in legacy and n.startswith('issue-'):
  s=re.sub(r'<a [^>]*href="https://blog[.]naver[.]com/shin_hansol/([0-9]+)"[^>]*>.*?</a>',lambda m:m[0] if m[1] in active else '',s,flags=re.S)
  (out/(n+'.html')).write_text(s)
publish.verify(out,urls,posts,refs,url)
print('Local articles:',len(articles),'with Naver links:',len(by_page),'tags:',sum(len(a['tags']) for a in articles))
print(len(result),'documents,',len(urls),'URLs')

