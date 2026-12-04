AP 그라운딩 가이드 묶음 — 한 뿌리, 다른 땅 (한인 디아스포라 생활문화·어휘 아카이브)
원본: 「AP 그라운딩 가이드」(구술 AP v2)를 우리 AP(ap/application-profile.md)에 맞춰 고친 판

AP-그라운딩-가이드_한뿌리다른땅.md — 산출 계약(어떻게 적어야 스타터킷 화면에 뜨는가) + AP→스타터킷 대응표
기술규칙.ttl          — 우리 AP + 화면 계약의 SHACL 기술규칙, 커스텀 어휘(dia:) 정의 동봉. LLM 에는 이것을 준다
기술규칙.dctap.csv    — 같은 규칙의 사람용 대조표(Excel). layer 열: AP / 화면 / 근거
한뿌리다른땅.ttl      — 스타터킷에 올릴 데이터(검수된 site-data/archive.js 를 변환한 것)
export_ttl.py        — archive.js → 한뿌리다른땅.ttl 변환기
check_contract.py    — 가이드 §3 「조용한 실패」 기계 검사 + SHACL 검사
build_rules.py       — 기술규칙.ttl 과 .dctap.csv 를 한 표에서 만드는 스크립트

다시 만들기(데이터를 고친 뒤):
  py -m pip install rdflib pyshacl
  py export_ttl.py ..\DH-Korean-Diaspora\site-data\archive.js 한뿌리다른땅.ttl
  py check_contract.py 한뿌리다른땅.ttl 기술규칙.ttl      → "계약 위반 0 건 · SHACL: 적합" 이어야 올린다
올리기: 스타터킷 컬렉션 화면 → 「TTL 올려 컬렉션 더하기」 → 한뿌리다른땅.ttl (컬렉션 이름 칸은 비워 둠)

한 번에 다시 만들기(2026-12, 토대 정리):
  원본은 두 곳뿐. 나머지(TTL·Omeka 아이템·매니페스트 주석·SPARQL 그래프·사이트 페이지)는 build_all.py 가 만든다.
    글 데이터(장면·어휘·생활 대상·장소·문화권·출처, 값마다 근거)  ..\..\DH-Korean-Diaspora\site-data\archive.js
    사진(발췌 사진 정의, 사진 속 개체 주석)                        photos.json  (읽기: photos_data.py)
  사진 늘리기: 기록(사진 메타데이터)의 진짜 원본은 ..\..\DH-Korean-Diaspora\data\records.json(공개 저장소에는 올리지 않음)
    1) 이미지를 assets\records\ 에 두거나(Commons 등, 저작자 표시 dia:attribution 필수) 소장처 IIIF 이미지 서비스를 dia:iiifImage 로 적고
    2) dia:rightsStatus '공개 가능' · dia:recordStatus '확인 완료' · 문화권(dcterms:spatial group:…) · 장면(dcterms:relation scene:…)을 채운 뒤
    3) py scripts\export_site_data.py (정적 저장소에서) → archive.js,  4) photos.json 에 사진 속 개체 주석,  5) py build_all.py <키.json>
    장면 페이지는 dcterms:relation 으로 이어진 사진을 '이 생활 장면의 사진'으로 보인다.
  py build_all.py <키.json>            → 1 TTL·검사  2 Omeka 아이템·미디어  3 매니페스트 주석  4 SPARQL 그래프 3개  5 페이지  6 캐시
  py build_all.py <키.json> --from 4   → 4단계부터(앞 단계가 이미 끝났을 때)
  Omeka 관리자 화면에서 고친 값은 다음 실행 때 원본 값으로 덮인다 → 고칠 것은 원본(archive.js, photos.json)에서 고친다.
  다시 실행해도 미디어(원문 PDF·사진)·사이트 배정은 그대로 둔다(omeka_import.py 가 지금 붙어 있는 것을 실어 PUT).
  ..\omeka-modules\IiifInfo\data\annotations.json 은 photos_data.py 가 만드는 파일(커밋하지 않음).
  실행 환경(저장소 맨 위): .env(.env.example 참고) + docker compose up -d --build
    docker\omeka\Dockerfile = giocomai/omeka-s-docker:v4.2.1 + exif.  테마(omeka-themes\hanppuri)와 IiifInfo 모듈은
    docker-compose.yml 에서 저장소 폴더를 그대로 연결(읽기 전용) → 파일을 고치면 바로 반영, docker cp 필요 없음.
    .env 가 없으면 컨테이너가 database.ini 를 빈 값으로 다시 써서 DB 에 못 붙는다(이미지의 시작 스크립트).

