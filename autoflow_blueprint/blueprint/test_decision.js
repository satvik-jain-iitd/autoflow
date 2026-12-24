#!/usr/bin/env node
// test_decision.js - the mix (19 Dec 2026): a decision model answers first, the text model only when it is not sure.
// Runs the exact Code-node JavaScript of CORE SUB 71, CORE SUB 53 and SUP2 SUB 10 from the built files with stubs.
//   node blueprint/test_decision.js            (from autoflow_blueprint, after a build)
'use strict';
const fs = require('fs');
const path = require('path');

const WF = path.join(__dirname, '..', 'workflows');
const find = (key) => { for (const d of fs.readdirSync(WF)) for (const sub of ['', 'main']) { const p = path.join(WF, d, sub, key + '.json'); if (fs.existsSync(p)) return JSON.parse(fs.readFileSync(p, 'utf8')); } throw new Error('no workflow ' + key); };
const node = (key, name) => { const n = find(key).nodes.find((x) => x.name === name); if (!n) throw new Error(key + ': no node ' + name); return n; };
const run = (key, name, items, refs) => {
  const wrap = (a) => a.map((j) => ({ json: j }));
  const $input = { all: () => wrap(items), first: () => wrap(items)[0] };
  const $ = (n) => { const r = (refs || {})[n]; if (!r) throw new Error('no ref ' + n); return { first: () => ({ json: r[0] }), all: () => wrap(r) }; };
  return new Function('$input', '$', node(key, name).parameters.jsCode)($input, $).map((x) => x.json);
};
let failed = 0; let total = 0;
const check = (name, ok, got) => { total++; if (!ok) { failed++; console.log('FAIL  ' + name + '  got: ' + JSON.stringify(got).slice(0, 300)); } };
const safe = (name, fn) => { try { fn(); } catch (e) { check(name, false, e.message); } };

const SVC = [{ name: 'Teeth cleaning', required_fields: ['preferred_date', 'preferred_time'] },
  { name: 'Dental implant', required_fields: ['teeth_count', 'preferred_date'] }];
const S = (decision) => ({ business: { name: 'BrightSmile Dental', industry: 'Dental clinic' }, services: SVC,
  field_labels: { preferred_date: 'Preferred date', preferred_time: 'Preferred time', teeth_count: 'Number of teeth' },
  classify: { intents: ['new_enquiry', 'pricing_question', 'advice_question', 'existing_customer', 'spam', 'other'] },
  decision: Object.assign({ route: 'box', threshold: 0.5, timeout_ms: 8000,
    box: { base_url: 'http://127.0.0.1:11434', model: 'turintech/kev-0.8b-artemis:q6_k', copies_words: false },
    api: { base_url: 'https://openrouter.ai/api/v1', model: 'perplexity/pplx-decider-flash-v1.2', copies_words: false } }, decision || {}) });
const MSG = { text: 'Hi, I want a teeth cleaning next Tuesday at 6 pm', subject: '', channel: 'form', service_selected: '' };

// ---- CORE SUB 71 Decision Call
safe('CORE SUB 71 exists', () => {
  const q = { intent: { type: 'choice', instructions: 'x', criteria: { a: 'A', b: 'B' } }, d_date: { type: 'extract_text', instructions: 'copy' } };
  let r = run('CORE_SUB_71', 'Write the questions', [{ settings: S(), decision_request: { state: 'hello', questions: q } }])[0];
  check('box route calls Ollama /v1/systemone on the box', r.route === 'main_box' && r.url === 'http://127.0.0.1:11434/v1/systemone', r);
  check('a model that cannot copy words gets no copy-words question', !r.body.questions.d_date && !!r.body.questions.intent, r.body.questions);
  r = run('CORE_SUB_71', 'Write the questions', [{ settings: S({ route: 'api' }), decision_request: { state: 'hello', questions: q } }])[0];
  check('api route calls OpenRouter /decisions with no logging', r.route === 'alt_api' && /\/decisions$/.test(r.url) && r.body.provider.data_collection === 'deny', r);
  r = run('CORE_SUB_71', 'Write the questions', [{ settings: S({ route: 'api', api: { model: 'perplexity/pplx-decider-flash-v1.3:free', copies_words: true, data_collection: 'allow' } }),
    decision_request: { state: 'hello', questions: { d: { type: 'extract_date', instructions: 'x' } } } }])[0];
  check('Perplexity gets copy-words as extract_text, and data_collection from the setting', r.body.questions.d.type === 'extract_text' && r.body.provider.data_collection === 'allow', r.body);
  const start = { settings: S(), message: MSG };
  let d = run('CORE_SUB_71', 'Read the answers', [{ answers: { intent: { type: 'choice', choice: 'a', confidence: 0.9 } }, model: 'kev' }],
    { 'Write the questions': [{ model: 'kev', copies_words: false, started: Date.now() }], Start: [start] })[0];
  check('an answer is read: ok, answers kept, the context kept', d.decision.ok && d.decision.answers.intent.choice === 'a' && d.message.text === MSG.text, d.decision);
  d = run('CORE_SUB_71', 'Read the answers', [{ error: { message: 'connect ECONNREFUSED' } }],
    { 'Write the questions': [{ model: 'kev', started: Date.now() }], Start: [start] })[0];
  check('a failed call is ok false (the step then asks the text model)', d.decision.ok === false && /ECONNREFUSED/.test(d.decision.error), d.decision);
});

