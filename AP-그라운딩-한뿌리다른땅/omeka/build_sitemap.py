# -*- coding: utf-8 -*-
"""검색엔진용 sitemap.xml 과 robots.txt 를 만든다(FAIR F4: 검색 가능한 자원에 등록·색인).
공개 API 만 읽으므로 키가 필요 없다. 만든 파일은 저장소의 omeka-public/ 에 두고,
docker-compose.yml 이 Omeka 웹 루트(/sitemap.xml, /robots.txt)에 연결한다.
사용: py build_sitemap.py [공개 주소]   (기본 http://localhost:8000 — 사이트를 공개하면 그 주소로 다시 만든다)
"""
import sys, json, urllib.request, urllib.parse
from pathlib import Path
from xml.sax.saxutils import escape

API = "http://localhost:8000/api"          # 읽는 곳(이 컴퓨터의 Omeka)
BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")   # sitemap 에 적을 주소
SITE_SLUG = "hanppuri"
SKIP_PAGES = {"welcome"}                    # Omeka 설치 때 생긴 기본 페이지
OUT = Path(__file__).resolve().parents[2] / "omeka-public"


def get_all(path, **params):
    out, page = [], 1
    while True:
        q = urllib.parse.urlencode({**params, "per_page": 100, "page": page}, doseq=True)
        with urllib.request.urlopen(f"{API}/{path}?{q}") as r:
            batch = json.loads(r.read())
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def day(resource):
    v = (resource.get("o:modified") or resource.get("o:created") or {}).get("@value", "")
    return v[:10]


def main():
    site = next(s for s in get_all("sites") if s["o:slug"] == SITE_SLUG)
    root = f"{BASE}/s/{SITE_SLUG}"
    urls = [(root, "", "1.0"), (f"{root}/item", "", "0.8")]
    for p in get_all("site_pages", site_id=site["o:id"]):
        if p.get("o:is_public", True) and p["o:slug"] not in SKIP_PAGES and p["o:slug"] != "home":
            urls.append((f"{root}/page/{p['o:slug']}", day(p), "0.6"))
    items = get_all("items", site_id=site["o:id"])   # 키 없이 읽으면 공개 아이템만 온다
    urls += [(f"{root}/item/{i['o:id']}", day(i), "0.5") for i in items]

    OUT.mkdir(exist_ok=True)
    rows = "\n".join(f"  <url><loc>{escape(u)}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}<priority>{pr}</priority></url>"
                     for u, d, pr in urls)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     f"{rows}\n</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /admin\nDisallow: /login\n\n"
                                    f"Sitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    print(f"sitemap.xml: {len(urls)}개 주소(페이지 {len(urls) - len(items) - 2}, 아이템 {len(items)}) · robots.txt → {OUT}")


main()
