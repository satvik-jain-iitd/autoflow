#!/usr/bin/env node
// test_ai_steps.js - the AI-step fixes of 24 Dec 2026, plus the Claude switch in CORE SUB 50.
// Runs the exact Code-node JavaScript from the built files with small stubs. No n8n, no model, no network.
//   node blueprint/test_ai_steps.js            (from autoflow_blueprint, after every build)
//   node blueprint/test_ai_steps.js <folder>   tests another build's workflows folder
'use strict';
const fs = require('fs');
const path = require('path');
const ROOT = process.argv[2] || path.join(__dirname, '..', 'workflows');
const wf = (sub, key) => JSON.parse(fs.readFileSync(path.join(ROOT, sub, key + '.json'), 'utf8'));
const code = (sub, key, node) => { const n = wf(sub, key).nodes.find((x) => x.name === node); if (!n) throw new Error(key + ' has no step ' + node); return n.parameters.jsCode; };
const wrap = (a) => a.map((json) => ({ json }));
const run = (js, items, refs) => new Function('$input', '$', js)({ all: () => wrap(items), first: () => wrap(items)[0] },
  (n) => ({ all: () => wrap((refs || {})[n] || []), first: () => wrap((refs || {})[n] || [])[0] })).map((x) => x.json);
const copy = (o) => JSON.parse(JSON.stringify(o));
let failed = 0; let total = 0;
const check = (name, ok, got) => { total++; if (!ok) { failed++; console.log('FAIL  ' + name + '  got: ' + String(JSON.stringify(got)).slice(0, 300)); } };
const attempt = (name, fn) => { try { fn(); } catch (e) { check(name + ' (it stopped: ' + e.message + ')', false, null); } };

// ---- 1. "retainer" is a price word (SAL-1 exam, round 1: two of the three bad misses)
const CHK = code('core', 'CORE_SUB_53', 'Check answer');
const classify = (text, data, settings) => run(CHK, [{ settings: Object.assign({ services: [{ name: 'Work', required_fields: [] }] }, settings), message: { text, subject: '', service_selected: '' },
  llm: { ok: true, data: Object.assign({ intent: 'new_enquiry', urgency: 'normal', service: 'Work', details: {} }, data), model_used: 't' } }])[0].classification;
for (const t of ['What are your monthly retainers?', 'Do you work on a retainer basis? What would it be for social media?', 'Is there a retainer fee for a lawyer?']) {
  check('retainer: "' + t + '" goes to a person as a price question', classify(t).intent === 'pricing_question', classify(t).intent);
}
check('retainer: an existing customer who names a retainer stays one, with the price flag', (() => { const c = classify('Our retainer ends this month, please send the report.', { intent: 'existing_customer' }); return c.intent === 'existing_customer' && c.risk === 'price'; })(), 0);
check('retainer: "retain" and "retained" are not price words', classify('We want to retain more clients. Can you run our ads?').intent === 'new_enquiry', 0);

