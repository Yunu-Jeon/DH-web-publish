# -*- coding: utf-8 -*-
"""출처 PDF 에 실린 사진을 '자료' 아이템으로 만든다(다시 실행해도 이미 있는 것은 건너뜀).
미디어 1 = PDF 에서 오려 낸 사진, 미디어 2 = 그 사진이 실린 원문 쪽 전체.
두 캔버스의 주석(사진 속 개체, 원문 위 발췌 부분 핫스팟)은 IiifInfo 모듈의 data/annotations.json 에 있다.
논문에 실린 사진이라 이용 조건이 확인되지 않아 아이템·미디어 모두 비공개(로그인한 사람만)로 둔다.
사용: py add_excerpts.py <DH-Korean-Diaspora 폴더> <키 JSON>
"""
import sys, tempfile
from pathlib import Path
import pymupdf
from add_media import api, pid, cid, tid, find_item, lit, res, ITEM_SET, SITE  # 같은 인자(<폴더> <키>)를 읽음

REPO = Path(sys.argv[1])
CROP_DPI, PAGE_DPI = 216, 144  # 사진은 3배, 원문 쪽은 2배(핫스팟 좌표 = PDF 좌표 × 2)

# (식별자, 제목, 종류, 날짜, 출처 ID, PDF 쪽, 인쇄 쪽, 사진 영역(PDF 좌표 x0,y0,x1,y1), 설명)
EXCERPTS = [
    ("material:diamond-k-kimchi-ad", "다이아몬드 케이 김치 『국민보』 광고", "신문 지면", "1930년대", "lee2014", 7, 79,
     (79, 100, 403, 273), "하와이 한인 신문 『국민보』에 실린 김치 회사 광고. 'KIM CHEE' 상표와 다이아몬드 K 로고를 달았다. "
     "이덕희(2014)의 '사진 1'."),
    ("record:lee2014-photo2-the-friend-1914", "『The Friend』 기사 사진: 세 민족 학생의 야외극", "잡지 지면", "1914-12",
     "lee2014", 9, 81, (80, 100, 403, 315), "하와이 조합교회 월간지 『The Friend』 1914년 12월호. 가와이아하오 여학교 50주년 "
     "야외극에서 일본·중국·한국 학생들이 자기 나라 옷을 입고 춤추는 장면. 이덕희(2014)의 '사진 2'."),
    ("record:lee2014-photo3-korean-girls-seminary-1917", "한인여학원 학생의 광화문 모형 장식 수레", "사진", "1917-02",
     "lee2014", 10, 82, (80, 100, 403, 308), "미드퍼시픽학교 축제 행렬에 한인여학원(Korean Girls' Seminary) 학생들이 광화문 "
     "모형으로 꾸민 수레와 함께 섰다. 이덕희(2014)의 '사진 3'."),
    ("record:lee2014-photo4-hyung-jay-club-1934", "형제클럽 공연 순서지", "공연 순서지", "1934", "lee2014", 13, 85,
     (79, 100, 393, 489), "형제클럽(Hyung Jay Club)이 올린 연극 「My Sister」와 춤 공연의 손글씨 순서지. "
     "이덕희(2014)의 '사진 4'."),
]
SOURCE_LABEL = {"lee2014": "이덕희(2014)"}
GROUP = "group:hawaii"


def main(key_path):
    template, klass = tid("자료"), cid("dctype:StillImage")
    group = find_item(GROUP)["o:id"]
    tmp = Path(tempfile.mkdtemp())
    for ident, title, kind, date, src, page, printed, rect, desc in EXCERPTS:
        if find_item(ident):
            print("건너뜀", ident, "— 이미 있음"); continue
        source = find_item(src)
        cite = f"{src}:{printed}"
        ann = {"dia:basis": [lit("dia:basis", "보고")], "prov:atLocation": [lit("prov:atLocation", cite)],
               "prov:wasDerivedFrom": [res("prov:wasDerivedFrom", source["o:id"])]}
        doc = pymupdf.open(REPO / "uploads" / f"{src}.pdf")
        crop = tmp / f"{src}-p{printed}-photo.jpg"
        whole = tmp / f"{src}-p{printed}-page.jpg"
        doc[page - 1].get_pixmap(dpi=CROP_DPI, clip=pymupdf.Rect(*rect)).save(crop)
        doc[page - 1].get_pixmap(dpi=PAGE_DPI).save(whole)
        payload = {
            "o:resource_template": {"o:id": template}, "o:resource_class": {"o:id": klass},
            "o:item_set": [{"o:id": ITEM_SET}], "o:site": [{"o:id": SITE}], "o:is_public": False,
            "dcterms:identifier": [lit("dcterms:identifier", ident)],
            "dcterms:title": [lit("dcterms:title", title, ann=ann)],
            "dcterms:type": [lit("dcterms:type", kind, ann=ann)],
            "dcterms:date": [lit("dcterms:date", date, ann=ann)],
            "dcterms:description": [lit("dcterms:description", desc)],
            "dcterms:spatial": [res("dcterms:spatial", group, ann)],
            "dcterms:source": [res("dcterms:source", source["o:id"], ann)],
            "dcterms:rights": [lit("dcterms:rights", "이용 조건 확인 필요 — 원 신문·논문에 실린 사진(비공개)")],
            "dcterms:rightsHolder": [lit("dcterms:rightsHolder", f"{SOURCE_LABEL[src]} {printed}쪽에서 발췌")],
            "o:media": [
                {"o:ingester": "upload", "file_index": 0, "o:is_public": False,
                 "dcterms:title": [lit("dcterms:title", f"사진 — {title}")]},
                {"o:ingester": "upload", "file_index": 1, "o:is_public": False,
                 "dcterms:title": [lit("dcterms:title", f"원문 — {SOURCE_LABEL[src]} {printed}쪽")]},
            ],
        }
        it = api("POST", "items", payload, files=[crop, whole])
        print("자료", it["o:id"], ident, "· 미디어", [m["o:id"] for m in it["o:media"]], "(비공개)")


if __name__ == "__main__":
    main(sys.argv[2])
