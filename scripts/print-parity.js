#!/usr/bin/env node
/* Does the reader see what the register relies on, on the screen and on the printed sheet?

     node scripts/print-parity.js           every guide, every place and every kind of case
     node scripts/print-parity.js foi       only the guides whose address holds "foi"
     node scripts/print-parity.js --pdf     also reads the finished PDFs in print/ (needs pdftotext)

   For every rule in rules.json, the words the register relies on must be visible once a reader has made
   that choice, with every "Show" opened, and again when that choice is printed. Someone with only the
   paper has nothing else. If a sheet leaves some out on purpose, the rule's 'used' entry says why, in
   'print'. Each kind of case is looked at on its own: words on the renting sheet do not make up for words
   missing from the guardianship sheet. If words belong to one kind of case, 'used' names it in 'topic'.
   It was written on 28 December 2026, after a review found that South Australia's FOI sheet had lost the
   agency's conditions for adding time. All nine sheets had also lost the time limits for a review.
   A second review the same day found that it added all the kinds of case together. A third got an
   instruction past every check by hiding it, so it reads the screen as well.
   With --pdf, a sheet that has no PDF fails, and so does a PDF that gives a time or money limit the sheet does not
   (or the other way round): a PDF built before the page changed still says the old thing. The same goes for words
   about more time (late, longer, extend, extension, out of time), which carry no number. A PDF in print/ that no
   choice on a page makes also fails, so every finished PDF is read. That is 92 on 31 December 2026: 91 choices and
   the one sheet of After a Data Breach.
   It needs Playwright, like build-print.js. GitHub runs it on every pull request, on the page and its print
   form. The finished PDFs are made from the same form, and are read with --pdf before a release. */
