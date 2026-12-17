#!/usr/bin/env node
// steps.js - runs the exact Code-node JavaScript of one AutoFlow AI step around a real model answer.
//   node steps.js prepare <step> <outDir>            rules first; writes requests.jsonl for the cases that need the model
//   node steps.js score <step> <outDir> <answers>    turns each saved model answer into the step's own result and scores it
// The model is called by ladder_check.py (with every cost guard). No n8n is needed. Demo data only.
'use strict';
const fs = require('fs');
const path = require('path');

const BP = path.join(__dirname, '..', '..', 'autoflow_blueprint');
const WF = path.join(BP, 'workflows');
const DEMO = path.join(BP, 'demo_data');
const find = (key) => { for (const d of fs.readdirSync(WF)) { for (const sub of ['', 'main', 'alt']) {
  const p = path.join(WF, d, sub, key + '.json'); if (fs.existsSync(p)) return JSON.parse(fs.readFileSync(p, 'utf8')); } } throw new Error('no workflow ' + key); };
const code = (key, node) => { const n = find(key).nodes.find((x) => x.name === node); if (!n) throw new Error(key + ': no node ' + node); return n.parameters.jsCode; };
const run = (js, items, refs) => {
  const wrap = (arr) => arr.map((j) => ({ json: j }));
  const $input = { all: () => wrap(items), first: () => wrap(items)[0] };
  const $ = (n) => { const r = (refs || {})[n]; if (!r) throw new Error('no ref ' + n); return { first: () => ({ json: r[0] }), all: () => wrap(r), isExecuted: true }; };
  return new Function('$input', '$', js)($input, $).map((x) => x.json);
};
const config = (main) => JSON.parse(find(main).nodes.find((n) => n.name === 'Config').parameters.jsonOutput).settings;
const readJsonl = (p) => fs.existsSync(p) ? fs.readFileSync(p, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)) : [];

// The AI call block's own reader (CORE SUB 50 > Read answer): a saved provider reply -> ctx.llm
const READ = code('CORE_SUB_50', 'Read answer');
const readAnswer = (ctx, resp, wantJson) => run(READ, [resp || { error: 'no answer' }],
  { 'Build request': [{ want_json: wantJson, provider: 'groq', model: (resp || {}).model || '', started: Date.now() }], Start: [ctx] })[0];

const STEPS = {
  sup2: {
    what: 'SUP-2 Messages sorted: SUP2 SUB 10 > Label by rules, the model when rules find no single topic, then Check the label',
    cases() {
      const S = config('SUP2_MAIN_01');
      const msgs = [];
      for (const f of ['holdout.json', 'holdout_c.json']) {
        for (const m of JSON.parse(fs.readFileSync(path.join(DEMO, 'sup2', f), 'utf8')).messages) msgs.push(Object.assign({ set: f }, m));
      }
      return msgs.map((m) => ({ id: m.id, gold: m.topic, text: m.text, set: m.set,
        ctx: { settings: S, message: { subject: '', text: m.text, sender: { email: 'customer@example.com' } }, person: {} } }));
    },
    rules(c) { return run(code('SUP2_SUB_10', 'Label by rules'), [c.ctx])[0]; },
    needsModel(out) { return !out.triage.topic; },
    request(out) { return out.llm_request; },
    finish(out, llmCtx) {
      const ctx = Object.assign({}, out, { llm: llmCtx.llm, person: { record_key: 'P1' } });
      return run(code('SUP2_SUB_10', 'Check the label'), [ctx])[0].triage;
    },
    got(out) { return out.triage ? out.triage.topic : out.topic; },
  },
};

function prepare(step, dir) {
  const S = STEPS[step];
  fs.mkdirSync(dir, { recursive: true });
  const cases = S.cases();
  const reqs = []; const ruled = [];
  for (const c of cases) {
    const out = S.rules(c);
    if (S.needsModel(out)) reqs.push({ id: c.id, gold: c.gold, llm: S.request(out), state: out });
    else ruled.push({ id: c.id, gold: c.gold, got: S.got(out) });
  }
  fs.writeFileSync(path.join(dir, 'requests.jsonl'), reqs.map((r) => JSON.stringify(r)).join('\n') + '\n');
  fs.writeFileSync(path.join(dir, 'decided_by_rules.json'), JSON.stringify(ruled, null, 1));
  const right = ruled.filter((r) => r.got === r.gold).length;
  console.log(JSON.stringify({ step, what: S.what, cases: cases.length, decided_by_rules: ruled.length, rules_right: right, need_model: reqs.length }));
}

function score(step, dir, answersPath) {
  const S = STEPS[step];
  const reqs = readJsonl(path.join(dir, 'requests.jsonl'));
  const ruled = JSON.parse(fs.readFileSync(path.join(dir, 'decided_by_rules.json'), 'utf8'));
  const ans = {}; for (const a of readJsonl(answersPath)) ans[a.id] = a;
  const rows = ruled.map((r) => ({ id: r.id, gold: r.gold, got: r.got, by: 'rules' }));
  let missing = 0;
  for (const r of reqs) {
    const a = ans[r.id];
    if (!a) { missing++; continue; }
    const llmCtx = readAnswer(r.state, a.resp, !!(r.llm || {}).json);
    const fin = S.finish(r.state, llmCtx);
    rows.push({ id: r.id, gold: r.gold, got: S.got({ triage: fin }), by: llmCtx.llm.ok ? 'model' : 'model failed' });
  }
  const right = rows.filter((x) => x.got === x.gold).length;
  const m = rows.filter((x) => x.by !== 'rules');
  const out = { step, done: rows.length, of: ruled.length + reqs.length, not_answered_yet: missing, right,
    model_cases: m.length, model_right: m.filter((x) => x.got === x.gold).length, model_failed: m.filter((x) => x.by === 'model failed').length };
  fs.writeFileSync(path.join(dir, 'score_' + path.basename(answersPath, '.jsonl') + '.json'), JSON.stringify({ summary: out, rows }, null, 1));
  console.log(JSON.stringify(out));
}

const [cmd, step, dir, extra] = process.argv.slice(2);
if (!STEPS[step]) { console.error('steps: ' + Object.keys(STEPS).join(', ')); process.exit(2); }
if (cmd === 'prepare') prepare(step, dir);
else if (cmd === 'score') score(step, dir, extra);
else { console.error('usage: prepare|score'); process.exit(2); }
