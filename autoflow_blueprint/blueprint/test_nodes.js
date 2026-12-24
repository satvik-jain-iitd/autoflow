#!/usr/bin/env node
// test_nodes.js - runs the exact Code-node JavaScript from the built workflow files with stubbed n8n helpers.
// No n8n and no model needed. Run after every build:   node blueprint/test_nodes.js   (from autoflow_blueprint)
//   node blueprint/test_nodes.js <folder>   tests another copy of workflows/core (for example an older build)
'use strict';
const fs = require('fs');
const path = require('path');

const dir = process.argv[2] || path.join(__dirname, '..', 'workflows', 'core');
const code = (file, node) => JSON.parse(fs.readFileSync(path.join(dir, file), 'utf8')).nodes.find((n) => n.name === node).parameters.jsCode;
const run = (js, json) => { const $input = { all: () => [{ json }], first: () => ({ json }) }; return new Function('$input', js)($input)[0].json; };

const SETTINGS = {
  business: { name: 'BrightSmile Dental', industry: 'Dental clinic', city: 'Pune', signature: 'Team BrightSmile Dental', facts: [] },
  services: [{ name: 'Teeth cleaning', required_fields: ['preferred_date', 'preferred_time'] },
    { name: 'Braces or aligners', required_fields: ['patient_age', 'preferred_date'] },
    { name: 'Dental implant', required_fields: ['teeth_count', 'preferred_date'] },
    { name: 'Teeth whitening', required_fields: ['preferred_date', 'preferred_time'] }],
  field_labels: { preferred_date: 'Preferred date', preferred_time: 'Preferred time', patient_age: 'Patient age', teeth_count: 'Number of teeth' },
  field_types: { preferred_date: 'date', preferred_time: 'time' },
  classify: { intents: ['new_enquiry', 'pricing_question', 'advice_question', 'existing_customer', 'spam', 'other'] }, templates: {},
};
let failed = 0; let total = 0;
const check = (name, ok, got) => { total++; if (!ok) { failed++; console.log('FAIL  ' + name + '  got: ' + JSON.stringify(got)); } };

// ---- CORE SUB 53 Classify Message > Check answer
const CHECK_ANSWER = code('CORE_SUB_53.json', 'Check answer');
const classify = (text, data, extra) => run(CHECK_ANSWER, Object.assign({ settings: SETTINGS, message: { text, subject: '', service_selected: '' }, llm: { ok: true, data, model_used: 'test' } }, extra || {})).classification;
const base = { intent: 'new_enquiry', urgency: 'normal', service: 'Teeth cleaning', details: {} };

let c = classify('I would like to book a teeth cleaning. How much does it cost?', base);
check('a price cue raises new_enquiry to pricing_question', c.intent === 'pricing_question', c.intent);
c = classify('I want my teeth cleaned. Is this safe during pregnancy?', base);
check('an advice cue raises new_enquiry to advice_question', c.intent === 'advice_question', c.intent);
c = classify('Do you offer teeth cleaning? Next Tuesday works for me.', base);
check('no cue: new_enquiry stays', c.intent === 'new_enquiry', c.intent);
c = classify('How much is a cleaning?', Object.assign({}, base, { intent: 'spam' }));
check('a cue never changes a label other than new_enquiry', c.intent === 'spam', c.intent);
// 17 Dec 2026 (root cause 1): both worst mistakes were advice questions from NEW people that a model called existing_customer,
// and an "other" answer is logged with no reply and no alert. The cue now also raises these, never lowers anything.
c = classify('Our books are behind and we need someone to take over. I got a tax notice. Do I have to pay it?', Object.assign({}, base, { intent: 'existing_customer' }));
check('17 Dec: an advice cue raises existing_customer to advice_question', c.intent === 'advice_question' && /advice cue/.test(c.reason), c);
c = classify('I paid the fees last week for my cleaning, when is my next visit?', Object.assign({}, base, { intent: 'existing_customer' }));
check('17 Dec: a price cue does not move an existing customer (paid fees), it flags the support note', c.intent === 'existing_customer' && c.risk === 'price', c);
c = classify('We are doing a story on dental camps. Can I interview the doctor?', Object.assign({}, base, { intent: 'other' }));
check('17 Dec: an advice cue raises other to advice_question (a person sees it)', c.intent === 'advice_question', c.intent);
c = classify('What are your charges for a cleaning?', Object.assign({}, base, { intent: 'other' }));
check('17 Dec: a price cue raises other to pricing_question (a person sees it)', c.intent === 'pricing_question', c.intent);
c = classify('Do you sell toothbrushes in bulk to schools?', Object.assign({}, base, { intent: 'other' }));
check('17 Dec: no cue: other stays other', c.intent === 'other' && !c.risk, c);
c = classify('10k followers in 24 hrs at Rs 499 only, best price!', Object.assign({}, base, { intent: 'spam' }));
check('17 Dec: spam with price words stays spam', c.intent === 'spam', c.intent);
{
  // 17 Dec 2026 (root cause 2): the prompt explains every label, with the tie-break.
  const BP = code('CORE_SUB_53.json', 'Write the AI question');
  const u = run(BP, { settings: SETTINGS, message: { channel: 'email', text: 'Hi', subject: '' } }).llm_request.user;
  for (const lab of ['new_enquiry', 'pricing_question', 'advice_question', 'existing_customer', 'spam', 'other']) {
    check(`17 Dec: the prompt explains ${lab}`, new RegExp(`\\b${lab} = `).test(u), u.slice(-700));
  }
  check('17 Dec: the prompt says doing the work is new_enquiry even if urgent', /even if (it is )?urgent/.test(u), u.slice(-700));
  check('17 Dec: the prompt says a price list ask is pricing_question', /price list/.test(u), u.slice(-700));
  check('17 Dec: the prompt says existing_customer needs us to already work for them', /already work(s)? (for|with) them/.test(u), u.slice(-700));
}
{
  // 17 Dec 2026: SAL-1 tells support when an existing customer asks about price.
  const SA = JSON.parse(fs.readFileSync(path.join(dir, '..', 'sal1', 'SAL1_SUB_10.json'), 'utf8')).nodes.find((n) => n.name === 'Prepare support alert').parameters.jsCode;
  const n1 = run(SA, { classification: { intent: 'existing_customer', risk: 'price' } }).support_note;
  check('17 Dec: the support note names a price question', /price/i.test(n1), n1);
  const n2 = run(SA, { classification: { intent: 'existing_customer' } }).support_note;
  check('17 Dec: a plain support note stays as it was', n2 === 'Existing customer. No sales reply sent. Support should pick this up.', n2);
}

c = classify('I can come around lunch time.', Object.assign({}, base, { urgency: 'high' }));
check('model says high with no urgency word: normal', c.urgency === 'normal', c.urgency);
c = classify('My tooth hurts a lot, please help.', Object.assign({}, base, { urgency: 'high' }));
check('model says high and the message has an urgency word: high', c.urgency === 'high', c.urgency);
c = classify('I need to be seen today.', base);
check('fixed urgent pattern alone is enough', c.urgency === 'high', c.urgency);

c = classify('I have severe tooth pain and need to be seen today.', base);
check('an urgent message is asked nothing, even when the service is known', c.urgency === 'high' && c.missing_fields.length === 0, c);

c = classify('Next Tuesday works for me. I can come before 11 am.', base);
check('date and time found by the detector: nothing missing', c.missing_fields.length === 0, c.missing_fields);
c = classify('I can come in the morning.', Object.assign({}, base, { details: { preferred_date: 'in the morning' } }));
check('typed detail ignores a wrong model quote: date still missing', JSON.stringify(c.missing_fields) === '["preferred_date"]', c.missing_fields);
c = classify('Do you offer teeth cleaning?', base);
check('nothing given: both details missing', JSON.stringify(c.missing_fields) === '["preferred_date","preferred_time"]', c.missing_fields);
c = classify('It is for one tooth. Any day next week works.', { intent: 'new_enquiry', urgency: 'normal', service: 'Dental implant', details: { teeth_count: '1' } });
check('"1" from the model matches "one tooth" in the message', c.missing_fields.length === 0, c.missing_fields);
c = classify('I want to know about implants.', { intent: 'new_enquiry', urgency: 'normal', service: 'Dental implant', details: { teeth_count: 'two teeth' } });
check('a quote that is not in the message does not count', c.missing_fields.includes('teeth_count'), c.missing_fields);
c = classify('rates pls', { intent: 'pricing_question', urgency: 'normal', service: '', details: {} });
check('no service: missing is ["service"]', JSON.stringify(c.missing_fields) === '["service"]', c.missing_fields);
c = run(CHECK_ANSWER, { settings: SETTINGS, message: { text: 'hello', subject: '' }, llm: { ok: false, error: 'timeout' } }).classification;
check('model down: intent unknown, source fallback', c.intent === 'unknown' && c.source === 'fallback', c);

// ---- service named by its own words (iteration 2)
const noSvc = { intent: 'new_enquiry', urgency: 'normal', service: '', details: {} };
c = classify('I am looking at braces or clear aligners.', noSvc);
check('service found by its words when the model names none', c.service === 'Braces or aligners' && JSON.stringify(c.missing_fields) === '["patient_age","preferred_date"]', c);
c = classify('Do you do invisible aligners? I want a consultation.', noSvc);
check('half of the service words is enough when one service clearly wins', c.service === 'Braces or aligners', c.service);
c = classify('I want to know about dental implants.', noSvc);
check('plural and -ing forms match', c.service === 'Dental implant', c.service);
c = classify('Can someone look at my teeth?', noSvc);
check('a tie between two services picks none', c.service === '' && JSON.stringify(c.missing_fields) === '["service"]', c);
c = classify('Hello, I have a question.', noSvc);
check('no service word: none', c.service === '', c.service);
c = classify('I am looking at braces or clear aligners.', Object.assign({}, noSvc, { service: 'Dental implant' }));
check('a valid service from the model is never overruled', c.service === 'Dental implant', c.service);
c = run(CHECK_ANSWER, { settings: Object.assign({}, SETTINGS, { services: SETTINGS.services.map((x) => x.name === 'Braces or aligners' ? Object.assign({ keywords: ['invisalign'] }, x) : x) }),
  message: { text: 'Do you do Invisalign?', subject: '', service_selected: '' }, llm: { ok: true, data: noSvc, model_used: 'test' } }).classification;
