/**
 * LightKey — shared component system
 *
 * Injects the header and footer into every page. A page only needs:
 *   <div id="lk-nav"></div>
 *   <div id="lk-footer"></div>
 *   <script src="/js/components.js"></script>
 *
 * Nav links, footer text and the marks are maintained here, in one place.
 * Styles are in /css/style.css.
 */

/* The LightKey mark: a stone archway, its copper keystone with the keyhole cut
   through, warm light inside and the teal threshold you step over. The header uses
   the simple version (no joints or keyhole at 38px), which dark mode recolours by
   class; the dark footer uses the full mark in its dark colours. The gaps between the
   stones are real gaps, so the mark sits on any ground. Source: /new-logos/. */
function lkMark(onDark) {
  if (onDark) return `<svg class="mark" viewBox="6 5 88 88" aria-hidden="true" focusable="false">
    <path d="M29 85V46A21 21 0 0 1 71 46V85Z" fill="#F0C98F"/>
    <path d="M29 82V46A21 21 0 0 1 71 46V82H68V46A18 18 0 0 0 32 46V82Z" fill="#A8916F"/>
    <path d="M18.01 45.2 A32 32 0 0 1 20.9 32.7 L30.79 37.52 A21 21 0 0 0 29.02 45.2ZM21.6 31.26 A32 32 0 0 1 29.67 21.28 L36.45 29.96 A21 21 0 0 0 31.49 36.08ZM30.94 20.3 A32 32 0 0 1 41.75 15.08 L44.32 25.78 A21 21 0 0 0 37.71 28.97ZM58.25 15.08 A32 32 0 0 1 69.06 20.3 L62.29 28.97 A21 21 0 0 0 55.68 25.78ZM70.33 21.28 A32 32 0 0 1 78.4 31.26 L68.51 36.08 A21 21 0 0 0 63.55 29.96ZM79.1 32.7 A32 32 0 0 1 81.99 45.2 L70.98 45.2 A21 21 0 0 0 69.21 37.52ZM18 49.5H29V58.2H18ZM18 59.8H29V70.2H18ZM18 71.8H29V83H18ZM71 49.5H82V58.2H71ZM71 59.8H82V70.2H71ZM71 71.8H82V83H71Z" fill="#C2AE92"/>
    <path d="M16.5 45h14a1 1 0 0 1 1 1v2.5a1 1 0 0 1-1 1h-14a1 1 0 0 1-1-1v-2.5a1 1 0 0 1 1-1zM69.5 45h14a1 1 0 0 1 1 1v2.5a1 1 0 0 1-1 1h-14a1 1 0 0 1-1-1v-2.5a1 1 0 0 1 1-1zM17 82h13a1.5 1.5 0 0 1 1.5 1.5v4a1.5 1.5 0 0 1-1.5 1.5h-13a1.5 1.5 0 0 1-1.5-1.5v-4a1.5 1.5 0 0 1 1.5-1.5zM70 82h13a1.5 1.5 0 0 1 1.5 1.5v4a1.5 1.5 0 0 1-1.5 1.5h-13a1.5 1.5 0 0 1-1.5-1.5v-4a1.5 1.5 0 0 1 1.5-1.5z" fill="#8E7A60"/>
    <path d="M34 85h32a2 2 0 0 1 0 4h-32a2 2 0 0 1 0-4z" fill="#8FC6D3"/>
    <path d="M46.21 28.91 L41.99 9.88 L58.01 9.88 L53.79 28.91ZM48.95 18.88 A2.6 2.6 0 1 1 51.05 18.88 V21.95 A1.05 1.05 0 0 1 48.95 21.95Z" fill="#DCA47C" fill-rule="evenodd"/>
  </svg>`;
  return `<svg class="mark" viewBox="6 5 88 88" aria-hidden="true" focusable="false">
    <path class="lk-m-glow" d="M31 85V46A19 19 0 0 1 69 46V85Z" fill="#F1D4AE"/>
    <path class="lk-m-stone" d="M17 83V46A33 33 0 0 1 83 46V83H69V46A19 19 0 0 0 31 46V83Z" fill="#8B7355"/>
    <path class="lk-m-dark" d="M14.5 83a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2zM68.5 83a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z" fill="#5C4D3A"/>
    <path class="lk-m-teal" d="M37.5 84h25a2.5 2.5 0 0 1 0 5h-25a2.5 2.5 0 0 1 0-5z" fill="#3D7A8A"/>
    <path class="lk-m-key" d="M46.12 31.51 L40.42 10.26 L59.58 10.26 L53.88 31.51Z" fill="#9A5530"/>
  </svg>`;
}

