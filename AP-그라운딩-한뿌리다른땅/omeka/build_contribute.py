# -*- coding: utf-8 -*-
"""이용자 어휘 제보: 아이템 세트 · Collecting 양식 · '제보하기' 페이지를 만든다(있으면 고친다).

흐름: 누구나 양식으로 제보 → Omeka 아이템(비공개, 아이템 세트 '어휘 제보')
      → 관리자가 검수(관리자 화면 Collecting 또는 아이템 편집에서 '공개'로) → 사이트에 '이용자 제보' 표시를 달고 공개.
제보는 문헌 근거가 있는 그라운딩 데이터(archive.js)와 섞지 않는다: 아이템 세트로 구분하고, 테마가 표시를 단다.
build_all.py 는 archive.js 의 아이템만 고치므로 제보 아이템은 건드리지 않는다.
이름은 선택이고 공개 여부는 제보자가 고른다. 연락처는 받지 않는다.
사용: py build_contribute.py <키 JSON>   (Collecting 모듈 1.13 이 설치돼 있어야 함)
"""
import sys, json, urllib.request, urllib.parse
from pathlib import Path

KEY = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
BASE = "http://localhost:8000/api"
SITE_SLUG, PAGE_SLUG = "hanppuri", "contribute"
SET_TITLE = "어휘 제보"
FORM_LABEL = "어휘·호칭 제보"


def api(method, path, data=None, params=None):
    url = f"{BASE}/{path}?{urllib.parse.urlencode({**(params or {}), **KEY}, doseq=True)}"
    req = urllib.request.Request(url, method=method, headers={"Content-Type": "application/json"},
                                 data=json.dumps(data).encode("utf-8") if data is not None else None)
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} → {e.code}: {e.read().decode('utf-8')[:600]}")


def pid(term):
    return api("GET", "properties", params={"term": term})[0]["o:id"]


def tid(label):
    return next(t["o:id"] for t in api("GET", "resource_templates", params={"per_page": 100}) if t["o:label"] == label)


def lit(term, value):
    return [{"type": "literal", "property_id": pid(term), "@value": value}]


GUIDE = """<p><strong>이 대상을 우리는 이렇게 불렀다</strong> — 집안이나 동네에서 쓰던 말, 호칭을 알려 주세요.
같은 김치도 땅마다 ‘짐치’, ‘기무치’, ‘Kim Chee’로 불렸듯, 문헌에 남지 않은 이름을 모읍니다.</p>
<ul>
<li>보내 주신 내용은 바로 보이지 않습니다. 검수를 거쳐 <strong>‘이용자 제보’</strong> 표시를 달고 공개하며,
문헌 근거가 있는 자료와는 구분해서 보여 줍니다.</li>
<li>이름(별칭)은 적지 않아도 됩니다. 적으면 공개할지 직접 고를 수 있습니다. 연락처는 받지 않습니다.</li>
<li>다른 사람의 실명이나 연락처 같은 개인정보는 적지 말아 주세요.</li>
</ul>"""

SUCCESS = """<p>제보해 주셔서 고맙습니다. 검수를 거쳐 ‘이용자 제보’로 공개됩니다.</p>"""


def prompts():
    group_q = f"resource_template_id[]={tid('문화권')}"
    concept_q = f"resource_template_id[]={tid('생활 대상')}"
    def prop(term, text, input_type, required=False, query=None):
        p = {"o-module-collecting:type": "property", "o:property": {"o:id": pid(term)},
             "o-module-collecting:text": text, "o-module-collecting:input_type": input_type,
             "o-module-collecting:required": required}
        if query:
            p["o-module-collecting:resource_query"] = query
        return p
    return [
        {"o-module-collecting:type": "html", "o-module-collecting:text": GUIDE},
        prop("dcterms:title", "말·호칭 (예: 짐치)", "text", True),
        prop("dia:gloss", "뜻 — 무엇을 가리키는 말인가요?", "textarea", True),
        prop("dcterms:spatial", "어느 문화권에서 쓰던 말인가요?", "item", True, group_q),
        prop("dia:denotes", "가리키는 생활 대상(목록에 있으면)", "item", False, concept_q),
        prop("dcterms:coverage", "쓰던 곳 (예: 우즈베키스탄 타슈켄트, 오사카 이쿠노)", "text"),
        prop("dcterms:temporal", "쓰던 때 (예: 1970년대, 할머니 세대)", "text"),
        prop("dcterms:description", "어떻게 알게 되었나요? 예문이나 기억을 적어 주세요", "textarea"),
        # 이름 공개 여부는 양식의 anon_type 'user' 가 '익명으로' 선택 칸을 따로 보여 준다
        {"o-module-collecting:type": "user_name", "o-module-collecting:text": "이름 또는 별칭 (선택)",
         "o-module-collecting:required": False},
    ]


