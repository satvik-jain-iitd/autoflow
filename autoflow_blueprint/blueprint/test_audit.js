#!/usr/bin/env node
/**
 * test_audit.js - one group of checks per finding of the audit of 24 Dec 2026 (plugin n8n-operator 0.18.0, all workflows read
 * against their code). Each check runs whole built workflows, or one built step, the way a customer or the owner would meet them.
 * No n8n, no model, no network.
 *
 *   node blueprint/test_audit.js                       checks the built files of this repo
 *   node blueprint/test_audit.js --root <folder>       checks another build (used to show that each check fails before the fix)
 *   node blueprint/test_audit.js --only A7,A22         only these findings
 *   node blueprint/test_audit.js --json <file>         also writes the results as a list
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { World, clone, merge } = require('./reader/sim');

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const ROOT = path.resolve(opt('--root', path.join(__dirname, '..')));
const ONLY = opt('--only', '').split(',').filter(Boolean);
const { Lab, APPROVE, REJECT, NOBODY, cards, team, mails, pages, wfText, codeStep, step } = require('./reader/lab')(ROOT);
const COLUMNS = JSON.parse(fs.readFileSync(path.join(ROOT, 'install', 'datatables.json'), 'utf8'));
const WFS = new World(ROOT, { id: 'x', now: '2027-03-01T11:00:00+05:30' }, COLUMNS).wfs;

const results = []; let current = '';
function check(name, ok, got) { results.push({ finding: current, name, ok: !!ok }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${current}: ${name}${ok ? '' : '\n        got: ' + String(JSON.stringify(got) ?? got).slice(0, 600)}`); }
function finding(id, title, fn) { if (ONLY.length && !ONLY.includes(id)) return; current = id; console.log(`\n-- ${id}. ${title}`);
  try { fn(); } catch (e) { check('the run ends without an error', false, e.message); } }
const fails = (fn) => { try { fn(); return ''; } catch (e) { return e.message; } };

// The settings of a built MAIN with the ones of the demo business on top.
const settingsOf = (key, more) => merge(merge(JSON.parse(WFS[key].nodes.find((n) => n.name === 'Config').parameters.jsonOutput).settings, new Lab().settings), more || {});
/** Runs one SUB on its own. */
const sub = (key, ctx, { lab, main = 'SAL1_MAIN_01', settings, ...o } = {}) => { const l = lab || new Lab(o);
  return l.run(key, 'Start', Object.assign({ system: 'SAL-1', channel: 'form', test_mode: false, now: l.now, started_at: Date.parse(l.now), settings: settingsOf(main, settings) }, ctx)); };
const LONG = Array.from({ length: 120 }, (_, i) => `- line ${i + 1}: this row waits for a person <of the team> & it is a long one`).join('\n');