/* The three sites as badges, each on its own ground colour */
const LK_FAMILY = {
  jay: `<svg viewBox="0 0 60 60" aria-hidden="true" focusable="false">
    <circle cx="30" cy="30" r="30" fill="#F6F6F2"/>
    <g transform="translate(30 30) scale(0.98)">
      <rect x="-5.5" y="-21" width="11" height="42" rx="5.5" fill="#2F5DF5"/>
      <rect x="-5.5" y="-21" width="11" height="42" rx="5.5" fill="#FFC933" transform="rotate(60)"/>
      <rect x="-5.5" y="-21" width="11" height="42" rx="5.5" fill="#F9477E" transform="rotate(120)"/>
      <path d="M11 0 L5.5 3.175 L5.5 -3.175 Z M-11 0 L-5.5 3.175 L-5.5 -3.175 Z" fill="#FF7A2F"/>
      <path d="M5.5 9.526 L5.5 3.175 L0 6.351 Z M-5.5 -9.526 L-5.5 -3.175 L0 -6.351 Z" fill="#8B3DEB"/>
      <path d="M-5.5 9.526 L0 6.351 L-5.5 3.175 Z M5.5 -9.526 L0 -6.351 L5.5 -3.175 Z" fill="#1DB86A"/>
      <path d="M5.5 3.175 L0 6.351 L-5.5 3.175 L-5.5 -3.175 L0 -6.351 L5.5 -3.175 Z" fill="#2E1418"/>
    </g>
  </svg>`,
  glasscase: `<svg viewBox="0 0 60 60" aria-hidden="true" focusable="false">
    <circle cx="30" cy="30" r="28.5" fill="#0F1730" stroke="#4A9FD8" stroke-width="3"/>
    <g transform="translate(9 9) scale(0.42)">
      <path d="M6 50 H25" fill="none" stroke="#E8F4F8" stroke-width="9" stroke-linecap="round"/>
      <path d="M34 16 L62 50 L34 50 Z" fill="#E8F4F8"/>
      <path d="M34 50 L62 50 L34 84 Z" fill="#8FB4D6"/>
      <path d="M74.4 41.6 L92.7 29.3" fill="none" stroke="#4A9FD8" stroke-width="8" stroke-linecap="round"/>
      <path d="M77 50 H95" fill="none" stroke="#3ABEF9" stroke-width="8" stroke-linecap="round"/>
      <path d="M74.4 58.4 L92.7 70.7" fill="none" stroke="#F4C430" stroke-width="8" stroke-linecap="round"/>
    </g>
  </svg>`,
  lightkey: `<svg viewBox="0 0 60 60" aria-hidden="true" focusable="false">
    <circle cx="30" cy="30" r="30" fill="#F5F0E8"/>
    <svg x="9" y="8.5" width="42" height="42" viewBox="6 5 88 88">
      <path d="M31 85V46A19 19 0 0 1 69 46V85Z" fill="#F1D4AE"/>
      <path d="M17 83V46A33 33 0 0 1 83 46V83H69V46A19 19 0 0 0 31 46V83Z" fill="#8B7355"/>
      <path d="M14.5 83a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2zM68.5 83a2 2 0 0 1 2-2h13a2 2 0 0 1 2 2v4a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z" fill="#5C4D3A"/>
      <path d="M37.5 84h25a2.5 2.5 0 0 1 0 5h-25a2.5 2.5 0 0 1 0-5z" fill="#3D7A8A"/>
      <path d="M46.12 31.51 L40.42 10.26 L59.58 10.26 L53.88 31.51Z" fill="#9A5530"/>
    </svg>
  </svg>`
};