def main():
    site = next(s for s in api("GET", "sites") if s["o:slug"] == SITE_SLUG)

    sets = [s for s in api("GET", "item_sets", params={"per_page": 100}) if s.get("o:title") == SET_TITLE]
    set_data = {"o:is_public": True, "dcterms:title": lit("dcterms:title", SET_TITLE),
                "dcterms:description": lit("dcterms:description",
                                           "이용자가 보낸 어휘·호칭 제보. 문헌 근거가 아니라 제보자의 기억·경험이며, 검수를 거쳐 공개한다.")}
    item_set = api("PUT", f"item_sets/{sets[0]['o:id']}", set_data) if sets else api("POST", "item_sets", set_data)

    form_data = {"o:site": {"o:id": site["o:id"]}, "o:item_set": {"o:id": item_set["o:id"]},
                 "o-module-collecting:label": FORM_LABEL, "o-module-collecting:anon_type": "user",
                 "o-module-collecting:success_text": SUCCESS, "o-module-collecting:email_text": "",
                 # False = 제보를 이 사이트에 배정(True 면 사이트의 '새 아이템 자동 배정' 설정을 따르는데, 이 사이트는 꺼져 있다)
                 "o-module-collecting:default_site_assign": False, "o-module-collecting:prompt": prompts()}
    forms = [f for f in api("GET", "collecting_forms", params={"site_id": site["o:id"]})
             if f.get("o-module-collecting:label") == FORM_LABEL]
    form = api("PUT", f"collecting_forms/{forms[0]['o:id']}", form_data) if forms else api("POST", "collecting_forms", form_data)

    intro = ('<p class="eyebrow">참여</p><h1>우리 집에서는 이렇게 불렀어요</h1>'
             '<p class="lead">고려인·재일조선인·하와이 한인의 생활 속 말을 함께 모읍니다. '
             '문헌에 남지 않은 이름이 이 아카이브의 ‘한 뿌리, 다른 이름’을 더 넓혀 줍니다.</p>')
    shown = ('<div class="section-title"><h2>공개된 제보</h2>'
             '<p>검수를 거친 이용자 제보입니다. 문헌 근거가 아니라 제보자의 기억과 경험입니다.</p></div>')
    page_data = {
        "o:site": {"o:id": site["o:id"]}, "o:title": "제보하기", "o:slug": PAGE_SLUG, "o:is_public": True,
        "o:block": [
            {"o:layout": "html", "o:data": {"html": intro}},
            {"o:layout": "collecting", "o:data": {"forms": [str(form["o:id"])]}},
            {"o:layout": "html", "o:data": {"html": shown}},
            {"o:layout": "browsePreview", "o:data": {"resource_type": "items", "query": f"item_set_id={item_set['o:id']}&sort_by=created&sort_order=desc",
                                                     "limit": 12, "heading": "", "link-text": "제보 모두 보기"}},
        ],
    }
    pages = {p["o:slug"]: p for p in api("GET", "site_pages", params={"site_id": site["o:id"]})}
    page = api("PUT", f"site_pages/{pages[PAGE_SLUG]['o:id']}", page_data) if PAGE_SLUG in pages else api("POST", "site_pages", page_data)
    print(f"아이템 세트 {item_set['o:id']} · 양식 {form['o:id']} · 페이지 {page['o:id']} → /s/{SITE_SLUG}/page/{PAGE_SLUG}")


main()
