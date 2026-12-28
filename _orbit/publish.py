"""Create search metadata from the same HTML we publish. No network dependencies."""
import html
import json
import re
from datetime import date
from html.parser import HTMLParser

BASE = 'https://orbitlaw.co.kr/'
E = html.escape
POST = re.compile(r'(case|issue|question)-([0-9]{3,})')
LD = re.compile(r'''<script\b[^>]*\btype\s*=\s*["']application/ld\+json["'][^>]*>(.*?)</script\s*>''',re.S|re.I)
TERMS = {
    'electronic-finance': '통장대여 체크카드 보이스피싱 전자금융 계좌명의 계좌대여 계좌전달 계좌알선 접근매체 지급정지',
    'labor': '근로자성 해고 퇴직금 임금체불 소청 징계 노동 부당전직',
    'injury': '산재 산업재해 보험 사고부담금 교통사고 장해 요양불승인 근로복지공단 손해배상',
    'criminal': '형사 경찰 공무집행방해 집행유예 공탁 공소장 구속 횡령 사기 죄 무죄 범행 음주운전 불송치 불기소 피고인',
    'business': '동업 공사대금 가처분 납품 하도급 영업금지 법인 주주 기업 상가',
    'family': '이혼 협의이혼 조정이혼 상간 상간자 위자료청구 재산분할 양육비 친권 상속 유류분 유언 상속재산분할',
    'civil': '대여금 차용증 지급명령 가압류 강제집행 임대차 전세 보증금 채권 민사 소멸시효'
}

def compact(s):
    return ' '.join(s.split())

class Text(HTMLParser):
    void = set('area base br col embed hr img input link meta param source track wbr'.split())
    skip = set('head script style noscript template form button svg nav footer iframe textarea select aside'.split())
    blocks = set('article div section li p br ul h1 h2 h3 h4 h5 main tr dt dd hr blockquote summary'.split())
    def __init__(self, source):
        super().__init__()
        self.stack = []
        self.answer_start = self.answer_end = None
        self.answer_parent = None
        self.text, self.head, self.first = [], [], []
        self.meta, self.canon, self.nav = {}, [], []
        self.feed(source)
        self.close()
        self.body = '\n'.join(filter(None,map(compact,''.join(self.text).splitlines())))
        self.heading = compact(''.join(self.head))
        self.intro = compact(''.join(self.first))
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta':
            self.meta[(a.get('name') or a.get('property') or '').lower()] = a.get('content') or ''
        if tag == 'link' and 'canonical' in (a.get('rel') or '').lower().split():
            self.canon.append(a.get('href'))
        classes = set((a.get('class') or '').split())
        hidden = (tag in self.skip or a.get('role')=='navigation' or 'hidden' in a or a.get('aria-hidden') == 'true'
                  or re.search(r'display\s*:\s*none|visibility\s*:\s*hidden',a.get('style') or '',re.I)
                  or classes & {'case-cta','nav-cases','cta','issue-bottom-nav','blog-link-simple','byline'}
                  or (self.stack and self.stack[-1][1]))
        if tag == 'a' and re.fullmatch(r'https://blog\.naver\.com/shin_hansol/[0-9]{9,14}/?',a.get('href') or ''):
            if 'blog-link' in classes or 'bookmark' in (a.get('rel') or '').split():
                self.nav.append(a['href'].rstrip('/'))
        if self.answer_parent is not None and len(self.stack) == self.answer_parent and tag != 'p':
            self.answer_parent = None
        if tag == 'p' and not hidden and 'data-orbit-answer' in a:
            if self.answer_start is None:
                self.answer_start = len(self.text)
            self.answer_parent = len(self.stack)
        if not hidden:
            if tag in self.blocks or tag=='a':
                self.text.append('\n')
            elif tag=='span':
                self.text.append(' ')
            if tag == 'br' and any(t=='h1' for t,_ in self.stack):
                self.head.append(' ')
        if tag not in self.void:
            self.stack.append((tag,bool(hidden)))
    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0] == tag:
                if (tag in self.blocks or tag=='a') and not self.stack[i][1]:
                    self.text.append('\n')
                if self.answer_parent is not None:
                    if tag=='p' and i==self.answer_parent:
                        self.answer_end = len(self.text)
                    if i < self.answer_parent:
                        self.answer_parent = None
                del self.stack[i:]
                break
    def handle_data(self, data):
        if self.stack and self.stack[-1][1]:
            return
        self.text.append(data)
        if any(t == 'h1' for t,_ in self.stack):
            self.head.append(data)
        if any(t == 'p' for t,_ in self.stack) and not self.first and compact(data):
            self.first.append(data)