const LK = {

  nav: `
    <a class="skip-link" href="#main">Skip to content</a>
    <header class="site-header lk-nav" id="top">
      <div class="site-header__inner">
        <a href="/" class="brand" aria-label="LightKey home">
          ${lkMark(false)}
          <span class="brand__name">Light<i>Key</i></span>
        </a>
        <button type="button" class="toggle menu-button" id="lkMenuButton" aria-expanded="false" aria-controls="siteNav">Menu</button>
        <nav class="site-nav" id="siteNav" aria-label="Primary">
          <a href="/foi/" data-nav="foi">Freedom of Information</a>
          <a href="/privacy/" data-nav="privacy">Privacy Rights</a>
          <a href="/pathways/" data-nav="pathways">Pathways</a>
          <a href="/position/" data-nav="position">Position Paper</a>
          <span class="site-nav__rule" aria-hidden="true"></span>
          <a href="https://glasscase.org">GlassCase</a>
        </nav>
        <div class="site-header__tools">
          <button type="button" class="toggle" id="lkReadingToggle"
                  aria-pressed="false"
                  title="Wider line spacing for easier reading">
            <b aria-hidden="true">Aa</b><span class="toggle__label">Relaxed reading</span>
          </button>
          <button type="button" class="toggle" id="lkThemeToggle"
                  aria-pressed="false"
                  title="Switch between the light and dark themes">
            <svg class="toggle__icon" viewBox="0 0 20 20" aria-hidden="true" focusable="false"><path d="M15.6 12.6 A6.8 6.8 0 1 1 7.4 4.4 A5.4 5.4 0 0 0 15.6 12.6 Z" fill="currentColor"/></svg><span class="toggle__label">Dark</span>
          </button>
        </div>
      </div>
    </header>
  `,

  footer: `
    <footer class="site-footer lk-footer" id="contact">
      <div class="stripe" aria-hidden="true"><i></i><i></i><i></i></div>
      <div class="site-footer__inner">
        <div class="site-footer__top">
          <div>
            ${lkMark(true)}
            <p class="site-footer__title">Get in touch</p>
            <a class="site-footer__email" href="mailto:research@glasscase.org">research@glasscase.org</a>
            <p class="site-footer__tagline">LightKey. Making law accessible.</p>
            <p class="site-footer__wcag"><a class="site-footer__wcag-badge" href="https://www.w3.org/WAI/WCAG2AAA-Conformance" title="Explanation of WCAG 2 Level AAA conformance"><img src="/badges/wcag2.2AAA.png" width="88" height="31" alt="Level AAA conformance, W3C Web Content Accessibility Guidelines 2.2"></a><a href="/legal/#conformance">Accessibility statement</a></p>
          </div>
          <nav class="site-footer__cols" aria-label="Footer links">
            <div class="site-footer__col">
              <h2>Site</h2>
              <a href="/">Home</a>
              <a href="/foi/">Freedom of Information</a>
              <a href="/privacy/">Privacy Rights</a>
              <a href="/pathways/">Pathways</a>
              <a href="/position/">Position Paper</a>
            </div>
            <div class="site-footer__col site-footer__col--tall">
              <h2>Pathways</h2>
              <a href="/pathways/making-an-foi-request/">Making an FOI Request</a>
              <a href="/pathways/challenging-an-foi-decision/">Challenging an FOI Decision</a>
              <a href="/pathways/after-a-data-breach/">After a Data Breach</a>
              <a href="/pathways/making-a-privacy-complaint/">Making a Privacy Complaint</a>
              <a href="/pathways/someone-owes-you-money/">Someone Owes You Money or Broke an Agreement</a>
              <a href="/pathways/going-to-a-tribunal/">Going to a Tribunal</a>
            </div>
            <div class="site-footer__col">
              <h2>More</h2>
              <a href="/glossary/">Glossary</a>
              <a href="/corrections/">Corrections</a>
              <a href="/legal/">Use, Privacy &amp; Legal</a>
              <a href="#" data-on-click="resetAnalyticsConsent">Cookie Settings</a>
            </div>
          </nav>
        </div>
        <div class="family">
          <span class="family__label">The three sites</span>
          <a href="https://jayspudvilas.com/">${LK_FAMILY.jay}<span>Jay Spudvilas</span></a>
          <a href="https://glasscase.org/">${LK_FAMILY.glasscase}<span>GlassCase</span></a>
          <a href="/" aria-current="true">${LK_FAMILY.lightkey}<span>LightKey</span></a>
          <a class="site-footer__totop" href="#top">Back to top<svg width="11" height="11" viewBox="0 0 10 10" aria-hidden="true" focusable="false"><path d="M5 9 V1.5 M1.5 5 L5 1.5 L8.5 5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg></a>
        </div>
        <div class="site-footer__bottom">
          <p class="site-footer__copyright">&copy; 2026&ndash;2027 Jay Spudvilas. LightKey is a <a href="https://glasscase.org">GlassCase</a> initiative, built in Australia.</p>
          <p class="site-footer__legal">Information only, not legal advice. GlassCase® is a <a href="https://search.ipaustralia.gov.au/trademarks/search/view/2622499" target="_blank" rel="noopener noreferrer" aria-describedby="new-tab-note" title="Opens in a new tab.">registered trade mark<span class="visually-hidden">: the GlassCase record on IP Australia</span></a> of Jayden Spudvilas-Powell.</p>
        </div>
      </div>
    </footer>
  `
};

