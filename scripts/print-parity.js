#!/usr/bin/env node
/* Does the printed sheet carry what the page tells the reader? Someone with only the paper has nothing else.

     node scripts/print-parity.js           every guide, every place and every kind of case
     node scripts/print-parity.js foi       only the guides whose address holds "foi"

   For every rule in rules.json, the words the register relies on must be visible when that choice is
   printed. If a sheet leaves some out on purpose, the rule's 'used' entry says why, in 'print'.
   It was written on 28 December 2026, after a review found that South Australia's FOI sheet had lost the
   agency's conditions for adding time. All nine sheets had also lost the time limits for a review.
   It needs Playwright, like build-print.js. GitHub runs it on every pull request. It reads the page in its
   print form, not the finished PDFs: build-print.js makes those from the same form. */
'use strict';
const fs = require('fs'), path = require('path');
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) {                  // installed for the whole computer
  ({ chromium } = require(path.join(require('child_process').execSync('npm root -g').toString().trim(), 'playwright')));
}
const root = path.join(__dirname, '..');
const origin = 'https://lightkey.org';          // served from this folder, nothing is fetched
const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json' };
const STATES = ['vic', 'nsw', 'qld', 'wa', 'sa', 'tas', 'act', 'nt'], ALL = ['cth', ...STATES];
const TOPICS = ['general', 'renting', 'money', 'guardianship', 'government', 'discrimination', 'privacy'];
const GUIDES = {
  'going-to-a-tribunal': STATES.flatMap(s => TOPICS.map(c => ({ place: s, topic: c, pick: [`#st-${s}`, `#c-${c}`] }))),
  'making-an-foi-request': ALL.map(j => ({ place: j, pick: [`#jx-${j}`] })),
  'challenging-an-foi-decision': ALL.map(j => ({ place: j, pick: [`#jx-${j}`] })),
  'making-a-privacy-complaint': ALL.map(j => ({ place: j, pick: [`#jx-${j}`] })),
  'someone-owes-you-money': STATES.map(j => ({ place: j, pick: [`#jx-${j}`] })),
};
const norm = s => s.replace(/\u00ad/g, '').replace(/[\u2019\u2018]/g, "'").replace(/[\s\u00a0]+/g, ' ').replace(/ ([.,;:?!)])/g, '$1').trim().toLowerCase();
const visible = () => {
  const out = [], walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walk.nextNode());) {
    const e = n.parentElement;
    if (!e || /^(SCRIPT|STYLE|NOSCRIPT)$/.test(e.tagName) || !e.checkVisibility({ visibilityProperty: true })) continue;
    out.push(n.textContent, /^(P|LI|DIV|DT|DD|H[1-6])$/.test(e.tagName) ? ' ' : '');
  }
  return out.join('');
};
(async () => {
  const rules = JSON.parse(fs.readFileSync(path.join(root, 'rules.json'), 'utf8')).rules;
  const want = process.argv[2] || '';
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await ctx.route('**/*', async route => {
    const u = new URL(route.request().url());
    if (u.origin !== origin) return route.abort();
    const f = path.join(root, u.pathname, u.pathname.endsWith('/') ? 'index.html' : '');
    try { await route.fulfill({ body: fs.readFileSync(f), contentType: types[path.extname(f)] || 'application/octet-stream' }); }
    catch { await route.fulfill({ status: 404, body: '' }); }
  });
  await ctx.addInitScript(() => localStorage.setItem('analytics_consent', 'declined:2026-12-03'));
  let sheets = 0, checked = 0; const seen = new Map();     // phrase -> was it on any sheet for that place?
  for (const [guide, choices] of Object.entries(GUIDES)) {
    if (!guide.includes(want)) continue;
    const p = await ctx.newPage();
    await p.goto(`${origin}/pathways/${guide}/`);
    for (const c of choices) {
      await p.emulateMedia({ media: 'screen' });
      for (const id of c.pick) await p.locator(id).check({ force: true });
      await p.emulateMedia({ media: 'print' });
      const text = norm(await p.evaluate(visible)); sheets++;
      for (const [id, r] of Object.entries(rules)) for (const u of r.used || []) {
        const at = u.place || r.place;
        // Words for everyone must be on every place's sheet. With no step they are notes on past versions,
        // which do not print, unless 'print' is true
        const everyone = at === 'all' && (u.step || u.print === true);
        if (u.page !== `pathways/${guide}/index.html` || (at !== c.place && !everyone) || typeof u.print === 'string') continue;
        if (u.topic && c.topic && u.topic !== c.topic) continue;
        for (const s of [...(u.says || []), ...(u.card || []), ...(u.part || [])]) {
          const k = `${id} | ${guide} | ${c.place} | ${s}`; checked++;
          seen.set(k, seen.get(k) || text.includes(norm(s)));
        }
      }
    }
    await p.close();
  }
  await browser.close();
  const lost = [...seen].filter(([, ok]) => !ok).map(([k]) => k);
  for (const k of lost) console.log('NOT ON THE SHEET', k);
  console.log(`${sheets} sheets read. ${seen.size} phrases from the register, ${lost.length} not on any sheet for their place.`);
  process.exit(lost.length ? 1 : 0);
})();