def discover(src,names,topics,refs,url):
    posts = {}
    for f in sorted(src.glob('*.html')):
        n = f.stem
        match = POST.fullmatch(n)
        if not match:
            continue
        if f.is_symlink():
            raise ValueError(f'Linked post: {f}')
        raw = f.read_text(encoding='utf-8')
        t = Text(raw)
        meta = t.meta
        if any('noindex' in meta.get(k,'').lower() for k in ('robots','googlebot')) or meta.get('orbit-status','published') != 'published':
            raise ValueError(f'{n}: move drafts outside public files')
        if t.canon and t.canon != [url(n)]:
            raise ValueError(f'{n}: wrong or duplicate canonical')
        if 'Orbit start graph' in raw:
            raise ValueError(f'{n}: use source HTML')
        if n not in names:
            names.append(n)
        if not t.heading or not t.body or raw.count('</head>') != 1 or raw.count('</body>') != 1:
            raise ValueError(f'{n}: missing headline or text')
        desc = compact(meta.get('description','')) or t.intro[:160] or t.heading
        keys = [x.strip() for x in meta.get('keywords','').split(',') if x.strip()][:8]
        data = {}
        for script in LD.findall(raw):
            data = json.loads(script)
            if data.get('@type') != 'Article' or data.get('author',{}).get('@id') != BASE+'#shinhansol':
                raise ValueError(f'{n}: unexpected structured data')
        pub = meta.get('article:published_time') or data.get('datePublished','')
        if pub:
            date.fromisoformat(pub[:10])
        assigned = meta.get('orbit-topics','').replace(',',' ').split()
        if any(x not in topics for x in assigned):
            raise ValueError(f'{n}: check orbit-topics')
        if not refs[n]:
            clue = re.sub(r'\s+','',t.heading+' '+desc+' '+' '.join(keys))
            if not assigned:
                ranked = [(sum(len(w) for w in words.split() if w in clue),x) for x,words in TERMS.items()]
                assigned = [x for score,x in sorted(ranked,reverse=True) if score][:1]
            for slug in dict.fromkeys(assigned):
                topics[slug]['docs'].insert(0,n)
                refs[n].append(slug)
        name = topics[refs[n][0]]['name'] if refs[n] else {'case':'수행사례','issue':'실무쟁점','question':'법률질문'}[match[1]]
        default = {'criminal':'형사','electronic-finance':'형사','labor':'노동','business':'민사','civil':'민사','injury':'민사','family':'가사'}
        category = meta.get('orbit-category') or default.get(next(iter(refs[n]),''),'기타')
        posts[n] = dict(title=t.heading,desc=desc,category=category,label=name,tags=keys or [name],
                        date=pub[:10],nav=t.nav,meta=meta,data=data,number=int(match[2]))
    return posts