function lkStore(key, value) {
  try {
    if (value === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, value);
  } catch (e) { /* storage blocked: preferences just won't persist */ }
  return null;
}

function lkInjectComponents() {
  const navEl    = document.getElementById('lk-nav');
  const menuEl   = document.getElementById('lk-mobile-menu');
  const footerEl = document.getElementById('lk-footer');

  if (navEl)    navEl.outerHTML    = LK.nav;
  if (menuEl)   menuEl.remove();   // the menu now opens inside the header
  if (footerEl) footerEl.outerHTML = LK.footer;

  lkSetActiveNav();
  lkInitMenu();
  lkInitReadingToggle();
  lkInitThemeToggle();
  lkStickyClearance();
}

// A pathway's state picker stays at the top of the window as the page scrolls. Its height,
// in --lk-sticky, keeps a focused link or a jumped-to heading clear of it (WCAG 2.4.12).
// The height changes with Relaxed reading and the window's width, and is 0 when the
// picker does not stick (on phones, for the FOI pathways).
function lkStickyClearance() {
  const bar = document.querySelector('.trb-states, .jx-states');
  if (!bar) return;
  const root = document.documentElement;
  function set() {
    const sticky = getComputedStyle(bar).position === 'sticky';
    root.style.setProperty('--lk-sticky', sticky ? Math.ceil(bar.getBoundingClientRect().height) + 'px' : '0px');
  }
  if (window.ResizeObserver) new ResizeObserver(set).observe(bar);
  window.addEventListener('resize', set);
  set();
}

// Mark where the reader is, in the header and the footer menus (WCAG 2.4.8). The link to
// this page is the current page; the link to the section a page sits in (Pathways, for
// one pathway) is marked as current too, as "true" rather than "page".
function lkSetActiveNav() {
  const here = window.location.pathname.replace(/index\.html$/, '');
  document.querySelectorAll('.site-nav a[href^="/"], .site-footer__col a[href^="/"]').forEach(function(a) {
    const href = a.getAttribute('href');
    if (href === here) a.setAttribute('aria-current', 'page');
    else if (href !== '/' && here.startsWith(href)) a.setAttribute('aria-current', 'true');
  });
}

