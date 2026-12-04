// 화면 오른쪽 아래의 대화창: 위 단추 = 제보하기, 아래 단추 = 챗봇(자료에게 묻기 · AI에게 묻기 · 사이트 안내 · 제보하기).
// 묻기는 ask.js 의 엔진(window.AskEngine)을 쓰고, 제보는 '제보하기' 페이지의 Collecting 양식을 읽어 한 칸씩 물은 뒤 그 양식으로 보낸다.
(function () {
  'use strict';
  const SITE = (location.pathname.match(/^\/s\/[^/]+/) || ['/s/hanppuri'])[0];
  const CONTRIBUTE_PAGE = SITE + '/page/contribute';
  const ASK_PAGE = SITE + '/page/ask';

  // ===== 작은 도구 =====
  const $ = (tag, attrs, kids) => {
    const el = document.createElement(tag);
    Object.entries(attrs || {}).forEach(([k, v]) => {
      if (k === 'text') el.textContent = v;
      else if (k === 'html') el.innerHTML = v;                                  // 우리가 쓴 고정 문구에만 쓴다
      else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
      else if (v !== false && v != null) el.setAttribute(k, v === true ? '' : v);
    });
    (kids || []).forEach((c) => c != null && el.append(c));
    return el;
  };
  const ICON = {
    pen: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16v4z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M13.5 6.5l4 4" stroke="currentColor" stroke-width="1.8"/></svg>',
    chat: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H9l-5 4V5z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><circle cx="9" cy="10.5" r="1.1" fill="currentColor"/><circle cx="12" cy="10.5" r="1.1" fill="currentColor"/><circle cx="15" cy="10.5" r="1.1" fill="currentColor"/></svg>',
  };

  // ===== 사이트 안내(고정 문답) =====
  const GUIDE = [
    { q: '이 아카이브는 무엇인가요?', k: ['무엇', '뭐', '소개', '아카이브', '어떤 곳'],
      a: '고려인·재일조선인·하와이 한인이 무엇을 먹고, 무엇이라 부르고, 어떻게 일하고 배웠는지를 모은 생활문화·어휘 아카이브입니다. 모든 값에 출처 문헌과 쪽수를 근거로 달았습니다.',
      links: [['홈에서 네 측면 보기', SITE]] },
    { q: '어디서부터 보면 좋을까요?', k: ['어디서부터', '어디부터', '처음', '시작', '둘러'],
      a: '홈 맨 위의 ‘생활문화의 네 측면’이나 ‘세 문화권’ 가운데 하나를 골라 보세요. 전체 목록은 ‘자료 둘러보기’에서 종류별로 좁혀 볼 수 있습니다.',
      links: [['자료 둘러보기', SITE + '/item']] },
    { q: '사진은 어디서 보나요?', k: ['사진', '이미지', '미라도', 'mirador'],
      a: '홈의 ‘사진으로 보기’와 사진 목록에 있습니다. 사진을 누르면 Mirador 뷰어에서 크게 보고, 왼쪽 주석 칸에서 사진 속 개체 설명을 볼 수 있습니다.',
      links: [['사진 모두 보기', SITE + '/item?has_media=1']] },
    { q: '값 옆의 작은 번호는 무엇인가요?', k: ['번호', '각주', '출처', '근거', '쪽수'],
      a: '그 값의 근거 문헌입니다. 페이지 아래 ‘출처’ 목록에 저자·제목·쪽수가 있고, ‘근거 자세히 보기’를 펼치면 값마다 근거 종류와 쪽수를 볼 수 있습니다.' },
    { q: '‘해석’, ‘문헌 외’ 표시는 무슨 뜻인가요?', k: ['해석', '문헌 외', '표시'],
      a: '표시가 없는 값은 문헌이 보고한 사실입니다. ‘해석’은 연구자·큐레이터가 판단한 값, ‘문헌 외’는 문헌에 없어 보탠 값입니다.' },
    { q: '제보는 어떻게 하나요?', k: ['제보', '알려', '보내'], a: '여기서 바로 할 수 있어요. 아래 ‘제보하기’를 누르면 한 칸씩 물어볼게요. 보낸 제보는 검수를 거쳐 ‘이용자 제보’로 공개됩니다.', mode: 'contribute' },
    { q: '데이터를 직접 쓰고 싶어요', k: ['데이터', 'sparql', 'iiif', 'json', '내려', 'api'],
      a: '‘SPARQL 질의’ 페이지에서 지식그래프를 직접 검색할 수 있습니다. 자료 페이지 맨 아래 ‘데이터로 쓰기’를 펼치면 IIIF 매니페스트와 JSON-LD 주소가 있습니다.',
      links: [['SPARQL 질의', SITE + '/page/sparql']] },
    { q: 'AI 답변은 어떻게 만들어지나요?', k: ['ai', 'claude', '인공지능'],
      a: '‘AI에게 묻기’는 질문을 지식그래프 질의로 바꾸고, 찾은 결과 표만 보고 답을 씁니다(Claude). 이 기능은 운영자의 컴퓨터에서 AI 다리 서버가 켜져 있을 때만 동작하고, 꺼져 있으면 규칙으로 답합니다.' },
  ];

  // ===== 화면 =====
  const fabs = $('div', { class: 'assist-fabs' });
  const fabContribute = $('button', { type: 'button', class: 'assist-fab assist-fab-alt', 'aria-label': '제보하기', title: '제보하기', html: ICON.pen + '<span>제보</span>' });
  const fabChat = $('button', { type: 'button', class: 'assist-fab', 'aria-label': '챗봇 열기', title: '챗봇', html: ICON.chat + '<span>챗봇</span>' });
  fabs.append(fabContribute, fabChat);

  const title = $('strong', { text: '도우미' });
  const back = $('button', { type: 'button', class: 'assist-icon-btn', 'aria-label': '처음으로', title: '처음으로', text: '←' });
  const close = $('button', { type: 'button', class: 'assist-icon-btn', 'aria-label': '닫기', title: '닫기', text: '×' });
  const log = $('div', { class: 'assist-log', 'aria-live': 'polite' });
  const input = $('textarea', { rows: '1', placeholder: '메시지를 입력하세요', 'aria-label': '메시지' });
  const send = $('button', { type: 'submit', class: 'assist-send', 'aria-label': '보내기', text: '↑' });
  const form = $('form', { class: 'assist-input' }, [input, send]);
  const panel = $('section', { class: 'assist-panel', role: 'dialog', 'aria-label': '도우미', hidden: true }, [
    $('header', { class: 'assist-head' }, [back, title, close]), log, form,
  ]);
  document.body.append(panel, fabs);

  let mode = null;            // 'ask' | 'ai' | 'guide' | 'contribute'
  let onInput = null;         // 지금 입력을 받을 함수(모드마다 다름)
  let busy = false;

  const scroll = () => { log.scrollTop = log.scrollHeight; };
  const bot = (kids, cls) => { const m = $('div', { class: 'assist-msg bot ' + (cls || '') }, kids); log.append(m); scroll(); return m; };
  const say = (text) => bot([$('p', { text })]);
  const me = (text) => { log.append($('div', { class: 'assist-msg me' }, [$('p', { text })])); scroll(); };
  const chips = (list) => { const box = $('div', { class: 'assist-chips' }, list.map(([label, fn]) => $('button', { type: 'button', class: 'assist-chip', text: label, onclick: () => { box.remove(); fn(label); } }))); log.append(box); scroll(); return box; };
  const typing = () => bot([$('span', { class: 'assist-dots', 'aria-label': '찾는 중' }, [$('i'), $('i'), $('i')])], 'typing');
  const setInput = (placeholder, handler, { multiline = false, enabled = true } = {}) => {
    input.placeholder = placeholder; onInput = handler; input.disabled = !enabled; send.disabled = !enabled;
    input.dataset.multiline = multiline ? '1' : '';
    if (enabled) input.focus();
  };

  function open(startMode) {
    panel.hidden = false; fabs.classList.add('is-open');
    if (startMode) start(startMode);
    else if (!mode) menu();
    input.focus();
  }
  function hide() { panel.hidden = true; fabs.classList.remove('is-open'); }

  function menu() {
    mode = null; log.replaceChildren(); title.textContent = '도우미'; back.hidden = true;
    say('안녕하세요. 무엇을 도와드릴까요?');
    chips([['자료에게 묻기', () => start('ask')], ['AI에게 묻기', () => start('ai')], ['사이트 안내', () => start('guide')], ['제보하기', () => start('contribute')]]);
    setInput('위에서 하나를 고르세요', null, { enabled: false });
  }

  function start(m) {
    mode = m; log.replaceChildren(); back.hidden = false;
    if (m === 'ask') startAsk(false);
    else if (m === 'ai') startAsk(true);
    else if (m === 'guide') startGuide();
    else startContribute();
  }

  // ===== 자료에게 묻기 / AI에게 묻기 =====
  async function startAsk(ai) {
    title.textContent = ai ? 'AI에게 묻기' : '자료에게 묻기';
    say(ai ? '질문하면 AI(Claude)가 지식그래프에서 찾은 결과만 보고 답합니다.' : '질문하면 지식그래프에서 찾아 정해진 문장으로 답합니다.');
    const ex = window.AskEngine ? [...window.AskEngine.examples.slice(0, 3), ...window.AskEngine.photoExamples.slice(0, 1)] : [];
    chips(ex.map((q) => [q, (t) => ask(t, ai)]));
    setInput('예: 고려인은 김치를 뭐라고 불렀어?', (t) => ask(t, ai));
    if (ai && window.AskEngine && !(await window.AskEngine.checkBridge())) {
      say('지금은 AI 서버(운영자 컴퓨터의 Claude 다리 서버)가 꺼져 있어요. 규칙으로 답할게요.');
    }
  }

  async function ask(text, ai) {
    if (busy || !text.trim()) return;
    if (!window.AskEngine) { say('검색 엔진을 불러오지 못했어요. 페이지를 새로 고쳐 주세요.'); return; }
    busy = true; me(text);
    const t = typing();
    try {
      const useLlm = ai && (await window.AskEngine.checkBridge());
      const r = await window.AskEngine.answer(text, { useLlm });
      t.remove();
      const items = (r.ans.items || []).slice(0, 3);
      bot([
        $('p', { text: r.ans.text }),
        items.length ? $('div', { class: 'assist-cards' }, items.map(card)) : null,
        $('p', { class: 'assist-foot' }, [
          $('span', { text: r.how === 'llm' ? 'AI 답변 · 결과 표와 대조하세요' : '그래프의 값으로 만든 답' }),
          ' · ', $('a', { href: ASK_PAGE + '?q=' + encodeURIComponent(text), text: '질의·결과 표 보기 →' }),
        ]),
      ]);
    } catch (e) {
      t.remove(); say('찾지 못했어요. ' + e.message);
    }
    busy = false;
  }

  function card(it) {
    const link = it.link || null;
    const inner = [
      it.img ? $('img', { src: it.img, alt: '', loading: 'lazy', onerror: (e) => e.target.remove() }) : null,
      $('span', { class: 'assist-card-text' }, [
        $('strong', { text: it.head }),
        it.sub ? $('span', { text: it.sub }) : null,
        it.body ? $('span', { class: 'assist-card-body', text: it.body }) : null,
      ]),
    ];
    return link ? $('a', { class: 'assist-card', href: link, target: link.startsWith(location.origin) || link.startsWith('/') ? null : '_blank', rel: 'noopener' }, inner)
      : $('div', { class: 'assist-card' }, inner);
  }

  // ===== 사이트 안내 =====
  function startGuide() {
    title.textContent = '사이트 안내';
    say('궁금한 것을 고르거나 적어 주세요.');
    guideChips();
    setInput('예: 사진은 어디서 보나요?', guideAnswer);
  }
  function guideChips() { chips(GUIDE.map((g) => [g.q, () => guideReply(g, true)])); }
  function guideReply(g, fromChip) {
    if (fromChip) me(g.q);
    const m = bot([$('p', { text: g.a }), g.links ? $('p', { class: 'assist-links' }, g.links.map(([l, h]) => $('a', { href: h, text: l + ' →' }))) : null]);
    if (g.mode) chips([['제보하기', () => start('contribute')], ['다른 질문', guideChips]]);
    else chips([['다른 질문', guideChips]]);
    return m;
  }
  function guideAnswer(text) {
    me(text);
    const t = text.toLowerCase();
    // 맞은 낱말의 글자 수로 점수(‘번호’가 ‘뭐’보다 무겁게)
    const scored = GUIDE.map((g) => [g, g.k.filter((k) => t.includes(k)).reduce((s, k) => s + k.length, 0)]).sort((a, b) => b[1] - a[1]);
    if (scored[0][1] > 0) guideReply(scored[0][0], false);
    else { say('그 질문은 안내에 없어요. 자료 내용이 궁금하면 ‘자료에게 묻기’로 물어보세요.'); chips([['자료에게 묻기', () => start('ask')], ['안내 목록', guideChips]]); }
  }

  // ===== 제보하기(대화형) =====
  // '제보하기' 페이지의 Collecting 양식을 읽어 칸마다 묻고, 같은 양식(같은 이름·CSRF 토큰)으로 보낸다.
  async function loadForm() {
    const res = await fetch(CONTRIBUTE_PAGE, { credentials: 'same-origin' });
    const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
    const f = doc.querySelector('form[id^="collecting_form"]');
    if (!f) throw new Error('제보 양식을 찾지 못했습니다.');
    const intro = f.querySelector(':scope > div:not(.field) p');
    const fields = [...f.querySelectorAll('.field')].map((div) => {
      const el = div.querySelector('input:not([type=hidden]), textarea, select');  // 체크박스 칸에는 같은 이름의 hidden 이 먼저 있다
      if (!el || el.type === 'hidden' || el.type === 'submit') return null;
      const label = (div.querySelector('label') || {}).textContent || el.name;
      if (el.type === 'checkbox') return { name: el.name, label: label.trim(), kind: 'checkbox', value: el.value || '1' };
      return {
        name: el.name, label: label.trim(), required: el.required || div.classList.contains('required'),
        kind: el.tagName === 'SELECT' ? 'select' : el.tagName === 'TEXTAREA' ? 'textarea' : 'text',
        options: el.tagName === 'SELECT' ? [...el.options].filter((o) => o.value).map((o) => [o.textContent.trim(), o.value]) : null,
      };
    }).filter(Boolean);
    const hidden = [...f.querySelectorAll('input[type=hidden]')].map((h) => [h.name, h.value]);
    const submit = f.querySelector('[type=submit]');
    return { action: f.getAttribute('action'), intro: intro ? intro.textContent.trim() : '', fields, hidden,
             submit: submit ? [submit.name || 'submit', submit.value || ''] : null };
  }

  async function startContribute() {
    title.textContent = '제보하기';
    const t = typing();
    let spec;
    try { spec = await loadForm(); } catch (e) { t.remove(); say('제보 양식을 불러오지 못했어요. ' + e.message); return; }
    t.remove();
    say(spec.intro || '집안이나 동네에서 쓰던 말, 호칭을 알려 주세요.');
    say('보내 주신 내용은 검수를 거쳐 ‘이용자 제보’로 공개됩니다. 연락처는 받지 않아요. 한 칸씩 물어볼게요.');
    const answers = {};
    const steps = spec.fields;
    let i = 0;

    const nextStep = () => {
      if (i >= steps.length) return confirm();
      const f = steps[i];
      const done = (value, shown) => { if (shown) me(shown); if (value !== '') answers[f.name] = value; i += 1; nextStep(); };
      if (f.kind === 'checkbox') {
        say('제보와 함께 이름(별칭)을 보여 드릴까요?');
        chips([['이름 공개', () => done('', '이름 공개')], ['익명으로', () => done(f.value, '익명으로')]]);
        setInput('위에서 고르세요', null, { enabled: false });
        return;
      }
      say(f.label + (f.required || /선택/.test(f.label) ? '' : ' (건너뛰어도 돼요)'));
      if (f.kind === 'select') {
        const opts = f.options.map(([label, value]) => [label, () => done(value, label)]);
        if (!f.required) opts.push(['건너뛰기', () => done('', '건너뛰기')]);
        if (opts.length > 10) {   // 목록이 길면 고르기 칸
          const sel = $('select', { class: 'assist-select', 'aria-label': f.label }, [$('option', { value: '', text: '— 고르세요 —' }), ...f.options.map(([l, v]) => $('option', { value: v, text: l }))]);
          const ok = $('button', { type: 'button', class: 'assist-chip', text: '선택', onclick: () => { if (!sel.value && f.required) return; box.remove(); done(sel.value, sel.value ? sel.selectedOptions[0].textContent : '건너뛰기'); } });
          const skip = f.required ? null : $('button', { type: 'button', class: 'assist-chip', text: '건너뛰기', onclick: () => { box.remove(); done('', '건너뛰기'); } });
          const box = $('div', { class: 'assist-chips' }, [sel, ok, skip]);
          log.append(box); scroll();
        } else chips(opts);
        setInput('위에서 고르세요', null, { enabled: false });
        return;
      }
      if (!f.required) chips([['건너뛰기', () => done('', '건너뛰기')]]);
      setInput(f.kind === 'textarea' ? '여러 줄로 적어도 돼요 (Shift+Enter 줄바꿈)' : '여기에 적어 주세요', (text) => {
        log.querySelectorAll('.assist-chips').forEach((c) => c.remove());
        done(text.trim(), text.trim());
      }, { multiline: f.kind === 'textarea' });
    };

    const confirm = () => {
      const rows = steps.filter((f) => f.kind !== 'checkbox' && answers[f.name]).map((f) => {
        const shown = f.kind === 'select' ? (f.options.find(([, v]) => v === answers[f.name]) || [''])[0] : answers[f.name];
        return $('li', {}, [$('span', { text: f.label.replace(/\s*\(.*$/, '').replace(/\s*—.*$/, '') }), $('strong', { text: shown })]);
      });
      bot([$('p', { text: '이렇게 보낼게요.' }), $('ul', { class: 'assist-summary' }, rows)]);
      chips([['보내기', submit], ['처음부터 다시', () => start('contribute')]]);
      setInput('위에서 고르세요', null, { enabled: false });
    };

    const submit = async () => {
      const t2 = typing();
      try {
        const fresh = await loadForm();                    // 보내기 직전에 새 CSRF 토큰을 받는다
        const fd = new FormData();
        fresh.hidden.forEach(([n, v]) => fd.append(n, v));
        Object.entries(answers).forEach(([n, v]) => fd.append(n, v));
        if (fresh.submit) fd.append(fresh.submit[0], fresh.submit[1]);
        const res = await fetch(fresh.action, { method: 'POST', body: fd, credentials: 'same-origin' });
        t2.remove();
        if (res.ok && /\/success/.test(res.url)) {
          say('제보해 주셔서 고맙습니다. 검수를 거쳐 ‘이용자 제보’로 공개됩니다.');
          chips([['하나 더 제보하기', () => start('contribute')], ['처음으로', menu]]);
        } else {
          say('보내지 못했어요. 빠진 칸이 있는지 확인해 주세요.');
          chips([['처음부터 다시', () => start('contribute')], ['제보하기 페이지에서 쓰기', () => { location.href = CONTRIBUTE_PAGE; }]]);
        }
      } catch (e) {
        t2.remove(); say('보내지 못했어요. ' + e.message);
      }
    };

    nextStep();
  }

  // ===== 연결 =====
  fabChat.addEventListener('click', () => (panel.hidden ? open() : hide()));
  fabContribute.addEventListener('click', () => { if (panel.hidden || mode !== 'contribute') open('contribute'); else hide(); });
  close.addEventListener('click', hide);
  back.addEventListener('click', menu);
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text || !onInput || input.disabled) return;
    input.value = ''; input.style.height = '';
    onInput(text);
  });
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); }
  });
  input.addEventListener('input', () => { input.style.height = ''; input.style.height = Math.min(input.scrollHeight, 120) + 'px'; });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !panel.hidden) hide(); });
})();
