#!/usr/bin/env node
// mix_steps.js - replays saved answers through the NEW build's own nodes (the mix, 19 Dec 2026). No model is called.
//   node mix_steps.js sal1 <dm_answers.jsonl> <copies_words true|false> <llm_answers.jsonl> [<more llm answers> ...]
//   node mix_steps.js sup2 <dm_answers.jsonl> false <llm_answers.jsonl>
// SAL-1: Build decision questions > CORE SUB 71 Read the answers > Read its answer > (sure) Check answer, or
//        (not sure) Write the AI question > CORE SUB 50 Read answer > Check answer. SUP-2: the same with SUP2 SUB 10's nodes.
'use strict';
const fs = require('fs');
const path = require('path');

const BP = path.join(__dirname, '..', '..', 'autoflow_blueprint');
const WF = path.join(BP, 'workflows');
const find = (key) => { for (const d of fs.readdirSync(WF)) for (const sub of ['', 'main']) { const p = path.join(WF, d, sub, key + '.json'); if (fs.existsSync(p)) return JSON.parse(fs.readFileSync(p, 'utf8')); } throw new Error('no ' + key); };
const js = (key, name) => { const n = find(key).nodes.find((x) => x.name === name); if (!n) throw new Error(key + ': no node ' + name); return n.parameters.jsCode; };
const run = (key, name, items, refs) => {
  const wrap = (a) => a.map((j) => ({ json: j }));
  const $input = { all: () => wrap(items), first: () => wrap(items)[0] };
  const $ = (n) => { const r = (refs || {})[n]; if (!r) throw new Error('no ref ' + n); return { first: () => ({ json: r[0] }), all: () => wrap(r) }; };
  return new Function('$input', '$', js(key, name))($input, $).map((x) => x.json);
};
const readJsonl = (p) => fs.readFileSync(p, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));
const NEEDS_APPROVAL = new Set(['pricing_question', 'advice_question']);
const NO_REPLY = new Set(['spam', 'other']);
const worstOf = (gold, got) => (NEEDS_APPROVAL.has(gold) && !NEEDS_APPROVAL.has(got)) || (!NO_REPLY.has(gold) && NO_REPLY.has(got));

const [step, dmPath, copies, ...llmPaths] = process.argv.slice(2);
const dir = path.dirname(dmPath);
const reqs = readJsonl(path.join(dir, 'requests.jsonl'));
const ruled = JSON.parse(fs.readFileSync(path.join(dir, 'decided_by_rules.json'), 'utf8'));
const dm = {}; for (const r of readJsonl(dmPath)) dm[r.id] = r;
const llm = {}; for (const p of llmPaths) for (const r of readJsonl(p)) llm[r.id] = r;
const KEY = step === 'sal1' ? 'CORE_SUB_53' : 'SUP2_SUB_10';
const rows = ruled.map((r) => ({ id: r.id, gold: r.gold, got: r.got, by: 'rules' }));
let missingDm = 0; let missingLlm = 0;
for (const r of reqs) {
  const d = dm[r.id];
  if (!d) { missingDm++; continue; }
  const ctx0 = JSON.parse(JSON.stringify(r.state));
  ctx0.settings.decision = { route: 'api', threshold: 0.5, timeout_ms: 8000, api: { model: d.model, copies_words: copies === 'true' } };
  const ctx1 = run(KEY, step === 'sal1' ? 'Build decision questions' : 'Write the questions', [ctx0])[0];
  const read = run('CORE_SUB_71', 'Read the answers', [{ answers: d.dm, model: d.model, usage: (d.resp || {}).usage || {} }],
    { 'Write the questions': [{ model: d.model, copies_words: copies === 'true', started: Date.now() - (d.ms || 0) }], Start: [ctx1] })[0];
  const ctx2 = run(KEY, 'Read its answer', [read])[0];
  let final; let by;
  if (ctx2.decision_sure) { final = ctx2; by = 'decision model'; }
  else {
    const a = llm[r.id];
    if (!a) { missingLlm++; rows.push({ id: r.id, gold: r.gold, got: null, by: 'text model (no saved answer yet)', why: ctx2.decision_note }); continue; }
    const withPrompt = step === 'sal1' ? run(KEY, 'Write the AI question', [ctx2])[0] : ctx2;
    const llmCtx = run('CORE_SUB_50', 'Read answer', [a.resp], { 'Build request': [{ want_json: true, provider: 'groq', model: '', started: Date.now() }], Start: [withPrompt] })[0];
    final = Object.assign({}, withPrompt, { llm: llmCtx.llm }); by = 'text model';
  }
  let got;
  if (step === 'sal1') got = run(KEY, 'Check answer', [final])[0].classification.intent;
  else got = run(KEY, 'Check the topic', [Object.assign(final, { person: { record_key: 'P1' } })])[0].triage.topic;
  rows.push({ id: r.id, gold: r.gold, part: r.part, got, by, why: ctx2.decision_note });
}
const done = rows.filter((x) => x.got !== null);
const out = { step, decision_model: path.basename(dmPath), copies_words: copies === 'true', of: ruled.length + reqs.length, scored: done.length,
  waiting_for_a_text_model_answer: missingLlm, no_decision_answer: missingDm, right: done.filter((x) => x.got === x.gold).length,
  by_rules: rows.filter((x) => x.by === 'rules').length, by_decision_model: rows.filter((x) => x.by === 'decision model').length,
  by_text_model: rows.filter((x) => x.by.startsWith('text model')).length };
if (step === 'sal1') out.worst = done.filter((x) => worstOf(x.gold, x.got)).length;
const why = {}; for (const x of rows) if (x.by.startsWith('text model')) { const k = String(x.why || '').replace(/\(.*\)/, '').trim(); why[k] = (why[k] || 0) + 1; }
out.why_text_model = why;
fs.writeFileSync(path.join(dir, `newbuild_${step}_${path.basename(dmPath, '.jsonl')}.json`), JSON.stringify({ summary: out, rows }, null, 1));
console.log(JSON.stringify(out));