// ===================================================================================================================
// Core
// ===================================================================================================================
finding('A1', 'CORE SUB 56: a channel that nobody knows is a clear no, not a silent stop', () => {
  const r = sub('CORE_SUB_56', { outbound: { channel: 'pigeon', to: 'x', subject: '', text: 'Hello' } });
  check('the caller gets an answer: blocked, with the reason', (r.out.sent || {}).status === 'blocked' && /pigeon/.test(JSON.stringify(r.out.sent)), r.out.sent);
});
finding('A2', 'CORE SUB 56: a Telegram text with < and & is made safe', () => {
  const r = sub('CORE_SUB_56', { outbound: { channel: 'telegram', to: '12345', subject: '', text: 'Size < 10 & up' } });
  check('the text goes out with the signs escaped', r.posts.some((p) => /Size &lt; 10 &amp; up/.test(p.text)), r.posts);
});
finding('A4', 'A SUB that nobody waits for has an alarm of its own', () => {
  const callers = {}; for (const [k, w] of Object.entries(WFS)) for (const n of w.nodes) if (/executeWorkflow$/.test(n.type)) { const id = String((n.parameters.workflowId || {}).value || '').replace(/^@@WF:|@@$/g, ''); (callers[id] = callers[id] || []).push({ k, n }); }
  const asks = (k, seen = new Set()) => { if (k === 'CORE_SUB_55') return true; if (seen.has(k) || !WFS[k]) return false; seen.add(k); return WFS[k].nodes.some((n) => /executeWorkflow$/.test(n.type) && asks(String((n.parameters.workflowId || {}).value || '').replace(/^@@WF:|@@$/g, ''), seen)); };
  const parked = /^MKT[35]_/; const need = Object.entries(callers).filter(([id, l]) => WFS[id] && !parked.test(id) && l.some(({ k, n }) => !parked.test(k) && ((n.parameters.options || {}).waitForSubWorkflow !== undefined && (n.parameters.options || {}).waitForSubWorkflow !== true || (n.parameters.mode === 'each' && asks(id))))).map(([id]) => id);
  const without = need.filter((id) => !(WFS[id].settings || {}).errorWorkflow); check(`all ${need.length} of them name the alarm workflow`, need.length > 10 && without.length === 0, without);
});
finding('A5', 'CORE SUB 69: a public post is asked for once', () => {
  // Instagram is not in this list: a prepared post can be shown only once, so asking again is safe there, and needed while the picture is not ready.
  const posting = ['Post on Facebook', 'Post on LinkedIn', 'Post on Google'].map((n) => step('CORE_SUB_69', n)).filter(Boolean);
  check('no posting step tries a second time after a time-out', posting.length === 3 && posting.every((n) => !n.retryOnFail), posting.map((n) => [n.name, n.retryOnFail, n.maxTries]));
  check('each posting step gives up after a minute, not never', posting.every((n) => ((n.parameters.options || {}).timeout || 0) >= 30000), posting.map((n) => (n.parameters.options || {}).timeout));
});
finding('A6', 'A step that is switched off is never taken for done', () => {
  const alert = { kind: 'info', title: 'Test', text: 'Hello' };
  check('CORE 61, Slack step off: the run stops with a clear reason', /switched off/i.test(fails(() => sub('CORE_SUB_61', { alert }, { off: true, settings: { alert: { channel: 'slack', slack_channel: 'C1' } } }))), 'no such error');
  const book = { booking_request: { action: 'book', slot: { start: '2027-03-02T05:00:00.000Z', end: '2027-03-02T05:30:00.000Z' }, name: 'Asha' } };
  check('CORE 58, Google Calendar step off: nothing is called booked', /switched off/i.test(fails(() => sub('CORE_SUB_58', book, { off: true, settings: { calendar: { type: 'google', calendar_id: 'x' } } }))), 'no such error');
  const row = { store_request: { action: 'insert', table: 'leads', data: { record_key: 'L1', name: 'Asha' } } };
  check('CORE 63, Sheets step off: a row is not called saved', /switched off/i.test(fails(() => sub('CORE_SUB_63', row, { off: true, settings: { store: { type: 'google_sheets', google_sheet_id: 'x', tables: { leads: 'Leads' } } } }))), 'no such error');
});
finding('A7', 'CORE SUB 63: nothing to look for, or nothing to change, gives an answer', () => {
  let r = sub('CORE_SUB_63', { store_request: { action: 'find', table: 'leads', where: [{ field: 'email', value: '' }, { field: 'phone_digits', value: '' }] } });
  check('a find with only empty fields gives "no rows", so the caller goes on', Array.isArray((r.out.store_result || {}).rows) && r.out.store_result.rows.length === 0, r.out);
  check('a change to a row that is not there is an error, not a silent stop', /not (there|found|in)|no row/i.test(fails(() => sub('CORE_SUB_63', { store_request: { action: 'update', table: 'leads', data: { record_key: 'NOT-THERE', name: 'x' } } }))), 'no error');
});
finding('A8', 'CORE SUB 63: a list gives every row', () => {
  const rows = Array.from({ length: 700 }, (_, i) => ({ record_key: 'L' + i, name: 'Lead ' + i })); const lab = new Lab().seed('sal_leads', rows);
  const r = sub('CORE_SUB_63', { store_request: { action: 'list', table: 'leads' } }, { lab }); check('700 rows in the list: 700 come back, the newest too', r.out.store_result.rows.length === 700, r.out.store_result.rows.length);
});
finding('A9', 'CORE SUB 63, Supabase and Sheets: an empty field never finds a stranger', () => {
  const S = settingsOf('SAL1_MAIN_01'); const store = Object.assign({}, S.store || S.storage || {}, { type: 'supabase', supabase_url: 'https://db.example.com' });
  const ctx = { settings: Object.assign({}, S, { store, storage: store }), store_request: { action: 'find', table: 'leads', where: [{ field: 'email', value: '' }, { field: 'phone_digits', value: '9820012345' }] } };
  const lab = new Lab({ standins: { 'CORE_SUB_63/ALT: Call Supabase': [{ when: 'phone_digits', gives: [{ record_key: 'L7', phone_digits: '9820012345' }] }, { gives: [{ record_key: 'STRANGER', email: '' }] }] } });
  const r = lab.run('CORE_SUB_63', 'Start', Object.assign({ system: 'SAL-1', now: lab.now }, ctx)); const asked = r.world.events.filter((e) => e.kind === 'standin').length;
  check('it asks for the phone number, and not for "rows with an empty email"', JSON.stringify(r.out.store_result || {}).includes('L7') && !JSON.stringify(r.out).includes('STRANGER') && asked >= 1, r.out.store_result);
});
finding('A10', 'CORE SUB 61: a long message arrives in parts that Telegram takes', () => {
  const r = sub('CORE_SUB_61', { alert: { kind: 'info', title: 'Bank lines to check', text: LONG } }); const t = team(r);
  check('more than one message, each under 4,096 letters', t.length > 1 && t.every((p) => p.text.length <= 4096), t.map((p) => p.text.length));
  check('no line is lost', Array.from({ length: 120 }, (_, i) => `line ${i + 1}:`).every((x) => t.some((p) => p.text.includes(x))), 'a line is missing');
});
finding('A11', 'CORE SUB 66: two files with one name are two files', () => {
  const lab = new Lab(); const S = settingsOf('FIN2_MAIN_01');
  const w = lab.world(); const { runWorkflow } = require('./reader/sim'); const file = { fileName: 'scan.pdf', mimeType: 'application/pdf', data: '' };
  runWorkflow(w, 'CORE_SUB_66', 'Start', [{ json: { system: 'FIN-2', now: lab.now, settings: S, intake_request: { action: 'save', folder: 'FIN-2/2027-03' } }, binary: { a: clone(file), b: clone(file) } }], null);
  const paths = w.events.filter((e) => e.kind === 'file').map((e) => e.path); check('two files saved under two names', paths.length === 2 && paths[0] !== paths[1], paths);
});
finding('A12', 'CORE SUB 69: a post goes out whole, or not at all', () => {
  const S = settingsOf('MKT2_MAIN_01', { social: { linkedin_author: 'urn:li:organization:1' }, posting: { live: true } });
  check('LinkedIn hears the version it needs', /LinkedIn-Version/.test(JSON.stringify(step('CORE_SUB_69', 'Post on LinkedIn').parameters)), 'no version header');
  const r = sub('CORE_SUB_69', { post_request: { channel: 'linkedin', text: 'Hello', media_url: 'https://cdn.example.com/a.jpg', key: 'P1' }, settings: Object.assign({}, S, { kill_switch: true }) }, { off: true });
  check('with the stop switch on, nothing is posted from any caller', !r.world.events.some((e) => e.kind === 'standin'), r.world.events.filter((e) => e.kind === 'standin'));
});
finding('A13', 'CORE SUB 65: a trial run makes no real pay link', () => {
  const pay = { type: 'razorpay', provider: 'razorpay' }; const r = sub('CORE_SUB_65', { payment_request: { amount: '500', ref: 'Q-1', description: 'Advance', customer: { name: 'Asha', email: 'asha@example.com' } } }, { settings: { dry_run: true, payments: pay }, standins: { 'CORE_SUB_65/ALT: Ask Razorpay': [{ gives: { id: 'plink_1', short_url: 'https://rzp.io/i/real' } }] } });
  check('Razorpay is not asked when dry_run is on', !r.world.events.some((e) => e.kind === 'standin'), r.out.payment);
});
finding('A15', 'Lists of the callers have no hidden end', () => {
  const low = []; for (const [k, w] of Object.entries(WFS)) if (!/^MKT[35]_/.test(k)) for (const n of w.nodes) { const m = /action: 'list'[^}]*limit: (\d+)/.exec((n.parameters || {}).jsCode || ''); if (m && Number(m[1]) <= 5000 && !/staff|suppliers|services|brand/.test(m[0])) low.push(`${k} ${n.name} ${m[1]}`); }
  check('no list of customers, bills, quotes or orders stops at 5,000 rows', low.filter((x) => /5000$/.test(x)).length === 0, low);
});
finding('A16', 'WhatsApp: a voice message is not an empty message', () => {
  const wa = (m) => ({ entry: [{ changes: [{ value: { contacts: [{ profile: { name: 'Asha' } }], messages: [Object.assign({ from: '919820012345', id: 'w1', timestamp: '1772600000' }, m)] } }] }] });
  const read = (m) => codeStep('CORE_SUB_51', 'ALT: Read WhatsApp')([{ raw: wa(m) }])[0].json.message;
  check('it says what came: a voice message', read({ type: 'audio', audio: { id: 'a1' } }).not_text === 'a voice message', read({ type: 'audio', audio: { id: 'a1' } }));
  check('the words under a picture are read', read({ type: 'image', image: { caption: 'Can you fix this?' } }).text === 'Can you fix this?', read({ type: 'image', image: { caption: 'Can you fix this?' } }));
  check('a tap on a button is read', read({ type: 'interactive', interactive: { button_reply: { title: 'Yes, call me' } } }).text === 'Yes, call me', read({ type: 'interactive', interactive: { button_reply: { title: 'Yes, call me' } } }));
});
finding('Newsletter', 'The check for mail that a machine wrote fits the way n8n hands over the headers', () => {
  const mail = (headers) => codeStep('CORE_SUB_51', 'ALT: Read email')([{ raw: { from: 'Shop News <news@shop.example>', subject: 'March offers', text: 'Hello', headers } }])[0].json.message.is_auto_reply;
  check('"Precedence: bulk" counts, as n8n writes it', mail({ precedence: 'Precedence: bulk' }) === true, mail({ precedence: 'Precedence: bulk' }));
  check('"Auto-Submitted: auto-replied" counts too', mail({ 'auto-submitted': 'Auto-Submitted: auto-replied' }) === true, 0); check('a normal mail does not', mail({ 'mime-version': 'MIME-Version: 1.0' }) === false, 0);
});
finding('A25', 'A clock goes by the time of the business', () => {
  const clocks = Object.entries(WFS).filter(([, w]) => w.nodes.some((n) => /scheduleTrigger/.test(n.type))); const without = clocks.filter(([k, w]) => !/^MKT[35]_/.test(k) && !(w.settings || {}).timezone).map(([k]) => k);
  check(`all workflows with a clock name the time zone (${clocks.length} have a clock)`, without.length === 0, without);
});
finding('A21', 'CORE SUB 58: with Google Calendar, our own bookings count too', () => {
  const S = settingsOf('SAL2_MAIN_01', { calendar: { type: 'google', calendar_id: 'x' }, business: { timezone: 'Asia/Kolkata', hours: { open: 9, close: 19, days: [0, 1, 2, 3, 4, 5] } } });
  const c0 = codeStep('CORE_SUB_58', 'Read request')([{ settings: S, booking_request: { action: 'find_slots', now: '2027-03-01T04:00:00Z', duration_min: 30, min_notice_hours: 2, max_slots: 3, days_ahead: 7 } }])[0].json;
  const google = [{ id: 'g1', status: 'confirmed', start: { dateTime: '2027-03-01T06:00:00Z' }, end: { dateTime: '2027-03-01T06:30:00Z' } }]; const own = [{ store_result: { rows: [{ record_key: 'B1', status: 'booked', start: '2027-03-01T06:30:00.000Z', end: '2027-03-01T07:00:00.000Z' }] } }];
  const out = codeStep('CORE_SUB_58', 'Find times or book')(google, { 'Read request': [c0], 'MAIN: Use the bookings list': own })[0].json; const free = (out.slots || []).map((x) => x.start);
  check('a time in our own list and a time in Google are both taken', free[0] === '2027-03-01T07:00:00.000Z', free);
  const day = codeStep('CORE_SUB_58', 'Find times or book')([{ id: 'g2', status: 'confirmed', start: { date: '2027-03-01' }, end: { date: '2027-03-02' } }], { 'Read request': [c0], 'MAIN: Use the bookings list': [{ store_result: { rows: [] } }] })[0].json;
  check('a whole day off in Google is a day off', (day.slots || []).length > 0 && !day.slots.some((x) => x.start < '2027-03-01T18:30:00.000Z'), (day.slots || []).map((x) => x.start));
});
finding('Rule 95.13', 'Only the workflows that need a SUB may call it', () => {
  const open = Object.entries(WFS).filter(([k, w]) => /_SUB_/.test(k) && !/^MKT[35]_/.test(k) && (w.settings || {}).callerPolicy !== 'workflowsFromAList').map(([k]) => k);
  const called = new Set(Object.values(WFS).flatMap((w) => w.nodes.map((n) => String((((n.parameters || {}).workflowId) || {}).value || '').replace(/^@@WF:|@@$/g, ''))));
  check('every SUB in use has its list, but for the one that the model test calls too', open.filter((k) => called.has(k)).join() === 'CORE_SUB_50', open);
});