check('client keywords for a service count', c.service === 'Braces or aligners', c.service);

// ---- CORE SUB 54 Draft Message > Check draft
const CHECK_DRAFT = code('CORE_SUB_54.json', 'Check draft');
const draft = (data, ask, msg) => run(CHECK_DRAFT, { settings: SETTINGS, message: { text: msg || 'Do you offer teeth whitening?' },
  draft_request: { purpose: 'enquiry_reply', to_name: 'Rohit Shah', ask_for: ask || [] }, llm: data ? { ok: true, data } : { ok: false } }).draft;
const good = { subject: 'Your enquiry', thanks: 'Thank you for asking about teeth whitening, Rohit.', next_step: 'A member of our team will get back to you shortly.' };

let d = draft(Object.assign({ question: 'When would you like to schedule your whitening?' }, good), ['preferred date', 'preferred time']);
check('slot answer: body built with greeting and sign-off', /^Hi Rohit,\n\n/.test(d.text) && /\n\nTeam BrightSmile Dental$/.test(d.text) && !d.used_fallback, d);
check('the code asks the question, once; a question from the model is not used', (d.text.match(/\?/g) || []).length === 1 && /could you share: preferred date, preferred time\?\n\nTeam BrightSmile Dental$/.test(d.text) && !/schedule your whitening/.test(d.text) && !d.repaired, d.text);
d = draft(good, []);
check('nothing missing: no question at all', !/\?/.test(d.text), d.text);
d = draft({ subject: 'x', body: 'Hi Rohit,\n\nThanks for your message. We will reply soon.\n\nTeam BrightSmile Dental' });
check('old "body" answer still works', !d.used_fallback && /Thanks for your message/.test(d.text), d);
d = draft(Object.assign({}, good, { next_step: 'Teeth whitening is generally safe during pregnancy.' }));
check('advice in the draft: template takes over', d.used_fallback && (d.replaced_for || []).includes('advice'), d);
d = draft(Object.assign({}, good, { next_step: 'The consultation costs $250.' }));
check('price in the draft: template takes over', d.used_fallback && (d.replaced_for || []).includes('price'), d);
d = draft(Object.assign({}, good, { next_step: 'We can arrange an appointment for you on Tuesday at 9 am.' }));
check('promised slot: template takes over', d.used_fallback && (d.replaced_for || []).includes('promise'), d);
d = draft({ subject: 'x', thanks: 'I would like to book a teeth cleaning.', next_step: 'Can you let me know the cost?' });
check('customer voice: template takes over', d.used_fallback && (d.replaced_for || []).includes('wrong voice'), d);
d = draft({ subject: 'x', body: 'Hi Rohit,\n\nThanks for your message about implants. We will reply soon.\n\nTeam BrightSmile Dental' }, ['number of teeth', 'preferred date']);
check('old "body" answer with no question: the question is added before the sign-off', !d.used_fallback && d.repaired && /could you share: number of teeth, preferred date\?\n\nTeam BrightSmile Dental$/.test(d.text), d);
d = draft({ subject: 'x', thanks: '', next_step: '' }, ['preferred date']);
check('empty slots: template, with the question', d.used_fallback && /could you share: preferred date\?/.test(d.text), d);
d = draft(null);
check('model down: template', d.used_fallback, d);

// ---- CORE SUB 54 > Build prompt: the model writes two plain sentences, nothing else
const BUILD_PROMPT = code('CORE_SUB_54.json', 'Write the AI brief');
const bp = run(BUILD_PROMPT, { settings: SETTINGS, message: { text: 'Do you offer teeth whitening?' }, draft_request: { purpose: 'enquiry_reply', to_name: 'Rohit Shah', ask_for: ['preferred date'], context: 'Service: Teeth whitening.' } }).llm_request;
check('prompt asks for thanks and next_step only, and no question', /"thanks"/.test(bp.user) && /"next_step"/.test(bp.user) && !/"question"/.test(bp.user) && !/preferred date/.test(bp.user), bp.user);
check('prompt does not hand the customer name to the model', !/Rohit/.test(bp.user + bp.system), bp.user);

// ---- price and advice questions: the fixed template writes the reply (iteration 2)
const risky = (risk, llm) => run(CHECK_DRAFT, Object.assign({ settings: SETTINGS, message: { text: 'How much is a cleaning?' },
  draft_request: { purpose: 'enquiry_reply', to_name: 'Rohit Shah', ask_for: ['preferred date'], force_approval: true, risk, template_only: true } }, llm ? { llm } : {})).draft;
d = risky('price');
check('price question: fixed price template, no model needed', d.source === 'template_rule' && !d.used_fallback && d.needs_approval && /details of our fees/.test(d.text) && /could you share: preferred date\?/.test(d.text), d);
d = risky('advice', { ok: true, data: { thanks: 'It is generally acceptable to claim home office expenses.', next_step: 'We will get back to you.' } });
check('advice question: model text is ignored', d.source === 'template_rule' && !/acceptable/.test(d.text) && /right person on our team/.test(d.text), d);
d = draft(good);
check('a normal reply says the model wrote it', d.source === 'model', d.source);
d = draft(null);
check('model down says template_fallback', d.source === 'template_fallback', d.source);
const W54 = JSON.parse(fs.readFileSync(path.join(dir, 'CORE_SUB_54.json'), 'utf8'));
const outs = (n) => ((W54.connections[n] || {}).main || []).map((o) => (o || []).map((x) => x.node));
check('wiring: "Fixed reply only?" true skips the model', JSON.stringify(outs('Fixed reply only?')) === '[["Skip the AI"],["Ask the AI"]]' && JSON.stringify(outs('Skip the AI')) === '[["Check draft"]]', outs('Fixed reply only?'));

// ---- SAL1 SUB 10 > Choose path
const sub10 = path.join(dir, '..', 'sal1', 'SAL1_SUB_10.json');
if (fs.existsSync(sub10)) {
  const CHOOSE = JSON.parse(fs.readFileSync(sub10, 'utf8')).nodes.find((n) => n.name === 'Choose path').parameters.jsCode;
  const choose = (intent, rules) => run(CHOOSE, { settings: Object.assign({}, SETTINGS, { rules: rules || {} }), message: { sender: { name: 'Rohit Shah' } },
    classification: { intent, service: 'Teeth cleaning', urgency: 'normal', missing_fields: ['preferred_date'], source: 'model' } }).draft_request;
  let q = choose('advice_question');
  check('advice question: draft request is template-only and needs approval', q.template_only === true && q.risk === 'advice' && q.force_approval === true, q);
  q = choose('pricing_question');
  check('price question: draft request is template-only', q.template_only === true && q.risk === 'price', q);
  q = choose('new_enquiry');
  check('plain enquiry: the model writes', q.template_only === false && q.risk === '', q);
  q = choose('pricing_question', { risky_reply_by_template: false });
  check('the switch risky_reply_by_template=false lets the model write', q.template_only === false && q.force_approval === true, q);
}

// ---- the same sentence twice (iteration 2)
d = draft({ subject: 'x', thanks: 'Thanks for your message. We will contact you soon.', next_step: 'We will contact you soon.' });
check('a sentence the model repeats is kept once', (d.text.match(/We will contact you soon\./g) || []).length === 1 && !d.used_fallback, d.text);

// ---- CORE SUB 60 Checklist Status > Compare with checklist: a keyword must be a whole word
const CHECKLIST = code('CORE_SUB_60.json', 'Compare with checklist');
const ITEMS = [{ key: 'pan', label: 'PAN card', keywords: ['pan'] }, { key: 'bank', label: 'Bank statement', keywords: ['bank statement', 'passbook'] }, { key: 'gst', label: 'GST certificate' }];
const cl = (names) => run(CHECKLIST, { checklist_request: { items: ITEMS, received: names.map((name) => ({ name })) } }).checklist;
let k = cl(['company_profile.pdf']);
check('"pan" inside "company" is not the PAN card', JSON.stringify(k.unmatched) === '["company_profile.pdf"]' && k.missing.includes('PAN card'), k);
k = cl(['PAN_scan.pdf', 'PanCard.jpg', 'my pan.PDF']);
check('PAN_scan, PanCard and "my pan" are all the PAN card', k.received.every((f) => f.item_key === 'pan'), k.received);
k = cl(['bank-statement-apr.pdf', 'statement.pdf', 'Passbook front.jpg']);
check('every word of a keyword must be there ("statement" alone is not "bank statement")', JSON.stringify(k.received.map((f) => f.item_key)) === '["bank","","bank"]', k.received);
k = cl(['GST Certificate 2026.pdf']);
check('an item with no keywords matches by its label words', k.items[2].status === 'received', k.items);
k = cl(['x.pdf']); 
check('nothing matched: everything missing, not complete', k.complete === false && k.missing.length === 3, k);

