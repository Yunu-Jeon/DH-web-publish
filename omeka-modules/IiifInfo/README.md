# IIIF Info — Omeka S 모듈

관리자 화면에 IIIF 정보를 더하는 작은 모듈. 주소는 IIIF Server 모듈이 만드는 것을 그대로 보여 준다
(IIIF Server 설정 `iiifserver_url_version_add` 를 켠 `/iiif/3/{id}/manifest` 형식).

- 아이템 보기: 'IIIF' 탭(매니페스트 ID 3.0·2.1, 아이템 ID·식별자, 캔버스별 미디어 ID·이미지 서비스·info.json) + 오른쪽 정보 칸의 매니페스트 링크
- 미디어 보기: 오른쪽 정보 칸에 이미지 서비스와 이 미디어가 든 매니페스트

- 매니페스트 주석: `data/annotations.json` 의 주석을 IIIF Server 의 `iiifserver.manifest` 이벤트에서 캔버스마다
  AnnotationPage(motivation `commenting`, 대상 `캔버스#xywh=x,y,w,h`)로 넣는다. 키는 아이템의 `dcterms:identifier`,
  `canvases` 의 키는 아이템 미디어 순서(0부터)다. `source: {canvas, label}` 이 있으면 그 캔버스가 사진을 발췌한 원문 쪽이고,
  테마가 '원문에서 보기' 단추를 만든다(뷰 도우미 `iiifAnnotations($item)`).
  이 파일은 원본(`AP-그라운딩-한뿌리다른땅/photos.json`)에서 `photos_data.py`(또는 `build_all.py`)가 만든다. 손으로 고치지 않고
  원본을 고친 뒤 다시 만들며, 매니페스트 캐시(`files/iiif/3/{id}.allowed.manifest.json`)는 `build_all.py` 가 지운다.

공개 사이트 쪽 같은 정보는 테마 `omeka-themes/hanppuri` 의 `view/omeka/site/item/show.phtml` 이 보여 준다.

## 설치

```bash
docker cp omeka-modules/IiifInfo dh-web-publish-omekas-1:/var/www/html/volume/modules/
```

관리자 → Modules 에서 'IIIF Info' 를 설치한다.
