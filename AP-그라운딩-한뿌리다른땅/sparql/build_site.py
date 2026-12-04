# -*- coding: utf-8 -*-
"""queries.json 으로 Omeka S 공개 사이트 「한 뿌리, 다른 땅」의 'SPARQL 검색' 페이지를 만든다(있으면 고친다).
페이지 = 머리말(HTML 블록) + Sparql 모듈의 검색 블록 + 예제 질의 카드(HTML 블록). 카드를 누르면 ?query= 로 질의가 채워져 바로 실행된다.
사용: py build_site.py <키 JSON: {"key_identity": …, "key_credential": …}>
"""
import sys, json, html, urllib.request, urllib.parse
from pathlib import Path

BASE = "http://localhost:8000/api"
KEY = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
Q = json.loads((Path(__file__).parent / "queries.json").read_text(encoding="utf-8"))
SITE = {"o:title": "한 뿌리, 다른 땅", "o:slug": "hanppuri", "o:theme": "hanppuri"}  # 테마: omeka-themes/hanppuri
PAGE_SLUG = "sparql"


def api(method, path, data=None, params=None):
    url = f"{BASE}/{path}?{urllib.parse.urlencode({**(params or {}), **KEY}, doseq=True)}"
    req = urllib.request.Request(url, method=method, headers={"Content-Type": "application/json"},
                                 data=json.dumps(data).encode("utf-8") if data is not None else None)
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} → {e.code}: {e.read().decode('utf-8')[:600]}")


def full_query(q):
    return Q["prefixes"] + q["query"].replace("GRAPH", Q["graph"])


# 예제 질의 묶음(queries.json 의 id → 묶음). 묶음에 없는 질의는 '그 밖의 질의'로 간다.
GROUPS = [
    ("말과 대상", ["word-search", "one-root", "borrowed-words", "interpretation"]),
    ("장면과 문화권", ["aspect-scenes", "group-aspect-count", "places"]),
    ("근거", ["scene-evidence", "pages-of-source", "basis-interpretation", "sentence-evidence"]),
    ("검수", ["to-check"]),
]


def count_items(template_label):
    """이 템플릿을 쓰는 공개 아이템 수(실행할 때 Omeka 에서 센다)."""
    tpl = next(t for t in api("GET", "resource_templates", params={"per_page": 100}) if t["o:label"] == template_label)
    url = f"{BASE}/items?" + urllib.parse.urlencode({"resource_template_id": tpl["o:id"], "per_page": 1, "is_public": 1})
    with urllib.request.urlopen(url) as r:
        return int(r.headers.get("Omeka-S-Total-Results", 0))


def count_evidence():
    """값 단위 근거(근거 그래프의 rdf:Statement) 수."""
    q = ("PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> SELECT (COUNT(?s) AS ?n) "
         "FROM <https://yunu-jeon.github.io/DH-Korean-Diaspora/graph/evidence> WHERE { ?s a rdf:Statement }")
    req = urllib.request.Request("http://localhost:8000/sparql?query=" + urllib.parse.quote(q),
                                 headers={"Accept": "application/sparql-results+json"})
    with urllib.request.urlopen(req) as r:
        return int(json.load(r)["results"]["bindings"][0]["n"]["value"])


def intro_html():
    """방문자용 머리말 + 데이터 규모(실행할 때 센 수). 예제 질의가 바로 아래, 질의 칸은 그 아래."""
    stats = [(count_items("생활 장면"), "생활 장면"), (count_items("어휘"), "어휘"), (count_items("생활 대상"), "생활 대상"),
             (count_items("장소"), "장소"), (count_items("문화권"), "문화권"), (count_items("출처"), "출처 문헌"),
             (count_evidence(), "값마다 단 근거")]
    return "\n".join([
        '<p class="eyebrow">데이터와 방법 <span class="badge-research">연구자용</span></p>',
        "<h1>아카이브를 질의로 직접 찾기</h1>",
        '<p class="research-note">이 화면은 데이터를 직접 다루려는 연구자를 위한 곳입니다. '
        '자료를 둘러보려면 <a href="/s/hanppuri/item">자료 둘러보기</a>나 홈의 <a href="/s/hanppuri">생활문화의 네 측면</a>에서 시작하세요.</p>',
        '<p class="lead">이 아카이브의 모든 자료는 서로 이어진 데이터(지식그래프)로도 공개되어 있습니다. '
        "질의 언어 SPARQL 로 ‘하와이 한인의 먹는 것 장면’, ‘해석이 들어간 값과 그 근거’처럼 원하는 조건을 걸어 찾을 수 있습니다. "
        "SPARQL 을 몰라도 아래 예제를 누르면 질의와 결과가 함께 나옵니다.</p>",
        '<p class="hint">우리말로 묻고 싶다면 <a href="/s/hanppuri/page/ask">자료에게 묻기</a>를 쓰세요.</p>',
        '<ul class="stat-row">' + "".join(f'<li class="stat"><b>{n}</b>{label}</li>' for n, label in stats) + "</ul>",
    ])


