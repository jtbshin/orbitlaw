"""Render the public HTML after publication metadata, article links and feeds are built.

Keep the original documents, canonical URLs, heading text and anchors. All content
and navigation work without JS; search, pagination and zoom are enhancements.
"""
import html
import json
import re
from pathlib import Path

import publish

E = html.escape
HERE = Path(__file__).parent
TITLES = json.loads((HERE / "list-titles.json").read_text())
CARDS = json.loads((HERE / "card-details.json").read_text())
KINDS = {"case": "수행사례", "issue": "실무쟁점", "question": "법률질문"}
FIELDS = {"criminal": "형사", "labor": "노동", "injury": "산재·보험",
          "civil": "민사", "business": "기업", "family": "가사·상속"}
LISTS = {"cases": "case", "issues": "issue", "questions": "question", "reading": "find"}
ARROW = '<i class="go" aria-hidden="true"></i>'
CONTACT = 'index.html#contact'
TOP = '<a class="brand" href="index.html">신한솔 변호사 <span>대구</span></a>'
TEL = 'tel:01046879128'
CHAT = 'https://open.kakao.com/o/sQyeDNvh'


def text(raw):
    return publish.compact(html.unescape(re.sub(r'<[^>]+>', ' ', raw)))


def first(pattern, source):
    match = re.search(pattern, source, re.S | re.I)
    return match[1] if match else ''


def more(href, label):
    return f'<a class="more" href="{E(href)}">{E(label)}{ARROW}</a>'


def contact(home, cls, source, label):
    trigger = f' data-consult-open data-consult-source="{source}"' if home else ''
    target = '#contact' if home else {
        'reserve': CONTACT, 'dock-submit': 'index.html#quick-consult'
    }.get(cls, 'index.html#consult')
    return f'<a class="{cls}" href="{target}"{trigger}>{label}</a>'


