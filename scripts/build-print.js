#!/usr/bin/env node
/* Builds how each pathway prints, for every state and kind of case:

   1. The scale. At scale 1 the smallest text is 7.5pt, and no text goes below
      8pt. If the pathway fits one sheet with its smallest text at 8pt or
      more, it prints on one sheet at the largest scale that fits (up to
      1.25). If not, it takes the fewest sheets that hold it at 8pt (two, for
      almost every pathway) and fills them, at the largest scale that fits
      (up to 1.6). Each scale is measured by printing to PDF in
      Chromium on A4 and US Letter, with this stylesheet's margins and with
      half-inch margins. The scales go into the print-scale block of
      css/pathway-print.css: --lk-k-wide for landscape, --lk-k-narrow for
      portrait, and --lk-k-rows for landscape in Safari, which keeps the steps
      one to a row.

   2. The PDFs. A portrait A4 PDF of each pathway, state and kind of case, in
      print/<pathway>/<state>[-<topic>].pdf. iPhone and iPad open these from
      the page's print button.

   Run after changing a pathway's text:  node scripts/build-print.js
   Check without writing anything:       node scripts/build-print.js --check
   Rebuild only some choices:            node scripts/build-print.js --only=vic-renting
   It takes several minutes and does not contact LightKey or any other site. */
const fs = require('node:fs/promises');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
let playwright;
try {
  playwright = require('playwright');
} catch {
  playwright = require(path.join(execFileSync('npm', ['root', '-g'], { encoding: 'utf8' }).trim(), 'playwright'));
}
const root = path.resolve(__dirname, '..');
const origin = 'https://lightkey.test';
const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'application/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png', '.json': 'application/json' };
const sheet = path.join(root, 'css/pathway-print.css');
const START = '/* print-scale:start */', END = '/* print-scale:end */';

const SMALLEST = 8;        // no text on paper below 8pt
const MAX_ONE = 1.25, MAX_MORE = 1.6, SAFETY = 0.02;
// Each scale has to work on A4 and US Letter, with this stylesheet's margins
// and with half-inch margins, and on the smaller of the two papers. Wider
// paper is not always safer: the steps wrap differently.
const papers = (w, h) => [
  [w.a4, h.a4, '8mm 10mm'], [w.letter, h.letter, '8mm 10mm'],
  [w.a4, h.a4, '12.7mm'], [w.letter, h.letter, '12.7mm'],
  [Math.min(w.a4, w.letter), Math.min(h.a4, h.letter), '12.7mm'],
].map(([x, y, m]) => `@page { size: ${x}mm ${y}mm !important; margin: ${m} !important; }`);
const SHAPES = {
  wide: papers({ a4: 297, letter: 279.4 }, { a4: 210, letter: 215.9 }),
  narrow: papers({ a4: 210, letter: 215.9 }, { a4: 297, letter: 279.4 }),
};
SHAPES.rows = SHAPES.wide;   // landscape, with the steps one to a row, as Safari prints them

const STATES = ['vic', 'nsw', 'qld', 'wa', 'sa', 'tas', 'act', 'nt'];
const TOPICS = ['general', 'renting', 'money', 'guardianship', 'government', 'discrimination'];
const JX = ['cth', ...STATES];
const PAGES = [
  { path: 'going-to-a-tribunal', scope: 'main.trb', rows: true,
    choices: STATES.flatMap(s => TOPICS.map(c => ({ file: `${s}-${c}`, pick: [`#st-${s}`, `#c-${c}`], css: `:has(#st-${s}:checked):has(#c-${c}:checked)` }))) },
  { path: 'making-an-foi-request', scope: 'main.jx:not(.rv)',
    choices: JX.map(j => ({ file: j, pick: [`#jx-${j}`], css: `:has(#jx-${j}:checked)` })) },
  { path: 'challenging-an-foi-decision', scope: 'main.rv',
    choices: JX.map(j => ({ file: j, pick: [`#jx-${j}`], css: `:has(#jx-${j}:checked)` })) },
];

const norm = pdf => pdf.toString('latin1').replace(/\/(CreationDate|ModDate)\s*\(D:[^)]*\)/g, '').replace(/\/ID\s*\[\s*<[0-9A-Fa-f]*>\s*<[0-9A-Fa-f]*>\s*\]/g, '');
const count = pdf => (pdf.toString('latin1').match(/\/Type\s*\/Page(?![s\w])/g) || []).length;

