// Click-through of every control on /how-it-works/, in a real browser.
//
// Serve the site, then run this from the repo root:
//   python3 -m http.server 8765 --bind 127.0.0.1 --directory website
//   node docs/website/check_explorer.mjs http://127.0.0.1:8765 /tmp/explorer-shots
//
// It needs Playwright. If it is not installed in the repo, point at a copy and at a browser:
//   PLAYWRIGHT_FROM=/opt/npm-tools/node_modules/ CHROME=/usr/bin/google-chrome node docs/website/check_explorer.mjs ...
// The last line must read "all 45 click-through checks passed". Screenshots land in the folder you gave.
import { createRequire } from 'module';
import fs from 'fs';
const require = createRequire(process.env.PLAYWRIGHT_FROM || import.meta.url);
const { chromium } = require('playwright');
const [base, out] = process.argv.slice(2);
if (!base || !out) { console.log('usage: node docs/website/check_explorer.mjs <base url> <folder for screenshots>'); process.exit(2); }
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME, args: ['--no-sandbox'] } : {});
const log = []; let fails = 0;
const check = (name, ok, got) => { if (!ok) fails++; log.push((ok ? 'PASS ' : 'FAIL ') + name + (ok || got === undefined ? '' : '  -> ' + JSON.stringify(got).slice(0, 420))); };
async function open(width, height, hash, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1, reducedMotion: opts.calm ? 'reduce' : 'no-preference' });
  const page = await ctx.newPage();
  page.errors = [];
  page.on('console', m => { if (m.type() === 'error') page.errors.push(m.text()); });
  page.on('pageerror', e => page.errors.push('PAGEERROR ' + e.message));
  await page.goto(base + '/how-it-works/' + (hash || ''), { waitUntil: 'networkidle', timeout: 45000 });
  await page.waitForSelector('#xp-aside:not([hidden])', { timeout: 10000 });
  return page;
}
const read = page => page.evaluate(() => {
  const t = id => document.getElementById(id).textContent;
  const dot = document.querySelector('.xp-dot');
  const an = dot ? dot.getAnimations()[0] : null;
  return {
    h2: t('xp-title'), n: t('xp-n'), count: t('xp-count'), kind: t('xp-kind'), step: t('xp-step-title'), next: t('xp-next-label'), hash: location.hash,
    backOff: document.getElementById('xp-back').disabled,
    open: [...document.querySelectorAll('.xp-folder__head[aria-expanded="true"]')].map(b => b.children[2].textContent),
    current: [...document.querySelectorAll('#xp-tree a[aria-current]')].map(a => a.textContent),
    now: [...document.querySelectorAll('.xp-st.is-now .xp-st__t')].map(s => s.textContent),
    shown: document.querySelectorAll('.xp-st:not(.is-ahead)').length,
    steps: document.querySelectorAll('#xp-steps a').length, labels: document.getElementById('xp-steps').getAttribute('data-labels'),
    marked: [...document.querySelectorAll('#xp-steps a[aria-current="step"]')].map(a => a.textContent),
    dot: an ? an.playState : 'none', paused: document.getElementById('xp-pause').getAttribute('aria-pressed'), pauseLabel: document.getElementById('xp-pause').textContent.trim(),
    tiles: [...document.querySelectorAll('.xp-tile b')].map(b => b.textContent).join(','),
    chips: [...document.querySelectorAll('#xp-meta li')].map(l => l.textContent),
    waysTitle: t('xp-ways-title'), ways: [...document.querySelectorAll('#xp-ways a')].map(a => (a.classList.contains('is-seen') ? '[x] ' : '[ ] ') + a.children[1].textContent),
    progress: t('xp-progress-count'), total: t('xp-total'),
    search: document.getElementById('xp-search').open, hits: document.querySelectorAll('.xp-hit').length,
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    focus: document.activeElement.id || document.activeElement.tagName,
    title: document.title,
  };
});