def frame(n, main, original, home_data):
    home = n == 'index'
    pairs = [('about.html', '변호사 소개'), ('index.html#expertise', '업무 분야'),
             ('cases.html', '수행사례'), ('issues.html', '실무쟁점'), ('questions.html', '법률질문')]
    current = (n.split('-')[0]+'s' if '-' in n else n)+'.html'
    if n.startswith('practice-'):
        current = 'index.html#expertise'
    nav = ''.join('<a href="'+u+'"'+(' aria-current="page"' if current == u else '')+'>'+title+'</a>'
                  for u, title in pairs)
    top_button = contact(home, 'reserve', '첫 화면',
                         '<span class="pc">상담·선임 문의</span><span class="mo">상담 문의</span>')
    drawer = f"""<dialog id="drawer" aria-label="전체 메뉴">
      <div class="menutop">{TOP}<button data-act="close">닫기</button></div>
      <nav>{nav}<a href="reading.html">글 모아보기</a>
      <a href="{CONTACT}">상담 예약 및 선임 문의</a></nav><p>로퍼스트법률사무소 · 대구 수성구</p></dialog>
      <dialog id="viewer" aria-label="첨부 자료 확대"><button data-act="close">닫기</button>
      <div></div></dialog>"""
    header = f"""<header class="top"><div class="navinner">{TOP}<nav aria-label="주 메뉴">{nav}</nav>
      {top_button}<button class="menu mo" aria-label="메뉴 열기" aria-controls="drawer" aria-expanded="false" data-act="menu"><i></i><i></i><i></i></button>
      <noscript><a class="mo" href="#browse">메뉴</a></noscript></div></header>"""
    dock = f"""<nav class="dock" aria-label="빠른 연락">
      <a class="dock-tel" href="{TEL}"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07A19.5 19.5 0 0 1 4.69 12a19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 3.6 1.27h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L7.91 8.78a16 16 0 0 0 6 6l1.27-.95a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"/></svg>직통전화</a>
      <a class="dock-chat" href="{CHAT}" target="_blank" rel="noopener"><svg aria-hidden="true" viewBox="0 0 24 24"><path fill="currentColor" stroke="none" d="M12 3C6.477 3 2 6.582 2 11c0 2.83 1.694 5.337 4.286 6.918-.169.638-.633 2.296-.726 2.657-.114.44.162.434.341.316.14-.093 2.213-1.498 3.11-2.104.645.09 1.305.138 1.989.138 5.523 0 10-3.582 10-8s-4.477-8-10-8z"/></svg>카카오톡</a>
      {contact(home, 'dock-submit', '플로팅 버튼', '<svg aria-hidden="true" viewBox="0 0 20 20"><path d="M3 1h9l5 5v13H3zM12 1v5h5M7 10h6m-6 4h5"/></svg>상담접수')}</nav>"""
    fee, faq, form, script = home_data
    if not home:
        faq = ''
        form = script = ''
    invite = f"""<section class="invitation" id="contact"><div class="wrap" id="quick-consult">
      <div><h2>상담 예약 및 선임 문의</h2><p>신한솔 변호사가 직접 상담합니다.<br>사건을 맡기지 않고 상담만 받으셔도 됩니다.</p>
      <p>상담 예약과 선임 가능 여부에 관한 문의는 무료입니다.</p>{faq}</div>
      <div id="consult" class="fee"><p class="price">법률상담료 <b>1회 100,000원</b></p>{fee}
      {contact(home, 'button', '하단 상담 영역', '상담 문의하기')}
      <div class="direct"><a href="{TEL}">직통전화 010-4687-9128</a>
      <a href="{CHAT}" target="_blank" rel="noopener">카카오톡</a></div></div></div></section>"""
    foot = f"""<footer><div class="wrap"><div class="footrow"><a href="index.html" class="brand">신한솔 변호사</a>
      <nav><a href="reading.html">글 모아보기</a><a href="privacy.html">개인정보 처리방침</a><a href="#top">맨 위로</a></nav></div>
      <div class="footrow details"><div>로퍼스트법률사무소 · 대표 신한솔 <span>사업자등록번호 322-24-02433</span><br>
      대구광역시 수성구 달구벌대로 2461 <wbr>디에스라이프빌딩 5층 501호</div>
      <a href="{TEL}">직통전화　010-4687-9128</a></div>
      <p>각 글은 작성 당시의 사안과 자료를 토대로 작성하였습니다. 개별 사건의 사실관계와 증거에 따라 결과가 달라질 수 있습니다.</p>
      <details id="browse"><summary>사이트 전체 보기</summary>
      <nav>{nav}<a href="reading.html">글 모아보기</a><a href="guide-criminal-lawyer.html">선임 안내</a>
      <a href="guide-fees.html">비용과 범위</a><a href="{CONTACT}">상담·선임 문의</a></nav></details></div></footer>"""
    head = original.split('</head>', 1)[0]
    head = re.sub(r'<style\b[^>]*>.*?</style>|<noscript>\s*</noscript>', '', head, flags=re.S)
    head = re.sub(r'<link\b[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>', '', head)
    head = re.sub(r'<meta\s+name="viewport"[^>]*>', '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">', head)
    if home:
        # Use the same validation, consent, hidden fields and error states as the intake source.
        css = original.split('/* ── INTERNAL CONSULTATION FORM ── */', 1)[1].split('</style>', 1)[0]
        css = css.split('/* Consultation details and intake */')[0] + '.consult-dialog{padding:0;outline:none;' + css.split('.consult-dialog{padding:0;outline:none;', 1)[1]
        css = re.sub(r'@media\(max-width:700px\).*?\.consult-title\{', '@media(max-width:700px){.consult-title{', css, flags=re.S)
        head += '<style>'+css+'</style>'
    return f"""{head}
<link rel="stylesheet" href="assets/orbit.css?v=2">
<script defer src="assets/orbit.js?v=2"></script>
<noscript><style>.menu.mo,.tools,.reader-tools,.pager,.toc button{{display:none!important}}.toc nav{{display:flex}}</style></noscript>
</head><body id="top" class="page">
<a class="skip-link" href="#content">본문 바로가기</a>
<progress aria-label="읽은 분량" max="1" hidden></progress>
{header}<main id="content">{main}</main>{invite}{foot}{dock}{drawer}
<a class="totop" href="#top" hidden>맨 위로</a>
{form}{script}
</body></html>"""