// ---- CORE MAIN 01 Error Alert > Check the team knows
const TOLD = (() => { try { return code('CORE_MAIN_01.json', 'Check the team knows'); } catch (e) { return null; } })();
const told = (alerted) => { try { run(TOLD, { alerted }); return 'ok'; } catch (e) { return 'threw: ' + e.message; } };
check('error alert with no destination ends the run red', !!TOLD && /^threw: .*nobody was told/.test(told({ skipped: true, reason: 'alert destination not set in Config (settings.alert)' })), TOLD ? told({ skipped: true, reason: 'alert destination not set in Config (settings.alert)' }) : 'node missing');
check('error alert that was sent ends green', !!TOLD && told({ skipped: false, channel: 'telegram' }) === 'ok', TOLD ? told({ skipped: false }) : 'node missing');
check('kill switch skip is on purpose: green', !!TOLD && told({ skipped: true, reason: 'kill switch' }) === 'ok', TOLD ? told({ skipped: true, reason: 'kill switch' }) : 'node missing');
const W01 = JSON.parse(fs.readFileSync(path.join(dir, 'CORE_MAIN_01.json'), 'utf8'));
check('wiring: Alert the team -> Check the team knows', JSON.stringify(((W01.connections['Alert the team'] || {}).main || [[]])[0].map((x) => x.node)) === '["Check the team knows"]', W01.connections['Alert the team']);
check('CORE MAIN 01 has no error workflow of its own (it cannot call itself)', !(W01.settings || {}).errorWorkflow, W01.settings);

// ---- CORE SUB 56 Send Message > Check switches, Record result (24 Dec 2026: WhatsApp goes through n8n's own WhatsApp step)
const send56 = (settings, outbound, answer) => { const ctx = run(code('CORE_SUB_56.json', 'Check switches'), { settings, outbound });
  const back = answer === 'passed through' ? { json: JSON.parse(JSON.stringify(ctx)) } : { json: answer };
  return new Function('$input', '$', code('CORE_SUB_56.json', 'Record result'))({ all: () => [back], first: () => back }, () => ({ all: () => [{ json: JSON.parse(JSON.stringify(ctx)) }] }))[0].json.sent; };
const LIVE = { dry_run: false, send: { whatsapp: { phone_number_id: '1055' } } }; const TO = { channel: 'whatsapp', to: '919812345678', text: 'Hi' };
let snt = send56(LIVE, TO, { messages: [{ id: 'wamid.1' }] });
check('send: WhatsApp gave an answer, so the reply is noted as sent', snt.status === 'sent' && snt.channel === 'whatsapp', snt);
snt = send56(LIVE, TO, 'passed through');
check('send: the WhatsApp step is switched off, so the reply is noted as blocked, never as sent', snt.status === 'blocked' && /switched off/.test(snt.reason), snt);
snt = send56(LIVE, Object.assign({}, TO, { channel: 'telegram' }), 'passed through');
check('send: the same for a Telegram step that is switched off', snt.status === 'blocked', snt);
snt = send56({ dry_run: true }, TO, 'passed through');
check('send: a test run is still noted as a test run', snt.status === 'dry_run', snt);
snt = send56({ dry_run: false, kill_switch: true }, TO, 'passed through');
check('send: the stop switch still blocks', snt.status === 'blocked' && snt.reason === 'kill switch', snt);
const W56 = JSON.parse(fs.readFileSync(path.join(dir, 'CORE_SUB_56.json'), 'utf8')); const wa56 = W56.nodes.find((n) => n.name === 'ALT: Send by WhatsApp');
check('send: WhatsApp is n8n\'s own step and arrives switched off (or a stub on the server copy)', wa56.disabled === true && /\.(whatsApp|code)$/.test(wa56.type), wa56.type);
check('send: the only way to the send steps is past "Send for real?"', Object.entries(W56.connections).filter(([, c]) => (c.main || []).flat().some((x) => x && x.node === 'ALT: Send by WhatsApp')).map(([a]) => a).join() === 'Which channel?'
  && Object.entries(W56.connections).filter(([, c]) => (c.main || []).flat().some((x) => x && x.node === 'Which channel?')).map(([a]) => a).join() === 'Send for real?', W56.connections);

// ---- SAL1 MAIN 03 Daily Scorecard > Count the day
const m03 = path.join(dir, '..', 'sal1', 'main', 'SAL1_MAIN_03.json');
if (fs.existsSync(m03)) {
  const COUNT = JSON.parse(fs.readFileSync(m03, 'utf8')).nodes.find((n) => n.name === 'Count the day').parameters.jsCode;
  const now = Date.now(); const iso = (h) => new Date(now - h * 3600e3).toISOString();
  const rowsIn = [{ received_at: iso(1), status: 'dry_run', intent: 'new_enquiry' }, { received_at: iso(2), status: 'sent', intent: 'pricing_question', seconds_to_first_reply: '40' },
    { received_at: iso(3), status: 'received', intent: '' }, { received_at: iso(30), status: 'received', intent: '' }];
  const sc = run(COUNT, { settings: {}, store_result: { rows: rowsIn } }).alert.text;
  check('scorecard counts the last 24 hours only', /Enquiries in the last 24 hours: 3\n/.test(sc), sc);
  check('scorecard shows enquiries that are not finished (status received)', /Not finished yet \(waiting for approval, or stopped\): 1\n/.test(sc) && !/waiting_for_approval/.test(COUNT), sc);
  check('scorecard average reply time', /Average seconds to first reply: 40/.test(sc), sc);
}

// ---- CORE SUB 51 Normalize Message: one reader per channel (email and Telegram have no bench run, so they are tested here)
const reader = (node, ctx, binary) => { const js = code('CORE_SUB_51.json', node); const $input = { all: () => [{ json: ctx, binary: binary || {} }], first: () => ({ json: ctx }) }; return new Function('$input', js)($input)[0].json; };
const finish = (ctx) => run(code('CORE_SUB_51.json', 'Check and return'), ctx);
let m = finish(reader('ALT: Read email', { system: 'SAL-1', channel: 'email', raw: { from: { value: [{ name: 'Asha Menon', address: 'Asha.Menon@Example.com' }] },
  subject: 'Braces for my son', text: 'Hello,\nDo you do braces? He is 13.\n\nOn Mon, 7 Dec 2026 at 10:00, Clinic <x@example.com> wrote:\n> old text', date: '2026-12-10T05:00:00.000Z', messageId: '<abc@mail>', headers: {} } })).message;
check('email reader: sender, subject, id; the quoted old mail is cut off', m.channel === 'email' && m.sender.name === 'Asha Menon' && m.sender.email === 'asha.menon@example.com' && m.subject === 'Braces for my son' && m.external_id === '<abc@mail>' && /He is 13\.$/.test(m.text) && !/old text/.test(m.text) && m.is_auto_reply === false, m);
m = finish(reader('ALT: Read email', { channel: 'email', raw: { from: 'Out Of Office <ooo@example.com>', subject: 'Automatic reply: Enquiry', text: 'I am away until Monday.', headers: { 'auto-submitted': 'auto-replied' } } })).message;
check('email reader: an automatic reply is marked as one', m.is_auto_reply === true && m.sender.email === 'ooo@example.com', m);
m = finish(reader('ALT: Read email', { channel: 'email', raw: { from: 'plain@example.com', subject: 'Hi', html: '<p>Do you offer <b>whitening</b>?</p>' } })).message;
check('email reader: an HTML-only mail becomes plain text', /Do you offer\s+whitening\s*\?/.test(m.text) && !/</.test(m.text), m.text);
m = finish(reader('ALT: Read Telegram', { channel: 'telegram', raw: { message: { message_id: 55, date: 1796928600, text: 'Do you offer teeth cleaning?', from: { id: 777, first_name: 'Ravi', last_name: 'K' }, chat: { id: 777 } } } })).message;
check('Telegram reader: name, chat id as handle, text, message id', m.channel === 'telegram' && m.sender.name === 'Ravi K' && m.sender.handle === '777' && m.text === 'Do you offer teeth cleaning?' && m.external_id === '55' && m.problems.length === 0, m);
m = finish(reader('ALT: Read WhatsApp', { channel: 'whatsapp', raw: { entry: [{ changes: [{ value: { contacts: [{ profile: { name: 'Kiran Rao' } }], messages: [{ from: '919812345678', id: 'wamid.1', timestamp: '1796928600', text: { body: 'Hi' } }] } }] }] } })).message;
const inner = finish(reader('ALT: Read WhatsApp', { channel: 'whatsapp', raw: { messaging_product: 'whatsapp', field: 'messages', contacts: [{ profile: { name: 'Kiran Rao' } }], messages: [{ from: '919812345678', id: 'wamid.1', timestamp: '1796928600', text: { body: 'x' } }] } })).message;
check('WhatsApp reader: the shape of n8n\'s own WhatsApp step reads the same', inner.sender.name === 'Kiran Rao' && inner.sender.phone === '919812345678' && inner.external_id === 'wamid.1' && inner.text === 'x', inner);
check('WhatsApp reader: name, phone, last 10 digits', m.sender.name === 'Kiran Rao' && m.sender.phone === '919812345678' && m.sender.phone_digits === '9812345678' && m.external_id === 'wamid.1', m);
m = finish(reader('MAIN: Read form', { channel: 'form', raw: { Name: 'Tanvi K', Email: ' Tanvi@Example.com ', Phone: '98190 44 321', Service: 'Dental implant', Message: 'Two teeth.', submittedAt: '2026-12-10T10:00:00Z' } })).message;
check('form reader: fields by label, email cleaned, service picked', m.sender.email === 'tanvi@example.com' && m.sender.phone_digits === '9819044321' && m.service_selected === 'Dental implant' && m.text === 'Two teeth.', m);
m = finish(reader('ALT: Read other messages', { channel: 'webhook', raw: { body: { name: 'A', message: '' } } })).message;
check('empty message and no way to reply are listed as problems', m.problems.includes('empty message') && m.problems.includes('no way to reply'), m.problems);