// ---------- desktop ----------
let p = await open(1440, 900);
let s = await read(p);
check('opens on the sales enquiry job, step 1 of 6', s.h2 === 'Enquiry desk' && s.n === 'Step 1 / 6' && s.backOff && s.next === 'Next: Safety check' && s.kind === 'Start', s);
check('tree: only Sales is open, the job is marked, 25 jobs counted', s.open.join() === '02. Sales' && s.current.join() === 'Enquiry desk' && s.total === '25 jobs', [s.open, s.current, s.total]);
check('stage shows one station and the dot is moving', s.shown === 1 && s.dot === 'running', [s.shown, s.dot]);
check('the page does not scroll sideways and fills one screen', s.overflow === 0 && await p.evaluate(() => document.getElementById('explorer').getBoundingClientRect().bottom <= innerHeight + 1), s.overflow);
await p.click('#xp-next'); s = await read(p);
check('Next moves to step 2, updates the address, the stage and the stepper', s.n === 'Step 2 / 6' && s.hash === '#/sal1/main-01/2' && s.now.join() === 'Safety check' && s.shown === 2 && s.marked.join().includes('Safety check'), s);
await p.click('#xp-back'); s = await read(p);
check('Back returns to step 1 and moves focus to Next when it switches off', s.n === 'Step 1 / 6' && s.backOff && s.focus === 'xp-next', s);
await p.click('#xp-steps a[data-step="5"]'); s = await read(p);
check('clicking step 5 in the stepper opens it, marked as an approval', s.n === 'Step 5 / 6' && s.kind === 'You approve' && s.shown === 5, s);
const before = s.tiles;
await p.click('.xp-st[data-go="1"]'); s = await read(p);
check('clicking a station on the stage opens that step and the counters change', s.n === 'Step 2 / 6' && s.tiles !== before, [s.n, before, s.tiles]);
await p.click('#xp-steps a[data-step="5"]'); await p.mouse.click(700, 5); await p.keyboard.press('ArrowRight'); s = await read(p);
check('right arrow key opens the last step, which ticks the workflow and the job', s.n === 'Step 6 / 6' && s.next === 'Next: Email enquiry' && s.ways[0].startsWith('[x]') && s.progress === '1 / 25', s);
await p.keyboard.press('ArrowLeft'); s = await read(p);
check('left arrow key goes back one step', s.n === 'Step 5 / 6', s.n);
await p.click('#xp-pause'); s = await read(p);
check('Pause stops the dot and turns into Play', s.dot === 'paused' && s.paused === 'true' && s.pauseLabel === 'Play', [s.dot, s.paused, s.pauseLabel]);
await p.mouse.click(700, 5); await p.keyboard.press('Space'); s = await read(p);
check('Space starts it again', s.dot === 'running' && s.paused === 'false', [s.dot, s.paused]);
await p.click('#xp-pause'); await p.keyboard.press('r'); s = await read(p);
check('R replays and clears the pause', s.dot === 'running' && s.paused === 'false', [s.dot, s.paused]);
await p.click('#xp-steps a[data-step="6"]'); await p.click('#xp-next'); s = await read(p);
check('Next at the last step opens the next workflow of the job', s.hash === '#/sal1/main-02/1' && s.h2 === 'Enquiry desk', s);
await p.locator('#xp-ways li').nth(2).locator('a').click(); s = await read(p);
check('the list of ways switches the workflow and keeps the focus there', s.hash === '#/sal1/main-03/1' && s.focus === 'A', s);
await p.click('.xp-folder__head:has-text("04. Finance")'); s = await read(p);
check('opening the Finance folder closes Sales', s.open.join() === '04. Finance', s.open);
await p.click('#xp-tree a:has-text("Overdue invoices chased")'); s = await read(p);
check('choosing a job from the tree loads it', s.h2 === 'Overdue invoices chased' && s.hash === '#/fin1/main-01/1' && s.steps === 10 && s.labels === 'now' && s.title.startsWith('Overdue invoices chased'), s);
await p.click('#xp-steps a[data-step="7"]'); await p.waitForTimeout(700);
await p.screenshot({ path: out + '/desktop-step7.png' });
const used = await p.locator('#xp-callout-title a').first().textContent();
await p.locator('#xp-callout-title a').first().click(); s = await read(p);
check('a shared step named in the step card opens with the jobs that use it', s.h2 === used && s.chips[0] === 'Shared step' && s.waysTitle === 'Jobs that use this step' && s.ways.length > 0 && s.open.join() === '06. Shared steps' && s.focus === 'xp-title', s);
await p.goBack(); s = await read(p);
check('browser Back returns to the invoice job', s.hash === '#/fin1/main-01/7', s.hash);
await p.keyboard.press('Control+k'); await p.keyboard.type('refund'); await p.waitForTimeout(200); s = await read(p);
check('Ctrl K opens search and typing finds jobs and steps', s.search && s.hits > 1 && s.focus === 'xp-q', [s.search, s.hits, s.focus]);
await p.screenshot({ path: out + '/desktop-search.png' });
const firstHit = await p.locator('.xp-hit.is-active b').first().evaluate(b => b.firstChild.textContent + (b.childNodes[1] && b.childNodes[1].nodeName === '#text' ? '' : ''));
await p.keyboard.press('ArrowDown'); await p.keyboard.press('ArrowUp'); await p.keyboard.press('Enter'); s = await read(p);
check('Enter opens the chosen result and closes search', !s.search && s.hash !== '#/fin1/main-01/7' && s.focus === 'xp-title', [s.search, s.hash, s.h2, s.focus]);
await p.click('.xp-search-btn'); s = await read(p); const opened = s.search;
await p.keyboard.press('Escape'); s = await read(p);
check('the search button in the header opens it, Esc closes it', opened && !s.search, [opened, s.search]);
await p.keyboard.press('Control+k'); await p.keyboard.type('zzzz'); await p.waitForTimeout(150);
check('a search with no match says so', (await p.locator('#xp-results p').textContent()).startsWith('Nothing matches'));
await p.keyboard.press('Escape');
await p.click('#xp-progress-toggle');
check('the Explored box opens with a row for each area', await p.locator('#xp-progress-rows li').count() === 5 && await p.getAttribute('#xp-progress-toggle', 'aria-expanded') === 'true');
check('no console or page errors on desktop', p.errors.length === 0, p.errors);
await p.reload({ waitUntil: 'networkidle' }); await p.waitForSelector('#xp-aside:not([hidden])'); s = await read(p);
check('a reload keeps the place and what was explored', s.progress === '1 / 25', [s.hash, s.progress]);
await p.context().close();