def consultation(page):
    # Preserve the live form and the original event handlers verbatim.
    fee = page.split('<div class="rate">', 1)[1].split('</h3>', 1)[1].split('</div>', 1)[0]
    faq = page.split('<div class="faq">', 1)[1].split('</div>', 1)[0]
    form = page.split('<!-- INTERNAL CONSULTATION MODAL -->', 1)[1].split('<!-- FOOTER -->', 1)[0]
    script = '<script>' + page.rsplit('<script>', 1)[1].split('</script>', 1)[0] + '</script>'
    if 'consult_submit' not in script or 'consultForm' not in form:
        raise ValueError('Intake template changed')
    emergency = first(r'(<p class="consult-emergency">.*?</p>)', form)
    if emergency:
        form = form.replace(emergency, '').replace('</header>',emergency+'</header>',1)
    return fee, '<div class="faq">'+faq+'</div>', form, script


def profile(quote, full=False):
    h = 'h1' if full else 'h2'
    link = more('#contact', '상담 안내') if full else more('about.html', '경력과 상담 방식')
    return f"""<section id="about" class="profile{' full' if full else ''}"><div class="wrap">
      <div class="portrait"><img src="assets/portrait.jpg" width="880" height="1320" alt="신한솔 변호사" loading="{'eager' if full else 'lazy'}"></div>
      <div class="who"><div><p class="meta">로퍼스트법률사무소</p><{h}>신한솔 변호사</{h}></div>
      <p class="quote">{quote}</p><div class="bio">경북대학교 법학전문대학원 졸업 · 제9회 변호사시험 합격<br>로퍼스트법률사무소 대표변호사</div>
      {link}</div></div></section>"""


def bar(name, href):
    return f'<div class="bar"><h2>{name}</h2><a href="{href}" class="all" aria-label="{name} 전체 보기">전체 보기</a></div>'


def story(item):
    return f'<a class="story" href="{item["id"]}.html"><span class="type">{E(item["label"].split(" · ")[0])}</span><span class="storytitle">{E(item["title"])}</span>{ARROW}</a>'


def outcome(item):
    return '<span class="case-result">'+E(item['result'])+'</span>' if item['result'] else ''


def homepage(rows, topics, guides, featured, quote):
    intro = """<section class="hero"><div class="wrap"><h1>어디까지 인정하고,<br><b>무엇을 다툴 것인가.</b></h1>
      <p>사건의 당사자 사이에 다툼이 없는 사실만으로도 <br>서로 전혀 다른 결론에 이를 수 있습니다.</p></div></section>"""
    lead = rows['case-013']
    desc = E(lead['description']).replace('얻었다. ', '얻었다.<br class="mo"> ').replace('A교회. ', 'A교회.<br class="pc"> ').replace('우리 목사가 나온다.', '<span class="lastline">우리 목사가 나온다.</span>')
    featured_case = f"""<section id="cases" class="featured wrap">{bar('수행사례', 'cases.html')}
      <div class="spread"><div class="opener"><h3><a href="case-013.html">{E(lead['title'])}<span class="sr">{outcome(lead)}</span></a></h3>
      <p class="excerpt">{desc}</p>{more('case-013.html','이어 읽기')}</div><div class="sidecases">"""
    # Keep the selected lead while letting new case publications surface alongside it.
    for item in [r for r in rows.values() if r['kind']=='case' and r is not lead][:2]:
        featured_case += f"""<a class="sidecase" href="{item['id']}.html"><h3>{E(item['title'])}</h3>
          <p>{E(item['label'].removesuffix(' · 1심'))}</p><span class="sr">{outcome(item)}</span>{ARROW}</a>"""
    featured_case += '</div></div></section>'
    areas = '<section class="fields wrap" id="expertise"><h2>업무 분야</h2><div>'
    extras = ''
    for k, desc, sub, caption in guides:
        label = topics[k]['name']
        if k == 'business':
            label = '기업 분쟁 · 민사소송'
        areas += f"""<div class="expertise-card"><a id="field-{k}" class="area" href="practice-{k}.html">
         <h3>{E(label)}</h3><p id="detail-{k}">{E(desc)}</p>{ARROW}</a></div>"""
        dest = 'practice-'+sub if sub in topics else sub
        q = featured[k]
        extras += f'<div><a href="{dest}.html">{E(caption)}</a><a href="{q}.html">{E(rows[q]["title"])}</a></div>'
    areas += '<details class="further"><summary>분야별 쟁점과 질문</summary>'+extras+'</details></div></section>'
    recent = '<section class="library"><div class="wrap twins">'
    for kind, name in [('issue','practical'),('question','questions')]:
        recent += f'<section id="{name}">'+bar(KINDS[kind],kind+'s.html')
        recent += ''.join(story(r) for r in [r for r in rows.values() if r['kind']==kind and r['id'] not in featured.values()][:3])+'</section>'
    recent += '</div><div id="reading" class="wrap centerlink">'+more('reading.html','모든 글에서 검색')+'</div></section>'
    return intro + featured_case + profile(quote) + areas + recent