function lkInitMenu() {
  const btn = document.getElementById('lkMenuButton');
  const nav = document.getElementById('siteNav');
  if (!btn || !nav) return;

  function set(open) {
    nav.classList.toggle('is-open', open);
    btn.setAttribute('aria-expanded', String(open));
    btn.textContent = open ? 'Close' : 'Menu';
  }

  btn.addEventListener('click', function() {
    set(!nav.classList.contains('is-open'));
  });
  document.addEventListener('keydown', function(e) {
    if (e.key !== 'Escape' || !nav.classList.contains('is-open')) return;
    const hadFocus = nav.contains(document.activeElement);
    set(false);
    // Focus would otherwise stay on a link that is now hidden (WCAG 2.4.3)
    if (hadFocus) btn.focus();
  });
}

function lkInitReadingToggle() {
  const btn = document.getElementById('lkReadingToggle');
  if (!btn) return;

  function apply(on) {
    btn.setAttribute('aria-pressed', String(on));
    document.body.classList.toggle('reading-relaxed', on);
    // The <head> of each page sets data-reading before the first paint; this keeps it in step
    if (on) document.documentElement.setAttribute('data-reading', 'relaxed');
    else document.documentElement.removeAttribute('data-reading');
  }

  apply(lkStore('lightkey-reading') === 'relaxed');
  btn.addEventListener('click', function() {
    const on = btn.getAttribute('aria-pressed') !== 'true';
    apply(on);
    lkStore('lightkey-reading', on ? 'relaxed' : 'standard');
  });
}

// The dark theme. The <head> of each page sets data-theme="dark" before the first
// paint when lightkey-theme says so; this mirrors it on the switch, and keeps the
// browser's own colour (theme-color, on phones) in step.
function lkInitThemeToggle() {
  const btn = document.getElementById('lkThemeToggle');
  if (!btn) return;
  const root = document.documentElement;
  const meta = document.querySelector('meta[name="theme-color"]');
  const light = meta ? meta.getAttribute('content') : null;

  function apply(dark) {
    if (dark) root.setAttribute('data-theme', 'dark');
    else root.removeAttribute('data-theme');
    btn.setAttribute('aria-pressed', String(dark));
    if (meta) meta.setAttribute('content', dark ? '#1C1611' : light);
  }

  // Until someone picks a theme, the page follows the device's light or dark setting (the
  // <head> applies it before the first paint) and keeps following it if the setting changes.
  const mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  const saved = lkStore('lightkey-theme');
  apply(saved ? saved === 'dark' : (root.getAttribute('data-theme') === 'dark' || !!(mq && mq.matches)));
  if (mq && mq.addEventListener) mq.addEventListener('change', function(e) { if (!lkStore('lightkey-theme')) apply(e.matches); });
  btn.addEventListener('click', function() {
    const dark = root.getAttribute('data-theme') !== 'dark';
    apply(dark);
    lkStore('lightkey-theme', dark ? 'dark' : 'light');
  });
}

// On every page this script sits at the end of <body>, so the placeholders
// already exist: build the header straight away to avoid a layout jump.
if (document.getElementById('lk-nav') || document.readyState !== 'loading') lkInjectComponents();
else document.addEventListener('DOMContentLoaded', lkInjectComponents);

/* Buttons and links name the function they run in a data-on-click,
   data-on-input or data-on-change attribute. The content security policy
   blocks inline onclick="…" handlers, so one listener here runs them. */
(function () {
  function run(e) {
    var attr = 'data-on-' + e.type;
    var el = e.target && e.target.closest ? e.target.closest('[' + attr + ']') : null;
    if (!el) return;
    var fn = window[el.getAttribute(attr)];
    if (typeof fn !== 'function') return;
    if (e.type === 'click' && el.tagName === 'A') e.preventDefault();
    fn.call(el, el, e);
  }
  /* The 404 page's Go Back button. Without a previous page it goes home. */
  window.goBack = function () { if (history.length > 1) history.back(); else location.href = '/'; };
  ['click', 'input', 'change'].forEach(function (type) {
    document.addEventListener(type, run);
  });
})();