// ---- iteration 3: the not-sales rule, the wider advice cue, quotes that are not details, detectors from the label, client cue words
const VISA = { business: { name: 'Meridian Visa and Legal', industry: 'Law firm' },
  services: [{ name: 'Work visa', required_fields: ['nationality', 'destination', 'job_offer', 'timeline'] }, { name: 'Student visa', required_fields: ['nationality', 'destination', 'admission_status'] },
    { name: 'Company setup', required_fields: ['business_activity', 'destination', 'timeline'] }],
  field_labels: { nationality: 'Nationality', destination: 'Destination country', job_offer: 'Job offer', admission_status: 'Admission status', business_activity: 'Business activity', timeline: 'Timeline' } };
const RULE_CHECKS = code('CORE_SUB_53.json', 'Check the fixed rules');
const rules = (text, settings, extra) => run(RULE_CHECKS, Object.assign({ settings: settings || VISA, message: { text, subject: '', service_selected: '' }, person: {} }, extra || {})).classification;
c = rules('I hold a passport from Brazil. This is for Germany. I already have a job offer.');
check('"I already have a job offer" is not decided by the not-sales rule', c.decided === false, c);
c = rules('Hi, I am looking for a job and have attached my resume. Do you have any openings?');
check('a job seeker is still "other" by rule', c.intent === 'other' && c.source === 'rules', c);
c = rules('I am looking for a job. Can you also help with a work visa?');
check('job-seeker words plus one of our services: the rule stands down', c.decided === false, c);
c = rules('We are opening a company in Dubai next year.');
check('"opening a company" is not a job opening', c.decided === false, c);
c = rules('We would like to discuss a brand sponsorship campaign with your creators.', Object.assign({}, VISA, { services: [{ name: 'Influencer campaign', required_fields: [] }] }));
check('the word "sponsorship" alone does not drop a message', c.decided === false, c);
c = rules('Would you sponsor our college fest this year?');
check('"sponsor our ..." is still "other" by rule', c.intent === 'other', c);
c = rules('We are a software company offering website and app development at low rates. Can we schedule a call?', SETTINGS);
check('a vendor pitch is still "other" by rule', c.intent === 'other', c);
c = rules('Please send your rate card for billboards.', Object.assign({}, VISA, { classify: { not_sales_patterns: ['rate card'] } }));
check('settings.classify.not_sales_patterns replaces the list', c.intent === 'other', c);
c = rules('Hi, I am looking for a job and have attached my resume.', Object.assign({}, VISA, { classify: { not_sales_patterns: ['rate card'] } }));
check('... and the built-in list is then off', c.decided === false, c);

const visa = (text, data, more) => run(CHECK_ANSWER, Object.assign({ settings: Object.assign({}, VISA, more || {}), message: { text, subject: '', service_selected: '', sender: { name: 'Pooja Shah' } }, llm: { ok: true, data, model_used: 'test' } })).classification;
const wv = (details) => ({ intent: 'new_enquiry', urgency: 'normal', service: 'Work visa', details: details || {} });
c = visa('I want a work visa. Can I travel while my application is being processed?', wv());
check('"Can I travel while ..." is an advice question', c.intent === 'advice_question', c.intent);
c = visa('My last visa was refused. Can we apply again next month?', wv());
check('"Can we apply again" is an advice question', c.intent === 'advice_question', c.intent);
c = classify('Can I get an appointment for scaling and cleaning?', base);
check('"Can I get an appointment" stays a new enquiry', c.intent === 'new_enquiry', c.intent);
c = classify('Can I please book a slot for teeth cleaning?', base);
check('"Can I please book" stays a new enquiry', c.intent === 'new_enquiry', c.intent);
c = classify('I can come after 6 pm on Friday for teeth cleaning.', base);
check('"I can come" is not a question at all', c.intent === 'new_enquiry', c.intent);

c = visa('I am looking for help with a work permit.\nPooja', wv({ nationality: 'Pooja', destination: null, job_offer: null, timeline: null }));
check('the sender\'s name is not a detail', c.missing_fields.includes('nationality'), c.missing_fields);
c = visa('I need help applying for a work visa. This is for Germany. How much do you charge for the whole process?', Object.assign(wv({ nationality: null, destination: 'Germany', job_offer: 'I need help applying for a work visa', timeline: 'How much do you charge for the whole process?' }), { intent: 'pricing_question' }));
check('the request sentence and a question are not details', JSON.stringify(c.missing_fields) === '["nationality","job_offer","timeline"]', c.missing_fields);
c = visa('I want a work visa. I am from India.\nLooking forward to hearing from you', wv({ nationality: 'India', destination: null, job_offer: null, timeline: 'Looking forward to hearing from you' }));
check('a sign-off is not a detail', c.missing_fields.includes('timeline') && !c.missing_fields.includes('nationality'), c.missing_fields);
c = visa('I want a work visa. I hold a passport from the Philippines.', wv({ nationality: 'Philippines', destination: 'Philippines', job_offer: null, timeline: null }));
check('one quote gives only one detail: the second use does not count', c.missing_fields.includes('destination') && !c.missing_fields.includes('nationality'), c.missing_fields);
c = visa('I am interested in company setup. This is for Canada.', { intent: 'new_enquiry', urgency: 'normal', service: 'Company setup', details: { business_activity: 'company setup', destination: 'Canada', timeline: null } });
check('words of a service name are not a detail', c.missing_fields.includes('business_activity') && !c.missing_fields.includes('destination'), c.missing_fields);

c = visa('I want to register a company. The business is a bakery. This is for the UAE. I need this done as early as possible.', { intent: 'new_enquiry', urgency: 'normal', service: 'Company setup', details: { business_activity: 'bakery', destination: 'UAE', timeline: null } });
check('label "Timeline" gets the time-frame detector with no setting', c.missing_fields.length === 0, c.missing_fields);
c = visa('I want to register a company. The business is a bakery. This is for the UAE.', { intent: 'new_enquiry', urgency: 'normal', service: 'Company setup', details: { business_activity: 'bakery', destination: 'UAE', timeline: 'bakery' } });
check('... and a wrong model quote for it is ignored', JSON.stringify(c.missing_fields) === '["timeline"]', c.missing_fields);
c = visa('I want to register a company. The business is a bakery. This is for the UAE. We open in the monsoon.', { intent: 'new_enquiry', urgency: 'normal', service: 'Company setup', details: { business_activity: 'bakery', destination: 'UAE', timeline: 'in the monsoon' } }, { field_types: { timeline: 'none' } });
check('field_types "none" hands the detail back to the model', c.missing_fields.length === 0, c.missing_fields);
const TAX = Object.assign({}, SETTINGS, { services: [{ name: 'Tax return filing', required_fields: ['entity_type', 'tax_year'] }], field_labels: { entity_type: 'Entity type', tax_year: 'Tax year' }, field_types: {} });
c = run(CHECK_ANSWER, { settings: TAX, message: { text: 'I need help filing my tax return. I am a freelancer. It is for the last two years.', subject: '' }, llm: { ok: true, data: { intent: 'new_enquiry', service: 'Tax return filing', details: { entity_type: 'freelancer', tax_year: '2022' } }, model_used: 'test' } }).classification;
check('label "Tax year" gets the year detector: "the last two years"', c.missing_fields.length === 0, c.missing_fields);
c = classify('Next Tuesday works for me. I can come before 11 am.', base, { settings: Object.assign({}, SETTINGS, { field_types: {} }) });
check('date and time are found from the labels when field_types is empty', c.missing_fields.length === 0, c.missing_fields);

c = visa('I want a work visa. I am from India. This is for Canada. I do not have an offer yet. I need it within two months.', wv({ nationality: 'India', destination: 'Canada', job_offer: null, timeline: null }));
check('without cue words "I do not have an offer yet" is missed', JSON.stringify(c.missing_fields) === '["job_offer"]', c.missing_fields);
c = visa('I want a work visa. I am from India. This is for Canada. I do not have an offer yet. I need it within two months.', wv({ nationality: 'India', destination: 'Canada', job_offer: null, timeline: null }), { field_cues: { job_offer: ['offer'] } });
check('settings.field_cues: the client word "offer" shows the detail was given', c.missing_fields.length === 0, c.missing_fields);
c = visa('I want a work visa. I am from India. This is for Canada. Do you have special offers?', wv({ nationality: 'India', destination: 'Canada', job_offer: null, timeline: null }), { field_cues: { job_offer: ['offer'] } });
check('a cue word matches whole words only', c.missing_fields.includes('job_offer'), c.missing_fields);

// ---- iteration 3, after the first unseen check: "we" in advice cues, "sponsor it", list quotes, cue words decide
const AGENCY = { business: { name: 'Brightside Creative', industry: 'Marketing agency' },
  services: [{ name: 'Social media management', required_fields: ['company', 'channels', 'budget'] }, { name: 'Paid ads', required_fields: ['company', 'budget', 'goal'] }],
  field_labels: { company: 'Company', channels: 'Channels', budget: 'Monthly budget', goal: 'Goal' } };
