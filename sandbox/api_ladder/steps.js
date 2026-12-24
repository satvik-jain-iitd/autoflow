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

// ---- SAL-1 sort: the locked 205-message exam, sent through the CURRENT build's own code (Rule checks, Build prompt,
// CORE SUB 50 Build request with the built Config's AI settings, Read answer, Check answer).
const PILOT = path.join(__dirname, '..', 'examples_pilot');
const NEEDS_APPROVAL = new Set(['pricing_question', 'advice_question']);
const NO_REPLY = new Set(['spam', 'other']);
const worstOf = (gold, got) => (NEEDS_APPROVAL.has(gold) && !NEEDS_APPROVAL.has(got)) || (!NO_REPLY.has(gold) && NO_REPLY.has(got));
function sal1Cases() {
  const crypto = require('crypto');
  const exPath = path.join(PILOT, 'data', 'exam.json');
  const lock = JSON.parse(fs.readFileSync(path.join(PILOT, 'data', 'LOCK.json'), 'utf8'));
  if (crypto.createHash('sha256').update(fs.readFileSync(exPath)).digest('hex') !== lock.exam_sha256) throw new Error('exam.json is not the locked file');
  const exam = JSON.parse(fs.readFileSync(exPath, 'utf8')).rows.filter((r) => r.rule == null && !r.skip);
  const AI = config('SAL1_MAIN_01').ai;
  const settingsFor = {};
  const src = {};
  for (const ind of ['accounting_firm', 'd2c_store', 'dental_clinic', 'law_immigration', 'marketing_agency']) {   // never interior_design
    const s = JSON.parse(fs.readFileSync(path.join(DEMO, 'sal1', ind, 'settings.json'), 'utf8'));
    settingsFor[ind] = Object.assign({ business: { name: s.business_name || '', industry: s.industry || '' }, services: s.services || [], field_labels: s.field_labels || {}, ai: AI },
      s.classify ? { classify: s.classify } : {});
    const exp = {}; for (const e of JSON.parse(fs.readFileSync(path.join(DEMO, 'sal1', ind, 'expected.json'), 'utf8'))) exp[e.enquiry_id] = e;
    for (const r of JSON.parse(fs.readFileSync(path.join(DEMO, 'sal1', ind, 'enquiries.json'), 'utf8'))) {
      const e = exp[r.enquiry_id];
      src[`${ind}:${r.enquiry_id}`] = { subject: r.subject || '', text: r.message || '', channel: r.channel || 'form', service_selected: r.service_selected || '',
        is_customer: !!e.is_existing_customer, is_follow_up: !!e.duplicate_of };
    }
  }
  for (const r of JSON.parse(fs.readFileSync(path.join(PILOT, 'src', 'hard_rows.json'), 'utf8')).rows) {
    src[r.id] = { subject: r.subject || '', text: r.text, channel: r.channel || 'form', service_selected: '', is_customer: false, is_follow_up: false };
  }
  return exam.map((r) => {
    const m = src[r.id];
    if (!m) throw new Error('no source for ' + r.id);
    const joined = m.subject && m.subject.trim() ? m.subject.trim() + '\n' + m.text.trim() : m.text.trim();
    if (joined !== r.text) throw new Error('source text differs from the exam for ' + r.id);
    return { id: r.id, gold: r.gold, part: r.part,
      ctx: { settings: settingsFor[r.industry], message: { text: m.text, subject: m.subject, channel: m.channel, service_selected: m.service_selected, is_auto_reply: false },
        person: { is_customer: m.is_customer, is_follow_up: m.is_follow_up } } };
  });
}

const STEPS = {
  sal1: {
    what: 'SAL-1 sort: CORE SUB 53 Rule checks, Build prompt, CORE SUB 50 Build request (built Config AI settings), Read answer, Check answer',
    cases: sal1Cases,
    rules(c) { return run(code('CORE_SUB_53', 'Check the fixed rules'), [c.ctx])[0]; },
    needsModel(out) { return !(out.classification && out.classification.decided); },
    request(out) {
      const p = run(code('CORE_SUB_53', 'Write the AI question'), [out])[0];
      out.llm_request = p.llm_request;
      return p.llm_request;
    },
    body(out) { return run(code('CORE_SUB_50', 'Build request'), [out])[0].body; },
    finish(out, llmCtx) { return run(code('CORE_SUB_53', 'Check answer'), [Object.assign({}, out, { llm: llmCtx.llm })])[0].classification; },
    got(out) { return out.classification ? out.classification.intent : out.intent; },
    gotFinal(fin) { return fin.intent; },
  },
  sup2: {
    what: 'SUP-2 Messages sorted: SUP2 SUB 10 > Look for clear words, the model when rules find no single topic, then Check the topic',
    cases() {
      const S = config('SUP2_MAIN_01');
      const msgs = [];
      for (const f of ['holdout.json', 'holdout_c.json']) {
        for (const m of JSON.parse(fs.readFileSync(path.join(DEMO, 'sup2', f), 'utf8')).messages) msgs.push(Object.assign({ set: f }, m));
      }
      return msgs.map((m) => ({ id: m.id, gold: m.topic, text: m.text, set: m.set,
        ctx: { settings: S, message: { subject: '', text: m.text, sender: { email: 'customer@example.com' } }, person: {} } }));
    },
    rules(c) { return run(code('SUP2_SUB_10', 'Look for clear words'), [c.ctx])[0]; },
    needsModel(out) { return !out.triage.topic; },
    request(out) { return out.llm_request; },
    finish(out, llmCtx) {
      const ctx = Object.assign({}, out, { llm: llmCtx.llm, person: { record_key: 'P1' } });
      return run(code('SUP2_SUB_10', 'Check the topic'), [ctx])[0].triage;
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
    if (S.needsModel(out)) {
      const llm = S.request(out);
      const row = { id: c.id, gold: c.gold, part: c.part, llm, state: out };
      if (S.body) row.body = S.body(out);           // the exact request the build sends
      reqs.push(row);
    } else ruled.push({ id: c.id, gold: c.gold, part: c.part, got: S.got(out) });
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
    rows.push({ id: r.id, gold: r.gold, part: r.part, got: S.gotFinal ? S.gotFinal(fin) : S.got({ triage: fin }), by: llmCtx.llm.ok ? 'model' : 'model failed' });
  }
  const right = rows.filter((x) => x.got === x.gold).length;
  const m = rows.filter((x) => x.by !== 'rules');
  const out = { step, done: rows.length, of: ruled.length + reqs.length, not_answered_yet: missing, right,
    model_cases: m.length, model_right: m.filter((x) => x.got === x.gold).length, model_failed: m.filter((x) => x.by === 'model failed').length };
  if (step === 'sal1') {
    out.worst = rows.filter((x) => worstOf(x.gold, x.got)).length;
    for (const pt of ['demo', 'hard']) { const xs = rows.filter((x) => x.part === pt); out[pt] = `${xs.filter((x) => x.got === x.gold).length} of ${xs.length}`; }
  }
  fs.writeFileSync(path.join(dir, 'score_' + path.basename(answersPath, '.jsonl') + '.json'), JSON.stringify({ summary: out, rows }, null, 1));
  console.log(JSON.stringify(out));
}

const [cmd, step, dir, extra] = process.argv.slice(2);
if (!STEPS[step]) { console.error('steps: ' + Object.keys(STEPS).join(', ')); process.exit(2); }
if (cmd === 'prepare') prepare(step, dir);
else if (cmd === 'score') score(step, dir, extra);
else { console.error('usage: prepare|score'); process.exit(2); }
