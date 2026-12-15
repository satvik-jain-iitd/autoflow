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
// Size marks for the map with the two tables, fixed on 15 Dec 2026 before the tables were built.
const TALLEST_MAP_DESKTOP = 1260, TALLEST_MAP_PHONE = 3300, KEY_TO_TABLE = 48;

const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME, args: ['--no-sandbox'] } : {});
const log = []; let fails = 0;
const check = (name, ok, got) => { if (!ok) fails++; log.push((ok ? 'PASS ' : 'FAIL ') + name + (ok || got === undefined ? '' : '  -> ' + JSON.stringify(got).slice(0, 380))); };

const look = page => page.evaluate(() => {
  const map = document.getElementById('map');
  if (!map) return null;
  const box = element => element.getBoundingClientRect();
  const columns = [...map.querySelectorAll('.sysmap__col')];
  const jobs = [...map.querySelectorAll('.sysmap__col ul a')];
  const blocks = [...map.querySelectorAll('.sysmap-core__block, .sysmap-use__row')];
  const panel = map.querySelector('.sysmap-core');
  const tables = [...map.querySelectorAll('table.sysmap-use')];
  const shown = element => { const r = box(element); return r.width > 2 && r.height > 2 && getComputedStyle(element).visibility !== 'hidden'; };
  const cells = tables.flatMap(table => [...table.querySelectorAll('tbody td')]);
  const key = map.querySelector('.sysmap-use__key');
  // a dot must sit under the head of its own column
  const dotsOff = tables.flatMap(table => {
    const heads = [...table.querySelectorAll('thead th.sysmap-use__pillar')].map(box);
    return [...table.querySelectorAll('tbody tr')].flatMap(row => [...row.querySelectorAll('td')].map((cell, index) => {
      const dot = cell.querySelector('.sysmap-use__dot'); if (!dot || !heads[index]) return null;
      const middle = (box(dot).left + box(dot).right) / 2;
      return middle >= heads[index].left - 0.5 && middle <= heads[index].right + 0.5 ? null : row.querySelector('th').textContent.trim();
    }).filter(Boolean));
  });
  const cutRows = panel ? tables.flatMap(table => [...table.querySelectorAll('tr')].filter(row => {
    const r = box(row), p = box(panel), head = row.querySelector('th[scope="row"]');
    return r.right > p.right + 0.5 || r.left < p.left - 0.5 || (head && head.scrollWidth > head.clientWidth + 1);
  }).map(row => row.textContent.trim().slice(0, 30))) : [];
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
    pillarNames: columns.map(column => (column.querySelector('h3 a') || {}).textContent || ''),
    tables: tables.length,
    heads: tables.map(table => [...table.querySelectorAll('thead th.sysmap-use__pillar')].map(th => th.textContent.replace(/\s+/g, ' ').trim())),
    namesShown: tables.flatMap(table => [...table.querySelectorAll('.sysmap-use__name')]).filter(shown).length,
    numbersShown: tables.flatMap(table => [...table.querySelectorAll('.sysmap-use__num')]).filter(shown).length,
    cells: cells.length, silentCells: cells.filter(cell => !cell.textContent.trim()).length,
    dots: map.querySelectorAll('.sysmap-use__dot').length, dotsOff, cutRows,
    keyShown: !!key && shown(key), keyGap: key && tables[0] ? Math.round(box(tables[0]).top - box(key).bottom) : null,
    mapHeight: Math.round(box(map).height),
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
    check('the panel has two tables, and each column head names its pillar', s.tables === 2 && s.heads.every(heads => heads.length === PILLARS && heads.every((head, index) => head.includes(s.pillarNames[index].trim()))), s.heads);
    check('every cell of the tables has words behind its dot or its gap, for a screen reader', s.cells > 0 && s.silentCells === 0, { cells: s.cells, silent: s.silentCells });
    check('every dot sits under the head of its own pillar', s.dots > 0 && s.dotsOff.length === 0, { dots: s.dots, off: s.dotsOff });
    check('on a wide screen the column heads show the pillar names in full', s.namesShown === 2 * PILLARS && s.numbersShown === 0, { names: s.namesShown, numbers: s.numbersShown });
    check(`the map is at most ${TALLEST_MAP_DESKTOP}px tall at 1440px wide`, s.mapHeight <= TALLEST_MAP_DESKTOP, s.mapHeight);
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
    if (!s || s.pageOver > 0 || s.widest > s.inner + 0.5 || s.smallestText < SMALLEST_TEXT || s.smallestTarget < SMALLEST_TARGET || s.wrapped.length || s.tables !== 2 || s.cutRows.length || s.silentCells || s.dotsOff.length) bad.push({ width, over: s && s.pageOver, widest: s && Math.round(s.widest), text: s && s.smallestText, target: s && Math.round(s.smallestTarget), wrapped: s && s.wrapped.slice(0, 3), tables: s && s.tables, cut: s && s.cutRows.slice(0, 3), silent: s && s.silentCells, dotsOff: s && s.dotsOff.slice(0, 3) });
    if (width === 390) {
      check('on a phone the pillars stand one under the other', s && s.rows === PILLARS, s && s.rows);
      check(`on a phone the column heads are the numbers 1 to ${PILLARS}, and the line that explains them sits right at the tables`, s && s.numbersShown === 2 * PILLARS && s.keyShown && s.keyGap !== null && s.keyGap >= 0 && s.keyGap <= KEY_TO_TABLE, s && { numbers: s.numbersShown, keyShown: s.keyShown, keyGap: s.keyGap });
      check(`the map is at most ${TALLEST_MAP_PHONE}px tall at 390px wide`, s && s.mapHeight <= TALLEST_MAP_PHONE, s && s.mapHeight);
    }
    await page.context().close();
  }
  check(`from ${WIDTHS[0]}px to ${WIDTHS[WIDTHS.length - 1]}px nothing in the map is wider than the screen, no text is under ${SMALLEST_TEXT}px, no job link is lower than ${SMALLEST_TARGET}px, no job name takes two lines, and no table row is cut off or without words`, bad.length === 0, bad);
}

// ---------- 4. without JavaScript ----------
{
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 }, javaScriptEnabled: false })).newPage();
  await page.goto(base + '/', { waitUntil: 'load' });
  const jobs = await page.locator('#map .sysmap__col ul a').count();
  const shown = await page.locator('#map .sysmap__col ul a').first().isVisible().catch(() => false);
  check('the map shows all its jobs with JavaScript switched off', jobs === JOBS && shown, { jobs, shown });
  const tables = await page.locator('#map table.sysmap-use').count();
  const tableShown = await page.locator('#map table.sysmap-use').first().isVisible().catch(() => false);
  check('the two tables show with JavaScript switched off', tables === 2 && tableShown, { tables, tableShown });
  await page.context().close();
}

await browser.close();
console.log(log.join('\n'));
console.log(fails ? `\n${fails} map check(s) FAILED` : `\nall ${log.length} map checks passed`);
process.exit(fails ? 1 : 0);
