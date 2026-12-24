#!/usr/bin/env node
/**
 * test_bugs.js - one group of checks per fixed bug (24 Dec 2026, the list autoflow-readable/bugs-to-fix.md).
 *
 * Each check runs whole built workflows through reader/sim.js, the way a customer or the owner would meet them: what goes in,
 * who hears what, and what the lists say afterwards. No n8n, no model, no network.
 *
 *   node blueprint/test_bugs.js                       checks the built files of this repo
 *   node blueprint/test_bugs.js --root <folder>       checks another build (used to show that each check fails before the fix)
 *   node blueprint/test_bugs.js --only 1,7            only these bugs
 *   node blueprint/test_bugs.js --json <file>         also writes the results as a list
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { World, runWorkflow, clone, merge } = require('./reader/sim');

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const HERE = path.join(__dirname, '..');
const ROOT = path.resolve(opt('--root', HERE));
const ONLY = opt('--only', '').split(',').filter(Boolean).map(Number);
const COLUMNS = JSON.parse(fs.readFileSync(path.join(ROOT, 'install', 'datatables.json'), 'utf8'));
const CASES = JSON.parse(fs.readFileSync(path.join(__dirname, 'reader', 'cases.json'), 'utf8'));

const results = []; let current = 0;
function check(name, ok, got) { results.push({ bug: current, name, ok: !!ok }); console.log(`${ok ? 'PASS' : 'FAIL'}  bug ${current}: ${name}${ok ? '' : '\n        got: ' + String(JSON.stringify(got) ?? got).slice(0, 700)}`); }
function bug(n, title, fn) { if (ONLY.length && !ONLY.includes(n)) return; current = n; console.log(`\n-- Bug ${n}. ${title}`);
  try { fn(); } catch (e) { check('the run ends without an error', false, e.message); } }

// ---- a small lab: tables that stay between runs, answers of people, a clock ----------------------------------------
const APPROVE = { Decision: 'Approve' }, REJECT = { Decision: 'Reject' }, NOBODY = {};
const SAFE = { intake: { base_url: 'https://n8n.example.com' }, alert: { telegram_chat_id: 'team-chat' }, approval: { telegram_chat_id: 'owner-chat' }, dry_run: false, send: { blocked_domains: ['none.example'] } };
class Lab {
  /** answers: [{ when: 'text in the message', gives: APPROVE }], the last one without "when" is for everyone else. */
  constructor({ now, settings, answers, standins } = {}) { this.now = now || '2027-03-01T11:00:00+05:30'; this.settings = merge(clone(SAFE), settings || {}); this.answers = answers || [{ gives: APPROVE }]; this.standins = standins || {}; this.tables = {}; this.nextRowId = 1; this.seed_ = 7; }
  seed(name, rows) { const w = this.world(); w.seed(name, rows); this.keep(w); return this; }
  world() { const w = new World(ROOT, { id: 'lab', now: this.now, seed: this.seed_++, settings: this.settings,
    standins: Object.assign({ 'CORE_SUB_55/Wait for decision': this.answers, 'CORE_SUB_55/Wait again': this.answers }, this.standins) }, COLUMNS);
    w.tables = clone(this.tables); w.nextRowId = this.nextRowId; return w; }
  keep(w) { this.tables = clone(w.tables); this.nextRowId = w.nextRowId; }
  rows(name) { return this.tables[name] || []; }
  /** Runs one MAIN from one of its triggers. A web call is given as { body } or { query }; the rest of what n8n hands over is filled in. Gives { result, posts, waits, world }. */
  run(key, node, json, binary) { if (json.body || json.query) json = Object.assign({ headers: { host: 'n8n.example.com', 'content-type': 'application/json' }, params: {}, query: {}, body: {} }, json);
    const w = this.world(); const before = clone(this.tables); const top = runWorkflow(w, key, node, [binary ? { json, binary } : { json }], null); this.keep(w);
    return { out: (top.run.output || [])[0] || {}, result: ((top.run.output || [])[0] || {}).result || {}, before, world: w, posts: w.events.filter((e) => e.kind === 'post'), log: w.events.filter((e) => ['post', 'standin', 'row_added', 'row_updated'].includes(e.kind)) }; }
}
const cards = (r) => r.posts.filter((p) => p.to === 'owner-chat');                       // approval cards the owner saw
const team = (r) => r.posts.filter((p) => p.to === 'team-chat');                         // notes to the team or the owner
const mails = (r) => r.posts.filter((p) => p.by === 'email');                            // what customers got by email
const wfText = (key) => { const w = new World(ROOT, { id: 'x', now: '2027-03-01T11:00:00+05:30' }, COLUMNS); return w.wfs[key] ? JSON.stringify(w.wfs[key].nodes.filter((n) => n.type !== 'n8n-nodes-base.stickyNote')) : ''; };

// ===================================================================================================================
bug(1, 'OPS-5: every candidate gets an answer, not only the first', () => {
  const people = [['K1', 'Aditi Jadhav', 'aditi@example.com'], ['K2', 'Ravi Kale', 'ravi@example.com'], ['K3', 'Meera Shah', 'meera@example.com']];
  const seed = () => people.map(([k, name, email]) => ({ record_key: k, role: 'Accountant', name, email, status: 'ranked', score: '5', decision: '' }));
  let lab = new Lab().seed('ops_candidates', seed());
  let r = lab.run('OPS5_MAIN_03', 'Decision form', { Role: 'Accountant', Shortlist: 'K1' });
  check('three people wait: three emails go out, one to each', mails(r).map((m) => m.to).sort().join() === 'aditi@example.com,meera@example.com,ravi@example.com', mails(r).map((m) => m.to));
  check('the one the boss picked is invited, the others get a kind no', /would like to meet you/.test((mails(r).find((m) => m.to === 'aditi@example.com') || {}).text) && mails(r).filter((m) => /other candidates/.test(m.text)).length === 2, mails(r).map((m) => m.text));
  check('each of the three rows says what was decided', lab.rows('ops_candidates').map((x) => x.decision).join() === 'invited,regret,regret', lab.rows('ops_candidates'));
  lab = new Lab({ answers: [{ when: 'Ravi', gives: NOBODY }, { when: 'Meera', gives: REJECT }, { gives: APPROVE }] }).seed('ops_candidates', seed());
  r = lab.run('OPS5_MAIN_03', 'Decision form', { Role: 'Accountant', Shortlist: 'K1' });
  check('nobody answers for one person and says no for another: only the approved one is sent', mails(r).map((m) => m.to).join() === 'aditi@example.com', mails(r).map((m) => m.to));
  check('those two are not marked as answered, so the next form asks again', lab.rows('ops_candidates').map((x) => x.decision).join() === 'invited,,', lab.rows('ops_candidates').map((x) => x.decision));
  check('the team hears that Ravi (K2) still has no answer', team(r).some((p) => /K2/.test(p.text)), team(r));
  lab.answers = [{ gives: APPROVE }]; r = lab.run('OPS5_MAIN_03', 'Decision form', { Role: 'Accountant', Shortlist: 'K1' });
  check('the form is sent again: the two others hear from us, the first one does not hear twice', mails(r).map((m) => m.to).sort().join() === 'meera@example.com,ravi@example.com', mails(r).map((m) => m.to));
  lab = new Lab().seed('ops_candidates', seed()); r = lab.run('OPS5_MAIN_03', 'Decision form', { Role: 'Accountant', Shortlist: 'K1x' });
  check('a wrong code in the form: nobody gets a no by mistake, and the team is told', mails(r).length === 0 && team(r).some((p) => /K1x/.test(p.text)), r.posts);
});

