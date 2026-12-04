# -*- coding: utf-8 -*-
"""Omeka 사이트에 'Mirador 실습' 페이지를 만든다(있으면 고친다).
오사카 코리아타운 사진 2장(아이템 1058·1061)을 한 Mirador 에 띄우고, 따라 해 볼 과제를 붙인다.
사용: py build_mirador_page.py <키 JSON>
"""
import sys, json, urllib.request, urllib.parse
from pathlib import Path

KEY = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
BASE = "http://localhost:8000/api"
SITE_SLUG, PAGE_SLUG = "hanppuri", "mirador"
PHOTOS = [1058, 1061]  # 주말의 오사카 코리아타운 상점가, 오사카 코리아타운의 김치 전문점


def api(method, path, data=None, params=None):
    url = f"{BASE}/{path}?{urllib.parse.urlencode({**(params or {}), **KEY}, doseq=True)}"
    req = urllib.request.Request(url, method=method, headers={"Content-Type": "application/json"},
                                 data=json.dumps(data).encode() if data is not None else None)
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} → {e.code}: {e.read().decode('utf-8')[:600]}")


INTRO = """<p class="eyebrow">Mirador 실습</p>
<h1>두 장의 사진으로 IIIF 뷰어 익히기</h1>
<p class="lead">2022년 9월 같은 날, 같은 사람이 오사카 이쿠노구 코리아타운에서 찍은 사진 두 장입니다(Naokijp, CC BY-SA 4.0).
아래 Mirador 에서 과제를 따라 하며 확대·비교·주소 읽기를 익혀 보세요.</p>"""

TASKS = """<div class="section-title"><h2>실습 과제</h2><p>약 15분</p></div>
<ol class="task-list">
<li><strong>나란히 놓기</strong> — 오른쪽 위 창 메뉴에서 두 사진을 각각 창으로 열고, 작업 공간 설정에서 <em>모자이크</em> 배치로 두 창을 나란히 놓습니다.</li>
<li><strong>찾기 ① 현수막</strong> — 상점가 사진을 확대해 <code>大阪コリアタウン</code> 이라고 쓴 현수막을 찾아보세요. 장식에 들어간 무늬는 무엇인가요?</li>
<li><strong>찾기 ② 이름표</strong> — 김치 전문점 사진에서 가타카나 이름표 <code>ケジャン</code>(게장), <code>ナムル</code>(나물)을 찾아보세요. 한국어 이름이 일본 문자로 적힌 모습은 아카이브의 ‘부르는 것’(말) 주제와 어떻게 이어지나요?</li>
<li><strong>주소 읽기</strong> — 창 메뉴의 <em>공유</em>(또는 정보 패널)에서 매니페스트 주소를 복사해 새 탭에 열어 보세요. <code>rights</code>, <code>requiredStatement</code>, 캔버스 <code>label</code> 이 어디서 왔는지 자료 상세 화면의 ‘IIIF 정보’와 맞춰 봅니다.</li>
<li><strong>영역 잘라 오기</strong> — 이미지 자르기 도구로 이름표 부분만 고른 뒤 나온 IIIF 이미지 주소를 열어 보세요. 주소의 <code>{영역}/{크기}/{회전}/{화질}.jpg</code> 칸을 바꿔 90도 돌리거나(<code>/90/</code>) 흑백(<code>gray.jpg</code>)으로 만들어 봅니다.</li>
<li><strong>자료 더하기</strong> — 작업 공간의 <em>＋ 자료 추가</em>에 다른 매니페스트 주소(예: 출처 아이템 <code>http://localhost:8000/iiif/3/2/manifest</code>, 로그인 필요)를 넣어 창을 하나 더 열어 봅니다.</li>
</ol>
<p class="hint">사진 출처: Wikimedia Commons — File:Osaka_Ikuno_Korea_Town_001.jpg · 002.jpg (Naokijp, CC BY-SA 4.0, 크기를 줄임)</p>"""


def main():
    site = next(s for s in api("GET", "sites") if s["o:slug"] == SITE_SLUG)
    data = {
        "o:site": {"o:id": site["o:id"]}, "o:title": "Mirador 실습", "o:slug": PAGE_SLUG, "o:is_public": True,
        "o:block": [
            {"o:layout": "html", "o:data": {"html": INTRO}},
            {"o:layout": "mirador", "o:data": {}, "o:attachment": [{"o:item": {"o:id": i}} for i in PHOTOS]},
            {"o:layout": "html", "o:data": {"html": TASKS}},
        ],
    }
    pages = [p for p in api("GET", "site_pages", params={"site_id": site["o:id"]}) if p["o:slug"] == PAGE_SLUG]
    page = api("PUT", f"site_pages/{pages[0]['o:id']}", data) if pages else api("POST", "site_pages", data)
    print(f"page {page['o:id']} /s/{SITE_SLUG}/page/{PAGE_SLUG}")


main()
