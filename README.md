# 한 뿌리, 다른 땅 — 한인 디아스포라 생활문화·어휘 아카이브

> 2026년 2학기 「웹개발과 퍼블리싱」(한국학대학원) 결과물

세계 여러 땅에 자리 잡은 한인들이 무엇을 먹고(食), 어떻게 부르고(呼), 일하고(事), 배웠는지(學)를
**문헌 근거와 함께** 모은 디지털 아카이브입니다. 같은 대상을 땅마다 다르게 부른 말(예: 김치 · 짐치 · 기무치 · Kim Chee)을
'말(어휘)'과 '말이 가리키는 대상(생활 대상)'으로 나누어 기술하고, 값 하나하나에 근거 문헌과 쪽수를 붙였습니다.
지금은 고려인 · 재일조선인 · 하와이 한인을 다루며, 문화권은 데이터로 계속 늘어나도록 만들었습니다.

| | 주소 |
|---|---|
| Omeka S 사이트(이 저장소) | `http://localhost:8000/s/hanppuri` — 지금은 로컬에서만 열림 (공개 예정) |
| 정적 사이트(7주 실습) | https://yunu-jeon.github.io/DH-Korean-Diaspora/ |
| 자체 어휘(Diaspora Ontology, `dia:`) | https://yunu-jeon.github.io/DH-Korean-Diaspora/ns |

## 무엇을 할 수 있나

- **둘러보기** — 홈에서 문화권을 골라 들어가고, 식·호·사·학 네 측면으로 좁혀 봅니다. 측면에는 생활 장면뿐 아니라 이어진 생활 대상·어휘·사진이 함께 들어갑니다.
- **키워드 검색** — 이표기까지 찾습니다(예: `Kim Chee`로 김치).
- **아카이브 도우미** — 우리말 질문을 SPARQL로 바꿔 지식그래프에서 찾고, 찾은 값으로만 답합니다(AI가 지어낸 답이 아님).
- **SPARQL 질의**(연구자용) — 예제 12개에서 시작해 직접 질의합니다. `/sparql` 엔드포인트.
- **IIIF** — 사진마다 IIIF 매니페스트(`/iiif/3/{id}/manifest`, Presentation 3.0)와 이미지 서비스를 내고 Mirador로 봅니다. 원문에서 발췌한 사진은 '원문에서 보기'로 원문 쪽의 해당 영역을 보여 주며, 사진 속 개체 주석은 W3C Web Annotation으로 매니페스트와 지식그래프에 함께 들어갑니다.
- **근거 보기** — 값 끝 각주 번호 → 출처 문헌과 쪽수. 값마다 '보고 / 해석 / 문헌 외'를 구분합니다(`dia:basis`).
- **이용자 제보** — 집안에서 쓰던 말을 양식으로 제보하면 관리자 검수 뒤 '이용자 제보' 표시를 달고 공개합니다. 문헌 근거 자료와 섞지 않습니다.
- **온톨로지 정의서** — 자체 어휘 `dia:`의 클래스·속성 정의(`/s/hanppuri/page/ontology`).

## 데이터와 표준

| 층위 | 쓰는 것 |
|---|---|
| 기술 | Dublin Core(`dcterms:`), SKOS·SKOS-XL(생활 대상·어휘), RiC-O(문화권 등), 자체 어휘 `dia:`(표준에 없는 클래스 1개·속성 8개) |
| 기술규칙 | 응용 프로파일(AP) → SHACL(`기술규칙.ttl`)과 사람용 대조표(`기술규칙.dctap.csv`) |
| 근거 | 값 주석(`dia:basis`, `dia:citation`, `prov:wasDerivedFrom`) → 근거 그래프(`rdf:Statement`) |
| 발행 | Omeka S REST API(JSON-LD), SPARQL 엔드포인트, 아이템 화면의 JSON-LD, IIIF Image·Presentation API |
| 색인 | `/sitemap.xml`, `/robots.txt` |
| 권리 | 사진마다 이용 허락(`dcterms:license` → 매니페스트 `rights`)과 저작자 표시(`dcterms:rightsHolder` → `requiredStatement`). 이용 조건을 확인하지 못한 원문 PDF·발췌 사진은 비공개 |