def examples_html():
    """예제 질의를 묶음별 작은 카드로. 카드 전체가 링크이고 결과(#results)로 바로 내려간다."""
    by_id = {q["id"]: (n, q) for n, q in enumerate(Q["queries"], 1)}
    grouped = [(name, [by_id[i] for i in ids if i in by_id]) for name, ids in GROUPS]
    rest = [by_id[i] for i in by_id if not any(i in ids for _, ids in GROUPS)]
    if rest:
        grouped.append(("그 밖의 질의", rest))
    out = ['<div class="section-title"><h2>예제로 시작하기</h2>'
           '<p>누르면 아래 질의 칸에 채워지고 결과가 나옵니다</p></div>']
    for name, items in grouped:
        out.append(f'<div class="example-group"><h3>{html.escape(name)}</h3><ul class="example-grid">')
        for n, q in items:
            href = "?" + urllib.parse.urlencode({"query": full_query(q)}) + "#results"
            out.append(f'<li><a class="example-card" href="{html.escape(href)}"><span class="num">{n:02d}</span>'
                       f'<strong>{html.escape(q["title"])}</strong><span class="desc">{html.escape(q["scenario"])}</span>'
                       '<span class="go">실행 →</span></a></li>')
        out.append("</ul></div>")
    out.append('<p class="notice"><strong>직접 쓸 때</strong> — 이 저장소(ARC2)는 필수 패턴이 5개 이상이면 오류가 나므로 4개까지만 쓰고 '
               '나머지는 <code>OPTIONAL</code> 로 감쌉니다. <code>REGEX</code> 에는 늘 <code>"i"</code> 옵션을 붙입니다. '
               '그라운딩 결과만 보려면 <code>FROM &lt;…/graph/grounding&gt;</code> 을 붙입니다.</p>')
    return "\n".join(out)


def main():
    sites = [s for s in api("GET", "sites") if s["o:slug"] == SITE["o:slug"]]
    site = sites[0] if sites else api("POST", "sites", {**SITE, "o:is_public": True,
                                                          "o:summary": "한인 디아스포라 생활문화·어휘 아카이브"})
    page_data = {
        "o:site": {"o:id": site["o:id"]}, "o:title": "SPARQL 검색", "o:slug": PAGE_SLUG, "o:is_public": True,
        "o:block": [
            {"o:layout": "html", "o:data": {"html": intro_html()}},
            {"o:layout": "html", "o:data": {"html": examples_html()}},   # 예제가 먼저(빈 질의 칸보다)
            {"o:layout": "sparql", "o:data": {"interface": "default"}},
        ],
    }
    pages = [p for p in api("GET", "site_pages", params={"site_id": site["o:id"]}) if p["o:slug"] == PAGE_SLUG]
    page = api("PUT", f"site_pages/{pages[0]['o:id']}", page_data) if pages else api("POST", "site_pages", page_data)

    # 사이트 메뉴·홈은 build_home.py 가 정한다. 여기서는 메뉴에 검색 페이지가 없을 때만 맨 뒤에 더한다.
    nav = site.get("o:navigation", [])
    if not any(n["type"] == "page" and n["data"].get("id") == page["o:id"] for n in nav):
        nav = nav + [{"type": "page", "data": {"label": "SPARQL 질의", "id": page["o:id"]}, "links": []}]
    api("PATCH", f"sites/{site['o:id']}", {"o:navigation": nav, "o:theme": SITE["o:theme"]})
    print(f"site {site['o:id']} /s/{SITE['o:slug']} · page {page['o:id']} /s/{SITE['o:slug']}/page/{PAGE_SLUG}")


main()