'use strict';
const fs = require('fs'), path = require('path');
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) {                  // installed for the whole computer
  ({ chromium } = require(path.join(require('child_process').execSync('npm root -g').toString().trim(), 'playwright')));
}
const root = process.env.LK_ROOT || path.join(__dirname, '..');     // LK_ROOT: a copy to test against (scripts/test-print-parity.js)
const origin = 'https://lightkey.org';          // served from this folder, nothing is fetched
const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json' };
const STATES = ['vic', 'nsw', 'qld', 'wa', 'sa', 'tas', 'act', 'nt'], ALL = ['cth', ...STATES];
const TOPICS = ['general', 'renting', 'money', 'guardianship', 'government', 'discrimination', 'privacy'];
// Cases that never reach the state's tribunal: the page hides the tribunal's steps, on screen and on paper.
// scripts/check-tribunal-cases.js has the same list, and checks what these people see instead
const NO_TRIBUNAL = ['tas renting', 'sa privacy', 'tas privacy', 'act privacy'];
const GUIDES = {
  'going-to-a-tribunal': STATES.flatMap(s => TOPICS.map(c => ({ place: s, topic: c, pick: [`#st-${s}`, `#c-${c}`] }))),
  'making-an-foi-request': ALL.map(j => ({ place: j, pick: [`#jx-${j}`] })),
  'challenging-an-foi-decision': ALL.map(j => ({ place: j, pick: [`#jx-${j}`] })),
  'making-a-privacy-complaint': ALL.map(j => ({ place: j, pick: [`#jx-${j}`] })),
  'someone-owes-you-money': STATES.map(j => ({ place: j, pick: [`#jx-${j}`] })),
  // One sheet for everyone: the guide has no choice to make, and its PDF is print/after-a-data-breach/all.pdf.
  'after-a-data-breach': [{ place: 'all', file: 'all', any: true, pick: [] }],
};
// Words about getting more time. A sentence about more time has no number in it, so the comparison of limits cannot
// see it change. Each place one of these words stands on the sheet must stand in the PDF with the same words around
// it, and the other way round.
const MORE_TIME = /more time|extra time|extend\w*|extension\w*|\blate\b|\blonger\b|out of time|further (?:time|period)|flexib\w*|not fatal|leeway/g;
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
  let rules;
  try { rules = JSON.parse(fs.readFileSync(path.join(root, 'rules.json'), 'utf8')).rules; if (!rules || !Object.keys(rules).length) throw new Error('it holds no rules'); }
  catch (e) { console.log(`rules.json cannot be read: ${e.message}\nNothing was checked.`); process.exit(1); }
  if (process.argv.includes('--pdf')) try { require('child_process').execFileSync('pdftotext', ['-v'], { stdio: 'ignore' }); }
    catch (e) { console.log('pdftotext is not installed, so no PDF can be read.\nNothing was checked.'); process.exit(1); }
  const limitsIn = t => new Set((t.replace(/\u00ad/g, '').match(/\$\d[\d,]*(?:\.\d+)?|\b\d+\s+(?:business\s+|working\s+|calendar\s+)?(?:days?|weeks?|months?|years?)\b/gi) || []).map(x => x.replace(/\s+/g, ' ').replace(/,$/, '').toLowerCase()));
  const odd = [];
  const args = process.argv.slice(2), pdf = args.includes('--pdf'), want = args.find(a => !a.startsWith('--')) || '';
  const squash = t => norm(t).replace(/[\s\u2010-\u2015-]/g, '');     // a PDF breaks lines and words where it likes
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await ctx.route('**/*', async route => {
    const u = new URL(route.request().url());
    if (u.origin !== origin) return route.abort();
    const f = path.join(root, u.pathname, u.pathname.endsWith('/') ? 'index.html' : '');
    try { await route.fulfill({ body: fs.readFileSync(f), contentType: types[path.extname(f)] || 'application/octet-stream' }); }
    catch { await route.fulfill({ status: 404, body: '' }); }
  });
  await ctx.addInitScript(() => { localStorage.setItem('analytics_consent', 'declined:2026-12-03'); sessionStorage.setItem('lk-pathway-view', 'steps'); });
  let sheets = 0; const seen = new Map(), files = new Set();     // place, kind of case and phrase -> could the reader see it?
  const look = async (p, c) => {        // what a reader sees once they have made this choice, on the screen and on paper
    await p.emulateMedia({ media: 'screen' });
    for (const id of c.pick) await p.locator(id).check({ force: true });
    await p.evaluate(() => document.querySelectorAll('details').forEach(d => { d.dataset.was = d.open; d.open = true; }));
    const screen = norm(await p.evaluate(visible));
    await p.evaluate(() => document.querySelectorAll('details').forEach(d => { d.open = d.dataset.was === 'true'; delete d.dataset.was; }));
    await p.emulateMedia({ media: 'print' });
    return { 'NOT ON THE SCREEN': screen, 'NOT ON THE SHEET': norm(await p.evaluate(visible)) };
  };
  for (const [guide, choices] of Object.entries(GUIDES)) {
    if (!guide.includes(want)) continue;
    const p = await ctx.newPage();
    await p.goto(`${origin}/pathways/${guide}/`);
    for (const c of choices) {
      const views = await look(p, c); sheets++;
      const file = path.join(root, 'print', guide, `${c.file || c.place + (c.topic ? '-' + c.topic : '')}.pdf`);
      if (pdf) {
        if (!fs.existsSync(file)) odd.push(`NO PDF | ${guide} | ${c.place}${c.topic ? ' ' + c.topic : ''} | ${path.relative(root, file)} is missing, so nobody checked it`);
        else {
          files.add(file); const raw = require('child_process').execFileSync('pdftotext', ['-raw', file, '-'], { maxBuffer: 1 << 26 }).toString();
          views['NOT IN THE PDF'] = squash(raw);
          await p.emulateMedia({ media: 'print' }); const printed = await p.evaluate(visible), sheet = limitsIn(printed), paper = limitsIn(raw);
          const near = t => {        // each mention with the words around it, kept inside its own sentence
            const n = norm(t);
            return [...n.matchAll(MORE_TIME)].map(m => {
              let a = Math.max(0, m.index - 30), b = Math.min(n.length, m.index + m[0].length + 30);
              const before = n.slice(a, m.index), cut = Math.max(before.lastIndexOf('. '), before.lastIndexOf('? '), before.lastIndexOf('! '));
              if (cut >= 0) a += cut + 2;
              const end = n.slice(m.index + m[0].length, b).search(/[.?!](?: |$)/);
              if (end >= 0) b = m.index + m[0].length + end + 1;
              // A number ends the window too: a step's number is drawn one way on the page and another in the PDF,
              // and the limits themselves are compared above
              const lead = [...n.slice(a, m.index).matchAll(/\d+\S*\s/g)].pop(), tail = n.slice(m.index + m[0].length, b).search(/\s\d/);
              if (lead) a += lead.index + lead[0].length;
              if (tail >= 0) b = m.index + m[0].length + tail;
              return n.slice(a, b);
            });
          };
          const onSheet = squash(printed), onPaper = squash(raw), label = `${guide} | ${c.place}${c.topic ? ' ' + c.topic : ''}`;
          for (const w of new Set(near(printed))) if (!onPaper.includes(squash(w))) odd.push(`MORE TIME, MISSING FROM THE PDF | ${label} | the page's print form says "...${w}...", and the PDF does not. Rebuild the PDF`);
          for (const w of new Set(near(raw))) if (!onSheet.includes(squash(w))) odd.push(`MORE TIME, ONLY IN THE PDF | ${label} | the PDF says "...${w}...", and the page's print form does not. Rebuild the PDF`);
          for (const x of paper) if (!sheet.has(x)) odd.push(`ONLY IN THE PDF | ${guide} | ${c.place}${c.topic ? ' ' + c.topic : ''} | the PDF gives ${x}, and the page's print form does not. Rebuild the PDF`);
          for (const x of sheet) if (!paper.has(x)) odd.push(`MISSING FROM THE PDF | ${guide} | ${c.place}${c.topic ? ' ' + c.topic : ''} | the page's print form gives ${x}, and the PDF does not. Rebuild the PDF`);
        }
      }
      for (const [id, r] of Object.entries(rules)) for (const u of r.used || []) {
        const at = u.place || r.place;
        // Words for everyone must be on every place's sheet. With no step they are notes on past versions,
        // which do not print, unless 'print' is true
        const everyone = at === 'all' && (u.step || u.print === true);
        if (u.page !== `pathways/${guide}/index.html` || (!c.any && at !== c.place && at !== 'all')) continue;
        if (c.topic && u.topic !== c.topic && (u.topic || NO_TRIBUNAL.includes(`${c.place} ${c.topic}`))) continue;
        for (const s of [...(u.says || []), ...(u.card || []), ...(u.part || [])]) for (const [view, text] of Object.entries(views)) {
          if (view !== 'NOT ON THE SCREEN' && (typeof u.print === 'string' || (at === 'all' && !everyone))) continue;
          seen.set(`${view} | ${id} | ${guide} | ${c.place}${c.topic ? ' ' + c.topic : ''} | ${s}`, text.includes(view === 'NOT IN THE PDF' ? squash(s) : norm(s)));
        }
      }
    }
    await p.close();
  }
  if (pdf) {      // every PDF in print/ must have been read: a file no choice makes is a file nobody checked
    const dir = path.join(root, 'print');
    const walk = d => !fs.existsSync(d) ? [] : fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(path.join(d, e.name)) : /\.pdf$/i.test(e.name) ? [path.join(d, e.name)] : []);
    for (const f of walk(dir)) {
      if (want && !path.relative(dir, f).split(path.sep)[0].includes(want)) continue;
      if (!files.has(f)) odd.push(`PDF NOBODY CHECKED | ${path.relative(root, f)} | no choice on a page makes this file, so the comparison never read it. Add its guide to the check, or take the file out`);
    }
  }
  const lost = [...seen].filter(([, ok]) => !ok).map(([k]) => k).concat(odd);
  // It hides one line on purpose, with a style that no other check reads, to show that it would notice
  const p = await ctx.newPage(), line = "you can't ask qcat to reopen the same decision", qld = { pick: ['#st-qld', '#c-guardianship'] };
  await p.goto(`${origin}/pathways/going-to-a-tribunal/`);
  const before = Object.values(await look(p, qld)).filter(t => t.includes(line)).length;
  await p.addStyleTag({ content: ':root:has(#c-guardianship:checked) .trb-after li:last-child { display: none !important; }' });
  const after = Object.values(await look(p, qld)).filter(t => t.includes(line)).length;
  if (before !== 2 || after !== 0) lost.push(`The check hid a line on purpose and did not notice, so it proves nothing (seen ${before} times before and ${after} after)`);
  await browser.close();
  for (const k of lost) console.log(k);
  const of = v => [...seen.keys()].filter(k => k.startsWith(v)).length;
  console.log(`${sheets} choices, on the screen and on paper${pdf ? `, and ${files.size} finished PDFs` : ''}. Words the register relies on, looked for ${of('NOT ON THE SCREEN')} times on the screen and ${of('NOT ON THE SHEET')} times on the sheets${pdf ? `, and ${of('NOT IN THE PDF')} times in the PDFs` : ''}. Missing: ${lost.length}.`);
  process.exit(lost.length ? 1 : 0);
})();