// ===================================================================================================================
// Sales
// ===================================================================================================================
finding('SAL-1 again', 'A second message about the price keeps the price rule', () => {
  const plan = (text) => { const S = settingsOf('SAL1_MAIN_01'); const names = WFS.SAL1_SUB_10.nodes.filter((n) => /draft_request/.test((n.parameters || {}).jsCode || '') && /force_approval/.test(n.parameters.jsCode)).map((n) => n.name);
    return codeStep('SAL1_SUB_10', names[0])([{ settings: S, message: { text, subject: '', sender: { name: 'Asha' }, channel: 'email' }, classification: { intent: 'follow_up', urgency: 'high', missing_fields: [] } }])[0].json.draft_request; };
  let d = plan('Hi again, how much is it for a 3 BHK?'); check('price: the fixed words are used, and a person must say yes', d.risk === 'price' && d.template_only === true && d.force_approval === true, d);
  d = plan('Kitna kharcha aayega?'); check('in Hinglish too', d.risk === 'price', d); d = plan('Should I take the tablet before I come?'); check('advice: the same', d.risk === 'advice' && d.force_approval === true, d);
  d = plan('Any news about my visit?'); check('another second message goes the normal way', d.risk === '' && d.template_only === false && d.force_approval === false, d);
});
finding('A17', 'A link answers with a page, also when the stop switch is on', () => {
  for (const [key, node] of [['SAL2_MAIN_02', 'Lead clicks a time'], ['SAL4_MAIN_03', null], ['SUP3_MAIN_02', null]]) { const hook = node || WFS[key].nodes.find((n) => /webhook$/.test(n.type) && !/^Test/.test(n.name)).name;
    const lab = new Lab({ settings: { kill_switch: true } }); const r = lab.run(key, hook, { query: { t: 'abc' }, body: {} }); check(`${key}: the person sees a page`, pages(r).some((p) => /<html/.test(p.text) && /(call us|online right now)/i.test(p.text)), pages(r)); }
});
const pickLab = () => { const lab = new Lab({ now: '2027-03-01T09:30:00+05:30' }); const a = lab.run('SAL2_MAIN_01', 'Owner form: offer times', { Name: 'Asha Shah', Email: 'asha@shop.example', Phone: '', Service: 'Teeth cleaning' });
  return { lab, token: (mails(a)[0].text.match(/\?t=([a-f0-9]+)/) || [])[1] }; };
