#!/usr/bin/env node
// fin2_steps.js - FIN-2 bill reading with the workflow's own code. prepare: rules first, writes requests.jsonl for bills
// whose number, date or total the rules did not find. score: puts each model answer through CORE SUB 59 > Read answer and
// Check fields, then FIN2 SUB 11 > Merge and find supplier, and compares the three fields with the answer key.
'use strict';
const fs = require('fs'); const path = require('path');
const BP = path.join(__dirname, '..', '..', 'autoflow_blueprint'); const WF = path.join(BP, 'workflows');
const find = (key) => { for (const d of fs.readdirSync(WF)) for (const sub of ['', 'main', 'alt']) { const p = path.join(WF, d, sub, key + '.json'); if (fs.existsSync(p)) return JSON.parse(fs.readFileSync(p, 'utf8')); } throw new Error('no ' + key); };
const code = (key, node) => find(key).nodes.find((x) => x.name === node).parameters.jsCode;
const run = (js, items, refs) => { const wrap = (a) => a.map((j) => ({ json: j })); const $input = { all: () => wrap(items), first: () => wrap(items)[0] };
  const $ = (n) => { const r = (refs || {})[n]; if (!r) throw new Error('no ref ' + n); return { first: () => ({ json: r[0] }), all: () => wrap(r), isExecuted: true }; };
  return new Function('$input', '$', js)($input, $).map((x) => x.json); };
const settings = () => JSON.parse(find('FIN2_MAIN_01').nodes.find((n) => n.name === 'Config').parameters.jsonOutput).settings;
const readJsonl = (p) => fs.existsSync(p) ? fs.readFileSync(p, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)) : [];
const same = (k, a, b) => k === 'total' ? (a != null && b != null && Math.abs(Number(a) - Number(b)) < 0.005) : String(a || '') === String(b || '');
const KEYS = ['bill_no', 'bill_date', 'total'];
const ALL = process.argv.includes('--all');

function prepare(dir) {
  fs.mkdirSync(dir, { recursive: true });
  const S = settings(); const reqs = []; const ruled = [];
  for (const set of ['holdout.json', 'scenarios.json']) {
    for (const b of JSON.parse(fs.readFileSync(path.join(BP, 'demo_data', 'fin2', set), 'utf8')).bills) {
      const out = run(code('FIN2_SUB_11', 'Read with rules'), [{ settings: S, bill_file: { text: b.text, name: b.file } }])[0];
      const row = { id: set.replace('.json', '') + ':' + b.id, truth: b.truth, set };
      if (!out.need_model && ALL) {   // --all: ask the model for all three fields, as if the rules had found none (a capability check)
        for (const k of KEYS) out.bill[k] = null;
        out.need_model = true;
        out.document_request = { kind: 'supplier bill (tax invoice)', text: b.text, fields: KEYS.map((k) => ({ name: k, required: true })) };
      }
      if (out.need_model) { row.state = out; reqs.push(row); } else ruled.push(Object.assign(row, { got: KEYS.reduce((o, k) => (o[k] = out.bill[k], o), {}) }));
    }
  }
  fs.writeFileSync(path.join(dir, 'requests.jsonl'), reqs.map((r) => JSON.stringify(r)).join('\n') + (reqs.length ? '\n' : ''));
  fs.writeFileSync(path.join(dir, 'decided_by_rules.json'), JSON.stringify(ruled, null, 1));
  console.log(JSON.stringify({ bills: reqs.length + ruled.length, rules_found_all: ruled.length, need_model: reqs.length }));
}

function score(dir, answersPath) {
  const reqs = readJsonl(path.join(dir, 'requests.jsonl')); const ans = {}; for (const a of readJsonl(answersPath)) ans[a.id] = a;
  const READ = code('CORE_SUB_50', 'Read answer'); const rows = []; let fieldsAsked = 0, fieldsRight = 0, fieldsWrong = 0, fieldsEmpty = 0;
  for (const r of reqs) {
    const a = ans[r.id]; if (!a) continue;
    const ctx = r.state;
    const llmCtx = run(READ, [a.resp], { 'Build request': [{ want_json: true, provider: 'groq', model: '', started: Date.now() }], Start: [ctx] })[0];
    const checked = run(code('CORE_SUB_59', 'Check the facts'), [Object.assign({}, ctx, { llm: llmCtx.llm })])[0];
    const merged = run(code('FIN2_SUB_11', 'Merge and find supplier'), [Object.assign({}, ctx, { document: checked.document, bill: JSON.parse(JSON.stringify(ctx.bill)) })])[0];
    const need = KEYS.filter((k) => ctx.bill[k] == null || ctx.bill[k] === '');
    const per = {};
    for (const k of need) { fieldsAsked++; const v = merged.bill[k]; per[k] = v;
      if (v == null || v === '') fieldsEmpty++; else if (same(k, v, r.truth[k])) fieldsRight++; else fieldsWrong++; }
    rows.push({ id: r.id, need, got: per, truth: KEYS.reduce((o, k) => (o[k] = r.truth[k], o), {}) });
  }
  const out = { bills_answered: rows.length, of: reqs.length, fields_asked: fieldsAsked, right: fieldsRight, wrong: fieldsWrong, left_empty: fieldsEmpty };
  fs.writeFileSync(path.join(dir, 'score_' + path.basename(answersPath, '.jsonl') + '.json'), JSON.stringify({ summary: out, rows }, null, 1));
  console.log(JSON.stringify(out));
}
const [cmd, dir, extra] = process.argv.slice(2);
if (cmd === 'prepare') prepare(dir); else if (cmd === 'score') score(dir, extra); else console.error('usage: prepare <dir> | score <dir> <answers>');
