# -*- coding: utf-8 -*-
"""사진 아이템과 사진 속 개체 주석(원본: ../photos.json, photos_data.py 로 읽음)을 SPARQL 로 찾을 수 있는 Turtle 로 내보낸다.
'자료에게 묻기'가 사진·사진 속 장면을 트리플로 검색하는 데 쓴다. 주석은 W3C Web Annotation(oa:) 모양으로 적는다.

  ph:photo-1061 a foaf:Image ; dcterms:title "…" ; rico:identifier "record:…" ;
      dcterms:spatial ric:group-zainichi ; dcterms:subject ric:concept-kimchi ;      # 그라운딩 그래프의 IRI 와 같다
      foaf:page <…/s/hanppuri/item/1061> ; foaf:thumbnail <…/files/medium/….jpg> ;
      dcterms:hasFormat <…/iiif/3/1061/manifest> ; dcterms:accessRights "공개" .
  ph:photo-1061-a2 a oa:Annotation ; oa:motivatedBy oa:commenting ;              # 사진 속 개체
      rdfs:label "「ケジャン」 이름표" ; oa:bodyValue "게장을 가타카나로…" ; dcterms:type "사진 속 개체" ;
      dcterms:isPartOf ph:photo-1061 ; oa:hasTarget <…/iiif/3/1061/canvas/p1#xywh=653,614,105,96> .
  원문 위 발췌 부분은 oa:motivatedBy oa:highlighting, dcterms:type "원문 위 발췌 부분", foaf:page <…?view=source>.

사용: py export_photos.py <키 JSON> <출력.ttl>
그 뒤: docker cp 출력.ttl 컨테이너:/tmp/photos.ttl
      docker exec 컨테이너 php /tmp/load_ttl.php /tmp/photos.ttl https://yunu-jeon.github.io/DH-Korean-Diaspora/graph/photos
"""
import sys, json, urllib.request, urllib.parse
from pathlib import Path
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, FOAF, DCTERMS

SITE = "http://localhost:8000"
BASE = f"{SITE}/api"
KEY = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
OUT = Path(sys.argv[2])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import photos_data  # noqa: E402  (원본 photos.json → 캔버스별 주석)
NOTES = photos_data.annotations()
PH = Namespace("https://yunu-jeon.github.io/DH-Korean-Diaspora/graph/photos/")
RIC = Namespace("http://archives.nanet.go.kr/id/")          # 그라운딩 그래프의 자원 IRI(ric:group-hawaii, ric:concept-kimchi …)
DIA = Namespace("https://yunu-jeon.github.io/DH-Korean-Diaspora/ns#")
RICO = Namespace("https://www.ica.org/standards/RiC/ontology#")
OA = Namespace("http://www.w3.org/ns/oa#")


def get(path, **params):
    url = f"{BASE}/{path}?{urllib.parse.urlencode({**params, **KEY})}"
    with urllib.request.urlopen(url) as r:
        return json.load(r)


def ric(identifier):  # "group:hawaii" → ric:group-hawaii, "lee2014" → ric:ref-lee2014
    return RIC[identifier.replace(":", "-")] if ":" in identifier else RIC["ref-" + identifier]


_ident = {}
def ident_of(item_id):  # 값이 가리키는 Omeka 아이템의 dcterms:identifier
    if item_id not in _ident:
        it = get(f"items/{item_id}")
        _ident[item_id] = (it.get("dcterms:identifier") or [{}])[0].get("@value")
    return _ident[item_id]


