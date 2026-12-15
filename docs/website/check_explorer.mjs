// Click-through of every control on /how-it-works/, in a real browser.
//
// Serve the site, then run this from the repo root:
//   python3 -m http.server 8765 --bind 127.0.0.1 --directory website
//   node docs/website/check_explorer.mjs http://127.0.0.1:8765 /tmp/explorer-shots
//
// It needs Playwright. If it is not installed in the repo, point at a copy and at a browser:
//   PLAYWRIGHT_FROM=/opt/npm-tools/node_modules/ CHROME=/usr/bin/google-chrome node docs/website/check_explorer.mjs ...
// The last line must read "all N click-through checks passed". Screenshots land in the folder you gave.
//
// What a check expects is read from the data file, not typed here, so the checks follow the build.
// The list of checks was written on 15 Dec 2026, before the page was rebuilt on the focus view.
import { createRequire } from 'module';
import fs from 'fs';
const require = createRequire(process.env.PLAYWRIGHT_FROM || import.meta.url);
const { chromium } = require('playwright');
const [base, out] = process.argv.slice(2);
if (!base || !out) { console.log('usage: node docs/website/check_explorer.mjs <base url> <folder for screenshots>'); process.exit(2); }
fs.mkdirSync(out, { recursive: true });

const data = await (await fetch(base + '/assets/data/graph.json')).json();
const jobOf = fid => data.jobs.find(job => job.fid === fid);
const momentsOf = job => job.path.filter(number => job.nodes[number].a !== 'pass');
const waysOf = (job, number) => [...new Set(job.edges.filter(edge => edge[0] === number).map(edge => edge[1]))];
const sal = jobOf('sal1-main-01');
const salMoments = momentsOf(sal);
const momentNamed = name => salMoments.findIndex(number => sal.nodes[number].n === name) + 1;
const CODE = /\b[A-Z]{3,4}\d? (MAIN|SUB) \d+\b/;

const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME, args: ['--no-sandbox'] } : {});
const log = []; let fails = 0;
const check = (name, ok, got) => { if (!ok) fails++; log.push((ok ? 'PASS ' : 'FAIL ') + name + (ok || got === undefined ? '' : '  -> ' + JSON.stringify(got).slice(0, 420))); };