// ---- CORE SUB 53: questions and the mix
safe('CORE SUB 53 decision nodes exist', () => {
  const q = run('CORE_SUB_53', 'Build decision questions', [{ settings: S(), message: MSG }])[0].decision_request;
  check('questions: intent (6 labels), urgent, language, service (2 + none), one copy-words per detail',
    Object.keys(q.questions.intent.criteria).length === 6 && q.questions.urgent.type === 'noul' && q.questions.service.criteria.s1 === 'Dental implant' &&
    !!q.questions.service.criteria.none && q.questions.d_teeth_count.type === 'extract_text' && /BrightSmile Dental/.test(q.state) && q.state.includes(MSG.text), q);
  check('the label words are the same as the text prompt (tie-breaks kept)', /even if it is urgent/.test(q.questions.intent.criteria.new_enquiry) && /price list/.test(q.questions.intent.criteria.pricing_question), q.questions.intent.criteria);
  const dec = (answers, ok, copies, extra) => run('CORE_SUB_53', 'Read its answer', [Object.assign({ settings: S(extra), message: MSG,
    decision: { ok: ok !== false, answers, model_used: 'kev', copies_words: !!copies, ms: 900 } })])[0];
  const A = (intent, conf, svc, more) => Object.assign({ intent: { type: 'choice', choice: intent, confidence: conf }, urgent: { type: 'noul', noul: 0.1 },
    language: { type: 'choice', choice: 'en' }, service: { type: 'choice', choice: svc || 'none' } }, more || {});
  let r = dec(A('spam', 0.95));
  check('sure spam: the decision model answers, in the text model\'s JSON', r.decision_sure === true && r.llm.ok && r.llm.data.intent === 'spam' && /kev/.test(r.llm.model_used), r);
  r = dec(A('spam', 0.4));
  check('confidence below the threshold: the text model is asked', r.decision_sure === false && !r.llm, r);
  r = dec(A('new_enquiry', 0.9, 's1'));
  check('a model that cannot copy words leaves a needed detail (teeth count) to the text model', r.decision_sure === false, r);
  r = dec(A('new_enquiry', 0.9, 's0'));
  check('Teeth cleaning needs only a date and a time, which fixed detectors decide: the decision model answers', r.decision_sure === true && r.llm.data.service === 'Teeth cleaning', r.decision_note);
  r = dec(A('new_enquiry', 0.9, 's1', { d_teeth_count: { type: 'extract_text', value: 'two teeth' } }), true, true);
  check('a model that copies words answers the details too', r.decision_sure === true && r.llm.data.details.teeth_count === 'two teeth', r.llm);
  r = dec(A('new_enquiry', 0.9, 's0'), false);
  check('a failed decision call: the text model is asked', r.decision_sure === false, r);
  r = dec(A('made_up_label', 0.99));
  check('a label that is not allowed: the text model is asked', r.decision_sure === false, r);
  r = dec(A('advice_question', 0.8, 'none', { urgent: { type: 'noul', noul: 0.9 } }));
  check('urgent yes/no becomes urgency high (Check answer still needs a cue word)', r.llm && r.llm.data.urgency === 'high', r.llm);
  // The answer goes through the unchanged Check answer.
  const c = run('CORE_SUB_53', 'Check answer', [dec(A('new_enquiry', 0.9, 's0'))])[0].classification;
  check('Check answer takes the decision answer like a model answer', c.intent === 'new_enquiry' && c.service === 'Teeth cleaning' && c.missing_fields.length === 0 && c.model_used === 'kev', c);
});

// ---- SUP2 SUB 10
safe('SUP2 SUB 10 decision nodes exist', () => {
  const T = { topics: ['status', 'complaint', 'refund_or_return', 'booking_change', 'how_to', 'billing', 'other'] };
  const ctx = (hits) => ({ settings: Object.assign(S(), { triage: T }), message: { subject: '', text: 'Where is my order 4411?' },
    triage: { topic: '', rule_hits: hits || [], urgency: 'normal' } });
  let q = run('SUP2_SUB_10', 'Write the questions', [ctx()])[0].decision_request;
  check('SUP-2 questions: every topic, other first, urgent yes/no', Object.keys(q.questions.topic.criteria)[0] === 'other' && Object.keys(q.questions.topic.criteria).length === 7 && q.questions.urgent.type === 'noul', q.questions);
  q = run('SUP2_SUB_10', 'Write the questions', [ctx(['status', 'billing'])])[0].decision_request;
  check('two rule hits: only those two topics are asked', JSON.stringify(Object.keys(q.questions.topic.criteria)) === '["status","billing"]', q.questions.topic.criteria);
  const dec = (topic, conf, ok) => run('SUP2_SUB_10', 'Read its answer', [Object.assign(ctx(), { decision: { ok: ok !== false, model_used: 'kev', ms: 500,
    answers: { topic: { type: 'choice', choice: topic, confidence: conf }, urgent: { type: 'noul', noul: 0.2 } } } })])[0];
  let r = dec('status', 0.8);
  check('sure topic: answered in the text model\'s JSON', r.decision_sure === true && r.llm.data.topic === 'status', r);
  r = dec('status', 0.3);
  check('unsure topic: the text model is asked', r.decision_sure === false, r);
  r = dec('status', 0.9, false);
  check('failed call: the text model is asked', r.decision_sure === false, r);
});

console.log(`${total - failed} of ${total} decision checks passed` + (failed ? ' - FAILED' : ''));
process.exit(failed ? 1 : 0);
