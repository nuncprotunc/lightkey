/* LightKey: printing a pathway on one page.
   The print layout lives in /css/pathway-print.css. Just before the browser
   prints, this lays the page out with that stylesheet at each shape of paper
   the browser may print on, and finds the largest scale at which the page fits
   on one sheet: --lk-k-wide for landscape and --lk-k-narrow for portrait. The
   stylesheet uses whichever matches the paper.

   Most browsers print on A4 landscape, as the stylesheet asks. Safari on iPhone
   and iPad prints on the paper chosen in its print options, portrait unless the
   reader changes it, and every WebKit browser lays a printed page out about 6%
   larger than other browsers do, so its sheets are measured that much smaller.

   It also writes the page's lightkey.org address, with the chosen state, into
   the printed header, and makes any [data-lk-print] button print the page. */
(function () {
  'use strict';
  var link = document.querySelector('link[href*="pathway-print.css"]');
  var root = document.documentElement;
  var MM = 96 / 25.4;

  // WebKit: Safari, and every browser on iPhone and iPad. On paper it cannot run
  // a list down columns, so the stylesheet keeps the steps in rows (.lk-webkit).
  var ua = navigator.userAgent;
  var webkit = /AppleWebKit/.test(ua) && !/(Chrome|Chromium|Edg|OPR|SamsungBrowser)\//.test(ua);
  if (webkit) root.classList.add('lk-webkit');

  // The space inside the @page margins (8 mm top and bottom, 10 mm left and right), in mm
  var SCALE = webkit ? 0.9375 : 1;   // WebKit: 1.25 CSS pixels to the point, not 4/3
  var SHEETS = { wide: [277, 194], narrow: [190, 281] };

  // The printed address is always the page's official lightkey.org address
  // (its canonical link), with the chosen state, wherever the page was opened.
  function address() {
    var el = document.querySelector('.lk-print-head__url');
    if (!el) return;
    var canon = document.querySelector('link[rel="canonical"]');
    var base = canon ? canon.href : 'https://lightkey.org' + location.pathname;
    var caseGuide = document.querySelector('main.trb[data-print-search]');
    if (caseGuide) {
      el.textContent = base.replace(/^https?:\/\//, '') + caseGuide.dataset.printSearch;
      return;
    }
    var state = new URLSearchParams(location.search).get('s');
    if (!state) { var on = document.querySelector('input[name="jx"]:checked, input[name="trb-state"]:checked'); state = on && on.value; }
    el.textContent = base.replace(/^https?:\/\//, '') + (state ? '?s=' + state : '');
  }

  // The largest scale at which the page fits on one sheet of this shape: up to
  // 1.25 when there is room, so a short pathway fills the sheet in larger type.
  // Below half size the type is too small to read: the page runs onto a second sheet instead.
  var MIN = 0.5, MAX = 1.25;
  function scale(name) {
    var prop = '--lk-k-' + name;
    var sheet = SHEETS[name];
    var room = sheet[1] * SCALE * MM * 0.98;   // in CSS pixels, less 2% for rounding
    root.style.setProperty('--lk-print-width', (sheet[0] * SCALE).toFixed(2) + 'mm');
    function fits(k) {
      root.style.setProperty(prop, String(k));
      return document.body.getBoundingClientRect().height <= room;
    }
    if (fits(MAX)) return MAX;
    if (!fits(MIN)) return MIN;
    var lo = MIN, hi = MAX;
    for (var i = 0; i < 7; i++) {
      var mid = (lo + hi) / 2;
      if (fits(mid)) lo = mid; else hi = mid;
    }
    return Math.floor(lo * 1000) / 1000;
  }

  function fit() {
    address();
    root.style.removeProperty('--lk-k-wide');
    root.style.removeProperty('--lk-k-narrow');
    // Switch the print stylesheet on for the screen while measuring. This goes
    // through the stylesheet object: changing the link's media attribute makes
    // Safari reload the sheet later, so the measurement would miss it.
    var media = link && link.sheet && link.sheet.media;
    if (!media) return;
    var was = media.mediaText;
    var k = {};
    media.mediaText = 'all';
    root.classList.add('lk-measure');
    try {
      // Only if the print layout really is in force: otherwise leave the scale at 1
      if (getComputedStyle(root).getPropertyValue('--lk-print-on').trim() === '1') {
        k.wide = scale('wide');
        k.narrow = scale('narrow');
      }
    } finally {
      root.classList.remove('lk-measure');
      root.style.removeProperty('--lk-print-width');
      root.style.removeProperty('--lk-k-wide');
      root.style.removeProperty('--lk-k-narrow');
      media.mediaText = was;
    }
    if (k.wide) root.style.setProperty('--lk-k-wide', String(k.wide));
    if (k.narrow) root.style.setProperty('--lk-k-narrow', String(k.narrow));
  }

  window.addEventListener('beforeprint', fit);
  window.addEventListener('afterprint', function () {
    root.style.removeProperty('--lk-k-wide');
    root.style.removeProperty('--lk-k-narrow');
  });
  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('[data-lk-print]')) window.print();
  });
})();
