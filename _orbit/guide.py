"""Public information pages. Drafts for the lawyer's review before release."""
from html import escape as e
import re
PROFILE='about'
PICK='guide-criminal-lawyer'
FEES='guide-fees'
CR='practice-criminal'
EF='practice-electronic-finance'
def anchor(n,title):
 return '<a href="'+n+'.html">'+e(title)+' →</a>'
def section(heading,*rows):
 return '<section><h2>'+e(heading)+'</h2>'+''.join(anchor(*v) if isinstance(v,tuple) else '<p>'+e(v)+'</p>' for v in rows)+'</section>'
styles="""<style>
article h1,main h2,nav strong{font-family:"Noto Serif KR","Noto Serif CJK KR",serif}article h1{word-break:keep-all;text-wrap:balance}
section p+p{margin-top:14px}section h2{color:#461414}section a{font-weight:600}section a:first-of-type{margin-top:10px}
article .byline{display:inline-block;margin-top:20px;font-size:14px;color:#efdaae;text-underline-offset:4px}
section .portrait{float:right;margin:0 0 16px 20px;width:25%;max-width:148px;height:auto}
section{display:flow-root}small.note{display:block;font-size:14px;color:#6a5952;margin-top:15px}
@media(max-width:460px){article h1{font-size:26px}section .portrait{width:27%;margin:0 0 12px 12px}section h2{font-size:20px}}
</style>"""
def content(law,blog,lawtalk):
 pick=section('“무죄를 받아 보셨습니까?”',
 '제가 맡았던 상해 사건 중에는 피해자가 10주 진단을 받았는데도 무죄가 선고된 사건이 있습니다. 그렇다면 3주 진단을 받은 사건은 한결 수월했을까요?',
 '두 사건에서 제가 한 일은 정반대에 가까웠습니다. 첫 사건에서는 현장에 CCTV가 없었습니다. 피해자가 설명한 자세로 계단에서 그 일이 일어날 수 있는지를 따져 물었습니다. 두 번째 사건에서는 CCTV를 확인한 후 피고인이 법원에 제출한 의견서의 내용 중 일부를 철회하였습니다.',
 '제가 상담을 받는 입장이라면 무죄를 받아 보셨느냐고 물은 뒤, 한 가지를 더 묻겠습니다. “그 사건과 제 사건은 어디가 다릅니까?”',
 ('case-001','10주 진단 상해 사건에서 계단 위치를 따져 물은 이유'),('case-011','소주병 사건에서 일부 주장을 철회한 뒤에도 다툰 부분'))
 pick+=section('제 사건에서 불리한 점은 무엇입니까?',
 '변호사가 혐의를 다투기 어렵다는 의견을 밝혔다면 그 이유도 물어보시는 것이 좋겠습니다. 의뢰인의 설명대로라도 범죄가 성립한다는 취지인지, 의뢰인의 설명이 사실임을 뒷받침할 자료가 부족하다는 취지인지에 따라 앞으로 준비할 일이 달라집니다.',
 '가령 통장을 빌려줄 사람을 소개만 하였다고 하더라도, 소개한 행위 자체가 문제되는 경우가 있습니다. 한편 소개 이후에도 양측의 연락을 도맡아 하였다는 의심을 받고 있다면, 그 무렵 주고받은 대화내역을 함께 검토할 필요가 있겠습니다.',
 (EF,'통장 대여와 계좌 알선을 구별하기 위해 먼저 확인하는 사실'))
 pick+=section('경찰조사 당일에 변호사를 처음 만나도 될까요?',
 '변호사를 미리 선임하였더라도 정작 조사 당일 경찰서에서 처음 만나기로 하였다면, 미리 준비해 둔 자료가 있더라도 이를 함께 검토할 시간이 부족할 수 있습니다.',
 '조사에 입회할 변호사와 언제 만나 사건에 관하여 상의할 수 있는지도 선임에 앞서 확인해 보시기 바랍니다.',
 (CR,'경찰 조사 전과 이미 진술한 뒤의 준비'),(FEES,'상담료와 선임비용을 비교하기 전에 확인할 위임 범위'),(PROFILE,'신한솔 변호사의 경력과 상담 방식'))
 fees=section('“경찰 조사 한 번만 같이 가주시면 됩니다.”',
 '첫 조사를 앞두고 이렇게 말씀하실 때가 있습니다. 막상 이야기를 듣고 보면 조사 전에 휴대전화 대화를 함께 읽고, 이미 제출한 진술서와 다른 대목을 찾아보고, 조사 뒤에는 의견서도 내주기를 기대하시는 경우가 있습니다.',
 '이때 견적을 두 군데서 받았다면 먼저 두 곳에서 어디까지 하기로 했는지를 맞춰 보십시오. 조사 하루 동석과 수사 단계 전체의 비용을 그대로 비교하면 어느 쪽이 더 비싼지도 알기 어렵습니다.')
 fees+=section('상담만 받을 때',
 '이미 받은 출석요구서나 공소장을 함께 볼지, 대화 내역이나 여러 권의 기록을 미리 읽어야 하는지 알려 주십시오. 상담 시간, 사전 검토 범위, 별도 서면 제공 여부를 정한 뒤 상담료를 확인하는 편이 정확합니다.',
 '로퍼스트의 예약 문의는 무료입니다. 개별 사건의 법률상담과 자료 검토는 유료입니다. 상담을 예약할 때 예상 시간과 비용을 먼저 확인하실 수 있습니다.')
 fees+=section('위임계약서를 작성할 때 확인할 사항',
 '① 어느 사건까지인가. 같은 사람을 여러 경찰서에서 조사하고 있다면, 새로 연락이 온 사건도 이번 계약에 들어가는지 확인합니다.',
 '② 어느 단계까지인가. 경찰 조사, 검찰 단계, 1심, 항소심 중 어디까지 의뢰하는지 적습니다. 접견이나 추가 조사, 구속 관련 절차가 필요한 경우에는 그 업무가 포함되는지도 따로 묻습니다.',
 '③ 어떤 지출까지인가. 제시받은 금액에 부가가치세가 포함되는지, 출장·기록 복사 등 실비가 별도인지, 비용이 추가될 때 사전에 어떻게 협의할지 확인합니다.')
 fees+=section('가족이 대신 문의하실 때',
 '어느 경찰서나 구치소에 있는지, 이미 다른 변호사가 접견했는지, 다음으로 잡힌 일정이 있는지부터 알려 주십시오. 당장 한 차례 접견을 원하는지, 이후 수사와 재판까지 맡기려는지도 구분해 주시면 됩니다.',
 (PICK,'형사변호사와의 첫 상담에서 무엇을 물어보아야 할까요?'),(PROFILE,'신한솔 변호사에게 상담을 문의하는 방법'))
 profile=section('경력과 학력','로퍼스트법률사무소 대표변호사. 경북대학교 법학전문대학원을 졸업하고 제9회 변호사시험에 합격했습니다.',
 '대법원과 대구지방법원 국선변호인, 근로복지공단 대구지역본부 자문변호사 등의 경력이 있습니다.').replace('<section>','<section><img class="portrait" src="lawyer.png" alt="신한솔 변호사">',1)
 profile='<p style="margin:26px 0 0;word-break:keep-all">'+e('제가 어떠한 변호사인지에 관하여는 아래의 약력보다는 그간 제가 수행하였던 사건들과 틈틈이 작성하여 온 글들이 조금 더 잘 설명하여 줄 것으로 생각합니다.')+'</p>'+profile
 profile+=section('두 사건에서 제가 내린 판단',
 '형사재판에서 저는 신문하려던 증인을 부르지 않기로 한 적이 있습니다. 정작 필요한 답이 앞선 증인신문에서 이미 나왔기 때문입니다.',
 '임대인을 대리한 누수 사건에서는 세차비를 얼마로 볼 것인지에 관해 법원에 계산까지 해서 냈습니다. 제가 적어 낸 금액은 392만 원이었고 법원은 620만 원을 인정했습니다. 소송의 큰 쟁점은 별도로 청구된 차량가격 하락과 영업손실이었습니다.',
 ('case-001','상해 사건에서 증인 신청을 철회한 경위'),('case-012','중고차 매장 누수에 따른 손해항목과 법원의 판단'),('cases','수행사례 전체 보기'))
 profile+=section('상담과 사건 진행',
 '신한솔 변호사가 문의 내용을 확인하고 직접 상담합니다. 경찰 조사 동석이나 접견, 서면 작성, 재판 출석을 원하는 경우에는 예정된 일정과 필요한 업무를 함께 알려 주십시오. 담당자와 업무 범위를 선임 전에 확인하실 수 있습니다.',
 (PICK,'대구에서 형사변호사를 알아볼 때'),(FEES,'유료상담과 선임비용 안내'))
 profile+='<section><h2>사무실과 연락처</h2><p>대구광역시 수성구 달구벌대로 2461<br>디에스라이프빌딩 5층 501호 · 로퍼스트법률사무소</p><a href="tel:01046879128">신한솔 변호사 직통 010-4687-9128</a>'+''.join('<a href="'+e(u)+'">'+label+' ↗</a>' for u,label in [(law,'공동 홈페이지의 신한솔 변호사 소개'),(blog,'네이버 블로그'),(lawtalk,'로톡 프로필')])+'</section>'
 return {
 PICK:('형사변호사와의 첫 상담에서 무엇을 물어보아야 할까요? | 대구 신한솔 변호사','형사변호사 선임','형사변호사와의 첫 상담에서\n무엇을 물어보아야 할까요?','비슷한 사건을 맡아 봤다는 답을 들었다면, 그 사건과 내 사건은 어디가 다른지도 물어보십시오. 제가 맡은 두 사건을 예로 들어 보겠습니다.',pick),
 FEES:('대구 형사사건 변호사 선임비용과 위임 범위 | 신한솔 변호사','비용과 계약','형사사건을 의뢰하면\n재판까지 맡아 주시나요?','수사 단계에서 변호인을 선임하면서 기소 이후의 재판까지 함께 의뢰할 수도 있습니다. 선임료를 비교하실 때에는 각 사무실에서 제시한 금액에 어느 단계까지의 비용이 포함되어 있는지 먼저 확인하시는 것이 좋겠습니다.',fees),
 PROFILE:('신한솔 변호사 소개 · 대구 로퍼스트법률사무소','변호사 소개','신한솔 변호사','대구 수성구 로퍼스트법률사무소에서 형사사건, 노동·산재, 기업 분쟁과 민사소송을 맡고 있습니다.',profile)}
