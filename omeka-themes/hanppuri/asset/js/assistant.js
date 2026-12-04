// 화면 오른쪽 아래의 대화창.
// - '아카이브 챗봇' 단추: 지금은 준비 중 안내만(정적 사이트와 같은 문구).
// - 홈의 '제보하기' 단추(a.contribute-open): '제보하기' 페이지의 Collecting 양식을 읽어 한 칸씩 물은 뒤 그 양식으로 보낸다.
(function () {
  'use strict';
  const SITE = (location.pathname.match(/^\/s\/[^/]+/) || ['/s/hanppuri'])[0];
  const CONTRIBUTE_PAGE = SITE + '/page/contribute';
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
    chat: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v11H9l-5 4V5z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><circle cx="9" cy="10.5" r="1.1" fill="currentColor"/><circle cx="12" cy="10.5" r="1.1" fill="currentColor"/><circle cx="15" cy="10.5" r="1.1" fill="currentColor"/></svg>',
  };

  // ===== 화면 =====
  const fab = $('button', { type: 'button', class: 'assist-fab', 'aria-label': '아카이브 챗봇 열기 (준비 중)', title: '아카이브 챗봇',
                            html: ICON.chat + '<span>아카이브 챗봇</span><em class="assist-soon">준비 중</em>' });
  const fabs = $('div', { class: 'assist-fabs' }, [fab]);

  const title = $('strong', { text: '아카이브 챗봇' });
  const sub = $('span', { class: 'assist-sub', text: '아카이브 자료로 답하는 챗봇' });
  const close = $('button', { type: 'button', class: 'assist-icon-btn', 'aria-label': '닫기', title: '닫기', text: '×' });
  const log = $('div', { class: 'assist-log', 'aria-live': 'polite' });
  const input = $('textarea', { rows: '1', placeholder: '준비 중입니다', 'aria-label': '메시지' });
  const send = $('button', { type: 'submit', class: 'assist-send', 'aria-label': '보내기', text: '↑' });
  const form = $('form', { class: 'assist-input' }, [input, send]);
  const panel = $('section', { class: 'assist-panel', role: 'dialog', 'aria-label': '아카이브 챗봇', hidden: true }, [
    $('header', { class: 'assist-head' }, [$('div', { class: 'assist-title' }, [title, sub]), close]), log, form,
  ]);
  document.body.append(panel, fabs);

  let mode = null;            // 'chat' | 'contribute'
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
    panel.setAttribute('aria-label', m === 'contribute' ? '제보하기' : '아카이브 챗봇');
    if (m === 'contribute') { setInput('불러오는 중…', null, { enabled: false }); startContribute(); } else startChat();
  }

  // ===== 챗봇(준비 중) =====
  function startChat() {
    title.textContent = '아카이브 챗봇'; sub.textContent = '아카이브 자료로 답하는 챗봇';
    say('준비 중입니다. 곧 이 아카이브의 자료를 바탕으로 질문에 답할 예정입니다.');
    setInput('준비 중입니다', null, { enabled: false });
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
    title.textContent = '제보하기'; sub.textContent = '우리 집에서 쓰던 말·호칭 알려 주기';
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
          chips([['하나 더 제보하기', () => start('contribute')]]);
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
  fab.addEventListener('click', () => (panel.hidden || mode !== 'chat' ? open('chat') : hide()));
  close.addEventListener('click', hide);
  // 홈의 '제보하기' 단추(a.contribute-open): 페이지로 가지 않고 대화형 제보 창을 연다(스크립트가 없으면 링크대로 제보하기 페이지)
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a.contribute-open');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault(); open('contribute');
  });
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
