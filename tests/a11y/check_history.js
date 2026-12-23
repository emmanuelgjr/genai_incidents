// Back, Forward, in-page anchors and the flow chart must keep the URL, the filters and the record panel in step.
// Usage: node check_history.js [url]
const puppeteer = require('puppeteer-core');
const { findChrome } = require('./find_chrome');

const base = (process.argv[2] || 'http://127.0.0.1:8080/').split('#')[0];

(async () => {
  const browser = await puppeteer.launch({ executablePath: findChrome(), headless: true, args: ['--no-sandbox'] });
  let failed = 0;
  try {
    const page = await browser.newPage();
    const state = () => page.evaluate(() => ({
      hash: location.hash,
      severity: document.getElementById('severity').value,
      record: document.getElementById('record').hidden ? null : document.querySelector('#record .kicker').textContent.slice(0, 9),
    }));
    const settle = () => new Promise(r => setTimeout(r, 400));
    const expect = async (step, want) => {
      await settle();
      const got = await state();
      const ok = JSON.stringify(got) === JSON.stringify(want);
      if (!ok) failed += 1;
      console.log(`[history] ${ok ? 'ok  ' : 'FAIL'} ${step}${ok ? '' : `: want ${JSON.stringify(want)}, got ${JSON.stringify(got)}`}`);
    };
    await page.goto(`${base}#severity=High`, { waitUntil: 'networkidle0' });
    const link = '#incidents tbody td.id a';
    const id = await page.$eval(link, a => a.textContent.trim());
    await page.$eval(link, a => a.click());
    const open = { hash: `#id=${id}&severity=High`, severity: 'High', record: id };
    await expect('open a record from a filtered table', open);
    await page.evaluate(() => history.back());
    await expect('Back closes it and keeps the filter', { hash: '#severity=High', severity: 'High', record: null });
    await page.evaluate(() => history.forward());
    await expect('Forward reopens it', open);
    await page.evaluate(() => { location.hash = 'severity=Low'; });
    await expect('a pasted view replaces both', { hash: '#severity=Low', severity: 'Low', record: null });
    await page.evaluate(() => { location.hash = 'use-the-data'; });
    await expect('an in-page anchor changes nothing', { hash: '#use-the-data', severity: 'Low', record: null });

    // The flow chart: Enter on a block filters, keeps focus on it, and Enter again undoes it.
    const block = '.flow-node[data-key="2:Low"]';
    await page.evaluate(s => document.querySelector(s).focus(), block);
    await page.keyboard.press('Enter');
    await expect('Enter on a selected flow block clears it', { hash: '', severity: '', record: null });
    await page.keyboard.press('Enter');
    await expect('Enter again filters, so focus stayed on the block', { hash: '#severity=Low', severity: 'Low', record: null });

    // Tooltip text comes from the data, so markup in it must stay text.
    const markup = await page.evaluate(() => {
      const bar = document.querySelector('#chart-vendors .bar');
      bar.dataset.tip = '<img src=x>';
      bar.dispatchEvent(new MouseEvent('mousemove', { clientX: 200, clientY: 200 }));
      return document.querySelectorAll('.chart-tooltip *').length;
    });
    if (markup) failed += 1;
    console.log(`[history] ${markup ? 'FAIL' : 'ok  '} tooltip text is never parsed as HTML`);
  } finally {
    await browser.close();
  }
  console.log(failed ? `[history] FAIL -- ${failed} step(s)` : '[history] PASS');
  process.exit(failed ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