finding('A19', 'SAL-2: opening the link books nothing, the button does', () => {
  const { lab, token } = pickLab(); let r = lab.run('SAL2_MAIN_02', 'Lead clicks a time', { query: { t: token }, body: {} });
  check('a mail scanner opens the link: nothing is booked, and nobody gets a mail', lab.rows('sal_bookings').filter((x) => x.status === 'booked').length === 0 && mails(r).length === 0, lab.rows('sal_bookings').map((x) => x.status));
  check('the page has a button', pages(r).some((p) => /<button/.test(p.text)), pages(r));
  r = lab.run('SAL2_MAIN_02', 'Lead clicks a time', { query: { t: token }, body: { go: 'yes' } }); check('the button books the time', lab.rows('sal_bookings').filter((x) => x.status === 'booked').length === 1, lab.rows('sal_bookings').map((x) => x.status));
});
finding('A18', 'SAL-2: the page does not wait for the yes on the confirmation', () => {
  const w = WFS.SAL2_SUB_11; const waits = w.nodes.filter((n) => /executeWorkflow$/.test(n.type) && /CORE_SUB_55/.test(JSON.stringify(n.parameters.workflowId))); check('SAL2 SUB 11 itself asks nobody', waits.length === 0, waits.map((n) => n.name));
  const { lab, token } = pickLab(); lab.answers = [{ gives: REJECT }]; const r = lab.run('SAL2_MAIN_02', 'Lead clicks a time', { query: { t: token }, body: { go: 'yes' } });
  check('the owner says no to the letter: the time stays booked, and the team is told that no letter went out', lab.rows('sal_bookings').some((x) => x.status === 'booked') && team(r).some((p) => /Asha/.test(p.text) && /(letter|confirmation|email)/i.test(p.text)), team(r));
  check('the page does not promise a mail that may never come', !pages(r).some((p) => /(email|mail) (is on its way|will come|has been sent)|you will get an email/i.test(p.text)), pages(r));
});
const PRICE = (o) => Object.assign({ record_key: 'WEB', name: 'Website build', unit: 'job', price: '25000', tax_rate: '18' }, o);
finding('A22', 'SAL-4: an empty price stops the quote', () => {
  const go = (price) => { const lab = new Lab().seed('sal_price_list', [PRICE({ price })]); const node = WFS.SAL4_MAIN_01.nodes.find((n) => /formTrigger$/.test(n.type)); return lab.run('SAL4_MAIN_01', 'Test link', { body: { name: 'Asha', email: 'asha@shop.example', service: 'Website build', items: [{ item: 'Website build', qty: 1 }], now: lab.now } }); };
  let r = go(''); check('no quote goes out, and the owner hears which price is missing', r.result.status === 'stopped' && mails(r).length === 0 && team(r).some((p) => /Website build/.test(p.text)), { result: r.result, team: team(r) });
  r = go('25000'); check('with a price, the quote is made', r.result.status === 'done', r.result);
});
finding('Dates', 'Papers carry the day of the business, also after midnight', () => {
  const lab = new Lab({ now: '2027-03-01T01:30:00+05:30' }).seed('sal_price_list', [PRICE()]); lab.run('SAL4_MAIN_01', 'Test link', { body: { name: 'Asha', email: 'asha@shop.example', service: 'Website build', items: [{ item: 'Website build', qty: 1 }], now: lab.now } });
  const q = lab.rows('sal_quotes')[0] || {}; const days = Number(settingsOf('SAL4_MAIN_01').quotes.validity_days || 15); const want = new Date(Date.UTC(2027, 2, 1 + days)).toISOString().slice(0, 10);
  check('SAL-4: half past one on 1 March in India is March, not February', q.valid_until === want && /^Q-2703-/.test(q.quote_no), [q.valid_until, q.quote_no]);
});

