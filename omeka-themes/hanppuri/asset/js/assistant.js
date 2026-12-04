// 화면 오른쪽 아래의 대화창. 단추 둘: 위 = 자료에게 묻기, 아래 = AI 챗봇. 누르면 먼저 안내 멘트를 보여 준다.
// - 자료에게 묻기: ask.js 의 엔진(window.AskEngine)으로 지식그래프(SPARQL)에서 찾아 정해진 문장으로 답한다.
// - AI 챗봇: 아카이브·외부 검색·관련 문서를 찾아 근거와 함께 답하는 RAG 챗봇(지금은 준비 중 안내만).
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

  // ===== 화면 =====
  const fabAsk = $('button', { type: 'button', class: 'assist-fab assist-fab-alt', 'aria-label': '자료에게 묻기 열기', title: '자료에게 묻기',
                               html: ICON.search + '<span>자료에게 묻기</span>' });
  const fab = $('button', { type: 'button', class: 'assist-fab', 'aria-label': 'AI 챗봇 열기 (준비 중)', title: 'AI 챗봇',
                            html: ICON.chat + '<span>AI 챗봇</span><em class="assist-soon">준비 중</em>' });
  const fabs = $('div', { class: 'assist-fabs' }, [fabAsk, fab]);

  const title = $('strong', { text: 'AI 챗봇' });
  const sub = $('span', { class: 'assist-sub', text: '' });
  const close = $('button', { type: 'button', class: 'assist-icon-btn', 'aria-label': '닫기', title: '닫기', text: '×' });
  const log = $('div', { class: 'assist-log', 'aria-live': 'polite' });
  const input = $('textarea', { rows: '1', placeholder: '준비 중입니다', 'aria-label': '메시지' });
  const send = $('button', { type: 'submit', class: 'assist-send', 'aria-label': '보내기', text: '↑' });
  const form = $('form', { class: 'assist-input' }, [input, send]);
  const panel = $('section', { class: 'assist-panel', role: 'dialog', 'aria-label': 'AI 챗봇', hidden: true }, [
    $('header', { class: 'assist-head' }, [$('div', { class: 'assist-title' }, [title, sub]), close]), log, form,
  ]);
  document.body.append(panel, fabs);

  let mode = null;            // 'ask' | 'chat'
  let busy = false;
  let onInput = null;         // 지금 입력을 받을 함수
  const scroll = () => { log.scrollTop = log.scrollHeight; };
  const bot = (kids, cls) => { const m = $('div', { class: 'assist-msg bot ' + (cls || '') }, kids); log.append(m); scroll(); return m; };
  const say = (text) => bot([$('p', { text })]);
  const me = (text) => { log.append($('div', { class: 'assist-msg me' }, [$('p', { text })])); scroll(); };
  const chips = (list) => { const box = $('div', { class: 'assist-chips' }, list.map(([label, fn]) => $('button', { type: 'button', class: 'assist-chip', text: label, onclick: () => { box.remove(); fn(label); } }))); log.append(box); scroll(); return box; };
  const typing = () => bot([$('span', { class: 'assist-dots', 'aria-label': '불러오는 중' }, [$('i'), $('i'), $('i')])], 'typing');
  const setInput = (placeholder, handler, { multiline = false, enabled = true } = {}) => {
    input.placeholder = placeholder; onInput = handler; input.disabled = !enabled; send.disabled = !enabled;
    input.dataset.multiline = multiline ? '1' : '';
    if (enabled) input.focus();
  };

  function open(m) {
    panel.hidden = false; fabs.classList.add('is-open');
    if (m !== mode) start(m);
  }
  function hide() { panel.hidden = true; fabs.classList.remove('is-open'); }
  function start(m) {
    mode = m; log.replaceChildren();
    panel.setAttribute('aria-label', m === 'ask' ? '자료에게 묻기' : 'AI 챗봇');
    if (m === 'ask') startAsk();
    else startChat();
  }

  // ===== AI 챗봇(준비 중) =====
  function startChat() {
    title.textContent = 'AI 챗봇'; sub.textContent = '자료를 찾아 근거와 함께 답하는 RAG 챗봇';
    say('안녕하세요. AI 챗봇은 질문을 받으면 먼저 이 아카이브의 자료와 외부 검색 결과, 관련 문헌·문서를 찾아 읽고, 찾은 내용을 근거로 답하는 검색 증강(RAG) 챗봇입니다.');
    say('답마다 어디서 찾은 내용인지 출처를 함께 보여 드릴 예정이에요. 지금은 준비 중입니다.');
    chips([['지금은 자료에게 묻기로', () => open('ask')]]);
    setInput('준비 중입니다', null, { enabled: false });
  }

  // ===== 자료에게 묻기 =====
  function startAsk() {
    title.textContent = '자료에게 묻기'; sub.textContent = '지식그래프(SPARQL)에서 찾아 답합니다';
    say('안녕하세요. 우리말로 물으면 이 아카이브의 지식그래프에서 찾아, 찾은 값으로 정해진 문장을 만들어 답해요. AI가 지어내는 답이 아니라 자료에 있는 값만 보여 드립니다.');
    say('어휘·음식·장면·사진에 대해 물어보세요. 아래 예시를 눌러도 돼요.');
    const ex = window.AskEngine ? [...window.AskEngine.examples.slice(0, 3), ...window.AskEngine.photoExamples.slice(0, 1)] : [];
    if (ex.length) chips(ex.map((q) => [q, (t) => ask(t)]));
    setInput('예: 고려인은 김치를 뭐라고 불렀어?', ask);
  }

  async function ask(text) {
    if (busy || !text.trim()) return;
    if (!window.AskEngine) { say('검색 엔진을 불러오지 못했어요. 페이지를 새로 고쳐 주세요.'); return; }
    busy = true; me(text);
    const t = typing();
    try {
      const r = await window.AskEngine.answer(text, { useLlm: false });
      t.remove();
      const items = (r.ans.items || []).slice(0, 3);
      bot([
        $('p', { text: r.ans.text }),
        items.length ? $('div', { class: 'assist-cards' }, items.map(card)) : null,
        $('p', { class: 'assist-foot' }, [
          $('span', { text: '그래프의 값으로 만든 답' }), ' · ',
          $('a', { href: ASK_PAGE + '?q=' + encodeURIComponent(text), text: '질의·결과 표 보기 →' }),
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

  // ===== 연결 =====
  fab.addEventListener('click', () => (panel.hidden || mode !== 'chat' ? open('chat') : hide()));
  fabAsk.addEventListener('click', () => (panel.hidden || mode !== 'ask' ? open('ask') : hide()));
  close.addEventListener('click', hide);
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
