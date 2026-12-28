/* The rules every printed pathway has to pass. scripts/build-print.js checks
   each PDF it makes against them, and stops with a list of what failed.

    1. Sheets       It takes the number of sheets planned for it, no more.
    2. Text size    No text is smaller than 8pt.
    3. Light        Paper is light even when the screen is in dark mode: no
                    large dark box on the page.
    4. Whole cards  A step, an off-ramp, a tile or a notes card is never split
                    across two sheets.
    5. Kept together  The "Agreed?" off-ramp is on the same sheet as the step
                    it leaves from.
    6. Headings     A section heading is on the same sheet as what follows it.
    7. Full sheets  The last sheet of a pathway that takes two is at least a
                    quarter full (two full sheets, not one and a bit).
    8. Running head Every sheet after the first says what it is (LightKey,
                    pathway, state and kind of case).
    9. Page numbers Every sheet of a pathway that can take two says
                    "Page n of N".
   10. Address      The first sheet carries the page's address with the state.
   11. Accessible   The PDF is tagged and says its language. (PDFs only.)
   12. Readable     Every run of text has a contrast of 7:1 or more with what
                    is behind it (4.5:1 for text of 18pt, or 14pt bold), as
                    WCAG 2.2 AAA asks. Checked twice: here, from the colours
                    the page prints with, and by scripts/pdf-contrast.py from
                    the finished PDFs.
   13. Links        Every link in the PDF leads to a real address. A link to
                    another LightKey page leads to lightkey.org, never to the
                    made-up address the build serves the pages from.

   14. Line starts  No line starts with a comma, a full stop or another closing
                    mark. (PDFs only. It happens when a no-wrap run, such as a
                    phone number, ends a line and its punctuation sits outside it.)
                    And no mark is left alone after another one, as in "decision. .":
                    a link that does not print leaves the full stop that followed it.

   Where a rule looks for words on a sheet, it compares letters only, so line
   breaks and spacing in the PDF do not matter. */
const path = require('node:path');
const { execFileSync } = require('node:child_process');

let pdfjs;
async function load() {
  if (pdfjs) return pdfjs;
  try { pdfjs = await import('pdfjs-dist/legacy/build/pdf.mjs'); }
  catch { pdfjs = await import(path.join(execFileSync('npm', ['root', '-g'], { encoding: 'utf8' }).trim(), 'pdfjs-dist/legacy/build/pdf.mjs')); }
  return pdfjs;
}

const squash = s => s.toLowerCase().replace(/[^a-z0-9?$]/g, '');