// ===================================================================================================================
// Support
// ===================================================================================================================
finding('SUP-4 refund', 'The money team hears about an approved refund', () => {
  const R = codeStep('SUP4_SUB_10', 'Read the decision')([{ settings: { dry_run: false }, test_mode: false, now: '2027-03-01T05:30:00.000Z', approval: { decision: 'approved', by: 'Meera' }, policy: { next: 'recommend', rec: 'return_refund', amount: 1499 }, outbound: { text: 'x' }, return_row: { record_key: 'RET-1', order_key: 'O-1', customer_email: 'priya@example.com', customer_name: 'Priya' } }])[0].json;
  check('a message is ready, with the order and the amount', !!R.alert && !R.alert.skip && /O-1/.test(R.alert.title + R.alert.text) && /1499/.test(R.alert.text), R.alert);
  check('and a step sends it', WFS.SUP4_SUB_10.nodes.some((n) => /CORE_SUB_61/.test(JSON.stringify((n.parameters || {}).workflowId || '')) && n.name === 'Tell the money team'), 'no such step');
});
const REVIEW = { body: { review_id: 'R-1', rating: 2, reviewer: 'Pia Das', text: 'Long wait.' } };
finding('A26', 'SUP-5: a reply with a yes that is not online is told to a person', () => {
  const go = (gives, loc) => new Lab({ settings: { feedback: { gbp_location: loc } }, standins: { 'SUP5_SUB_13/Post on Google': [{ gives }] } }).run('SUP5_MAIN_03', 'New review', clone(REVIEW));
  let r = go({ error: { message: 'Forbidden' } }, 'accounts/1/locations/2'); check('Google says no: the owner gets the words to post by hand', team(r).some((p) => /Google did not take/.test(p.text) && /Pia/.test(p.text)), team(r));
  r = go({}, ''); check('no Google page is set up: the same', team(r).some((p) => /post it yourself/.test(p.text)), team(r));
  r = go({ comment: 'ok' }, 'accounts/1/locations/2'); check('it is online: no message', !team(r).some((p) => /not online/.test(p.text)), team(r));
});
finding('A23', 'SUP-3: a reminder two days before the visit goes out when the settings ask for it', () => {
  const stages = [{ key: 'r48', hours: 48, latest_hours: 30, sent_field: 'reminder_24_sent_at', template: 'sup3_r24' }]; const lab = new Lab({ now: '2027-03-07T11:00:00+05:30', settings: { reminders: { stages } } });
  lab.seed('sal_bookings', [{ record_key: 'B-3', name: 'Chitra', email: 'chitra@shop.example', service: 'Dental implant', start: '2027-03-09T05:45:00.000Z', end: '2027-03-09T06:15:00.000Z', status: 'booked', booked_at: '2027-03-01T05:00:00.000Z' }]);
  let r = lab.run('SUP3_MAIN_01', 'Every 15 minutes', {}); check('48 hours and 15 minutes before: not yet', mails(r).length === 0, mails(r).length); lab.now = '2027-03-07T11:30:00+05:30'; r = lab.run('SUP3_MAIN_01', 'Every 15 minutes', {}); check('48 hours before: it goes out', mails(r).length === 1, mails(r).length);
});
finding('SUP-5 page', 'The customer sees a page after the rating', () => {
  const fb = { record_key: 'F1', token: 'tok1', customer_key: 'C1', name: 'Asha', email: 'asha@example.com', kind: 'visit', work_item: 'B1' }; const lab = new Lab().seed('sup_feedback', [fb]);
  const node = WFS.SUP5_MAIN_02.nodes.find((n) => /formTrigger$/.test(n.type)).name; let r = lab.run('SUP5_MAIN_02', node, { 'How did we do? (1 to 5)': '4', 'Anything to add?': '', token: 'tok1' }); check('a thank-you', pages(r).some((p) => /Thank you/.test(p.title)), pages(r));
  r = lab.run('SUP5_MAIN_02', node, { 'How did we do? (1 to 5)': '4', token: 'wrong' }); check('a wrong link says so', pages(r).some((p) => /link does not work/.test(p.title)), pages(r));
});

