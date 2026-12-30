/* LightKey: printing a pathway.
   The print layout and its scale live in /css/pathway-print.css; nothing is
   measured while printing. This script:
   - leaves the screen alone while a page prints. Paper is light because the
     stylesheets say so (the dark theme is kept to the screen in style.css, and
     pathway-print.css puts the light colours back), so the page behind the
     print dialog keeps the theme the reader chose. Only Safari, and every
     browser on iPhone and iPad, still has the dark theme turned off from the
     moment printing starts until it ends: an iPhone has printed dark grounds
     under print-coloured text, and it captures the page in ways a stylesheet
     cannot control;
   - writes the page's lightkey.org address, with the chosen state, into the
     printed header;
   - makes any [data-lk-print] button print the page. In Safari (Mac, iPhone
     and iPad) it opens a ready-made PDF of the chosen pathway instead: Safari
     ignores some of the print rules (it can split a card, or part the
     "Agreed?" box from its step) and an iPhone captures the page in ways a page
     cannot control, but a PDF prints exactly. The PDFs are made, and checked,
     by scripts/build-print.js. */
(function () {
  'use strict';
  var root = document.documentElement;
  var ua = navigator.userAgent;

  // WebKit (Safari, and every browser on iPhone and iPad) prints a little larger;
  // the stylesheet evens this out under .lk-webkit
  var webkit = /AppleWebKit/.test(ua) && !/(Chrome|Chromium|Edg|OPR|SamsungBrowser)\//.test(ua);
  if (webkit) root.classList.add('lk-webkit');

  // Paper is always light. Everywhere but WebKit the stylesheets see to that and the screen is
  // not touched (until 30 December 2026 the theme was switched off here in every browser, so the
  // page behind the print dialog turned light). In WebKit the theme comes back when printing ends.
  var darkWas = false;
  function light() {
    if (!webkit) return;
    if (root.getAttribute('data-theme') === 'dark') { darkWas = true; root.removeAttribute('data-theme'); }
  }
  function back() {
    if (darkWas) { root.setAttribute('data-theme', 'dark'); darkWas = false; }
  }

  // The page's printed address, with the chosen state
  var state = function () {
    var r = document.querySelector('input[name="trb-state"]:checked, input[name="jx"]:checked');
    return r ? r.value : '';
  };
  function address() {
    var el = document.querySelector('.lk-print-head__url');
    if (!el) return;
    var canon = document.querySelector('link[rel="canonical"]');
    var base = (canon ? canon.href : 'https://lightkey.org' + location.pathname).replace(/^https?:\/\//, '');
    var s = state();
    el.textContent = s ? base + '?s=' + s : base;
  }

  // The ready-made PDF of what is chosen now: /print/<pathway>/<state>[-<topic>].pdf
  function pdf() {
    var page = location.pathname.replace(/^\/pathways\/|\/$/g, '');
    var s = state();
    // A pathway with nothing to choose has a single PDF
    if (page && document.querySelector('main[data-print-one]')) return '/print/' + page + '/all.pdf';
    if (!page || !s) return '';
    var topic = document.querySelector('input[name="trb-case"]:checked');
    return '/print/' + page + '/' + s + (topic ? '-' + topic.value : '') + '.pdf';
  }

  address();
  document.addEventListener('change', address);
  window.addEventListener('beforeprint', function () { light(); address(); });
  window.addEventListener('afterprint', back);
  if (window.matchMedia) {
    var printing = window.matchMedia('print');
    var onChange = function (e) { if (e.matches) light(); else back(); };
    if (printing.addEventListener) printing.addEventListener('change', onChange);
    else if (printing.addListener) printing.addListener(onChange);
  }

  document.addEventListener('click', function (e) {
    if (!(e.target.closest && e.target.closest('[data-lk-print]'))) return;
    var file = webkit && pdf();
    if (file) { location.href = file; return; }
    light();
    address();
    window.print();
  });

  // In Safari the button says what it does
  if (webkit) {
    document.querySelectorAll('[data-lk-print]').forEach(function (b) {
      b.textContent = 'Open a printable PDF';
    });
  }
})();