def main_contents(page):
    return first(r'<main\b[^>]*>(.*?)</main>', page)


def post_body(page):
    """Keep the authored HTML, including sources, downloadable evidence and links."""
    content = main_contents(page)
    if '<div class="case-content">' in page:
        content = page.split('<div class="case-content">', 1)[1].split('<!-- Orbit start back -->', 1)[0].strip()
        if not content.endswith('</div>'):
            raise ValueError('Unrecognized case body')
        content = content[:-6]
    elif not content:
        content = page.split('<body', 1)[1].split('>', 1)[1].split('<!-- Orbit start back -->', 1)[0]
        content = re.sub(r'<header\b.*?</header>|<footer\b.*?</footer>', '', content, flags=re.S)
    if '<nav aria-label="글 목차">' in content:
        content = re.sub(r'<nav aria-label="글 목차">.*?</nav>', '', content, flags=re.S)
    content = re.sub(r'<nav class="end"[^>]*>.*?</nav>', '', content, flags=re.S)
    content = re.sub(r'<h1\b[^>]*>.*?</h1>', '', content, count=1, flags=re.S)
    if not text(content):
        raise ValueError('No public article body')
    return content


def record(n, entry, p, refs, page):
    kind = n.split('-')[0]
    brief = TITLES.get(n,{})
    card = CARDS.get(n,{})
    label = first(r'<(?:span class="(?:case|issue)-tag"|small)>(.*?)</(?:span|small)>', page)
    label = brief.get('label') or text(label).split('/')[-1].strip() or p['label']
    desc = card.get('desc', brief.get('summary', p['desc']))
    if n=='case-013':
        desc = p['desc']
    ruling = first(r'<span class="case-result-value">(.*?)</span>', page)
    outcome_text = ' · '.join(card.get('result', [])) or text(ruling)
    if card.get('stage') and outcome_text:
        outcome_text = card['stage']+' '+outcome_text
    if kind == 'question':
        intro = text(first(r'<p\b[^>]*data-orbit-answer[^>]*>(.*?)</p>', page))
        if intro and len(intro)<=180:
            desc = intro
    body = post_body(page)
    tags = set(refs)
    if 'electronic-finance' in tags:
        tags.add('criminal')
    if kind == 'case':
        tags = {p['category']}
    return dict(id=n, title=card.get('title', brief.get('title', p['title'])), full=p['title'],
                description=desc, kind=kind, result=outcome_text, label=label, topics=sorted(tags),
                tags=entry['tags'], date=p['date'], body=body, href=n+'.html',
                anchor=('post-'+entry['id'] if entry.get('id') else n))