bug(2, 'FIN-1 and FIN-4: a customer who paid a part is reminded about the rest', () => {
  const inv = (o) => Object.assign({ record_key: 'I1', invoice_no: 'INV-101', customer_key: 'C1', customer_name: 'Sunita Kumar', customer_email: 'sunita@example.com', amount: '11800', paid_amount: '0', currency: 'INR',
    issue_date: '2027-02-10', due_date: '2027-02-26', status: 'open', last_stage: '2', last_reminder_at: '2027-02-26T05:00:00.000Z' }, o);
  const lab = new Lab({ now: '2027-03-01T10:40:00+05:30' }).seed('fin_invoices', [inv(), inv({ record_key: 'I2', invoice_no: 'INV-102', customer_name: 'Asha Rao', customer_email: 'asha@example.com', status: 'paid', paid_amount: '11800' })]);
  // FIN-4 reads the bank line: 5,000 of 11,800 came in.
  lab.run('FIN4_MAIN_03', 'ALT: Gateway payment', { body: { payload: { payment: { entity: { id: 'pay_1', amount: 500000, email: 'sunita@example.com', description: 'part payment', notes: { invoice_no: 'INV-101' }, created_at: 1803800000 } } } } });
  if (lab.rows('fin_invoices')[0].status !== 'part_paid') lab.run('FIN4_MAIN_02', 'Person decides form', { 'Bank line': (lab.rows('fin_payments')[0] || {}).record_key, 'Invoice numbers (comma)': 'INV-101', 'Not a customer payment': '', 'Your name': 'Meera' });
  check('FIN-4 notes the part payment', lab.rows('fin_invoices')[0].status === 'part_paid' && Number(lab.rows('fin_invoices')[0].paid_amount) === 5000, lab.rows('fin_invoices')[0]);
  let r = lab.run('FIN1_MAIN_01', 'Each working morning', {});
  const m = mails(r)[0] || { text: '' };
  check('three days after the due date the customer gets a reminder', mails(r).length === 1 && m.to === 'sunita@example.com', mails(r));
  check('the reminder asks for the rest, not for the whole amount', /6,800/.test(m.text) && !/11,800/.test(m.text), m.text);
  check('it thanks them for the part that came in', /5,000/.test(m.text), m.text);
  check('the paid invoice gets nothing and stays paid', !mails(r).some((x) => x.to === 'asha@example.com') && lab.rows('fin_invoices')[1].status === 'paid', mails(r));
  r = lab.run('FIN1_MAIN_02', 'Reply in words', { body: { from: 'sunita@example.com', text: 'Will pay the rest by 10 March' } });
  check('they answer with a day: we find the invoice and wait for that day', lab.rows('fin_invoices')[0].promise_date === '2027-03-10', { result: r.result, row: lab.rows('fin_invoices')[0] });
  lab.now = '2027-03-05T10:40:00+05:30'; r = lab.run('FIN1_MAIN_01', 'Each working morning', {});
  check('no reminder before that day', mails(r).length === 0, mails(r));
});

bug(3, 'SUP-2: the owner hears about an urgent message at once', () => {
  const msg = { Name: 'Arjun', Email: 'cust065@shop.example', Phone: '', Message: 'The charger you sold me caught fire last night. This is dangerous.' };
  const at = (r, f) => r.log.findIndex(f);
  let lab = new Lab(); let r = lab.run('SUP2_MAIN_01', 'Support form', msg);
  const alert = at(r, (e) => e.kind === 'post' && e.to === 'team-chat' && /Urgent ticket/.test(e.text)), ask = at(r, (e) => e.kind === 'post' && e.to === 'owner-chat');
  check('the alert goes out before anyone is asked to approve the thank-you', alert >= 0 && ask >= 0 && alert < ask, r.posts.map((p) => [p.to, p.text.slice(0, 60)]));
  check('there is one alert, not two', team(r).length === 1, team(r));
  check('the thank-you still goes to the customer after the yes, and the ticket says so', mails(r).length === 1 && lab.rows('sup_tickets')[0].ack_status === 'sent', lab.rows('sup_tickets')[0]);
  lab = new Lab({ answers: [{ gives: NOBODY }] }); r = lab.run('SUP2_MAIN_01', 'Support form', msg);
  check('nobody approves the thank-you: the owner heard about the fire all the same', team(r).some((p) => /Urgent ticket/.test(p.text) && /caught fire/.test(p.text)) && at(r, (e) => e.to === 'team-chat') < at(r, (e) => e.kind === 'standin' && /55/.test(e.at)), r.posts.map((p) => p.to));
  lab = new Lab(); r = lab.run('SUP2_MAIN_01', 'Support form', Object.assign({}, msg, { Message: 'I want a refund for my last order please.' }));
  check('a message that is not urgent gives no alert', team(r).length === 0 && mails(r).length === 1, r.posts.map((p) => [p.to, p.text.slice(0, 80)]));
});

