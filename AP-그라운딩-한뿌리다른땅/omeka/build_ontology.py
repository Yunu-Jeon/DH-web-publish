# -*- coding: utf-8 -*-
"""어휘설명.ttl 로 Omeka 사이트 「한 뿌리, 다른 땅」의 '온톨로지 정의서' 페이지(/page/ontology)를 만든다(있으면 고친다).
SPARQL 질의 페이지와 같은 꼴: 머리말 + 숫자 + 용어 카드. 용어의 IRI 와 내려받기 파일(ns.ttl 등)은 Namespace URI(GitHub Pages)에 그대로 둔다.
사용: py build_ontology.py <키 JSON>
"""
import sys, json, html, urllib.request, urllib.parse
from pathlib import Path
from rdflib import Graph
from rdflib.namespace import RDF, RDFS, XSD

KEY = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
BASE = "http://localhost:8000/api"
SITE_SLUG, PAGE_SLUG = "hanppuri", "ontology"
TTL = Path(__file__).resolve().parents[2] / "10주차_기술규칙_어휘설명" / "어휘설명.ttl"
NS = "https://yunu-jeon.github.io/DH-Korean-Diaspora/ns#"
FILES = NS.rstrip("#")   # ns.ttl · ns.rdf · ns.jsonld 이 놓인 곳(build_ns.py 가 만든다)
VERSION, ISSUED, CREATOR = "1.1", "2026-11-03", "Yunu-Jeon"
SKOS, SKOSXL = "http://www.w3.org/2004/02/skos/core#", "http://www.w3.org/2008/05/skos-xl#"
SHORT = {str(RDFS): "rdfs:", str(XSD): "xsd:", SKOS: "skos:", SKOSXL: "skosxl:", NS: "dia:"}
# AP(application-profile.md §3)에서 각 용어가 쓰이는 클래스 — build_ns.py 와 같음
USED_IN = {
    "Scene": ["생활 장면(클래스 자체)"],
    "aspect": ["생활 장면", "생활 대상"],
    "citation": ["자료", "생활 장면", "어휘"],
    "variantForm": ["어휘"], "gloss": ["어휘"], "denotes": ["어휘"],
    "sourceLanguage": ["어휘"], "etymologyNote": ["어휘"],
    "basis": ["모든 클래스의 값 주석(value annotation)"],
}
esc = html.escape


def api(method, path, data=None, params=None):
    url = f"{BASE}/{path}?{urllib.parse.urlencode({**(params or {}), **KEY}, doseq=True)}"
    req = urllib.request.Request(url, method=method, headers={"Content-Type": "application/json"},
                                 data=json.dumps(data).encode("utf-8") if data is not None else None)
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} → {e.code}: {e.read().decode('utf-8')[:600]}")


def short(u):
    s = str(u)
    return next((pre + s[len(full):] for full, pre in SHORT.items() if s.startswith(full)), s)


def page_html():
    g = Graph().parse(TTL)
    terms = sorted({s for s in g.subjects(RDF.type, None) if str(s).startswith(NS)},
                   key=lambda s: (0 if (s, RDF.type, RDFS.Class) in g else 1, str(s)))
    n_class = sum(1 for t in terms if (t, RDF.type, RDFS.Class) in g)
    out = [
        '<p class="eyebrow">데이터와 방법 <span class="badge-research">연구자용</span></p>',
        '<h1>온톨로지 정의서 <span class="ns-title-en">Diaspora Ontology</span></h1>',
        '<p class="research-note">이 화면은 데이터 구조를 알고 싶은 연구자를 위한 곳입니다. '
        '자료를 둘러보려면 <a href="/s/hanppuri">홈</a>에서 문화권을 골라 시작하세요.</p>',
        '<p class="lead">이 아카이브는 Dublin Core·SKOS·SKOS-XL 같은 표준 어휘를 먼저 쓰고, 표준에 없는 것만 '
        '자체 어휘 <code>dia:</code> 로 정의했습니다. 아래는 그 용어들의 뜻과 쓰는 곳입니다. '
        '데이터를 직접 찾으려면 <a href="/s/hanppuri/page/sparql">SPARQL 질의</a>를 쓰세요.</p>',
        '<ul class="stat-row">'
        f'<li class="stat"><b>{n_class}</b>클래스</li><li class="stat"><b>{len(terms) - n_class}</b>속성</li>'
        f'<li class="stat"><b>{VERSION}</b>버전 ({ISSUED})</li></ul>',
        # HTML 블록은 dl/dt/dd 를 지우므로 div·span 으로 쓴다
        '<div class="ns-meta">',
        f'<div><span class="ns-k">Namespace URI</span><span class="ns-v"><code>{esc(NS)}</code></span></div>',
        '<div><span class="ns-k">접두어</span><span class="ns-v"><code>dia</code></span></div>',
        f'<div><span class="ns-k">만든 이</span><span class="ns-v">{esc(CREATOR)}</span></div>',
        '<div><span class="ns-k">내려받기</span><span class="ns-v ns-files">'
        + "".join(f'<a href="{FILES}.{ext}">{label}</a>' for ext, label in [("ttl", "Turtle"), ("rdf", "RDF/XML"), ("jsonld", "JSON-LD")])
        + '</span></div>',
        '</div>',
        f'<div class="section-title"><h2>용어</h2><p>클래스 {n_class}개, 속성 {len(terms) - n_class}개</p></div>',
        '<ul class="term-grid">',
    ]
    for t in terms:
        local = str(t)[len(NS):]
        is_class = (t, RDF.type, RDFS.Class) in g
        rows = []
        for label, pred in [("정의역", RDFS.domain), ("치역", RDFS.range)]:
            v = g.value(t, pred)
            if v is not None:
                rows.append((label, f"<code>{esc(short(v))}</code>"))
        rows.append(("쓰는 곳", esc(", ".join(USED_IN.get(local, [])))))
        out.append(
            f'<li class="term-card"><span class="term-head"><code class="term-id">dia:{esc(local)}</code>'
            f'<span class="term-kind">{"클래스" if is_class else "속성"}</span></span>'
            f'<strong>{esc(str(g.value(t, RDFS.label) or local))}</strong>'
            f'<p>{esc(str(g.value(t, RDFS.comment) or ""))}</p>'
            '<div class="term-rows">'
            + "".join(f'<div><span class="ns-k">{k}</span><span class="ns-v">{v}</span></div>' for k, v in rows)
            + '</div></li>')
    out += ['</ul>',
            '<p class="notice"><strong>가져다 쓸 때</strong> — Omeka S 같은 도구에서 이 어휘를 가져올 때는 위 Namespace URI 와 '
            '접두어 <code>dia</code> 를 그대로 쓰고, 파일 주소로 Turtle(<code>ns.ttl</code>) 또는 RDF/XML(<code>ns.rdf</code>) 링크를 넣습니다.</p>']
    return "\n".join(out)


def main():
    site = next(s for s in api("GET", "sites") if s["o:slug"] == SITE_SLUG)
    page_data = {"o:site": {"o:id": site["o:id"]}, "o:title": "온톨로지 정의서", "o:slug": PAGE_SLUG, "o:is_public": True,
                 "o:block": [{"o:layout": "html", "o:data": {"html": page_html()}}]}
    pages = {p["o:slug"]: p for p in api("GET", "site_pages", params={"site_id": site["o:id"]})}
    page = api("PUT", f"site_pages/{pages[PAGE_SLUG]['o:id']}", page_data) if PAGE_SLUG in pages else api("POST", "site_pages", page_data)
    print(f"ontology page {page['o:id']} → /s/{SITE_SLUG}/page/{PAGE_SLUG}")


main()
