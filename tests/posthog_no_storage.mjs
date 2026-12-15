// Fails if any cookie or localStorage key exists after a page loads (PostHog must use memory persistence).
// Run: node tests/posthog_no_storage.mjs   (needs playwright-core and Chrome)
import { createRequire } from 'module';
import http from 'http';
import fs from 'fs';
import path from 'path';
const require = createRequire((process.env.HOME || process.env.USERPROFILE) + '/.cache/diagram-standards/');
const { chromium } = require('playwright-core');
const root = path.resolve('website');
const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png' };
const server = http.createServer((q, s) => {
  let p = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (p.endsWith('/') || p.endsWith(path.sep)) p += 'index.html';
  fs.readFile(p, (e, d) => { if (e) { s.writeHead(404); s.end(); } else { s.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream' }); s.end(d); } });
}).listen(0);
const port = server.address().port;
const b = await chromium.launch({ channel: 'chrome' });
let bad = 0;
for (const u of ['/', '/customer-support-automation/', '/finance-document-automation/', '/social-media-automation/', '/experience/']) {
  const p = await (await b.newContext()).newPage();
  await p.goto(`http://localhost:${port}${u}`); await p.waitForTimeout(3000);
  const o = await p.evaluate(() => ({ c: document.cookie, ls: Object.keys(localStorage) }));
  const ok = !o.c && !o.ls.length;
  console.log(ok ? 'PASS' : 'FAIL', u, o.c, o.ls.join(','));
  if (!ok) bad++;
}
await b.close(); server.close();
process.exit(bad ? 1 : 0);
