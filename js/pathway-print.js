/* LightKey: printing a pathway on one A4 landscape page.
   The print layout lives in /css/pathway-print.css. Just before the browser
   prints, this lays the page out with that stylesheet at the printed width
   and, if it would be taller than one page, scales the page down to fit.
   It also writes the page's address, with the chosen state, into the
   printed header, and makes any [data-lk-print] button print the page. */
(function () {
  'use strict';
  var sheet = document.querySelector('link[href*="pathway-print.css"]');
  var root = document.documentElement;
  var MM = 96 / 25.4;
  var PAGE_HEIGHT = (210 - 2 * 8) * MM;   // A4 landscape inside the 8mm top and bottom margins

  function address() {
    var el = document.querySelector('.lk-print-head__url');
    if (el) el.textContent = location.host + location.pathname + location.search;
  }

  function fit() {
    address();
    root.style.removeProperty('--lk-print-zoom');
    if (!sheet) return;
    var media = sheet.media;
    sheet.media = 'all';
    root.classList.add('lk-measure');
    var height = document.body.getBoundingClientRect().height;
    root.classList.remove('lk-measure');
    sheet.media = media;
    var room = PAGE_HEIGHT - 6;   // a little slack for rounding
    if (height > room) root.style.setProperty('--lk-print-zoom', String(Math.floor(room / height * 1000) / 1000));
  }

  window.addEventListener('beforeprint', fit);
  window.addEventListener('afterprint', function () { root.style.removeProperty('--lk-print-zoom'); });
  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('[data-lk-print]')) window.print();
  });
})();
