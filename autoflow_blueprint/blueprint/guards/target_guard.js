#!/usr/bin/env node
/**
 * target_guard.js — the line that never moves:
 *   a workflow that carries a logged-in session (cookies, session tokens, browser profiles)
 *   may run ONLY on the laptop Docker n8n. Never on the Oracle box (datacenter IP = ban risk).
 *
 * Three uses, same code:
 *   1. Build test:   node target_guard.js classify workflow.json          -> prints session-bound: yes/no + why
 *   2. Deploy gate:  node target_guard.js deploy workflow.json <target>   -> exit 1 if target is not allowed
 *   3. Registry:     node target_guard.js registry registry.json          -> every entry has a target; session-bound ones are laptop
 *
 * Targets are named in ~/.n8n-operator/targets.json (no secrets, only names, URLs, class):
 * {
 *   "laptop": { "url": "http://localhost:5678", "class": "home",       "allow_session": true  },
 *   "oracle": { "url": "https://n8n.example.com", "class": "datacenter", "allow_session": false }
 * }
 * A target with class "datacenter" can never get allow_session true; this script refuses to read such a file.
 *
 * The one thing that is free on every target (owner decision, 24 Dec 2026): a built-in n8n app step or app trigger for one named
 * service, with its own credential type: WhatsApp, Facebook Graph, Facebook Lead Ads, LinkedIn, X, Reddit and the rest. It calls the
 * service's own API with a credential made for an app, never a person's logged-in session. The full reason stands in
 * references/session-guard.md. Everything else stays as it was, and a cookie or session marker counts in every step.
 *
 * How a workflow is classified as session-bound (any one is enough):
 *   - workflow.meta.target === "laptop-only" or tags include "session-bound"
 *   - a node parameter, header, credential name or sticky mentions a cookie/session marker
 *     (li_at, JSESSIONID, Cookie:, sessionid, csrf-token, auth_token, cookies.txt, browser profile, playwright, puppeteer)
 *   - a step that can call anything (HTTP Request, Code, settings, a community node, ...) names a logged-in consumer site (linkedin.com, x.com, twitter.com,
 *     instagram.com, reddit.com, facebook.com, medium.com, substack.com, youtube.com/studio)
 *   - a community node is made for such a site (the site's name is in its type)
 *   - an Execute Command / SSH / Playwright community node is present (it can hold a session on the box)
 *   - the workflow calls a SUB whose registry entry is session-bound (pass --registry=registry.json)
 *
 * Exit codes: 0 ok, 1 refused, 2 bad input.
 */
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');

const SESSION_MARKERS = [
  /\bli_at\b/i, /\bJSESSIONID\b/i, /\bCookie\s*:/i, /"name"\s*:\s*"cookie"/i, /\bsessionid\b/i, /\bsession_id\b/i,
  /csrf[-_]token/i, /\bauth_token\b/i, /cookies?\.txt/i, /browser[\s_-]?profile/i, /\bplaywright\b/i,
  /\bpuppeteer\b/i, /\bli-gateway\b/i, /x-li-/i, /\bvoyager\b/i, /logged[\s_-]?in/i,
];
const SESSION_HOSTS = [
  /linkedin\.com/i, /(^|\.|\/\/)x\.com/i, /twitter\.com/i, /instagram\.com/i, /reddit\.com/i, /facebook\.com/i,
  /medium\.com/i, /substack\.com/i, /youtube\.com\/studio/i, /threads\.net/i,
];
const SESSION_NODE_TYPES = [
  /executeCommand/i, /\bssh\b/i, /playwright/i, /puppeteer/i, /browserless/i, /n8n-nodes-base\.localFileTrigger/i,
];
// Built-in steps that belong to no single service, or that drive a browser or a login elsewhere (airtop, phantombuster). They get no
// exemption: what they name is what they may call. Every other n8n-nodes-base step is the app step of one service.
const GENERAL_STEPS = new Set(('activationTrigger aggregate aiTransform airtop code compareDatasets compression convertToFile cron crypto dateTime debugHelper editImage emailReadImap '
  + 'emailSend errorTrigger evaluation evaluationTrigger executeCommand executeWorkflow executeWorkflowTrigger executionData extractFromFile filter form formTrigger ftp function '
  + 'functionItem git graphql html htmlExtract httpRequest iCal if interval itemLists jwt ldap limit localFileTrigger manualTrigger markdown merge moveBinaryData mqtt mqttTrigger n8n n8nTrigger '
  + 'noOp phantombuster readBinaryFile readBinaryFiles readPDF readWriteFile removeDuplicates renameKeys respondToWebhook rssFeedRead rssFeedReadTrigger scheduleTrigger set simulate '
  + 'simulateTrigger sort splitInBatches splitOut spreadsheetFile sseTrigger ssh start stopAndError summarize switch totp uproc wait webhook workflowTrigger writeBinaryFile xml').split(' '));
