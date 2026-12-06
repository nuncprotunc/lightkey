#!/usr/bin/env node
/* Renders LightKey's PNG favicons and its link preview image (og-image.png) from the
   logo files that scripts/build-logos.py writes, in Chromium, with the site's own fonts.
   16 and 32px use the simple mark (favicon.svg); 64px and up use the full mark.
   Run after build-logos.py:  node scripts/build-brand-images.js */
const fs = require('node:fs/promises');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
let playwright;
try { playwright = require('playwright'); }
catch { playwright = require(path.join(execFileSync('npm', ['root', '-g'], { encoding: 'utf8' }).trim(), 'playwright')); }
const root = path.resolve(__dirname, '..');
const origin = 'https://lightkey.test';
const types = { '.html': 'text/html', '.css': 'text/css', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };

const markBody = async file => (await fs.readFile(path.join(root, file), 'utf8')).replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '').replace(/<title>.*?<\/title>|<desc>.*?<\/desc>/g, '');

(async () => {
  const full = await markBody('new-logos/lightkey-mark.svg');
  const browser = await playwright.chromium.launch();
  const ctx = await browser.newContext({ deviceScaleFactor: 1 });
  await ctx.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.abort();
    try { await route.fulfill({ body: await fs.readFile(path.join(root, url.pathname)), contentType: types[path.extname(url.pathname)] || 'application/octet-stream' }); }
    catch { await route.fulfill({ status: 404, body: '' }); }
  });
  const page = await ctx.newPage();
  await page.route(`${origin}/_page`, route => route.fulfill({ body: '<!doctype html><html><body></body></html>', contentType: 'text/html' }));
  await page.goto(`${origin}/_page`);

  // Favicons: a parchment tile with rounded corners, transparent outside it
  for (const size of [16, 32, 64, 128, 256]) {
    await page.setViewportSize({ width: size, height: size });
    const mark = size <= 32
      ? `<img src="${origin}/favicon.svg" width="${size}" height="${size}" style="display:block">`
      : `<div style="width:${size}px;height:${size}px;border-radius:${size * 0.1875}px;background:#F5F0E8;display:flex;align-items:center;justify-content:center"><svg viewBox="6 5 88 88" width="${size * 0.86}" height="${size * 0.86}">${full}</svg></div>`;
    await page.setContent(`<html><body style="margin:0;background:transparent">${mark}</body></html>`);
    await page.waitForTimeout(50);
    await page.screenshot({ path: path.join(root, `favicon-${size}.png`), omitBackground: true });
  }

  // The link preview: the mark, the name and the promise, centred, with the four pathway colours
  await page.setViewportSize({ width: 1200, height: 630 });
  await page.setContent(`<!doctype html><html><head><link rel="stylesheet" href="${origin}/fonts/fonts.css"><style>
    * { margin: 0; box-sizing: border-box; }
    body { width: 1200px; height: 630px; overflow: hidden; background: #F5F0E8; color: #2A2118; position: relative; }
    .wrap { position: absolute; inset: 0 0 16px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 30px; }
    h1 { font: 700 150px/0.8 'Bricolage Grotesque', sans-serif; letter-spacing: -0.045em; }
    h1 i { font-style: normal; color: #9A5530; }
    .tags { display: flex; gap: 10px; margin-top: 6px; font: 600 32px/1.1 'Bricolage Grotesque', sans-serif; letter-spacing: -0.01em; }
    .tags span { padding: 8px 14px 10px; }
    .t1 { background: #EBE3D5; } .t2 { background: #9A5530; color: #FFFFFF; }
    .stripe { position: absolute; left: 0; right: 0; bottom: 0; height: 16px; display: flex; } .stripe i { flex: 1; }
  </style></head><body>
    <div class="wrap"><svg viewBox="6 5 88 88" width="206" height="206">${full}</svg><h1>Light<i>Key</i></h1>
    <p class="tags"><span class="t1">See the path through</span><span class="t2">your legal process</span></p></div>
    <div class="stripe"><i style="background:#3D7A8A"></i><i style="background:#8B7355"></i><i style="background:#9A5530"></i><i style="background:#C94A38"></i></div>
  </body></html>`);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(root, 'og-image.png') });
  await browser.close();
  console.log('Wrote favicon-16 to favicon-256.png and og-image.png.');
})().catch(e => { console.error(e); process.exitCode = 1; });