def entry_html(r, kind):
    label = r['label']
    if kind == 'find':
        label = KINDS[r['kind']]+' · '+label.split(' · ')[0]
    extra = '<div class="outcome">'+outcome(r)+'</div>' if kind=='case' and r['result'] else ''
    return f"""<a class="entry" id="{E(r['anchor'])}" data-item="{E(r['id'])}" data-kind="{r['kind']}"
      data-topic="{E(' '.join(r['topics']))}" data-tags="{E(' '.join(r['tags']))}" href="{E(r['href'])}"><span class="type">{E(label)}</span>
      <div><h2>{E(r['title'])}</h2><p>{E(r['description'])}</p>{extra}</div>{ARROW}</a>"""


def listing(kind, rows, topics):
    items = list(rows.values())
    if kind != 'find':
        items = [r for r in items if r['kind']==kind]
    cats = list(dict.fromkeys(t for r in items for t in r['topics']))
    opts = {
        'case': ('수행사례','판결문에는 적히지 않는 이야기가 있습니다. 의뢰인 보호를 위하여 인적사항은 익명으로 처리했습니다.',
                 '사건명이나 쟁점 검색', {t:t for t in cats}),
        'issue': ('실무쟁점','상담과 재판에서 마주한 문제를 기록과 판례에 비추어 살펴봅니다.', '글 제목이나 본문 검색', {}),
        'question': ('법률질문','상담에서 자주 받는 질문에 신한솔 변호사가 답합니다.', '경찰조사, 차용증, 산재 등', FIELDS),
        'find': ('글 모아보기','수행사례와 실무쟁점, 법률질문을 함께 찾아보실 수 있습니다.', '제목, 본문, 사건명 검색', KINDS)
    }
    name, lead, hint, filters = opts[kind]
    if kind in ('question','find'):
        for q in publish.inline_questions(topics):
            slug = q['href'].split('.html')[0].removeprefix('practice-')
            items.append(dict(q, id=q['href'], kind='question', description=q['desc'],
                              anchor=q['href'].split('#')[-1], topics=[slug], result=''))
    tabs = ''.join(f'<button data-filter="{E(k)}" aria-pressed="{str(k=="all").lower()}">{E(v)}</button>'
                   for k,v in {'all':'전체',**filters}.items()) if filters else '<span>글 찾기</span>'
    cards = '\n'.join(entry_html(i,kind) for i in items)
    return f"""<div class="cover"><div class="wrap"><h1>{name}</h1><p>{lead}</p></div></div>
      <div class="wrap listing {kind}list" data-kind="{kind}">
      <div class="tools"><div class="filters">{tabs}</div>
      <div class="search" role="search"><input type="search" placeholder="{hint}" aria-label="{name} 검색">
      <button data-act="search" aria-label="검색"><span></span></button></div></div>
      <div class="total" aria-live="polite" hidden></div><div class="entries">{cards}</div>
      <nav class="pager" aria-label="페이지 이동"></nav></div>"""


