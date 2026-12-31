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
      print/<pathway>/<state>[-<topic>].pdf. In Safari (Mac, iPhone and iPad)
      the page's print button opens these.

   3. The checks. Each choice is printed with the stylesheet as written, in
      dark mode, as Chrome prints it on A4 and on Letter and as the iPhone
      PDF, and each print is checked against the rules in
      scripts/print-rules.js. The build fails if any print breaks one.

   Run after changing a pathway's text:  node scripts/build-print.js
   Check without writing anything:       node scripts/build-print.js --check
   Rebuild only some choices:            node scripts/build-print.js --only=vic-renting
   Print the PDFs and nothing else:      node scripts/build-print.js --pdfs --out=built
   It takes several minutes and does not contact LightKey or any other site.

   The same pages always give the same PDF, byte for byte (scripts/pdf-build.js says how):
   each PDF is printed in a new, empty browser profile, with the state in the page's address
   from the start, and its two dates are the day its version came out. --pdfs prints each PDF
   with the stylesheet as written, checks it against the rules and the sheets the stylesheet
   plans for it, and writes it under --out (print/ in a folder of that name). GitHub runs it
   with the pinned browser. Those are the copies that go in the repository. */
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
const LIVE = 'https://lightkey.org';   // where a printed link to another LightKey page must lead
const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'application/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png', '.json': 'application/json' };
const sheet = path.join(root, 'css/pathway-print.css');
const START = '/* print-scale:start */', END = '/* print-scale:end */';
const rules = require('./print-rules.js');
const build = require('./pdf-build.js');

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
const TOPICS = ['general', 'renting', 'money', 'guardianship', 'government', 'discrimination', 'privacy'];
const JX = ['cth', ...STATES];
const PAGES = [
  { path: 'going-to-a-tribunal', short: 'trb', scope: 'main.trb', rows: true,
    choices: STATES.flatMap(s => TOPICS.map(c => ({ file: `${s}-${c}`, state: s, pick: [`#st-${s}`, `#c-${c}`], css: `:has(#st-${s}:checked):has(#c-${c}:checked)` }))) },
  { path: 'making-an-foi-request', short: 'foi', scope: 'main.jx:not(.rv)',
    choices: JX.map(j => ({ file: j, state: j, pick: [`#jx-${j}`], css: `:has(#jx-${j}:checked)` })) },
  // Making a Privacy Complaint and Someone Owes You Money share the review pathway's layout (main.rv.jx), so each scope names its own page
  { path: 'challenging-an-foi-decision', short: 'rv', scope: 'main.rv.jx:not(.pc):not(.mo)',
    choices: JX.map(j => ({ file: j, state: j, pick: [`#jx-${j}`], css: `:has(#jx-${j}:checked)` })) },
  { path: 'making-a-privacy-complaint', short: 'pc', scope: 'main.pc',
    choices: JX.map(j => ({ file: j, state: j, pick: [`#jx-${j}`], css: `:has(#jx-${j}:checked)` })) },
  // Someone Owes You Money has the eight states and territories and no federal choice
  { path: 'someone-owes-you-money', short: 'mo', scope: 'main.mo',
    choices: STATES.map(s => ({ file: s, state: s, pick: [`#jx-${s}`], css: `:has(#jx-${s}:checked)` })) },
  // After a Data Breach has no state to choose, so it has one PDF: all.pdf
  { path: 'after-a-data-breach', short: 'bd', scope: 'main.bd',
    choices: [{ file: 'all', pick: [], css: '' }] },
];

const count = pdf => (pdf.toString('latin1').match(/\/Type\s*\/Page(?![s\w])/g) || []).length;

// A browser profile with nothing in it, that can read this folder and nothing else
async function profile(browser) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await ctx.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.abort();
    const file = path.join(root, url.pathname, url.pathname.endsWith('/') ? 'index.html' : '');
    try { await route.fulfill({ body: await fs.readFile(file), contentType: types[path.extname(file)] || 'application/octet-stream' }); }
    catch { await route.fulfill({ status: 404, body: '' }); }
  });
  await ctx.addInitScript(() => localStorage.setItem('analytics_consent', 'declined:2026-12-03'));
  return ctx;
}

