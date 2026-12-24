#!/usr/bin/env node
// fresh_prep.js - the 100 new enquiries through the new build's CORE SUB 53 > Rule checks (checks LOCK.json first).
'use strict';
const fs = require('fs'); const path = require('path'); const crypto = require('crypto');
const BP = path.join(__dirname, '..', '..', '..', 'autoflow_blueprint'); const WF = path.join(BP, 'workflows');
const find = (key) => { for (const d of fs.readdirSync(WF)) for (const sub of ['', 'main']) { const p = path.join(WF, d, sub, key + '.json'); if (fs.existsSync(p)) return JSON.parse(fs.readFileSync(p, 'utf8')); } throw new Error('no ' + key); };
const js = (key, name) => find(key).nodes.find((x) => x.name === name).parameters.jsCode;
const run = (key, name, items) => { const wrap = (a) => a.map((j) => ({ json: j })); return new Function('$input', '$', js(key, name))({ all: () => wrap(items), first: () => wrap(items)[0] }, null).map((x) => x.json); };
const lock = JSON.parse(fs.readFileSync(path.join(__dirname, 'LOCK.json'), 'utf8'));
if (crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname, lock.file))).digest('hex') !== lock.sha256) throw new Error('fresh_sal1.json is not the locked file');
const rows = JSON.parse(fs.readFileSync(path.join(__dirname, lock.file), 'utf8')).rows;
const cfg = JSON.parse(find('SAL1_MAIN_01').nodes.find((n) => n.name === 'Config').parameters.jsonOutput).settings;
const settingsFor = {};
for (const ind of ['accounting_firm', 'd2c_store', 'dental_clinic', 'law_immigration', 'marketing_agency']) {
  const s = JSON.parse(fs.readFileSync(path.join(BP, 'demo_data', 'sal1', ind, 'settings.json'), 'utf8'));
  settingsFor[ind] = Object.assign({ business: { name: s.business_name || '', industry: s.industry || '' }, services: s.services || [], field_labels: s.field_labels || {},
    ai: cfg.ai, decision: cfg.decision }, s.classify ? { classify: s.classify } : {}, s.field_types ? { field_types: s.field_types } : {}, s.field_cues ? { field_cues: s.field_cues } : {});
}
const out = path.join(__dirname, 'run'); fs.mkdirSync(out, { recursive: true });
const reqs = []; const ruled = [];
for (const r of rows) {
  const ctx = { settings: settingsFor[r.industry], message: { text: r.text, subject: '', channel: 'form', service_selected: '', is_auto_reply: false }, person: { is_customer: false, is_follow_up: false } };
  const o = run('CORE_SUB_53', 'Check the fixed rules', [ctx])[0];
  if (o.classification && o.classification.decided) ruled.push({ id: r.id, gold: r.gold, part: 'fresh', got: o.classification.intent });
  else reqs.push({ id: r.id, gold: r.gold, part: 'fresh', state: o });
}
fs.writeFileSync(path.join(out, 'requests.jsonl'), reqs.map((x) => JSON.stringify(x)).join('\n') + '\n');
fs.writeFileSync(path.join(out, 'decided_by_rules.json'), JSON.stringify(ruled, null, 1));
console.log(JSON.stringify({ rows: rows.length, decided_by_rules: ruled.length, rules_right: ruled.filter((x) => x.got === x.gold).length, need_model: reqs.length }));