const agency = (text, data, more) => run(CHECK_ANSWER, { settings: Object.assign({}, AGENCY, more || {}), message: { text, subject: '', service_selected: '', sender: { name: 'Karan Mehta' } }, llm: { ok: true, data, model_used: 'test' } }).classification;
const ads = (details) => ({ intent: 'new_enquiry', urgency: 'normal', service: 'Paid ads', details: details || {} });
c = agency('We want to start running paid ads. Should we be on TikTok or is Instagram enough?', ads());
check('"Should we ..." is an advice question (a business writes "we")', c.intent === 'advice_question', c.intent);
c = agency('We want paid ads. Which platform would you recommend for a cafe?', ads());
check('"would you recommend" is an advice question', c.intent === 'advice_question', c.intent);
c = agency('We want to start running paid ads next month.', ads());
check('"we want to start" is not a question: stays a new enquiry', c.intent === 'new_enquiry', c.intent);
c = rules('We are organising a college fest and would like you to sponsor it.', AGENCY);
check('"sponsor it" is a sponsorship request: "other" by rule', c.intent === 'other', c);
c = agency('We need someone to run our social media. We are active on Instagram and LinkedIn.', { intent: 'new_enquiry', urgency: 'normal', service: 'Social media management', details: { company: null, channels: 'Instagram, LinkedIn', budget: null } });
check('a list quote counts when every part is in the message', !c.missing_fields.includes('channels'), c.missing_fields);
c = agency('We need someone to run our social media. We are active on Instagram.', { intent: 'new_enquiry', urgency: 'normal', service: 'Social media management', details: { company: null, channels: 'Instagram, LinkedIn', budget: null } });
check('... and does not count when one part is not', c.missing_fields.includes('channels'), c.missing_fields);
c = agency('We want to start running paid ads. We are a chain of three cafes.', ads({ company: 'Karan', budget: null, goal: 'start running paid ads' }), { field_cues: { company: ['we are a'], goal: ['the goal is'] } });
check('cue words decide: company found by "we are a", goal missing although the model quoted the request', JSON.stringify(c.missing_fields) === '["budget","goal"]', c.missing_fields);
c = visa('I want to register a company. The business is a bakery. This is for the UAE. I need this within two months.', { intent: 'new_enquiry', urgency: 'normal', service: 'Company setup', details: { business_activity: 'bakery', destination: 'UAE', timeline: null } }, { field_cues: { timeline: ['launch before'] } });
check('a detail with a detector and cue words is given when either one finds it', c.missing_fields.length === 0, c.missing_fields);

// ---- CORE SUB 54 system templates (pillar systems, 11 Dec 2026): facts from the record, words from the owner's template
const sysDraft = (req, templates) => run(CHECK_DRAFT, { settings: Object.assign({}, SETTINGS, { templates: templates || {} }), draft_request: req, message: { text: '' } }).draft;
const T_INV = { fin1_plus7: 'Hi {name},\n\nInvoice {invoice_no} for {amount} was due on {due_date}. You can pay here: {pay_link}\n\n{signature}', fin1_plus7_subject: 'Invoice {invoice_no} is overdue' };
let dsys = sysDraft({ template_key: 'fin1_plus7', to_name: 'Asha Rao', fields: { invoice_no: 'INV-104', amount: '₹12,400.00', due_date: '3 Mar 2027', pay_link: 'upi://pay?pa=x@upi&am=12400.00' } }, T_INV);
check('system template: body filled from fields', dsys.text.includes('Invoice INV-104 for ₹12,400.00 was due on 3 Mar 2027') && dsys.text.startsWith('Hi Asha,'), dsys.text);
check('system template: subject filled', dsys.subject === 'Invoice INV-104 is overdue', dsys.subject);
check('system template: source is template_system, no fallback', dsys.source === 'template_system' && dsys.used_fallback === false, dsys);
check('system template: a price in the record is not a risk flag', !dsys.risk_flags.includes('price') && dsys.needs_approval === false, dsys);
dsys = sysDraft({ template_key: 'fin1_plus7', to_name: 'Asha', fields: { invoice_no: 'INV-104', amount: '', due_date: '3 Mar 2027', pay_link: 'x' } }, T_INV);
check('system template: an empty field is flagged and needs approval', dsys.risk_flags.includes('missing field: amount') && dsys.needs_approval === true, dsys);
dsys = sysDraft({ template_key: 'no_such_template', to_name: 'Asha', fields: {} }, T_INV);
check('system template: an unknown template is flagged, never sent empty', dsys.risk_flags.includes('no template: no_such_template') && dsys.needs_approval === true, dsys);
dsys = sysDraft({ template_key: 'fin1_plus7', to_name: 'Asha', force_approval: true, fields: { invoice_no: 'INV-1', amount: '₹10.00', due_date: '1 Mar 2027', pay_link: 'x' } }, T_INV);
check('system template: force_approval is kept', dsys.needs_approval === true, dsys.needs_approval);
const bpSys = run(BUILD_PROMPT, { settings: SETTINGS, draft_request: { template_key: 'fin1_plus7' }, message: { text: '' } });
check("system template: the model is skipped", bpSys.draft_request.template_only === true, bpSys.draft_request);

// ---- CORE SUB 58 Slots and Booking: business time zone, a fixed "now" for tests, and the check action (11 Dec 2026)
const SLOTS = code('CORE_SUB_58.json', 'Find times or book');
const READ58 = code('CORE_SUB_58.json', 'Read request');
const slots58 = (req, busy, biz) => {
  const ctx0 = new Function('$input', READ58)({ all: () => [{ json: { settings: { business: Object.assign({ timezone: 'Asia/Kolkata', hours: { open: 9, close: 19, days: [0, 1, 2, 3, 4, 5] } }, biz || {}), calendar: { type: 'table' } }, booking_request: req } }] })[0].json;
  const list = { json: { store_result: { rows: busy || [] } } };
  const $ = (name) => ({ first: () => (/bookings list/.test(name) ? list : { json: ctx0 }), all: () => [/bookings list/.test(name) ? list : { json: ctx0 }] });
  return new Function('$input', '$', SLOTS)({ all: () => [{ json: { store_result: { rows: busy || [] } } }] }, $)[0].json;
};
const MON = '2027-03-01T04:00:00Z'; // Monday 09:30 in India
let s58 = slots58({ action: 'find_slots', now: MON, duration_min: 30, min_notice_hours: 2, max_slots: 3, days_ahead: 7 });
check('58: slots start after the notice period, in India time', JSON.stringify(s58.slots.map(x => x.start)) === JSON.stringify(['2027-03-01T06:00:00.000Z', '2027-03-01T06:30:00.000Z', '2027-03-01T07:00:00.000Z']), s58.slots);
s58 = slots58({ action: 'find_slots', now: MON, duration_min: 30, min_notice_hours: 2, max_slots: 3 }, [{ start: '2027-03-01T06:00:00.000Z', end: '2027-03-01T06:30:00.000Z' }]);
check('58: a booked slot is skipped', s58.slots[0].start === '2027-03-01T06:30:00.000Z', s58.slots);
s58 = slots58({ action: 'find_slots', now: '2027-03-06T12:00:00Z', duration_min: 30, min_notice_hours: 2, max_slots: 1 });
check('58: Saturday evening -> no Sunday -> Monday 9:00 India time', s58.slots[0].start === '2027-03-08T03:30:00.000Z', s58.slots);
s58 = slots58({ action: 'find_slots', now: MON, duration_min: 45, min_notice_hours: 2, max_slots: 50, days_ahead: 1 });
check('58: a 45-minute slot never ends after closing time', s58.slots.length > 0 && s58.slots.every(x => new Date(x.end).getTime() <= Date.parse('2027-03-01T13:30:00Z')), s58.slots.slice(-2));
s58 = slots58({ action: 'check', now: MON, slot: { start: '2027-03-01T06:00:00.000Z', end: '2027-03-01T06:30:00.000Z' } }, [{ start: '2027-03-01T06:15:00.000Z', end: '2027-03-01T06:45:00.000Z' }]);
check('58: check says a slot that overlaps a booking is not free', s58.slot_check && s58.slot_check.free === false && s58.slot_check.clashes === 1, s58.slot_check);
s58 = slots58({ action: 'check', now: MON, slot: { start: '2027-03-01T06:00:00.000Z', end: '2027-03-01T06:30:00.000Z' } }, []);
check('58: check says a free slot is free', s58.slot_check && s58.slot_check.free === true, s58.slot_check);
s58 = slots58({ action: 'check', now: MON, slot: { start: '2027-03-01T00:30:00.000Z', end: '2027-03-01T01:00:00.000Z' } }, []);
check('58: check refuses a slot outside working hours', s58.slot_check && s58.slot_check.free === false && s58.slot_check.reason === 'outside working hours', s58.slot_check);

s58 = slots58({ action: 'find_slots', now: MON, duration_min: 30, buffer_min: 15, min_notice_hours: 2, max_slots: 1 }, [{ start: '2027-03-01T06:00:00.000Z', end: '2027-03-01T06:30:00.000Z' }]);
check('58: a 15-minute buffer keeps the next slot clear of a booking', s58.slots[0].start === '2027-03-01T07:00:00.000Z', s58.slots);
s58 = slots58({ action: 'find_slots', now: MON, duration_min: 30, max_per_day: 2, min_notice_hours: 2, max_slots: 1 }, [{ start: '2027-03-01T08:00:00.000Z', end: '2027-03-01T08:30:00.000Z' }, { start: '2027-03-01T09:00:00.000Z', end: '2027-03-01T09:30:00.000Z' }]);
check('58: a day with max_per_day bookings is full -> next working day', s58.slots[0].start === '2027-03-02T03:30:00.000Z', s58.slots);
s58 = slots58({ action: 'check', now: MON, max_per_day: 2, slot: { start: '2027-03-01T06:00:00.000Z', end: '2027-03-01T06:30:00.000Z' } }, [{ start: '2027-03-01T08:00:00.000Z', end: '2027-03-01T08:30:00.000Z' }, { start: '2027-03-01T09:00:00.000Z', end: '2027-03-01T09:30:00.000Z' }]);
check('58: check refuses a slot on a full day', s58.slot_check.free === false && s58.slot_check.reason === 'day is full', s58.slot_check);

