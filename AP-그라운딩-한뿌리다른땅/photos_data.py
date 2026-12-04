# -*- coding: utf-8 -*-
"""사진 원본 데이터(photos.json)를 읽어 다른 스크립트가 쓰는 모양으로 바꾼다.

- annotations(): IiifInfo 모듈이 매니페스트에 넣는 주석 묶음
    {식별자: {"source": {"canvas": 1, "label": "…"}, "canvases": {"0": [개체 …], "1": [발췌 부분]}}}
  발췌 사진의 캔버스 1(원문 쪽 전체)에 놓을 핫스팟은 excerpt.rect(PDF 좌표)에서 계산한다.
- excerpts(): add_excerpts.py 가 만들 발췌 사진 목록

사용: py photos_data.py   → ../omeka-modules/IiifInfo/data/annotations.json 을 다시 만든다(손으로 고치지 않는 파일)
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHOTOS = HERE / "photos.json"
ARCHIVE = HERE.parents[1] / "DH-Korean-Diaspora" / "site-data" / "archive.js"   # 글 데이터(출처 저자·연도)
MODULE_DATA = HERE.parent / "omeka-modules" / "IiifInfo" / "data" / "annotations.json"
PAGE_DPI = 144          # 원문 쪽 이미지 해상도(add_excerpts.py). PDF 좌표 1pt = 144/72 = 2px
CROP_DPI = 216          # 오려 낸 사진 해상도


def photos():
    return json.loads(PHOTOS.read_text(encoding="utf-8"))["photos"]


def source_label(ref_id):
    """출처 ID → '이덕희(2014)'(archive.js 의 references)."""
    s = ARCHIVE.read_text(encoding="utf-8")
    refs = json.loads(s[s.index("{"):s.rindex("}") + 1])["references"]
    r = next((x for x in refs if x["id"] == ref_id), None)
    if not r:
        return ref_id
    who = (r.get("dcterms:creator") or [{}])[0].get("value", ref_id)
    year = (r.get("dcterms:date") or {}).get("value", "")
    return f"{who}({year})" if year else who


def excerpts():
    out = []
    for p in photos():
        if "excerpt" in p:
            e = dict(p["excerpt"], id=p["id"], who=source_label(p["excerpt"]["source"]))
            out.append(e)
    return out


def hotspot(e):
    x0, y0, x1, y1 = e["rect"]
    k = PAGE_DPI / 72
    xywh = ",".join(str(round(v * k)) for v in (x0, y0, x1 - x0, y1 - y0))
    return {"label": f"발췌 부분: 사진 {e['caption_no']}",
            "text": f"{e['caption']} — {e['who']} {e['printed_page']}쪽.", "xywh": xywh}


def annotations():
    ex = {e["id"]: e for e in excerpts()}
    out = {}
    for p in photos():
        entry = {}
        if p["id"] in ex:
            e = ex[p["id"]]
            entry["source"] = {"canvas": 1, "label": f"{e['who']} {e['printed_page']}쪽 · 사진 {e['caption_no']}"}
        entry["canvases"] = {"0": p.get("objects", [])}
        if p["id"] in ex:
            entry["canvases"]["1"] = [hotspot(ex[p["id"]])]
        out[p["id"]] = entry
    return out


def write_module_data():
    MODULE_DATA.write_text(json.dumps(annotations(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return MODULE_DATA


if __name__ == "__main__":
    path = write_module_data()
    a = annotations()
    print(f"{path}: 사진 {len(a)} · 주석 {sum(len(n) for v in a.values() for n in v['canvases'].values())}")