async function open(width, height, hash, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1, reducedMotion: opts.calm ? 'reduce' : 'no-preference' });
  if (opts.seen) await ctx.addInitScript(list => { if (!window.localStorage.getItem('af-explored')) window.localStorage.setItem('af-explored', JSON.stringify(list)); }, opts.seen);
  const page = await ctx.newPage();
  page.errors = [];
  page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) page.errors.push(m.text()); });
  page.on('pageerror', e => page.errors.push('PAGEERROR ' + e.message));
  if (opts.noData) await page.route('**/assets/data/graph.json', route => route.abort());
  await page.goto(base + '/how-it-works/' + (hash || ''), { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForSelector(opts.noData ? '#xp-status.xp-status--error' : '.xp-node.is-now', { timeout: 15000 });
  return page;
}
const jump = async (page, hash) => { await page.evaluate(h => { window.location.hash = h; }, hash); await page.waitForTimeout(60); };
const read = page => page.evaluate(() => {
  const text = id => { const node = document.getElementById(id); return node ? node.textContent.trim() : null; };
  const now = document.querySelector('.xp-step.is-now');
  return {
    title: text('xp-title'), name: text('xp-name'), kind: text('xp-kind'), count: text('xp-count'), hash: window.location.hash,
    backOff: document.getElementById('xp-back').disabled, next: text('xp-next-label'),
    step: now ? now.querySelector('.xp-step__t').textContent : null, stepNo: now ? +now.getAttribute('data-l') : -1,
    treeNow: [...document.querySelectorAll('#xp-tree [aria-current="true"]')].map(link => link.textContent.trim()),
    meta: text('xp-meta'), progress: text('xp-progress-count'), focus: document.activeElement ? document.activeElement.id : '',
    sideways: document.documentElement.scrollWidth > document.documentElement.clientWidth,
  };
});
const shot = (page, name) => page.screenshot({ path: `${out}/${name}.png` });

// ---------- 1. Desktop: the page, the address, stepping ----------
{
  const page = await open(1440, 900, '');
  let s = await read(page);
  check('opens on the first workflow of SAL-1 when the address names no job', s.title.includes(sal.job) && s.title.includes(sal.name), s.title);
  check('opens on moment 1, with Back switched off', s.count === 'Moment 1 of ' + salMoments.length && s.backOff, s);
  check('the middle panel names the node in the middle of the stage', s.name === sal.nodes[salMoments[0]].n && s.name === await page.textContent('.xp-node.is-now .xp-node__n'), s.name);
  check('the page has one main heading and the site header marks "How it works"', await page.evaluate(() => document.querySelectorAll('h1').length === 1 && !!document.querySelector('.desktop-nav a[aria-current="page"][href="/how-it-works/"]')));
  check('Replay and Pause are gone, and "Book a call" is still the one action', await page.evaluate(() => !document.getElementById('xp-replay') && !document.getElementById('xp-pause') && document.querySelectorAll('a[href^="https://cal.com/"]').length >= 2));
  check('the demo values of this journey are marked as demo', /^.*Demo enquiry E-0004/.test(s.meta), s.meta);

  await page.click('#xp-next');
  s = await read(page);
  check('Next goes to moment 2 and the address follows', s.count === 'Moment 2 of ' + salMoments.length && s.hash === '#/sal1/main-01/2' && !s.backOff, s);
  await page.keyboard.press('ArrowRight'); await page.keyboard.press('ArrowRight'); await page.keyboard.press('ArrowLeft');
  s = await read(page);
  check('the arrow keys step forward and back', s.count === 'Moment 3 of ' + salMoments.length, s.count);
  await page.click('#xp-back'); await page.click('#xp-back');
  s = await read(page);
  check('Back returns to moment 1, switches itself off and hands the focus to Next', s.backOff && s.focus === 'xp-next', s);

  // This step uses and Goes out, on real fields of the journey
  await jump(page, '#/sal1/main-01/' + momentNamed('Classify message'));
  let panes = await page.evaluate(() => ({ in: document.getElementById('xp-in').textContent, fresh: [...document.querySelectorAll('#xp-out li.is-new')].map(row => row.textContent), changed: document.querySelectorAll('#xp-out li.is-changed').length }));
  check('Goes out marks the new field of "Classify message" and shows its demo value', panes.fresh.some(row => row.includes(data.fields.classification) && row.includes('Demo:')), panes.fresh);
  check('"This step uses" names the message that "Classify message" reads, and says where it came from', panes.in.includes(data.fields.message) && /from (the form|step \d+: )/.test(panes.in), panes.in);
  const lines = await page.evaluate(() => ({ title: document.getElementById('xp-in-title').textContent, next: (document.querySelector('#xp-facts p.xp-nextuses') || {}).textContent || '', tip: document.getElementById('xp-next').title }));
  check('the panel is called "This step uses"', lines.title === 'This step uses', lines.title);
  check('the middle says what the next step will use, and the Next button says it too', /^Next step( uses)?: \S/.test(lines.next) && lines.tip.includes(lines.next.replace(/^Next step( uses)?: /, '')), lines);
  await jump(page, '#/sal1/main-01/' + momentNamed('Apply decision'));
  panes = await page.evaluate(() => [...document.querySelectorAll('#xp-out li.is-changed')].map(row => row.textContent));
  check('a field that was already there is marked "changed", not "new"', panes.some(row => row.includes(data.fields.outbound) && row.includes('changed')), panes);
  check('no panel needs its own scroll bar', await page.evaluate(() => [...document.querySelectorAll('.xp-pane')].every(pane => pane.scrollHeight <= pane.clientHeight + 1)));
  const folded = await page.evaluate(() => { const more = document.querySelector('#xp-in .xp-more'); if (!more) return null; const before = document.querySelectorAll('#xp-in li').length; more.focus(); more.click(); return { before, after: document.querySelectorAll('#xp-in li').length, used: document.querySelectorAll('#xp-in li.is-used').length, focus: document.activeElement.id, button: !!document.querySelector('#xp-in .xp-more') }; });
  check('"and N carried along" opens the whole record, marks what this step uses, and keeps the focus in that panel', !!folded && folded.after > folded.before && !folded.button && folded.focus === 'xp-in-title' && folded.used > 0, folded);
  await shot(page, 'desktop-sal1');

  // The last moment
  await jump(page, '#/sal1/main-01/999');
  s = await read(page);
  check('a moment number that is too big opens the last moment', s.count === `Moment ${salMoments.length} of ${salMoments.length}`, s.count);
  check('at the last moment Next says "Start again"', s.next === 'Start again', s.next);
  const then = await page.evaluate(() => { const link = document.querySelector('a.xp-then'); return link ? link.textContent : null; });
  check('the last moment offers the next workflow of the job', then && then.includes(jobOf('sal1-main-02').name), then);
  await page.click('#xp-next');
  check('"Start again" goes back to moment 1', (await read(page)).count === 'Moment 1 of ' + salMoments.length);

  // Old and odd addresses
  await jump(page, '#/sal1/main-01/3');
  check('an old link with a step number still opens the right job', (await read(page)).count === 'Moment 3 of ' + salMoments.length);
  await jump(page, '#/sal1/main-02');
  s = await read(page);
  check('the email journey shows an enquiry that arrived by email, marked as demo', /Demo enquiry E-0015/.test(s.meta), s.meta);

  await jump(page, '#/no-such-job');
  check('an address that names no job falls back to SAL-1', (await read(page)).title.includes(sal.job));
  await jump(page, '#/fin1');
  s = await read(page);
  check('an address that names only a job opens its first workflow at moment 1', s.title.includes(jobOf('fin1-main-01').job) && /^Moment 1 of/.test(s.count), s);
  check('no workflow code is shown on the page', !CODE.test(await page.evaluate(() => document.body.innerText)));
  check('the demo mark is shown only on the journey that has demo values', !/Demo/.test(s.meta), s.meta);
  await shot(page, 'desktop-fin1');
  check('no script error on the desktop pass', page.errors.length === 0, page.errors);
  await page.context().close();
}

// ---------- 2. The links from the pillar pages ----------
{
  const pages = ['social-media-automation', 'sales-automation', 'customer-support-automation', 'finance-document-automation', 'operations-automation'];
  const links = [];
  for (const name of pages) for (const match of (await (await fetch(`${base}/${name}/`)).text()).matchAll(/href="\/how-it-works\/#\/([a-z0-9]+)"/g)) links.push(match[1]);
  check('the five pillar pages hold 25 links to this page, one per job', links.length === 25 && new Set(links).size === 25, links.length);
  const page = await open(1440, 900, '');
  const wrong = [];
  for (const sid of links) {
    await jump(page, '#/' + sid);
    const s = await read(page);
    const job = data.jobs.find(j => j.sid === sid);
    if (!job || !s.title.includes(job.job) || !s.treeNow.includes(job.job) || !/^Moment 1 of/.test(s.count)) wrong.push(sid);
  }
  check('every one of the 25 links opens its own job at moment 1, marked in the tree', wrong.length === 0, wrong);
  // The systems map on the home page links to the same 25 jobs, so the check above covers its links too.
  const home = await (await fetch(`${base}/`)).text();
  const mapLinks = [...home.slice(home.indexOf('<!-- map:start'), home.indexOf('<!-- map:end -->')).matchAll(/href="\/how-it-works\/#\/([a-z0-9]+)"/g)].map(match => match[1]);
  check('the map on the home page holds the same 25 links, one per job', mapLinks.length === 25 && new Set(mapLinks).size === 25 && mapLinks.every(sid => links.includes(sid)), mapLinks.length);
  await page.context().close();
}

// ---------- 3. Choices, chips, faded nodes, the steps line ----------
{
  const page = await open(1440, 900, '');
  const ifAt = salMoments.findIndex(number => sal.nodes[number].q === 'if' && waysOf(sal, number).length === 2) + 1;
  await jump(page, '#/sal1/main-01/' + ifAt);
  let ways = await page.$$eval('.xp-ways button', buttons => buttons.map(button => button.textContent));
  check('a yes or no choice names its two ways', ways.length === 2 && ways.some(way => way.startsWith('Yes: ')) && ways.some(way => way.startsWith('No: ')), ways);
  const forkAt = salMoments.findIndex(number => waysOf(sal, number).length > 2) + 1;
  await jump(page, '#/sal1/main-01/' + forkAt);
  ways = await page.$$eval('.xp-ways button', buttons => buttons.map(button => ({ text: button.textContent, taken: button.classList.contains('is-taken'), to: +button.getAttribute('data-i') })));
  const fork = sal.nodes[salMoments[forkAt - 1]];
  check('a choice with more ways shows every way and marks the one taken', ways.length === waysOf(sal, salMoments[forkAt - 1]).length && ways.filter(way => way.taken).length === 1, ways);
  const other = ways.find(way => !way.taken);
  await page.click(`.xp-ways button[data-i="${other.to}"]`);
  let s = await read(page);
  check('pressing another way goes to that node and changes the path', s.name === sal.nodes[other.to].n, { want: sal.nodes[other.to].n, got: s.name, from: fork.n });
  check('after the way button is gone, the focus is on the name of the moment', s.focus === 'xp-name', s.focus);
  await shot(page, 'desktop-other-way');

  await jump(page, '#/sal1/main-01/' + forkAt);
  const faded = await page.evaluate(() => { const node = document.querySelector('.xp-node.is-off:not(.xp-node--pass)'); return node ? +node.getAttribute('data-i') : -1; });
  check('ways that are not taken stay on the stage, faded', faded > -1);
  await page.evaluate(i => document.querySelector(`.xp-node[data-i="${i}"] .xp-node__b`).click(), faded);
  check('pressing a faded node goes there', (await read(page)).name === sal.nodes[faded].n);

  await jump(page, '#/sal1/main-01/1');
  const last = sal.lanes.length - 1;
  await page.click(`.xp-step[data-l="${last}"]`);
  s = await read(page);
  const firstOfLast = salMoments.findIndex(number => sal.nodes[number].l === last) + 1;
  check('pressing a step in the steps line goes to its first moment', s.stepNo === last && s.count === `Moment ${firstOfLast} of ${salMoments.length}`, s);
  check('the steps line shows one bead for the current moment', await page.evaluate(() => document.querySelectorAll('.xp-step__dots i.is-now').length === 1));

  await page.waitForTimeout(700);   // let the camera finish its slide before measuring where things are
  const tabs = await page.evaluate(() => {
    const stage = document.getElementById('xp-stage').getBoundingClientRect();
    const open = [...document.querySelectorAll('.xp-node__b')].filter(button => button.tabIndex === 0);
    const farthest = [...document.querySelectorAll('.xp-node__b')].pop();
    farthest.focus();
    return { open: open.length, allOnStage: open.every(button => { const box = button.getBoundingClientRect(); return box.right > stage.left && box.left < stage.right; }),
             scrolled: document.getElementById('xp-stage').scrollLeft + document.getElementById('xp-stage').scrollTop };
  });
  check('only nodes on the stage are tab stops, and the stage never scrolls by itself', tabs.open > 0 && tabs.allOnStage && tabs.scrolled === 0, tabs);
  check('no script error in the choices pass', page.errors.length === 0, page.errors);
  await page.context().close();
}

// ---------- 4. The tree, the search, the back button ----------
{
  const page = await open(1440, 900, '');
  const pillars = [...new Set(data.jobs.map(job => job.gid))];
  check('the tree has five folders and lists 25 jobs', await page.evaluate(() => document.querySelectorAll('.xp-folder').length === 5 && document.querySelectorAll('#xp-tree a[data-key]').length === 25) && (await page.textContent('#xp-total')).trim() === '25 jobs');
  const salFlows = data.jobs.filter(job => job.sid === 'sal1');
  check('the open job lists its own workflows', await page.$$eval('#xp-tree a[data-flow]', links => links.length) === salFlows.length);
  await page.click('#xp-tree a[data-flow="sal1-main-02"]');
  let s = await read(page);
  check('picking a workflow in the tree opens it and marks it', s.title.includes(jobOf('sal1-main-02').name) && s.treeNow.includes(jobOf('sal1-main-02').name) && s.hash === '#/sal1/main-02/1', s);
  const lastPillar = pillars[pillars.length - 1];
  await page.click(`.xp-folder[data-group="${lastPillar}"] .xp-folder__head`);
  const opsJob = data.jobs.find(job => job.gid === lastPillar);
  await page.click(`#xp-tree a[data-key="${opsJob.sid}"]`);
  s = await read(page);
  check('opening another folder and picking a job opens that job', s.title.includes(opsJob.job) && s.treeNow.includes(opsJob.job), s.title);
  await page.goBack(); await page.waitForTimeout(80);
  check('the browser Back button returns to the workflow before', (await read(page)).title.includes(jobOf('sal1-main-02').name));

  await page.keyboard.press('Control+k');
  check('Ctrl K opens the search', await page.evaluate(() => document.getElementById('xp-search').open));
  await page.keyboard.type('invoice');
  let hits = await page.$$eval('.xp-hit', links => links.map(link => link.textContent));
  check('the search finds jobs by a plain word', hits.length > 0 && hits.some(hit => /invoice/i.test(hit) && /Job$/.test(hit)), hits.slice(0, 3));
  await page.keyboard.press('ArrowRight');
  check('the arrow keys do not step the job while the search is open', (await read(page)).title.includes(jobOf('sal1-main-02').name));
  await page.keyboard.press('Enter'); await page.waitForTimeout(80);
  s = await read(page);
  check('Enter opens the first result and closes the search', !(await page.evaluate(() => document.getElementById('xp-search').open)) && /invoice/i.test(s.title + (await page.textContent('#xp-does'))), s.title);
  await page.keyboard.press('Meta+k');
  const stepTitle = sal.lanes[3].t;
  await page.keyboard.type(stepTitle);
  hits = await page.$$eval('.xp-hit', links => links.map(link => ({ text: link.textContent, href: link.getAttribute('href') })));
  const stepHit = hits.find(hit => hit.href.startsWith('#/sal1/') && /Step$/.test(hit.text));
  check('Cmd K opens it too, and the search finds a step by its title', !!stepHit, hits.slice(0, 3));
  if (stepHit) {
    await page.click(`.xp-hit[href="${stepHit.href}"]`); await page.waitForTimeout(80);
    s = await read(page);
    check('a step result opens that step', s.step === stepTitle && s.title.includes(sal.job), s);
  }
  await page.keyboard.press('Control+k'); await page.keyboard.press('Escape');
  check('Esc closes the search', !(await page.evaluate(() => document.getElementById('xp-search').open)));
  check('no script error in the tree and search pass', page.errors.length === 0, page.errors);
  await page.context().close();
}

// ---------- 5. Laptop: the tree is a drawer, far neighbours wait on the edge ----------
{
  const page = await open(1100, 720, '');
  check('on a laptop the tree is put away', await page.evaluate(() => document.getElementById('xp-side').hidden));
  await page.click('#xp-menu');
  check('"All jobs" opens the tree as a drawer', await page.evaluate(() => { const side = document.getElementById('xp-side'); return !side.hidden && side.classList.contains('is-open') && document.getElementById('xp-menu').getAttribute('aria-expanded') === 'true'; }));
  await page.keyboard.press('Escape');
  check('Esc closes the drawer and gives the focus back', await page.evaluate(() => !document.getElementById('xp-side').classList.contains('is-open') && document.activeElement.id === 'xp-menu'));
  await page.click('#xp-menu');
  await page.click('#xp-tree a[data-key="sal2"]');
  let s = await read(page);
  check('picking a job in the drawer opens it and closes the drawer', s.title.includes(data.jobs.find(job => job.sid === 'sal2').job) && await page.evaluate(() => !document.getElementById('xp-side').classList.contains('is-open')), s.title);

  await jump(page, '#/sal1/main-01/1');
  let chip = null;
  for (let moment = 1; moment <= salMoments.length && !chip; moment += 1) {
    chip = await page.evaluate(() => { const peek = document.querySelector('.xp-peek'); if (!peek) return null; const stage = document.getElementById('xp-stage').getBoundingClientRect(), box = peek.getBoundingClientRect(); return { to: +peek.getAttribute('data-i'), text: peek.textContent, inside: box.left >= stage.left && box.right <= stage.right && box.top >= stage.top && box.bottom <= stage.bottom }; });
    if (!chip) await page.click('#xp-next');
  }
  check('a neighbour that does not fit waits as a chip inside the stage', !!chip && chip.inside && /^(Before|Next|Other way|Yes|No): /.test(chip.text), chip);
  if (chip) {
    await shot(page, 'laptop-chip');
    await page.click(`.xp-peek[data-i="${chip.to}"]`);
    check('pressing the chip goes to that node', (await read(page)).name === sal.nodes[chip.to].n);
  }
  check('the page fits the laptop screen from side to side', !(await read(page)).sideways);
  check('no script error on the laptop pass', page.errors.length === 0, page.errors);
  await page.context().close();
}

// ---------- 6. Phone ----------
{
  const page = await open(390, 800, '#/sal1/main-01/1');
  let dock = await page.evaluate(() => { const nav = document.getElementById('xp-nav'), box = nav.getBoundingClientRect(); return { docked: nav.classList.contains('is-docked'), fixed: getComputedStyle(nav).position === 'fixed', bottom: Math.round(box.bottom), top: Math.round(box.top) }; });
  check('on a phone Back and Next stay at the bottom of the screen', dock.docked && dock.fixed && dock.bottom <= 800 && dock.top >= 700, dock);
  await page.click('#xp-next');
  check('on a phone Next steps', (await read(page)).count === 'Moment 2 of ' + salMoments.length);
  await shot(page, 'phone-sal1');
  await page.context().close();

  const small = await open(360, 740, '#/sal1/main-01/1');
  const longest = data.jobs.reduce((a, b) => (b.lanes.length > a.lanes.length ? b : a));
  const sideways = [];
  for (const hash of ['#/sal1/main-01/1', '#/sal1/main-01/' + momentNamed('Classify message'), '#/sal1/main-01/999', `#/${longest.sid}/${longest.flow}/1`, `#/${longest.sid}/${longest.flow}/999`]) {
    await jump(small, hash);
    if ((await read(small)).sideways) sideways.push(hash);
  }
  check('at 360px wide nothing scrolls sideways', sideways.length === 0, sideways);
  check('no script error on the phone pass', small.errors.length === 0, small.errors);
  await small.context().close();
}

// ---------- 7. Motion switched off, and the data not loading ----------
{
  const page = await open(1440, 900, '#/sal1/main-01/2', { calm: true });
  await page.click('#xp-next');
  const motion = await page.evaluate(() => ({ world: getComputedStyle(document.getElementById('xp-world')).transitionDuration, track: getComputedStyle(document.getElementById('xp-track')).transitionDuration,
    ring: getComputedStyle(document.querySelector('.xp-ring')).animationName, wire: (document.querySelector('.xp-wire.is-live') ? getComputedStyle(document.querySelector('.xp-wire.is-live')).animationName : 'none') }));
  // The site's own rule for "reduce motion" leaves a transition of 0.01ms: nothing can be seen to move.
  const still = time => parseFloat(time) < 0.001;
  check('with "reduce motion" nothing slides or pulses', still(motion.world) && still(motion.track) && motion.ring === 'none' && motion.wire === 'none', motion);
  check('with "reduce motion" stepping still works', (await read(page)).count === 'Moment 3 of ' + salMoments.length);
  await page.context().close();

  const broken = await open(1440, 900, '', { noData: true });
  const state = await broken.evaluate(() => ({ title: document.getElementById('xp-title').textContent, status: document.getElementById('xp-status').textContent, shown: !document.getElementById('xp-status').hidden,
    tool: document.getElementById('xp-now').hidden && document.getElementById('xp-stage').hidden }));
  check('when the data does not load the page says so in plain words', state.shown && /could not be loaded/.test(state.status) && /did not load/.test(state.title) && state.tool, state);
  check('a failed load throws no script error', broken.errors.filter(text => !/graph\.json|HTTP|Failed to fetch|NetworkError|net::/.test(text)).length === 0, broken.errors);
  await broken.context().close();
}

// ---------- 8. What a visitor explored before still loads ----------
{
  const page = await open(1440, 900, '', { seen: ['sal1-main-01', 'fin1-main-01', 'core-sub-50', 'not-a-workflow'] });
  let s = await read(page);
  check('ticks saved by the older page still load (2 of 25 jobs)', s.progress === '2 / 25' && await page.evaluate(() => document.querySelector('#xp-tree a[data-key="sal1"]').classList.contains('is-seen')), s.progress);
  const sup = data.jobs.find(job => job.sid === 'sup1');
  await jump(page, `#/${sup.sid}/${sup.flow}/999`);
  s = await read(page);
  check('opening the last moment of a workflow ticks its job', s.progress === '3 / 25', s.progress);
  const kept = await page.evaluate(() => JSON.parse(window.localStorage.getItem('af-explored')));
  check('the ticks are kept under the same storage key', kept.includes(sup.fid) && kept.includes('sal1-main-01') && kept.includes('fin1-main-01'), kept);
  await page.reload(); await page.waitForSelector('.xp-node.is-now');
  check('the ticks are still there after a reload', (await read(page)).progress === '3 / 25');
  await page.context().close();
}

// ---------- 9. What the page tells analytics (no cookie, nothing about the visitor) ----------
{
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
  const page = await context.newPage();
  // a stand-in for the analytics library: it sends nothing, it only writes down what the page asks it to send
  await page.addInitScript(() => { window.__sent = []; window.posthog = new Proxy({ __SV: 1, capture: (name, props) => { window.__sent.push([name, props || {}]); } }, { get: (target, key) => (key in target ? target[key] : () => {}) }); });
  await page.route(/cal\.com/, route => route.fulfill({ status: 200, contentType: 'text/html', body: '<p>stand-in for the booking page</p>' }));
  await page.goto(base + '/how-it-works/#/sal1/main-01/1', { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForSelector('.xp-node.is-now');
  const names = async () => (await page.evaluate(() => window.__sent)).map(([name, props]) => name + ':' + (props.job || props.source_page || ''));
  check('opening a job tells analytics once which job was opened', (await names()).filter(name => name === 'explorer_job_opened:sal1-main-01').length === 1, await names());
  await page.evaluate(count => { for (let i = 1; i < count; i += 1) document.getElementById('xp-next').click(); }, salMoments.length);
  await page.waitForTimeout(80);
  await page.evaluate(() => { document.getElementById('xp-back').click(); document.getElementById('xp-next').click(); });
  check('reaching the last moment of a job tells analytics once', (await names()).filter(name => name === 'explorer_job_finished:sal1-main-01').length === 1, await names());
  await page.evaluate(() => { window.location.hash = '#/sal1/main-02/1'; });
  await page.waitForTimeout(80);
  check('a second job is told as a second opening', (await names()).filter(name => name.startsWith('explorer_job_opened:')).length === 2, await names());
  await page.evaluate(() => { const link = document.querySelector('.cta-band .button, .desktop-nav .nav-cta'); link.addEventListener('click', event => event.preventDefault()); link.click(); });
  check('"Book a call" on this page tells analytics that it was pressed here', (await names()).includes('cta_clicked:/how-it-works/'), await names());
  const kept = await page.evaluate(() => ({ cookie: document.cookie, keys: Object.keys(window.localStorage).concat(Object.keys(window.sessionStorage)) }));
  check('telling analytics leaves no cookie, and the browser keeps only the page\'s own list of jobs already opened', kept.cookie === '' && (await context.cookies()).length === 0 && kept.keys.every(key => key === 'af-explored'), kept);
  const sent = await page.evaluate(() => window.__sent.filter(([name]) => name.startsWith('explorer_')).map(([, props]) => Object.keys(props).sort().join(',')));
  check('the explorer events carry only the job and counts, nothing about the visitor', sent.length === 3 && sent.every(keys => /^(job|job_name|moments|order)(,(job|job_name|moments|order))*$/.test(keys)), sent);
  await context.close();
}

await browser.close();
console.log(log.join('\n'));
console.log(fails ? `${fails} of ${log.length} click-through checks FAILED` : `all ${log.length} click-through checks passed`);
process.exit(fails ? 1 : 0);