def normalize(n,raw,p,url,ga):
    tags = []
    if not re.search('<title[^>]*>',raw,re.I):
        tags.append('<title>'+E(p['title'])+' | 신한솔 변호사</title>')
    if not Text(raw).canon:
        tags.append('<link rel="canonical" href="'+url(n)+'">')
    if p['meta'].get('og:url',url(n)) != url(n):
        raise ValueError(n+': og:url does not match')
    for key,val in [('description',p['desc']),('author','신한솔 변호사'),('og:title',p['title']),
                    ('og:description',p['desc']),('og:type','article'),('og:url',url(n)),
                    ('og:image',BASE+'lawyer.png'),('viewport','width=device-width,initial-scale=1')]:
        if key not in p['meta']:
            attr = 'property' if ':' in key else 'name'
            tags.append(f'<meta {attr}="{key}" content="{E(val)}">')
    if 'googletagmanager.com/gtag/' not in raw:
        tags.append(ga)
    return LD.sub('',raw).replace('</head>','\n'.join(tags)+'\n</head>',1)

def cards(result,articles,posts):
    from pathlib import Path
    details = json.loads(Path(__file__).with_name('card-details.json').read_text())
    original_cases = result['cases']
    for listing,needle,kind in [('cases','<div class="cases-grid" id="casesGrid">','case'),
                                ('issues','<div class="issues-grid">','issue'),
                                ('index','<div class="cases-grid fade-up">','case')]:
        old = result[listing]
        if old.count(needle) != 1:
            raise ValueError('List template changed: '+listing)
        newer = []
        for a in articles:
            n = a['match']
            if not n.startswith(kind+'-') or f'href="{n}.html"' in old:
                continue
            if listing=='index' and f'href="{n}.html"' in original_cases:
                continue
            p = posts[n]
            title,desc = E(p['title']),E(p['desc'])
            if kind=='case':
                h = 'h3' if listing=='index' else 'h2'
                card = details.get(n,{})
                headline = E(card.get('title',p['title']))
                sub = '<div class="case-sub">'+E(card['sub'])+'</div>' if card.get('sub') else ''
                desc = E(card.get('desc',p['desc']))
                outcome = ''
                if card.get('result'):
                    ruling = '<br>'.join(E(line) for line in card['result'])
                    outcome = f'<p class="case-result"><span>{E(card["stage"])}</span>{ruling}</p>'
                arrow = '<span class="case-arrow">→</span>' if listing=='cases' else ''
                newer.append(f'<a class="case-card" title="{title}" data-category="{E(p["category"])}" href="{n}.html"><p class="case-tag">{E(p["label"])}</p><{h} class="case-title">{headline}</{h}>{sub}<p class="case-desc">{desc}</p>{outcome}{arrow}</a>')
            else:
                newer.append(f'<a class="issue-card" href="{n}.html"><p class="issue-meta">{E(a["kind"])} · {E(p["label"])}</p><h2 class="issue-title">{title}</h2><p class="issue-desc">{desc}</p><span class="issue-more">글 읽기 →</span></a>')
        result[listing] = old.replace(needle,needle+'\n'.join(newer[:3] if listing=='index' else newer),1)


def practice_faq(topic):
    """Use the same reviewed paragraphs for the page, FAQPage and text index."""
    rows = topic.get('faq', [])
    for row in rows:
        if not row['question'].strip() or not isinstance(row['answer'], list) or not row['answer'] or not all(p.strip() for p in row['answer']):
            raise ValueError('Incomplete FAQ: '+topic['name'])
    if len({r['question'] for r in rows}) != len(rows):
        raise ValueError('Duplicate FAQ: '+topic['name'])
    return rows

def inline_questions(topics):
    """Stable links to existing answers, even when their wording or order changes."""
    for slug,t in topics.items():
        used=set()
        for row in practice_faq(t):
            key = row['id']
            if not re.fullmatch(r'[a-z0-9-]+',key) or key in used:
                raise ValueError('Check FAQ anchor: '+slug)
            used.add(key)
            yield dict(href=f'practice-{slug}.html#faq-{key}', title=row['question'],
                       label=t['name'], desc=row['answer'][0], tags=[t['name']])