def build(env):
 result,src,template,ga,law,naver,profiles,person,office,website,attach,crumb,url,ident,add=env
 for n,(title,label,heading,lead,body) in content(law,naver.rstrip('/'),profiles['lawtalk']).items():
  if (src/(n+'.html')).exists():raise ValueError('경로 중복 '+n)
  vals=dict(ga=ga,url=url(n),title=e(title),desc=e(lead),heading=e(heading).replace('\n','<br>'),label=label,profile=law)
  page=re.sub(r'<main>.*?</main>',lambda m:'<main>'+body+'</main>',template,flags=re.S)
  page=re.sub(r'@@(\w+)@@',lambda m:vals[m[1]],page).replace('</style></head>','</style>'+styles+'</head>')
  page=page.replace('index.html#about','about.html' if n!=PROFILE else 'index.html')
  entity={'@type':'ProfilePage' if n==PROFILE else 'Article','name':title,'url':url(n),'description':lead,'inLanguage':'ko-KR','isPartOf':ident(website)}
  if n==PROFILE:entity['mainEntity']=ident(person)
  else:
   entity.update(headline=heading.replace('\n',' '),author=ident(person),publisher=ident(office),mainEntityOfPage=url(n))
   page=page.replace('</article>','<a class="byline" href="about.html">글　신한솔 변호사 ↗</a></article>',1).replace('property="og:type" content="website"','property="og:type" content="article"')
  result[n]=attach(page,[person,office,website,entity,crumb([('index','신한솔 변호사'),(n,label)])])
 s=result['index']
 s=add(s,'<a href="'+naver[:-1]+'">네이버 블로그 ↗</a>',anchor(PROFILE,'상담 방식과 경력'))
 entry='<div class="start-here"><div><small>처음 상담하시는 분께</small>'+anchor(PICK,'형사변호사와의 첫 상담에서 무엇을 물어보아야 할까요?')+'</div><div><small>비용과 계약</small>'+anchor(FEES,'형사사건을 의뢰하면 재판까지 맡아 주시나요?')+'</div></div>'
 s=add(s,'<div class="fields">',entry)
 result['index']=add(s,'<div class="contact-btn-wrap">','<p style="margin:0 auto 22px"><a style="color:#efdcaf;text-underline-offset:5px" href="guide-fees.html">상담료와 위임 범위 확인하기 →</a></p>')
 for n in [CR,EF]:
  text='<section><h2>선임을 고민하고 계시다면</h2>'+anchor(PICK,'실제 상해 사건 두 건으로 보는 변호사 선택')+anchor(FEES,'경찰 조사 동석과 수사 단계 전체의 비용 비교')+anchor(PROFILE,'신한솔 변호사 소개와 직접 상담')+'</section>'
  result[n]=add(result[n],'<section><h2>함께 살펴볼 업무',text)
 for n in ['case-001','case-011','case-006','case-007','case-009']:
  if n in result:
   result[n]=add(result[n],'</aside>','<p style="margin:12px 0 0"><a style="color:#611e21" href="guide-criminal-lawyer.html">형사변호사와의 첫 상담에서 무엇을 물어보아야 할까요? →</a></p>')
