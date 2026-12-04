# -*- coding: utf-8 -*-
"""Omeka 사이트 「한 뿌리, 다른 땅」의 홈 페이지를 만든다(있으면 고친다).
소개·기획 의도 → 생활문화의 네 측면(설명) → 큰 사진 + 세 문화권(썸네일) → 사진 띠 → 제보 안내 → 더 깊이 보기.
측면 페이지 넷(aspect-eat·call·work·learn)도 만든다: 그 측면의 생활 장면을 문화권별로 설명·사진·말·각주까지.
숫자는 실행할 때 Omeka API 에서 센다. 홈으로 지정하고, 메뉴는 자료 둘러보기 · 자료에게 묻기 · SPARQL 질의(연구자용) 순서.
제보하기 단추는 테마의 assistant.js 가 대화형 제보 창으로 연다.
사용: py build_home.py <키 JSON>
"""
import sys, re, json, html, urllib.request, urllib.parse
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
        out.append(f'<li><a class="aspect-card aspect-{key}" href="{S}/page/aspect-{key}"><span class="hanja">{hanja}</span>'
                   f'<span class="aspect-name">{esc(value)}</span><span class="aspect-desc">{esc(desc)}</span>'
                   f'<span class="aspect-count">{count(q)}건</span></a></li>')
    out.append("</ul></div>")

    # ② 큰 사진(아래 유리 캡션) + 오른쪽에 문화권 목록(썸네일)
    out += ['<div class="home-stage">',
           '<div class="hero-visual">',
           f'<img class="hero-img" src="{esc(image_url(hero, 1600))}" alt="{esc(hero["o:title"])}">',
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

    # ④ 제보 안내: 무엇을 모으고 어떻게 공개되는지 + 큰 제보하기 단추(테마의 assistant.js 가 대화형 제보 창으로 연다)
    out.append('<div class="home-section home-contribute"><div class="contribute-intro">'
               '<p class="contribute-eyebrow">이용자 제보</p>'
               '<h2>우리 집에서는 이렇게 불렀어요</h2>'
               '<p>할머니가 부르던 음식 이름, 집안에서 쓰던 호칭처럼 문헌에 잘 남지 않은 말을 모읍니다. '
               '같은 김치도 땅마다 ‘짐치’, ‘기무치’, ‘Kim Chee’로 불렸듯, 여러분이 기억하는 이름이 이 아카이브의 빈칸을 채웁니다.</p>'
               f'<p class="contribute-actions"><a class="contribute-open" href="{S}/page/contribute">제보하기</a>'
               f'<a class="contribute-form-link" href="{S}/page/contribute">양식으로 한 번에 쓰기 →</a></p></div>'
               '<ol class="contribute-steps">'
               '<li><strong>알려 주기</strong><span>말·호칭과 뜻, 어느 문화권에서 썼는지를 적습니다. 쓰던 곳과 때, 기억은 적고 싶은 만큼만. 대화하듯 한 단계씩 물어봅니다.</span></li>'
               '<li><strong>검수</strong><span>보내 주신 내용은 바로 보이지 않습니다. 관리자가 읽고 개인정보가 없는지 확인합니다.</span></li>'
               '<li><strong>공개</strong><span>‘이용자 제보’ 표시를 달아 공개합니다. 문헌 근거가 있는 자료와는 구분해서 보여 줍니다.</span></li>'
               '</ol>'
               '<p class="contribute-privacy">이름은 적지 않아도 되고 연락처는 받지 않습니다. 다른 사람의 실명이나 연락처는 적지 말아 주세요.</p>'
               '</div>')

    # 더 깊이 보기(온톨로지 정의서는 푸터에 있다)
    out.append('<div class="home-section"><div class="section-title"><h2>더 깊이 보기</h2><p>데이터를 직접 다뤄 보기</p></div>'
               '<ul class="path-grid">'
               f'<li><a class="path-card" href="{S}/page/ask"><strong>자료에게 묻기</strong>'
               '<span>우리말로 물으면 지식그래프에서 찾아 답합니다.</span></a></li>'
               f'<li><a class="path-card" href="{S}/page/sparql"><strong>SPARQL 질의 <span class="badge-research">연구자용</span></strong>'
               '<span>예제 질의 12개로 그라운딩 결과와 값 단위 근거를 검색합니다. SPARQL 을 아는 분을 위한 화면입니다.</span></a></li>'
               '<li><a class="path-card" href="https://yunu-jeon.github.io/DH-Korean-Diaspora/"><strong>정적 아카이브</strong>'
               '<span>지도와 전시 서사로 보는 원래 사이트.</span></a></li>'
               "</ul></div>")
    return "\n".join(out)


GROUP_ORDER = [("고려인", "group-koryo"), ("재일조선인", "group-zainichi"), ("하와이 한인", "group-hawaii")]


def all_items(**params):
    out, page = [], 1
    while True:
        rows = api("GET", "items", params={**params, "site_id": 1, "is_public": 1, "per_page": 100, "page": page})
        out += rows
        if len(rows) < 100:
            return out
        page += 1


def res_ids(it, term):
    return [v["value_resource_id"] for v in it.get(term, []) if v.get("value_resource_id")]


def aspect_html(value, hanja, key, desc, d):
    """측면 페이지: 그 측면의 생활 장면을 문화권별로, 설명 전문·관련 사진·생활 대상과 그 문화권의 말·각주까지 한 화면에."""
    scenes = [s for s in d["scenes"] if value in [v.get("@value") for v in s.get("dia:aspect", [])]]
    concepts = [c for c in d["concepts"] if value in [v.get("@value") for v in c.get("dia:aspect", [])]]
    concept_ids = {c["o:id"] for c in concepts}
    words = [w for w in d["words"] if set(res_ids(w, "dia:denotes")) & concept_ids]
    out = [f'<div class="aspect-head aspect-{key}"><span class="hanja">{hanja}</span><div>'
           '<p class="aspect-eyebrow">생활문화의 네 측면</p>'
           f'<h2>{esc(value)}</h2><p class="aspect-lead">{esc(desc)}</p>'
           f'<p class="aspect-stats">생활 장면 {len(scenes)} · 생활 대상 {len(concepts)} · 어휘 {len(words)}</p></div></div>',
           '<ul class="aspect-switch">']
    for v2, h2, k2, _ in ASPECTS:
        cls = ' class="is-current"' if k2 == key else ""
        out.append(f'<li><a{cls} href="{S}/page/aspect-{k2}"><span>{h2}</span> {esc(v2)}</a></li>')
    out.append("</ul>")

    for gname, gcls in GROUP_ORDER:
        rows = [s for s in scenes if group_name(s) == gname]
        if not rows:
            continue
        out.append(f'<div class="aspect-group {gcls}"><h2 class="aspect-group-title">{esc(gname)}<span>생활 장면 {len(rows)}</span></h2>')
        for s in rows:
            out.append(scene_html(s, gname, d))
        out.append("</div>")

    # 같은 대상, 다른 이름: 이 측면의 생활 대상마다 문화권별로 부른 말
    table = []
    for c in concepts:
        cells = []
        for gname, _ in GROUP_ORDER:
            ws = [w for w in words if c["o:id"] in res_ids(w, "dia:denotes") and group_name(w) == gname]
            cells.append(", ".join(f'<a href="{S}/item/{w["o:id"]}">{esc(w["o:title"])}</a>' for w in ws) or '<span class="none">—</span>')
        if any("href" in x for x in cells):
            table.append(f'<tr><th scope="row"><a href="{S}/item/{c["o:id"]}">{esc(c["o:title"])}</a></th>'
                         + "".join(f"<td>{x}</td>" for x in cells) + "</tr>")
    if table:
        out.append('<div class="aspect-words"><h2>같은 대상, 다른 이름</h2>'
                   '<p>이 측면의 생활 대상을 문화권마다 무엇이라 불렀는지 나란히 놓았습니다. 말을 누르면 뜻과 근거를 볼 수 있습니다.</p>'
                   '<div class="table-scroll"><table><thead><tr><th scope="col">생활 대상</th>'
                   + "".join(f'<th scope="col" class="{gcls}">{esc(g)}</th>' for g, gcls in GROUP_ORDER)
                   + "</tr></thead><tbody>" + "".join(table) + "</tbody></table></div></div>")
    return "\n".join(out)


def scene_html(s, gname, d):
    notes = {}  # "kwon2020:107" → 번호

    def refs(v):
        nums = []
        for loc in (v.get("@annotation") or {}).get("prov:atLocation", []):
            notes.setdefault(loc["@value"], len(notes) + 1)
            nums.append(notes[loc["@value"]])
        return "".join(f'<sup class="fn-ref">{n}</sup>' for n in sorted(set(nums)))

    def basis(v):
        b = ((v.get("@annotation") or {}).get("dia:basis") or [{}])[0].get("@value", "")
        return {"해석": ' <span class="basis basis-interp">해석</span>',
                "문헌 외": ' <span class="basis basis-extra">문헌 외</span>'}.get(b, "")

    paras = "".join(f'<p>{esc(v["@value"])}{refs(v)}{basis(v)}</p>' for v in s.get("dcterms:description", []))
    places = [v.get("display_title") for v in s.get("dcterms:spatial", []) if v.get("display_title") not in (None, gname)]
    meta = " · ".join(x for x in [*places, val(s, "dcterms:temporal")] if x)

    subjects = res_ids(s, "dcterms:subject")
    terms = []
    for v in s.get("dcterms:subject", []):
        if not v.get("value_resource_id"):
            continue
        ws = [w["o:title"] for w in d["words"] if v["value_resource_id"] in res_ids(w, "dia:denotes") and group_name(w) == gname]
        said = f'<span class="scene-words">{esc(" · ".join(ws))}</span>' if ws else ""
        terms.append(f'<li><a href="{S}/item/{v["value_resource_id"]}">{esc(v["display_title"])}</a>{said}</li>')
    photos = [p for p in d["photos"] if set(res_ids(p, "dcterms:subject")) & set(subjects) and group_name(p) == gname][:3]

    fn = []
    for key, n in notes.items():
        sid, _, page = key.partition(":")
        src = d["sources"].get(sid)
        where = f"{page}쪽" if page.replace("-", "").isdigit() else page
        if src:
            who = re.sub(r"\s*\(.*\)$", "", val(src, "dcterms:creator"))
            year = val(src, "dcterms:date")[:4]
            label = f'{esc(who)}{f"({year})" if year else ""}, <a href="{S}/item/{src["o:id"]}">「{esc(src["o:title"])}」</a>'
        else:
            label = esc(sid)
        fn.append(f"<li>{label}, {esc(where)}</li>")

    out = [f'<div class="aspect-scene{" has-photos" if photos else ""}">']
    if photos:
        out.append('<div class="scene-photos">' + "".join(
            f'<a href="{S}/item/{p["o:id"]}" title="{esc(p["o:title"])}"><img src="{esc(image_url(p, 600))}" alt="{esc(p["o:title"])}" loading="lazy"></a>'
            for p in photos) + "</div>")
    out.append('<div class="scene-text">'
               f'<h3><a href="{S}/item/{s["o:id"]}">{esc(s["o:title"])}</a></h3>'
               + (f'<p class="scene-meta">{esc(meta)}</p>' if meta else "") + paras
               + (f'<ul class="scene-terms">{"".join(terms)}</ul>' if terms else "")
               + (f'<div class="footnotes"><ol>{"".join(fn)}</ol></div>' if fn else "")
               + "</div></div>")
    return "".join(out)


def aspect_data():
    t = templates()
    tid = lambda label: [t[label]["o:id"]]
    return {"scenes": all_items(resource_template_id=tid("생활 장면")),
            "concepts": all_items(resource_template_id=tid("생활 대상")),
            "words": all_items(resource_template_id=tid("어휘")),
            "photos": public_photos(),
            "sources": {val(x, "dcterms:identifier"): x for x in all_items(resource_template_id=tid("출처"))}}


def main():
    site = next(s for s in api("GET", "sites") if s["o:slug"] == SITE_SLUG)
    data = {"o:site": {"o:id": site["o:id"]}, "o:title": "홈", "o:slug": "home", "o:is_public": True,
            "o:block": [{"o:layout": "html", "o:data": {"html": home_html()}}]}
    pages = {p["o:slug"]: p for p in api("GET", "site_pages", params={"site_id": site["o:id"]})}
    home = api("PUT", f"site_pages/{pages['home']['o:id']}", data) if "home" in pages else api("POST", "site_pages", data)

    # 측면 페이지 넷(홈의 食·呼·事·學 카드가 여기로 온다. 메뉴에는 넣지 않음)
    d = aspect_data()
    for value, hanja, key, desc in ASPECTS:
        slug = f"aspect-{key}"
        page = {"o:site": {"o:id": site["o:id"]}, "o:title": f"{value} {hanja}", "o:slug": slug, "o:is_public": True,
                "o:block": [{"o:layout": "html", "o:data": {"html": aspect_html(value, hanja, key, desc, d)}}]}
        made = api("PUT", f"site_pages/{pages[slug]['o:id']}", page) if slug in pages else api("POST", "site_pages", page)
        print(f"aspect page {made['o:id']} → {S}/page/{slug}")

    # 메뉴: 자료 둘러보기 · 자료에게 묻기 · SPARQL(연구자용) (홈은 로고로 간다. 제보하기는 홈의 제보 안내 칸)
    def page_nav(slug, label):
        return {"type": "page", "data": {"label": label, "id": pages[slug]["o:id"]}, "links": []} if slug in pages else None
    nav = [{"type": "browse", "data": {"label": "자료 둘러보기", "query": ""}, "links": []},
           page_nav("ask", ""), page_nav("sparql", "SPARQL 질의 (연구자용)")]
    api("PATCH", f"sites/{site['o:id']}", {"o:navigation": [n for n in nav if n], "o:homepage": {"o:id": home["o:id"]}})
    print(f"home page {home['o:id']} → {S}")


main()
