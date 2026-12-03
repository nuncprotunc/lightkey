/* LightKey: printing a pathway.
   The print layout and its scale live in /css/pathway-print.css; nothing is
   measured while printing. This script:
   - prints in the light colours, whatever the screen theme: the dark theme is
     turned off from the moment printing starts until it ends;
   - writes the page's lightkey.org address, with the chosen state, into the
     printed header;
   - makes any [data-lk-print] button print the page. On iPhone and iPad it
     opens a ready-made PDF of the chosen pathway instead: their print panel
     captures the web page in ways a page cannot control, but prints a PDF
     exactly. The PDFs are made by scripts/build-print.js. */
(function () {
  'use strict';
  var root = document.documentElement;
  var ua = navigator.userAgent;

  // WebKit (Safari, and every browser on iPhone and iPad) prints a little larger;
  // the stylesheet evens this out under .lk-webkit
  var webkit = /AppleWebKit/.test(ua) && !/(Chrome|Chromium|Edg|OPR|SamsungBrowser)\//.test(ua);
  if (webkit) root.classList.add('lk-webkit');
  var ios = /iP(hone|ad|od)/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);

  // Paper is always light. The theme comes back when printing ends.
  var darkWas = false;
  function light() {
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
    var file = ios && pdf();
    if (file) { location.href = file; return; }
    light();
    address();
    window.print();
  });

  // On iPhone and iPad the button says what it does
  if (ios) {
    document.querySelectorAll('[data-lk-print]').forEach(function (b) {
      b.textContent = 'Open a printable PDF';
    });
  }
})();
