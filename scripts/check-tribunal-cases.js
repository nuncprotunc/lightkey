#!/usr/bin/env node
/* Run with the same Playwright/Chromium installation as check-pills.js.
   Exercises the real HTML and scripts without contacting LightKey or a registry. */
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

async function openGuide(browser, enabled) {
  const context = await browser.newContext({ javaScriptEnabled: enabled, viewport: { width: 390, height: 844 } });
  const outbound = [];
  await context.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) {
      outbound.push(url.origin);
      return route.abort();
    }
    const file = path.join(root, url.pathname, url.pathname.endsWith('/') ? 'index.html' : '');
    try {
      const body = await fs.readFile(file);
      await route.fulfill({ body, contentType: types[path.extname(file)] || 'application/octet-stream' });
    } catch {
      await route.fulfill({ status: 404, body: '' });
    }
  });
  if (enabled) await context.addInitScript(() => localStorage.setItem('analytics_consent', 'accepted:2026-11-30'));
  const page = await context.newPage();
  return { context, page, outbound };
}

(async () => {
  const browser = await playwright.chromium.launch();
  try {
    const { context, page, outbound } = await openGuide(browser, true);
    await page.goto(guide + '?s=wa');
    assert.equal(await page.locator('.trb-flow .trb-step:visible').count(), 7);
    assert.equal(await page.locator('.case-sheet:not([data-issue]):not([data-case="general"])').count(), 40);
    const summary = page.locator('#case-choice summary');
    await summary.focus();
    await page.keyboard.press('Enter');
    await page.keyboard.press('Tab');
    await page.keyboard.press('ArrowRight');
    assert.equal(await page.locator('#case-applied').isHidden(), true);
    await page.keyboard.press('Tab');
    await page.keyboard.press('Enter');
    assert.equal(await page.locator('.trb-case-note').count(), 2);
    await page.locator('#case-next a[href="#case-wa-renting-possession"]').click();
    assert.equal(await page.locator('#tribunal-contact').isHidden(), true);
    assert.equal(new URL(page.url()).searchParams.has('case'), false);

    // Remembering a case entered through a shared state link must restore that
    // state as well as its issue when this device next opens the bare pathway.
    await page.locator('#case-remember').check();
    await page.goto(guide);
    assert.match(await page.locator('#case-next').innerText(), /Magistrates Court/);
    assert.equal(await page.locator('#st-wa').isChecked(), true);
    await page.goto(guide + '?s=wa');
    assert.equal(await page.locator('#case-applied').isHidden(), true);
    await page.locator('#case-restore').click();
    await page.locator('#case-edit').click();
    assert.equal(await page.locator('#case-next .case-question').isVisible(), true);
    await page.locator('#case-reset').click();
    assert.equal(await page.locator('#tribunal-contact').isVisible(), true);
    await page.goto(guide + '?s=wa&case=renting&issue=unknown');
    assert.equal(await page.locator('#case-link-message').isVisible(), true);
    assert.deepEqual(outbound, []);
    await context.close();

    const plain = await openGuide(browser, false);
    await plain.page.goto(guide + '?s=wa&case=renting&issue=possession#case-wa-renting-possession');
    assert.equal(await plain.page.locator('#case-wa-renting-possession').isVisible(), true);
    assert.equal(await plain.page.locator('#tribunal-contact').isHidden(), true);
    await plain.page.locator('#case-wa-renting-possession a[href="#case-wa-general"]').click();
    assert.equal(await plain.page.locator('.case-static-steps').isVisible(), true);
    await plain.context.close();
    console.log('Optional choice, remembered and shared routes, privacy, reset and static fallback passed.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