// What the page says it will print, read in print mode before the PDF is made
const facts = p => p.evaluate(() => {
  const shown = el => el && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
  // The words that print: not text that is hidden, or kept for screen readers only
  const hidden = el => {
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      const cs = getComputedStyle(e), r = e.getBoundingClientRect();
      if (cs.display === 'none' || cs.visibility === 'hidden') return true;
      if (cs.position === 'absolute' && r.width <= 1 && r.height <= 1) return true;   // for screen readers only
    }
    return false;
  };
  const all = sel => [...document.querySelectorAll(sel)].filter(shown);
  // Large boxes with a dark background
  let dark = 0;
  for (const el of document.body.querySelectorAll('*')) {
    if (!shown(el)) continue;
    const m = getComputedStyle(el).backgroundColor.match(/[\d.]+/g);
    if (!m || (m[3] !== undefined && +m[3] < 0.5)) continue;
    const r = el.getBoundingClientRect();
    if (0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2] < 110 && r.width * r.height > 20000) dark++;
  }
  // The printed text nodes of an element, in order
  const nodes = el => {
    const out = [];
    if (!el) return out;
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) {
      const t = walk.currentNode.textContent.replace(/\s+/g, ' ').trim();
      if (t && !hidden(walk.currentNode.parentElement)) out.push(t);
    }
    return out;
  };
  // An element's runs of text, from which the check finds where it starts
  // and ends on paper (a run is never split up in the PDF)
  const long = t => t.replace(/[^A-Za-z0-9]/g, '').length >= 8;
  const ends = el => {
    const runs = nodes(el).filter(long);
    return runs.length ? { runs, label: nodes(el).join(' ').slice(0, 40) } : null;
  };
  const whole = all('.trb-step, .rv-step, .trb-branch, .rv-branch, .foi-tile, .foi-keystone-card, .foi-notes-card, .trb-route').map(ends).filter(Boolean);
  const pairs = all('.trb-branch, .rv-branch').map(b => {
    const step = b.previousElementSibling && b.previousElementSibling.querySelector('h3');
    return [ends(step) || { runs: [], label: '' }, ends(b)];
  });
  const heads = all('main h2').map(h => {
    let next = h.nextElementSibling;
    while (next && !ends(next)) next = next.nextElementSibling;
    return [{ runs: nodes(h), label: nodes(h).join(' ') }, ends(next)];
  }).filter(([h, n]) => h.runs.length && n);
  // Text that is hard to read: each printed run against what is behind it. The ground is
  // the element's own background, or the nearest one behind it, laid over white paper
  const parse = s => { const m = (s.match(/[\d.]+/g) || []).map(Number); return { r: m[0] || 0, g: m[1] || 0, b: m[2] || 0, a: m[3] === undefined ? 1 : m[3] }; };
  const over = (top, under) => ({ r: top.r * top.a + under.r * (1 - top.a), g: top.g * top.a + under.g * (1 - top.a), b: top.b * top.a + under.b * (1 - top.a), a: 1 });
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const hex = c => '#' + [c.r, c.g, c.b].map(v => Math.round(v).toString(16).padStart(2, '0')).join('').toUpperCase();
  const faint = [], looked = new Set(), told = new Set();
  const texts = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (texts.nextNode()) {
    const el = texts.currentNode.parentElement, text = texts.currentNode.textContent.replace(/\s+/g, ' ').trim();
    if (!text || !el || looked.has(el) || hidden(el) || el.closest('title, desc, script, style, noscript, template')) continue;   // an SVG's title is read out, not printed
    looked.add(el);
    const cs = getComputedStyle(el), layers = [];
    let opacity = 1, solid = false;
    for (let e = el; e; e = e.parentElement) {
      const s = getComputedStyle(e);
      opacity *= +s.opacity;
      const c = parse(s.backgroundColor);
      if (!solid && c.a > 0) { layers.push(c); solid = c.a === 1; }
    }
    let ground = { r: 255, g: 255, b: 255, a: 1 };
    for (const c of layers.reverse()) ground = over(c, ground);
    const colour = parse(el instanceof SVGElement ? cs.fill : cs.color);
    const ink = over({ ...colour, a: colour.a * opacity }, ground);
    const ratio = (Math.max(lum(ink), lum(ground)) + 0.05) / (Math.min(lum(ink), lum(ground)) + 0.05);
    const pt = parseFloat(cs.fontSize) * 0.75, large = pt >= 17.9 || (pt >= 13.9 && +cs.fontWeight >= 700);
    const need = large ? 4.5 : 7;
    const key = hex(ink) + hex(ground) + need;
    if (ratio + 0.005 < need && !told.has(key)) { told.add(key); faint.push({ text: text.slice(0, 40), ratio: Math.round(ratio * 100) / 100, need, ink: hex(ink), ground: hex(ground) }); }
  }
  const state = document.querySelector('input[name="trb-state"]:checked, input[name="jx"]:checked');
  return { dark, whole, pairs, heads, faint, state: state ? state.value : '' };
});

// The words on each sheet, and how far down the last sheet the text reaches
async function read(pdf) {
  const { getDocument } = await load();
  const doc = await getDocument({ data: new Uint8Array(pdf), verbosity: 0 }).promise;
  const sheets = [], links = [], stray = [];
  let smallest = 99, fill = 1;
  for (let i = 1; i <= doc.numPages; i++) {
    const page = await doc.getPage(i);
    const items = (await page.getTextContent()).items.filter(t => t.str.trim());
    sheets.push(squash(items.map(t => t.str).join('')));
    for (const a of await page.getAnnotations()) if (a.url) links.push(a.url);
    for (const t of items) smallest = Math.min(smallest, Math.hypot(t.transform[0], t.transform[1]));
    // A run of text that starts a line with a comma, a full stop or another closing mark
    for (const t of items) {
      if (!/^[,.;:!?)](\s|$)/.test(t.str.trim())) continue;
      const x = t.transform[4], y = t.transform[5], size = Math.hypot(t.transform[0], t.transform[1]);
      const before = items.filter(u => u !== t && Math.abs(u.transform[5] - y) < size * 0.5 && u.transform[4] < x && u.transform[4] + u.width > x - size * 2)
        .sort((a, b) => b.transform[4] - a.transform[4])[0];
      if (!before) stray.push(`a line starts with punctuation, sheet ${i}: "${t.str.trim().slice(0, 28)}"`);
      else if (/^[,.;:!?]/.test(t.str.trim()) && /[,.;:!?]$/.test(before.str.trim())) stray.push(`two marks in a row, sheet ${i}: "${before.str.trim().slice(-24)} ${t.str.trim().slice(0, 28)}"`);
    }
    if (i === doc.numPages && i > 1) {
      // Text other than the running head and page number
      const [, , , height] = page.view;
      // (the page number sits in the bottom margin, below 30pt)
      const body = items.filter(t => t.transform[5] > 30 && !/^(LightKey ·|Page \d+ of \d+)/.test(t.str));
      const lowest = Math.min(...body.map(t => t.transform[5]));
      fill = (height - lowest) / height;
    }
  }
  return { sheets, smallest, fill, links, stray };
}

