# -*- coding: utf-8 -*-
"""Omeka 사이트 「한 뿌리, 다른 땅」의 홈 페이지를 만든다(있으면 고친다).
소개·기획 의도 → 생활문화의 네 측면(설명) → 큰 사진 위 소개 + 세 문화권(썸네일) → 사진 띠 → 더 깊이 보기.
숫자는 실행할 때 Omeka API 에서 센다. 홈으로 지정하고, 메뉴는 자료 둘러보기 · 자료에게 묻기 · SPARQL 질의 순서(제보하기·챗봇은 테마의 assistant.js 대화창).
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
    return api("GET", "items", params={**query, "site_id": 1, "per_page": 1, "is_public": 1}, total=True)  # 방문자에게 보이는 수


def first_sentence(text):
    return text.split(". ")[0].rstrip(".") + "."


SP, ASPECT = pid("dcterms:spatial"), pid("dia:aspect")
ASPECTS = [("먹는 것", "食", "eat", "밥상과 김치, 잔칫상. 낯선 땅의 재료로 이어 간 음식"),
           ("부르는 것", "呼", "call", "같은 것을 땅마다 다르게 부른 말과 스스로를 부르는 이름"),
           ("일하는 것", "事", "work", "농사와 장사, 노동. 정착을 가능하게 한 생업"),
           ("배우는 것", "學", "learn", "한글학교와 민족학교. 말과 글을 이어 가려는 배움")]
HERO = "record:commons-tashkent-korean-food-market-2009"          # 첫 화면의 큰 사진
# 문화권 목록의 썸네일(사진 식별자, IIIF 영역 x,y,w,h — 없으면 사진 전체)
GROUPS = [("group:koryo", "group-koryo", "record:commons-chirchik-rice-field-1937", None),
          ("group:zainichi", "group-zainichi", "record:commons-tsuruhashi-kimchi-shop-2008", None),
          ("group:hawaii", "group-hawaii", "record:ia-the-friend-1914-12-p271", "1896,744,861,569")]  # 『The Friend』의 한국 장면만
# 사진 띠의 앞쪽 순서(나머지 공개 사진은 그 뒤에)
PHOTO_FIRST = ["record:commons-chirchik-rice-field-1937", "record:commons-osaka-koreatown-kimchi-shop-2022",
               "record:ia-the-friend-1914-12-p271", "record:commons-tsuruhashi-kimchi-shop-2008",
               "record:commons-hanshin-education-1948", "record:commons-kuksi-2019"]


def templates():
    return {t["o:label"]: t for t in api("GET", "resource_templates", params={"per_page": 100})}


_media = {}
def media_of(it):
    mid = it["o:media"][0]["o:id"]
    if mid not in _media:
        _media[mid] = api("GET", f"media/{mid}")
    return _media[mid]


def image_url(it, width=800, region=None):
    """사진 주소. 올린 사진은 이 서버의 IIIF 이미지(작은 원본은 max), 소장처 IIIF 이미지는 그쪽 서비스.
    region 을 주면 그 부분만 잘라 온다(IIIF Image API 의 영역 지정)."""
    m = media_of(it)
    if m.get("o:ingester") == "iiif":
        return f'{m["o:source"].removesuffix("/info.json")}/{region or "full"}/!{width},{width}/0/default.jpg'
    if width <= 800 and not region:  # Omeka 의 large 썸네일(최대 800px, 작은 원본을 키우지 않음)
        large = (m.get("o:thumbnail_urls") or {}).get("large")
        if large:
            return large.replace("http://localhost:8000", "")
    return f'/iiif/3/{m["o:id"]}/{region or "full"}/max/0/default.jpg' if width > 800 else f'/iiif/3/{m["o:id"]}/full/!{width},{width}/0/default.jpg'


def group_name(it):
    for v in it.get("dcterms:spatial", []):
        if (v.get("display_title") or "") in ("고려인", "재일조선인", "하와이 한인"):
            return v["display_title"]
    return ""


def val(it, term):
    return (it.get(term) or [{}])[0].get("@value", "")


def public_photos():
    """사이트에 공개된 사진 기록(문헌 근거 자료와 별개인 '자료' 아이템 가운데 미디어가 있는 것)."""
    rows = api("GET", "items", params={"has_media": 1, "is_public": 1, "site_id": 1, "per_page": 100})
    rows = [r for r in rows if val(r, "dcterms:identifier").startswith(("record:", "material:"))]
    order = {ident: i for i, ident in enumerate(PHOTO_FIRST)}
    return sorted(rows, key=lambda r: order.get(val(r, "dcterms:identifier"), len(order)))


def home_html():
    t = templates()
    sources = count({"resource_template_id": [t["출처"]["o:id"]]})
    photos = public_photos()
    hero = item_by_ident(HERO)

    # ⓪ 소개·기획 의도(정적 사이트 홈과 같은 글. 지도 대신 '세 문화권', '자료 정보와 출처' 대신 '출처'로 고침)
    q_refs = {"resource_template_id": [t["출처"]["o:id"]]}
    out = ['<div class="home-intro">',
           '<p class="intro-eyebrow">한 뿌리, 다른 땅 · One Root, Other Soils</p>',
           '<h2 class="intro-title">같기도 하고, 아니 같기도 하고</h2>',
           '<div class="intro-cols">',
           '<div><h3>소개</h3><p>이 아카이브는 고려인·재일조선인·하와이 한인 세 문화권의 생활문화를 식(食) 먹는 것, 호(呼) 부르는 것, '
           '사(事) 일하는 것, 학(學) 배우는 것 네 측면과, 그것을 부르던 말로 보여 드립니다.</p></div>',
           '<div><h3>기획 의도</h3><p>한 뿌리에서 흩어진 사람들이 다른 땅에서 무엇을 먹고, 어떻게 부르고, 어떻게 일하고 배웠는지를 '
           '문헌에 근거한 생활 장면과 어휘로 모읍니다. 말(어휘)과 그 말이 가리키는 대상(생활 대상)을 따로 기술해, '
           '같은 대상을 문화권마다 다르게 부르는 모습을 나란히 볼 수 있게 했습니다. 아래 ‘세 문화권’에서 문화권을 고르면 '
           '그 문화권의 자료로 이어집니다. 각 자료의 근거 문헌과 쪽수는 자료 화면 아래 ‘출처’에 있습니다.</p>'
           f'<p class="intro-more"><a href="{esc(browse(q_refs))}">참고문헌 {sources}편 보기 →</a></p></div>',
           '</div></div>']

    # ① 생활문화의 네 측면: 아카이브를 나누는 네 갈래와 짧은 설명(소개 글이 바로 위에 있어 따로 머리말은 두지 않음)
    out += ['<div class="home-section home-aspects"><div class="section-title"><h2>생활문화의 네 측면</h2></div>'
            '<ul class="aspect-grid">']
    for value, hanja, key, desc in ASPECTS:
        q = {"property[0][property]": ASPECT, "property[0][type]": "eq", "property[0][text]": value}
        out.append(f'<li><a class="aspect-card aspect-{key}" href="{esc(browse(q))}"><span class="hanja">{hanja}</span>'
                   f'<span class="aspect-name">{esc(value)}</span><span class="aspect-desc">{esc(desc)}</span>'
                   f'<span class="aspect-count">{count(q)}건</span></a></li>')
    out.append("</ul></div>")

    # ② 큰 사진 위에 소개(유리 패널) + 오른쪽에 문화권 목록(썸네일)
    out += ['<div class="home-stage">',
           '<div class="hero-visual">',
           f'<img class="hero-img" src="{esc(image_url(hero, 1600))}" alt="{esc(hero["o:title"])}">',
           '<div class="hero-copy">',
           '<p class="hero-eyebrow">한인 디아스포라 생활문화·어휘 아카이브</p>',
           '<h1>한 뿌리, 다른 땅</h1>',
           '<p class="hero-sub">One Root, Other Soils</p>',
           '<p class="hero-lead">고려인·재일조선인·하와이 한인이 무엇을 먹고, 무엇이라 부르고, 어떻게 일하고 배웠는지를 '
           f'출처 문헌 {sources}편에서 쪽수까지 근거를 달아 모았습니다.</p>',
           '<p class="hero-actions">'
           f'<a class="glass-btn glass-btn-solid" href="{S}/item">자료 둘러보기</a> '
           f'<a class="glass-btn" href="{S}/page/ask">자료에게 묻기</a></p>',
           '</div>',
           f'<a class="hero-caption glass" href="{S}/item/{hero["o:id"]}">'
           f'<span class="hero-caption-title">{esc(hero["o:title"])}</span>'
           f'<span class="hero-caption-meta">{esc(group_name(hero))} · {esc(val(hero, "dcterms:date")[:4])} · {esc(val(hero, "dcterms:rightsHolder"))}</span>'
           '<span class="hero-caption-go">사진 보기 →</span></a>',
           '</div>',
           '<div class="group-panel">',
           '<div class="group-panel-head"><h2>세 문화권</h2><span>사람들의 이동과 정착</span></div>',
           '<ul class="group-list">']
    for ident, cls, photo_ident, region in GROUPS:
        g = item_by_ident(ident)
        p = item_by_ident(photo_ident)
        q = {"property[0][property]": SP, "property[0][type]": "res", "property[0][text]": g["o:id"]}
        desc = first_sentence((g.get("dcterms:description") or [{}])[0].get("@value", ""))
        out.append(f'<li class="{cls}"><a class="group-row" href="{esc(browse(q))}">'
                   f'<img src="{esc(image_url(p, 400, region))}" alt="" loading="lazy">'
                   f'<span class="group-row-text"><strong>{esc(g["o:title"])}</strong>'
                   f'<span class="group-row-desc">{esc(desc)}</span>'
                   f'<span class="group-row-count">자료 {count(q)}건</span></span>'
                   '<span class="group-row-go" aria-hidden="true">→</span></a></li>')
    out.append('</ul></div></div>')

    # ③ 사진 띠: 세로로 긴 사진 카드(유리 캡션). 버튼·쪽수는 테마의 home.js 가 붙인다
    out.append('<div class="home-section"><div class="section-title"><h2>사진으로 보기</h2>'
               f'<p>누르면 Mirador 로 크게 보고 사진 속 개체 설명을 볼 수 있습니다 · <a href="{S}/item?has_media=1">사진 모두 보기 →</a></p></div>'
               '<div class="photo-rail-wrap"><ul class="photo-rail">')
    for p in photos:
        meta = " · ".join(x for x in (group_name(p), val(p, "dcterms:date")[:4]) if x)
        out.append(f'<li><a class="rail-card" href="{S}/item/{p["o:id"]}">'
                   f'<img src="{esc(image_url(p, 800))}" alt="" loading="lazy">'
                   f'<span class="rail-caption glass"><span class="rail-title">{esc(p["o:title"])}</span>'
                   f'<span class="rail-meta">{esc(meta)}</span>'
                   f'<span class="rail-credit">{esc(val(p, "dcterms:rightsHolder"))}</span></span></a></li>')
    out.append('</ul></div></div>')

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

    # 메뉴: 자료 둘러보기 · 자료에게 묻기 · SPARQL 질의 (홈은 로고로 간다. 제보하기는 화면 오른쪽 아래 대화창)
    def page_nav(slug, label):
        return {"type": "page", "data": {"label": label, "id": pages[slug]["o:id"]}, "links": []} if slug in pages else None
    nav = [{"type": "browse", "data": {"label": "자료 둘러보기", "query": ""}, "links": []},
           page_nav("ask", ""), page_nav("sparql", "SPARQL 질의")]
    api("PATCH", f"sites/{site['o:id']}", {"o:navigation": [n for n in nav if n], "o:homepage": {"o:id": home["o:id"]}})
    print(f"home page {home['o:id']} → {S}")


main()