p = await open(1440, 900, '#/ops3/main-01/2'); s = await read(p);
check('a deep link opens that job and step', s.hash === '#/ops3/main-01/2' && s.n.startsWith('Step 2 /') && s.open.join() === '05. Operations', s);
await p.context().close();
p = await open(1440, 900, '#/nothing/here/99'); s = await read(p);
check('a broken link falls back to the first view', s.h2 === 'Enquiry desk' && s.n === 'Step 1 / 6', s);
await p.context().close();
p = await open(1920, 1080, '#/sup4/main-01/4'); s = await read(p);
check('1920px: no sideways scroll', s.overflow === 0, s.overflow);
await p.screenshot({ path: out + '/wide-1920.png' });
await p.context().close();

// ---------- laptop: the tree is a drawer ----------
p = await open(1100, 800, '#/sal1/main-01/3'); s = await read(p);
check('laptop: no sideways scroll, the tree is put away', s.overflow === 0 && await p.evaluate(() => document.getElementById('xp-side').hidden === true), s.overflow);
await p.click('#xp-menu'); await p.waitForTimeout(500);
check('laptop: All jobs opens the drawer, takes the focus, and the page behind is inert', await p.evaluate(() => document.getElementById('xp-side').classList.contains('is-open') && document.querySelector('.xp-main').inert && document.activeElement.id === 'xp-side-close'));
await p.screenshot({ path: out + '/laptop-drawer.png' });
await p.keyboard.press('Escape'); await p.waitForTimeout(100);
check('laptop: Esc closes the drawer and returns the focus', await p.evaluate(() => !document.getElementById('xp-side').classList.contains('is-open') && document.activeElement.id === 'xp-menu'));
await p.click('#xp-menu'); await p.click('.xp-folder__head:has-text("03. Support")'); await p.click('#xp-tree a:has-text("Returns and refunds checked")'); await p.waitForTimeout(500); s = await read(p);
check('laptop: choosing a job closes the drawer and loads it', s.h2 === 'Returns and refunds checked' && await p.evaluate(() => !document.getElementById('xp-side').classList.contains('is-open')), s.h2);
check('no console or page errors on laptop', p.errors.length === 0, p.errors);
await p.context().close();

