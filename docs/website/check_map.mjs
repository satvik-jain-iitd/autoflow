// check_map.mjs - looks at the systems map on the home page in a real browser.
//
// Serve the site first, then run:
//   python3 -m http.server 8765 --bind 127.0.0.1 --directory website
//   node docs/website/check_map.mjs http://127.0.0.1:8765
//
// It needs Playwright and Chrome. Say where they are:
//   PLAYWRIGHT_FROM=/path/to/node_modules CHROME=/path/to/chrome
// The last line must be "all map checks passed".
import { createRequire } from 'module';
const require = createRequire((process.env.PLAYWRIGHT_FROM || process.cwd() + '/node_modules') + '/');
const { chromium } = require('playwright');

const base = process.argv[2];
if (!base) { console.log('usage: node docs/website/check_map.mjs <base url>'); process.exit(2); }

// Pass marks, fixed on 15 Dec 2026 before the map was built.
const PILLARS = 5, JOBS = 25, WIDTHS = [320, 360, 390, 414, 560, 768, 900, 1024, 1100, 1280, 1366, 1400, 1440, 1536, 1920], SMALLEST_TEXT = 13, SMALLEST_TARGET = 24;

const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME, args: ['--no-sandbox'] } : {});
const log = []; let fails = 0;
const check = (name, ok, got) => { if (!ok) fails++; log.push((ok ? 'PASS ' : 'FAIL ') + name + (ok || got === undefined ? '' : '  -> ' + JSON.stringify(got).slice(0, 380))); };

const look = page => page.evaluate(() => {
  const map = document.getElementById('map');
  if (!map) return null;
  const box = element => element.getBoundingClientRect();
  const columns = [...map.querySelectorAll('.sysmap__col')];
  const jobs = [...map.querySelectorAll('.sysmap__col ul a')];
  const blocks = [...map.querySelectorAll('.sysmap-core__block')];
  const texts = [...map.querySelectorAll('*')].filter(e => e.children.length === 0 && e.textContent.trim() && e.getClientRects().length);
  const tops = [...new Set(columns.map(column => Math.round(box(column).top)))];
  return {
    heading: (map.querySelector('h2') || {}).textContent || '',
    columns: columns.length, perColumn: columns.map(column => column.querySelectorAll('ul a').length),
    jobs: jobs.map(a => a.getAttribute('href')), blocks: blocks.length,
    stated: Number((map.textContent.match(/(\d+) shared blocks/) || [])[1] || 0),
    rows: tops.length, firstRow: columns.filter(column => Math.round(box(column).top) === tops[0]).length,
    smallestText: Math.min(...texts.map(e => parseFloat(getComputedStyle(e).fontSize))),
    smallestTarget: Math.min(...jobs.map(a => box(a).height)),
    // a job name that takes two lines is taller than one line of its text
    wrapped: jobs.filter(a => { const range = document.createRange(); range.selectNodeContents(a); return range.getClientRects().length > 1 && new Set([...range.getClientRects()].map(r => Math.round(r.top))).size > 1; }).map(a => a.textContent.trim()),
    widest: Math.max(...[map, ...map.querySelectorAll('*')].map(e => box(e).right)),
    pageOver: document.documentElement.scrollWidth - window.innerWidth, inner: window.innerWidth,
    noName: [...map.querySelectorAll('a')].filter(a => !a.textContent.trim()).length,
  };
});