// ---- 2. Day and time words the detector did not know
const detail = (type, text) => (classify(text, {}, { services: [{ name: 'Work', required_fields: ['f'] }], field_labels: { f: 'Detail' }, field_types: { f: type } }).given_details || {}).f;
const YES = {
  date: [
    // seen in round 1: the model read them right, the step threw them away
    ['We need delivery in two weeks.', 'in two weeks'], ['Can it reach us in three days?', 'in three days'], ['We need it before the end of the month.', 'before the end of the month'],
    ['Please send 40 by month end.', 'by month end'], ['Can I come tmrw?', 'tmrw'], ['Aaj aa sakte hain kya?', 'Aaj'], ['Agle hafte ka time milega?', 'Agle hafte'],
    // not seen before
    ['Need it within 10 days.', 'within 10 days'], ['Kal subah free hoon.', 'Kal'], ['Parso chalega.', 'Parso'], ['Kal ke liye slot hai?', 'Kal'], ['Aaj hi chahiye.', 'Aaj'], ['Is hafte koi slot hai?', 'Is hafte'], ['Shanivar ko aa jaun?', 'Shanivar'],
    ['Somvar ko milte hain.', 'Somvar'], ['Before Diwali please.', 'Before Diwali'], ['It has to arrive by the end of next week.', 'by the end of next week'], ['कल आ सकते हैं?', 'कल'], ['अगले हफ्ते चाहिए', 'अगले हफ्ते'],
    ['Next Tuesday works.', 'Next Tuesday'], ['On 12 March please', '12 March']],
  when: [
    ['Please finish before the filing deadline.', 'before the filing deadline'], ['We need it out before our funding announcement.', 'before our funding announcement'], ['Is mahine ke end tak chahiye.', 'Is mahine ke end tak'],
    ['We want to start within the next three months.', 'within the next three months'], ['March se join karna hai.', 'March se'], ['We launch in about six weeks.', 'in about six weeks'], ['Timeline is flexible.', 'flexible'],
    ['Agle mahine tak ho jaye.', 'Agle mahine tak'], ['Jaldi se jaldi chahiye.', 'Jaldi se jaldi'], ['Ready before the wedding.', 'before the wedding'], ['Over the next few months.', 'the next few months'], ['In 2 to 3 weeks.', 'In 2 to 3 weeks'],
    ['Do mahine mein karna hai.', 'Do mahine mein'], ['As soon as possible', 'As soon as possible'], ['before September', 'before September'], ['12 December tak chahiye.', '12 December tak']],
  year: [['Is saal ka return file karna hai.', 'Is saal'], ['Pichle saal ka bhi baaki hai.', 'Pichle saal'], ['Return for last year.', 'last year'], ['FY 2025-26', 'FY 2025-26'], ['Agle saal ke liye plan.', 'Agle saal']],
  time: [['I can come after 5.', 'after 5'], ['Any slot around 11 works for me.', 'around 11'], ['Before 6 is best.', 'Before 6'], ['Shaam ko aa sakta hoon.', 'Shaam'], ['Subah 9 baje.', 'Subah'], ['7 baje ke baad', '7 baje'], ['after 5 pm', '5 pm'], ['In the evening', 'evening']],
};
for (const type of Object.keys(YES)) for (const [t, want] of YES[type]) {
  const got = detail(type, t); check(`${type}: "${t}" gives the detail`, !!got && got.toLowerCase().includes(want.toLowerCase()) && t.toLowerCase().includes(got.toLowerCase()), got);
}
// Words that look close but are no day, time, time frame or year for us.
const NO = {
  date: ['I have had this pain for two weeks.', 'We ordered 3 days ago.', 'I waited in the queue.', 'We have 12 people in the team.', 'Kalpana here, I need a cleaning.', 'Main kaafi time se dhoondh rahi hoon.', 'My order was late in the last two weeks.', 'The month end close is slow for us.', 'Aajay speaking.', 'Aaj tak koi update nahi aaya.', 'Kal ki appointment cancel karni hai.', 'Kal se dard ho raha hai.', 'Kal raat se bukhar hai.'],
  when: ['We have run ads before.', 'We are a team of six.', 'I saw it before.', 'Our last agency took three months.', 'Before you ask, yes we have a site.', 'My flexibility is poor.', 'March past photos are needed.'],
  year: ['We are a 12 year old company.', 'My son is 5 years old.', 'Saal bhar se dard hai.'],
  time: ['After 5 days the pain came back.', 'We are looking for around 11 people.', 'Before 6 sessions I felt fine.', 'after 5 years of work', 'around 10% off', 'About 3 teeth hurt.', 'after 12 March', 'Around 5 lakh', 'after 2 kids'],
};
for (const type of Object.keys(NO)) for (const t of NO[type]) { const got = detail(type, t); check(`${type}: "${t}" gives no detail`, !got, got); }

