// Comprehensive Playwright test for redesigned /experience/ interactive SVG workflow explorer:
// CSP compliance, immediate above-the-fold explorer, 5 pillars / 25 systems / 22 CORE workflows,
// SVG node & directional edge rendering, clickable nodes with node-specific inspector explanations,
// branch selection changing active SVG path & connection-derived timeline,
// MAIN -> SUB -> return-to-parent drill-down, pan/zoom/fullscreen, mobile sidebar drawer,
// keyboard nav, reduced motion, and responsive widths (320..1920) with zero horizontal overflow.
import { createRequire } from 'module';
import http from 'http';
import fs from 'fs';
import path from 'path';

const homeDir = process.env.HOME || process.env.USERPROFILE;
const require = createRequire(path.join(homeDir, '.cache', 'diagram-standards', 'package.json'));
const { chromium } = require('playwright-core');

const root = path.resolve('website');
const csp = fs.readFileSync(path.join(root, '_headers'), 'utf8').match(/Content-Security-Policy: (.*)/)[1];
const types = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.xml': 'application/xml',
  '.txt': 'text/plain; charset=utf-8'
};

const srv = http.createServer((req, res) => {
  let reqPath = decodeURIComponent(req.url.split('?')[0]);
  if (reqPath.endsWith('/')) reqPath += 'index.html';
  const filePath = path.join(root, reqPath);
  fs.readFile(filePath, (err, data) => {
    if (err) {
      res.writeHead(404);
      res.end('Not found');
      return;
    }
    res.writeHead(200, {
      'content-type': types[path.extname(filePath)] || 'application/octet-stream',
      'content-security-policy': csp
    });
    res.end(data);
  });
}).listen(0);

const baseUrl = `http://localhost:${srv.address().port}`;
let browser;
const failures = [];
function assert(cond, msg) {
  if (!cond) failures.push(msg);
}