/* Law watch (scripts/law-watch.py). The light is written into the page when it changes. This adds
   when the legislation behind each light was last confirmed, from law-status.json on this site: the
   oldest last reading among that light's own laws, not the day the watch last ran. If any of them
   has not been read for a week, the light turns amber, so a stopped or failing watch never passes
   for green. */
(function () {
  'use strict';
  var box = document.querySelector('.law-watch');
  if (!box) return;
  var DAY = 864e5;
  function words(day) {
    var then = new Date(day + 'T12:00:00');
    var days = Math.round((Date.now() - then.getTime()) / DAY);
    if (isNaN(days)) return null;
    return { days: days, text: days <= 0 ? 'today' : days === 1 ? 'yesterday'
      : then.toLocaleDateString('en-AU', { day: 'numeric', month: 'long' }) };
  }
  function show(status) {
    // No reading to hand (the file is missing or broken, or this is a saved copy): never green. A
    // light that cannot be confirmed says so
    var none = !status || !status.laws;
    var links = box.querySelectorAll('.law-watch__s');
    for (var i = 0; i < links.length; i++) {
      var a = links[i];
      if (/law-watch--red/.test(a.className)) continue;
      if (none) {
        a.className = a.className.replace(/law-watch--[a-z]+/, 'law-watch--unconfirmed');
        a.lastChild.nodeValue = 'We could not load today’s reading of the legislation';
        continue;
      }
      // Keys are separated by spaces, but a key can contain spaces too (South Australian ones name the Act,
      // 'sa:c/a/freedom of information act 1991'), so split only before the next register prefix
      var keys = (a.getAttribute('data-laws') || '').split(/\s+(?=[a-z]+:)/).filter(Boolean);
      if (!keys.length) continue;
      var reads = keys.map(function (k) { return (status.laws[k] || {}).last_read || ''; });
      var day = reads.indexOf('') === -1 ? reads.sort()[0] : '';
      var w = day ? words(day) : null;
      if (!w || w.days > 7) {
        a.className = a.className.replace(/law-watch--[a-z]+/, 'law-watch--unconfirmed');
        a.lastChild.nodeValue = w ? 'We could not confirm the legislation: last confirmed ' + w.text
          : 'We could not confirm the legislation this week';
        continue;
      }
      if (!/law-watch--(ok|from|reviewed)/.test(a.className)) continue;
      var s = a.querySelector('.law-watch__when') || a.appendChild(document.createElement('span'));
      s.className = 'law-watch__when';
      s.textContent = '. Confirmed ' + w.text;
    }
  }
  if (!window.fetch) return show(null);
  fetch('/law-status.json', { cache: 'no-cache' })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(show)
    .catch(function () { show(null); });
})();

/* The light's key on the legal page: amber and red pulse twice each time the key comes into view,
   as they do at the top of a page, so a reader sees what the pulse means. No motion for people who
   ask for less (the CSS keeps the dots still). */
(function () {
  'use strict';
  var key = document.querySelector('.lw-key');
  if (!key || !window.IntersectionObserver) return;
  new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      key.classList.remove('lw-key--play');
      void key.offsetWidth;
      key.classList.add('lw-key--play');
    });
  }, { threshold: 0.6 }).observe(key);
})();

/* Temporary notices (scripts/expire-notices.py): hidden from the day in data-until, Melbourne time.
   The daily Law watch job also takes them out of the page itself. */
(function () {
  'use strict';
  var els = document.querySelectorAll('[data-until]');
  if (!els.length) return;
  var today;
  try { today = new Intl.DateTimeFormat('en-CA', { timeZone: 'Australia/Melbourne', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()); }
  catch (e) { today = new Date().toISOString().slice(0, 10); }
  for (var i = 0; i < els.length; i++) {
    if (today >= els[i].getAttribute('data-until')) els[i].parentNode.removeChild(els[i]);
  }
})();