// ===================================================================================================================
// Finance
// ===================================================================================================================
const INV = (o) => Object.assign({ record_key: 'I1', invoice_no: 'INV-101', customer_key: 'C1', customer_name: 'Sunita Kumar', customer_email: 'sunita@example.com', amount: '11800', paid_amount: '0', currency: 'INR', issue_date: '2027-02-10', due_date: '2027-02-26', status: 'open', last_stage: '2', last_reminder_at: '2027-02-26T05:00:00.000Z' }, o);
finding('A27', 'FIN-1: an invoice with no email address is told to the owner', () => {
  const lab = new Lab().seed('fin_invoices', [INV({ customer_email: '' })]); const node = WFS.FIN1_MAIN_01.nodes.find((n) => /scheduleTrigger/.test(n.type)).name; const r = lab.run('FIN1_MAIN_01', node, {});
  check('the owner gets the number and the name', team(r).some((p) => /INV-101/.test(p.text) && /Sunita/.test(p.text)), team(r));
});
finding('A28', 'FIN-1: after a part payment, the pay link asks for the rest', () => {
  const lab = new Lab({ settings: { payments: { provider: 'upi', upi_id: 'shop@upi', payee_name: 'Shop' } } }).seed('fin_invoices', [INV({ status: 'part_paid', paid_amount: '5000', pay_link: 'upi://pay?pa=shop@upi&pn=Shop&am=11800.00&cu=INR&tn=INV-101' })]);
  const node = WFS.FIN1_MAIN_01.nodes.find((n) => /scheduleTrigger/.test(n.type)).name; const m = mails(lab.run('FIN1_MAIN_01', node, {}))[0] || { text: '' }; check('Rs 6,800 is left, and the link says 6800, not 11800', /am=6800/.test(m.text) && !/am=11800/.test(m.text), m.text.slice(0, 900));
});
finding('A24', 'After a late yes we look once more', () => {
  const lab = new Lab().seed('fin_invoices', [INV()]); const w0 = lab.world.bind(lab);
  // While the owner thinks, the customer pays: the list changes at the moment of the answer.
  lab.world = () => { const w = w0(); const s = w.standin.bind(w); w.standin = (k, n, q) => { const a = s(k, n, q); if (/CORE_SUB_55/.test(k)) w.table('fin_invoices').rows.forEach((x) => { x.status = 'paid'; x.paid_amount = '11800'; }); return a; }; return w; };
  const node = WFS.FIN1_MAIN_01.nodes.find((n) => /scheduleTrigger/.test(n.type)).name; const r = lab.run('FIN1_MAIN_01', node, {});
  check('FIN-1: the customer paid before the yes came: no reminder goes out', cards(r).length === 1 && mails(r).length === 0, mails(r).map((m) => m.subject));
});
finding('A29', 'FIN-3: a client that we cannot write to is told to the team', () => {
  const kinds = Object.keys(settingsOf('FIN3_MAIN_01').doc_chase.checklists); const c = (k, o) => Object.assign({ record_key: k, name: 'Client ' + k, email: k + '@firm.example', client_type: kinds[0], period_type: 'monthly', active: 'true' }, o);
  const lab = new Lab({ now: '2027-07-01T10:55:00+05:30' }).seed('fin_clients', [c('A'), c('B', { email: '' }), c('C', { client_type: 'circus' })]); const node = WFS.FIN3_MAIN_01.nodes.find((n) => /scheduleTrigger/.test(n.type)).name;
  const r = lab.run('FIN3_MAIN_01', node, {}); check('the good one gets a mail', mails(r).length === 1 && mails(r)[0].to === 'A@firm.example', mails(r).map((m) => m.to));
  check('the team hears about the other two', team(r).some((p) => /Client B/.test(p.text) && /Client C/.test(p.text)), team(r)); check('and they are not marked as asked', lab.rows('fin_doc_requests').length === 1, lab.rows('fin_doc_requests').map((x) => x.client_key));
});

