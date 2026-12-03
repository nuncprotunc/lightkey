#!/usr/bin/env node
/* Checks that every state and kind of case on the tribunal pathway prints on one
   sheet: with JavaScript (landscape and portrait) and without it.

   With JavaScript, js/pathway-print.js measures the page and picks the scale.
   Without it nothing measures, so css/pathway-print.css carries a scale for each
   state and kind of case, between the tribunal-scale markers. After changing the
   page's text, run this with --write to measure again and rewrite those lines.

   Run with the same Playwright/Chromium installation as check-pills.js. It takes
   a few minutes and does not contact LightKey or any other site. */
const assert = require('node:assert/strict');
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
const guide = origin + '/pathways/going-to-a-tribunal/';
const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'application/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const STATES = ['vic', 'nsw', 'qld', 'wa', 'sa', 'tas', 'act', 'nt'];
const TOPICS = ['general', 'renting', 'money', 'guardianship', 'government', 'discrimination'];
const sheet = path.join(root, 'css/pathway-print.css');
const START = '/* tribunal-scale:start */', END = '/* tribunal-scale:end */';

async function context(browser, js) {
  const ctx = await browser.newContext({ javaScriptEnabled: js, viewport: { width: 1280, height: 900 } });
  await ctx.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.abort();
    const file = path.join(root, url.pathname, url.pathname.endsWith('/') ? 'index.html' : '');
    try {
      await route.fulfill({ body: await fs.readFile(file), contentType: types[path.extname(file)] || 'application/octet-stream' });
    } catch {
      await route.fulfill({ status: 404, body: '' });
    }
  });
  if (js) await ctx.addInitScript(() => localStorage.setItem('analytics_consent', 'declined:2026-12-03'));
  return ctx;
}

// Chromium writes one "/Type /Page" object per sheet
const sheets = pdf => (pdf.toString('latin1').match(/\/Type\s*\/Page(?![s\w])/g) || []).length;

// A4 with the stylesheet's own margins, in either direction (no script needed)
async function print(page, portrait) {
  await page.emulateMedia({ media: 'print' });
  const n = sheets(await page.pdf({ format: 'A4', landscape: !portrait, printBackground: true,
    margin: { top: '8mm', bottom: '8mm', left: '10mm', right: '10mm' } }));
  await page.emulateMedia({ media: 'screen' });
  return n;
}

(async () => {
  const write = process.argv.includes('--write');
  const browser = await playwright.chromium.launch();
  const problems = [], scales = {};
  try {
    // With JavaScript: the scale the print script picks, and the printed sheets
    const on = await context(browser, true);
    for (const s of STATES) for (const c of TOPICS) {
      for (const portrait of [false, true]) {
        const page = await on.newPage();
        await page.goto(`${guide}?s=${s}&case=${c}`);
        assert.equal(await page.locator(`#c-${c}`).isChecked(), true);
        await page.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
        if (!portrait) {
          scales[`${s}-${c}`] = await page.evaluate(() => ['--lk-k-wide', '--lk-k-narrow']
            .map(p => Number(getComputedStyle(document.documentElement).getPropertyValue(p))));
        }
        const n = await print(page, portrait);
        if (n !== 1) problems.push(`${s} ${c}, with JavaScript, ${portrait ? 'portrait' : 'landscape'}: ${n} sheets`);
        // Paper is always light, even when the dark theme is on
        await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark'));
        await page.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
        await page.emulateMedia({ media: 'print' });
        const ground = await page.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue('--surface').trim().toUpperCase());
        if (ground !== '#EBE3D5') problems.push(`${s} ${c}: dark colours on paper (--surface ${ground})`);
        await page.evaluate(() => window.dispatchEvent(new Event('afterprint')));
        await page.emulateMedia({ media: 'screen' });
        await page.close();
      }
    }
    await on.close();

    if (write) {
      // Without JavaScript, start each choice a little below the scale measured for it
      const lines = [];
      for (const s of STATES) for (const c of TOPICS.slice(1)) {
        const [w, n] = scales[`${s}-${c}`].map(k => Math.floor((k - 0.02) * 100) / 100);
        lines.push(`:root:has(#st-${s}:checked):has(#c-${c}:checked) { --lk-k-wide: ${w}; --lk-k-narrow: ${n}; }`);
      }
      const css = await fs.readFile(sheet, 'utf8');
      const a = css.indexOf(START), b = css.indexOf(END);
      assert.ok(a > -1 && b > a, 'tribunal-scale markers are missing from css/pathway-print.css');
      await fs.writeFile(sheet, css.slice(0, a + START.length) + '\n' + lines.join('\n') + '\n' + css.slice(b));
      console.log('Rewrote the scale for each state and kind of case in css/pathway-print.css.');
    }

    // Without JavaScript: the choices still work through CSS, and still print on one sheet
    const off = await context(browser, false);
    for (const s of STATES) for (const c of TOPICS) for (const portrait of [false, true]) {
      const page = await off.newPage();
      await page.goto(guide);
      await page.locator(`label[for="st-${s}"]`).click();
      await page.locator(`label[for="c-${c}"]`).click();
      const n = await print(page, portrait);
      if (n !== 1) problems.push(`${s} ${c}, without JavaScript, ${portrait ? 'portrait' : 'landscape'}: ${n} sheets`);
      await page.close();
    }
    await off.close();
  } finally {
    await browser.close();
  }
  const smallest = Object.entries(scales).sort((x, y) => Math.min(...x[1]) - Math.min(...y[1]))[0];
  console.log(`Smallest print scale with JavaScript: ${smallest[0]} at ${Math.min(...smallest[1])} (body text about ${(8 * Math.min(...smallest[1])).toFixed(1)}pt).`);
  if (problems.length) {
    console.error('Not on one sheet:\n' + problems.join('\n') + (write ? '' : '\nIf the text changed, run again with --write.'));
    process.exitCode = 1;
  } else {
    console.log('All 48 choices print on one sheet, with and without JavaScript, in landscape and portrait.');
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
