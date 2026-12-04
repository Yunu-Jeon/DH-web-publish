// 헤더 도구: 메뉴·검색 펼치기, 다크 모드 단추, 언어 선택.
// - 메뉴(좁은 화면)·검색: 단추를 누르면 알약 메뉴 아래로 펼친다. Esc 나 바깥을 누르면 닫힌다.
// - 다크 모드: <html data-theme="dark|light"> 를 바꾸고 기억한다(처음에는 시스템 설정을 따름).
// - 언어: Google 번역 위젯으로 페이지 전체를 기계 번역한다. 한국어가 아닌 언어를 고를 때만 Google 스크립트를 불러온다.
(function () {
  'use strict';
  const root = document.documentElement;

  // ===== 메뉴·검색 펼치기 =====
  const header = document.querySelector('.site-header');
  const panels = [['.menu-toggle', 'is-menu', '메뉴'], ['.search-toggle', 'is-search', '검색']];
  const shut = () => panels.forEach(([sel, cls, label]) => {
    const b = header && header.querySelector(sel);
    header.classList.remove(cls);
    if (b) { b.setAttribute('aria-expanded', 'false'); if (sel === '.menu-toggle') b.setAttribute('aria-label', label + ' 열기'); }
  });
  if (header) {
    panels.forEach(([sel, cls, label]) => {
      const b = header.querySelector(sel);
      if (!b) return;
      b.addEventListener('click', () => {
        const opening = !header.classList.contains(cls);
        shut();
        if (!opening) return;
        header.classList.add(cls);
        b.setAttribute('aria-expanded', 'true');
        if (sel === '.menu-toggle') b.setAttribute('aria-label', label + ' 닫기');
        if (cls === 'is-search') document.getElementById('site-q').focus();
      });
    });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') shut(); });
    document.addEventListener('click', (e) => { if (!header.contains(e.target)) shut(); });
    if (new URLSearchParams(location.search).get('fulltext_search')) header.classList.add('is-search');  // 검색 결과 화면에서는 검색창을 펼쳐 둔다
  }

  // ===== 다크 모드 =====
  const toggle = document.querySelector('.theme-toggle');
  const isDark = () => (root.getAttribute('data-theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')) === 'dark';
  const paint = () => {
    if (!toggle) return;
    const dark = isDark();
    toggle.dataset.mode = dark ? 'dark' : 'light';
    toggle.setAttribute('aria-label', dark ? '밝은 화면으로' : '다크 모드 켜기');
    toggle.title = dark ? '밝은 화면' : '다크 모드';
  };
  if (toggle) {
    toggle.addEventListener('click', () => {
      const next = isDark() ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('hanppuri-theme', next); } catch (e) { /* 저장 못 해도 이번 화면에는 적용 */ }
      paint();
    });
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', paint);
    paint();
  }

  // ===== 언어(Google 번역) =====
  const select = document.getElementById('site-lang');
  if (!select) return;
  const current = (document.cookie.match(/(?:^|;\s*)googtrans=\/ko\/([a-z-]+)/i) || [])[1] || 'ko';
  select.value = [...select.options].some((o) => o.value === current) ? current : 'ko';
  const setCookie = (value) => {
    const expire = value ? '' : '; expires=Thu, 01 Jan 1970 00:00:00 GMT';
    document.cookie = 'googtrans=' + (value || '') + '; path=/' + expire;
    if (location.hostname.includes('.')) document.cookie = 'googtrans=' + (value || '') + '; path=/; domain=' + location.hostname + expire;
  };
  select.addEventListener('change', () => {
    setCookie(select.value === 'ko' ? null : '/ko/' + select.value);
    location.reload();
  });
  if (current !== 'ko') {
    const holder = document.createElement('div');
    holder.id = 'google_translate_element';
    holder.hidden = true;
    document.body.append(holder);
    window.hanppuriTranslateInit = () => {
      new window.google.translate.TranslateElement({ pageLanguage: 'ko', includedLanguages: 'en,ja,ru', autoDisplay: false }, 'google_translate_element');
    };
    const s = document.createElement('script');
    s.src = 'https://translate.google.com/translate_a/element.js?cb=hanppuriTranslateInit';
    document.head.append(s);
  }
})();