async function open(ctx, page, choice) {
  const p = await ctx.newPage();
  // The state is in the address from the start, as it is for a reader who has chosen it. The page
  // only adds ?s= when the choice changes, so the state it opens on by itself (Victoria) used to go
  // without, and its links to its own sections opened on whatever state the reader used last.
  await p.goto(`${origin}/pathways/${page.path}/` + (choice.state ? `?s=${choice.state}` : ''));
  for (const id of choice.pick) await p.locator(id).check({ force: true });
  // The page is served here from a made-up address, so a link to another LightKey page would be
  // printed pointing at it. Point each one at the live site (rule 13 in scripts/print-rules.js).
  await p.evaluate(live => {
    for (const a of document.querySelectorAll('a[href]')) {
      if (a.origin === location.origin) a.setAttribute('href', live + a.pathname + a.search + a.hash);
    }
  }, LIVE);
  await p.emulateMedia({ media: 'print' });
  return p;
}

// The PDF the site serves for one choice: portrait A4, tagged, from the dark theme (paper is the same
// from either). A new profile each time, so no PDF depends on the one printed before it
async function printPdf(browser, page, choice) {
  const ctx = await profile(browser);
  try {
    const p = await open(ctx, page, choice);
    await p.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark'));
    await p.addStyleTag({ content: '@page { size: A4 portrait !important; margin: 12.7mm !important; }' });
    const f = await rules.facts(p);
    const pdf = await p.pdf({ preferCSSPageSize: true, printBackground: true, tagged: true, outline: true });
    return { f, pdf: build.stamp(pdf, build.versionDay(`pathways/${page.path}/index.html`)) };
  } finally { await ctx.close(); }
}