이용자 어휘 제보(2026-12, 참여형): 모듈 Collecting 1.13.0(Omeka 팀)
  omeka/build_contribute.py — 아이템 세트 '어휘 제보' · Collecting 양식 '어휘·호칭 제보' · 페이지 /s/hanppuri/page/contribute
                           (build_all.py 5단계에 들어 있음. 메뉴 '제보하기'는 build_home.py)
  받는 것: 말·호칭(dcterms:title), 뜻(dia:gloss), 문화권(dcterms:spatial → 문화권 아이템), 가리키는 생활 대상(dia:denotes, 선택),
           쓰던 곳(dcterms:coverage), 쓰던 때(dcterms:temporal), 알게 된 경위·기억(dcterms:description), 이름·별칭(선택, 익명 선택 가능).
           연락처는 받지 않는다.
  흐름: 누구나 제출 → 비공개 아이템(세트 '어휘 제보', 사이트 배정) → 관리자가 검수(관리자 화면 → Collecting 또는 아이템 편집에서
        '공개'로 바꾸기) → 사이트에 '이용자 제보' 표시를 달고 공개. 테마가 문헌 근거 자료와 구분해서 보인다(근거 범례 대신 제보 안내).
  제보는 Omeka 안에만 있고 원본(archive.js)과 섞지 않는다. build_all.py 는 archive.js 아이템만 고치므로 제보는 그대로 남는다.
  문헌 근거를 찾은 제보는 원본(archive.js)에 근거와 함께 옮기면 그라운딩 데이터가 된다.
  주의: 지금은 이 컴퓨터(localhost)에서만 열린다. 공개 서버에 올리면 스팸 막이(Omeka 설정의 reCAPTCHA)를 켜고 검수를 자주 한다.

Omeka S 로 옮기기·검색(2026-11):
  omeka/omeka_import.py  — archive.js → Omeka S 아이템(AP 템플릿 + 값마다 근거 주석: dia:basis, prov:atLocation, prov:wasDerivedFrom)
                           py omeka\omeka_import.py ..\..\DH-Korean-Diaspora\site-data\archive.js <키.json>  (다시 실행해도 중복 없이 갱신)
  sparql/load_ttl.php    — 한뿌리다른땅.ttl 을 Sparql 모듈 저장소의 그래프 하나로 올림(컨테이너 안에서 실행).
                           Sparql 설정에서 Index 를 다시 누르면 저장소가 비워지므로 그 뒤에 다시 실행
  sparql/export_evidence.py — Omeka 값 주석(값 종류·근거 쪽수·근거 출처)을 rdf:Statement 노드로 내보냄 → load_ttl.php 로
                           그래프 https://yunu-jeon.github.io/DH-Korean-Diaspora/graph/evidence 에 올림(Sparql 모듈은 값 주석을 인덱싱하지 않음)
  sparql/export_photos.py — 사진 아이템과 사진 속 개체 주석(photos.json)을 W3C Web Annotation(oa:)
                           트리플로 내보냄 → load_ttl.php 로 그래프 https://yunu-jeon.github.io/DH-Korean-Diaspora/graph/photos 에 올림.
                           '자료에게 묻기'가 사진·사진 속 개체를 이 그래프에서 검색한다. 주석을 고치면 다시 내보내고 다시 올린다
  sparql/claude_bridge.py — '자료에게 묻기'의 자연어 처리를 Claude Code CLI(내 Claude 구독)로 하는 다리 서버(Anthropic API 키 안 씀).
                           먼저 한 번: npm install -g @anthropic-ai/claude-code 와 claude auth login (내 PowerShell 에서. Claude 데스크톱 앱
                           안에서 설치하면 앱 전용 AppData 로 들어가 내 셸에서는 안 보인다). 그 뒤: py claude_bridge.py (127.0.0.1:8787)
                           켜져 있으면 질문 → SPARQL → 답을 Claude(haiku)가 쓰고(질문 하나에 30초 안팎), 꺼져 있으면 규칙으로 답한다.
                           내 구독 사용량을 쓰므로 이 컴퓨터에서만 켠다. 공개 사이트 방문자에게 열지 않는다
  sparql/queries.json    — 검색 예제 질의 12개(ARC2 제약: 필수 패턴 4개까지, REGEX 에는 "i")
  sparql/build_site.py   — Omeka 사이트 /s/hanppuri 의 'SPARQL 검색' 페이지를 만들거나 고침(테마: ..\..\omeka-themes\hanppuri)
  omeka/build_home.py    — 사이트 홈(소개·한 뿌리 다른 이름·세 문화권·네 측면·사진·더 깊이 보기)을 만들고 홈·메뉴 순서를 정함
  <키.json> 은 {"key_identity": "…", "key_credential": "…"} 형식의 Omeka API 키. 저장소에 넣지 않는다.

