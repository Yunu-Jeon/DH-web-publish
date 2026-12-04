// 화면 오른쪽 아래의 대화창. 단추 하나, 창 하나: '아카이브 도우미'(자료에서 찾기 + AI 답변 준비 중).
// - 지금: ask.js 의 엔진(window.AskEngine)으로 지식그래프(SPARQL)에서 찾아 정해진 문장으로 답한다.
// - 준비 중: 아카이브·외부 검색·관련 문서를 찾아 근거와 함께 답하는 AI(RAG) 답변. 같은 창에서 이어서 쓰게 된다.
(function () {
  'use strict';
  const SITE = (location.pathname.match(/^\/s\/[^/]+/) || ['/s/hanppuri'])[0];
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
    search: '<svg viewBox="0 0 24 24" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/></g></svg>',
    chat: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H9l-5 4V5z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><circle cx="9" cy="10.5" r="1.1" fill="currentColor"/><circle cx="12" cy="10.5" r="1.1" fill="currentColor"/><circle cx="15" cy="10.5" r="1.1" fill="currentColor"/></svg>',
  };

  // ===== 화면: 단추 하나 + 창 하나 =====
  const fabAsk = $('button', { type: 'button', class: 'assist-fab', 'aria-label': '아카이브 도우미 열기', title: '아카이브 도우미',
                               'aria-expanded': 'false', html: ICON.chat + '<span>아카이브 도우미</span>' });
  const fabs = $('div', { class: 'assist-fabs' }, [fabAsk]);

  // 창 하나: 머리(제목·설명·닫기) + 대화 기록 + 입력 칸
  function makePanel(kind, titleText, subText, fab, start) {
    const close = $('button', { type: 'button', class: 'assist-icon-btn', 'aria-label': titleText + ' 닫기', title: '닫기', text: '×' });
    const log = $('div', { class: 'assist-log', 'aria-live': 'polite' });
    const input = $('textarea', { rows: '1', 'aria-label': titleText + ' 메시지' });
    const send = $('button', { type: 'submit', class: 'assist-send', 'aria-label': '보내기', text: '↑' });
    const form = $('form', { class: 'assist-input' }, [input, send]);
    const panel = $('section', { class: 'assist-panel assist-panel-' + kind, role: 'dialog', 'aria-label': titleText, hidden: true }, [
      $('header', { class: 'assist-head' }, [$('div', { class: 'assist-title' }, [$('strong', { text: titleText }), $('span', { class: 'assist-sub', text: subText })]), close]),
      log, form,
    ]);
    const p = { panel, log, input, onInput: null, started: false };
    const scroll = () => { log.scrollTop = log.scrollHeight; };
    p.bot = (kids, cls) => { const m = $('div', { class: 'assist-msg bot ' + (cls || '') }, kids); log.append(m); scroll(); return m; };
    p.say = (text) => p.bot([$('p', { text })]);
    p.me = (text) => { log.append($('div', { class: 'assist-msg me' }, [$('p', { text })])); scroll(); };
    p.chips = (list) => { const box = $('div', { class: 'assist-chips' }, list.map(([label, fn]) => $('button', { type: 'button', class: 'assist-chip', text: label, onclick: () => { box.remove(); fn(label); } }))); log.append(box); scroll(); return box; };
    p.typing = () => p.bot([$('span', { class: 'assist-dots', 'aria-label': '불러오는 중' }, [$('i'), $('i'), $('i')])], 'typing');
    p.setInput = (placeholder, handler, { enabled = true } = {}) => {
      input.placeholder = placeholder; p.onInput = handler; input.disabled = !enabled; send.disabled = !enabled;
      if (enabled) input.focus();
    };
    p.open = () => {
      panel.hidden = false; fab.setAttribute('aria-expanded', 'true'); document.body.classList.add('assist-open-' + kind);
      if (!p.started) { p.started = true; start(p); }
    };
    p.hide = () => { panel.hidden = true; fab.setAttribute('aria-expanded', 'false'); document.body.classList.remove('assist-open-' + kind); };
    p.toggle = () => (panel.hidden ? p.open() : p.hide());
    close.addEventListener('click', p.hide);
    fab.addEventListener('click', p.toggle);
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const text = input.value.trim();
      if (!text || !p.onInput || input.disabled) return;
      input.value = ''; input.style.height = '';
      p.onInput(text);
    });
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); }
    });
    input.addEventListener('input', () => { input.style.height = ''; input.style.height = Math.min(input.scrollHeight, 120) + 'px'; });
    panel.addEventListener('keydown', (e) => { if (e.key === 'Escape') { p.hide(); fab.focus(); } });
    return p;
  }

  // ===== 아카이브 도우미: 지식그래프에서 찾아 답하기 + AI 답변(준비 중) =====
  function startAsk(p) {
    p.say('안녕하세요. 아카이브 도우미예요. 우리말로 물으면 이 아카이브의 지식그래프에서 찾아, 찾은 값으로 정해진 문장을 만들어 답해요. '
      + '현재는 AI가 지어내는 답이 아니라 자료에 있는 값만 보여 드리지만, 자료 밖 문헌·외부 검색까지 찾아 출처와 함께 답하는 AI 답변도 이 창에 더할 예정이에요.');
    p.say('어휘·음식·장면·사진에 대해 물어보세요. 아래 예시를 눌러도 돼요.');
    const ex = window.AskEngine ? [...window.AskEngine.examples.slice(0, 3), ...window.AskEngine.photoExamples.slice(0, 1)] : [];
    if (ex.length) p.chips(ex.map((q) => [q, (t) => ask(t)]));
    p.setInput('예: 고려인은 김치를 뭐라고 불렀어?', ask);
  }

  let busy = false;
  async function ask(text) {
    const p = askPanel;
    if (busy || !text.trim()) return;
    if (!window.AskEngine) { p.say('검색 엔진을 불러오지 못했어요. 페이지를 새로 고쳐 주세요.'); return; }
    busy = true; p.me(text);
    const t = p.typing();
    try {
      const r = await window.AskEngine.answer(text, { useLlm: false });
      t.remove();
      const items = (r.ans.items || []).slice(0, 3);
      p.bot([
        $('p', { text: r.ans.text }),
        items.length ? $('div', { class: 'assist-cards' }, items.map(card)) : null,
        $('p', { class: 'assist-foot' }, [
          $('span', { text: '그래프의 값으로 만든 답' }), ' · ',
          $('a', { href: ASK_PAGE + '?q=' + encodeURIComponent(text), text: '질의·결과 표 보기 →' }),
        ]),
      ]);
    } catch (e) {
      t.remove(); p.say('찾지 못했어요. ' + e.message);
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

  // ===== 연결 =====
  const askPanel = makePanel('ask', '아카이브 도우미', '자료에서 찾아 답해요 · AI 답변 준비 중', fabAsk, startAsk);
  document.body.append(askPanel.panel, fabs);
})();