def enhance(result,topics,articles,posts,add):
    profile = result['about']
    home = result['index']
    roles = [Text(a).body for a in re.findall(r'<li[^>]*>(.*?)</li>',home.split('id="careerList">')[1].split('</ul>')[0],re.S)]
    def link(n,label):
        return f'<a href="{n}.html">{E(label)} →</a>'
    def section(title,body):
        return '<section><h2>'+E(title)+'</h2>'+body+'</section>'
    def role_list(pattern):
        return '<ul class="orbit-history">'+''.join('<li>'+E(r)+'</li>' for r in roles if re.search(pattern,r))+'</ul>'
    counts = {k:sum(n.startswith(k+'-') for n in posts) for k in ('case','issue','question')}
    total = counts['question'] + sum(1 for _ in inline_questions(topics))
    summary = f'이 사이트에는 수행사례 {counts["case"]}편, 실무쟁점 {counts["issue"]}편과 법률질문 {total}건을 게재하였습니다.'
    summary += ' 게시글 수는 전체 수임 건수나 승소율을 뜻하지 않습니다.'
    profile = profile.replace('대법원과 대구지방법원 국선변호인, 근로복지공단 대구지역본부 자문변호사 등의 경력이 있습니다.',
                              '경북대학교 글로벌인재학부와 청구고등학교를 졸업했습니다. 법무법인 가나다에서 근무했습니다.')
    history = section('형사재판과 수사 관련 경력',role_list('국선변호인|경찰')+
                      link('practice-criminal','경찰 출석을 앞두고 확인할 사항')+
                      link('practice-electronic-finance','계좌명의자와 소개한 사람에게 각각 묻는 질문'))
    history += section('근로복지공단 자문·심의 및 표창',role_list('근로복지공단')+
                       link('practice-injury','산재 결정서와 진료기록을 검토할 때')+
                       link('practice-labor','퇴직 경위와 실제 근무 방식'))
    history += '<details class="orbit-detail"><summary>공공기관·체육단체 자문과 위원회 등 주요 경력</summary>'+role_list('체육회|대구광역시|축구협회|학교|KAIST|세무서')+'</details>'
    history += section('기업 분쟁과 민사소송',link('practice-business','계약서와 실제 거래가 다른 경우')+
                       link('practice-civil','차용증과 송금 내역, 판결 이후의 집행'))
    history += section('이혼 · 상간 · 상속',link('practice-family','재산분할과 상간자 손해배상, 상속재산분할 및 유류분'))
    history += section('공개한 글과 사건 기록','<p>'+summary+'</p><p>수행사례에는 제가 맡은 사건에서 다툰 내용과 그 결과를 적습니다. 실무쟁점에서는 상담이나 재판 과정에서 만나게 되는 질문을 다룹니다.</p>'+
                       link('reading','사건명과 쟁점으로 글 찾기')+link('issues','실무쟁점 모아보기')+link('questions','법률질문 모아보기'))
    profile = add(profile,'<section><h2>상담과 사건 진행',history)
    profile = profile.replace(' →</a>', '&#160;→</a>')
    profile = add(profile,'</head>','<style>.orbit-history{padding-left:1.3em;margin:10px 0}.orbit-history li{margin:.4em 0}.orbit-detail{border-bottom:1px solid #d4d7d3;padding:18px 0}.orbit-detail summary{cursor:pointer;color:#611e21;font-weight:600}</style>')
    result['about'] = profile
    cards(result,articles,posts)
    for slug,t in topics.items():
        n = 'practice-'+slug
        doc = result[n]
        items = []
        for row in practice_faq(t):
            body = ''.join('<p>'+E(p)+'</p>' for p in row['answer'])
            if row.get('case'):
                if row['case'] not in t['docs'] or row['case'] not in posts:
                    raise ValueError('Unknown related case: '+slug)
                body += link(row['case'],'관련 수행사례 보기')
            items.append('<section class="practice-faq" id="faq-'+row["id"]+'"><h2>'+E(row['question'])+'</h2>'+body+'</section>')
        if items:
            # Pages with no linked article omit the related articles section.
            anchors = ('관련 글', '선임을 고민하고 계시다면', '함께 살펴볼 업무')
            at = next('<section><h2>'+heading+'</h2>' for heading in anchors if '<section><h2>'+heading+'</h2>' in doc)
            doc = add(doc,at,''.join(items))
            doc = add(doc,'</head>','<style>.practice-faq{scroll-margin-top:16px}.practice-faq p+p{margin-top:1em}.practice-faq h2{margin-bottom:14px;text-wrap:balance}</style>')
        doc = add(doc,'</main>',section('변호사 소개',link('about','신한솔 변호사의 경력과 수행사례')))
        result[n] = doc
    return summary