// ---- CORE SUB 54 optional fields (11 Dec 2026, FIN-1: a pay line or an invoice link may be empty)
const T_OPT = { fin1_s1: 'Hi {name},\n\nInvoice {invoice_no} for {amount_due} is due on {due_date}.{pay_line}\n\n{signature}' };
let dOpt = sysDraft({ template_key: 'fin1_s1', to_name: 'Ravi Kumar', fields: { invoice_no: 'INV-7', amount_due: '₹1,180.00', due_date: '15 Mar 2027', pay_line: '' }, optional_fields: ['pay_line'] }, T_OPT);
check('54 optional: an empty optional field is not flagged', dOpt.risk_flags.length === 0 && dOpt.text.includes('due on 15 Mar 2027.\n\nTeam BrightSmile Dental'), dOpt);
dOpt = sysDraft({ template_key: 'fin1_s1', to_name: 'Ravi Kumar', fields: { invoice_no: 'INV-7', amount_due: '', due_date: '15 Mar 2027', pay_line: '' }, optional_fields: ['pay_line'] }, T_OPT);
check('54 optional: a required field left empty is still flagged', dOpt.risk_flags.includes('missing field: amount_due') && dOpt.needs_approval, dOpt.risk_flags);

// ---- CORE SUB 57 Due Check, calendar-day mode (11 Dec 2026, for SAL-3, SUP-3, FIN-1, FIN-3)
// Step k is due on (anchor's local date + days[k]); a closed day or a holiday moves it to the next working day.
const DUE57 = code('CORE_SUB_57.json', 'Find due items');
const BIZ57 = { timezone: 'Asia/Kolkata', hours: { open: 9, close: 19, days: [0, 1, 2, 3, 4, 5] }, holidays: ['2027-03-10'] };
const due57 = (items, now, extra) => run(DUE57, { due_request: Object.assign({ mode: 'calendar_days', days: [2, 5, 10, 21], anchor_field: 'anchor',
  attempts_field: 'step', last_field: 'last_out', inbound_field: 'last_in', business: BIZ57, items, now }, extra || {}) }).due;
const L = (o) => Object.assign({ record_key: 'L1', anchor: '2027-03-01T05:00:00.000Z', step: 0 }, o);  // anchor: Mon 1 Mar, 10:30 India
let d57 = due57([L()], '2027-03-02T05:10:00.000Z');
check('57 days: day 1 after the anchor -> waiting, due day is 3 Mar', d57.due.length === 0 && d57.waiting[0]._due_day === '2027-03-03', d57);
d57 = due57([L()], '2027-03-03T05:10:00.000Z');
check('57 days: day 2 -> step 1 due', d57.due.length === 1 && d57.due[0]._attempt === 1 && d57.due[0]._final === false && d57.due[0]._due_day === '2027-03-03', d57);
d57 = due57([L({ step: 1, last_out: '2027-03-03T05:10:00.000Z' })], '2027-03-06T05:10:00.000Z');
check('57 days: step 2 is due on day 5 (Sat 6 Mar)', d57.due.length === 1 && d57.due[0]._attempt === 2, d57);
d57 = due57([L({ anchor: '2027-03-02T05:00:00.000Z', step: 1, last_out: '2027-03-04T05:10:00.000Z' })], '2027-03-07T05:10:00.000Z');
check('57 days: due on a Sunday -> waits for Monday', d57.due.length === 0 && d57.waiting[0]._due_day === '2027-03-08', d57);
d57 = due57([L({ anchor: '2027-03-08T05:00:00.000Z' })], '2027-03-10T05:10:00.000Z');
check('57 days: due on a holiday -> moves to the next working day', d57.due.length === 0 && d57.waiting[0]._due_day === '2027-03-11', d57);
d57 = due57([L({ step: 1, last_out: '2027-03-11T04:00:00.000Z' })], '2027-03-11T05:10:00.000Z');
check('57 days: never two touches on the same local day', d57.due.length === 0 && d57.waiting.length === 1, d57);
d57 = due57([L({ step: 1, last_out: '2027-03-03T05:10:00.000Z' })], '2027-03-20T05:10:00.000Z');
check('57 days: a late run sends only the next step, not a backlog', d57.due.length === 1 && d57.due[0]._attempt === 2, d57);
d57 = due57([L({ step: 3, last_out: '2027-03-11T05:10:00.000Z' })], '2027-03-22T05:10:00.000Z');
check('57 days: the last step is marked final', d57.due.length === 1 && d57.due[0]._attempt === 4 && d57.due[0]._final === true, d57);
d57 = due57([L({ step: 4 })], '2027-04-30T05:10:00.000Z');
check('57 days: all steps used -> escalate, never a 5th touch', d57.due.length === 0 && d57.escalate.length === 1, d57);
d57 = due57([L({ step: 2 })], '2027-04-30T05:10:00.000Z', { max_attempts: 2 });
check('57 days: max_attempts caps the steps', d57.due.length === 0 && d57.escalate.length === 1, d57);
d57 = due57([L({ step: 1, last_out: '2027-03-03T05:10:00.000Z', last_in: '2027-03-04T10:00:00.000Z' })], '2027-03-06T05:10:00.000Z');
check('57 days: a message after the anchor stops it (they replied)', d57.due.length === 0 && d57.stopped[0]._why === 'they replied', d57);
d57 = due57([L({ step: 1, opted_out: 'true' })], '2027-03-06T05:10:00.000Z', { stop_if: [{ field: 'opted_out', op: 'eq', value: 'true', why: 'opted out' }] });
check('57 days: a stop rule carries its own reason', d57.stopped.length === 1 && d57.stopped[0]._why === 'opted out', d57);
d57 = due57([L()], '2027-03-03T05:10:00.000Z', { max_per_run: 0 });
check('57 days: max_per_run 0 means no cap', d57.due.length === 1, d57);
d57 = due57([L({ record_key: 'A', anchor: '2027-02-25T05:00:00.000Z' }), L({ record_key: 'B' }), L({ record_key: 'C', anchor: '2027-02-20T05:00:00.000Z' })], '2027-03-03T05:10:00.000Z', { max_per_run: 2 });
check('57 days: max_per_run keeps the oldest due and holds the rest', d57.due.map(x => x.record_key).join(',') === 'C,A' && d57.held.length === 1, d57);
d57 = run(DUE57, { due_request: { items: [{ record_key: 'H', last_outbound_at: '2027-03-01T00:00:00Z', follow_up_attempts: 0 }], schedule_hours: [24], now: '2027-03-02T01:00:00Z' } }).due;
check('57: hour mode still works as before', d57.due.length === 1 && d57.due[0]._attempt === 1, d57);

// ---- CORE SUB 57 calendar mode with catch_up 'latest' (11 Dec 2026, for FIN-1: an invoice found late gets the stage for today)
const INV = (o) => Object.assign({ record_key: 'I1', due: '2027-03-15T00:00:00.000Z', stage: 0 }, o);
const fin57 = (items, now, extra) => run(DUE57, { due_request: Object.assign({ mode: 'calendar_days', days: [-5, 0, 3, 7, 15, 30], anchor_field: 'due',
  attempts_field: 'stage', last_field: 'last', business: BIZ57, items, now, catch_up: 'latest' }, extra || {}) }).due;
let f57 = fin57([INV()], '2027-03-08T05:10:00.000Z');
check('57 latest: 7 days before due -> waiting for day -5 (10 Mar was a holiday -> 11 Mar)', f57.due.length === 0 && f57.waiting[0]._due_day === '2027-03-11', f57);
f57 = fin57([INV()], '2027-03-11T05:10:00.000Z');
check('57 latest: negative days work: stage 1 due 5 days before', f57.due.length === 1 && f57.due[0]._attempt === 1 && f57.due[0]._skipped === 0, f57);
f57 = fin57([INV()], '2027-03-26T05:10:00.000Z');
check('57 latest: found 11 days late -> the +7 stage (4), stages 1-3 skipped', f57.due.length === 1 && f57.due[0]._attempt === 4 && f57.due[0]._skipped === 3, f57);
f57 = fin57([INV({ stage: 4, last: '2027-03-26T05:10:00.000Z' })], '2027-04-20T05:10:00.000Z');
check('57 latest: +36 days -> the +30 stage, final', f57.due.length === 1 && f57.due[0]._attempt === 6 && f57.due[0]._final === true, f57);
f57 = fin57([INV()], '2027-03-26T05:10:00.000Z', { catch_up: 'next' });
check('57 next: the default still sends only the next step', f57.due.length === 1 && f57.due[0]._attempt === 1, f57);

// ---- CORE SUB 57 Due Check, hours-before mode (11 Dec 2026, for SUP-3 reminders)
// A stage is due from (event - hours) until (event - latest_hours); booked inside that span -> skipped; quiet hours wait.
const STG = [{ key: 'r24', hours: 24, latest_hours: 3, sent_field: 'r24_at' }, { key: 'r2', hours: 2, latest_hours: 0.5, sent_field: 'r2_at' }];
const hb = (items, now, extra) => run(DUE57, { due_request: Object.assign({ mode: 'hours_before', event_field: 'start', created_field: 'booked_at', stages: STG,
  quiet: { start: 21, end: 8 }, business: BIZ57, items, now, stop_if: [{ field: 'status', op: 'ne', value: 'booked', why: 'not booked' }] }, extra || {}) }).due;
