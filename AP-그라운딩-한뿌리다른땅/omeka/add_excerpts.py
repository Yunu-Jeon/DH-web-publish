# -*- coding: utf-8 -*-
"""출처 PDF 에 실린 사진을 '자료' 아이템으로 만든다(다시 실행해도 이미 있는 것은 건너뜀).
무엇을 오려 낼지는 photos.json 의 excerpt 항목(출처 ID, PDF 쪽, 인쇄 쪽, 사진 영역, 제목·날짜·설명)에 있다.
미디어 1 = PDF 에서 오려 낸 사진, 미디어 2 = 그 사진이 실린 원문 쪽 전체.
두 캔버스의 주석(사진 속 개체, 원문 위 발췌 부분 핫스팟)은 photos_data.py 가 IiifInfo 모듈 데이터로 만든다.
논문에 실린 사진이라 이용 조건이 확인되지 않아 아이템·미디어 모두 비공개(로그인한 사람만)로 둔다.
사용: py add_excerpts.py <DH-Korean-Diaspora 폴더> <키 JSON>
"""
import sys, tempfile
from pathlib import Path
import pymupdf
from add_media import api, pid, cid, tid, find_item, lit, res, ITEM_SET, SITE  # 같은 인자(<폴더> <키>)를 읽음

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import photos_data  # noqa: E402  (photos.json 읽기)

REPO = Path(sys.argv[1])


def main():
    template, klass = tid("자료"), cid("dctype:StillImage")
    tmp = Path(tempfile.mkdtemp())
    for e in photos_data.excerpts():
        ident, src, printed = e["id"], e["source"], e["printed_page"]
        if find_item(ident):
            print("건너뜀", ident, "— 이미 있음"); continue
        source = find_item(src)
        group = find_item(e["group"])["o:id"]
        ann = {"dia:basis": [lit("dia:basis", "보고")], "prov:atLocation": [lit("prov:atLocation", f"{src}:{printed}")],
               "prov:wasDerivedFrom": [res("prov:wasDerivedFrom", source["o:id"])]}
        doc = pymupdf.open(REPO / "uploads" / f"{src}.pdf")
        crop = tmp / f"{src}-p{printed}-photo.jpg"
        whole = tmp / f"{src}-p{printed}-page.jpg"
        doc[e["pdf_page"] - 1].get_pixmap(dpi=photos_data.CROP_DPI, clip=pymupdf.Rect(*e["rect"])).save(crop)
        doc[e["pdf_page"] - 1].get_pixmap(dpi=photos_data.PAGE_DPI).save(whole)
        payload = {
            "o:resource_template": {"o:id": template}, "o:resource_class": {"o:id": klass},
            "o:item_set": [{"o:id": ITEM_SET}], "o:site": [{"o:id": SITE}], "o:is_public": False,
            "dcterms:identifier": [lit("dcterms:identifier", ident)],
            "dcterms:title": [lit("dcterms:title", e["title"], ann=ann)],
            "dcterms:type": [lit("dcterms:type", e["type"], ann=ann)],
            "dcterms:date": [lit("dcterms:date", e["date"], ann=ann)],
            "dcterms:description": [lit("dcterms:description", e["description"])],
            "dcterms:spatial": [res("dcterms:spatial", group, ann)],
            "dcterms:source": [res("dcterms:source", source["o:id"], ann)],
            "dcterms:rights": [lit("dcterms:rights", "이용 조건 확인 필요 — 원 신문·논문에 실린 사진(비공개)")],
            "dcterms:rightsHolder": [lit("dcterms:rightsHolder", f"{e['who']} {printed}쪽에서 발췌")],
            "o:media": [
                {"o:ingester": "upload", "file_index": 0, "o:is_public": False,
                 "dcterms:title": [lit("dcterms:title", f"사진 — {e['title']}")]},
                {"o:ingester": "upload", "file_index": 1, "o:is_public": False,
                 "dcterms:title": [lit("dcterms:title", f"원문 — {e['who']} {printed}쪽")]},
            ],
        }
        it = api("POST", "items", payload, files=[crop, whole])
        print("자료", it["o:id"], ident, "· 미디어", [m["o:id"] for m in it["o:media"]], "(비공개)")


if __name__ == "__main__":
    main()
