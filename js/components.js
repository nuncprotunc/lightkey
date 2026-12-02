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

/* The LightKey mark: an arch, its keystone, and the threshold you step over.
   On the dark footer it switches to the light versions of the same colours. */
function lkMark(onDark) {
  const arch = onDark ? '#F5F0E8' : '#5C4D3A';
  const keystone = onDark ? '#C4956A' : '#9A5530';
  const threshold = onDark ? '#9ECFDA' : '#3D7A8A';
  const keyhole = onDark ? '#2A2118' : '#F5F0E8';
  return `<svg class="mark" viewBox="0 0 100 100" aria-hidden="true" focusable="false">
    <path d="M22 86 V50 Q22 20 50 20 Q78 20 78 50 V86" fill="none" stroke="${arch}" stroke-width="9"/>
    <path d="M39.5 25 L42.5 8 H57.5 L60.5 25 Z" fill="${keystone}"/>
    <circle cx="50" cy="14.4" r="2.5" fill="${keyhole}"/>
    <path d="M50 14.4 V20.5" fill="none" stroke="${keyhole}" stroke-width="2" stroke-linecap="round"/>
    <path d="M35 76 H65" fill="none" stroke="${threshold}" stroke-width="6" stroke-linecap="round"/>
    <path d="M12 88 H88" fill="none" stroke="${arch}" stroke-width="7" stroke-linecap="round"/>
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
    <g transform="translate(10.5 8.5) scale(0.39)">
      <path d="M22 86 V50 Q22 20 50 20 Q78 20 78 50 V86" fill="none" stroke="#5C4D3A" stroke-width="9"/>
      <path d="M39.5 25 L42.5 8 H57.5 L60.5 25 Z" fill="#9A5530"/>
      <path d="M35 76 H65" fill="none" stroke="#3D7A8A" stroke-width="6" stroke-linecap="round"/>
      <path d="M12 88 H88" fill="none" stroke="#5C4D3A" stroke-width="7" stroke-linecap="round"/>
    </g>
  </svg>`
};

const LK_EXT_ICON = '<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true" focusable="false"><path d="M2 8 L8 2 M3.5 2 H8 V6.5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>';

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
          <a href="/position/" data-nav="position">Position Paper</a>
          <a href="/pathways/" data-nav="pathways">Pathways</a>
          <span class="site-nav__soon">Guides <span class="soon">Building</span></span>
          <span class="site-nav__soon">About <span class="soon">Building</span></span>
          <span class="site-nav__rule" aria-hidden="true"></span>
          <a class="ext" href="https://glasscase.org">GlassCase${LK_EXT_ICON}</a>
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
          <nav class="site-footer__cols" aria-label="Site and project links">
            <div class="site-footer__col">
              <h2>Site</h2>
              <a href="/">Home</a>
              <a href="/pathways/">Pathways</a>
              <a href="/position/">Position Paper</a>
              <a href="/glossary/">Glossary</a>
              <a href="/legal/">Use, Privacy &amp; Legal</a>
              <a href="#" onclick="if(typeof resetAnalyticsConsent==='function')resetAnalyticsConsent();return false;">Cookie Settings</a>
            </div>
            <div class="site-footer__col">
              <h2>Pathways</h2>
              <a href="/pathways/making-an-foi-request/">Making an FOI Request</a>
              <a href="/pathways/challenging-an-foi-decision/">Challenging an FOI Decision</a>
              <a href="/pathways/going-to-a-tribunal/">Going to a Tribunal</a>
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
          <p class="site-footer__copyright">&copy; 2026 LightKey. A <a href="https://glasscase.org">GlassCase</a> initiative.</p>
          <p>Led by Jay Spudvilas. Built in Australia. Made for everyone who believes fairness should be visible.</p>
          <p>Information only, not legal advice. See <a href="/legal/">Use, Privacy &amp; Legal</a> for full terms.</p>
          <p>GlassCase® is a <a href="https://search.ipaustralia.gov.au/trademarks/search/view/2622499">registered trade mark<span class="visually-hidden">: the GlassCase record on IP Australia</span></a> of Jayden Spudvilas-Powell.</p>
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

  apply(root.getAttribute('data-theme') === 'dark' || lkStore('lightkey-theme') === 'dark');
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