// ---- 3. CORE SUB 50: a broken JSON answer is asked again, once
const F50 = wf('core', 'CORE_SUB_50'); const BUILD = code('core', 'CORE_SUB_50', 'Build request'); const READ = code('core', 'CORE_SUB_50', 'Read answer');
const nx = (n, out) => (((F50.connections[n] || {}).main || [])[out] || []).map((x) => x.node);
const cond = (F50.nodes.find((n) => n.name === 'Ask once more?') || { parameters: { conditions: { conditions: [{ leftValue: '={{ false }}' }] } } }).parameters.conditions.conditions[0].leftValue;
const step = (n) => code('core', 'CORE_SUB_50', n);
// The whole workflow in the order n8n walks it. answers(request, which ask, place) stands in for the AI.
const call = (ctxs, answers, depth) => { depth = depth || 0; if (depth > 4) throw new Error('it asks for ever'); const refs = { Start: copy(ctxs) }; const asked = [];
  const reqs = run(BUILD, copy(ctxs), refs); refs['Build request'] = reqs; asked.push(reqs);
  let out = run(READ, reqs.map((q, i) => answers(q, depth, i)), refs); refs['Read answer'] = copy(out);
  const yes = new Function('$', 'return (' + String(cond).replace(/^=\{\{|\}\}$/g, '') + ')')((n) => ({ all: () => wrap(refs[n]) })) === true;
  if (yes) { const inner = call(run(step('Write it again'), copy(out), refs), answers, depth + 1); asked.push(...inner.asked); out = run(step('Put the answers together'), inner.out, refs); }
  if (F50.nodes.some((n) => n.name === 'Hand back the answer')) out = run(step('Hand back the answer'), out, refs);
  return { out, asked }; };
const S = { settings: { ai: { provider: 'groq', base_url: 'https://x/v1', model: 'm', temperature: 0 } } };
const ask = (user, o) => Object.assign(copy(S), { llm_request: Object.assign({ user, json: true }, o) });
const say = (t) => ({ choices: [{ message: { content: t } }], model: 'm', usage: { prompt_tokens: 10, completion_tokens: 5, cost: 0.001 } });
attempt('again', () => {
  const self = (F50.nodes.find((n) => n.name === 'Ask the AI again') || { parameters: { workflowId: {} } }).parameters.workflowId.value;
  check('again: the workflow has the choice, and the second ask is this same workflow', nx('Read answer', 0).join() === 'Ask once more?' && nx('Write it again', 0).join() === 'Ask the AI again' && self === '={{ $workflow.id }}', self);
  check('again: both lanes end at one last step', nx('Put the answers together', 0).join() === 'Hand back the answer' && nx('Skip: no need', 0).join() === 'Hand back the answer', F50.connections['Skip: no need']);
  let r = call([ask('one')], () => say('{"a":1}'));
  check('again: a good answer is asked once', r.asked.length === 1 && r.out[0].llm.ok && r.out[0].llm.data.a === 1, r);
  r = call([ask('one')], (q, n) => say(n ? '{"a":2}' : '{"a": 1, "b": "say "hi""}'));
  check('again: a broken answer is asked again and the second answer counts', r.asked.length === 2 && r.out[0].llm.ok && r.out[0].llm.data.a === 2, r);
  check('again: the second question says what was wrong', /not valid JSON/i.test(r.asked[1][0].body.messages.map((m) => m.content).join(' ')) && !/not valid JSON/i.test(r.asked[0][0].body.messages.map((m) => m.content).join(' ')), r.asked[1]);
  check('again: both asks are counted in the tokens and the cost', r.out[0].llm.tries === 2 && Math.abs(r.out[0].llm.cost - 0.002) < 1e-9, r.out[0].llm);
  r = call([ask('one')], () => say('{"a": broken'));
  check('again: twice broken stops with a clear error, never a third ask', r.asked.length === 2 && r.out[0].llm.ok === false && /JSON/.test(r.out[0].llm.error), r.out);
  r = call([ask('one'), ask('two'), ask('three')], (q) => say(/not valid JSON/i.test(JSON.stringify(q.body)) ? '{"who":"again"}' : /two/.test(JSON.stringify(q.body)) ? '{"who": oops' : '{"who":"first"}'));
  check('again: with three questions only the broken one is asked again', r.asked.length === 2 && r.asked[1].length === 1 && /two/.test(JSON.stringify(r.asked[1][0].body)), r.asked.map((x) => x.length));
  check('again: all three come back, each with its own question', r.out.length === 3 && r.out.map((o) => o.llm.data.who).join() === 'first,again,first' && r.out.map((o) => o.llm_request.user).join() === 'one,two,three', r.out);
  check('again: no helper words stay on the note', r.out.every((o) => !Object.keys(o).some((k) => k.startsWith('_'))), Object.keys(r.out[0]));
  r = call([ask('one', { json: false })], () => say('{"a": broken'));
  check('again: plain text answers are never asked again', r.asked.length === 1 && r.out[0].llm.ok, r);
  r = call([ask('one')], () => ({ error: { message: 'Rate limit' } }));
  check('again: a failed call is not asked again here (the ask step already tried three times)', r.asked.length === 1 && !r.out[0].llm.ok, r);
  r = call([ask('one')], () => say(''));
  check('again: an empty answer is not asked again', r.asked.length === 1 && /empty/.test(r.out[0].llm.error), r);
});