bug(4, 'SAL-1: a WhatsApp reply goes to the full number, with the country code', () => {
  const wa = (text) => ({ body: { object: 'whatsapp_business_account', entry: [{ id: 'x', changes: [{ field: 'messages', value: { messaging_product: 'whatsapp', contacts: [{ profile: { name: 'Sneha' }, wa_id: '919812345678' }],
    messages: [{ from: '919812345678', id: 'wamid.1', timestamp: '1803877200', type: 'text', text: { body: text } }] } }] }] } });
  const sent = (r) => r.log.filter((e) => e.kind === 'post' && e.by === 'whatsapp').length;
  const settings = { send: { whatsapp: { phone_number_id: '111' } } };
  const to = []; const tap = [{ gives: { messages: [{ id: 'x' }] } }];
  // The web call's body is kept, so we can read the number it would go to.
  const lab = new Lab({ settings, standins: { 'CORE_SUB_56/ALT: Send by WhatsApp': tap, 'CORE_SUB_50/ALT: Ask AI with key': [{ gives: { choices: [{ message: { content: 'not json' } }] } }], 'CORE_SUB_50/MAIN: Ask AI on server': [{ gives: { choices: [{ message: { content: 'not json' } }] } }] } });
  const numbers = (r) => { const run = r.world.runs.filter((x) => x.key === 'CORE_SUB_56'); return run.map((x) => { const n = x.nodes.find((y) => y.node === 'Record result'); return n && n.out[0][0] && n.out[0][0].sent && n.out[0][0].sent.to; }); };
  let r = lab.run('SAL1_MAIN_04', 'New WhatsApp message', wa('Hi, how much does a dental implant cost?'));
  check('the reply after a yes goes to 919812345678', numbers(r).length === 1 && numbers(r)[0] === '919812345678' && sent(r) === 1, { numbers: numbers(r), result: r.result });
  r = lab.run('SAL1_MAIN_04', 'New WhatsApp message', wa('Hello, my sister told me about your clinic and I was thinking to come by for the thing we spoke of'));
  check('the fixed reply, when the AI does not answer, goes to the full number too', numbers(r)[0] === '919812345678', { numbers: numbers(r), result: r.result });
  // Same fault in OPS-4: the day sheet and the visit window go by WhatsApp when there is no email.
  const W = new World(ROOT, { id: 'x', now: '2027-03-01T11:00:00+05:30' }, COLUMNS); const js = W.wfs.OPS4_SUB_10.nodes.find((n) => n.name === 'Take each person').parameters.jsCode;
  const ctx = { settings: { business: {} }, plan_date: '2027-03-02', plan: { days: [{ staff: 'S1', name: 'Ravi', jobs: [{ job: 'J1', start: '10:00', end: '11:00' }] }], assigned: [{ job: 'J1', start: '10:00', end: '11:00' }] },
    _jobs: [{ record_key: 'J1', skill: 'ac', customer_name: 'Asha', customer_phone: '098123 45678' }], _staff: [{ record_key: 'S1', phone: '+91 98230 11111' }] };
  const out = new Function('$', '$input', js)(() => ({ first: () => ({ json: ctx }) }), { all: () => [{ json: ctx }], first: () => ({ json: ctx }) }).map((x) => x.json._notice.to);
  check('twin in OPS-4: worker and customer numbers get the country code too', out.join() === '919823011111,919812345678', out);
});

bug(5, 'SAL-4: a customer whose acceptance is refused is told why', () => {
  const q = (o) => Object.assign({ record_key: 'Q-2703-0001-v1', quote_no: 'Q-2703-0001', version: '1', lead_key: '', lead_email: 'kiran@shop.example', lead_name: 'Kiran Rao', service: 'Social media management', total: '17700.00', taxable: '15000.00', valid_until: '2027-03-16', status: 'sent', token: 'tok1' }, o);
  const go = (row, token, answers) => { const lab = new Lab({ now: '2027-04-02T10:20:00+05:30', answers }).seed('sal_quotes', [row]); const r = lab.run('SAL4_MAIN_02', 'Accept form', { token: token || 'tok1', formMode: 'production' }); return { lab, r, page: r.world.events.find((e) => e.kind === 'page') || { title: '', text: '' } }; };
  let x = go(q());
  check('an old quote: the customer reads that it was not accepted, and until when it was good', /Nothing was accepted/.test(x.page.text) && /16 Mar 2027/.test(x.page.text), x.page);
  check('the owner hears that this customer wants to go ahead', team(x.r).some((p) => /Kiran Rao/.test(p.text) && /could not be accepted/.test(p.text)), x.r.posts);
  check('nothing is recorded as accepted', x.lab.rows('sal_quotes')[0].status === 'sent' && x.lab.rows('fin_invoices').length === 0, x.lab.tables);
  x = go(q({ status: 'superseded', superseded_by: 'Q-2703-0001-v2' })); check('a replaced quote: the page points to the newer one', /newer version/.test(x.page.text) && /latest email/.test(x.page.text), x.page);
  x = go(q(), 'wrong'); check('a wrong link: the page says that it does not work, and the team is not bothered', /does not work/.test(x.page.title) && team(x.r).length === 0, { page: x.page, posts: x.r.posts });
  x = go(q({ status: 'accepted' })); check('pressed twice: the page says it is already accepted', /[Aa]lready accepted/.test(x.page.title), x.page);
  x = go(q({ valid_until: '2027-04-16' }));
  check('a good quote: the customer reads thank you, and the quote is accepted', /You accepted our quote Q-2703-0001/.test(x.page.text) && x.lab.rows('sal_quotes')[0].status === 'accepted' && x.lab.rows('fin_invoices').length === 1, { page: x.page, t: x.lab.tables.sal_quotes });
  check('the welcome steps start as before', x.lab.rows('ops_onboarding').length > 0, x.lab.rows('ops_onboarding'));
  const log = x.r.log; const t = log.findIndex((e) => e.to === 'team-chat' && /accepted/.test(e.text)), a = log.findIndex((e) => e.kind === 'standin' && /CORE_SUB_55/.test(e.at));
  check('twin of bug 3: the owner hears of the yes before anyone approves the welcome email', t >= 0 && (a < 0 || t < a), log.map((e) => [e.kind, e.to || e.at]));
});