IIIF 뷰어(2026-11-24): 모듈 IIIF Server 3.6.36 · Image Server 3.6.28 · Mirador 3.4.18 · Universal Viewer 3.6.17 (Common 3.4.96)
  omeka/add_media.py     — Commons 사진 2장 → '자료' 아이템(공개, Mirador) / uploads/*.pdf → 같은 ID 출처 아이템에 비공개 미디어(UV)
                           py omeka\add_media.py ..\..\DH-Korean-Diaspora <키.json>  (이미 있으면 건너뜀)
  설정: IIIF Server 의 iiifserver_url_version_add = true (주소를 /iiif/3/{id}/manifest 로. 아이템 ID 2 가 버전 2 로 읽히는 문제)
  omeka/add_excerpts.py  — photos.json 의 excerpt(출처 PDF 에 실린 사진)를 '자료' 아이템으로: 미디어 1 = 오려 낸 사진, 미디어 2 = 원문 쪽
                           (이용 조건 미확인이라 비공개). py omeka\add_excerpts.py ..\..\DH-Korean-Diaspora <키.json>
  사진 속 개체 주석·원문 핫스팟: photos.json → photos_data.py → IiifInfo 모듈 데이터 → 매니페스트 캔버스의 annotations.
                           핫스팟 좌표는 excerpt.rect(PDF 좌표) × 2(원문 쪽 이미지 144dpi)로 계산한다.
                           아이템 화면은 Mirador 를 주석 칸을 연 채로 띄우고, 발췌 사진에는 '원문에서 보기'(?view=source) 단추
  omeka/iiif_fields.py   — IIIF 정보를 템플릿으로 관리: '자료'·'출처' 템플릿에 IIIF 묶음, 미디어용 'IIIF 미디어' 템플릿 + 값 채우기
                           이용 허락 dcterms:license(CC·RightsStatements URI 를 텍스트로) → 매니페스트 rights
                           저작자 표시 dcterms:rightsHolder → requiredStatement · 외부 IIIF 매니페스트 dcterms:hasFormat
  방문자 화면(테마): 근거는 각주(값 끝 번호 → '출처' 목록), 값마다 자세한 근거는 접힌 '근거 자세히 보기',
                    식별자·IIIF 주소·JSON-LD 는 접힌 '데이터로 쓰기'. SPARQL 페이지의 수는 build_site.py 가 실행할 때 센다.
                           캔버스 이름 = 미디어의 dcterms:title(없으면 파일 이름)
  IIIF Server 설정(관리자 → Modules → IIIF Server 에서도 바꿀 수 있음):
    iiifserver_manifest_rights_property = ["dcterms:license"]   (URI 값은 문자열로 바꾸면 이름표가 나와서 텍스트로 받음)
    iiifserver_manifest_attribution_property = "dcterms:rightsHolder"
    iiifserver_manifest_canvas_label = "property_or_source", iiifserver_manifest_canvas_label_property = "dcterms:title"
    값을 고쳤는데 매니페스트에 안 보이면 캐시(files/iiif/3/{id}.allowed.manifest.json)를 지운다
  컨테이너 설정(2026-12 부터 저장소에 있음):
    - PHP exif 확장: docker\omeka\Dockerfile
    - Image Server 의 "fast IIIF tile server" .htaccess 규칙은 쓰지 않는다(vips 가 없고 modules 가 심볼릭 링크라 500).
      새 컨테이너의 .htaccess 에는 없다. Image Server 설정을 저장해 규칙이 다시 생기면 그 블록을 지운다.