// ===================================================================================================================
// Operations
// ===================================================================================================================
finding('A30', 'OPS-2: the owner hears about the project before the question about the call', () => {
  const at = WFS.OPS2_SUB_15.connections; const before = (a, b) => { let n = a; for (let i = 0; i < 20 && n; i++) { if (n === b) return true; n = ((((at[n] || {}).main || [])[0] || [])[0] || {}).node; } return false; };
  check('"Tell the owner" comes before "Offer times to call"', before('Tell the owner', 'Offer times to call'), Object.keys(at));
  check('and the customer\'s form does not wait for that yes', (step('OPS2_SUB_15', 'Offer times to call').parameters.options || {}).waitForSubWorkflow !== true, step('OPS2_SUB_15', 'Offer times to call').parameters.options);
});
const STOCK = (o) => Object.assign({ record_key: 'CUR-B', name: 'Blue curtain', on_hand: '5', reserved: '0', daily_sales: '0', lead_days: '1', safety_days: '0', min_order: '10', unit_cost: '100', supplier: 'Loom Co', supplier_email: 'loom@example.com' }, o);
const ORDER = (o) => Object.assign({ order_no: 'W-1', name: 'Asha', email: 'asha@shop.example', phone: '9820012345', address: '12, MG Road, Pune', pin: '411001', payment: 'prepaid', payment_status: 'paid', items: [{ sku: 'CUR-B', qty: 3, price: 500 }, { sku: 'CUR-B', qty: 3, price: 500 }] }, o);
finding('A31', 'OPS-3: the same item on two lines is counted together', () => {
  let lab = new Lab().seed('ops_stock', [STOCK()]); let r = lab.run('OPS3_MAIN_01', 'New order', { body: ORDER() }); check('3 and 3 with 5 on the shelf: on hold', r.result.status === 'on_hold', r.result);
  lab = new Lab().seed('ops_stock', [STOCK({ on_hand: '10' })]); r = lab.run('OPS3_MAIN_01', 'New order', { body: ORDER() }); check('with 10 on the shelf, 6 are put aside', r.result.status === 'placed' && lab.rows('ops_stock')[0].reserved === '6', lab.rows('ops_stock')[0]);
  r = lab.run('OPS3_MAIN_02', 'Shipped form', { 'Order number': 'W-1', Courier: 'BlueDart', 'Tracking link': 'https://t.example/1' }); check('when it leaves, 4 are left and none is put aside', lab.rows('ops_stock')[0].on_hand === '4' && lab.rows('ops_stock')[0].reserved === '0', lab.rows('ops_stock')[0]);
  check('the store room sees a page', pages(r).some((p) => /W-1 is marked as sent/.test(p.text)), pages(r)); r = lab.run('OPS3_MAIN_02', 'Shipped form', { 'Order number': 'W-9', Courier: 'BlueDart', 'Tracking link': 'x' }); check('a wrong number says so on the page', pages(r).some((p) => /no order with the number "W-9"/.test(p.text)), pages(r));
});
finding('A32', 'OPS-3: a question about buying more that nobody answered is asked again', () => {
  const lab = new Lab({ answers: [{ gives: NOBODY }] }).seed('ops_stock', [STOCK({ on_hand: '20', daily_sales: '10', lead_days: '2' })]); const one = (n) => ORDER({ order_no: n, items: [{ sku: 'CUR-B', qty: 1, price: 500 }] });
  let r = lab.run('OPS3_MAIN_01', 'New order', { body: one('W-1') }); check('nobody answers: the team hears that nothing was ordered', team(r).some((p) => /No answer about buying more/.test(p.text)), team(r));
  lab.answers = [{ gives: APPROVE }]; r = lab.run('OPS3_MAIN_01', 'New order', { body: one('W-2') }); check('the next order asks again, and the yes is saved', cards(r).length === 1 && lab.rows('ops_purchase_orders').some((p) => p.status === 'approved'), lab.rows('ops_purchase_orders').map((p) => p.status));
  r = lab.run('OPS3_MAIN_01', 'New order', { body: one('W-3') }); check('after a yes it does not ask a third time', cards(r).length === 0, cards(r).length);
  r = lab.run('OPS3_MAIN_01', 'New order', { body: one('W-3') }); check('an order that came twice is called that, with no word about the hold form', team(r).some((p) => /came twice/.test(p.text)) && !team(r).some((p) => /Hold Decision/.test(p.text)), team(r));
});
const JOB = (o) => Object.assign({ record_key: 'J1', customer_name: 'Asha', customer_email: 'asha@shop.example', customer_phone: '9820012345', pin: '411001', address: 'MG Road', skill: 'ac_repair', minutes: '60', window_start: '10:00', window_end: '14:00', priority: '2', date: '2027-03-02', status: 'open' }, o);
const STAFF = { record_key: 'S1', name: 'Ravi', email: 'ravi@shop.example', phone: '9820011111', skills: 'ac_repair', home_pin: '411001', shift_start: '09:00', shift_end: '18:00', leave: '' };
const evening = (o, jobs) => { const lab = new Lab(Object.assign({ now: '2027-03-01T18:10:00+05:30' }, o)).seed('ops_jobs', jobs).seed('ops_staff', [STAFF]); return { lab, r: lab.run('OPS4_MAIN_01', 'Each evening', {}) }; };
finding('A33', 'OPS-4: a customer whose message did not go out is on a list for the planner', () => { const { r } = evening({}, [JOB(), JOB({ record_key: 'J2', customer_name: 'Vikram', customer_email: '', customer_phone: '' })]); check('the planner hears whom to call', team(r).some((p) => /did not go out/.test(p.text) && /Vikram/.test(p.text)), team(r)); });
finding('A34', 'OPS-4: a job that got a new day is planned', () => { const { lab } = evening({}, [JOB({ status: 'not_done' }), JOB({ record_key: 'J2', status: 'not_placed' }), JOB({ record_key: 'J3', status: 'done' })]); check('both are planned, a finished one is not', lab.rows('ops_jobs').map((j) => j.status).join() === 'scheduled,scheduled,done', lab.rows('ops_jobs').map((j) => j.status)); });
finding('A38', 'OPS-4: a plan that nobody answered is told to the planner', () => { let { r } = evening({ answers: [{ gives: NOBODY }] }, [JOB()]); check('the planner hears that the day has no plan', team(r).some((p) => /No plan yet for 2027-03-02/.test(p.text)), team(r)); r = evening({ answers: [{ gives: REJECT }] }, [JOB()]).r; check('after a clear no there is no extra message', !team(r).some((p) => /No plan yet/.test(p.text)), team(r)); });
finding('A35', 'OPS-5: the person is saved before anybody is asked', () => {
  const at = WFS.OPS5_SUB_10.connections; const before = (a, b) => { let n = a; for (let i = 0; i < 25 && n; i++) { if (n === b) return true; n = ((((at[n] || {}).main || [])[0] || [])[0] || {}).node; } return false; }; check('"Save the candidate" comes before "Ask the approver"', before('Save the candidate', 'Ask the approver'), 0);
  const cron = JSON.stringify(WFS.OPS5_MAIN_04.nodes.find((n) => /scheduleTrigger/.test(n.type)).parameters); check('the clean-up card comes in office hours, not at 2:25 am', /25 10 /.test(cron), cron);
});