const isOfficialApp = (type) => { const m = /^n8n-nodes-base\.([A-Za-z0-9]+)$/.exec(type || ''); return !!m && !GENERAL_STEPS.has(m[1]) && !GENERAL_STEPS.has(m[1].replace(/Tool$/, '')) && m[1] !== 'stickyNote'; };
const isBuiltIn = (type) => /^(n8n-nodes-base|@n8n\/[\w-]+)\./.test(type || '');
const SITE_IN_TYPE = /linkedin|twitter|instagram|reddit|facebook|medium|substack|threads|(^|[-_./@])x([-_.]|$)/i;
const SAFE_HOSTS_EXEMPT = [/api\.openrouter\.ai/i, /api\.telegram\.org/i, /googleapis\.com/i];

function loadTargets(file) {
  const p = file || path.join(os.homedir(), '.n8n-operator', 'targets.json');
  if (!fs.existsSync(p)) return { _missing: p };
  const t = JSON.parse(fs.readFileSync(p, 'utf8'));
  for (const [name, def] of Object.entries(t)) {
    if (def.class === 'datacenter' && def.allow_session) {
      throw new Error(`targets.json: "${name}" is class datacenter but allow_session is true. Refusing. Fix the file.`);
    }
  }
  return t;
}

function classify(wf, opts = {}) {
  const reasons = [];
  const meta = wf.meta || {};
  const tags = (wf.tags || []).map(t => (typeof t === 'string' ? t : t.name) || '').map(s => s.toLowerCase());
  if (meta.target === 'laptop-only' || meta.session_bound === true) reasons.push('meta says laptop-only / session_bound');
  if (tags.includes('session-bound')) reasons.push('tag session-bound');

  for (const n of wf.nodes || []) {
    const blob = JSON.stringify({ p: n.parameters, c: n.credentials, name: n.name, notes: n.notes });
    if (SESSION_NODE_TYPES.some(r => r.test(n.type || ''))) reasons.push(`node "${n.name}" type ${n.type} can hold a session on the box`);
    for (const r of SESSION_MARKERS) if (r.test(blob)) { reasons.push(`node "${n.name}" mentions ${r.source}`); break; }
    if (!isBuiltIn(n.type) && SITE_IN_TYPE.test(n.type || '')) reasons.push(`node "${n.name}" is a community node for a logged-in site (${n.type})`);
    // An official app step calls its own service, and a note calls nothing: a web address in them is only text.
    const urls = isOfficialApp(n.type) || n.type === 'n8n-nodes-base.stickyNote' ? [] : blob.match(/https?:\/\/[^\s"'\\)]+/g) || [];
    for (const u of urls) {
      if (SAFE_HOSTS_EXEMPT.some(r => r.test(u))) continue;
      if (SESSION_HOSTS.some(r => r.test(u))) { reasons.push(`node "${n.name}" calls ${u.split('/').slice(0, 3).join('/')}`); break; }
    }
    // calls to a SUB that is session-bound
    if (/executeWorkflow/i.test(n.type || '') && opts.registry) {
      const id = n.parameters && n.parameters.workflowId && (n.parameters.workflowId.value || n.parameters.workflowId);
      const entry = (opts.registry.workflows || opts.registry).find?.(e => e.id === id || e.name === id);
      if (entry && entry.session_bound) reasons.push(`node "${n.name}" calls session-bound SUB "${entry.name}"`);
    }
  }
  return { session_bound: reasons.length > 0, reasons: [...new Set(reasons)] };
}

function deployAllowed(wf, targetName, targets, opts = {}) {
  const cls = classify(wf, opts);
  const t = targets[targetName];
  if (!t) return { ok: false, why: `unknown target "${targetName}". Known: ${Object.keys(targets).filter(k => !k.startsWith('_')).join(', ')}` };
  if (cls.session_bound && !t.allow_session) {
    return { ok: false, why: `workflow is session-bound (${cls.reasons.join('; ')}) and target "${targetName}" is class ${t.class}. Only a target with allow_session=true (the laptop Docker n8n) may run it.` };
  }
  if (cls.session_bound && t.class === 'datacenter') return { ok: false, why: 'session-bound on a datacenter target. Never.' };
  // URL sanity: a "laptop" target must be local or a private tunnel, never a public datacenter host
  if (t.allow_session && !/^(http:\/\/(localhost|127\.0\.0\.1|host\.docker\.internal)|https?:\/\/[^/]*\.(ts\.net|local|lan|home)|https?:\/\/(10|172\.(1[6-9]|2\d|3[01])|192\.168)\.)/.test(t.url)) {
    return { ok: false, why: `target "${targetName}" allows sessions but its url ${t.url} does not look like a laptop or private tunnel address` };
  }
  return { ok: true, why: cls.session_bound ? `session-bound -> ${targetName} (allowed)` : `not session-bound -> ${targetName}` };
}

function checkRegistry(reg) {
  const problems = [];
  const list = reg.workflows || reg;
  for (const e of list) {
    if (!e.target) problems.push(`"${e.name}" has no target`);
    if (e.session_bound && e.target !== 'laptop') problems.push(`"${e.name}" is session-bound but target is "${e.target}"`);
  }
  return problems;
}

if (require.main === module) {
  const [cmd, file, arg3] = process.argv.slice(2);
  const regArg = process.argv.find(a => a.startsWith('--registry='));
  const registry = regArg ? JSON.parse(fs.readFileSync(regArg.slice(11), 'utf8')) : null;
  const targetsArg = process.argv.find(a => a.startsWith('--targets='));
  try {
    if (cmd === 'classify') {
      const wf = JSON.parse(fs.readFileSync(file, 'utf8'));
      const r = classify(wf, { registry });
      console.log(`${wf.name || file}: session-bound = ${r.session_bound ? 'YES (laptop only)' : 'no'}`);
      r.reasons.forEach(x => console.log('  - ' + x));
      process.exit(0);
    }
    if (cmd === 'deploy') {
      const wf = JSON.parse(fs.readFileSync(file, 'utf8'));
      const targets = loadTargets(targetsArg && targetsArg.slice(10));
      if (targets._missing) { console.error(`REFUSED: no targets file at ${targets._missing}. Create it first (see references/local-first.md).`); process.exit(1); }
      const r = deployAllowed(wf, arg3, targets, { registry });
      console.log(`${r.ok ? 'ALLOWED' : 'REFUSED'}: ${wf.name || file} -> ${arg3}. ${r.why}`);
      process.exit(r.ok ? 0 : 1);
    }
    if (cmd === 'registry') {
      const reg = JSON.parse(fs.readFileSync(file, 'utf8'));
      const p = checkRegistry(reg);
      p.forEach(x => console.log('FAIL ' + x));
      console.log(p.length ? `${p.length} problem(s)` : 'registry ok');
      process.exit(p.length ? 1 : 0);
    }
    console.error('usage: target_guard.js classify <wf.json> | deploy <wf.json> <target> [--targets=f] [--registry=f] | registry <registry.json>');
    process.exit(2);
  } catch (e) { console.error('ERROR: ' + e.message); process.exit(2); }
}

module.exports = { isOfficialApp, classify, deployAllowed, checkRegistry, loadTargets };