bug(6, 'FIN-3: a client whose first email got no yes is asked again', () => {
  const clients = [['C1', 'Khan Logistics', 'khan@shop.example'], ['C2', 'Rao Foods', 'rao@shop.example'], ['C3', 'Nair Exports', 'nair@shop.example']].map(([record_key, name, email]) => ({ record_key, name, email, client_type: 'gst_business', period_type: 'monthly', active: 'true' }));
  const day = (d) => `2027-07-${d}T10:55:00+05:30`; const start = JSON.stringify(Object.keys(new World(ROOT, { id: 'x', now: day('01') }, COLUMNS).wfs.FIN3_MAIN_01.connections)).includes('First of each month') ? 'First of each month' : 'Each morning';
  // 1 July: Khan gets a yes, nobody answers for Rao, and a person says no for Nair.
  const lab = new Lab({ now: day('01'), answers: [{ when: 'Khan', gives: APPROVE }, { when: 'Rao', gives: NOBODY }, { gives: REJECT }] }).seed('fin_clients', clients);
  const type = JSON.parse(new World(ROOT, { id: 'x', now: day('01') }, COLUMNS).wfs.FIN3_MAIN_01.nodes.find((n) => n.name === 'Config').parameters.jsonOutput).settings.doc_chase.checklists;
  for (const c of lab.tables.fin_clients) c.client_type = Object.keys(type)[0];
  let r = lab.run('FIN3_MAIN_01', start, {});
  check('on the 1st only the approved email goes out', mails(r).map((m) => m.to).join() === 'khan@shop.example', mails(r));
  lab.answers = [{ gives: APPROVE }]; lab.now = day('02'); r = lab.run('FIN3_MAIN_01', start, {});
  check('the next working morning the one without an answer is asked again', mails(r).map((m) => m.to).join() === 'rao@shop.example', { to: mails(r).map((m) => m.to), rows: lab.rows('fin_doc_requests').map((x) => [x.client_key, x.status]) });
  check('nobody is asked twice, and there is one request with one list for each client', lab.rows('fin_doc_requests').length === 3 && new Set(lab.rows('fin_doc_items').map((x) => x.record_key)).size === lab.rows('fin_doc_items').length, lab.rows('fin_doc_requests').length);
  const link = (mails(r)[0] || { text: '' }).text.match(/token=([a-f0-9]+)/); check('the link in the email opens that request', !!link && lab.rows('fin_doc_requests').some((x) => x.client_key === 'C2' && x.token === link[1]), link);
  lab.now = day('05'); r = lab.run('FIN3_MAIN_01', start, {}); check('on later days nobody else is asked, and the no of a person stands', mails(r).length === 0 && cards(r).length === 0, r.posts);
  lab.now = '2027-08-05T11:05:00+05:30'; r = lab.run('FIN3_MAIN_03', 'Each working morning', {});
  check('close to the deadline the accountant hears that Nair Exports was never asked', team(r).some((p) => /Nair Exports/.test(p.text) && /not asked yet/.test(p.text)), team(r).map((p) => p.text));
  r = lab.run('FIN3_MAIN_01', 'Owner form: one client', { Client: 'C3', Period: '2027-06' });
  check('the owner form can still ask the client that was refused', mails(r).map((m) => m.to).join() === 'nair@shop.example', { rows: lab.rows('fin_doc_requests').map((x) => [x.client_key, x.status]) });
});

bug(7, 'OPS-5: after the cleaning nothing in the row or the log points to the person', () => {
  const cv = 'Aditi Jadhav\naditi0@example.com | +91 9823699638\nLocation: Pimpri, Pune\nAccountant with 6 years of experience in a CA firm.\n- Files GSTR-1 and GSTR-3B each month.\nTally ERP 9 course.\nNotice period: one month';
  const lab = new Lab({ standins: { 'OPS5_SUB_10/Get the words': [{ gives: { text: cv } }], 'CORE_SUB_50/ALT: Ask AI with key': [{ gives: { choices: [{ message: { content: '{"points": []}' } }] } }] } });
  lab.run('OPS5_MAIN_01', 'Application form', { Name: 'Aditi Jadhav', Email: 'aditi0@example.com', Phone: '98236 99638', Role: 'Accountant', Consent: ['I agree'] }, { CV_0: { fileName: 'cv.pdf', data: '' } });
  const row = lab.rows('ops_candidates')[0]; const key = row.record_key;
  check('the code of a new row does not hold the email', key && !/aditi|example\.com/i.test(key), key);
  lab.now = '2027-03-02T11:00:00+05:30'; const list = lab.run('OPS5_MAIN_02', 'Shortlist form', { Role: 'Accountant' });
  check('the boss still finds the code in the ranked list', team(list).some((p) => p.text.includes(key)), team(list));
  lab.now = '2027-10-01T02:25:00+05:30'; lab.run('OPS5_MAIN_04', 'Each night', {});
  const left = JSON.stringify(lab.tables);
  check('the row is cleaned', lab.rows('ops_candidates')[0].status === 'erased', lab.rows('ops_candidates')[0]);
  check('no name, email or phone is left in any list or log', !/aditi|jadhav|98236/i.test(left), (left.match(/.{60}(aditi|jadhav|98236).{40}/i) || [])[0]);
});

bug(8, 'SAL-2: the offer email promises only what is true', () => {
  const lead = (n, e) => ({ Name: n, Email: e, Phone: '', Service: 'Teeth cleaning' }); const click = (t) => ({ query: { t } });
  const lab = new Lab({ now: '2027-03-01T09:30:00+05:30' }); const a = lab.run('SAL2_MAIN_01', 'Owner form: offer times', lead('Asha Shah', 'asha@shop.example')); const b = lab.run('SAL2_MAIN_01', 'Owner form: offer times', lead('Ravi Kale', 'ravi@shop.example'));
  const first = (m) => (m.text.match(/^- (.*?): http/m) || [])[1], tok = (m) => (m.text.match(/\?t=([a-f0-9]+)/) || [])[1];
  check('two people do get the same free time in their email, so it is not held for one of them', first(mails(a)[0]) === first(mails(b)[0]), [mails(a)[0].text, mails(b)[0].text]);
  check('the email does not say that the times are held', !/held/i.test(mails(a)[0].text), mails(a)[0].text);
  check('it says that the first person to pick gets the time, and how long the links work', /first person to pick a time gets it/i.test(mails(a)[0].text) && /links work for 48 hours/.test(mails(a)[0].text), mails(a)[0].text);
  lab.run('SAL2_MAIN_02', 'Lead clicks a time', click(tok(mails(a)[0]))); const late = lab.run('SAL2_MAIN_02', 'Lead clicks a time', click(tok(mails(b)[0])));
  const booked = lab.rows('sal_bookings').filter((x) => x.status === 'booked'); check('the second person who picks it is not booked on top of the first', booked.length === 1 && booked[0].email === 'asha@shop.example', { booked: booked.map((x) => x.email), late: late.result });
  // The same words stand in the templates of OPS-2 (first call) and SUP-3 (a changed visit).
  const said = ['SAL2_MAIN_01', 'OPS2_MAIN_02', 'SUP3_MAIN_02'].map((k) => [k, /times are held/i.test(wfText(k))]); check('twins in OPS-2 and SUP-3 do not say it either', said.every((x) => !x[1]), said);
});

