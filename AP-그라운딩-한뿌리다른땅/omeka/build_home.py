# -*- coding: utf-8 -*-
"""Omeka 사이트 「한 뿌리, 다른 땅」의 홈 페이지를 만든다(있으면 고친다).
정적 사이트 홈처럼: 소개 → 한 뿌리, 다른 이름(김치) → 세 문화권 → 생활문화의 네 측면 → 사진 → 더 깊이 보기.
숫자는 실행할 때 Omeka API 에서 센다. 홈으로 지정하고, 메뉴는 자료 둘러보기 · 자료에게 묻기 · 제보하기 · SPARQL 질의 순서.
사용: py build_home.py <키 JSON>
"""
import sys, json, html, urllib.request, urllib.parse
from pathlib import Path

KEY = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
BASE = "http://localhost:8000/api"
SITE_SLUG = "hanppuri"
S = f"/s/{SITE_SLUG}"
esc = html.escape


def api(method, path, data=None, params=None, total=False):
    url = f"{BASE}/{path}?{urllib.parse.urlencode({**(params or {}), **KEY}, doseq=True)}"
    req = urllib.request.Request(url, method=method, headers={"Content-Type": "application/json"},
                                 data=json.dumps(data).encode() if data is not None else None)
    try:
        with urllib.request.urlopen(req) as r:
            body = json.loads(r.read() or b"null")
            return int(r.headers.get("Omeka-S-Total-Results", 0)) if total else body
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} → {e.code}: {e.read().decode('utf-8')[:600]}")


def pid(term):
    return api("GET", "properties", params={"term": term})[0]["o:id"]


def item_by_ident(ident):
    return api("GET", "items", params={"property[0][property]": pid("dcterms:identifier"),
                                       "property[0][type]": "eq", "property[0][text]": ident})[0]


def browse(query):
    return f"{S}/item?" + urllib.parse.urlencode(query, doseq=True)


def count(query):
    return api("GET", "items", params={**query, "site_id": 1, "per_page": 1}, total=True)


def first_sentence(text):
    return text.split(". ")[0].rstrip(".") + "."


SP, ASPECT = pid("dcterms:spatial"), pid("dia:aspect")
GROUPS = [("group:koryo", "group-koryo"), ("group:zainichi", "group-zainichi"), ("group:hawaii", "group-hawaii")]
ASPECTS = [("먹는 것", "食", "eat"), ("부르는 것", "呼", "call"), ("일하는 것", "事", "work"), ("배우는 것", "學", "learn")]
WORDS = [("label:jimchi", "group-koryo"), ("label:kimuchi", "group-zainichi"), ("label:chosenzuke", "group-zainichi"),
         ("label:kim-chee", "group-hawaii")]
# 홈에 보일 사진(문화권·시대를 고루): 고려인 2 · 재일 2 · 하와이 2
PHOTOS = ["record:commons-tashkent-korean-food-market-2009", "record:commons-chirchik-rice-field-1937",
          "record:commons-osaka-koreatown-kimchi-shop-2022", "record:commons-hanshin-education-1948",
          "record:ia-the-friend-1914-12-p271", "record:commons-waialua-sugar-mill-2009"]


def templates():
    return {t["o:label"]: t for t in api("GET", "resource_templates", params={"per_page": 100})}


