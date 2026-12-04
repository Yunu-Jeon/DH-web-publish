// 오른쪽 위 도구: 다크 모드 단추, 언어 선택.
// - 다크 모드: <html data-theme="dark|light"> 를 바꾸고 기억한다(처음에는 시스템 설정을 따름).
// - 언어: Google 번역 위젯으로 페이지 전체를 기계 번역한다. 한국어가 아닌 언어를 고를 때만 Google 스크립트를 불러온다.
(function () {
  'use strict';
  const root = document.documentElement;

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