async function open(ctx, page, choice) {
  const p = await ctx.newPage();
  await p.goto(`${origin}/pathways/${page.path}/`);
  for (const id of choice.pick) await p.locator(id).check({ force: true });
  await p.emulateMedia({ media: 'print' });
  return p;
}

const setScale = (p, k) => p.evaluate(k => {
  for (const v of ['--lk-k-wide', '--lk-k-narrow', '--lk-k-rows']) document.documentElement.style.setProperty(v, k);
}, String(k));

// The most sheets the pathway takes at scale k, across the papers for this shape
async function sheets(p, shape, k) {
  await setScale(p, k);
  let most = 0;
  for (const paper of SHAPES[shape]) {
    await p.evaluate(css => {
      const el = document.getElementById('lk-paper') || document.head.appendChild(Object.assign(document.createElement('style'), { id: 'lk-paper' }));
      el.textContent = css;
    }, paper);
    most = Math.max(most, count(await p.pdf({ preferCSSPageSize: true, printBackground: true })));
  }
  return most;
}

// The largest scale in [lo, hi] that prints on at most n sheets (lo does)
async function largest(p, shape, n, lo, hi) {
  if (await sheets(p, shape, hi) <= n) return hi;
  for (let i = 0; i < 7; i++) {
    const mid = (lo + hi) / 2;
    if (await sheets(p, shape, mid) <= n) lo = mid; else hi = mid;
  }
  return lo;
}

// The smallest text on the sheet, in points, at the scale now set
const smallest = p => p.evaluate(() => {
  let min = Infinity;
  const shown = el => { const r = el.getBoundingClientRect(); return r.width > 2 && r.height > 2 && getComputedStyle(el).visibility !== 'hidden'; };
  for (const el of document.body.querySelectorAll('*')) {
    if (!shown(el)) continue;
    if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) min = Math.min(min, parseFloat(getComputedStyle(el).fontSize));
    const after = getComputedStyle(el, '::after');
    if (!/^(none|normal)$/.test(after.content) && /[A-Za-z]{2}/.test(after.content)) min = Math.min(min, parseFloat(after.fontSize));
  }
  return Math.round(min * 0.75 * 100) / 100;
});

async function measure(ctx, page, choice, shape) {
  const p = await open(ctx, page, choice);
  if (shape === 'rows') await p.evaluate(() => document.documentElement.classList.add('lk-rows'));
  await setScale(p, 1);
  const floor = SMALLEST / await smallest(p);   // the scale at which the smallest text is 8pt
  // The fewest sheets it takes with no text under 8pt, then the largest scale that fills them
  const n = await sheets(p, shape, floor + SAFETY);
  let k = await largest(p, shape, n, floor + SAFETY, n === 1 ? MAX_ONE : MAX_MORE) - SAFETY;
  k = Math.max(Math.ceil(floor * 1000) / 1000, Math.floor(k * 1000) / 1000);
  const got = await sheets(p, shape, k);
  const text = await smallest(p);
  await p.close();
  return { k, n, got, text };
}

