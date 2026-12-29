#!/usr/bin/env node
/* Does print-parity.js notice when a finished PDF and its page part company?

     node scripts/test-print-parity.js

   It copies the site to a temporary folder, breaks one thing there at a time, and runs print-parity.js --pdf on the
   copy. Nothing in the real folder changes. Each test passes when the check fails for the reason named.
   Written on 29 December 2026: a PDF is built once and kept, so a page can be corrected while its PDF still says
   the old thing. It uses one guide, Challenging an FOI Decision, to keep the run short. Needs Playwright and pdftotext. */
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), { spawnSync } = require('child_process');
const root = path.join(__dirname, '..'), guide = 'challenging-an-foi-decision';
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'lk-parity-'));
for (const f of fs.readdirSync(root)) if (!['.git', 'node_modules', 'print'].includes(f)) fs.cpSync(path.join(root, f), path.join(tmp, f), { recursive: true });
fs.cpSync(path.join(root, 'print', guide), path.join(tmp, 'print', guide), { recursive: true });
const at = (...p) => path.join(tmp, ...p), pdf = n => at('print', guide, n + '.pdf'), page = at('pathways', guide, 'index.html'), reg = at('rules.json');
const run = () => { const r = spawnSync('node', [path.join(root, 'scripts', 'print-parity.js'), guide, '--pdf'], { env: { ...process.env, LK_ROOT: tmp }, encoding: 'utf8' }); return { code: r.status, out: (r.stdout || '') + (r.stderr || '') }; };
const keep = f => { const b = fs.readFileSync(f); return () => fs.writeFileSync(f, b); };
let done = 0, all = 0;
const test = (name, change, want) => {
  const undo = change(), r = run(); undo();
  const ok = want === null ? r.code === 0 : r.code === 1 && want.some(w => r.out.includes(w));
  all++; done += ok; console.log((ok ? (want === null ? 'OK AS IT IS ' : 'CAUGHT    ') : 'MISSED    ') + name + (ok ? '' : `\n            exit ${r.code}: ${r.out.trim().split('\n').slice(-3).join(' / ').slice(0, 400)}`));
};
test('The guide and its nine PDFs as they are', () => () => {}, null);
test('The page is right and the PDF is another sheet (Queensland\'s PDF under Victoria\'s name)', () => { const u = keep(pdf('vic')); fs.copyFileSync(pdf('qld'), pdf('vic')); return u; }, ['ONLY IN THE PDF', 'NOT IN THE PDF']);
test('The page was corrected after the PDF was built (the page says 21 days, the PDF still says 28)', () => {
  const u1 = keep(page), u2 = keep(reg), old = 'within 28 days after the day you are given written notice of the decision', now = old.replace('28', '21');
  const h = fs.readFileSync(page, 'utf8'), j = fs.readFileSync(reg, 'utf8');
  if (!h.includes(old) || !j.includes(old)) throw new Error("the test's own words are not on the page or in the register");
  fs.writeFileSync(page, h.replace(old, now)); fs.writeFileSync(reg, j.replace(old, now)); return () => { u1(); u2(); };
}, ['MISSING FROM THE PDF', 'NOT IN THE PDF']);
test('A sheet has no PDF', () => { const u = keep(pdf('vic')); fs.rmSync(pdf('vic')); return u; }, ['NO PDF']);
test('The register cannot be read', () => { const u = keep(reg); fs.writeFileSync(reg, '{"rules": {'); return u; }, ['rules.json cannot be read']);
test('The register is missing', () => { const u = keep(reg); fs.rmSync(reg); return u; }, ['rules.json cannot be read']);
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`\n${done} of ${all} tests behaved as expected.`);
process.exit(done === all ? 0 : 1);
