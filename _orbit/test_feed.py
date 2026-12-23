"""Offline end-to-end tests. Supply the path of a valid public Naver feed."""
import sys,subprocess,copy,tempfile,json
from pathlib import Path
from xml.etree import ElementTree as ET
from feed import get_rows,ROOT,classify,kind,summary,plain
file=Path(sys.argv[1]);source=ET.parse(file);original=get_rows(file.read_bytes())
def xml():return ET.tostring(source.getroot(),encoding='utf-8')
def make(n,title,cat,tags):
 it=copy.deepcopy(source.find('channel/item'))
 for name,value in dict(title=title,category=cat,tag=tags,description='블로그 글 첫 문장이 홈페이지에 한 번만 표시되는지 확인합니다. <img src="https://example.org/x">',pubDate='Wed, 23 Dec 2026 23:59:01 +0900',link=f'https://blog.naver.com/shin_hansol/{n}',guid=f'https://blog.naver.com/shin_hansol/{n}').items():
  if it.find(name) is None:ET.SubElement(it,name)
  it.find(name).text=value
 source.find('channel').insert(0,it)
 return it
def rows():return {x['id']:x for x in get_rows(xml())}
assert classify('계좌를 전달했다면',['전금법'])==['electronic-finance','criminal']
assert classify('해고예고와 퇴직금',[])==['labor']
assert classify('점심 이야기',[])==[]
assert classify('부당해고와 형사',[])==[]
assert kind('변호사 일기','메모')=='변호사 일기'
assert 'script' not in plain('<script>script</script>평문')
for bad in [b'',b'<html/>',b'<!DOCTYPE xml><bad/>',file.read_bytes().replace(b'shin_hansol',b'another')]:
 try:get_rows(bad)
 except ValueError:pass
 else:raise AssertionError('bad feed')
first=make('991111111111','계좌를 전달했습니다','수행사례','전금법,장집,장집')
make('991111111112','재판을 마치고','변호사 일기','법정')
make('991111111113','해고예고와 퇴직금','실무쟁점','퇴직금')
make('991111111114','한가한 오후','변호사노트','기록')
make('991111111115','올리지 않음','실무쟁점','홈페이지제외')
make('991111111116','월간 궤도','실무쟁점','메모')
make('991111111117','공지','공지사항','공지')
make('991111111118','사적인 글','가족','사진')
source.find('channel').append(copy.deepcopy(first))
r=rows();assert len(r)==len(original)+4
assert r['991111111111']['tags']==['전금법','장집']
assert not r['991111111114']['topics']
assert 'example.org' not in r['991111111111']['summary']
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);(p/'rss.xml').write_bytes(xml())
 subprocess.run([sys.executable,'-B',str(ROOT/'build.py'),str(ROOT/'base'),str(p/'out'),'--rss',str(p/'rss.xml')],check=True)
 def get(n):return (p/'out'/(n+'.html')).read_text()
 assert '991111111111' in get('cases') and '991111111111' in get('practice-electronic-finance')
 assert '991111111112' in get('diary') and 'diary.html' in get('index')
 assert '991111111113' in get('issues') and '991111111113' in get('practice-labor')
 assert '991111111114' in get('reading')
 assert get('reading').count('post-991111111111')==1
 assert '991111111115' not in get('reading')
first.find('title').text='수정된 제목'
assert rows()['991111111111']['title']=='수정된 제목'
for el in source.findall('channel/item'):
 if el.findtext('guid').endswith('/991111111111'):source.find('channel').remove(el)
assert '991111111111' not in rows()
print('feed tests passed')