(async () => {
  const check = process.argv.includes('--check');
  // --only=vic-renting rebuilds just the matching choices
  const only = (process.argv.find(a => a.startsWith('--only=')) || '').slice(7);
  const browser = await playwright.chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await ctx.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.abort();
    const file = path.join(root, url.pathname, url.pathname.endsWith('/') ? 'index.html' : '');
    try { await route.fulfill({ body: await fs.readFile(file), contentType: types[path.extname(file)] || 'application/octet-stream' }); }
    catch { await route.fulfill({ status: 404, body: '' }); }
  });
  await ctx.addInitScript(() => localStorage.setItem('analytics_consent', 'declined:2026-12-03'));
  const lines = [], problems = [], report = [], fresh = new Map();
  try {
    for (const page of PAGES) {
      for (const choice of page.choices) {
        if (only && !`${page.path}/${choice.file}`.includes(only)) continue;
        const wide = await measure(ctx, page, choice, 'wide');
        const narrow = await measure(ctx, page, choice, 'narrow');
        const rows = page.rows ? await measure(ctx, page, choice, 'rows') : null;
        for (const [name, m] of [['landscape', wide], ['portrait', narrow], ['landscape in Safari', rows]]) {
          if (!m) continue;
          if (m.got !== m.n) problems.push(`${page.path} ${choice.file} ${name}: ${m.got} sheets at ${m.k}, expected ${m.n}`);
          if (m.text < SMALLEST - 0.01) problems.push(`${page.path} ${choice.file} ${name}: text as small as ${m.text}pt`);
        }
        const words = n => ['one sheet', 'two sheets', 'three sheets', 'four sheets'][n - 1] || `${n} sheets`;
        // Where the browser follows @page, print in the direction that takes fewer sheets, then has larger text
        const tall = narrow.n < wide.n || (narrow.n === wide.n && narrow.k > wide.k);
        lines.push(`:root:has(${page.scope})${choice.css} { --lk-k-wide: ${wide.k}; --lk-k-narrow: ${narrow.k};${rows ? ` --lk-k-rows: ${rows.k};` : ''} }` +
          ` /* ${words(wide.n)} landscape, ${words(narrow.n)} portrait${rows ? `, ${words(rows.n)} landscape in Safari` : ''}${tall ? ', prints portrait' : ''} */`);
        if (tall) lines.push(`:root:has(${page.scope})${choice.css} body { page: lk-portrait; }`);
        const prefix = `:root:has(${page.scope})${choice.css} `;
        fresh.set(prefix, lines.filter(l => l.startsWith(prefix)));
        report.push([page.path, choice.file, wide.k, wide.n, narrow.k, narrow.n, Math.min(wide.text, narrow.text), tall ? narrow.n : wide.n]);
        console.log(`${page.path} ${choice.file}: landscape ${wide.n} at ${wide.k}, portrait ${narrow.n} at ${narrow.k}` + (rows ? `, Safari landscape ${rows.n} at ${rows.k}` : ''));

        // The PDF for iPhone and iPad: portrait A4, at the portrait scale
        if (!check) {
          const p = await open(ctx, page, choice);
          await p.addStyleTag({ content: '@page { size: A4 portrait !important; margin: 12.7mm !important; }' });
          await setScale(p, narrow.k);
          const pdf = await p.pdf({ preferCSSPageSize: true, printBackground: true, tagged: true, outline: true });
          if (count(pdf) !== narrow.n) problems.push(`${page.path} ${choice.file} PDF: ${count(pdf)} sheets, expected ${narrow.n}`);
          const out = path.join(root, 'print', page.path, choice.file + '.pdf');
          await fs.mkdir(path.dirname(out), { recursive: true });
          // Leave a PDF alone if only its dates would change, so unchanged pathways are not recommitted
          const same = norm(pdf) === norm(await fs.readFile(out).catch(() => Buffer.alloc(0)));
          if (!same) await fs.writeFile(out, pdf);
          await p.close();
        }
      }
    }
  } finally {
    await browser.close();
  }

  // The new print-scale block. With --only, the other choices keep their lines.
  const css = await fs.readFile(sheet, 'utf8');
  const a = css.indexOf(START), b = css.indexOf(END);
  if (a < 0 || b < a) throw new Error('print-scale markers are missing from css/pathway-print.css');
  const old = css.slice(a + START.length, b).split('\n').filter(Boolean);
  let block = lines;
  if (only) {
    block = []; const done = new Set();
    for (const l of old) {
      const prefix = [...fresh.keys()].find(x => l.startsWith(x));
      if (!prefix) block.push(l);
      else if (!done.has(prefix)) { block.push(...fresh.get(prefix)); done.add(prefix); }
    }
    for (const [prefix, ls] of fresh) if (!done.has(prefix)) block.push(...ls);
  }
  if (check) {
    // The stylesheet must already say what was just measured
    if (block.join('\n') !== old.join('\n')) problems.push('The print scales in css/pathway-print.css are out of date: run node scripts/build-print.js');
  } else {
    await fs.writeFile(sheet, css.slice(0, a + START.length) + '\n' + block.join('\n') + '\n' + css.slice(b));
  }
  const tally = i => [1, 2, 3, 4].map(n => `${report.filter(r => r[i] === n).length} on ${n}`).join(', ');
  console.log(`${report.length} pathways and choices. Sheets in landscape: ${tally(3)}. In portrait: ${tally(5)}. As Chrome prints them: ${tally(7)}.`);
  console.log(`Smallest text on paper: ${Math.min(...report.map(r => r[6]))}pt.`);
  if (problems.length) { console.error(problems.join('\n')); process.exitCode = 1; }
  else console.log(check ? 'Print scales are up to date.' : 'Wrote the print scales and the PDFs.');
})().catch(error => { console.error(error); process.exitCode = 1; });
