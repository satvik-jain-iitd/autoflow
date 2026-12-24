#!/usr/bin/env node
/**
 * test_faults.js - the 29 faults found by reading all 150 workflows (24 Dec 2026), each as one small case on the built files.
 * Each check says what SHOULD happen. FAULT = the built files do not do it today. OK = they do.
 * No n8n, no model, no network.   node blueprint/test_faults.js [path to autoflow_blueprint] [only this id]   Exit 1 on any fault.
 */
'use strict';
const path = require('path'); const fs = require('fs');
const ROOT = path.resolve(process.argv[2] || path.join(__dirname, '..')); const ONLY = process.argv[3] || '';
const { World, runWorkflow, merge, clone } = require(path.join(ROOT, 'blueprint/reader/sim.js'));
const COLUMNS = JSON.parse(fs.readFileSync(path.join(ROOT, 'install/datatables.json'), 'utf8'));
const CASES = JSON.parse(fs.readFileSync(path.join(ROOT, 'blueprint/reader/cases.json'), 'utf8')).cases;
const YES = [{ gives: { Decision: 'Approve', 'Edited text (optional)': '', 'Note (optional)': '' } }];
const NOANSWER = [{ gives: {} }];
const BASE = { dry_run: false, send: { from_email: 'demo@example.com', blocked_domains: [] }, intake: { base_url: 'https://n8n.example.com' }, alert: { telegram_chat_id: 'demo-team-chat' }, approval: { telegram_chat_id: 'demo-owner-chat' } };
function world(now, seed, settings, standins) {
  const c = { id: 'confirm', now, seed: 7, settings: merge(clone(BASE), settings || {}), standins: Object.assign({ 'CORE_SUB_55/Wait for decision': YES, 'CORE_SUB_55/Wait again': NOANSWER }, standins || {}) };
  const w = new World(ROOT, c, COLUMNS); for (const [t, rows] of Object.entries(seed || {})) w.seed(t, rows); return w;
}
const run = (w, wf, node, item, now, binary) => { if (now) w.clock = Date.parse(now); return runWorkflow(w, wf, node, [binary ? { json: item, binary } : { json: item }]); };
const post = (body) => ({ headers: {}, params: {}, query: {}, body });
const rows = (w, t) => w.table('table:' + t).rows;
const posts = (w) => w.events.filter(e => e.kind === 'post');
const caseOf = (id) => clone(CASES.find(c => c.id === id));
const results = [];
function check(id, should, fn) { if (ONLY && ONLY !== id) return; let r; try { r = fn(); } catch (e) { r = { ok: null, saw: 'could not run: ' + e.message }; }
  results.push({ id, should, ok: r.ok, saw: r.saw }); console.log(`${r.ok === null ? '????? ' : r.ok ? 'OK    ' : 'FAULT '} ${id}  should: ${should}\n        saw: ${r.saw}`); }
const order = (k, email, at, items, extra) => Object.assign({ record_key: k, customer_email: email, customer_name: 'Priya', status: 'delivered', placed_at: at, delivered_at: at, items: JSON.stringify(items), total: '1899', updated_at: at }, extra || {});
const LAMP = [{ name: 'Ceramic table lamp', category: 'lighting', price: 1899, qty: 1 }];

// ---- Core and Sales
const AI = (intent) => ({ 'CORE_SUB_50/ALT: Ask AI with key': [
  { when: 'You sort incoming messages', gives: { model: 'stand-in', choices: [{ message: { content: JSON.stringify({ intent, urgency: 'normal', service: '', details: {}, language: 'en', confidence: 0.9, reason: 'demo' }) } }], usage: {} } },
  { gives: { model: 'stand-in', choices: [{ message: { content: '{"sentences": ["We have your message.", "We will come back to you soon."]}' } }], usage: {} } }] });
const mail = (name, email, subject, text, headers) => ({ from: { value: [{ address: email, name }], text: `${name} <${email}>` }, subject, text, date: '2027-03-01T04:30:00.000Z', messageId: `<${email}>`, headers: headers || {} });
const TRIG = (wf) => { const w = world('2027-03-01T10:00:00+05:30'); const n = w.wfs[wf].nodes.filter(x => /Trigger|webhook|emailReadImap/i.test(x.type)).map(x => x.name); return n; };
check('A', 'two mails that arrive together are both kept', () => {
  const w = world('2027-03-01T10:00:00+05:30', {}, {}, AI('new_enquiry')); const node = TRIG('SAL1_MAIN_02').find(n => !/Test/.test(n));
  runWorkflow(w, 'SAL1_MAIN_02', node, [mail('Asha', 'asha@example.com', 'New kitchen', 'I want a new kitchen in Pune.'), mail('Ravi', 'ravi@example.com', 'Office', 'We need our office designed in Mumbai.')].map(json => ({ json })));
  return { ok: rows(w, 'sal_leads').length === 2, saw: `mails in 2, people saved ${rows(w, 'sal_leads').length} (${rows(w, 'sal_leads').map(r => r.name).join(', ')})` }; });