// ===================================================================================================================
// Marketing
// ===================================================================================================================
const TALK = (o) => ({ body: Object.assign({ recording_key: 'REC-1', title: 'My talk', speaker: 'Meera', now: '2027-03-01T11:00:00+05:30' }, o) });
finding('A37', 'MKT-1: no posts, or no answer, is told to the owner', () => {
  const S = { content: { use_model: false } }; let r = new Lab({ settings: S }).run('MKT1_MAIN_01', 'Test link', TALK({ segments: [{ start: 0, end: 5, text: 'Hello and welcome.' }] })); check('a talk with no good line: the owner hears why there are no posts', team(r).some((p) => /No posts from "My talk"/.test(p.text)), team(r));
  const line = codeStep('MKT1_SUB_11', 'List what to save')([{ approval: { decision: 'timed_out' }, brand_check: {}, post_draft: { key: 'P1', channel: 'linkedin', text: 'x' }, rec: { key: 'R' }, moment: { title: 'Start small', quote: 'q', time: '0:10', n: 1, plan_date: '2027-03-02' }, now: '2027-03-01T05:30:00.000Z' }])[0].json;
  check('a post that nobody answered: the owner hears that it will not go out', !!line.alert && /Start small/.test(line.alert.text), line.alert);
});
finding('MKT-4 names', 'MKT-4: the words of one customer do not go to everybody', () => {
  const T = (o) => Object.assign({ topic: 'how_to', received_at: '2027-02-12T05:00:00.000Z', status: 'closed' }, o); const up = [{ record_key: 'U1', date: '2027-02-10', kind: 'launch', title: 'New linen', text: 'Out now.', link: '' }];
  const go = (tickets) => { const lab = new Lab({ now: '2027-03-01T09:10:00+05:30', settings: { newsletter: { check_links: false } } }).seed('mkt_updates', up).seed('sup_tickets', tickets); const node = WFS.MKT4_MAIN_01.nodes.find((n) => /scheduleTrigger/.test(n.type)).name; const r = lab.run('MKT4_MAIN_01', node, {}); return (lab.rows('mkt_newsletters')[0] || {}).draft || ''; };
  let d = go([T({ record_key: 'T1', person_key: 'P1', subject: 'Priya Shah order 4431 is late' })]); check('one customer wrote it: it stays out', d.includes('New linen') && !d.includes('Priya'), d);
  d = go([T({ record_key: 'T1', person_key: 'P1', subject: 'Do you deliver to Nashik?' }), T({ record_key: 'T2', person_key: 'P2', subject: 'do you deliver to nashik?' })]); check('two customers asked it: it is answered', /Nashik/.test(d), d);
});

// ===================================================================================================================
// The plugin's gate
// ===================================================================================================================
finding('Gate', 'The gate of the plugin passes, and it catches a table that is not true any more', () => {
  const { spawnSync } = require('child_process'); const os = require('os'); const run = (dir) => spawnSync('node', [path.join(__dirname, 'gate', 'gate_all.js'), '--dir', dir], { encoding: 'utf8' });
  let r = run(path.join(ROOT, 'workflows')); check('every workflow passes: shape, words and the table of tools', r.status === 0, (r.stdout || '').split('\n').slice(-2).join(' '));
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gate-')); const all = []; const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).forEach((e) => (e.isDirectory() ? walk(path.join(d, e.name)) : e.name.endsWith('.json') && all.push(path.join(d, e.name)))); walk(path.join(ROOT, 'workflows'));
  for (const f of all) { let text = fs.readFileSync(f, 'utf8'); if (path.basename(f) === 'SAL2_MAIN_01.json') { const w = JSON.parse(text); const note = w.nodes.find((n) => /BEFORE YOU START/.test((n.parameters || {}).content || '')); note.parameters.content = note.parameters.content.split('\n').filter((l) => !/\*\*Telegram\*\*/.test(l)).join('\n'); text = JSON.stringify(w); } fs.writeFileSync(path.join(tmp, path.basename(f)), text); }
  r = run(tmp); check('Telegram taken out of one table: that workflow fails', r.status === 1 && /FAIL {2}SAL2_MAIN_01/.test(r.stdout) && /Telegram/.test(r.stdout), (r.stdout || '').slice(-400));
  for (const f of all) fs.unlinkSync(path.join(tmp, path.basename(f))); fs.rmdirSync(tmp);
});

// ===================================================================================================================
const bad = results.filter((r) => !r.ok).length;
console.log(`\n${results.length - bad} of ${results.length} audit checks pass`);
if (opt('--json', '')) fs.writeFileSync(opt('--json', ''), JSON.stringify(results, null, 1));
process.exit(bad ? 1 : 0);
