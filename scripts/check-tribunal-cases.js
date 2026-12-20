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
  // The checks read the steps, so open each page in step-by-step view rather than tiles
  await context.addInitScript(() => sessionStorage.setItem('lk-pathway-view', 'steps'));
  const page = await context.newPage();
  return { context, page, outbound };
}

const STATES = ['vic', 'nsw', 'qld', 'wa', 'sa', 'tas', 'act', 'nt'];
const TOPICS = ['renting', 'money', 'guardianship', 'government', 'discrimination', 'privacy'];
// Topics where a state's cases never reach its tribunal, so the tribunal's own steps are hidden
const NO_TRIBUNAL = ['tas renting', 'sa privacy', 'tas privacy', 'act privacy'];

(async () => {
  const browser = await playwright.chromium.launch();
  try {
    const { context, page, outbound } = await openGuide(browser, true);
    await page.addInitScript(() => localStorage.setItem('lightkey-tribunal-case-wa', 'case-wa-renting-park'));
    await page.goto(guide + '?s=wa');
    // Old saved case choices are cleared, and nothing is chosen until the reader chooses
    assert.equal(await page.evaluate(() => Object.keys(localStorage).some(k => k.startsWith('lightkey-tribunal-case-'))), false);
    assert.equal(await page.locator('.trb-flow .trb-step:visible').count(), 7);
    assert.equal(await page.locator('#c-general').isChecked(), true);
    assert.equal(await page.locator('.trb-case-note:visible, .trb-route:visible, .trb-case-sum p:visible').count(), 0);

    // The topic row is one radio group: arrow keys choose, and the choice applies at once
    await page.locator('#c-general').focus();
    await page.keyboard.press('ArrowRight');
    assert.equal(await page.locator('#c-renting').isChecked(), true);
    assert.equal(await page.evaluate(() => document.activeElement.id), 'c-renting');
    assert.equal(await page.locator('#start-wa-renting').isVisible(), true);
    await page.waitForTimeout(120);
    assert.match(await page.locator('#trb-announce').textContent(), /^Renting\. Most WA renting disputes/);
    // The topic stays out of the address and off the device
    assert.equal(new URL(page.url()).searchParams.has('case'), false);
    assert.equal(await page.evaluate(() => JSON.stringify(localStorage).includes('renting')), false);

    // Changing state keeps the topic
    await page.locator('label[for="st-nt"]').click();
    assert.equal(await page.locator('#c-renting').isChecked(), true);
    assert.equal(await page.locator('.trb-case-note:visible').count(), 2);
    await page.waitForTimeout(120);
    assert.match(await page.locator('#trb-announce').textContent(), /^Showing NTCAT, Northern Territory\. Renting\. Notes added to steps 1 and 2\.$/);

    // Every state and topic: the summary names exactly the steps that carry a note,
    // and every outside link in a note or callout opens safely in a new tab
    let combos = 0;
    for (const st of STATES) {
      await page.locator(`#st-${st}`).check({ force: true });
      for (const t of TOPICS) {
        await page.locator(`#c-${t}`).check({ force: true });
        const steps = await page.locator('.trb-step:has(.trb-case-note:visible) h3').evaluateAll(hs => hs.map(h => h.id.replace('step-', '')));
        const sum = (await page.locator('.trb-case-sum p:visible').allTextContents()).join('');
        const routes = await page.locator('.trb-route:visible').count();
        assert.ok(steps.length || routes, `${st} ${t} adds nothing`);
        assert.ok(routes <= 1, `${st} ${t} shows ${routes} callouts`);
        const stepsShown = await page.locator('.trb-layout').isVisible();
        const want = !stepsShown ? sum.match(/^The [A-Z]+ steps are not shown, because these (cases|complaints) (do not start at|do not go to|go to court instead)[^.]*\.$/)?.[0]
          : !steps.length ? '' : steps.length === 1 ? `Notes added to step ${steps[0]}.`
          : `Notes added to steps ${steps.slice(0, -1).join(', ')} and ${steps.at(-1)}.`;
        assert.equal(sum, want, `${st} ${t}`);
        // Only cases that never reach the tribunal hide its own steps; every callout says which cases the steps cover
        assert.equal(stepsShown, !NO_TRIBUNAL.includes(`${st} ${t}`), `${st} ${t} steps`);
        if (routes) assert.equal(await page.locator('.trb-route:visible .trb-route__steps').count(), 1, `${st} ${t} closing line`);
        // (a link to another LightKey page opens in the same tab, like the site's other cross-links)
        for (const a of await page.locator('.trb-case-note:visible a[href^="http"], .trb-route:visible a[href^="http"]').all()) {
          assert.equal(await a.getAttribute('target'), '_blank');
          assert.equal(await a.getAttribute('aria-describedby'), 'new-tab-note');
        }
        combos++;
      }
    }
    assert.equal(combos, STATES.length * TOPICS.length);

    // An old shared case link opens on its topic, then the address drops it
    await page.goto(guide + '?s=wa&case=renting&issue=park#case-wa-renting-park');
    assert.equal(await page.locator('#c-renting').isChecked(), true);
    assert.equal(await page.locator('#st-wa').isChecked(), true);
    assert.equal(new URL(page.url()).search, '?s=wa');
    assert.equal(new URL(page.url()).hash, '');
    assert.deepEqual(outbound, []);
    await context.close();

    // Without JavaScript the same choices work, through CSS
    const plain = await openGuide(browser, false);
    await plain.page.goto(guide);
    await plain.page.locator('label[for="st-tas"]').click();
    await plain.page.locator('label[for="c-renting"]').click();
    assert.equal(await plain.page.locator('#start-tas-renting').isVisible(), true);
    assert.equal(await plain.page.locator('.trb-layout').isVisible(), false);
    assert.equal(await plain.page.locator('#tribunal-contact').isVisible(), false);
    await plain.page.locator('label[for="c-discrimination"]').click();
    assert.equal(await plain.page.locator('.trb-layout').isVisible(), true);
    assert.equal(await plain.page.locator('.trb-case-note:visible').count(), 3);
    await plain.context.close();
    console.log('Topic row, keyboard, kept topic, all 48 state and topic notes, privacy, old links and no-script passed.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