bug(9, 'SAL-5: a company that answered gets no second note', () => {
  const page = '<html><body><p>We opened our second clinic in Baner in 2026 and treat 40 patients a day.</p></body></html>';
  const p = (o) => Object.assign({ company: 'Om Dental', website: 'https://omdental.example', first_name: 'Meera', city: 'pune', industry: 'dental clinic', employees: '12', status: 'sent', fact: 'We opened our second clinic in Baner in 2026', touches: '1', last_sent_at: '2027-03-02T04:35:00.000Z', next_touch_at: '2027-03-06T04:35:00.000Z', created_at: '2027-03-01T04:00:00.000Z' }, o);
  const seed = () => [p({ record_key: 'omdental.example', email: 'meera@omdental.example' }), p({ record_key: 'tara.example', company: 'Tara Clinic', email: 'info@tara.example', first_name: 'Tara' }), p({ record_key: 'hope.example', company: 'Hope Dental', email: 'hope@hope.example', first_name: 'Hope' })];
  const site = { 'SAL5_SUB_12/Read the website': [{ gives: { html: page } }] };
  const lab = new Lab({ now: '2027-03-08T10:05:00+05:30', standins: site }).seed('sal_prospects', seed());
  // Meera wrote back from another address of the same company. Hope wrote to us long before our note.
  lab.seed('sal_leads', [{ record_key: 'L1', name: 'Meera', email: 'office@omdental.example', last_inbound_at: '2027-03-03T06:00:00.000Z', status: 'new' }, { record_key: 'L2', name: 'Hope', email: 'hope@hope.example', last_inbound_at: '2027-01-03T06:00:00.000Z', status: 'new' }]);
  let r = lab.run('SAL5_MAIN_02', 'Weekdays 10:05', {}); const to = mails(r).map((m) => m.to);
  check('the company that wrote back gets no second note', !to.includes('meera@omdental.example'), to);
  check('it is marked as answered in the list', lab.rows('sal_prospects')[0].status === 'replied', lab.rows('sal_prospects')[0]);
  check('the companies that did not answer still get theirs', to.includes('info@tara.example') && to.includes('hope@hope.example'), to);
  const lab2 = new Lab({ now: '2027-03-05T16:00:00+05:30', standins: site }).seed('sal_prospects', seed());
  lab2.run('SAL5_MAIN_03', 'Opt-out form', { Email: 'info@tara.example', 'What did they say?': 'They answered, a person writes back', Reason: '' });
  check('the team can mark an answer by hand, and it is not a stop', lab2.rows('sal_prospects')[1].status === 'replied' && lab2.rows('sal_optouts').length === 0, { p: lab2.rows('sal_prospects')[1], o: lab2.rows('sal_optouts') });
  lab2.run('SAL5_MAIN_03', 'Opt-out form', { Email: 'hope@hope.example', 'What did they say?': 'Stop, do not write again', Reason: '' });
  check('a stop still stops for good', lab2.rows('sal_prospects')[2].status === 'opted_out' && lab2.rows('sal_optouts').length === 1, lab2.rows('sal_optouts'));
  lab2.now = '2027-03-08T10:05:00+05:30'; r = lab2.run('SAL5_MAIN_02', 'Weekdays 10:05', {}); check('after that only the company that said nothing gets the second note', mails(r).map((m) => m.to).join() === 'meera@omdental.example', mails(r).map((m) => m.to));
});

bug(10, 'OPS-3: an order from the phone form can be packed', () => {
  const stock = [['CUR-B', 'Blackout curtain'], ['BED-D', 'Cotton bedsheet double']].map(([record_key, name]) => ({ record_key, name, on_hand: '40', reserved: '0', daily_sales: '1', lead_days: '5', safety_days: '2', cover_days: '30', min_order: '5', supplier: 'S', supplier_email: 's@s.example', unit_cost: '500' }));
  const form = JSON.parse(wfText('OPS3_MAIN_01')).find((n) => n.name === 'Order form'); const labels = form.parameters.formFields.values.map((f) => f.fieldLabel);
  check('the form asks which items, and how many', labels.includes('Items'), labels);
  const o = (x) => { const all = Object.assign({ 'Order number': 'KH2001', Name: 'Asha Shah', Phone: '98123 45678', Address: '22/4, MG Road, Camp, Pune', PIN: '411001', Items: 'CUR-B x 3\nbed-d 2', 'Total (Rs)': 'Rs 4,500', Payment: 'cod' }, x);
    return Object.fromEntries(Object.entries(all).filter(([k]) => labels.includes(k))); };  // n8n gives only the fields the form has
  let lab = new Lab().seed('ops_stock', stock); let r = lab.run('OPS3_MAIN_01', 'Order form', o({}));
  check('a phone order is accepted, with a packing task for the store room', r.result.status === 'placed' && lab.rows('ops_tasks').some((t) => /3 x CUR-B, 2 x BED-D/.test(t.title)), { result: r.result, tasks: lab.rows('ops_tasks') });
  check('the goods are put aside', lab.rows('ops_stock').map((s) => s.reserved).join() === '3,2', lab.rows('ops_stock').map((s) => s.reserved));
  check('the total is known, so the limit for cash on delivery works', lab.rows('ops_orders')[0].total === '4500', lab.rows('ops_orders')[0]);
  lab = new Lab().seed('ops_stock', stock); r = lab.run('OPS3_MAIN_01', 'Order form', o({ Items: '1 x blackout curtain' })); check('the name of an item works too', r.result.status === 'placed' && lab.rows('ops_stock')[0].reserved === '1', r.result);
  lab = new Lab().seed('ops_stock', stock); r = lab.run('OPS3_MAIN_01', 'Order form', o({ Items: 'CUR-X x 1' })); check('an item we do not have goes to a person, with its name', r.result.status === 'on_hold' && team(r).some((p) => /CUR-X/.test(p.text)), { result: r.result, team: team(r) });
});

