// 홈 첫 화면의 사진 전시(.exhibit-gallery): 사진을 휘어진 벽에 건 것처럼 늘어놓는다.
// - 불러올 때마다 순서를 섞어, 가운데(대표) 사진이 새로 고칠 때마다 바뀐다.
// - 가운데 사진의 제목·문화권·연도·출처를 아래에 적고, 6초마다 한 장씩 넘긴다.
//   옆 사진을 누르면 그 사진이 가운데로 오고, 가운데 사진을 누르면 자료 화면으로 간다.
// - 첫 화면 검색창을 소개 문장 아래에 둔다.
// - 마우스를 올리거나 키보드로 만지는 동안, 화면 밖이거나 탭이 가려졌을 때, '동작 줄이기' 설정이면 저절로 넘기지 않는다.
// 사진 목록은 페이지 HTML 블록에 있고(스크립트를 넣을 수 없음), 스크립트가 없으면 가로로 넘기는 줄로 보인다.
(function () {
  'use strict';
  // 검색창: 레이아웃이 그린 것을 첫 화면 소개 문장 아래로 옮긴다
  const search = document.querySelector('.hero-search');
  const lead = document.querySelector('.exhibit-lead');
  if (search && lead) lead.after(search);

  const gallery = document.querySelector('.exhibit-gallery');
  if (!gallery) return;
  const cards = [...gallery.children];
  const n = cards.length;
  if (n < 2) return;

  // 섞기(Fisher–Yates)
  for (let i = n - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [cards[i], cards[j]] = [cards[j], cards[i]];
  }
  gallery.append(...cards);
  gallery.classList.add('is-3d');

  const make = (tag, cls, text) => { const el = document.createElement(tag); if (cls) el.className = cls; if (text) el.textContent = text; return el; };
  const now = make('div', 'exhibit-now');
  now.setAttribute('aria-live', 'polite');
  const prev = make('button', 'exhibit-arrow', '←');
  const next = make('button', 'exhibit-arrow', '→');
  prev.type = next.type = 'button';
  prev.setAttribute('aria-label', '이전 사진');
  next.setAttribute('aria-label', '다음 사진');
  const text = make('a', 'exhibit-now-text');
  const count = make('span', 'exhibit-count');
  now.append(prev, text, next);
  gallery.after(now);
  now.after(count);

  let cur = 0;
  const offset = (i) => { let d = (i - cur + n) % n; if (d > n / 2) d -= n; return d; };
  const render = () => {
    const w = cards[0].offsetWidth;
    cards.forEach((li, i) => {
      const d = offset(i);
      const a = Math.abs(d);
      const shown = a <= 3;
      const x = d * w * 0.98 + Math.sign(d) * a * a * w * 0.06;     // 바깥쪽일수록 조금 더 벌린다(가까워져 커지므로)
      li.style.transform = `translate(-50%, -50%) translateX(${x}px) translateZ(${a * 70}px) rotateY(${-d * 17}deg)`;
      li.style.opacity = shown ? String(1 - a * 0.12) : '0';
      li.style.zIndex = String(10 - a);
      li.classList.toggle('is-current', d === 0);
      li.classList.toggle('is-hidden', !shown);
      const link = li.querySelector('a');
      link.tabIndex = shown ? 0 : -1;
      link.setAttribute('aria-hidden', shown ? 'false' : 'true');
    });
    const a = cards[cur].querySelector('a');
    const pick = (sel) => (a.querySelector(sel) || {}).textContent || '';
    text.href = a.href;
    text.replaceChildren(make('strong', null, pick('.exhibit-cap-title')),
      make('span', null, [pick('.exhibit-cap-meta'), pick('.exhibit-cap-credit')].filter(Boolean).join(' · ')));
    count.textContent = `${cur + 1} / ${n}`;
  };
  const go = (k) => { cur = (k + n) % n; render(); };
  prev.addEventListener('click', () => go(cur - 1));
  next.addEventListener('click', () => go(cur + 1));
  cards.forEach((li, i) => {
    const link = li.querySelector('a');
    link.addEventListener('click', (e) => { if (i !== cur) { e.preventDefault(); go(i); } });
    link.addEventListener('focus', () => { if (i !== cur) go(i); });
  });
  // 손가락으로 밀어 넘기기
  let x0 = null;
  gallery.addEventListener('touchstart', (e) => { x0 = e.touches[0].clientX; }, { passive: true });
  gallery.addEventListener('touchend', (e) => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0;
    if (Math.abs(dx) > 40) go(cur + (dx < 0 ? 1 : -1));
    x0 = null;
  }, { passive: true });
  window.addEventListener('resize', render);
  render();

  // 저절로 넘기기
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const stage = gallery.closest('.exhibit') || gallery;
  let paused = false, visible = true;
  stage.addEventListener('mouseenter', () => { paused = true; });
  stage.addEventListener('mouseleave', () => { paused = false; });
  stage.addEventListener('focusin', () => { paused = true; });
  stage.addEventListener('focusout', () => { paused = false; });
  if ('IntersectionObserver' in window) {
    new IntersectionObserver((es) => { visible = es[0].isIntersecting; }).observe(gallery);
  }
  setInterval(() => { if (!paused && visible && !document.hidden) go(cur + 1); }, 6000);
})();