// ---------- 1. the map as a visitor on a desktop sees it ----------
{
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  const errors = []; page.on('pageerror', e => errors.push(e.message)); page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
  await page.goto(base + '/', { waitUntil: 'load' });
  const s = await look(page);
  check('the home page has the map', !!s);
  if (s) {
    check(`the map has ${PILLARS} columns with ${JOBS / PILLARS} jobs each`, s.columns === PILLARS && s.perColumn.every(n => n === JOBS / PILLARS), s.perColumn);
    check(`the map has ${JOBS} job links, each to its own job on /how-it-works/`, s.jobs.length === JOBS && new Set(s.jobs).size === JOBS && s.jobs.every(href => /^\/how-it-works\/#\/[a-z]+\d$/.test(href)), s.jobs.length);
    check('the Core row shows as many blocks as its heading says', s.blocks > 0 && s.blocks === s.stated, { blocks: s.blocks, stated: s.stated });
    check('on a desktop the five pillars stand side by side', s.rows === 1 && s.firstRow === PILLARS, { rows: s.rows, firstRow: s.firstRow });
    check('every link in the map has words', s.noName === 0, s.noName);
  }
  // every link can be reached with the Tab key
  const reached = await page.evaluate(() => { const map = document.getElementById('map'); return map ? [...map.querySelectorAll('a')].filter(a => a.tabIndex >= 0 && !a.hasAttribute('disabled')).length : 0; });
  check('every link in the map can be reached with the keyboard', s && reached === s.jobs.length + PILLARS, reached);
  // the menu opens the explorer
  const how = await page.evaluate(() => [...document.querySelectorAll('header a')].filter(a => a.textContent.trim() === 'How it works').map(a => a.getAttribute('href')));
  check('the menu item "How it works" points to /how-it-works/', how.length > 0 && how.every(href => href === '/how-it-works/'), how);
  await page.click('header .desktop-nav a[href="/how-it-works/"]', { timeout: 3000 }).catch(() => {});
  await page.waitForSelector('.xp-node.is-now', { timeout: 8000 }).catch(() => {});
  check('clicking it opens the explorer', /\/how-it-works\/$/.test(new URL(page.url()).pathname) && await page.locator('.xp-node.is-now').count() > 0, page.url());
  check('no script error on the home page', errors.length === 0, errors);
  await page.context().close();
}

// ---------- 2. a job link opens its job ----------
{
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  await page.goto(base + '/', { waitUntil: 'load' });
  const first = page.locator('#map .sysmap__col ul a').first();
  if (await first.count() === 0) check('a click on a job in the map opens that job in the explorer, under the same name', false, 'no job link in the map');
  else {
    const [href, name] = [await first.getAttribute('href'), (await first.textContent()).trim()];
    await first.click();
    await page.waitForSelector('.xp-node.is-now', { timeout: 15000 }).catch(() => {});
    const title = await page.locator('#xp-title').textContent({ timeout: 3000 }).catch(() => '');
    check('a click on a job in the map opens that job in the explorer, under the same name', page.url().endsWith(href) && title.includes(name), { href, name, title });
  }
  await page.context().close();
}

// ---------- 3. every width ----------
{
  const bad = [];
  for (const width of WIDTHS) {
    const page = await (await browser.newContext({ viewport: { width, height: 900 } })).newPage();
    await page.goto(base + '/', { waitUntil: 'load' });
    const s = await look(page);
    if (!s || s.pageOver > 0 || s.widest > s.inner + 0.5 || s.smallestText < SMALLEST_TEXT || s.smallestTarget < SMALLEST_TARGET || s.wrapped.length) bad.push({ width, over: s && s.pageOver, widest: s && Math.round(s.widest), text: s && s.smallestText, target: s && Math.round(s.smallestTarget), wrapped: s && s.wrapped.slice(0, 3) });
    if (width === 390) check('on a phone the pillars stand one under the other', s && s.rows === PILLARS, s && s.rows);
    await page.context().close();
  }
  check(`from ${WIDTHS[0]}px to ${WIDTHS[WIDTHS.length - 1]}px nothing in the map is wider than the screen, no text is under ${SMALLEST_TEXT}px, no job link is lower than ${SMALLEST_TARGET}px and no job name takes two lines`, bad.length === 0, bad);
}

// ---------- 4. without JavaScript ----------
{
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 }, javaScriptEnabled: false })).newPage();
  await page.goto(base + '/', { waitUntil: 'load' });
  const jobs = await page.locator('#map .sysmap__col ul a').count();
  const shown = await page.locator('#map .sysmap__col ul a').first().isVisible().catch(() => false);
  check('the map shows all its jobs with JavaScript switched off', jobs === JOBS && shown, { jobs, shown });
  await page.context().close();
}

await browser.close();
console.log(log.join('\n'));
console.log(fails ? `\n${fails} map check(s) FAILED` : `\nall ${log.length} map checks passed`);
process.exit(fails ? 1 : 0);
