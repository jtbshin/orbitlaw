# 로퍼스트 홈페이지 발행

공개할 HTML 한 편을 저장소 최상단에 올린다. main에 올라오면 기존 Orbitlaw Pages가 자동 실행된다. 공개 저장소이므로 초안, 원기록, 비공개 자료는 올리지 않는다.

| 글 종류 | 파일명 예시 |
| --- | --- |
| 수행사례 | case-013.html |
| 실무쟁점 | issue-005.html |
| 법률질문 | question-001.html |

사용하지 않은 세 자리 이상 숫자로 저장한다. 동일한 파일을 수정하면 기존 URL이 유지된다. 기존 글 양식 또는 UTF-8 HTML 문서를 사용한다. head와 body 종료 태그, 본문 제목 h1 하나가 필요하다. _site의 생성 결과나 다른 글의 주소, 날짜, 구조화 데이터, 네이버 링크를 복사해 쓰지 않는다.

## 발행자용 선택 항목

HTML을 작성할 때 제목, 설명, 발행일과 관련 업무를 함께 넣으면 분류와 정렬이 정확해진다. 제목은 h1, 설명은 description 또는 첫 문단을 사용한다. 날짜 미상인 경우 날짜를 지어내지 않는다. 자료에 날짜가 없는 신규 글은 날짜가 확인된 글보다 먼저 보인다.

```html
<meta name="description" content="공개 원고의 간단한 설명">
<meta name="orbit-topics" content="electronic-finance, criminal">
<meta name="orbit-category" content="형사">
<meta name="keywords" content="계좌명의자, 계좌 알선">
```

- 기사 발행일은 article:published_time 속성에 YYYY-MM-DD 형식으로 지정한다.
- 업무는 criminal, electronic-finance, labor, injury, business, civil, family(이혼·상간·상속) 중 해당하는 값만 쓴다. 따로 지정하지 않으면 제목·설명·키워드로 추정한다. 근거가 없으면 전체 목록과 검색에만 연결한다. 기존에 topics.json에 기재된 연결을 우선한다.
- 네이버 원문이 있으면 meta name="orbit-naver"의 content에 https://blog.naver.com/shin_hansol/ 뒤에 실제 원문 번호를 붙인 주소를 넣는다. 본문에서 원문 링크에 class="blog-link"를 표시해도 된다. 배포 시 RSS의 공개 글 번호와 선별한 원문 링크를 대조한다. RSS의 신규 글과 수정 내용은 자동으로 게재하지 않는다. 네이버 일시 장애 시에도 기존 원고와 링크는 유지한다.
- 법률질문은 h1에 실제 질문, 본문 첫 문단에 `<p data-orbit-answer>답변 첫 문단</p>`을 쓴다. 같은 요소 안에서 이어지는 p 문단도 마지막까지 FAQ에 들어간다. 사례 링크나 참고 자료는 답변 바깥의 별도 section에 둔다.
- 법률질문은 questions.html, 실무쟁점은 issues.html에 각각 게재된다. 첫 화면에는 실무쟁점 최신 3편과 업무 분야에 이미 표시된 문답을 제외한 법률질문 최신 3편을 보여준다. reading.html에서는 함께 검색할 수 있다.
- 사이트맵, 글 모아보기, 분류 목록, 관련 업무 연결, 인물·사무소·문서 정보, llms.txt 및 llms-full.txt는 배포 시 생성된다. 저장소 루트의 기존 sitemap.xml은 이전 주소 목록으로만 사용한다. 기존의 수동 편집 카드와 네이버 연결을 유지한다.

## 법률질문 문체와 편집

로퍼스트 법률검토회신의 절제된 문어체를 따른다. 제목은 ‘~할 수 있는지’, ‘~하는 경우’, ‘~의 산정’과 같이 쟁점을 드러낸다. 본문에서는 질의에 바로 답하고, 필요하면 결론이 달라지는 사정을 구체적인 예로 설명한다. 가정과 실제 수행사례를 구별하고 상담 경험을 지어내지 않는다. 광고성 자기소개, 가상의 대화, 일률적인 준비물 안내나 상담 권유는 덧붙이지 않는다. 분량은 쟁점에 맞춘다.

법률질문은 개별 question 파일에서 편집한다. 검색용 제목은 title에, 교열한 본문 제목은 h1에 쓴다. 목록과 업무 분야, 구조화 데이터에는 h1이 사용된다. 004~013번은 기존 업무 문답에서 옮겼으므로 topics.json의 docs 연결과 orbit-anchor 값은 유지한다. 002·003번은 예약 글에 배정했다. 관련 글을 양방향으로 연결하려면 한쪽 글에만 `<meta name="orbit-related" content="question-005 case-011">`처럼 실제 파일명에서 확장자를 뺀 값을 공백으로 구분하여 적는다.

수행사례의 목록용 제목·부제·요약·결과는 _orbit/card-details.json에서 문서명으로 지정할 수 있다. 결과를 기재할 때에는 심급과 판결 내용을 원문에서 확인한다. 본문 제목과 구조화 데이터에는 원래 제목을 유지한다.
첫 화면의 분야별 문답은 build.py의 guides에서 지정한다. 같은 문답이 첫 화면에 두 번 나오지 않도록 한다.

## 검증

저장소 루트에서 python3 -B _orbit/test_publish.py 로 임시 글 생성·수정·제외를 확인한다.
깨끗한 체크아웃에서 python3 -B _orbit/pages.py 로 실제 배포와 같은 검사를 실행한다. 결과는 _site에만 생성된다. 잘못된 대표 주소나 중복된 원문 연결은 배포 전에 수정한다.


네이버 원문 연결은 python3 -B _orbit/test_feed.py 경로/네이버.xml 로 검사한다. 공개 피드는 최신 글만 담으므로 목록에서 빠진 원문을 자동으로 삭제하지 않는다.
저장소 Actions 변수 ORBIT_INDEXNOW_KEY가 있으면 배포 후 이전 공개 목록과 달라진 주소만 IndexNow에 보낸다. 첫 배포에는 전체 공개 주소를 보낸다. 결과는 notify-indexnow 작업 기록에서 확인한다.