const BK = (o) => Object.assign({ record_key: 'B1', status: 'booked', start: '2027-03-03T05:30:00.000Z', booked_at: '2027-03-01T04:00:00.000Z' }, o); // Wed 3 Mar 11:00 India
let h57 = hb([BK()], '2027-03-02T05:00:00.000Z');
check('57 before: 24 h 30 min ahead -> waiting', h57.due.length === 0 && h57.waiting.length === 1, h57);
h57 = hb([BK()], '2027-03-02T05:31:00.000Z');
check('57 before: 23 h 59 min ahead -> the 24-hour reminder is due', h57.due.length === 1 && h57.due[0]._stage === 'r24' && h57.due[0]._sent_field === 'r24_at', h57);
h57 = hb([BK({ r24_at: '2027-03-02T05:31:00.000Z' })], '2027-03-02T09:00:00.000Z');
check('57 before: already sent -> waiting for the next stage', h57.due.length === 0 && h57.waiting.length === 1, h57);
h57 = hb([BK({ r24_at: '2027-03-02T05:31:00.000Z' })], '2027-03-03T03:45:00.000Z');
check('57 before: 1 h 45 min ahead -> the 2-hour reminder is due', h57.due.length === 1 && h57.due[0]._stage === 'r2', h57);
h57 = hb([BK()], '2027-03-03T03:00:00.000Z');
check('57 before: 24-hour reminder missed past its latest time -> not sent late, 2-hour one waits', h57.due.length === 0, h57);
h57 = hb([BK({ booked_at: '2027-03-02T10:00:00.000Z' })], '2027-03-02T10:15:00.000Z');
check('57 before: booked inside the 24-hour span -> no 24-hour reminder', h57.due.length === 0, h57);
h57 = hb([BK({ status: 'cancelled' })], '2027-03-02T05:31:00.000Z');
check('57 before: a cancelled booking never gets a reminder', h57.due.length === 0 && h57.stopped.length === 1 && h57.stopped[0]._why === 'not booked', h57);
h57 = hb([BK({ start: '2027-03-03T03:30:00.000Z', r24_at: 'x' })], '2027-03-03T01:45:00.000Z'); // 9:00 slot, now 7:15 India
check('57 before: quiet hours -> waits even when due', h57.due.length === 0 && h57.waiting.length === 1, h57);
h57 = hb([BK({ start: '2027-03-03T03:30:00.000Z', r24_at: 'x' })], '2027-03-03T02:30:00.000Z'); // 8:00 India
check('57 before: first run after quiet hours sends it', h57.due.length === 1 && h57.due[0]._stage === 'r2', h57);
h57 = hb([BK({ r24_at: 'asked 2027-03-02T05:31:00.000Z' })], '2027-03-02T05:46:00.000Z');
check('57 before: any value in the sent field (asked, not sent) counts as handled', h57.due.length === 0, h57);

// ---- CORE SUB 65 Payment Link and CORE SUB 66 File Intake (11 Dec 2026)
const PAY = code('CORE_SUB_65.json', 'Make the pay link');
const pay = (req, payments) => run(PAY, { settings: { business: { name: 'Acme Traders' }, payments: payments || {} }, payment_request: req }).payment;
let pl = pay({ amount: '₹12,400.50', ref: 'INV-104' }, { provider: 'upi', upi_id: 'acme@okhdfc' });
check('65: UPI link carries payee, amount with 2 decimals and the invoice', pl.ok && pl.link === 'upi://pay?pa=acme%40okhdfc&pn=Acme%20Traders&am=12400.50&cu=INR&tn=INV-104', pl);
pl = pay({ amount: 500, ref: 'INV-1', existing_link: 'https://rzp.io/i/abc' }, { provider: 'upi', upi_id: 'x@upi' });
check('65: a link already on the record wins', pl.ok && pl.link === 'https://rzp.io/i/abc' && pl.provider === 'record', pl);
pl = pay({ amount: 500, ref: 'INV-1' }, { provider: 'upi', upi_id: '' });
check('65: no UPI id -> no link and a reason, never a broken link', !pl.ok && pl.link === '' && /upi_id/.test(pl.reason), pl);
pl = pay({ amount: 0, ref: 'INV-1' }, { provider: 'upi', upi_id: 'x@upi' });
check('65: no amount -> no link', !pl.ok && pl.reason === 'no amount', pl);
pl = pay({ amount: 99.5, ref: 'INV-9' }, { provider: 'razorpay' });
check('65: Razorpay route is chosen for the ALT provider', pl.route === 'razorpay', pl);
const INTAKE = code('CORE_SUB_66.json', 'Read the request');
const intake = (req, cfg) => run(INTAKE, { settings: { intake: cfg || {} }, intake_request: req });
let ik = intake({ action: 'make_link', form_path: 'fin3-upload', token: 'ab12' }, { base_url: 'https://n8n.example.in/' });
check('66: upload link = base URL + form path + token', ik.intake.link === 'https://n8n.example.in/form/fin3-upload?token=ab12' && ik.intake.ok, ik.intake);
ik = intake({ action: 'make_link', form_path: 'fin3-upload', token: 'ab12' }, {});
check('66: no base URL -> link not ok, with the reason', ik.intake.ok === false && /base_url/.test(ik.intake.reason), ik.intake);
ik = intake({ action: 'save', folder: 'FIN-3/C 1/2027-03', files: [{ name: 'bank statement March.pdf', size: 1200 }, { name: '../../etc/passwd', size: 1 }] }, {});
check('66: test-mode files are listed with safe names and no path tricks', ik._intake_route === 'no_binary' && ik._test_files[1].name === '.._.._etc_passwd' && !ik._test_files[1].path.includes('../'), ik._test_files);

// ---- CORE SUB 70 Match Records (11 Dec 2026, wave 3)
{
const M = code('CORE_SUB_70.json', 'Match the lists');
const inv = (k, no, name, amount, o) => Object.assign({ record_key: k, invoice_no: no, customer_name: name, amount: String(amount), paid_amount: '0' }, o || {});
const I = [inv('I1', 'INV-1042', 'Acme Trading Pvt Ltd', 11800), inv('I2', 'INV-1043', 'Bharat Steel', 23600), inv('I3', 'INV-1044', 'Bharat Steel', 5900),
  inv('I4', 'INV-1045', 'Chetan Foods', 4720), inv('I5', 'INV-1046', 'Deepak Motors', 9440), inv('I6', 'INV-1047', 'Deepak Motors', 9440), inv('I7', 'INV-1048', 'Esha Clinic', 2000, { paid_amount: '2000' })];
const mp = (lines, rules) => run(M, { match_request: { mode: 'payments', left: lines, right: I, rules } }).matches;
const L = (k, amount, narration, o) => Object.assign({ record_key: k, amount: String(amount), narration }, o || {});
let m = mp([L('P1', 11800, 'NEFT CR-UTIB0001-ACME TRADING-INV1042')])[0];
check('70: invoice number + exact amount -> sure, 100, with the reason', m.status === 'sure' && m.right_keys[0] === 'I1' && m.score === 100 && /invoice number/.test(m.reason), m);
m = mp([L('P1', 10800, 'NEFT ACME TRADING INV-1042')])[0];
check('70: invoice number + balance less 10% TDS on the taxable value -> sure, TDS recorded', m.status === 'sure' && m.parts[0].kind === 'tds' && m.parts[0].tds === 1000, m);
m = mp([L('P1', 4608.61, 'RAZORPAY SETTLEMENT pay_N1x INV 1045')])[0];
check('70: gateway line, net of 2% + GST fee -> sure, fee recorded', m.status === 'sure' && m.parts[0].kind === 'fee' && m.parts[0].fee > 100, m);
m = mp([L('P1', 29500, 'RTGS BHARAT STEEL INV-1043 INV-1044')])[0];
check('70: two invoice numbers and their sum -> sure for both', m.status === 'sure' && m.right_keys.join() === 'I2,I3', m);
m = mp([L('P1', 4720, 'IMPS CHETAN FOODS')])[0];
check('70: no number, payer name and exact balance, one invoice -> sure', m.status === 'sure' && m.right_keys[0] === 'I4' && m.score === 90, m);
m = mp([L('P1', 9440, 'NEFT DEEPAK MOTORS')])[0];
check('70: two invoices of that customer fit -> maybe, never forced', m.status === 'maybe' && m.right_keys.length === 2, m);
m = mp([L('P1', 29500, 'NEFT BHARAT STEEL')])[0];
check('70: name only and two invoices add up -> maybe for a person', m.status === 'maybe' && m.right_keys.sort().join() === 'I2,I3', m);
m = mp([L('P1', 777, 'INTEREST CREDIT')])[0];
check('70: a UPI name written as one word still matches', mp([L('P1', 4720, 'UPI-CHETANFOODS-pay')])[0].status === 'sure', 0);
check('70: nothing fits -> unmatched, with the reason', m.status === 'unmatched' && /no invoice/.test(m.reason), m);
check('70: a paid invoice is never matched', mp([L('P1', 2000, 'ESHA CLINIC INV-1048')])[0].status !== 'sure', 0);
m = mp([L('P1', 11800, 'ACME INV-1042'), L('P2', 11800, 'ACME TRADING INV 1042')]);
check('70: two payments for one invoice -> both maybe', m.every(x => x.status === 'maybe'), m);
const mk = run(M, { match_request: { mode: 'keys', keys: ['email', 'phone'], left: [{ record_key: 'A', email: 'Asha@X.com' }, { record_key: 'B', phone: '+91 98200 11111' }, { record_key: 'C', email: 'c@x.com' }],
  right: [{ record_key: 'R1', email: 'asha@x.com' }, { record_key: 'R2', phone: '9820011111' }, { record_key: 'R3', email: 'c@x.com' }, { record_key: 'R4', email: 'c@x.com' }] } }).matches;
check('70 keys: a key twice on the left with no match on the right -> maybe (so nothing is created twice)', run(M, { match_request: { mode: 'keys', keys: ['email'], left: [{ record_key: 'A', email: 'd@x.com' }, { record_key: 'B', email: 'D@x.com' }], right: [] } }).matches.every(x => x.status === 'maybe'), 0);
check('70 keys: same email (any case), same phone (last 10 digits) -> sure; two on the other side -> maybe', mk[0].status === 'sure' && mk[0].right_keys[0] === 'R1' && mk[1].right_keys[0] === 'R2' && mk[2].status === 'maybe', mk);
}


