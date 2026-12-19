#!/usr/bin/env node
// ops5_steps.js - OPS-5 CV points with the workflow's own code (OPS5 SUB 10). prepare: the rubric's words first, writes
// requests.jsonl for CVs with points the words did not find. score: puts each model answer through CORE SUB 50 > Read answer
// and Score with evidence, then compares the points it added with the answer key.
'use strict';
const fs = require('fs'); const path = require('path');
const BP = path.join(__dirname, '..', '..', 'autoflow_blueprint'); const WF = path.join(BP, 'workflows');
const find = (key) => { for (const d of fs.readdirSync(WF)) for (const sub of ['', 'main', 'alt']) { const p = path.join(WF, d, sub, key + '.json'); if (fs.existsSync(p)) return JSON.parse(fs.readFileSync(p, 'utf8')); } throw new Error('no ' + key); };
const code = (key, node) => find(key).nodes.find((x) => x.name === node).parameters.jsCode;
const run = (js, items, refs) => { const wrap = (a) => a.map((j) => ({ json: j })); const $input = { all: () => wrap(items), first: () => wrap(items)[0] };
  const $ = (n) => { const r = (refs || {})[n]; if (!r) throw new Error('no ref ' + n); return { first: () => ({ json: r[0] }), all: () => wrap(r), isExecuted: true }; };
  return new Function('$input', '$', js)($input, $).map((x) => x.json); };
const settings = () => JSON.parse(find('OPS5_MAIN_01').nodes.find((n) => n.name === 'Config').parameters.jsonOutput).settings;
const readJsonl = (p) => fs.existsSync(p) ? fs.readFileSync(p, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)) : [];

function prepare(dir) {
  fs.mkdirSync(dir, { recursive: true });
  const S = settings(); const reqs = []; let words = 0;
  for (const set of ['holdout.json', 'scenarios.json']) {
    for (const c of JSON.parse(fs.readFileSync(path.join(BP, 'demo_data', 'ops5', set), 'utf8')).cvs) {
      const out = run(code('OPS5_SUB_10', 'Read the application'), [{ settings: S, now: '2027-03-15T10:00:00Z',
        raw: { name: c.name, email: c.email, phone: c.phone || '', role: c.role, consent: 'yes', cv_text: c.cv_text } }])[0];
      if (out.stop) continue;
      if (out.need_model) reqs.push({ id: set.replace('.json', '') + ':' + c.id, key: c.key, state: out }); else words++;
    }
  }
  fs.writeFileSync(path.join(dir, 'requests.jsonl'), reqs.map((r) => JSON.stringify(r)).join('\n') + (reqs.length ? '\n' : ''));
  console.log(JSON.stringify({ words_found_all: words, need_model: reqs.length, open_points: reqs.reduce((a, r) => a + r.state.scr.nice.filter((n) => !n.quote).length, 0) }));
}

function score(dir, answersPath) {
  const reqs = readJsonl(path.join(dir, 'requests.jsonl')); const ans = {}; for (const a of readJsonl(answersPath)) ans[a.id] = a;
  const READ = code('CORE_SUB_50', 'Read answer'); const rows = []; let asked = 0, rightAdd = 0, wrongAdd = 0, missed = 0, dropped = 0;
  for (const r of reqs) {
    const a = ans[r.id]; if (!a) continue;
    const llmCtx = run(READ, [a.resp], { 'Build request': [{ want_json: true, provider: 'groq', model: '', started: Date.now() }], Start: [r.state] })[0];
    const out = run(code('OPS5_SUB_10', 'Score with evidence'), [Object.assign({}, JSON.parse(JSON.stringify(r.state)), { llm: llmCtx.llm })])[0];
    const open = r.state.scr.nice.filter((n) => !n.quote).map((n) => n.key);
    const ev = JSON.parse(out.cand.evidence).filter((e) => e.by === 'model').map((e) => e.key);
    const truth = (r.key || {}).points || [];
    for (const k of open) { asked++; const t = truth.includes(k); const g = ev.includes(k);
      if (g && t) rightAdd++; else if (g && !t) wrongAdd++; else if (!g && t) missed++; }
    dropped += Number(out.cand.model_dropped || 0);
    rows.push({ id: r.id, open, added: ev, truth_points: truth });
  }
  const out = { cvs: rows.length, of: reqs.length, open_points: asked, right_added: rightAdd, wrong_added: wrongAdd, missed, quotes_dropped_by_check: dropped };
  fs.writeFileSync(path.join(dir, 'score_' + path.basename(answersPath, '.jsonl') + '.json'), JSON.stringify({ summary: out, rows }, null, 1));
  console.log(JSON.stringify(out));
}
const [cmd, dir, extra] = process.argv.slice(2);
if (cmd === 'prepare') prepare(dir); else if (cmd === 'score') score(dir, extra); else console.error('usage: prepare <dir> | score <dir> <answers>');