def render(result,topics,articles,posts,refs,person,office,website,url,add,encode,out,summary):
    """Finish after the navigation and public text have been finalized."""
    def ref(obj):
        return {'@id':obj['@id']}
    def listed(name,items):
        return {'@type':'ItemList','name':name,'itemListElement':[
            {'@type':'ListItem','position':i,'url':BASE+href,'name':title}
            for i,(href,title) in enumerate(items,1)]}
    def service_id(slug):
        return url('practice-'+slug)+'#service'
    def inject(s, graph):
        payload = encode({'@context':'https://schema.org','@graph':graph}).replace('<',r'\u003c')
        return add(LD.sub('',s),'</head>', '<script type="application/ld+json">'+payload+'</script>\n')
    person.update(alternateName='SHIN HANSOL',jobTitle='대표변호사',award='근로복지공단 송무유공표창',
                  alumniOf=[{'@type':'EducationalOrganization','name':x} for x in ('경북대학교 법학전문대학원','경북대학교 글로벌인재학부','청구고등학교')],
                  description='대구 수성구 로퍼스트법률사무소 대표변호사. 대법원과 대구지방법원 국선변호인, 근로복지공단 대구지역본부 자문변호사 경력.',
                  knowsAbout=list(dict.fromkeys(person['knowsAbout']+['형사항소','계좌 알선','징계와 소청','채권 회수','기업 분쟁'])))
    office.update(alternateName='로퍼스트 법률사무소',areaServed='대구광역시')
    labels = {'index':'홈페이지','about':'변호사 소개','cases':'수행사례','issues':'실무쟁점','questions':'법률질문','reading':'글 모아보기'}
    groups = [('업무 분야', ['practice-'+s for s in topics]),
              ('상담과 선임',[n for n in result if n.startswith('guide-')]),
              ('수행사례와 실무쟁점',[a['match'] for a in articles if not a['match'].startswith('question-')]),
              ('법률질문',[a['match'] for a in articles if a['match'].startswith('question-')])]
    entries = {}
    for n,s in result.items():
        if n.startswith('insight'):
            continue
        ld = [json.loads(item) for item in LD.findall(s)]
        graph = [person,office,website]
        nodes = [v for x in ld for v in x.get('@graph',[x]) if v.get('@id') not in (person['@id'],office['@id'],website['@id'])]
        page_id = url(n)
        slug = n.removeprefix('practice-') if n.startswith('practice-') else ''
        if n=='index':
            nodes.append({'@type':'WebPage','name':'대구 신한솔 변호사 | 로퍼스트법률사무소','about':ref(person),'url':page_id,'isPartOf':ref(website)})
            s = add(s,'</head>','<link rel="alternate" type="text/plain" href="/llms.txt" title="신한솔 변호사와 공개 글 안내">\n')
        for node in nodes:
            typ=node['@type']
            if typ=='Article':
                node.update({'@id':page_id+'#article','author':ref(person),'publisher':ref(office),'isPartOf':ref(website),'url':page_id})
                if n in posts:
                    p=posts[n]
                    node.update(headline=p['title'],description=p['desc'],articleSection=p['label'])
                    for key in ('datePublished','dateModified'):
                        if p['data'].get(key):
                            node[key]=p['data'][key]
                    if p['date']:
                        node.setdefault('datePublished',p['date'])
                    if refs[n]:
                        node['about']=[{'@id':service_id(k),'@type':'Service','name':topics[k]['name'],'url':url('practice-'+k),'provider':ref(person)} for k in refs[n]]
            if typ=='Service':
                node['@id']=service_id(slug)
                ids=[k for k in topics[slug]['docs'] if k in posts]
                if ids:
                    node['subjectOf']=[{'@id':url(k)+'#article','@type':'Article','url':url(k),'headline':posts[k]['title']} for k in ids]
            if typ=='CollectionPage':
                prefix = {'questions':'question-', 'issues':'issue-', 'cases':'case-', 'reading':''}[n]
                items=[(a['match']+'.html',a['title']) for a in articles if a['match'].startswith(prefix)]
                if n in ('questions','reading'):
                    items.extend((q['href'],q['title']) for q in inline_questions(topics))
                node['mainEntity']=listed(labels[n],items)
            if typ=='ProfilePage':
                node['@id']=page_id
                node['mainEntity']=ref(person)
        if slug:
            qas=[(r['question'],' '.join(r['answer'])) for r in practice_faq(topics[slug])]
            page={'@type':'WebPage','url':page_id,'@id':page_id,'isPartOf':ref(website),'name':topics[slug]['name'],'author':ref(person),'about':{'@id':service_id(slug)}}
            if qas:
                page.update({'@type':'FAQPage','mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q,a in qas]})
                for q,a in qas:
                    if '<h2>'+E(q)+'</h2>' not in s or compact(a) not in compact(Text(s).body):
                        raise ValueError('Invisible FAQ '+slug)
            nodes.append(page)
        if n in posts:
            original=next((a.get('id') for a in articles if a['match']==n),None)
            if original:
                article=next(v for v in nodes if v.get('@type')=='Article')
                article['isBasedOn']='https://blog.naver.com/shin_hansol/'+original
            if n.startswith('question-'):
                # Collect the entire answer, including exceptions in subsequent paragraphs.
                parsed = Text(s)
                answer = compact(''.join(parsed.text[parsed.answer_start:parsed.answer_end])) if parsed.answer_end else ''
                if not answer:
                    raise ValueError(n+': missing data-orbit-answer')
                nodes.append({'@type':'FAQPage','@id':page_id,'url':page_id,'author':ref(person),
                    'mainEntity':[{'@type':'Question','name':posts[n]['title'],
                    'acceptedAnswer':{'@type':'Answer','text':answer}}]})
        result[n]=inject(s,graph+nodes)
        if n in posts or slug or n.startswith('guide-') or n=='about':
            doc=Text(s)
            title=(topics[slug]['name']+' | ' if slug else '')+doc.heading
            body=doc.body
            if not title or not body:
                raise ValueError('Missing public text: '+n)
            entries[n]=(title,doc.meta.get('description',title),body)
    brief=['# 신한솔 변호사 | 대구 로퍼스트법률사무소','',person['description'],
           '', '## 변호사와 사무소', '',f'- [변호사 소개]({url("about")})',
           '- 사무실: 대구광역시 수성구 '+office['address']['streetAddress'],
           '- [상담 예약 및 선임 문의]('+BASE+'#contact) · 변호사 직통 '+office['telephone'],
           '- 예약 문의는 무료이며 법률상담료는 1회 100,000원입니다. 상담 후 해당 사건을 위임하시면 상담료 전액을 착수금에서 공제합니다. 별도의 기록 검토나 계속적인 상담이 필요한 경우에는 추가 비용이 발생할 수 있습니다. 이 경우 비용을 미리 안내드립니다.',
           '- 취급 업무: '+', '.join(person['knowsAbout']),
           '- 외부 프로필: '+' · '.join(person['sameAs']),'',entries['about'][2],'',
           '## 글 찾기','',summary,'']
    for n in ('index','cases','issues','questions','reading'):
        brief.append(f'- [{labels[n]}]({url(n)})')
    full=[]
    for label,ids in groups:
        brief.extend(['','## '+label,''])
        if label=='법률질문':
            brief.extend(f'- [{q["title"]}]({BASE}{q["href"]})' for q in inline_questions(topics))
        for n in ids:
            title,desc,body=entries[n]
            line=f'- [{title}]({url(n)}) — {compact(desc)}'
            if n in posts and refs[n]:
                line+=' · 관련 업무: '+', '.join(topics[x]['name'] for x in refs[n])
            if n.startswith('practice-'):
                topic=topics[n[9:]]
                line+=' · '+', '.join(q for q,a in topic['sections'])
                for row in practice_faq(topic):
                    line+='\n  - '+row['question']
                relevant=[k for k in topic['docs'] if k in posts]
                if relevant:
                    line+='\n  - 관련 글: '+' · '.join(f'[{posts[k]["title"]}]({url(k)})' for k in relevant)
            brief.append(line)
            full.extend(['','## '+title,'',url(n),'','신한솔 변호사 · '+label,'',body])
    brief.extend(['','[공개 글 본문 모음]('+BASE+'llms-full.txt)',''])
    for name,lines in [('llms.txt',brief),('llms-full.txt',brief+full)]:
        (out/name).write_text('\n'.join(lines)+'\n',encoding='utf-8')


def verify(out,urls,posts,refs,url):
    """Fail the build rather than publishing mismatched identity or missing links."""
    brief=(out/'llms.txt').read_text()
    full=(out/'llms-full.txt').read_text()
    if len(urls)!=len(set(urls)) or not full.startswith(brief):
        raise ValueError('URL or text index mismatch')
    pages={}
    questions=0
    for u in urls:
        n=u[len(BASE):].removesuffix('.html') or 'index'
        s=(out/(n+'.html')).read_text()
        pages[n]=s
        if Text(s).canon != [u] or u not in brief or '@@' in s:
            raise ValueError('canonical, directory or placeholder: '+n)
        scripts=LD.findall(s)
        if len(scripts)!=1:
            raise ValueError('structured data: '+n)
        nodes=json.loads(scripts[0])['@graph']
        if not {BASE+'#office',BASE+'#shinhansol',BASE+'#website'}.issubset({o.get('@id') for o in nodes}):
            raise ValueError('identity: '+n)
        for obj in nodes:
            if obj['@type']=='FAQPage':
                visible=compact(Text(s).body)
                for row in obj['mainEntity']:
                    if not all(compact(v) in visible for v in [row['name'],row['acceptedAnswer']['text']]):
                        raise ValueError('FAQ differs from visible text: '+n)
                    questions+=1
        if n in posts:
            authored=[o for o in nodes if o['@type']=='Article' and o['author']['@id']==BASE+'#shinhansol']
            if len(authored)!=1 or '\n'+u+'\n' not in full:
                raise ValueError('missing article: '+n)
    for n in posts:
        listing={'case':'cases','issue':'issues','question':'questions'}[n.split('-')[0]]
        for other in {'cases','issues','questions'}-{listing}:
            if f'href="{n}.html"' in pages[other]:
                raise ValueError('wrong listing: '+n)
        for other in [listing,'reading']:
            if f'href="{n}.html"' not in pages[other]:
                raise ValueError('missing card: '+n)
        for slug in refs[n]:
            if f'href="practice-{slug}.html"' not in pages[n] or f'href="{n}.html' not in pages['practice-'+slug]:
                raise ValueError('related topic: '+n)
    pairs = set()
    for source, post in posts.items():
        for target in post['meta'].get('orbit-related', '').split():
            pairs.add(tuple(sorted((source, target))))
    for a, b in sorted(pairs):
        for source, target in ((a, b), (b, a)):
            if f'href="{target}.html"' not in pages[source]:
                raise ValueError(f'Missing related article link: {source} -> {target}')
    print('Verified bidirectional article pairs:', len(pairs))
    print('Verified',len(pages),'public graphs and',questions,'visible questions')