def article(page, r):
    kind = r['kind']
    label = KINDS[kind]
    headings = []
    def anchor(m):
        a, title = m.groups()
        target = first(r'''\bid=["']([^"']+)''',a)
        if not target:
            target = 'heading-'+str(len(headings)+1)
            a += ' id="'+target+'"'
        headings.append((target,text(title)))
        return '<h2'+a+'>'+title+'</h2>'
    body = re.sub(r'<h2\b([^>]*)>(.*?)</h2>', anchor, r['body'], flags=re.S|re.I)
    toc = ''
    if headings and (kind!='question' or len(headings)>2):
        links = ''.join(f'<a href="#{E(key)}" data-jump="{E(key)}">{E(title)}</a>' for key,title in headings)
        toc = f"""<aside><div id="contents" class="toc"><button aria-controls="toc-items" aria-expanded="false" data-act="toc">목차 <span>{len(headings)}절</span></button>
        <nav id="toc-items" aria-label="글 목차">{links}</nav></div><a class="backlist" href="{kind}s.html">{label} 목록</a></aside>"""
    when = ''
    if r['date']:
        when = f'　·　<time datetime="{r["date"]}">{r["date"].replace("-", ". ")}.</time>'
    # Keep the full title (including each case's original disposition) as the heading.
    title = E(r['full'])
    sub = ''
    if r['id']=='question-003':
        title = title.replace('후에는 피해자에게','후에는 <br class="pc">피해자에게')
    if r['id']=='issue-004':
        title = title.replace('팔았다면, 유언은','팔았다면, <br class="pc">유언은')
    if kind=='case':
        prefix, sep, rest = r['full'].partition(' — ')
        if r['id'] in CARDS and sep:
            title = E(prefix)+'<span class="sub"> — '+E(rest)+'</span>'
        elif r['result']:
            # Honor intentional line breaks in legacy headings, without duplicating the ruling.
            original = first(r'<h1[^>]*>(.*?)</h1>', page)
            lines = [text(t) for t in re.split(r'<br\s*/?>',original)]
            if len(lines)==2 and ' '.join(lines)==r['full']:
                title = E(lines[0])+' <br class="pc">'+E(lines[1])
            if r['result'] not in r['full']:
                sub = '<div class="sub">'+E(r['result'])+'</div>'

    if kind=='issue':
        detail = first(r'<p class="issue-subtitle">(.*?)</p>',page)
        if detail:
            sub = '<div class="sub">'+detail+'</div>'
    cross = first(r'<!-- Orbit start back -->(.*?)<!-- Orbit end -->',page)
    cross = re.sub(r' style="[^"]*"', '', cross).replace('<aside ', '<div ').replace('</aside>', '</div>')
    return f"""<div class="storyhead {kind}head"><div class="wrap"><p><a href="{kind}s.html">{label}</a><span>/</span>{E(r['label'])}</p>
      <h1>{title}</h1>{sub}</div></div>
      <div class="wrap readlayout {kind}body {'withtoc' if toc else 'short'}">{toc}
      <div class="bodycol"><div class="readmeta"><div class="by"><a href="about.html">신한솔 변호사</a>{when}</div>
      <div class="reader-tools"><button data-act="small" aria-label="글자 작게">가−</button><button data-act="large" aria-label="글자 크게">가+</button></div></div>
      <div class="prose">{body}</div><div class="articlefoot"><a href="{kind}s.html">{label} 전체 보기</a><a href="#top">맨 위로</a></div>
      {cross}</div></div>"""


def info_page(n, page, quote):
    body = main_contents(page)
    mast = first(r'<header\b[^>]*>(.*?)</header>',page)
    lead = first(r'<p>(.*?)</p>', mast)
    if n=='about':
        body = re.sub(r'^\s*<p[^>]*>.*?</p>', '', body, count=1, flags=re.S)
        body = re.sub(r'<img [^>]*class="portrait"[^>]*>', '', body)
        hero = profile(quote,True)
        body = '<p class="profile-intro">'+lead+'</p>'+body
    else:
        hero = '<div class="cover info-cover"><div class="wrap">'+re.sub(r'<nav.*?</nav>', '', mast, flags=re.S)+'</div></div>'
    return hero+'<div class="wrap sectiongroup info">'+body+'</div>'


def apply(pages, articles, posts, topics, refs, guides, featured, out):
    home_data = consultation(pages['index'])
    quote = first(r'<p[^>]*>(.*?)</p>', main_contents(pages['about']))
    rows = {a['match']:record(a['match'],a,posts[a['match']],refs[a['match']],pages[a['match']]) for a in articles}
    # Index only text extractable by the publisher (no form fields, comments or scripts).
    index = {n:r['full']+' '+publish.Text(r['body']).body for n,r in rows.items()}
    (out/'orbit-search.json').write_text(json.dumps(index,ensure_ascii=False), encoding='utf-8')
    for n, page in pages.items():
        if n.startswith('insight'):
            continue
        if n=='index':
            main = homepage(rows,topics,guides,featured,quote)
        elif n in rows:
            main = article(page,rows[n])
        elif n in LISTS:
            main = listing(LISTS[n],rows,topics)
        elif n.startswith(('guide-','practice-')) or n=='about':
            main = info_page(n,page,quote)
        else:
            raise ValueError('Public template missing: '+n)
        pages[n] = frame(n,main,page,home_data)