// ---- CORE SUB 64 Make Document (11 Dec 2026, wave 3)
{
const DOC = code('CORE_SUB_64.json', 'Fill in the paper');
const S64 = { business: { name: 'Brightside Creative' }, documents: { letterhead: { name: 'Brightside Creative', gstin: '27AAKCK4821M1Z4' }, pdf_url: '',
  templates: { q: '<h2>Quote {quote_no}</h2>{{lines}}<p>Total Rs {total}</p><p>{note}</p>' } }, intake: { files_root: '/data' } };
const d = run(DOC, { settings: S64, test_mode: true, document_request: { template_key: 'q', fields: { quote_no: 'Q-1', total: '1,180.00', note: '<script>x</script>' },
  lines: [{ item: 'Logo', amount: '1,000.00' }], columns: [['Item', 'item'], ['Amount', 'amount']], file_name: 'Q-1 v1', folder: 'SAL-4' } });
check('64: fields and a lines table on the letterhead, every value escaped', /Quote Q-1/.test(d.document.html) && /<td class="num">1,000.00<\/td>/.test(d.document.html) && !/<script>/.test(d.document.html) && /GSTIN 27AAKCK4821M1Z4/.test(d.document.html), d.document);
check('64: test mode -> nothing written, the HTML comes back; safe file name', d._doc_route === 'test' && d.document.file_name === 'Q-1_v1.html' && d.document.ok, d.document);
const d2 = run(DOC, { settings: S64, document_request: { template_key: 'q', fields: { quote_no: 'Q-2' } } });
check('64: a field missing from the record is named, not invented', d2.document.ok === false && d2.document.missing_fields.join() === 'total,note' && d2._doc_route === 'html', d2.document);
const d3 = run(DOC, { settings: Object.assign({}, S64, { documents: Object.assign({}, S64.documents, { pdf_url: 'http://gotenberg:3000' }) }), document_request: { template_key: 'q', fields: { quote_no: 'Q', total: '1', note: '' } } });
check('64: with a PDF service set -> the PDF route and a .pdf file', d3._doc_route === 'pdf' && /\.pdf$/.test(d3.document.path), d3.document);
}


// ---- CORE SUB 67 Report Builder (11 Dec 2026, wave 4)
{
const RB = code('CORE_SUB_67.json', 'Build the report');
const rep = run(RB, { report_request: { title: 'Marketing report', period: { label: 'March 2027' }, previous_label: 'February',
  metrics: [{ key: 'reach', label: 'Reach', value: 12000, previous: 10000 }, { key: 'cpl', label: 'Cost per lead', value: 250, previous: 200, unit: 'Rs', better: 'down' }],
  rows: [{ name: 'Post A', eng: 120 }, { name: 'Post B', eng: 40 }, { name: 'Post C', eng: 300 }], rank_by: 'eng', rank_label: 'engagements' } }).report;
check('67: change and percent against the last period; down is better for a cost', rep.metrics[0].change === 2000 && rep.metrics[0].change_pct === 20 && rep.metrics[1].direction === 'worse', rep.metrics);
check('67: best and worst by the rank field, in text and HTML', rep.best === 'Post C' && rep.worst === 'Post B' && /Best: Post C \(300 engagements\)/.test(rep.text) && /<b>Best:<\/b> Post C/.test(rep.html), rep.text);
check('67: every number in the text comes from the request (or is its change)', /Reach: 12,000 \(\+2,000, \+20% vs February\)/.test(rep.text), rep.text);
}


// ---- CORE SUB 68 Transcribe Audio and CORE SUB 69 Publish Post (11 Dec 2026, wave 4)
{
const TW = code('CORE_SUB_68.json', 'Pick a way');
check('68: given segments -> no service call; a set URL -> the service; nothing set -> none', run(TW, { settings: {}, transcribe_request: { segments: [] } })._tr_route === 'given'
  && run(TW, { settings: { transcribe: { url: 'http://whisper:9000' } } })._tr_route === 'service' && run(TW, { settings: {} })._tr_route === 'none', 0);
const PF = code('CORE_SUB_69.json', 'Check the format');
const pf = (p, o) => run(PF, Object.assign({ settings: {}, test_mode: true, publish_request: p }, o || {}));
check('69: test mode -> dry run, never a live call', pf({ channel: 'linkedin', text: 'Hello' })._pub_route === 'dry', 0);
check('69: Instagram without an image, or with a link in the caption -> refused with the reason', pf({ channel: 'instagram', text: 'x https://a.b' })._pub_route === 'refused' && pf({ channel: 'instagram', text: 'x https://a.b' }).published.errors.length === 2, 0);
check('69: dry_run off and a known channel -> the live route', pf({ channel: 'facebook', text: 'Hi' }, { test_mode: false, settings: { dry_run: false } })._pub_route === 'facebook', 0);
}

// ---- CORE SUB 50 LLM Call: thinking switch and thinking text (14 Dec 2026, Oracle model guide)
{
  const BR = code('CORE_SUB_50.json', 'Build request');
  const req = (ai) => run(BR, { settings: { ai }, llm_request: { user: 'Hi', json: true } });
  const off = req({ provider: 'ollama', base_url: 'http://127.0.0.1:11434/v1', model: 'qwen3.5:2b', reasoning_effort: 'none' });
  check('50: a local model with reasoning_effort none sends it (Ollama turns thinking on by default)', off.body.reasoning_effort === 'none' && off.route === 'main_no_key', off.body);
  const plain = req({ provider: 'ollama', base_url: 'http://127.0.0.1:11434/v1', model: 'gemma3:1b', reasoning_effort: '' });
  check('50: reasoning_effort "" in settings -> the switch is not sent', !('reasoning_effort' in plain.body), plain.body);
  const dflt = req({ provider: 'ollama', base_url: 'http://127.0.0.1:11434/v1', model: 'gemma3:1b' });
  check('50: reasoning_effort left out of settings -> the default "none" is sent', dflt.body.reasoning_effort === 'none', dflt.body);
  const api = req({ provider: 'openrouter', base_url: 'https://openrouter.ai/api/v1', model: 'x/y', reasoning_effort: 'none' });
  check('50: an API model never gets the local thinking switch', !('reasoning_effort' in api.body) && api.route === 'alt_with_key', api.body);
  const def = run(BR, { llm_request: { user: 'Hi' } });
  check('50: the default model is qwen3.5:2b with thinking off', def.body.model === 'qwen3.5:2b' && def.body.reasoning_effort === 'none', def.body);
  // 17 Dec 2026 (Satvik: client workflows use an API key; the box model is a demo backup only).
  const groq = { provider: 'groq', base_url: 'https://api.groq.com/openai/v1', model: 'openai/gpt-oss-20b', reasoning_effort: 'low', thinking_room: 400,
    local: { provider: 'ollama', base_url: 'http://127.0.0.1:11434/v1', model: 'qwen3.5:2b', reasoning_effort: 'none' } };
  const g = run(BR, { settings: { ai: groq }, llm_request: { user: 'Hi', json: true, max_tokens: 120 } });
  check('17 Dec: gpt-oss on Groq gets reasoning_effort low on the key route', g.route === 'alt_with_key' && g.body.reasoning_effort === 'low' && g.body.model === 'openai/gpt-oss-20b', g.body);
  check('17 Dec: a thinking model gets room for thinking (120 + 400)', g.body.max_tokens === 520, g.body.max_tokens);
  const l = run(BR, { settings: { ai: Object.assign({}, groq, { use_local: true }) }, llm_request: { user: 'Hi', json: true, max_tokens: 120 } });
  check('17 Dec: use_local switches to the box backup (no key, thinking off, no extra room)', l.route === 'main_no_key' && l.body.model === 'qwen3.5:2b' && l.body.reasoning_effort === 'none' && l.body.max_tokens === 120 && l.url.startsWith('http://127.0.0.1:11434'), l);
  const BUILT = JSON.parse(JSON.parse(fs.readFileSync(path.join(dir, '..', 'sal1', 'main', 'SAL1_MAIN_01.json'), 'utf8')).nodes.find((n) => n.name === 'Config').parameters.jsonOutput.replace(/^=/, '')).settings.ai;
  check('17 Dec: the built Config uses the API route by default, gpt-oss-20b first (cheapest free model)', BUILT.provider === 'groq' && BUILT.model === 'openai/gpt-oss-20b' && !BUILT.use_local, BUILT);
  check('17 Dec: the built Config keeps the box model as a backup', !!BUILT.local && BUILT.local.provider === 'ollama', BUILT.local);
  const RA = code('CORE_SUB_50.json', 'Read answer');
  const read = (resp, wantJson) => {
    const $ = (n) => ({ all: () => [{ json: n === 'Build request' ? { want_json: wantJson, provider: 'ollama', model: 'm', started: Date.now() } : { settings: {} } }] });
    return new Function('$input', '$', RA)({ all: () => [{ json: resp }] }, $)[0].json.llm;
  };
  const t = read({ choices: [{ message: { content: '<think>\nThe user wants {a: 1}...\n</think>\n\n{"intent": "new_enquiry"}' } }] }, true);
  check('50: thinking text in the answer is removed before the JSON is read', t.ok && t.data && t.data.intent === 'new_enquiry' && !/think/.test(t.text), t);
  const e = read({ choices: [{ message: { content: '', reasoning: 'thinking only' } }] }, true);
  check('50: thinking but no answer -> an error, not a pass', !e.ok && e.error, e);
}

console.log(`${total - failed} of ${total} node checks passed` + (failed ? ' - FAILED' : ''));
process.exit(failed ? 1 : 0);
