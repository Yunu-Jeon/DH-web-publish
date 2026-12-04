# -*- coding: utf-8 -*-
"""원본 데이터에서 Omeka 사이트 전체를 다시 만든다(몇 번 실행해도 같은 결과).

원본은 두 곳뿐이다.
  글 데이터(장면·어휘·생활 대상·장소·문화권·출처, 값마다 근거)  ../../DH-Korean-Diaspora/site-data/archive.js
  사진(발췌 사진 정의, 사진 속 개체 주석)                        photos.json
나머지(TTL, Omeka 아이템, 매니페스트 주석, SPARQL 그래프, 사이트 페이지)는 모두 여기서 만든다.
Omeka 관리자 화면에서 고친 값은 다음 실행 때 원본 값으로 덮인다 → 고칠 것은 원본에서 고친다.

순서
  1 TTL 만들기와 계약·SHACL 검사(위반이 있으면 여기서 멈춤)
  2 Omeka 아이템(글 데이터) → 사진·원문 PDF 미디어 → 발췌 사진 → IIIF 템플릿 값
  3 매니페스트 주석(IiifInfo 모듈 데이터)
  4 SPARQL 그래프 세 개(grounding · evidence · photos)를 Sparql 모듈 저장소에 올림
  5 사이트 페이지(SPARQL 검색 · 자료에게 묻기 · 제보하기 · 홈과 메뉴)
  6 IIIF 매니페스트 캐시 지우기

사용: py build_all.py <키 JSON> [--from 단계번호]
  <키 JSON> = {"key_identity": "…", "key_credential": "…"} (Omeka API 키, 저장소에 넣지 않는다)
먼저: docker compose up -d (저장소 맨 위에서), py -m pip install rdflib pyshacl pymupdf
"""
import subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATIC = HERE.parents[1] / "DH-Korean-Diaspora"           # 정적 사이트 저장소(글 데이터 원본과 원문 PDF)
ARCHIVE = STATIC / "site-data" / "archive.js"
CONTAINER = "dh-web-publish-omekas-1"
NS = "https://yunu-jeon.github.io/DH-Korean-Diaspora/graph/"


def run(*args, cwd=HERE):
    print("  $", " ".join(str(a) for a in args), flush=True)
    subprocess.run([str(a) for a in args], cwd=cwd, check=True)


def py(script, *args):
    run(sys.executable, HERE / script, *args)


def main():
    if len(sys.argv) < 2 or not Path(sys.argv[1]).is_file():
        sys.exit(__doc__)
    key = Path(sys.argv[1]).resolve()
    start = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 1
    tmp = Path(tempfile.mkdtemp(prefix="build-all-"))
    ttl = HERE / "한뿌리다른땅.ttl"
    t0 = time.time()

    steps = [
        ("TTL 만들기와 검사", lambda: (
            py("export_ttl.py", ARCHIVE, ttl),
            py("check_contract.py", ttl, HERE / "기술규칙.ttl"))),
        ("Omeka 아이템과 미디어", lambda: (
            py("omeka/omeka_import.py", ARCHIVE, key),
            py("omeka/add_media.py", STATIC, key),
            py("omeka/add_excerpts.py", STATIC, key),
            py("omeka/iiif_fields.py", key))),
        ("매니페스트 주석", lambda: py("photos_data.py")),
        ("SPARQL 그래프", lambda: (
            py("sparql/export_evidence.py", key, tmp / "evidence.ttl"),
            py("sparql/export_photos.py", key, tmp / "photos.ttl"),
            run("docker", "cp", HERE / "sparql" / "load_ttl.php", f"{CONTAINER}:/tmp/load_ttl.php"),
            *[(run("docker", "cp", src, f"{CONTAINER}:/tmp/{name}.ttl"),
               run("docker", "exec", CONTAINER, "php", "/tmp/load_ttl.php", f"/tmp/{name}.ttl", NS + name))
              for name, src in [("grounding", ttl), ("evidence", tmp / "evidence.ttl"), ("photos", tmp / "photos.ttl")]])),
        ("사이트 페이지", lambda: (
            py("sparql/build_site.py", key),
            py("sparql/build_ask.py", key),
            py("omeka/build_contribute.py", key),  # 이용자 어휘 제보(Collecting 모듈)
            py("omeka/build_home.py", key))),      # 홈과 메뉴 순서는 마지막에
        ("매니페스트 캐시 지우기", lambda: run(
            "docker", "exec", CONTAINER, "find", "/var/www/html/volume/files/iiif", "-name", "*.manifest.json", "-delete")),
    ]
    for n, (name, step) in enumerate(steps, 1):
        if n < start:
            continue
        print(f"\n[{n}/{len(steps)}] {name}", flush=True)
        step()
    print(f"\n완료 ({time.time() - t0:.0f}초) → http://localhost:8000/s/hanppuri")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"\n실패: {e.cmd[1] if len(e.cmd) > 1 else e.cmd} (종료 코드 {e.returncode}). 고친 뒤 --from 으로 그 단계부터 다시.")