## 저장소 구성

```
docker-compose.yml, docker/        Omeka S 4.2.1 + MySQL 8.4 (Dockerfile: exif 확장 추가)
omeka-themes/hanppuri/             공개 사이트 테마(화면 전부: 홈 전시, 목록·필터, 아이템, 도우미, 제보 양식)
omeka-modules/IiifInfo/            IIIF 정보·매니페스트 주석을 더하는 작은 모듈
omeka-public/                      sitemap.xml · robots.txt (build_sitemap.py 가 만든다)
10주차_기술규칙_어휘설명/            AP 기술규칙, 자체 어휘(어휘설명.ttl)와 정의서·RDF 파일 생성기(build_ns.py)
AP-그라운딩-한뿌리다른땅/            데이터 변환·검사·적재 스크립트 (자세한 설명: README.txt)
  build_all.py                     한 번에 다시 만들기: TTL·검사 → Omeka 아이템 → 매니페스트 주석 → SPARQL 그래프 → 페이지
  export_ttl.py, check_contract.py 원본 데이터 → TTL, 형식 계약·SHACL 검사
  omeka/                           Omeka 적재와 페이지 생성(build_home · build_contribute · build_ontology · build_sitemap …)
  sparql/                          SPARQL 페이지·예제 질의, 근거·사진 그래프 내보내기
```

## 실행

```bash
cp .env.example .env          # 비밀번호를 채운다(.env 는 커밋하지 않음)
docker compose up -d --build  # http://localhost:8000
```

테마와 IiifInfo 모듈, sitemap·robots 파일은 저장소 폴더가 컨테이너에 그대로 연결되어 파일을 고치면 바로 반영됩니다.
처음 설치할 때 필요한 Omeka 모듈(IIIF Server, Image Server, Mirador, Universal Viewer, Common, Sparql, Collecting,
Advanced Resource Template, Custom Ontology)은 관리자 화면에서 설치합니다.

### 데이터 다시 만들기

원본은 두 곳입니다. 글 데이터(`DH-Korean-Diaspora/site-data/archive.js`, 정적 사이트 저장소)와 사진 정의(`AP-그라운딩-한뿌리다른땅/photos.json`).
나머지는 모두 스크립트가 만듭니다. Omeka 관리자 화면에서 고친 값은 다음 실행 때 원본 값으로 덮이므로 원본을 고칩니다.

```bash
cd AP-그라운딩-한뿌리다른땅
py build_all.py <키.json>             # <키.json> = {"key_identity": "…", "key_credential": "…"} — 저장소에 넣지 않는다
py omeka/build_ontology.py <키.json>  # 온톨로지 정의서 페이지
py omeka/build_sitemap.py [공개 주소]  # sitemap.xml · robots.txt (기본 http://localhost:8000)
```

## 공개할 때 할 일

- `py omeka/build_sitemap.py https://공개-주소` 로 sitemap·robots 를 공개 주소로 다시 만든다.
- Omeka 설정의 reCAPTCHA를 켜고 제보 검수를 자주 한다.
- 아이템 화면의 JSON-LD와 매니페스트 주소가 공개 주소로 나오는지 확인한다.
- `claude_bridge.py`(도우미의 자연어 처리를 내 Claude 구독으로 하는 다리 서버)는 공개 서버에서 켜지 않는다.

## AI 사용

이 저장소의 코드 대부분은 Claude Code와 함께 썼습니다(바이브 코딩). 기획·데이터 그라운딩·검수 판단은 사람이 하고,
변경은 브라우저에서 화면을 확인한 뒤 커밋했습니다. 자세한 과정은 최종 보고서에 적습니다.

## 라이선스

코드: GPLv3(`LICENSE`, 테마가 바탕으로 한 Omeka Default 테마를 따름). 사진은 각 자료에 적힌 이용 허락을 따릅니다.