def home_html():
    t = templates()
    n = {label: count({"resource_template_id": [t[label]["o:id"]]}) for label in ("생활 장면", "어휘", "생활 대상", "장소", "출처")}
    total = count({})
    kimchi = item_by_ident("concept:kimchi")

    out = ['<div class="home-hero">',
           '<p class="eyebrow">한인 디아스포라 생활문화·어휘 아카이브</p>',
           '<h1>한 뿌리, 다른 땅</h1>',
           '<p class="subline">One Root, Other Soils</p>',
           '<p class="lead">고려인·재일조선인·하와이 한인이 무엇을 먹고, 무엇이라 부르고, 어떻게 일하고 배웠는지를 '
           f'출처 문헌 {n["출처"]}편에서 쪽수까지 근거를 달아 모았습니다. 같은 김치도 땅마다 다른 이름으로 불렸습니다.</p>',
           '<p class="hero-actions">'
           f'<a class="btn btn-primary" href="{S}/item">자료 둘러보기</a> '
           f'<a class="btn" href="{S}/page/ask">자료에게 묻기</a></p>',
           '<ul class="stat-row">'
           f'<li class="stat"><b>{n["생활 장면"]}</b>생활 장면</li><li class="stat"><b>{n["어휘"]}</b>어휘</li>'
           f'<li class="stat"><b>{n["생활 대상"]}</b>생활 대상</li><li class="stat"><b>{n["장소"]}</b>장소</li>'
           f'<li class="stat"><b>{total}</b>전체 자료</li></ul>',
           '</div>']

    # 한 뿌리, 다른 이름: 김치를 부르는 말
    out.append('<div class="home-section"><div class="section-title"><h2>한 뿌리, 다른 이름</h2>'
               f'<p><a href="{S}/item/{kimchi["o:id"]}">생활 대상 ‘김치’</a>를 문화권마다 이렇게 불렀습니다</p></div>'
               '<ul class="word-row">')
    for ident, cls in WORDS:
        w = item_by_ident(ident)
        group = w["dcterms:spatial"][0].get("display_title", "")
        out.append(f'<li class="{cls}"><a class="word-chip" href="{S}/item/{w["o:id"]}">'
                   f'<span class="word">{esc(w["o:title"])}</span><span class="word-group">{esc(group)}</span></a></li>')
    out.append("</ul></div>")

    # 세 문화권
    out.append('<div class="home-section"><div class="section-title"><h2>세 문화권</h2><p>사람들의 이동과 정착</p></div>'
               '<ul class="card-grid">')
    for ident, cls in GROUPS:
        g = item_by_ident(ident)
        desc = first_sentence((g.get("dcterms:description") or [{}])[0].get("@value", ""))
        q = {"property[0][property]": SP, "property[0][type]": "res", "property[0][text]": g["o:id"]}
        out.append(f'<li class="scene-card {cls}"><p class="card-meta">문화권</p>'
                   f'<h3 class="card-title"><a href="{S}/item/{g["o:id"]}">{esc(g["o:title"])}</a></h3>'
                   f'<p class="card-text">{esc(desc)}</p>'
                   f'<p class="card-actions"><a href="{esc(browse(q))}">관련 자료 {count(q)}건 보기 →</a></p></li>')
    out.append("</ul></div>")

    # 생활문화의 네 측면
    out.append('<div class="home-section"><div class="section-title"><h2>생활문화의 네 측면</h2><p>전시의 네 부분</p></div>'
               '<ul class="aspect-grid">')
    for value, hanja, key in ASPECTS:
        q = {"property[0][property]": ASPECT, "property[0][type]": "eq", "property[0][text]": value}
        out.append(f'<li><a class="aspect-card aspect-{key}" href="{esc(browse(q))}"><span class="hanja">{hanja}</span>'
                   f'<span class="aspect-name">{esc(value)}</span><span class="aspect-count">{count(q)}건</span></a></li>')
    out.append("</ul></div>")

    # 사진(IIIF)
    out.append('<div class="home-section"><div class="section-title"><h2>사진으로 보기</h2>'
               f'<p>누르면 Mirador 로 크게 보고 사진 속 개체 설명을 볼 수 있습니다 · <a href="{S}/item?has_media=1">사진 모두 보기 →</a></p></div><ul class="photo-grid">')
    for ident in PHOTOS:
        it = item_by_ident(ident)
        media = api("GET", f"media/{it['o:media'][0]['o:id']}")
        # 올린 사진은 Omeka 의 large 썸네일(최대 800px, 작은 원본을 키우지 않음), 소장처 IIIF 이미지(파일 없이 연결)는 그쪽 이미지 서비스
        large = (media.get("o:thumbnail_urls") or {}).get("large")
        src = (large.replace("http://localhost:8000", "") if large
               else media["o:source"].removesuffix("/info.json") + "/full/!800,800/0/default.jpg")
        credit = (it.get("dcterms:rightsHolder") or [{}])[0].get("@value", "")
        out.append(f'<li><a class="photo-card" href="{S}/item/{it["o:id"]}">'
                   f'<img src="{esc(src)}" alt="{esc(it["o:title"])}" loading="lazy">'
                   f'<span class="photo-title">{esc(it["o:title"])}</span>'
                   f'<span class="photo-credit">{esc(credit)}</span></a></li>')
    out.append("</ul></div>")

    # 더 깊이 보기
    out.append('<div class="home-section"><div class="section-title"><h2>더 깊이 보기</h2><p>데이터를 직접 다뤄 보기</p></div>'
               '<ul class="path-grid">'
               f'<li><a class="path-card" href="{S}/page/contribute"><strong>제보하기</strong>'
               '<span>우리 집에서 쓰던 말·호칭을 알려 주세요. 검수를 거쳐 ‘이용자 제보’로 공개합니다.</span></a></li>'
               f'<li><a class="path-card" href="{S}/page/ask"><strong>자료에게 묻기</strong>'
               '<span>우리말로 물으면 지식그래프에서 찾아 답합니다.</span></a></li>'
               f'<li><a class="path-card" href="{S}/page/sparql"><strong>SPARQL 질의</strong>'
               '<span>연구자용. 예제 질의 12개로 그라운딩 결과와 값 단위 근거를 검색합니다.</span></a></li>'
               '<li><a class="path-card" href="https://yunu-jeon.github.io/DH-Korean-Diaspora/ns"><strong>Diaspora Ontology</strong>'
               '<span>이 아카이브가 정의한 어휘(dia:)의 정의서.</span></a></li>'
               '<li><a class="path-card" href="https://yunu-jeon.github.io/DH-Korean-Diaspora/"><strong>정적 아카이브</strong>'
               '<span>지도와 전시 서사로 보는 원래 사이트.</span></a></li>'
               "</ul></div>")
    return "\n".join(out)


def main():
    site = next(s for s in api("GET", "sites") if s["o:slug"] == SITE_SLUG)
    data = {"o:site": {"o:id": site["o:id"]}, "o:title": "홈", "o:slug": "home", "o:is_public": True,
            "o:block": [{"o:layout": "html", "o:data": {"html": home_html()}}]}
    pages = {p["o:slug"]: p for p in api("GET", "site_pages", params={"site_id": site["o:id"]})}
    home = api("PUT", f"site_pages/{pages['home']['o:id']}", data) if "home" in pages else api("POST", "site_pages", data)

    # 메뉴: 자료 둘러보기 · 자료에게 묻기 · 제보하기 · SPARQL 질의 (홈은 로고로 간다)
    def page_nav(slug, label):
        return {"type": "page", "data": {"label": label, "id": pages[slug]["o:id"]}, "links": []} if slug in pages else None
    nav = [{"type": "browse", "data": {"label": "자료 둘러보기", "query": ""}, "links": []},
           page_nav("ask", ""), page_nav("contribute", "제보하기"), page_nav("sparql", "SPARQL 질의")]
    api("PATCH", f"sites/{site['o:id']}", {"o:navigation": [n for n in nav if n], "o:homepage": {"o:id": home["o:id"]}})
    print(f"home page {home['o:id']} → {S}")


main()