// What the stylesheet plans for a choice's portrait PDF: how many sheets, its running head, page numbers
function planned(css, page, choice) {
  const name = `lk-${page.short}-${choice.file}`;
  const at = new RegExp(`^@page ${name} \\{.*?@top-left \\{ content: "((?:[^"\\\\]|\\\\.)*)"; \\}(.*)$`, 'm').exec(css);
  const scale = css.split('\n').find(l => l.startsWith(`:root:has(${page.scope})${choice.css} { --lk-k-wide`));
  const said = /, (\w+) sheets? portrait/.exec(scale || '');
  const sheets = said ? ['one', 'two', 'three', 'four'].indexOf(said[1]) + 1 : 0;
  if (!at || !sheets) throw new Error(`css/pathway-print.css has no plan for ${page.path} ${choice.file}: run node scripts/build-print.js`);
  return { sheets, head: at[1].replace(/\\(.)/g, '$1'), numbered: at[2].includes('@bottom-right') };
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

// What a sheet after the first says at its top: LightKey · pathway · state, kind of case
const heading = p => p.evaluate(() => {
  const shown = el => el && el.getClientRects().length;
  const text = el => (el ? el.textContent.trim().replace(/\s+/g, ' ') : '');
  const first = sel => [...document.querySelectorAll(sel)].find(shown);
  let kind = text(first('.case-print-label span'));
  if (kind) kind = kind[0].toLowerCase() + kind.slice(1);
  const where = [text(first('.trb-id__state, .rv-id__state, .jx-glance__name')), kind].filter(Boolean).join(', ');
  return ['LightKey', text(document.querySelector('h1')), where].filter(Boolean).join(' · ');
});
const quote = s => '"' + s.replace(/["\\]/g, m => '\\' + m) + '"';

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
  const head = await heading(p);
  await p.close();
  return { k, n, got, text, head };
}

(async () => {
  const check = process.argv.includes('--check');
  // --only=vic-renting rebuilds just the matching choices
  const only = (process.argv.find(a => a.startsWith('--only=')) || '').slice(7);
  const pdfs = process.argv.includes('--pdfs');
  // --out=DIR writes the PDFs under DIR/print instead of this folder's print/
  const out = path.resolve((process.argv.find(a => a.startsWith('--out=')) || '').slice(6) || root);
  const browser = await playwright.chromium.launch();
  const lines = [], problems = [], report = [], fresh = new Map(), done = [], made = [];
  const save = async (page, choice, pdf) => {
    const file = path.join(out, 'print', page.path, choice.file + '.pdf');
    await fs.mkdir(path.dirname(file), { recursive: true });
    // Leave a PDF alone if it would be the same file, so unchanged pathways are not recommitted
    if (!pdf.equals(await fs.readFile(file).catch(() => Buffer.alloc(0)))) await fs.writeFile(file, pdf);
    made.push(file);
  };
  if (pdfs) {
    // The PDFs and nothing else: printed with the stylesheet as written, checked, and written out
    try {
      const css = await fs.readFile(sheet, 'utf8');
      for (const page of PAGES) {
        for (const choice of page.choices) {
          if (only && !`${page.path}/${choice.file}`.includes(only)) continue;
          const plan = planned(css, page, choice);
          const { f, pdf } = await printPdf(browser, page, choice);
          const result = await rules.check(pdf, f, { sheets: plan.sheets, smallest: SMALLEST, head: plan.head, numbered: plan.numbered, tagged: true });
          for (const problem of result.problems) problems.push(`${page.path} ${choice.file} (the PDF): ${problem}`);
          await save(page, choice, pdf);
        }
      }
    } finally { await browser.close(); }
    const by = [...new Set(await Promise.all(made.map(async f => build.producer(await fs.readFile(f)))))];
    console.log(`${made.length} PDFs printed under ${out === root ? 'print' : path.join(out, 'print')}, by ${by.join(', ') || 'no browser'}.`);
    if (by.some(b => b !== build.PIN.producer)) console.log(`Not the pinned browser (${build.PIN.producer}): these are for checking only. GitHub builds the copies that go in the repository.`);
    contrast(made, problems);
    if (problems.length) { console.error(`${problems.length} problems:\n` + problems.join('\n')); process.exitCode = 1; }
    else console.log('Every PDF passes the rules.');
    return;
  }
  const ctx = await profile(browser);
  try {
    // 1. Measure every choice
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
        // A page of its own: its direction, its running head, and page numbers if it can take two sheets
        const name = `lk-${page.short}-${choice.file}`;
        const numbered = Math.max(wide.n, narrow.n) > 1;
        lines.push(`:root:has(${page.scope})${choice.css} body { page: ${name}; }`);
        lines.push(`@page ${name} { size: ${tall ? 'portrait' : 'landscape'}; @top-left { content: ${quote(narrow.head)}; }` +
          (numbered ? ' @bottom-right { content: "Page " counter(page) " of " counter(pages); }' : '') + ' }');
        const prefix = `:root:has(${page.scope})${choice.css} `;
        const mine = l => l.startsWith(prefix) || l.startsWith(`@page ${name} `);
        fresh.set(mine, lines.filter(mine));
        report.push([page.path, choice.file, wide.k, wide.n, narrow.k, narrow.n, Math.min(wide.text, narrow.text), tall ? narrow.n : wide.n]);
        done.push({ page, choice, wide, narrow, tall, numbered });
        console.log(`${page.path} ${choice.file}: landscape ${wide.n} at ${wide.k}, portrait ${narrow.n} at ${narrow.k}` + (rows ? `, Safari landscape ${rows.n} at ${rows.k}` : ''));
      }
    }

    // 2. Write the scales (with --only, the other choices keep their lines)
    const css = await fs.readFile(sheet, 'utf8');
    const a = css.indexOf(START), b = css.indexOf(END);
    if (a < 0 || b < a) throw new Error('print-scale markers are missing from css/pathway-print.css');
    const old = css.slice(a + START.length, b).split('\n').filter(Boolean);
    let block = lines;
    if (only) {
      block = []; const seen = new Set();
      for (const l of old) {
        const mine = [...fresh.keys()].find(m => m(l));
        if (!mine) block.push(l);
        else if (!seen.has(mine)) { block.push(...fresh.get(mine)); seen.add(mine); }
      }
      for (const [mine, ls] of fresh) if (!seen.has(mine)) block.push(...ls);
    }
    if (check) {
      // The stylesheet must already say what was just measured
      if (block.join('\n') !== old.join('\n')) problems.push('The print scales in css/pathway-print.css are out of date: run node scripts/build-print.js');
    } else {
      await fs.writeFile(sheet, css.slice(0, a + START.length) + '\n' + block.join('\n') + '\n' + css.slice(b));
    }

    // 3. Print each choice with the stylesheet as written, in dark mode, and check it against
    //    scripts/print-rules.js: as Chrome prints it on A4 and on Letter, and as the Safari PDF
    for (const { page, choice, narrow, tall, wide, numbered } of done) {
      const prints = [
        { label: 'Chrome, A4', format: 'A4', sheets: tall ? narrow.n : wide.n },
        { label: 'Chrome, Letter', format: 'Letter', sheets: tall ? narrow.n : wide.n },
        { label: 'Safari PDF', sheets: narrow.n, pdf: true },
      ];
      for (const print of prints) {
        let f, pdf;
        if (print.pdf) ({ f, pdf } = await printPdf(browser, page, choice));
        else {
          const p = await open(ctx, page, choice);
          await p.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark'));
          f = await rules.facts(p);
          pdf = await p.pdf({ format: print.format, preferCSSPageSize: true, printBackground: true });
          await p.close();
        }
        const result = await rules.check(pdf, f, { sheets: print.sheets, smallest: SMALLEST, head: narrow.head, numbered, tagged: !!print.pdf });
        for (const problem of result.problems) problems.push(`${page.path} ${choice.file} (${print.label}): ${problem}`);
        if (print.pdf && !check) await save(page, choice, pdf);
      }
    }
  } finally {
    await browser.close();
  }

  // 4. Measure the contrast of the text in the finished PDFs, from the PDFs themselves
  //    (rule 12). A check that cannot run is a problem too, not a pass.
  contrast(done.map(({ page, choice }) => path.join(out, 'print', page.path, choice.file + '.pdf')), problems);

  const tally = i => [1, 2, 3, 4].map(n => `${report.filter(r => r[i] === n).length} on ${n}`).join(', ');
  console.log(`${report.length} pathways and choices. Sheets in landscape: ${tally(3)}. In portrait: ${tally(5)}. As Chrome prints them: ${tally(7)}.`);
  console.log(`Smallest text on paper: ${Math.min(...report.map(r => r[6]))}pt. ${report.length * 3} prints checked against scripts/print-rules.js.`);
  if (problems.length) { console.error(`${problems.length} problems:\n` + problems.join('\n')); process.exitCode = 1; }
  else console.log(check ? 'Print scales are up to date and every print passes the rules.' : 'Wrote the print scales and the PDFs. Every print passes the rules.');
})().catch(error => { console.error(error); process.exitCode = 1; });

function contrast(files, problems) {
  {
    const { spawnSync } = require('node:child_process');
    const run = spawnSync('python3', [path.join(__dirname, 'pdf-contrast.py'), ...files], { encoding: 'utf8', maxBuffer: 1 << 26 });
    const said = (run.stdout || '').split('\n');
    if (run.error || (run.status !== 0 && !said.some(l => l.startsWith('FAIL')))) {
      problems.push('could not measure contrast in the PDFs: scripts/pdf-contrast.py needs python3 with PyMuPDF (pip install pymupdf)');
    } else {
      let file = '';
      for (const line of said) {
        if (line.startsWith('FAIL')) file = line.replace(/^FAIL\s+/, '').split(':')[0];
        else if (file && /^\s+[\d.]+:1/.test(line)) problems.push(`${file} (in the PDF): hard to read at ${line.trim()}`);
        else if (line.startsWith('ok')) file = '';
      }
      console.log(said.filter(l => /^\d+ files/.test(l)).join('') || 'Contrast measured in the PDFs.');
    }
  }
}