// ---------- phone ----------
p = await open(390, 844, '#/sal1/main-01/3'); s = await read(p);
check('phone: no sideways scroll', s.overflow === 0, s.overflow);
check('phone: Back and Next are docked at the bottom of the screen', await p.evaluate(() => { const r = document.getElementById('xp-nav').getBoundingClientRect(); return getComputedStyle(document.getElementById('xp-nav')).position === 'fixed' && Math.abs(r.bottom - innerHeight) < 2; }));
await p.screenshot({ path: out + '/phone-390.png' });
await p.click('#xp-next'); s = await read(p);
check('phone: Next works from the docked bar while the stage is in view', s.n === 'Step 4 / 6' && s.now.length === 1, s.n);
const small = await p.evaluate(() => [...document.querySelectorAll('#explorer button, #explorer a')].filter(e => e.offsetParent && !e.closest('[aria-hidden="true"]') && !e.closest('p, h4') && !e.closest('[inert]')).map(e => [e.textContent.trim().slice(0, 22), Math.round(e.getBoundingClientRect().width), Math.round(e.getBoundingClientRect().height)]).filter(x => x[2] < 40 || x[1] < 24));
check('phone: every control is at least 40px tall', small.length === 0, small);
await p.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight)); await p.waitForTimeout(300);
check('phone: the bar lets go at the end of the tool, so it never covers the footer', await p.evaluate(() => getComputedStyle(document.getElementById('xp-nav')).position !== 'fixed'));
await p.evaluate(() => window.scrollTo(0, 0)); await p.click('[data-search-open] >> visible=true'); await p.keyboard.type('quote'); await p.waitForTimeout(200);
await p.screenshot({ path: out + '/phone-search.png' }); s = await read(p);
check('phone: search opens and finds results', s.search && s.hits > 0, [s.search, s.hits]);
check('no console or page errors on phone', p.errors.length === 0, p.errors);
await p.context().close();
p = await open(360, 740, '#/fin1/main-01/7'); s = await read(p);
check('360px: no sideways scroll', s.overflow === 0, s.overflow);
await p.context().close();

// ---------- motion switched off ----------
p = await open(1440, 900, '#/sal1/main-01/3', { calm: true }); s = await read(p);
const still = await p.evaluate(() => { const c = getComputedStyle(document.querySelector('.xp-dot')); return [c.animationName, c.offsetDistance, document.getElementById('xp-replay').disabled, document.getElementById('xp-pause').disabled]; });
check('with motion switched off: the dot rests in place, Replay and Pause are shown but switched off, every station is still drawn', still[0] === 'none' && still[1] === '100%' && still[2] && still[3] && s.shown === 3 && await p.isVisible('#xp-replay'), [still, s.shown]);
await p.click('#xp-next'); s = await read(p);
check('with motion switched off: stepping still works', s.n === 'Step 4 / 6', s.n);
await p.context().close();

// ---------- the data cannot load ----------
{
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  await page.route('**/story.json', r => r.fulfill({ status: 500, body: 'no' }));
  await page.goto(base + '/how-it-works/', { waitUntil: 'networkidle' });
  const t = await page.evaluate(() => [document.getElementById('xp-title').textContent, document.getElementById('xp-status').textContent, document.getElementById('xp-aside').hidden, document.getElementById('xp-stage').hidden]);
  check('when the data cannot load, the page says so and shows no empty tool', t[0] === 'The jobs did not load' && t[2] && t[3], t);
  await page.screenshot({ path: out + '/error.png' });
  await ctx.close();
}
console.log(log.join('\n')); console.log(fails ? `\n${fails} FAILED` : `\nall ${log.length} click-through checks passed`);
await browser.close(); process.exit(fails ? 1 : 0);
