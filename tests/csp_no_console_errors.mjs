// Serves website/ with the CSP header read from website/_headers.
// Fails (exit 1) on any console error on any of the ten pages of the site.
// Run: node tests/csp_no_console_errors.mjs   (needs playwright-core and Chrome)
import { createRequire } from 'module';
import http from 'http';
import fs from 'fs';
import path from 'path';
const require = createRequire(process.env.HOME + '/.cache/diagram-standards/');
const { chromium } = require('playwright-core');
const root = path.resolve('website');
const csp = fs.readFileSync(root + '/_headers', 'utf8').match(/Content-Security-Policy: (.*)/)[1];
const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json' };
const srv = http.createServer((q, s) => {
  let p = path.join(root, decodeURIComponent(q.url.split('?')[0]));
  if (p.endsWith(path.sep)) p = path.join(p, 'index.html');
  fs.readFile(p, (e, d) => {
    if (e) { s.writeHead(404); s.end(); return; }
    s.writeHead(200, { 'content-type': types[path.extname(p)] || 'application/octet-stream', 'content-security-policy': csp });
    s.end(d);
  });
}).listen(0);
const b = await chromium.launch({ channel: 'chrome' });
let bad = 0;
for (const u of [
  '/',
  '/social-media-automation/',
  '/sales-automation/',
  '/customer-support-automation/',
  '/finance-document-automation/',
  '/operations-automation/',
  '/how-it-works/',
  '/pilot/',
  '/brief/',
  '/404.html'
]) {
  const p = await (await b.newContext()).newPage();
  const errs = [];
  p.on('console', (m) => m.type() === 'error' && errs.push(m.text().slice(0, 200)));
  p.on('pageerror', (e) => errs.push(String(e).slice(0, 200)));
  await p.goto(`http://localhost:${srv.address().port}${u}`);
  await p.waitForTimeout(4000);
  console.log(errs.length ? 'FAIL' : 'PASS', u, errs.join(' | '));
  if (errs.length) bad++;
}
await b.close(); srv.close();
process.exit(bad ? 1 : 0);
