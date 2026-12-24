#!/usr/bin/env node
// desk_sup2.js - node replay of SUP-2's labelling: the exact Code-node JavaScript from the built SUP2 SUB 10 ('Look for
// clear words', 'Check the topic') with the model called directly at settings.ai (the same request CORE SUB 50 sends).
// A cheap inner loop; the n8n replay (replay_sup2.py) is the proof.   node install/desk_sup2.js [A|B]
'use strict';
const fs = require('fs'); const path = require('path');
const root = path.join(__dirname, '..');
const wf = JSON.parse(fs.readFileSync(path.join(root, 'workflows', 'sup2', 'SUP2_SUB_10.json'), 'utf8'));
const main = JSON.parse(fs.readFileSync(path.join(root, 'workflows', 'sup2', 'main', 'SUP2_MAIN_01.json'), 'utf8'));
const S = JSON.parse(main.nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
const js = (n) => wf.nodes.find(x => x.name === n).parameters.jsCode;
const run = (code, json) => new Function('$input', code)({ all: () => [{ json }], first: () => ({ json }) })[0].json;
const set = process.argv[2] || 'A';
const msgs = set === 'B' || set === 'C' ? JSON.parse(fs.readFileSync(path.join(root, 'demo_data', 'sup2', set === 'B' ? 'holdout.json' : 'holdout_c.json'))).messages.map(m => Object.assign({ email: 'x@example.com' }, m))
  : JSON.parse(fs.readFileSync(path.join(root, 'demo_data', 'sup2', 'scenarios.json'))).messages;
(async () => {
  let ok = 0, urgMiss = 0, falseUrg = 0, byModel = 0; const wrong = [];
  for (const m of msgs) {
    let ctx = run(js('Look for clear words'), { settings: S, message: { subject: '', text: m.text, sender: { email: m.email } }, person: {} });
    if (!ctx.triage.topic) {
      byModel++;
      const r = ctx.llm_request; const sys = r.system + '\nReply with one JSON object only. No text before or after it.';
      const res = await fetch('http://127.0.0.1:11434/v1/chat/completions', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: S.ai.model, temperature: r.temperature, max_tokens: r.max_tokens, response_format: { type: 'json_object' },
          messages: [{ role: 'system', content: sys }, { role: 'user', content: r.user }] }) }).then(x => x.json());
      let data = {}; try { data = JSON.parse(res.choices[0].message.content); } catch (e) { data = {}; }
      ctx.llm = { ok: true, data, model_used: res.model };
    }
    ctx = run(js('Check the topic'), ctx);
    const t = ctx.triage; const good = t.topic === m.topic; ok += good;
    if (m.urgent && t.urgency !== 'high') urgMiss++; if (!m.urgent && t.urgency === 'high') falseUrg++;
    if (!good || m.urgent !== (t.urgency === 'high')) wrong.push(`${m.id} want ${m.topic}${m.urgent ? '+U' : ''} got ${t.topic}${t.urgency === 'high' ? '+U' : ''} (${t.decided_by}): ${m.text.slice(0, 70)}`);
  }
  console.log(`set ${set}: topic ${ok}/${msgs.length} = ${(100 * ok / msgs.length).toFixed(1)}%, urgent missed ${urgMiss}, routine marked urgent ${falseUrg}, model calls ${byModel}`);
  wrong.forEach(x => console.log('  - ' + x));
})();