bug(11, 'SUP-2, FIN-5, OPS-4: a wrong number in a form does not look like a success', () => {
  const page = (r) => r.world.events.find((e) => e.kind === 'page') || { title: '', text: '' };
  const cases = [
    ['SUP-2 ticket', 'SUP2_MAIN_03', 'Owner form: replied', 'sup_tickets', { record_key: 'T-1', ticket_key: 'T-1', status: 'open', owner: 'Riya', reply_by: '2027-03-01T12:00:00.000Z' }, (k) => ({ Ticket: k, 'Close it': 'Yes' }), (x) => x.status === 'closed'],
    ['FIN-5 deadline', 'FIN5_MAIN_03', 'Owner form: done or moved', 'fin_deadlines', { record_key: 'E1|GSTR-3B|Sep 2027', status: 'open', due_date: '2027-10-20', entity_name: 'Sharma Textiles', obligation: 'GSTR-3B', period: 'Sep 2027' }, (k) => ({ Deadline: k, 'Acknowledgement number': 'ACK-1' }), (x) => x.status === 'done'],
    ['OPS-4 job', 'OPS4_MAIN_02', 'Job done form', 'ops_jobs', { record_key: 'J-1', status: 'scheduled' }, (k) => ({ Job: k, Done: 'yes', Note: '' }), (x) => x.status === 'done'],
    ['SUP-3 visit (twin)', 'SUP3_MAIN_03', 'Owner form: visit outcome', 'sal_bookings', { record_key: 'B-1', status: 'booked', start: '2027-03-01T05:00:00.000Z' }, (k) => ({ Booking: k, Outcome: 'Attended' }), (x) => x.outcome === 'attended'],
  ];
  for (const [name, wf, node, table, row, form, saved] of cases) {
    const lab = new Lab().seed(table, [row]); let r = lab.run(wf, node, form(row.record_key + '9'));
    check(`${name}: a wrong number says that nothing was saved, on the page and in the result`, /Nothing was saved/.test(page(r).title) && /^(not saved: )?no such/.test(r.result.status), { page: page(r), status: r.result.status });
    check(`${name}: the team hears about it, and the list is as before`, team(r).length === 1 && JSON.stringify(lab.rows(table)) === JSON.stringify(r.before[table]), { team: team(r), rows: lab.rows(table) });
    r = lab.run(wf, node, form(row.record_key)); check(`${name}: the right number is saved, and the page says so`, saved(lab.rows(table)[0]) && page(r).title === 'Saved' && team(r).length === 0, { page: page(r), row: lab.rows(table)[0] });
  }
  const lab = new Lab({ now: '2027-10-18T09:00:00+05:30' }).seed('fin_deadlines', [{ record_key: 'E1|GSTR-3B|Sep 2027', status: 'open', due_date: '2027-10-20', entity_name: 'Sharma Textiles', obligation: 'GSTR-3B', period: 'Sep 2027', reminders_sent: '0' }]);
  const r = lab.run('FIN5_MAIN_02', 'Each morning', {}); check('the FIN-5 reminder shows the code that the form asks for', team(r).some((p) => p.text.includes('E1|GSTR-3B|Sep 2027')), team(r));
});

