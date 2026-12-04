// 홈 사진 띠(.photo-rail): 이전·다음 단추와 "3 / 13" 쪽수를 붙인다.
// 사진 띠는 페이지 HTML 블록에 있고(스크립트를 넣을 수 없음), 단추 없이도 손가락·휠로 넘길 수 있다.
(function () {
  'use strict';
  document.querySelectorAll('.photo-rail').forEach(function (rail) {
    var cards = rail.querySelectorAll(':scope > li');
    if (cards.length < 2) return;
    var make = function (label, text) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'btn'; b.setAttribute('aria-label', label); b.textContent = text;
      return b;
    };
    var prev = make('이전 사진', '←');
    var next = make('다음 사진', '→');
    var count = document.createElement('span');
    count.className = 'rail-count'; count.setAttribute('aria-live', 'polite');
    var bar = document.createElement('div');
    bar.className = 'rail-controls';
    bar.append(prev, count, next);
    rail.parentNode.insertBefore(bar, rail.nextSibling);

    var step = function () { return cards[0].getBoundingClientRect().width + parseFloat(getComputedStyle(rail).columnGap || 16); };
    var update = function () {
      var first = Math.round(rail.scrollLeft / step());
      count.textContent = Math.min(first + 1, cards.length) + ' / ' + cards.length;
      prev.disabled = rail.scrollLeft <= 2;
      next.disabled = rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 2;
    };
    prev.addEventListener('click', function () { rail.scrollBy({ left: -step(), behavior: 'smooth' }); });
    next.addEventListener('click', function () { rail.scrollBy({ left: step(), behavior: 'smooth' }); });
    rail.addEventListener('scroll', function () { window.requestAnimationFrame(update); }, { passive: true });
    window.addEventListener('resize', update);
    update();
  });
})();
