#!/usr/bin/env node
/*
  Checks that the parts every pathway page shares look the same on every pathway page
  (WORKFLOW.md, "One design for every pathway").

  Usage:   node scripts/check-pathway-parts.js
  Needs:   Playwright with Chromium (npm i -g playwright && npx playwright install chromium)

  Each pathway page used to carry its own copy of the styles, and the copies drifted: one
  page had pill tags and "01", another had capitals and "1". The shared styles now live in
  css/pathway.css. This script is the guard. It serves this folder on a free local port,
  opens every page under /pathways/ that has steps, in both themes, at desktop (1280px)
  and phone (390px) widths, in both views, and reads the computed style of each shared
  part: the version label, the title, the opening paragraph, the notice, the section
  heading, the view switch, the print button, the legend, and on steps and tiles the
  number, the title, the kind tag and the card. It fails if a part's type, colour, edge
  or spacing differs from the same part on the first page, if the legend's words or their
  order differ, or if a page is missing a part.

  It compares pages with each other; it does not judge whether the design is good. A
  person still has to look at the pages (WORKFLOW.md, "Every content change is a design change").
*/
const http = require('http'), fs = require('fs'), path = require('path');
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) {
  try { ({ chromium } = require(path.join(require('child_process').execSync('npm root -g').toString().trim(), 'playwright'))); }
  catch (e2) { console.error('Playwright is not installed. Run: npm i -g playwright && npx playwright install chromium'); process.exit(2); }
}
const ROOT = path.resolve(__dirname, '..');
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.woff2': 'font/woff2', '.json': 'application/json', '.xml': 'application/xml', '.ico': 'image/x-icon' };
function fileFor(u) { const p = decodeURIComponent(u.split(/[?#]/)[0]); for (const c of [p, p + '.html', path.join(p, 'index.html')]) { const f = path.join(ROOT, c); if (f.startsWith(ROOT) && fs.existsSync(f) && fs.statSync(f).isFile()) return f; } return null; }

// The pathway pages: every folder under /pathways/ whose page has a list of steps
const PAGES = fs.readdirSync(path.join(ROOT, 'pathways'), { withFileTypes: true })
  .filter(d => d.isDirectory() && fs.existsSync(path.join(ROOT, 'pathways', d.name, 'index.html')))
  .filter(d => /data-pv\b/.test(fs.readFileSync(path.join(ROOT, 'pathways', d.name, 'index.html'), 'utf8')))
  .map(d => d.name).sort();

// part name -> how to find it. The class prefix differs by page (rv-, trb-, foi-); the part is the same.
const PARTS = {
  'version label':        ':is(.rv-status, .trb-status, .foi-status)',
  'page title':           'main h1',
  'opening paragraph':    ':is(.rv-lead, .trb-lead, .foi-lead)',
  'notice':               ':is(.rv-scope, .trb-scope, .foi-scope-inner)',
  'pathway heading':      '#flow-title',
  'view switch label':    '.pv-switch-label',
  'view switch':          '.pv-switch',
  'view switch choice':   '.pv-switch input:not(:checked) + label',
  'view switch chosen':   '.pv-switch input:checked + label',
  'print button':         '.pv-switch-wrap [data-lk-print]',
  'legend':               '[class$="-legend"]',
  'legend item':          '[class$="-legend"] span',
  'legend key':           '[class$="-legend"] i',
  'step number':          'ol[data-pv] > li:not(.s-keystone):not(.s-process) > [class$="step__num"]',
  'keystone step number': 'ol[data-pv] > li.s-keystone > [class$="step__num"]',
  'step card':            'ol[data-pv] > li:not(.s-keystone) > [class$="step__card"]',
  'keystone step card':   'ol[data-pv] > li.s-keystone > [class$="step__card"]',
  'step title':           'ol[data-pv] > li:not(.s-keystone) [class$="step__head"] h3',
  'keystone step title':  'ol[data-pv] > li.s-keystone [class$="step__head"] h3',
  'step icon':            'ol[data-pv] > li [class$="step__head"] svg',
  'step text':            'ol[data-pv] > li [class$="step__text"]',
  'kind tag':             'ol[data-pv] > li [class$="-tag"]',
  'tile':                 '.pv-tile:not(.s-keystone):not(.s-process):not(.is-skipped)',
  'keystone tile':        '.pv-tile.s-keystone',
  'tile number':          '.pv-tile:not(.s-keystone):not(.s-process) .pv-tile__num',
  'tile title':           '.pv-tile:not(.s-keystone) .pv-tile__title',
  'keystone tile title':  '.pv-tile.s-keystone .pv-tile__title',
  'tile text':            '.pv-tile__text',
  'tile kind tag':        '.pv-tile__tag',
};
const PROPS = ['font-family', 'font-size', 'font-weight', 'font-style', 'line-height', 'letter-spacing', 'text-transform', 'color',
  'background-color', 'border-top-width', 'border-top-color', 'border-top-style', 'border-left-width', 'border-left-style', 'border-bottom-width',
  'border-top-left-radius', 'border-bottom-left-radius', 'padding-top', 'padding-right', 'padding-bottom', 'padding-left', 'min-height', 'text-align'];
// In a view where a part is hidden it has no meaningful box; each part is read in the view that shows it.
const VIEW = { steps: n => !/^tile|^keystone tile/.test(n), tiles: n => /^tile|^keystone tile/.test(n) };
// A strand's colour belongs to the strand, not the page: the first matching element may be a different strand on each page.
const BY_STRAND = new Set(['step number', 'tile number', 'tile']);

(async () => {
  const server = http.createServer((req, res) => { const f = fileFor(req.url); if (!f) { res.writeHead(404); return res.end(); } res.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res); });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  const base = 'http://127.0.0.1:' + server.address().port;
  const browser = await chromium.launch();
  const problems = []; let compared = 0;
  for (const theme of ['light', 'dark']) for (const width of [1280, 390]) for (const view of ['steps', 'tiles']) {
    const seen = {};   // part -> { page, sig }
    let legendWords = null;
    for (const pg of PAGES) {
      const ctx = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: 'reduce' });
      await ctx.addInitScript(t => { try { localStorage.setItem('analytics_consent', 'declined'); localStorage.setItem('lightkey-theme', t); } catch (e) {} }, theme);
      const page = await ctx.newPage();
      await page.goto(base + '/pathways/' + pg + '/'); await page.waitForLoadState('networkidle');
      await page.evaluate(t => document.documentElement.setAttribute('data-theme', t), theme);
      await page.evaluate(v => { const r = document.getElementById(v === 'tiles' ? 'pv-v-tiles' : 'pv-v-steps'); if (r) { r.checked = true; r.dispatchEvent(new Event('change', { bubbles: true })); } }, view);
      await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(150);
      const got = await page.evaluate(({ PARTS, PROPS, BY_STRAND }) => {
        const out = {};
        for (const [name, sel] of Object.entries(PARTS)) {
          let els = [...document.querySelectorAll(sel)].filter(e => e.getClientRects().length);
          if (BY_STRAND.includes(name)) { const r = els.filter(e => e.closest('.s-right')); if (r.length) els = r; }
          const el = els[0]; if (!el) { out[name] = null; continue; }
          const cs = getComputedStyle(el); const o = {}; for (const p of PROPS) o[p] = cs.getPropertyValue(p);
          if (o['min-height'] === 'auto') o['min-height'] = '0px';   // a grid item reports auto where a block reports 0px: the same thing
          if (/number|key$/.test(name)) { o.width = cs.width; o.height = cs.height; }
          if (/tag$/.test(name)) { const b = getComputedStyle(el, '::before'); o['key width'] = b.width; o['key height'] = b.height; o['key content'] = b.content; }
          out[name] = o;
        }
        const lg = document.querySelector('[class$="-legend"]');
        out.__legend = lg ? [...lg.querySelectorAll('span')].map(s => s.textContent.trim()) : null;
        out.__nums = [...document.querySelectorAll('ol[data-pv] > li > [class$="step__num"], .pv-tile__num')].filter(e => e.getClientRects().length).map(e => e.textContent.replace(/Step\s*/, '').trim());
        return out;
      }, { PARTS, PROPS, BY_STRAND: [...BY_STRAND] });
      await ctx.close();
      const where = `${pg} (${theme}, ${width}px, ${view})`;
      if (!got.__legend) problems.push(`${where}: no legend`);
      else if (!legendWords) legendWords = { pg, words: got.__legend };
      else if (got.__legend.join('|') !== legendWords.words.join('|')) problems.push(`${where}: legend reads "${got.__legend.join(', ')}" but ${legendWords.pg} reads "${legendWords.words.join(', ')}"`);
      const bad = got.__nums.filter((n, i) => n !== String(i + 1));
      if (bad.length) problems.push(`${where}: step numbers are not plain 1, 2, 3 … (found "${got.__nums.slice(0, 4).join('", "')}")`);
      for (const name of Object.keys(PARTS)) {
        if (!VIEW[view](name)) continue;
        const sig = got[name];
        if (!sig) { if (!/keystone|icon|tile text|step text/.test(name)) problems.push(`${where}: ${name} is missing`); continue; }
        if (!seen[name]) { seen[name] = { pg, sig }; continue; }
        compared++;
        const diff = Object.keys(sig).filter(k => sig[k] !== seen[name].sig[k]);
        if (diff.length) problems.push(`${where}: ${name} differs from ${seen[name].pg}: ` + diff.slice(0, 4).map(k => `${k} ${sig[k]} (there ${seen[name].sig[k]})`).join('; '));
      }
    }
  }
  await browser.close(); server.close();
  if (problems.length) { console.error('Pathway parts differ between pages:\n' + [...new Set(problems)].map(p => '  ' + p).join('\n')); process.exit(1); }
  console.log(`Pathway parts passed: ${Object.keys(PARTS).length} shared parts look the same on ${PAGES.length} pathway pages (${compared} comparisons; light and dark, 1280px and 390px, both views).`);
})();