bug(12, 'A test run does not change the real lists', () => {
  const dry = { dry_run: true }; const same = (r, lab, t) => JSON.stringify(r.before[t] || []) === JSON.stringify(lab.rows(t));
  // SAL-5: the note was not sent, so the company must still get it when we are live.
  const site = { 'SAL5_SUB_12/Read the website': [{ gives: { html: '<html><body><p>We opened our second clinic in Baner in 2026 and treat 40 patients a day.</p></body></html>' } }] };
  let lab = new Lab({ now: '2027-03-02T10:05:00+05:30', settings: dry, standins: site }).seed('sal_prospects', [{ record_key: 'om.example', company: 'Om Dental', website: 'https://om.example', email: 'meera@om.example', first_name: 'Meera', city: 'pune', industry: 'dental clinic', employees: '12', status: 'new', touches: '0', created_at: '2027-03-01T04:00:00.000Z' }]);
  let r = lab.run('SAL5_MAIN_02', 'Weekdays 10:05', {}); check('SAL-5: a test run sends nothing, and the company stays new', mails(r).length === 0 && same(r, lab, 'sal_prospects'), lab.rows('sal_prospects'));
  lab.settings.dry_run = false; r = lab.run('SAL5_MAIN_02', 'Weekdays 10:05', {}); check('SAL-5: once we are live, that company gets its first note', mails(r).length === 1 && lab.rows('sal_prospects')[0].status === 'sent', { posts: mails(r).length, row: lab.rows('sal_prospects')[0] });
  // SUP-4: the customer got no answer, so finance must not get a refund request.
  const order = { record_key: 'KH1', customer_email: 'priya@shop.example', customer_name: 'Priya', status: 'delivered', placed_at: '2027-03-10T03:30:00.000Z', delivered_at: '2027-03-18T03:30:00.000Z', items: '[{"name":"Table runner","category":"linen","price":900,"qty":1}]', total: '900' };
  const ask = { Name: 'Priya', Email: 'priya@shop.example', 'Order number': 'KH1', 'What is wrong?': 'I changed my mind about the table runner. I want to send it back and get a refund.' };
  lab = new Lab({ now: '2027-03-20T13:57:00+05:30', settings: dry }).seed('ops_orders', [order]); r = lab.run('SUP4_MAIN_01', 'Return form', ask);
  check('SUP-4: a test run asks finance for no refund, and the case stays open', lab.rows('fin_refund_requests').length === 0 && lab.rows('sup_returns').length === 1 && lab.rows('sup_returns')[0].status !== 'decided', { refunds: lab.rows('fin_refund_requests'), ret: lab.rows('sup_returns') });
  lab = new Lab({ now: '2027-03-20T13:57:00+05:30' }).seed('ops_orders', [order]); r = lab.run('SUP4_MAIN_01', 'Return form', ask); check('SUP-4: in a live run the approved refund still goes to finance', lab.rows('fin_refund_requests').length === 1 && lab.rows('sup_returns')[0].status === 'decided', { result: r.result, ret: lab.rows('sup_returns') });
  // SUP-5: the customer was not asked, so the row that means "asked" must not be there.
  const visit = { record_key: 'BO-1', person_key: 'rohan@shop.example', email: 'rohan@shop.example', name: 'Rohan', service: 'Teeth cleaning', status: 'booked', outcome: 'attended', outcome_at: '2027-03-06T03:55:00.000Z', end: '2027-03-06T03:55:00.000Z' };
  lab = new Lab({ now: '2027-03-08T11:25:00+05:30', settings: dry }).seed('sal_bookings', [visit]); r = lab.run('SUP5_MAIN_01', 'Each working morning', {}); check('SUP-5: a test run writes no "asked" row', lab.rows('sup_feedback').length === 0, lab.rows('sup_feedback'));
  lab.settings.dry_run = false; lab.answers = [{ gives: NOBODY }]; r = lab.run('SUP5_MAIN_01', 'Each working morning', {}); check('SUP-5: nobody answers the approval: the customer is taken again the next day', lab.rows('sup_feedback').length === 0, lab.rows('sup_feedback'));
  lab.answers = [{ gives: APPROVE }]; r = lab.run('SUP5_MAIN_01', 'Each working morning', {}); check('SUP-5: once we are live, the customer is asked, and only once', mails(r).length === 1 && mails(lab.run('SUP5_MAIN_01', 'Each working morning', {})).length === 0, lab.rows('sup_feedback'));
  // MKT-2: nothing was posted, so the post must still go out.
  const post = { record_key: 'P1', channel: 'linkedin', text: 'How we pack your order.', media_url: '', status: 'approved', approved_by: 'Satvik', plan_date: '2027-04-05', test_fail: '' };
  lab = new Lab({ now: '2027-04-05T09:45:00+05:30', settings: dry, standins: { 'CORE_SUB_69/Post on LinkedIn': [{ gives: { id: 'urn:li:share:1' } }] } }).seed('mkt_posts', [post]); r = lab.run('MKT2_MAIN_01', 'Every 15 minutes', {});
  check('MKT-2: a test run leaves the post as approved', lab.rows('mkt_posts')[0].status === 'approved', lab.rows('mkt_posts')[0]);
  lab.settings.dry_run = false; r = lab.run('MKT2_MAIN_01', 'Every 15 minutes', {}); check('MKT-2: once we are live, the post goes out and is marked', lab.rows('mkt_posts')[0].status === 'posted' && lab.rows('mkt_posts')[0].channel_post_id === 'urn:li:share:1', lab.rows('mkt_posts')[0]);
  // FIN-2: the test link writes no file, so it must not tick the bills.
  const bill = { record_key: 'B1', supplier: 'Deccan', bill_no: '11', bill_date: '2027-03-01', total: '1000', status: 'draft', exported_at: '' };
  lab = new Lab({ now: '2027-03-15T09:00:00+05:30' }).seed('fin_bills', [bill]); r = lab.run('FIN2_MAIN_03', 'Test link', { body: { now: '2027-03-15T03:30:00.000Z' } });
  check('FIN-2: the test link gives the list, but ticks no bill', r.result.rows === 1 && !lab.rows('fin_bills')[0].exported_at, lab.rows('fin_bills')[0]);
  r = lab.run('FIN2_MAIN_03', 'Each Monday', {}); check('FIN-2: the Monday run writes the file and ticks the bill', r.world.events.some((e) => e.kind === 'file') && !!lab.rows('fin_bills')[0].exported_at, lab.rows('fin_bills')[0]);
  // Twin in SUP-3: a reminder that was only a test must go out once we are live.
  lab = new Lab({ now: '2027-03-07T11:00:00+05:30', settings: dry }).seed('sal_bookings', [{ record_key: 'B-3', name: 'Chitra', email: 'chitra@shop.example', service: 'Dental implant', start: '2027-03-08T05:30:00.000Z', end: '2027-03-08T06:15:00.000Z', status: 'booked', booked_at: '2027-03-01T05:51:00.000Z' }]);
  lab.run('SUP3_MAIN_01', 'Every 15 minutes', {}); lab.settings.dry_run = false; lab.now = '2027-03-07T11:15:00+05:30'; r = lab.run('SUP3_MAIN_01', 'Every 15 minutes', {}); check('SUP-3 (twin): a visit reminded only in a test run gets the real reminder', mails(r).length === 1, lab.rows('sal_bookings')[0]);
});

bug(13, 'MKT-2: an Instagram post counts as posted only when people can see it', () => {
  const post = { record_key: 'IG1', channel: 'instagram', text: 'Hand embroidered cushion covers from Lucknow.', media_url: 'https://cdn.example/a.jpg', status: 'approved', approved_by: 'Satvik', plan_date: '2027-04-05', test_fail: '' };
  const go = (prep, pub) => { const lab = new Lab({ now: '2027-04-05T12:58:00+05:30', settings: { social: { instagram_user_id: '178' } }, standins: { 'CORE_SUB_69/Prepare for Instagram': [{ gives: prep }], 'CORE_SUB_69/Show it on Instagram': [{ when: 'media_publish', gives: pub }] } }).seed('mkt_posts', [post]);
    const r = lab.run('MKT2_MAIN_01', 'Every 15 minutes', {}); return { r, row: lab.rows('mkt_posts')[0], calls: r.world.events.filter((e) => e.kind === 'standin' && /CORE_SUB_69/.test(e.at)).map((e) => e.at.split('/')[1]) }; };
  let x = go({ id: 'container-1' }, { id: 'media-9' });
  check('both calls are made: prepare, then show', x.calls.join() === 'Prepare for Instagram,Show it on Instagram', x.calls);
  check('the list keeps the number of the real post, not of the prepared one', x.row.status === 'posted' && x.row.channel_post_id === 'media-9', x.row);
  x = go({ id: 'container-1' }, { error: { message: 'Media ID is not available' } });
  check('showing it fails: the post is not marked as posted, and the owner hears why', x.row.status === 'failed' && team(x.r).some((p) => /not available/.test(p.text)), { row: x.row, team: team(x.r) });
  x = go({ id: 'container-1' }, { id: 'container-1' }); check('the second call is switched off, so it only hands on the first number: that never counts as posted', x.row.status === 'failed' && team(x.r).some((p) => /prepared but not shown/.test(p.text)), { row: x.row, team: team(x.r) });
  x = go({ error: { message: 'Invalid image' } }, { id: 'media-9' }); check('preparing fails: nothing is shown, and the owner hears why', x.row.status === 'failed' && x.calls.length === 1 && team(x.r).some((p) => /Invalid image/.test(p.text)), { row: x.row, calls: x.calls });
});

