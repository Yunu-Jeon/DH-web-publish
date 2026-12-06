# -*- coding: utf-8 -*-
"""Omeka 사이트 「한 뿌리, 다른 땅」의 홈 페이지를 만든다(있으면 고친다).
어두운 전시실 첫 화면(큰 제목 + 휘어진 사진 전시, 새로 고칠 때마다 가운데 사진이 바뀜) → 소개·기획 의도 → 생활문화(食·呼·事·學 장식 + 문화권 카드) → 제보 안내.
측면 페이지 넷(aspect-eat·call·work·learn)도 만든다: 그 측면의 생활 장면을 문화권별로 설명·사진·말·각주까지.
숫자는 실행할 때 Omeka API 에서 센다. 홈으로 지정하고, Omeka 메뉴는 비운다(메뉴는 테마 헤더에 고정, SPARQL 은 테마 푸터).
제보하기 단추는 제보 양식 페이지(/page/contribute)로 간다.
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


SP = pid("dcterms:spatial")
ASPECTS = [("먹는 것", "食", "eat", "밥상과 김치, 잔칫상. 낯선 땅의 재료로 이어 간 음식"),
           ("부르는 것", "呼", "call", "같은 것을 땅마다 다르게 부른 말과 스스로를 부르는 이름"),
           ("일하는 것", "事", "work", "농사와 장사, 노동. 정착을 가능하게 한 생업"),
           ("배우는 것", "學", "learn", "한글학교와 민족학교. 말과 글을 이어 가려는 배움")]
# 문화권은 Omeka 의 '문화권' 아이템에서 읽는다(새 문화권을 넣으면 홈·측면 페이지에 저절로 생긴다).
# 아래는 고른 대표 사진(사진 식별자, IIIF 영역 x,y,w,h — 없으면 사진 전체)과 순서·색 클래스. 여기 없는 문화권은
# 제목 순으로 뒤에 붙고, 그 문화권의 첫 공개 사진을 쓰며, 색은 테마의 기본색(group-other)을 쓴다.
GROUP_PICK = {"group:koryo": ("group-koryo", "record:commons-chirchik-rice-field-1937", None),
              "group:zainichi": ("group-zainichi", "record:commons-tsuruhashi-kimchi-shop-2008", None),
              "group:hawaii": ("group-hawaii", "record:ia-the-friend-1914-12-p271", "1896,744,861,569")}  # 『The Friend』의 한국 장면만
# 첫 화면 사진 전시의 기본 순서(스크립트가 없을 때. 나머지 공개 사진은 그 뒤에)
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


_groups = None
def groups():
    """문화권 목록: [{item, title, cls, photo, region}] — GROUP_PICK 순서가 먼저, 나머지는 제목 순."""
    global _groups
    if _groups is None:
        rows = all_items(resource_template_id=[templates()["문화권"]["o:id"]])
        order = list(GROUP_PICK)
        rows.sort(key=lambda g: (order.index(val(g, "dcterms:identifier")) if val(g, "dcterms:identifier") in order else len(order), g["o:title"]))
        _groups = []
        for g in rows:
            cls, photo, region = GROUP_PICK.get(val(g, "dcterms:identifier"), ("group-other", None, None))
            _groups.append({"item": g, "title": g["o:title"], "cls": cls, "photo": photo, "region": region})
    return _groups


def group_name(it):
    titles = {g["title"] for g in groups()}
    for v in it.get("dcterms:spatial", []):
        if (v.get("display_title") or "") in titles:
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

    # ⓪ 첫 화면: 어두운 전시실. 가운데 큰 제목과 한 줄 소개, 그 아래 휘어진 벽에 건 사진들.
    #    사진 순서는 테마의 home.js 가 불러올 때마다 섞어서, 가운데(대표) 사진이 새로 고칠 때마다 바뀐다.
    #    검색창은 테마(layout.phtml·home.js)가 소개 문장 바로 아래에 넣는다.
    #    제목 뒤에는 네 측면(食·呼·事·學)을 큰 한자로 아주 옅게 깔아 천천히 떠다니게 한다(장식, 누르는 곳 아님).
    out = ['<div class="exhibit">', '<div class="exhibit-head">', '<ul class="aspect-ornament" aria-hidden="true">']
    out += [f'<li><span class="hanja notranslate">{hanja}</span></li>' for value, hanja, key, desc in ASPECTS]
    out += ['</ul>',
           '<p class="exhibit-site notranslate">한 뿌리, 다른 땅</p>',
           '<h2 class="exhibit-title">같기도 하고,<br>아니 같기도 하고</h2>',
           '<p class="exhibit-lead">세계 여러 땅의 한인들. 한 뿌리에서 흩어져 다른 땅에 자리 잡은 사람들이 '
           '무엇을 먹고, 어떻게 부르고, 일하고, 배웠는지를 문헌 근거와 함께 모았습니다.</p>',
           '</div>',
           '<ul class="exhibit-gallery">']
    for p in photos:
        meta = " · ".join(x for x in (group_name(p), val(p, "dcterms:date")[:4]) if x)
        out.append(f'<li><a class="exhibit-card" href="{S}/item/{p["o:id"]}">'
                   f'<img src="{esc(image_url(p, 800))}" alt="{esc(p["o:title"])}" loading="lazy">'
                   f'<span class="exhibit-cap"><span class="exhibit-cap-title">{esc(p["o:title"])}</span>'
                   f'<span class="exhibit-cap-meta">{esc(meta)}</span>'
                   f'<span class="exhibit-cap-credit">{esc(val(p, "dcterms:rightsHolder"))}</span></span></a></li>')
    out.append('</ul></div>')

    # ① 소개·기획 의도
    q_refs = {"resource_template_id": [t["출처"]["o:id"]]}
    out += ['<div class="home-section home-intro">',
            '<h2>이 아카이브에 대하여</h2>',
            '<div class="intro-cols">',
            '<div><h3>소개</h3><p>이 아카이브는 세계 여러 땅에 자리 잡은 한인 문화권의 생활문화를 식(食) 먹는 것, 호(呼) 부르는 것, '
            '사(事) 일하는 것, 학(學) 배우는 것 네 측면과, 그것을 부르던 말로 보여 드립니다.</p></div>',
            '<div><h3>기획 의도</h3><p>한 뿌리에서 흩어진 사람들이 다른 땅에서 무엇을 먹고, 어떻게 부르고, 어떻게 일하고 배웠는지를 '
            '문헌에 근거한 생활 장면과 어휘로 모읍니다. 말(어휘)과 그 말이 가리키는 대상(생활 대상)을 따로 기술해, '
            '같은 대상을 문화권마다 다르게 부르는 모습을 나란히 볼 수 있게 했습니다. 각 자료의 근거 문헌과 쪽수는 자료 화면 아래 ‘출처’에 있습니다.</p>'
            f'<p class="intro-more"><a href="{esc(browse(q_refs))}">참고문헌 {sources}편</a></p></div>',
            '</div>']
    # 소개 끝의 한 줄 안내 → 바로 아래 문화권으로 이어진다
    out += ['<p class="ornament-note">같은 네 측면이 땅마다 어떻게 달라졌는지, 문화권을 골라 들어가 보세요.</p>',
            '</div>']

    # ② 문화권 카드(→ 그 문화권 자료). 네 측면 장식은 첫 화면 제목 뒤에 있다.
    #    측면·문화권으로 좁혀 보기는 자료 목록 화면(browse.phtml, ?group=…&aspect=…)이 맡는다. 문화권 카드는 늘어나는 만큼 줄을 바꿔 채운다.
    group_q = lambda gid: {"property[1][property]": SP, "property[1][type]": "res", "property[1][text]": gid}
    gs = groups()
    out += ['<div class="home-section home-culture">',
            '<div class="section-title"><h2>문화권</h2>'
            f'<p><a href="{S}/item">전체 보기</a></p></div><ul class="group-grid">']
    photos_all = public_photos()
    words = all_items(resource_template_id=[t["어휘"]["o:id"]])
    for gr in gs:
        g = gr["item"]
        p = item_by_ident(gr["photo"]) if gr["photo"] else next((x for x in photos_all if g["o:id"] in res_ids(x, "dcterms:spatial")), None)
        desc = first_sentence((g.get("dcterms:description") or [{}])[0].get("@value", ""))
        img = (f'<img src="{esc(image_url(p, 800, gr["region"]))}" alt="" loading="lazy">' if p
               else f'<span class="group-card-blank" aria-hidden="true">{esc(g["o:title"][:1])}</span>')
        # 자료 수는 목록 화면과 같게: 그 문화권이 걸린 자료 + 그 문화권의 어휘가 부른 생활 대상
        denoted = {c for w in words if g["o:id"] in res_ids(w, "dcterms:spatial") for c in res_ids(w, "dia:denotes")}
        n = count(group_q(g["o:id"])) + len(denoted)
        out.append(f'<li class="{gr["cls"]}"><a class="group-card" href="{S}/item?group={g["o:id"]}">{img}'
                   f'<strong>{esc(g["o:title"])}</strong>'
                   f'<span class="group-card-desc">{esc(desc)}</span>'
                   f'<span class="group-card-count">자료 {n}건</span></a></li>')
    out.append('</ul></div>')

    # ④ 제보 안내: 무엇을 모으고 어떻게 공개되는지 + 제보하기 단추(제보 양식 페이지로)
    out.append('<div class="home-section home-contribute"><div class="contribute-intro">'
               '<h2>우리 집에서는 이렇게 불렀어요</h2>'
               '<p>할머니가 부르던 음식 이름, 집안에서 쓰던 호칭처럼 문헌에 잘 남지 않은 말을 모읍니다. '
               '같은 김치도 땅마다 ‘짐치’, ‘기무치’, ‘Kim Chee’로 불렸듯, 여러분이 기억하는 이름이 이 아카이브의 빈칸을 채웁니다.</p>'
               f'<p class="contribute-actions"><a class="contribute-button" href="{S}/page/contribute">제보하기</a></p></div>'
               '<ol class="contribute-steps">'
               '<li><strong>알려 주기</strong><span>말·호칭과 뜻, 어느 문화권에서 썼는지를 양식에 적습니다. 쓰던 곳과 때, 기억은 적고 싶은 만큼만.</span></li>'
               '<li><strong>검수</strong><span>보내 주신 내용은 바로 보이지 않습니다. 관리자가 읽고 개인정보가 없는지 확인합니다.</span></li>'
               '<li><strong>공개</strong><span>‘이용자 제보’ 표시를 달아 공개합니다. 문헌 근거가 있는 자료와는 구분해서 보여 줍니다.</span></li>'
               '</ol>'
               '</div>')

    return "\n".join(out)


def group_order():
    """측면 페이지의 문화권 순서와 색 클래스: [(이름, 클래스)]"""
    return [(g["title"], g["cls"]) for g in groups()]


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
    out = [f'<div class="aspect-head aspect-{key}"><span class="hanja notranslate">{hanja}</span><div>'
           '<p class="aspect-eyebrow">생활문화의 네 측면</p>'
           f'<h2>{esc(value)}</h2><p class="aspect-lead">{esc(desc)}</p>'
           f'<p class="aspect-stats">생활 장면 {len(scenes)} · 생활 대상 {len(concepts)} · 어휘 {len(words)}</p></div></div>',
           '<ul class="aspect-switch">']
    for v2, h2, k2, _ in ASPECTS:
        cls = ' class="is-current"' if k2 == key else ""
        out.append(f'<li><a{cls} href="{S}/page/aspect-{k2}"><span class="notranslate">{h2}</span> {esc(v2)}</a></li>')
    out.append("</ul>")

    for gname, gcls in group_order():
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
        for gname, _ in group_order():
            ws = [w for w in words if c["o:id"] in res_ids(w, "dia:denotes") and group_name(w) == gname]
            cells.append(", ".join(f'<a href="{S}/item/{w["o:id"]}">{esc(w["o:title"])}</a>' for w in ws) or '<span class="none">—</span>')
        if any("href" in x for x in cells):
            table.append(f'<tr><th scope="row"><a href="{S}/item/{c["o:id"]}">{esc(c["o:title"])}</a></th>'
                         + "".join(f"<td>{x}</td>" for x in cells) + "</tr>")
    if table:
        out.append('<div class="aspect-words"><h2>같은 대상, 다른 이름</h2>'
                   '<p>이 측면의 생활 대상을 문화권마다 무엇이라 불렀는지 나란히 놓았습니다. 말을 누르면 뜻과 근거를 볼 수 있습니다.</p>'
                   '<div class="table-scroll"><table><thead><tr><th scope="col">생활 대상</th>'
                   + "".join(f'<th scope="col" class="{gcls}">{esc(g)}</th>' for g, gcls in group_order())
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
    # 이 장면에 이어 둔 사진(dcterms:relation)을 먼저, 그다음 같은 문화권에서 같은 생활 대상을 찍은 사진
    linked = [p for p in d["photos"] if s["o:id"] in res_ids(p, "dcterms:relation")]
    same = [p for p in d["photos"] if p not in linked and set(res_ids(p, "dcterms:subject")) & set(subjects) and group_name(p) == gname]
    photos = (linked + same)[:3]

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

    # Omeka 메뉴는 비운다(메뉴는 테마 헤더에 고정. SPARQL 은 테마 푸터, 자료에게 묻기는 오른쪽 아래 단추)
    api("PATCH", f"sites/{site['o:id']}", {"o:navigation": [], "o:homepage": {"o:id": home["o:id"]}})
    print(f"home page {home['o:id']} → {S}")


main()