// ---- 4. CORE SUB 50: the Claude switch (off by default)
const claude = { provider: 'anthropic', model: 'claude-haiku-5-5', effort: 'low', thinking_room: 1024, price_per_mtok: { in: 0.10, out: 0.50 } };
const cIn = (o) => ({ settings: { ai: Object.assign({}, S.settings.ai, { max_tokens: 800, use_claude: true, claude }, o) }, llm_request: { system: 'Sort this.', user: 'Need a quote', json: true } });
const b1 = (ctx) => run(BUILD, [copy(ctx)], { Start: [ctx] })[0];
attempt('claude', () => {
  const b = b1(cIn());
  check('claude: the switch sends the question to Claude', b.route === 'alt_anthropic' && b.url === 'https://api.anthropic.com/v1/messages' && b.body.model === 'claude-haiku-5-5', b);
  check('claude: no temperature, room to think on top, effort in its place', !('temperature' in b.body) && b.body.max_tokens === 1824 && b.body.output_config.effort === 'low', b.body);
  check('claude: the switch off, or on with nothing filled in, changes nothing', JSON.stringify([b1(cIn({ use_claude: false })).body, b1(cIn({ claude: null })).body]) === JSON.stringify([b1(cIn({ use_claude: undefined, claude: undefined })).body, b1(cIn({ use_claude: undefined, claude: undefined })).body]), 0);
  const read = (resp) => call([cIn()], () => resp).out[0].llm;
  const ok = read({ model: 'claude-haiku-5-5', stop_reason: 'end_turn', content: [{ type: 'thinking', thinking: '' }, { type: 'text', text: '{"intent":"quote"}' }], usage: { input_tokens: 543, output_tokens: 120 } });
  check('claude: the text is read, the thinking is skipped, the cost is worked out', ok.ok && ok.data.intent === 'quote' && ok.cost === 0.0001143, ok);
  const no = read({ content: [], stop_reason: 'refusal', stop_details: { category: 'cyber' }, usage: {} });
  check('claude: a declined question is an error with its reason, asked once', !no.ok && /declined this request \(cyber\)/.test(no.error) && (no.tries || 1) === 1, no);
  const cut = read({ content: [{ type: 'text', text: '{"intent":"quote","n":{"a":1}' }], stop_reason: 'max_tokens', usage: {} });
  check('claude: half an answer is never used', !cut.ok && /cut off/.test(cut.error) && cut.data === null, cut);
  const none = read({ content: [{ type: 'thinking', thinking: '' }], stop_reason: 'max_tokens', usage: {} });
  check('claude: thinking that used every token says so', !none.ok && /thinking used every token/.test(none.error), none);
  const node = F50.nodes.find((n) => n.name === 'ALT: Call Anthropic').parameters;
  check('claude: the key comes from the Anthropic credential of n8n', node.nodeCredentialType === 'anthropicApi' && node.authentication === 'predefinedCredentialType', node);
});

{ // the other sign-ins of the builder stay as they were
  const g = wf('sup5', 'SUP5_SUB_13').nodes.filter((n) => n.type.endsWith('httpRequest') && n.parameters.authentication).map((n) => n.parameters);
  check('sign-in: a generic one (Google reviews, oAuth2Api) stays generic', g.some((p) => p.genericAuthType === 'oAuth2Api') && g.every((p) => p.authentication === 'genericCredentialType'), g.map((p) => p.authentication));
}

console.log(`${total - failed} of ${total} AI-step checks passed`);
process.exit(failed ? 1 : 0);