bug(15, 'One open approval does not hold up the rest', () => {
  // On n8n all approvals of a run go out at once (seen on 2.34.6). What did wait for the first answer is the run's own work: it must be done before the first question goes out.
  const before = (r, isWork, what) => { const ev = r.world.events; const ask = ev.findIndex((e) => e.kind === 'post' && e.to === 'owner-chat'); const work = ev.findIndex(isWork); check(what, ask >= 0 && work >= 0 && work < ask, { first_question: ask, work }); };
  const saved = (table, key, o) => (e) => e.kind === 'row_updated' && e.table === table && e.record_key === key && Object.entries(o).every(([k, v]) => e.changed[k] === v);
  const lead = (k, o) => Object.assign({ record_key: k, name: 'Lead ' + k, email: k.toLowerCase() + '@shop.example', status: 'new', service_interest: 'Dental implant', first_contact_at: '2027-09-20T05:00:00.000Z', last_inbound_at: '2027-09-20T05:00:00.000Z' }, o);
  let lab = new Lab({ now: '2027-09-22T10:40:00+05:30' }).seed('sal_leads', [lead('A'), lead('B'), lead('C', { opted_out: 'yes' })]);
  let r = lab.run('SAL3_MAIN_01', 'Each working morning', {});
  check('SAL-3: both leads who are due get their question and their note in one run', cards(r).length === 2 && mails(r).length === 2, { cards: cards(r).length, mails: mails(r).length });
  before(r, saved('sal_leads', 'C', { status: 'opted_out' }), 'SAL-3: a lead who said stop is marked before the first question goes out');
  const visit = (k, name) => ({ record_key: k, name, email: k.toLowerCase() + '@shop.example', service: 'Dental implant', start: '2027-03-08T05:30:00.000Z', end: '2027-03-08T06:15:00.000Z', status: 'booked', booked_at: '2027-03-01T05:51:00.000Z' });
  lab = new Lab({ now: '2027-03-07T11:00:00+05:30', answers: [{ when: 'Asha', gives: NOBODY }, { gives: APPROVE }] }).seed('sal_bookings', [visit('V1', 'Asha Rao'), visit('V2', 'Ravi Kale'), visit('V3', 'Meera Shah')]);
  r = lab.run('SUP3_MAIN_01', 'Every 15 minutes', {});
  check('SUP-3: nobody answers for one visit, and the two others still get their reminder', mails(r).map((m) => m.to).join() === 'v2@shop.example,v3@shop.example', mails(r).map((m) => m.to));
  const inv = (k, o) => Object.assign({ record_key: k, invoice_no: k, customer_name: 'Cust ' + k, customer_email: k.toLowerCase() + '@shop.example', amount: '11800', paid_amount: '0', currency: 'INR', issue_date: '2027-04-15', due_date: '2027-05-01', status: 'open' }, o);
  lab = new Lab({ now: '2027-05-04T10:10:00+05:30' }).seed('fin_invoices', [inv('I1'), inv('I2', { dispute: 'yes' })]);
  r = lab.run('FIN1_MAIN_01', 'Each working morning', {}); before(r, (e) => e.kind === 'post' && /Disputed/.test(e.text || ''), 'FIN-1 (twin): the owner hears about a dispute before the first question goes out');
  const req = (k, o) => Object.assign({ record_key: k, client_key: k, client_name: 'Client ' + k, client_email: k.toLowerCase() + '@shop.example', period: '2027-05', due_date: '2027-06-10', status: 'open', sent_at: '2027-06-01T05:00:00.000Z', reminder_count: '0', upload_link: 'https://n8n.example.com/form/x' }, o);
  lab = new Lab({ now: '2027-06-09T10:55:00+05:30' }).seed('fin_doc_requests', [req('R1')]).seed('fin_doc_items', [{ record_key: 'R1-a', request_key: 'R1', item: 'bank', label: 'Bank statement', status: 'missing' }]);
  r = lab.run('FIN3_MAIN_03', 'Each working morning', {}); before(r, (e) => e.kind === 'post' && /near the deadline/.test(e.text || ''), 'FIN-3 (twin): the accountant hears about papers close to the last day before the first question goes out');
  const file = (k, o) => Object.assign({ record_key: k, name: 'Cust ' + k, email: k.toLowerCase() + '@shop.example', service: 'Website build', status: 'waiting_intake', welcome_sent_at: '2027-03-01T05:00:00.000Z', reminder_count: '0', intake_link: 'https://n8n.example.com/form/x', received: '{}' }, o);
  lab = new Lab({ now: '2027-03-15T10:30:00+05:30' }).seed('ops_onboarding', [file('O1', { welcome_sent_at: '2027-03-11T05:00:00.000Z' }), file('O2', { reminder_count: '4', last_reminder_at: '2027-03-11T05:00:00.000Z' })]);
  const trig = ['OPS2_MAIN_01', 'OPS2_MAIN_02', 'OPS2_MAIN_03', 'OPS2_MAIN_04'].map((k) => [k, JSON.parse(wfText(k) || '[]').find((n) => /scheduleTrigger/.test(n.type))]).find((x) => x[1]);
  r = lab.run(trig[0], trig[1].name, {}); before(r, (e) => e.kind === 'post' && /after every reminder/.test(e.text || ''), 'OPS-2 (twin): the owner hears who used up all reminders before the first question goes out');
});

// ===================================================================================================================
const bad = results.filter((r) => !r.ok).length;
console.log(`\n${results.length - bad} of ${results.length} checks pass`);
if (opt('--json', '')) fs.writeFileSync(opt('--json', ''), JSON.stringify(results, null, 1));
process.exit(bad ? 1 : 0);