check('C', 'a time that is already booked is not offered, however long the bookings list is', () => {
  const old = Array.from({ length: 500 }, (_, i) => ({ record_key: 'OLD' + i, status: 'booked', service: 'x', start: '2026-01-01T05:00:00.000Z', end: '2026-01-01T05:30:00.000Z' }));
  const ask = (seed) => { const w = world('2027-03-01T10:00:00+05:30', { sal_bookings: seed }); const cfg = JSON.parse(w.wfs.SAL2_MAIN_01.nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings; const B = cfg.booking || {};
    const o = runWorkflow(w, 'CORE_SUB_58', null, [{ json: { settings: cfg, now: '2027-03-01T04:30:00.000Z', test_mode: false, booking_request: { action: 'find_slots', duration_min: 30, buffer_min: 0, max_per_day: 20, days_ahead: 3, min_notice_hours: 1, max_slots: 3, now: '2027-03-01T04:30:00.000Z' } } }]); return (o.run.output[0].slots || (o.run.output[0].booking || {}).slots || []); };
  const first = ask([])[0]; const taken = { record_key: 'NEW', status: 'booked', service: 'x', start: first.start, end: first.end }; const short = ask([taken])[0]; const long = ask(old.concat([taken]))[0];
  return { ok: long.start !== first.start, saw: `${first.start} is booked. With 1 row in the list the first free time is ${short.start}; with 501 rows it is ${long.start}` }; });
check('D', 'no visit is offered on a holiday of the business', () => {
  const w = world('2027-03-01T10:00:00+05:30'); const cfg = JSON.parse(w.wfs.SAL2_MAIN_01.nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings; cfg.business.holidays = ['2027-03-02'];
  const o = runWorkflow(w, 'CORE_SUB_58', null, [{ json: { settings: cfg, now: '2027-03-01T04:30:00.000Z', booking_request: { action: 'find_slots', duration_min: 30, buffer_min: 0, max_per_day: 20, days_ahead: 3, min_notice_hours: 20, max_slots: 3, now: '2027-03-01T04:30:00.000Z' } } }]);
  const sl = (o.run.output[0].slots || (o.run.output[0].booking || {}).slots || []).map(x => x.start); return { ok: !sl.some(x => x.startsWith('2027-03-02')), saw: `2 March is a holiday; offered ${sl.join(', ')}` }; });
const sal1 = (over, m, intent) => { const w = world('2027-03-01T10:00:00+05:30', {}, over, AI(intent || 'new_enquiry')); const o = run(w, 'SAL1_MAIN_01', TRIG('SAL1_MAIN_01').find(n => !/Test/.test(n)), { Name: 'Asha', Email: 'asha@example.com', Phone: '', Service: 'Not sure yet', Message: m, formMode: 'production' }); return { w, o }; };
check('E', '"we need SEO services" to a marketing agency is not dropped as spam', () => { const { w } = sal1({ business: { name: 'Bright Media', trade: 'marketing agency' } }, 'Hi, we run a clinic in Pune and we need SEO services so that we rank higher on Google. Can you help?');
  const l = rows(w, 'sal_leads')[0] || {}; return { ok: !/spam/.test(l.intent || '') && posts(w).length > 0, saw: `labelled "${l.intent || (w.runs.map(r => ((r.output[0] || {}).classification || {}).intent).filter(Boolean)[0])}", messages ${posts(w).length}` }; });
check('M', 'someone who wrote spam or asked for a job gets no sales follow-up', () => {
  const seen = []; for (const [kind, text] of [['spam', 'Congratulations! You have won a lottery. Click here to claim your prize.'], ['job seeker', 'I am looking for a job as a designer. My CV is attached.']]) {
    const { w } = sal1({}, text, kind === 'spam' ? 'spam' : 'other'); const label = w.runs.map(r => ((r.output[0] || {}).classification || {}).intent).filter(Boolean)[0]; const l = rows(w, 'sal_leads')[0]; const before = posts(w).length;
    for (const d of ['04', '05', '06', '08', '10', '12']) run(w, 'SAL3_MAIN_01', TRIG('SAL3_MAIN_01').find(n => !/Test/.test(n)), {}, `2027-03-${d}T11:00:00+05:30`);
    const p = posts(w).slice(before).filter(x => /asha@example\.com/.test(JSON.stringify(x))); seen.push(`${kind}: labelled ${label}, row "${(l || {}).status}", follow-ups made ${p.length}${p[0] ? ' ("' + p[0].text.replace(/\s+/g, ' ').slice(75, 200) + '...")' : ''}`); w._n = p.length; seen.n = (seen.n || 0) + p.length; }
  return { ok: !seen.n, saw: seen.join(' | ') }; });
check('N', 'when a new version of a quote is not approved, the old quote stays good', () => {
  const c = caseOf('sal4_quote'); const w = world(c.now, c.seed && typeof c.seed === 'object' ? c.seed : {}, typeof c.settings === 'string' ? {} : c.settings, Object.assign({}, c.standins, { 'CORE_SUB_55/Wait for decision': YES })); w.case.settings = merge(w.case.settings, BASE);
  const it = clone(c.start.items[0]); run(w, c.start.workflow, c.start.node, it, c.now); const q1 = clone(rows(w, 'sal_quotes')[0]); w.case.standins['CORE_SUB_55/Wait for decision'] = [{ gives: { Decision: 'Reject' } }];
  run(w, c.start.workflow, c.start.node, it, '2027-04-01T12:00:00+05:30'); const q = rows(w, 'sal_quotes'); return { ok: q[0].status === q1.status, saw: `first quote "${q1.status}", after a second one was rejected: ${q.map(x => (x.quote_no || x.record_key) + ' "' + x.status + '"').join(', ')}` }; });

// ---- Support
check('S1', 'a new question on an answered ticket gets a new reply-by time that is still ahead', () => {
  const w = world('2027-03-01T10:00:00+05:30'); const f = (m) => ({ Name: 'Arjun', Email: 'a@example.com', Phone: '', Message: m, formMode: 'production' });
  run(w, 'SUP2_MAIN_01', 'Support form', f('Where is my order? It has not come.'), '2027-03-01T10:00:00+05:30');
  const k = rows(w, 'sup_tickets')[0].record_key; run(w, 'SUP2_MAIN_03', 'Owner form: replied', { Ticket: k, 'Close it': 'No' }, '2027-03-01T12:00:00+05:30');
  run(w, 'SUP2_MAIN_01', 'Support form', f('Where is my order? Still nothing.'), '2027-03-04T10:00:00+05:30');
  const head = rows(w, 'sup_tickets').find(r => r.record_key === k); const last = posts(w).filter(p => /ticket|reply by/i.test(p.text || '')).pop() || {};
  run(w, 'SUP2_MAIN_02', 'Every 15 minutes', {}, '2027-03-07T10:00:00+05:30');
  const late = posts(w).filter(p => /MISSED/.test(p.text || '')).length;
  return { ok: Date.parse(head.reply_by) > Date.parse('2027-03-04T10:00:00+05:30') && late > 0, saw: `written again on 4 Mar 10:00; reply-by on the ticket ${head.reply_by}; answered mark ${head.first_reply_at ? 'still set' : 'cleared'}; mail says "${((last.text || JSON.stringify(rows(w,'sup_tickets')[1]||{})).match(/[^\n]*(reply|by)[^\n]*/i) || [''])[0].slice(0, 160)}"; three days later the clock gave ${late} late alert(s)` }; });
check('S2', 'a second refund request for an item already refunded is stopped or shown to a person as such', () => {
  const w = world('2027-03-20T14:00:00+05:30', { ops_orders: [order('KH1039', 's40@example.com', '2027-03-19T03:30:00.000Z', LAMP)] }); const f = { Name: 'Priya', Email: 's40@example.com', 'Order number': 'KH1039', 'What is wrong?': 'I do not need this lamp any more. I want a refund.', formMode: 'production' };
  run(w, 'SUP4_MAIN_01', 'Return form', f); run(w, 'SUP4_MAIN_01', 'Return form', f, '2027-03-21T14:00:00+05:30');
  const r = rows(w, 'fin_refund_requests'); return { ok: r.length < 2, saw: `${r.length} refund requests saved for one lamp: ${r.map(x => 'Rs ' + x.amount + ' on ' + x.order_key).join(', ')}` }; });
check('S3', 'a customer from two years ago is not asked how the order went', () => {
  const w = world('2027-03-01T11:25:00+05:30', { ops_orders: [order('KH0001', 'old@example.com', '2025-02-01T03:30:00.000Z', LAMP)] }); run(w, 'SUP5_MAIN_01', 'Each working morning', {});
  const r = rows(w, 'sup_feedback'); return { ok: r.length === 0, saw: `asked ${r.map(x => x.email + ' about an order of ' + x.completed_at.slice(0, 10)).join(', ') || 'nobody'}` }; });
for (const [id, text, want] of [['S4a', "I'm not sure I can come", 'not confirm'], ['S4b', 'Not ok for me', 'not confirm'], ['S4c', 'Yes, but where do I park?', 'person told']])
  check(id, `"${text}" -> ${want}`, () => { const w = world('2027-03-01T10:00:00+05:30', { sal_bookings: [{ record_key: 'B1', name: 'Asha', email: 'asha@example.com', service: 'Check-up', start: '2027-03-02T05:00:00.000Z', end: '2027-03-02T05:30:00.000Z', status: 'booked' }] });
    const o = run(w, 'SUP3_MAIN_02', 'Reply in words', post({ from: 'asha@example.com', text })); const res = o.run.output[0].result || {}; const told = posts(w).length;
    return { ok: want === 'not confirm' ? res.status !== 'confirmed' : told > 0, saw: `status ${res.status}, visit confirmed: ${!!rows(w, 'sal_bookings')[0].confirmed_at}, messages to the team: ${told}` }; });
check('S5', 'a ticket that the returns desk answered is not called missed', () => {
  const w = world('2027-03-20T14:00:00+05:30', { ops_orders: [order('KH1039', 's40@example.com', '2027-03-19T03:30:00.000Z', LAMP)] }, { triage: { handoff: { refund_or_return: 'SUP-4', status: 'SUP-1' } } });
  run(w, 'SUP2_MAIN_01', 'Support form', { Name: 'Priya', Email: 's40@example.com', Phone: '', Message: 'I want a refund for KH1039, I do not need it any more.', formMode: 'production' });
  const t = rows(w, 'sup_tickets')[0]; run(w, 'SUP2_MAIN_02', 'Every 15 minutes', {}, '2027-03-23T10:00:00+05:30');
  const late = posts(w).filter(p => /MISSED/.test(p.text || '')).length; return { ok: late === 0, saw: `returns saved ${rows(w, 'sup_returns').length} (${(rows(w, 'sup_returns')[0] || {}).status}), refund asked ${rows(w, 'fin_refund_requests').length}, ticket first reply: "${t.first_reply_at || ''}", late alerts ${late}` }; });
check('S6', 'a project whose next task date has passed goes to a person', () => {
  const w = world('2027-03-10T10:00:00+05:30', { ops_projects: [{ record_key: 'PR-1', customer_key: 'CU-a@example.com', name: 'Asha: Website build', status: 'open' }], ops_tasks: [{ record_key: 'T1', project_key: 'PR-1', title: 'First design', due_date: '2027-03-02', status: 'todo' }] });
  const o = run(w, 'SUP1_MAIN_01', 'Status ticket', post({ name: 'Asha', email: 'a@example.com', text: 'How is my website going?' })); const m = posts(w).find(p => p.by === 'email');
  const card = posts(w).map(p => p.text).join(' | ').match(/[^\n]*First design[^\n]*/); return { ok: o.run.output[0].result.action !== 'answer', saw: `on 10 Mar: ${o.run.output[0].result.action}; ${card ? card[0].trim() : (m || {}).text}` }; });
check('S7', "Google's own five star review gets a thank-you", () => {
  const w = world('2027-03-01T10:00:00+05:30'); run(w, 'SUP5_MAIN_03', 'New review', post({ reviewId: 'AbC1', reviewer: { displayName: 'Rohan Mehta' }, starRating: 'FIVE', comment: 'Great work!' }));
  const r = rows(w, 'sup_reviews')[0] || {}; return { ok: !/sorry/i.test(r.reply_draft || 'sorry'), saw: `saved rating ${r.rating}; reply: "${r.reply_draft}"` }; });
check('S8', 'an out-of-office mail gets no ticket and no thank-you', () => {
  const w = world('2027-03-01T10:00:00+05:30'); run(w, 'SUP2_MAIN_01', 'Forwarded message', post({ name: 'Raj', email: 'raj@example.com', subject: 'Automatic reply: Out of office', message: 'I am out of office until Monday. For billing questions write to accounts.' }));
  return { ok: rows(w, 'sup_tickets').filter(t => t.ticket_key).length === 0, saw: `tickets: ${rows(w, 'sup_tickets').map(t => t.topic + '/' + t.status + '/ack ' + t.ack_status).join(', ')}` }; });
check('S9', 'damage told on day 15 stays in time when the photo comes on day 16', () => {
  const c = caseOf('sup4_return'); const w = world('2027-03-20T14:00:00+05:30', { ops_orders: [order('KH1039', 's40@example.com', '2027-03-05T05:00:00.000Z', LAMP)] });
  run(w, 'SUP4_MAIN_01', 'Return form', { Name: 'Priya', Email: 's40@example.com', 'Order number': 'KH1039', 'What is wrong?': 'The lamp arrived broken. I want a refund.', formMode: 'production' });
  const r1 = clone(rows(w, 'sup_returns')[0]); run(w, 'SUP4_MAIN_02', 'Photo upload form', { token: r1.token, formMode: 'production' }, '2027-03-21T14:00:00+05:30', { Photos_0: { fileName: 'lamp.jpg', mimeType: 'image/jpeg', data: '' } });
  const r2 = rows(w, 'sup_returns')[0]; return { ok: r2.reason_code !== 'late_claim', saw: `first: ${r1.status}; after the photo: ${r2.status}, ${r2.reason_code}, "${r2.open_question}"` }; });

// ---- Finance
const FIN = (t) => { const w = world('2027-03-01T10:00:00+05:30', { fin_invoices: [{ record_key: 'I1', invoice_no: 'INV-1', customer_name: 'Asha', customer_email: 'a@example.com', amount: '1000', paid_amount: '0', due_date: '2027-02-20', status: 'open' }] });
  const o = run(w, 'FIN1_MAIN_02', 'Reply in words', post({ from: 'a@example.com', text: t })); return { res: o.run.output[0].result, inv: rows(w, 'fin_invoices')[0] }; };
for (const [id, t, want] of [['F1a', 'It will be paid on Friday', 'promised'], ['F1b', 'Please share your bank details, we will do NEFT on 5 March', 'promised'], ['F1c', 'We have not received the invoice copy, please send it', 'to_person'], ['F1d', 'We have not paid yet, sorry', 'to_person']])
  check(id, `"${t}" -> ${want}`, () => { const r = FIN(t); return { ok: r.res.status === want, saw: `${r.res.status}; the invoice is now "${r.inv.status}"` }; });
const billText = (extra) => `${extra.head || 'INVOICE'}\nSharma Traders\nGSTIN: 27AAPFU0939F1ZV\nInvoice No: ${extra.no || 'ST-101'}\nInvoice Date: ${extra.date || '10/02/2027'}\n1 Paper reams 10 boxes 1,000.00\nTaxable Value 1,000.00\nCGST 9% 90.00\nSGST 9% 90.00\nGrand Total 1,180.00\n${extra.foot || ''}`;
const bill = (w, text, now) => (w.case.standins['FIN2_SUB_10/Get the words'] = [{ gives: {} }], run(w, 'FIN2_MAIN_01', 'Test link', post({ files: [{ name: 'b.pdf', size: 1, mime: 'application/pdf', text }] }), now));
const SUPP = { fin_suppliers: [{ record_key: 'S1', name: 'Sharma Traders', gstin: '27AAPFU0939F1ZV', account: '5001 Office', terms_days: '30' }] };
for (const [id, extra] of [['F2a', { foot: 'As per your quotation no. Q-12' }], ['F2b', { foot: 'No credit note will be issued after 30 days.' }]])
  check(id, `an invoice with the line "${extra.foot}" is entered as a bill`, () => { const w = world('2027-03-01T10:00:00+05:30', SUPP); bill(w, billText(extra)); const b = rows(w, 'fin_bills')[0]; return { ok: ['draft', 'approved', 'needs_review'].includes(b.status), saw: `${b.status}: ${b.check_notes}` }; });
check('F3', 'bill no. 12 of the new tax year is not a duplicate of bill no. 12 of last year', () => {
  const w = world('2027-03-01T10:00:00+05:30', SUPP); bill(w, billText({ no: '12', date: '10/02/2027' })); bill(w, billText({ no: '12', date: '20/04/2027' }), '2027-05-01T10:00:00+05:30');
  const b = rows(w, 'fin_bills'); return { ok: b[1].status !== 'duplicate', saw: b.map(x => `${x.bill_no} of ${x.bill_date}: ${x.status}`).join(' | ') }; });
check('F4', 'a big bill that nobody answered is told to the team or asked again', () => {
  const w = world('2027-03-01T10:00:00+05:30', SUPP, { bills: { approval_limit: 500 } }, { 'CORE_SUB_55/Wait for decision': NOANSWER, 'FIN2_SUB_10/Get the words': [{ gives: { text: billText({}) } }] });
  run(w, 'FIN2_MAIN_01', 'Bill upload form', { formMode: 'production' }, null, { Files_0: { fileName: 'b.pdf', mimeType: 'application/pdf', data: '' } }); const b = rows(w, 'fin_bills')[0] || {}; const before = posts(w).length;
  run(w, 'FIN2_MAIN_03', 'Each Monday', {}, '2027-03-08T11:20:00+05:30'); const p = posts(w);
  return { ok: p.some(x => /Bill to check/.test(x.text)) || p.length > before, saw: `status "${b.status}"; cards sent while waiting ${before}; one week later the export and the team heard ${p.length - before} thing(s) about it` }; });
check('F6', 'a payment that FAILED at the gateway does not mark the invoice paid', () => {
  const w = world('2027-03-01T10:00:00+05:30', { fin_invoices: [{ record_key: 'I1', invoice_no: 'INV-2806', customer_name: 'Asha', customer_email: 'c19@example.com', amount: '47200', paid_amount: '0', due_date: '2027-02-20', status: 'open' }] });
  run(w, 'FIN4_MAIN_03', 'ALT: Gateway payment', post({ event: 'payment.failed', payload: { payment: { entity: { id: 'pay_X', amount: 4720000, currency: 'INR', status: 'failed', email: 'c19@example.com', description: 'Invoice payment', notes: { invoice_no: 'INV-2806' }, created_at: 1803900000 } } } }));
  const i = rows(w, 'fin_invoices')[0]; return { ok: i.status === 'open', saw: `invoice status "${i.status}", paid amount ${i.paid_amount} of ${i.amount}` }; });
check('F7', 'the same bank line can be settled only once', () => {
  const w = world('2027-03-01T10:00:00+05:30', { fin_invoices: [{ record_key: 'I1', invoice_no: 'INV-1', customer_name: 'Asha', customer_email: 'a@example.com', amount: '1000', paid_amount: '0', due_date: '2027-02-20', status: 'open' }], fin_payments: [{ record_key: 'PAY-1', date: '2027-02-28', amount: '400', narration: 'UPI ASHA', match_status: 'maybe', tds: '0', fee: '0' }] });
  const f = { 'Bank line': 'PAY-1', 'Invoice numbers (comma)': 'INV-1', 'Not a customer payment': '', 'Your name': 'Meera', formMode: 'production' };
  run(w, 'FIN4_MAIN_02', 'Person decides form', f); run(w, 'FIN4_MAIN_02', 'Person decides form', f); const i = rows(w, 'fin_invoices')[0];
  return { ok: Number(i.paid_amount) === 400, saw: `one payment of 400, form sent twice: paid amount ${i.paid_amount}, refs ${i.payment_refs}` }; });
check('F8', 'a statement that gives no payment lines is told to the owner', () => {
  const w = world('2027-03-01T10:00:00+05:30', {}, {}, { 'FIN4_SUB_10/Read CSV': [{ gives: [{ 'HDFC BANK Ltd.': 'Account No : 501', _1: '' }, { 'HDFC BANK Ltd.': 'Date', _1: 'Narration' }, { 'HDFC BANK Ltd.': '01/03/27', _1: 'NEFT ASHA INV-1' }] }] });
  const o = run(w, 'FIN4_MAIN_01', 'Statement upload form', { formMode: 'production' }, null, { Statement: { fileName: 's.csv', mimeType: 'text/csv', data: '' } });
  return { ok: posts(w).length > 0, saw: `result "${o.run.output[0].result.status}", lines ${o.run.output[0].result.lines}, messages ${posts(w).length}` }; });

check('F9', 'the date of a payment in an Excel statement is kept as a date', () => {
  const w = world('2027-03-06T10:00:00+05:30', { fin_invoices: [{ record_key: 'I1', invoice_no: 'INV-1', customer_name: 'Asha', customer_email: 'a@example.com', amount: '1000', paid_amount: '0', due_date: '2027-02-20', status: 'open' }] }, {}, { 'FIN4_SUB_10/Read Excel': [{ gives: [{ Date: 46451, Narration: 'NEFT INV-1', Deposit: 1000 }] }] }); // 46451 is what the real n8n 2.34.6 step gave for a cell that shows 05/03/2027
  run(w, 'FIN4_MAIN_01', 'Statement upload form', { formMode: 'production' }, null, { Statement: { fileName: 's.xlsx', mimeType: 'x', data: '' } }); const p = rows(w, 'fin_payments')[0] || {}; return { ok: p.date === '2027-03-05', saw: `the cell shows 05/03/2027; saved as "${p.date}", match "${p.match_status}"` }; });
check('F5', 'the client form does not invite photos that can never be read', () => {
  const c = caseOf('fin3_request'); const w = world(c.now, c.seed && typeof c.seed === 'object' ? c.seed : {}, c.settings, Object.assign({}, c.standins, { 'FIN3_SUB_12/Get the words': [{ gives: { error: 'Invalid PDF structure.' } }] })); w.case.settings = merge(w.case.settings, BASE); // the answer of the real n8n step for a .jpg
  for (const it of c.start.items) run(w, c.start.workflow, c.start.node, clone(it), c.now); const r = rows(w, 'fin_doc_requests')[0] || Object.values(w.tables).flat().find(x => x.token);
  const o = run(w, 'FIN3_MAIN_02', 'Client upload form', { token: r.token, formMode: 'production' }, null, { Files_0: { fileName: 'bank statement.jpg', mimeType: 'image/jpeg', data: '' } }); const f = o.run.output[0].result.files[0];
  const form = w.wfs.FIN3_MAIN_02.nodes.find(n => n.name === 'Client upload form').parameters.formFields.values[0].acceptFileTypes; return { ok: !/jpg/.test(form) || f.status !== 'flagged', saw: `the form takes ${form}; bank statement.jpg -> ${f.status}: ${f.reason}` }; });

// ---- Operations
const newCust = (svc) => ({ Name: 'Asha', Email: 'a@example.com', Service: svc, Owner: 'Meera', formMode: 'production' });
check('O1', 'a customer who buys a second service is onboarded for it too', () => {
  const w = world('2027-03-01T10:00:00+05:30'); run(w, 'OPS2_MAIN_01', 'Owner form: new customer', newCust('Website build')); const n = posts(w).length;
  const o = run(w, 'OPS2_MAIN_01', 'Owner form: new customer', newCust('Paid ads'), '2027-05-01T10:00:00+05:30'); return { ok: rows(w, 'ops_onboarding').length === 2, saw: `files: ${rows(w, 'ops_onboarding').map(r => r.service).join(', ')}; second try: "${o.run.output[0].result.status}", messages ${posts(w).length - n}` }; });
check('O2', 'a welcome that was not approved in time can be started again', () => {
  const w = world('2027-03-01T10:00:00+05:30', {}, {}, { 'CORE_SUB_55/Wait for decision': NOANSWER }); run(w, 'OPS2_MAIN_01', 'Owner form: new customer', newCust('Website build')); const s1 = rows(w, 'ops_onboarding')[0].status;
  w.case.standins['CORE_SUB_55/Wait for decision'] = YES; const o = run(w, 'OPS2_MAIN_01', 'Owner form: new customer', newCust('Website build'), '2027-03-02T10:00:00+05:30');
  run(w, 'OPS2_MAIN_04', 'Each working morning', {}, '2027-03-10T11:15:00+05:30'); const mails = posts(w).filter(p => p.by === 'email').length; return { ok: mails > 0, saw: `after no answer: "${s1}"; sent again next day: "${o.run.output[0].result.status}"; mails to the customer by 10 March: ${mails}` }; });
check('O3', 'while the owner thinks about a purchase, a second order cannot sell the same stock', () => {
  const c = caseOf('ops3_order'); const st = c.seed.ops_stock.map(s => s.record_key === 'CUR-B' ? Object.assign({}, s, { on_hand: '3' }) : s);
  const w = world('2027-03-01T12:20:00+05:30', { ops_stock: st }); const b = c.start.items[0].body; let inner = null; let atWait = null;
  const real = w.standin.bind(w); let first = true;
  w.standin = (k, n, r) => { if (k === 'CORE_SUB_55' && first) { first = false; atWait = { orders: rows(w, 'ops_orders').length, reserved: rows(w, 'ops_stock').find(x => x.record_key === 'CUR-B').reserved };
      inner = run(w, 'OPS3_MAIN_01', 'New order', post(Object.assign({}, b, { order_no: 'KH1008', email: 'other@example.com' }))); } return real(k, n, r); };
  run(w, 'OPS3_MAIN_01', 'New order', post(b)); const s = rows(w, 'ops_stock').find(x => x.record_key === 'CUR-B');
  return { ok: rows(w, 'ops_orders').filter(o => o.status === 'placed').length === 1, saw: `3 curtains on the shelf, two orders of 3. During the wait: ${atWait.orders} orders saved, ${atWait.reserved} reserved. At the end: ${rows(w, 'ops_orders').map(o => o.record_key + ' ' + o.status).join(', ')}; reserved ${s.reserved} of ${s.on_hand}` }; });
check('O7b', 'a job of a customer with no email and no phone does not stop the day sheets of the others', () => {
  const w = world('2027-03-01T18:10:00+05:30', { ops_jobs: [{ record_key: 'J1', date: '2027-03-02', customer_name: 'Asha', pin: '411001', skill: 'ac', minutes: '60', status: 'open', window_start: '10:00', window_end: '13:00' }], ops_staff: [{ record_key: 'P1', name: 'Ravi', email: 'r@example.com', skills: 'ac', shift_start: '09:00', shift_end: '18:00', home_pin: '411001' }] });
  run(w, 'OPS4_MAIN_01', 'Each evening', {}); const j = rows(w, 'ops_jobs')[0]; const m = posts(w).filter(p => p.by === 'email'); return { ok: j.status === 'scheduled' && m.length === 1, saw: `${j.status}; mails sent: ${m.map(x => x.to).join(', ')}` }; });
check('O7', 'a job with no time window gets a place in an empty day', () => {
  const w = world('2027-03-01T18:10:00+05:30', { ops_jobs: [{ record_key: 'J1', date: '2027-03-02', customer_name: 'Asha', customer_email: 'a@example.com', pin: '411001', skill: 'ac', minutes: '60', status: 'open', window_start: '', window_end: '' }], ops_staff: [{ record_key: 'P1', name: 'Ravi', email: 'r@example.com', skills: 'ac', shift_start: '09:00', shift_end: '18:00', home_pin: '411001' }] });
  run(w, 'OPS4_MAIN_01', 'Each evening', {}); const j = rows(w, 'ops_jobs')[0]; return { ok: j.status === 'scheduled', saw: `${j.status}: ${j.reason}` }; });
const apply = (w, role, cv, now) => { w.case.standins['OPS5_SUB_10/Get the words'] = [{ gives: { text: cv } }]; w.case.standins['CORE_SUB_50/ALT: Ask AI with key'] = [{ gives: { model: 'stand-in', choices: [{ message: { content: '{"points": []}' } }], usage: {} } }];
  return run(w, 'OPS5_MAIN_01', 'Application form', { Name: 'Aditi Jadhav', Email: 'c01@example.com', Phone: '', Role: role, Consent: ['I agree that my data is used for this hiring'], formMode: 'production' }, now, { CV_0: { fileName: 'cv.pdf', mimeType: 'application/pdf', data: '' } }); };
const CV = (y) => `Aditi Jadhav\nLocation: Pimpri, Pune\nSUMMARY\n${y}\nEXPERIENCE\n- Made monthly MIS sheets with lookups and summaries.\nCERTIFICATIONS\nCompleted a Tally ERP 9 course.\nNotice period: one month`;
check('O8', '"1 year of experience in payroll and 6 years of experience in accounts" is not under the 2 or 3 years asked', () => {
  const w = world('2027-03-01T10:10:00+05:30'); apply(w, 'Accountant', CV('1 year of experience in payroll and 6 years of experience in accounts.')); const c = rows(w, 'ops_candidates')[0]; return { ok: c.status !== 'not_a_fit', saw: `${c.status}: ${c.reason}` }; });
check('O11a', 'an applicant who types the role in small letters or with a word more is told or shown to a person', () => { const w = world('2027-03-01T10:10:00+05:30'); const o = apply(w, 'accountant', CV('6 years of experience in accounts.')); return { ok: rows(w, 'ops_candidates').length + posts(w).length > 0, saw: `result "${JSON.stringify(o.run.output[0].result || o.run.output[0].stop)}", rows ${rows(w, 'ops_candidates').length}, messages ${posts(w).length}` }; });
check('O11b', 'an applicant whose CV is a scan is told or shown to a person', () => { const w = world('2027-03-01T10:10:00+05:30'); const o = apply(w, 'Accountant', ''); return { ok: rows(w, 'ops_candidates').length + posts(w).length > 0, saw: `result "${JSON.stringify(o.run.output[0].result || o.run.output[0].stop)}", rows ${rows(w, 'ops_candidates').length}, messages ${posts(w).length}` }; });
check('O9', 'a mistyped key in the shortlist is told, and nobody gets a regret letter by mistake', () => {
  const w = world('2027-03-01T10:10:00+05:30'); apply(w, 'Accountant', CV('6 years of experience in accounts.')); const k = rows(w, 'ops_candidates')[0].record_key;
  run(w, 'OPS5_MAIN_03', 'Decision form', { Role: 'Accountant', Shortlist: k + 'x', formMode: 'production' }); const c = rows(w, 'ops_candidates')[0]; return { ok: c.decision !== 'regret', saw: `the owner typed "${k}x"; ${c.record_key} got "${c.decision}"` }; });
check('O10', 'a letter that nobody approved is still open the next day', () => {
  const w = world('2027-03-01T10:10:00+05:30'); apply(w, 'Accountant', CV('6 years of experience in accounts.')); const k = rows(w, 'ops_candidates')[0].record_key; w.case.standins['CORE_SUB_55/Wait for decision'] = NOANSWER;
  run(w, 'OPS5_MAIN_03', 'Decision form', { Role: 'Accountant', Shortlist: k, formMode: 'production' }); const c = rows(w, 'ops_candidates')[0]; return { ok: !c.decision, saw: `letter ${c.message_status}; decision saved: "${c.decision}", so the next run leaves this person out` }; });

// ---- Marketing
check('M3', 'a LinkedIn link stays in the newsletter (LinkedIn answers robots with 999)', () => {
  const w = world('2027-03-01T09:40:00+05:30', { mkt_posts: [{ record_key: 'P1', status: 'posted', posted_at: '2027-02-10T05:00:00.000Z', idea: 'five tips', text: 'Five tips for a small kitchen', url: 'https://www.linkedin.com/feed/update/urn:li:share:1' }] }, { newsletter: { owner_email: 'o@example.com' }, brand: { use_model: false } }, { 'MKT4_SUB_10/Open each link': [{ gives: { statusCode: 999 } }] });
  run(w, 'MKT4_MAIN_01', 'First of each month', {}); const m = posts(w).find(p => p.by === 'email') || {}; return { ok: /linkedin\.com/.test(m.text || '') && !/Broken links/.test(m.text), saw: ((m.text || 'no mail').match(/Broken links[^]*?linkedin[^\n]*/) || ['mail: ' + (m.text || '').slice(-420)])[0].replace(/\n/g, ' ') }; });
console.log(`\n${results.filter(r => r.ok === false).length} faults, ${results.filter(r => r.ok).length} fine, ${results.filter(r => r.ok === null).length} could not run`);
process.exit(results.some(r => !r.ok) ? 1 : 0);
