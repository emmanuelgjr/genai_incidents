// Records the site's tour as frames; scripts/make_tour_gifs.py turns them into GIFs.
// Not run in CI. Usage, with docs/ served locally:
//   node record_tour.js <output-folder> [url]
//   python ../../scripts/make_tour_gifs.py <output-folder>
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer-core');
const { findChrome } = require('./find_chrome');

const out = path.resolve(process.argv[2] || 'tour-frames');
const url = (process.argv[3] || 'http://127.0.0.1:8123/').split('#')[0];
const sleep = ms => new Promise(r => setTimeout(r, ms));
const CURSOR = `<svg xmlns="http://www.w3.org/2000/svg" width="26" height="26" viewBox="0 0 24 24"><path d="M4 2l15 11-7 1 4 7-3 1.6-4-7-5 5z" fill="#ffffff" stroke="#06201f" stroke-width="1.5"/></svg>`;

async function scene(browser, name, theme, run) {
  const dir = path.join(out, name);
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  const page = await browser.newPage();
  await page.setViewport({ width: 880, height: 578 });
  await page.evaluateOnNewDocument(t => localStorage.setItem('theme', t), theme);
  await page.goto(url, { waitUntil: 'networkidle0' });
  await page.addStyleTag({ content: `html{scroll-behavior:auto!important} *,*::before,*::after{animation:none!important;transition:none!important}
    .back-to-top{display:none!important} ::-webkit-scrollbar{display:none}
    #cur{position:fixed;z-index:9999;pointer-events:none;left:0;top:0} #cur.down::after{content:"";position:absolute;left:-14px;top:-14px;width:34px;height:34px;border-radius:50%;border:3px solid #ff9776}` });
  await page.evaluate(svg => {
    const c = document.createElement('div');
    c.id = 'cur'; c.innerHTML = svg; document.body.appendChild(c);
  }, CURSOR);
  const durations = [];
  let at = { x: 700, y: 480 };
  const t = {
    page,
    async frame(ms) {
      await page.screenshot({ path: path.join(dir, `${String(durations.length).padStart(3, '0')}.png`) });
      durations.push(ms);
    },
    async moveTo(x, y, steps = 9) {
      const from = at;
      for (let i = 1; i <= steps; i++) {
        const k = i / steps, e = k * k * (3 - 2 * k);
        at = { x: from.x + (x - from.x) * e, y: from.y + (y - from.y) * e };
        await page.mouse.move(at.x, at.y);
        await page.evaluate(p => { document.getElementById('cur').style.transform = `translate(${p.x}px,${p.y}px)`; }, at);
        await t.frame(50);
      }
    },
    async center(selector) {
      const r = await page.$eval(selector, e => { const b = e.getBoundingClientRect(); return { x: b.x + Math.min(b.width / 2, 60), y: b.y + b.height / 2 }; });
      return r;
    },
    async point(selector, steps) { const r = await t.center(selector); await t.moveTo(r.x, r.y, steps); },
    async click() {
      await page.evaluate(() => document.getElementById('cur').classList.add('down'));
      await t.frame(140);
      await page.evaluate(() => document.getElementById('cur').classList.remove('down'));
      await page.mouse.click(at.x, at.y);
      await sleep(350);
    },
    async scrollTo(selector, offset = 12) {
      await page.evaluate((s, o) => window.scrollTo(0, document.querySelector(s).getBoundingClientRect().top + window.scrollY - o), selector, offset);
      await sleep(150);
    },
  };
  await page.mouse.move(at.x, at.y);
  await page.evaluate(p => { document.getElementById('cur').style.transform = `translate(${p.x}px,${p.y}px)`; }, at);
  await run(t);
  fs.writeFileSync(path.join(dir, 'durations.json'), JSON.stringify(durations));
  console.log(`[record] ${name}: ${durations.length} frames, ${durations.reduce((a, b) => a + b, 0) / 1000}s`);
  await page.close();
}

(async () => {
  const browser = await puppeteer.launch({ executablePath: findChrome(), headless: true, args: ['--no-sandbox'] });
  try {
    await scene(browser, 'find', 'light', async t => {
      await t.scrollTo('#incidents-table');
      await t.frame(700);
      await t.point('#q'); await t.click();
      for (const ch of 'EchoLeak') { await t.page.keyboard.type(ch); await sleep(170); await t.frame(110); }
      await t.frame(900);
      await t.scrollTo('#q', 40);
      await t.frame(500);
      await t.point('#incidents tbody td.id a'); await t.click();
      await t.scrollTo('#record');
      await t.frame(2600);
      await t.scrollTo('#record .btn-primary', 440);
      await t.frame(500);
      await t.point('#record .btn-primary'); await t.frame(2200);
    });
    const node = (col, name) => `.flow-node[data-key="${col}:${name}"]`;
    await scene(browser, 'flow', 'light', async t => {
      await t.scrollTo('#flow');
      await t.frame(1200);
      await t.point(node(0, 'AI Incident Database')); await t.frame(900);
      await t.click(); await t.frame(1700);
      await t.point(node(2, 'Critical')); await t.click(); await t.frame(2000);
      await t.point('#flow-reset'); await t.click(); await t.frame(1200);
    });
    await scene(browser, 'views', 'light', async t => {
      await t.scrollTo('#incidents-table');
      await t.page.addStyleTag({ content: '.filters{display:none!important}' });
      await t.frame(900);
      for (const n of [1, 4, 5]) {
        await t.point(`.quick-btn:nth-child(${n})`); await t.click(); await t.frame(1700);
      }
    });
    await scene(browser, 'years', 'light', async t => {
      await t.scrollTo('#chart-heat', 70);
      await t.frame(900);
      const count = await t.page.$$eval('.heat tbody tr:nth-child(2) td', a => a.length);
      for (let i = 2; i <= count + 1; i++) {
        const sel = `.heat tbody tr:nth-child(2) > :nth-child(${i})`;
        await t.point(sel, i === 2 ? 9 : 3); await t.frame(420);
      }
      await t.frame(1200);
    });
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