// Every rule; returns what failed, in words
async function check(pdf, f, want) {
  const problems = [];
  const { sheets, smallest, fill, links, stray } = await read(pdf);
  const n = sheets.length;
  // Where an element starts and ends: the first and last of its runs of text
  // that appear exactly once in the PDF, so no other words can be mistaken for
  // them. An element with no such run is a problem too, so that a rule never
  // passes just because it could not look.
  const all = sheets.join('|');
  const once = s => s.length >= 8 && all.indexOf(s) >= 0 && all.indexOf(s) === all.lastIndexOf(s);
  const sheetOf = s => sheets.findIndex(t => t.includes(s));
  const place = (unit, which) => {
    const runs = which === 'end' ? [...unit.runs].reverse() : unit.runs;
    for (const r of runs) {
      const s = which === 'end' ? squash(r).slice(-40) : squash(r).slice(0, 40);
      if (once(s)) return sheetOf(s);
    }
    problems.push(`cannot find "${unit.label}" to check it`);
    return -1;
  };

  for (const unit of f.whole) {
    const pa = place(unit, 'start'), pb = place(unit, 'end');
    if (pa >= 0 && pb >= 0 && pa !== pb) problems.push(`split across sheets ${Math.min(pa, pb) + 1} and ${Math.max(pa, pb) + 1}: "${unit.label}…"`);
  }
  for (const [step, branch] of f.pairs) {
    const ps = place(step, 'start'), pb = place(branch, 'start');
    if (ps >= 0 && pb >= 0 && ps !== pb) problems.push(`"${branch.label.slice(0, 20)}…" is on sheet ${pb + 1}, its step "${step.label}" on sheet ${ps + 1}`);
  }
  for (const [head, next] of f.heads) {
    const ph = place(head, 'start'), pn = place(next, 'start');
    if (ph >= 0 && pn >= 0 && ph !== pn) problems.push(`heading "${head.label}" is at the foot of sheet ${ph + 1}`);
  }
  if (n > 1 && fill < 0.25) problems.push(`last sheet only ${Math.round(fill * 100)}% full`);
  if (want.head) for (let i = 1; i < n; i++) if (!sheets[i].includes(squash(want.head))) problems.push(`sheet ${i + 1} has no running head`);
  if (want.numbered) for (let i = 0; i < n; i++) if (!sheets[i].includes(squash(`Page ${i + 1} of ${n}`))) problems.push(`sheet ${i + 1} has no page number`);
  if (f.state && !sheets[0].includes(squash(`?s=${f.state}`))) problems.push('the address on sheet 1 has no state');
  for (const u of new Set(links)) {
    if (/^https?:\/\/(?!lightkey\.org\/)[^/]*(\.test|\.localhost|localhost|127\.0\.0\.1)(:\d+)?\//.test(u)) problems.push(`a link leads to the build address, not the live site: ${u}`);
  }
  problems.push(...stray);
  for (const t of f.faint) problems.push(`hard to read at ${t.ratio}:1 (needs ${t.need}:1): "${t.text}" is ${t.ink} on ${t.ground}`);
  if (want.tagged) {
    const raw = pdf.toString('latin1');
    if (!/\/StructTreeRoot/.test(raw)) problems.push('PDF is not tagged');
    if (!/\/Lang\s*\(/.test(raw)) problems.push('PDF does not say its language');
  }
  return { problems, sheets: n, fill };
}

module.exports = { facts, check };
