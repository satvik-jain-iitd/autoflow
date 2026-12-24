#!/usr/bin/env node
/* test_server_copy.js - the copy for the server (build.py --target oracle) against the normal build.
 * House rule A12 (24 Dec 2026): n8n's own app nodes run on a server too. Only a call by hand to such a site is taken out.
 * Run after both builds: python3 blueprint/build.py && python3 blueprint/build.py --target oracle && node blueprint/test_server_copy.js */
'use strict';
const fs = require('fs'); const path = require('path');
const ROOT = path.join(__dirname, '..');
let total = 0; let failed = 0;
const check = (name, ok, got) => { total += 1; if (!ok) { failed += 1; console.log('FAIL ', name, ' got:', JSON.stringify(got)); } };
const read = (dir) => { const out = {}; (function walk(d) { for (const f of fs.readdirSync(d)) { const p = path.join(d, f); if (fs.statSync(p).isDirectory()) walk(p); else if (f.endsWith('.json')) out[f] = JSON.parse(fs.readFileSync(p, 'utf8')); } }(dir)); return out; };
const here = read(path.join(ROOT, 'workflows')); const server = read(path.join(ROOT, 'dist', 'oracle', 'workflows'));
const steps = (wf) => wf.nodes.filter((n) => !n.type.endsWith('stickyNote'));
const kind = (n) => n.type.split('.').pop();

check('both builds hold the same workflows', Object.keys(here).sort().join() === Object.keys(server).sort().join(), Object.keys(server).length);
const changed = [];
for (const f of Object.keys(here)) for (const n of steps(here[f])) { const s = steps(server[f]).find((x) => x.id === n.id); if (!s || s.type !== n.type) changed.push({ at: `${f} ${n.name}`, by_hand: kind(n) === 'httpRequest' && /facebook\.com|linkedin\.com|instagram\.com/.test(JSON.stringify(n.parameters)) }); }
check('only the calls by hand to Facebook, Instagram and LinkedIn are taken out', changed.every((c) => c.by_hand && c.at.startsWith('CORE_SUB_69.json ')), changed);
check('the posts to Facebook and LinkedIn by hand are among them', ['Post on Facebook', 'Post on LinkedIn'].every((n) => changed.some((c) => c.at.endsWith(n))), changed);
const door = steps(server['SAL1_MAIN_04.json']).find((n) => kind(n) === 'whatsAppTrigger');
check("the server copy starts with n8n's own WhatsApp step", !!door && !door.disabled, door);
const send = steps(server['CORE_SUB_56.json']).find((n) => kind(n) === 'whatsApp');
check("the server copy sends with n8n's own WhatsApp step, off until its credential is there", !!send && send.disabled === true, send);
const guard = steps(server['CORE_SUB_56.json']).find((n) => n.name === 'Check switches').parameters.jsCode;
check('no line on the server blocks a WhatsApp reply', !/laptop/.test(guard), 0);
const run = (channel) => new Function('$input', guard)({ all: () => [{ json: { outbound: { channel, to: channel === 'email' ? 'a@example.com' : '919800000000', text: 'hi' }, settings: { dry_run: false, send: {} } } }] })[0].json._send.status;
check('a real WhatsApp reply may go out on the server', run('whatsapp') === 'go', run('whatsapp'));
check('a stub on the server is switched off', steps(server['CORE_SUB_69.json']).filter((n) => /laptop/.test(n.notes || '')).every((n) => n.disabled), 0);
console.log(`${total - failed} of ${total} server copy checks passed${failed ? ' - FAILED' : ''}`);
process.exit(failed ? 1 : 0);
