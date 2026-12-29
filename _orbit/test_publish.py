"""Offline integration tests with temporary, unpublished HTML. Run python3 -B _orbit/test_publish.py."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil, subprocess, sys, re, json

root=Path(__file__).resolve().parent.parent

def build(target,fail=False):
    r=subprocess.run([sys.executable,'-B',str(root/'_orbit/build.py'),str(src),str(target)],capture_output=True,text=True)
    if fail:
        assert r.returncode and fail in r.stderr,r.stderr
    else:
        assert not r.returncode,r.stderr
        print(r.stdout.strip())

def obj(path,typ):
    data=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',path.read_text(),re.S)[1])['@graph']
    return next(x for x in data if x['@type']==typ)

with TemporaryDirectory() as temp:
    work=Path(temp)
    src=work/'src'
    src.mkdir()
    for p in [*root.glob('*.html'),root/'sitemap.xml',root/'campaign.js',root/'naver-conversion.js',root/'favicon.png']:
        shutil.copy(p,src/p.name)
    build(work/'before')
    home=(work/'before/index.html').read_text()
    family=(work/'before/practice-family.html').read_text()
    assert home.count('class="expertise-card"')==5 and 'href="practice-family.html"' in home
    for name in ('question-014','issue-004','practice-civil'):
        assert f'href="{name}.html"' in family
        assert 'href="practice-family.html"' in (work/'before'/(name+'.html')).read_text()
    assert 'href="practice-civil.html"' in (work/'before/issue-004.html').read_text()
    assert home.count('href="question-014.html"')==1
    for name in ('case-013','case-015'):
        for listing in ('index','cases'):
            article=(work/'before'/(listing+'.html')).read_text().split(f'href="{name}.html">',1)[1].split('</a>',1)[0]
            assert 'class="case-result"' in article and '법정구속 면함' in article
    additions={'case':'공무집행방해와 형사공탁', 'issue':'프리랜서의 퇴직금', 'question':'계좌명의자와 소개인을 어떻게 구분합니까?'}
    for i,(kind,title) in enumerate(additions.items()):
        n=kind+'-99998'
        meta=['<meta name="orbit-naver" content="https://blog.naver.com/shin_hansol/999999999999">',
              '<meta name="orbit-topics" content="labor, injury"><meta property="article:published_time" content="2026-12-26">',''][i]
        (src/(n+'.html')).write_text(f'<!DOCTYPE html><html lang="ko"><head><meta charset="UTF-8">{meta}</head><body><main><h1>{title}</h1><p data-orbit-answer>Sample &amp; test {kind}</p><p>다만 예외가 있습니다.</p><p>세 번째 문단입니다.</p><div hidden>private-test</div><!-- private-comment --><script>/* private-js */</script></main></body></html>')
    (src/'draft-99998.html').write_text('unreleased')
    out=work/'after'
    build(out)
    text=lambda k:(out/k).read_text()
    for k,t in zip(additions,['criminal','labor','electronic-finance']):
        name=k+'-99998.html'
        for doc in ['sitemap.xml','llms.txt','llms-full.txt','reading.html',{'case':'cases.html','issue':'issues.html','question':'questions.html'}[k],'practice-'+t+'.html','index.html']:
            assert name in text(doc),doc
        assert 'practice-'+t+'.html' in text(name)
        assert obj(out/name,'Article')['author']['@id'].endswith('#shinhansol')
    assert 'issue-99998.html' in text('practice-injury.html')
    assert '999999999999' in text('case-99998.html')
    assert obj(out/'issue-99998.html','Article')['datePublished']=='2026-12-26'
    assert obj(out/'question-99998.html','FAQPage')['mainEntity'][0]['acceptedAnswer']['text']=='Sample & test question 다만 예외가 있습니다. 세 번째 문단입니다.'
    assert 'question-99998.html' not in text('issues.html')
    assert 'issue-99998.html' not in text('questions.html')
    assert 'questions.html' in text('sitemap.xml')
    anchors=['statement','consultation','resignation','medical-report','supply','price','account','introduction','loan','transfer']
    for number,anchor in enumerate(anchors,4):
        filename=f'question-{number:03}.html'
        original=text(filename)
        title=re.search('<title>(.*?)</title>',original)[1].split('|')[0].strip()
        heading=re.search('<h1>(.*?)</h1>',original)[1]
        assert title!=heading and obj(out/filename,'Article')['headline']==heading
        assert obj(out/filename,'FAQPage')['mainEntity'][0]['name']==heading
        topic=re.search('name="orbit-topics" content="([^"]+)"',original)[1]
        practice=text('practice-'+topic+'.html')
        assert f'id="faq-{anchor}"' in practice and f'href="{filename}"' in practice
        assert text('questions.html').count(f'href="{filename}"')==1
        assert '#faq-'+anchor not in text('questions.html')
    for a,b in [('case-011','question-004'),('question-010','question-011'),('case-009','question-001')]:
        assert f'href="{b}.html"' in text(a+'.html')
        assert f'href="{a}.html"' in text(b+'.html')
    assert obj(out/'question-99998.html','BreadcrumbList')['itemListElement'][-2]['item'].endswith('/questions.html')
    for page,bad in [('issues','/question-'),('questions','/issue-')]:
        links=obj(out/(page+'.html'),'CollectionPage')['mainEntity']['itemListElement']
        assert links and all(bad not in item['url'] for item in links)
    def section(folder,name):
        return (folder/'index.html').read_text().split(f'<section id="{name}"')[1].split('</section>')[0]
    for i in range(3):
        (src/f'question-{99995+i}.html').write_text((src/'question-99998.html').read_text().replace('소개인',f'소개인 {i}'))
    build(work/'multiple')
    assert section(out,'practical')==section(work/'multiple','practical')
    assert section(work/'multiple','questions').count('href="question-')==3
    for i in range(3):
        (src/f'question-{99995+i}.html').unlink()
    assert 'private-' not in text('llms-full.txt') and not (out/'draft-99998.html').exists()
    build(work/'again')
    assert all(p.read_bytes()==(work/'again'/p.name).read_bytes() for p in out.iterdir())
    file=src/'case-99998.html'
    original=file.read_text()
    file.write_text(original.replace('</head>','<meta name="robots" content="noindex"></head>'))
    build(work/'noindex','move drafts')
    file.write_text(original.replace('</head>','<link rel="canonical" href="https://example.org/"></head>'))
    build(work/'wrong','wrong or duplicate canonical')
    file.unlink()
    build(work/'removed')
    assert 'case-99998' not in (work/'removed'/'llms.txt').read_text()
    print('Publication, removal, deterministic rebuild and draft checks passed.')