def main():
    pid = get("properties", term="dcterms:identifier")[0]["o:id"]
    g = Graph()
    for prefix, ns in [("ph", PH), ("ric", RIC), ("dia", DIA), ("rico", RICO), ("oa", OA), ("foaf", FOAF), ("dcterms", DCTERMS)]:
        g.bind(prefix, ns)
    for identifier, data in NOTES.items():
        found = get("items", **{"property[0][property]": pid, "property[0][type]": "eq", "property[0][text]": identifier})
        if not found:
            print("건너뜀", identifier, "— Omeka 에 없음"); continue
        it = found[0]
        item_id = it["o:id"]
        media = [m["o:id"] for m in it["o:media"]]
        page = f"{SITE}/s/hanppuri/item/{item_id}"
        photo = PH[f"photo-{item_id}"]
        g.add((photo, RDF.type, FOAF.Image))
        g.add((photo, RICO.identifier, Literal(identifier)))
        g.add((photo, DCTERMS.title, Literal(it["o:title"])))
        g.add((photo, FOAF.page, URIRef(page)))
        g.add((photo, DCTERMS.hasFormat, URIRef(f"{SITE}/iiif/3/{item_id}/manifest")))
        g.add((photo, DCTERMS.accessRights, Literal("공개" if it["o:is_public"] else "비공개(로그인한 사람만)")))
        if media:
            # 썸네일: 올린 사진은 Omeka 의 medium 썸네일(작은 원본도 키우지 않음), 소장처 IIIF 이미지는 그쪽 서비스에서 최대 400px
            m = get(f"media/{media[0]}")
            if m.get("o:ingester") == "iiif":
                thumb = m["o:source"].removesuffix("/info.json") + "/full/!400,400/0/default.jpg"
            else:
                thumb = (m.get("o:thumbnail_urls") or {}).get("medium") or f"{SITE}/iiif/3/{media[0]}/full/max/0/default.jpg"
            g.add((photo, FOAF.thumbnail, URIRef(thumb)))
        for term, pred in [("dcterms:description", DCTERMS.description), ("dcterms:date", DCTERMS.date), ("dcterms:type", DCTERMS.type)]:
            for v in it.get(term, []):
                g.add((photo, pred, Literal(v["@value"])))
        for term, pred in [("dcterms:spatial", DCTERMS.spatial), ("dcterms:subject", DCTERMS.subject), ("dcterms:source", DCTERMS.source)]:
            for v in it.get(term, []):
                if v.get("value_resource_id") and (target := ident_of(v["value_resource_id"])):
                    g.add((photo, pred, ric(target)))
        for v in it.get("dcterms:title", []):  # 원문에서 발췌한 사진: 제목 값 주석의 근거 쪽수
            for loc in (v.get("@annotation") or {}).get("prov:atLocation", []):
                g.add((photo, DIA.citation, Literal(loc["@value"])))

        source_canvas = (data.get("source") or {}).get("canvas")
        for canvas, notes in data.get("canvases", {}).items():
            on_source = source_canvas is not None and int(canvas) == source_canvas
            canvas_id = f"{SITE}/iiif/3/{item_id}/canvas/p{int(canvas) + 1}"
            for n, note in enumerate(notes, 1):
                a = PH[f"photo-{item_id}-c{int(canvas) + 1}-a{n}"]
                g.add((a, RDF.type, OA.Annotation))
                g.add((a, OA.motivatedBy, OA.highlighting if on_source else OA.commenting))
                g.add((a, DCTERMS.type, Literal("원문 위 발췌 부분" if on_source else "사진 속 개체")))
                g.add((a, RDFS.label, Literal(note["label"])))
                if note.get("text"):
                    g.add((a, OA.bodyValue, Literal(note["text"])))
                g.add((a, DCTERMS.isPartOf, photo))
                g.add((a, OA.hasTarget, URIRef(f"{canvas_id}#xywh={note['xywh']}")))
                g.add((a, FOAF.page, URIRef(page + ("?view=source" if on_source else ""))))
                for s in note.get("subjects", []):
                    g.add((a, DCTERMS.subject, ric(s)))
    OUT.write_text(g.serialize(format="turtle"), encoding="utf-8")
    print(f"{OUT}: 사진 {len(set(g.subjects(RDF.type, FOAF.Image)))} · 주석 {len(set(g.subjects(RDF.type, OA.Annotation)))} · 트리플 {len(g)}")


main()