try {
  try {
    browser = await chromium.launch({ channel: 'chrome' });
  } catch (_) {
    browser = await chromium.launch({ channel: 'msedge' });
  }

  const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await context.newPage();
  const consoleErrors = [];
  const pageErrors = [];
  page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });
  page.on('pageerror', (e) => pageErrors.push(String(e)));

  await page.goto(`${baseUrl}/experience/`, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(800);

  // 1. Metadata, crawlable directory & zero storage
  const metaCheck = await page.evaluate(() => ({
    title: document.title,
    canonical: document.querySelector('link[rel="canonical"]')?.getAttribute('href'),
    dirSysLinks: document.querySelectorAll('#directory [data-jump-sys]').length,
    dirCoreLinks: document.querySelectorAll('#directory [data-jump-wf]').length,
    cookies: document.cookie,
    lsCount: Object.keys(localStorage).length,
    svgBox: document.getElementById('canvas-viewport')?.getBoundingClientRect()
  }));
  assert(metaCheck.title.includes('Interactive Workflow Explorer'), 'Title mismatch');
  assert(metaCheck.canonical === 'https://autoflow.satvik-jain.com/experience/', 'Canonical mismatch');
  assert(metaCheck.dirSysLinks === 25, `Expected 25 system directory links, got ${metaCheck.dirSysLinks}`);
  assert(metaCheck.dirCoreLinks === 22, `Expected 22 CORE directory links, got ${metaCheck.dirCoreLinks}`);
  assert(!metaCheck.cookies && metaCheck.lsCount === 0, 'Unexpected cookies or localStorage');
  assert(metaCheck.svgBox && metaCheck.svgBox.top < 500 && metaCheck.svgBox.height >= 300, 'Explorer canvas should be immediately visible above the fold');

  // 2. Sidebar contains 5 pillars, 25 systems, and 22 CORE workflows
  const sidebarCounts = await page.evaluate(() => ({
    pillars: document.querySelectorAll('#sidebar-tree .pillar-group[data-pillar]').length,
    systems: document.querySelectorAll('#sidebar-tree [data-system]').length,
    coreWfs: document.querySelectorAll('#sidebar-tree [data-core-wf]').length
  }));
  assert(sidebarCounts.pillars === 6, `Expected 5 pillars + 1 Core group (6), got ${sidebarCounts.pillars}`);
  assert(sidebarCounts.systems === 25, `Expected 25 systems in sidebar, got ${sidebarCounts.systems}`);
  assert(sidebarCounts.coreWfs === 22, `Expected 22 CORE workflows in sidebar, got ${sidebarCounts.coreWfs}`);

  // 3. All 25 systems selectable & render real SVG nodes + edges + node-specific inspector
  const all25 = [
    ['marketing', ['MKT-1', 'MKT-2', 'MKT-3', 'MKT-4', 'MKT-5']],
    ['sales', ['SAL-1', 'SAL-2', 'SAL-3', 'SAL-4', 'SAL-5']],
    ['support', ['SUP-1', 'SUP-2', 'SUP-3', 'SUP-4', 'SUP-5']],
    ['finance', ['FIN-1', 'FIN-2', 'FIN-3', 'FIN-4', 'FIN-5']],
    ['operations', ['OPS-1', 'OPS-2', 'OPS-3', 'OPS-4', 'OPS-5']]
  ];
  let checkedCount = 0;
  for (const [pid, sysList] of all25) {
    const pBtn = page.locator(`.pillar-group[data-pillar="${pid}"] .pillar-group__btn`);
    if ((await pBtn.getAttribute('aria-expanded')) !== 'true') {
      await pBtn.click();
    }
    for (const sid of sysList) {
      await page.click(`#sidebar-tree [data-system="${sid}"]`);
      const badge = await page.textContent('#wf-system-badge');
      const nodeCount = await page.locator('#svg-nodes .svg-node').count();
      const edgeCount = await page.locator('#svg-edges .svg-edge-path').count();
      const timelineCount = await page.locator('#timeline-steps .timeline-step-btn').count();
      const whatText = await page.textContent('#insp-what');
      assert(badge === sid, `Expected system ${sid}, got ${badge}`);
      assert(nodeCount >= 3, `Expected >=3 SVG nodes for ${sid}, got ${nodeCount}`);
      assert(edgeCount >= 2, `Expected >=2 SVG edges for ${sid}, got ${edgeCount}`);
      assert(timelineCount >= 2, `Expected >=2 timeline steps for ${sid}, got ${timelineCount}`);
      assert(whatText && whatText.trim().length > 10, `Missing node explanation for ${sid}`);
      checkedCount++;
    }
  }
  assert(checkedCount === 25, `Checked ${checkedCount} systems instead of 25`);

  // 4. Clickable SVG nodes, node-specific inspector explanations, incoming/outgoing connections
  const mktBtn = page.locator('.pillar-group[data-pillar="marketing"] .pillar-group__btn');
  if ((await mktBtn.getAttribute('aria-expanded')) !== 'true') {
    await mktBtn.click();
  }
  await page.click('#sidebar-tree [data-system="MKT-1"]');
  await page.click('#svg-nodes .svg-node[data-node-id="Config"]');
  const configTitle = await page.textContent('#insp-node-title');
  const configType = await page.textContent('#insp-raw-type');
  const configWhat = await page.textContent('#insp-what');
  const configIn = await page.locator('#insp-incoming .conn-pill').count();
  const configOut = await page.locator('#insp-outgoing .conn-pill').count();
  assert(configTitle === 'Config', `Expected Config node selected, got ${configTitle}`);
  assert(configType === 'n8n: set', `Expected n8n: set, got ${configType}`);
  assert(configIn >= 2, `Expected >=2 incoming connections to Config, got ${configIn}`);
  assert(configOut === 1, `Expected 1 outgoing connection from Config, got ${configOut}`);

  await page.click('#svg-nodes .svg-node[data-node-id="Kill switch on?"]');
  const killTitle = await page.textContent('#insp-node-title');
  const killWhat = await page.textContent('#insp-what');
  const killWhy = await page.textContent('#insp-why');
  const killBranches = await page.locator('#insp-branches-list .branch-pill').count();
  assert(killTitle === 'Kill switch on?', `Expected Kill switch on?, got ${killTitle}`);
  assert(killWhat !== configWhat, 'Inspector explanation must differ per node');
  assert(killWhy.includes('SETTINGS AND SAFETY') && killWhy.includes('Config'), 'Why explanation should cite node group and predecessor');
  assert(killBranches === 2, `Expected 2 branch outputs on Kill switch on?, got ${killBranches}`);

  // 5. Branch switching visibly changes active path & bottom timeline length
  const defaultSteps = await page.locator('#timeline-steps .timeline-step-btn').count();
  await page.click('#branch-controls .branch-pill[data-branch-node="Kill switch on?"][data-branch-idx="0"]');
  const stoppedSteps = await page.locator('#timeline-steps .timeline-step-btn').count();
  const lastStepText = await page.locator('#timeline-steps .timeline-step-btn').last().textContent();
  assert(stoppedSteps < defaultSteps, `Switching Kill switch to Yes (True) should shorten timeline (${stoppedSteps} vs ${defaultSteps})`);
  assert(lastStepText && lastStepText.includes('Stopped by kill switch'), 'Shortened timeline should end at Stopped by kill switch');
  // Switch back to No (False)
  await page.click('#branch-controls .branch-pill[data-branch-node="Kill switch on?"][data-branch-idx="1"]');

  // 6. MAIN -> SUB -> return-to-parent navigation
  await page.click('#svg-nodes .svg-node[data-node-id="Run MKT1_SUB_10"]');
  await page.click('#insp-open-sub');
  assert((await page.textContent('#wf-title')).includes('MKT1 SUB 10'), 'Did not drill into MKT1 SUB 10');
  assert((await page.isVisible('#stack-bar')) === true, 'Stack bar / return-to-parent should be visible after drill-down');
  // Drill second level into MKT1_SUB_11
  await page.click('#svg-nodes .svg-node[data-node-id="Draft each"]');
  await page.click('#insp-open-sub');
  assert((await page.textContent('#wf-title')).includes('MKT1 SUB 11'), 'Did not drill into MKT1 SUB 11');
  await page.click('#return-parent');
  assert((await page.textContent('#wf-title')).includes('MKT1 SUB 10'), 'First return-to-parent did not return to MKT1 SUB 10');
  await page.click('#return-parent');
  assert((await page.textContent('#wf-title')).includes('MKT1 MAIN 01'), 'Second return-to-parent did not return to MKT1 MAIN 01');
  assert((await page.textContent('#insp-node-title')) === 'Run MKT1_SUB_10', 'Returning to parent should restore selected caller node');

  // Click incoming/outgoing connection pill inside inspector
  await page.click('#insp-incoming .conn-pill >> nth=0');
  assert((await page.textContent('#insp-node-title')) === 'Build context', 'Clicking incoming connection pill should select Build context');

  // 7. Shared CORE workflow inspection & multi-branch switch (CORE_SUB_55 & CORE_SUB_56)
  const coreBtn = page.locator('.pillar-group[data-pillar="core"] .pillar-group__btn');
  if ((await coreBtn.getAttribute('aria-expanded')) !== 'true') await coreBtn.click();
  await page.click('#sidebar-tree [data-core-wf="CORE_SUB_55"]');
  assert((await page.textContent('#wf-title')).includes('CORE SUB 55 Approve'), 'CORE SUB 55 failed to load');
  await page.click('#svg-nodes .svg-node[data-node-id="Wait for decision"]');
  assert((await page.isVisible('#insp-gate-card')) === true, 'Human approval card should be visible for Wait for decision');

  await page.click('#sidebar-tree [data-core-wf="CORE_SUB_56"]');
  await page.click('#branch-controls .branch-pill[data-branch-node="Which channel?"][data-branch-idx="1"]');
  const waSteps = await page.locator('#timeline-steps .timeline-step-btn').allTextContents();
  assert(waSteps.some((t) => t.includes('ALT: WhatsApp')), 'Switching Which channel? to whatsapp should route timeline through ALT: WhatsApp');

  // 8. Timeline Next/Previous & Keyboard ArrowRight / ArrowLeft
  await page.click('#timeline-steps .timeline-step-btn >> nth=0');
  assert((await page.textContent('#step-counter')).startsWith('Step 1 of'), 'Timeline step 1 mismatch');
  await page.click('#step-next');
  assert((await page.textContent('#step-counter')).startsWith('Step 2 of'), 'Timeline Next failed');
  await page.focus('#workflow-stage');
  await page.keyboard.press('ArrowRight');
  assert((await page.textContent('#step-counter')).startsWith('Step 3 of'), 'Keyboard ArrowRight failed');
  await page.keyboard.press('ArrowLeft');
  assert((await page.textContent('#step-counter')).startsWith('Step 2 of'), 'Keyboard ArrowLeft failed');

  // 9. Pan/Zoom & Fullscreen toggle
  const beforeZoom = await page.textContent('#zoom-fit');
  await page.click('#zoom-in');
  const afterZoom = await page.textContent('#zoom-fit');
  assert(beforeZoom !== afterZoom, 'Zoom in did not update scale readout');
  await page.click('#fullscreen-btn');
  assert((await page.getAttribute('#fullscreen-btn', 'aria-pressed')) === 'true', 'Fullscreen toggle failed');
  await page.keyboard.press('Escape');
  assert((await page.getAttribute('#fullscreen-btn', 'aria-pressed')) === 'false', 'Escape did not exit fullscreen');

  // 10. Reduced motion hides Replay button while keeping controls functional
  const rmCtx = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: 'reduce' });
  const rmPage = await rmCtx.newPage();
  await rmPage.goto(`${baseUrl}/experience/`, { waitUntil: 'domcontentloaded' });
  await rmPage.waitForTimeout(300);
  assert((await rmPage.isHidden('#step-play')) === true, 'Replay button should be hidden under prefers-reduced-motion: reduce');
  await rmPage.click('#step-next');
  assert((await rmPage.textContent('#step-counter')).startsWith('Step 2 of'), 'Timeline Next failed under reduced motion');
  await rmCtx.close();

  // 11. Responsive widths (320, 375, 390, 768, 1024, 1280, 1440, 1920) — zero horizontal overflow
  const widths = [320, 375, 390, 768, 1024, 1280, 1440, 1920];
  for (const w of widths) {
    await page.setViewportSize({ width: w, height: 850 });
    await page.waitForTimeout(150);
    const overflow = await page.evaluate(() => ({
      scrollW: document.documentElement.scrollWidth,
      innerW: window.innerWidth
    }));
    assert(overflow.scrollW <= overflow.innerW, `Horizontal overflow at ${w}px: scrollWidth=${overflow.scrollW} > innerWidth=${overflow.innerW}`);
  }

  // Mobile sidebar drawer at 375px
  await page.setViewportSize({ width: 375, height: 812 });
  await page.waitForTimeout(100);
  await page.click('#sidebar-toggle');
  await page.waitForTimeout(250);
  const sidebarOpen = await page.evaluate(() => document.getElementById('exp-sidebar')?.classList.contains('is-open'));
  assert(sidebarOpen === true, 'Mobile sidebar drawer did not open at 375px');
  await page.click('#sidebar-close');

  // 12. Console & page errors under strict CSP
  assert(consoleErrors.length === 0, `Console errors: ${consoleErrors.join(' | ')}`);
  assert(pageErrors.length === 0, `Page errors: ${pageErrors.join(' | ')}`);

  if (failures.length) {
    console.error('FAILURES:\n' + failures.map((f) => ' - ' + f).join('\n'));
    process.exitCode = 1;
  } else {
    console.log('PASS: All redesigned /experience/ checks passed (SVG graphs, 5 pillars, 25 systems, 22 CORE workflows, node inspector, branches, MAIN->SUB->return, zoom/fullscreen, mobile drawer, reduced-motion, CSP, 8 widths 320-1920px).');
  }
} finally {
  if (browser) await browser.close();
  srv.close();
}
