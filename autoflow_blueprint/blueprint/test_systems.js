#!/usr/bin/env node
// test_systems.js - runs the exact Code-node JavaScript of the pillar systems (SAL-2 onward) with stubbed n8n helpers.
// No n8n needed. Run after every build:   node blueprint/test_systems.js   (from autoflow_blueprint)
'use strict';
const fs = require('fs');
const path = require('path');

const WF = path.join(__dirname, '..', 'workflows');
const find = (key) => { for (const d of fs.readdirSync(WF)) { for (const sub of ['', 'main', 'alt']) {
  const p = path.join(WF, d, sub, key + '.json'); if (fs.existsSync(p)) return JSON.parse(fs.readFileSync(p, 'utf8')); } } throw new Error('no workflow ' + key); };
const code = (key, node) => { const n = find(key).nodes.find((x) => x.name === node); if (!n) throw new Error(key + ': no node ' + node); return n.parameters.jsCode; };
// run(js, inputItems, refs): refs = { 'Node name': [json, ...] } for $('Node name').first()/.all()
const run = (js, items, refs) => {
  const wrap = (arr) => arr.map((j) => ({ json: j }));
  const $input = { all: () => wrap(items), first: () => wrap(items)[0] };
  const $ = (n) => { const r = (refs || {})[n]; if (!r) throw new Error('no ref ' + n); return { first: () => ({ json: r[0] }), all: () => wrap(r), isExecuted: true }; };
  return new Function('$input', '$', js)($input, $).map((x) => x.json);
};
let failed = 0; let total = 0;
const check = (name, ok, got) => { total++; if (!ok) { failed++; console.log('FAIL  ' + name + '  got: ' + JSON.stringify(got).slice(0, 600)); } };
const BIZ = { name: 'BrightSmile Dental', timezone: 'Asia/Kolkata', hours: { open: 9, close: 19, days: [0, 1, 2, 3, 4, 5] } };

// ---------------- SAL-2
{
  const S = { business: BIZ, booking: { durations: { 'Dental implant': 45 }, default_duration_min: 30, buffer_min: 10, max_per_day: 8, days_ahead: 5, min_notice_hours: 3, slots_to_offer: 3, hold_hours: 48 } };
  let o = run(code('SAL2_SUB_10', 'Read lead'), [{ settings: S, now: '2027-03-01T04:00:00.000Z', raw: { Name: 'Asha Rao', Email: 'Asha@Example.com', Service: 'Dental implant' } }])[0];
  check('SAL-2 read lead: form labels, email lower-cased, service length 45', o.lead.email === 'asha@example.com' && o.booking_request.duration_min === 45 && o.booking_request.max_slots === 3 && !o.invalid, o);
  o = run(code('SAL2_SUB_10', 'Read lead'), [{ settings: S, now: '2027-03-01T04:00:00.000Z', raw: { name: 'No Mail' } }])[0];
  check('SAL-2 read lead: no email is invalid', o.invalid === 'no email', o.invalid);

  const CHECK = code('SAL2_SUB_11', 'Check offer');
  const row = { record_key: 'O-1-0', offer_key: 'O-1', status: 'offered', start: '2027-03-02T05:00:00.000Z', end: '2027-03-02T05:30:00.000Z', expires_at: '2027-03-03T04:00:00.000Z' };
  const chk = (r, now, tok) => run(CHECK, [{ settings: S, now, click_token: tok === undefined ? 'abc' : tok, store_result: { rows: r ? [r] : [] } }])[0];
  check('SAL-2 link: an open offer goes on to the slot check', chk(row, '2027-03-01T05:00:00.000Z').stop === '' && chk(row, '2027-03-01T05:00:00.000Z').booking_request.action === 'check', chk(row, '2027-03-01T05:00:00.000Z'));
  check('SAL-2 link: unknown token -> invalid', chk(null, '2027-03-01T05:00:00.000Z').stop === 'invalid', 0);
  check('SAL-2 link: empty token -> invalid', chk(row, '2027-03-01T05:00:00.000Z', '').stop === 'invalid', 0);
  check('SAL-2 link: after expires_at -> expired', chk(row, '2027-03-03T05:00:00.000Z').stop === 'expired', 0);
  check('SAL-2 link: a used link -> already_booked', chk(Object.assign({}, row, { status: 'booked' }), '2027-03-01T05:00:00.000Z').stop === 'already_booked', 0);
  check('SAL-2 link: an expired sibling -> expired', chk(Object.assign({}, row, { status: 'expired' }), '2027-03-01T05:00:00.000Z').stop === 'expired', 0);

  const WON = code('SAL2_SUB_11', 'Check who was first');
  const me = Object.assign({}, row, { status: 'booked', booked_at: '2027-03-01T05:00:00.000Z' });
  let wv = run(WON, [{ now: '2027-03-01T05:00:00.000Z', offer_row: me, store_result: { rows: [me] } }])[0];
  check('SAL-2 race: alone on the time -> keep it', wv.lost_race === false && wv.store_request.action === 'list', wv);
  wv = run(WON, [{ now: '2027-03-01T05:00:00.000Z', offer_row: me, store_result: { rows: [me, { record_key: 'O-9-1', start: '2027-03-02T05:15:00.000Z', end: '2027-03-02T05:45:00.000Z', status: 'booked', booked_at: '2027-03-01T04:59:00.000Z' }] } }])[0];
  check('SAL-2 race: an overlapping booking made earlier wins -> I lose', wv.lost_race === true, wv.lost_race);
  wv = run(WON, [{ now: '2027-03-01T05:00:00.000Z', offer_row: me, store_result: { rows: [me, { record_key: 'O-9-1', start: '2027-03-02T05:30:00.000Z', end: '2027-03-02T06:00:00.000Z', status: 'booked', booked_at: '2027-03-01T04:59:00.000Z' }] } }])[0];
  check('SAL-2 race: back-to-back is not a clash', wv.lost_race === false, wv.lost_race);

  const CLOSE = code('SAL2_SUB_11', 'Close the rest');
  let cl = run(CLOSE, [{ now: 'T', offer_row: me, store_result: { rows: [me, { record_key: 'O-1-1', status: 'offered' }, { record_key: 'O-1-2', status: 'offered' }] } }]);
  check('SAL-2 close: the two other offered times expire', cl.length === 2 && cl.every(x => x.store_request.data.status === 'expired'), cl.map(x => x.store_request));
  cl = run(CLOSE, [{ now: 'T', offer_row: Object.assign({}, me, { replaces_booking: 'B-OLD' }), store_result: { rows: [me] } }]);
  check('SAL-2 close: a rescheduled booking cancels the old one', cl.length === 1 && cl[0].store_request.data.record_key === 'B-OLD' && cl[0].store_request.data.status === 'cancelled', cl.map(x => x.store_request));
  cl = run(CLOSE, [{ now: 'T', offer_row: me, store_result: { rows: [me] } }]);
  check('SAL-2 close: nothing to close still gives one harmless item (no dead end)', cl.length === 1 && cl[0].store_request.action === 'find' && cl[0].store_request.where[0].value === '__none__', cl.map(x => x.store_request));
}

// ---------------- SAL-3
{
  const BZ = Object.assign({}, BIZ, { holidays: ['2027-08-15', '2027-10-02'] });
  const F = { days: [2, 5, 10, 21], max_touches: 4, max_per_run: 40, open_statuses: ['new', 'following_up'], topic_fallback: 'your enquiry' };
  const S = { business: BZ, followup: F, dry_run: true };
  const DAY = code('SAL3_SUB_10', 'Check the day');
  const day = (now) => run(DAY, [{ settings: S, now }])[0];
  check('SAL-3 day: Monday 10:40 India time is working time', day('2027-09-27T05:10:00.000Z').not_now === '', day('2027-09-27T05:10:00.000Z'));
  check('SAL-3 day: Sunday -> not now', day('2027-09-26T05:10:00.000Z').not_now === 'outside business hours', 0);
  check('SAL-3 day: a holiday (2 Oct, a Saturday) -> not now, holiday', day('2027-10-02T05:10:00.000Z').not_now === 'holiday', day('2027-10-02T05:10:00.000Z').not_now);
  check('SAL-3 day: 8 pm India time -> not now', day('2027-09-27T14:30:00.000Z').not_now === 'outside business hours', 0);

  const PREP = code('SAL3_SUB_10', 'Prepare leads');
  const leads = [
    { record_key: 'P1', name: 'Asha', email: 'asha@example.com', status: 'new', service_interest: 'Teeth cleaning', first_contact_at: '2027-09-20T05:00:00.000Z', last_inbound_at: '2027-09-20T05:00:00.000Z' },
    { record_key: 'P2', name: 'Ben', email: 'ben@example.com', status: 'new', service_interest: '', first_contact_at: '2027-09-20T05:00:00.000Z', last_inbound_at: '2027-09-21T06:00:00.000Z' },
    { record_key: 'P3', name: 'Cy', email: 'cy@example.com', status: 'customer', first_contact_at: '2027-09-20T05:00:00.000Z' },
    { record_key: 'P4', name: 'Dev', email: '', status: 'new', first_contact_at: '2027-09-20T05:00:00.000Z' },
    { record_key: 'P5', name: 'Eva', email: 'Eva@Example.com', status: 'following_up', followup_step: '1', followup_started_at: '2027-09-10T05:00:00.000Z', last_outbound_at: '2027-09-13T05:10:00.000Z', opted_out: 'TRUE' },
    { record_key: 'P6', name: 'Fay', email: 'fay@example.com', status: 'new', first_contact_at: '2027-09-20T05:00:00.000Z' },
    { record_key: 'P10', name: 'Gus', email: 'gus@example.com', status: 'new', followup_step: '0', followup_started_at: '2027-06-01T05:00:00.000Z', first_contact_at: '2027-05-30T05:00:00.000Z', last_inbound_at: '2027-09-19T05:00:00.000Z' } ];
  const prep = run(PREP, [{}], { 'Check the day': [{ settings: S, now: '2027-09-27T05:10:00.000Z' }], 'List leads': [{ store_result: { rows: leads } }],
    'List bookings': [{ store_result: { rows: [{ person_key: 'X', email: 'eva@example.com', status: 'booked' }] } }],
    'List enquiries': [{ store_result: { rows: [{ person_key: 'P2', service: 'Dental implant', received_at: '2027-09-21T06:00:00.000Z' }, { person_key: 'P2', service: 'Teeth whitening', received_at: '2027-09-20T05:00:00.000Z' }] } }] })[0];
  const it = Object.fromEntries(prep.due_request.items.map(x => [x.record_key, x]));
  check('SAL-3 prepare: customers and leads without email are left out', !it.P3 && !it.P4 && prep.skipped.not_open === 1 && prep.skipped.no_email === 1, prep.skipped);
  check('SAL-3 prepare: the topic comes from the lead, else its latest enquiry', it.P1._topic === 'Teeth cleaning' && it.P2._topic === 'Dental implant' && it.P2._named === true, [it.P1._topic, it.P2._topic]);
  check('SAL-3 prepare: no service anywhere -> the fallback words, marked not named', it.P6._topic === 'your enquiry' && it.P6._named === false, it.P6);
  check('SAL-3 prepare: step 0 anchor = their latest message', it.P2._anchor === '2027-09-21T06:00:00.000Z', it.P2._anchor);
  check('SAL-3 prepare: a restarted lead (step 0) ignores an old start date', it.P10._anchor === '2027-09-19T05:00:00.000Z', it.P10._anchor);
  check('SAL-3 prepare: after the first touch the anchor stays fixed', it.P5._anchor === '2027-09-10T05:00:00.000Z' && it.P5.followup_step === 1, it.P5);
  check('SAL-3 prepare: opted out (any case) and booked by email are flagged', it.P5._opted === 'yes' && it.P5._booked === 'yes' && it.P1._booked === 'no', it.P5);
  check('SAL-3 prepare: CORE 57 runs in calendar days with the stop rules', prep.due_request.mode === 'calendar_days' && prep.due_request.stop_if.length === 2 && prep.due_request.max_per_run === 40, prep.due_request);

  const PLAN = code('SAL3_SUB_10', 'Plan the run');
  const plan = run(PLAN, [{ skipped: {}, due: { today: '2027-09-27', due: [Object.assign({}, it.P1, { _attempt: 1, _final: false, _due_day: '2027-09-22' })],
    stopped: [{ record_key: 'P5', _why: 'opted out' }, { record_key: 'P7', _why: 'they replied' }, { record_key: 'P8', _why: 'no start date' }], escalate: [{ record_key: 'P9', _why: 'all attempts used' }], waiting: [], held: [] } }])[0];
  check('SAL-3 plan: each stop is saved with its status and reason', JSON.stringify(plan.stop_updates.map(u => [u.data.record_key, u.data.status, u.data.stop_reason])) === JSON.stringify([['P5', 'opted_out', 'opted out'], ['P7', 'replied', 'they replied'], ['P9', 'closed_no_reply', 'no reply']]), plan.stop_updates);
  check('SAL-3 plan: due leads carry only what SUB 11 needs', plan.due_leads.length === 1 && plan.due_leads[0]._topic === 'Teeth cleaning' && plan.due_leads[0].service_interest === undefined, plan.due_leads);

  const SAVE = code('SAL3_SUB_11', 'Save the step');
  const lead = { record_key: 'P1', name: 'Asha', email: 'asha@example.com', _topic: 'Teeth cleaning', _named: true, _anchor: '2027-09-20T05:00:00.000Z', _attempt: 1, _final: false, _due_day: '2027-09-22' };
  const save = (sent, decision, extra) => run(SAVE, [Object.assign({ settings: S, now: '2027-09-22T05:10:00.000Z', test_mode: true, lead, sent: { status: sent }, approval: { decision }, draft: { template_key: 'sal3_step1', text: 'x' } }, extra || {})])[0];
  let sv = save('dry_run', 'approved');
  check('SAL-3 save: a test-mode dry run moves the step and fixes the anchor', sv.store_request.action === 'update' && sv.store_request.data.followup_step === '1' && sv.store_request.data.followup_started_at === lead._anchor && sv.store_request.data.status === 'following_up' && sv.store_request.data.next_followup_at === '2027-09-25', sv.store_request);
  sv = save('dry_run', 'approved', { test_mode: false });
  check('SAL-3 save: a dry run outside test mode writes nothing', sv.store_request.action === 'find' && sv.result.outcome === 'waiting', sv.store_request);
  sv = save('cancelled', 'rejected');
  check('SAL-3 save: a person said no -> paused', sv.store_request.data.status === 'paused' && sv.result.outcome === 'paused', sv.store_request);
  sv = save('cancelled', 'no_answer');
  check('SAL-3 save: no answer -> nothing changes, due again next run', sv.store_request.action === 'find', sv.store_request);
  sv = save('sent', 'approved', { lead: Object.assign({}, lead, { _attempt: 4, _final: true }) });
  check('SAL-3 save: the closing note closes the lead', sv.store_request.data.status === 'closed_no_reply' && sv.store_request.data.stop_reason === 'no reply' && sv.result.outcome === 'closed', sv.store_request);
  const WRITE = code('SAL3_SUB_11', 'Write follow-up');
  let wr = run(WRITE, [{ _each: Object.assign({}, lead, { _attempt: 3 }) }])[0];
  check('SAL-3 write: step 3 uses its own template with the topic', wr.draft_request.template_key === 'sal3_step3' && wr.draft_request.fields.topic === 'Teeth cleaning', wr.draft_request);
  wr = run(WRITE, [{ _each: Object.assign({}, lead, { _attempt: 4, _final: true }) }])[0];
  check('SAL-3 write: the final step uses the closing note', wr.draft_request.template_key === 'sal3_close', wr.draft_request);
}

// ---------------- SUP-3
{
  const S = { business: Object.assign({}, BIZ, { holidays: [] }), booking: { place: 'BrightSmile Dental, FC Road, Pune' }, intake: { base_url: 'https://n8n.example.in' },
    reminders: { stages: [{ key: 'r24', hours: 24, latest_hours: 3, sent_field: 'reminder_24_sent_at', template: 'sup3_r24' }, { key: 'r2', hours: 2, latest_hours: 0.5, sent_field: 'reminder_2_sent_at', template: 'sup3_r2' }],
      same_day_for: ['Dental implant'], quiet: { start: 21, end: 8 }, prep_notes: { 'Dental implant': 'Bring your X-rays.' }, default_prep: 'Please come 10 minutes early.', answer_path: 'sup3-answer' } };
  const MEAN = code('SUP3_SUB_11', 'Find out the meaning');
  const visit = { record_key: 'B1', status: 'booked', email: 'asha@example.com', phone: '+91 98765 43210', start: '2027-03-03T05:30:00.000Z', end: '2027-03-03T06:00:00.000Z' };
  const mean = (text, from, rows, now) => run(MEAN, [{ settings: S, now: now || '2027-03-02T06:00:00.000Z', answer: { token: '', action: '', from: from || 'asha@example.com', text }, store_result: { rows: rows || [visit] } }])[0];
  const cases = [['Yes, I will be there', 'confirm'], ['ok see you tomorrow', 'confirm'], ['Haan ji, theek hai', 'confirm'], ['👍', 'confirm'],
    ['Please cancel my appointment', 'cancel'], ["Sorry I can't come tomorrow", 'cancel'], ['nahi aa paunga kal', 'cancel'],
    ['Can we reschedule to Friday?', 'change'], ["I can't make it, can we move it to next week?", 'change'], ['Need a different time please', 'change'],
    ['kisi aur din ho sakta hai?', 'change'], ['Is there parking near the clinic?', 'unclear'], ['Who is the doctor?', 'unclear'], ['No change needed, see you', 'confirm']];
  for (const [t, want] of cases) { const m = mean(t); check(`SUP-3 words: "${t}" -> ${want}`, m.meaning === want, m.meaning); }
  let m = mean('Yes. Is there parking?');
  check('SUP-3 words: a confirm with a question also flags the question', m.meaning === 'confirm' && m.question === true && m.next === 'confirm', m);
  m = mean('Is there parking?');
  check('SUP-3 words: unclear goes to a person', m.next === 'person' && m.answer_status === 'to_person', m);
  m = mean('yes', '9876543210');
  check('SUP-3 words: a reply from the phone number finds the visit', m.visit && m.visit.record_key === 'B1', m.visit);
  m = mean('yes', 'someone@example.com');
  check('SUP-3 words: no booked visit for this person -> a person', m.next === 'person' && !m.visit, m);
  m = mean('yes', 'asha@example.com', [visit, Object.assign({}, visit, { record_key: 'B0', start: '2027-03-02T09:00:00.000Z', end: '2027-03-02T09:30:00.000Z' })]);
  check('SUP-3 words: matched to the NEXT booked visit', m.visit.record_key === 'B0', m.visit);
  const link = (action, row, now) => run(MEAN, [{ settings: S, now: now || '2027-03-02T06:00:00.000Z', answer: { token: 'tok', action, from: '', text: '' }, store_result: { rows: row ? [row] : [] } }])[0];
  check('SUP-3 link: cancel link -> cancel', link('cancel', visit).next === 'cancel', link('cancel', visit));
  check('SUP-3 link: an unknown token -> invalid page', link('confirm', null).answer_status === 'invalid' && link('confirm', null).next === 'stop', 0);
  check('SUP-3 link: a made-up action -> a person', link('delete', visit).next === 'person', link('delete', visit).next);
  check('SUP-3 link: an already cancelled visit -> no change', link('confirm', Object.assign({}, visit, { status: 'cancelled' })).answer_status === 'already_cancelled', 0);
  check('SUP-3 link: a visit in the past -> no change', link('cancel', visit, '2027-03-04T06:00:00.000Z').answer_status === 'past', 0);

  const PREP = code('SUP3_SUB_10', 'Prepare reminders');
  const pr = run(PREP, [{ settings: S, now: '2027-03-02T06:00:00.000Z', store_result: { rows: [visit, Object.assign({}, visit, { record_key: 'B2', service: 'Dental implant' }),
    Object.assign({}, visit, { record_key: 'B3', start: '2027-03-05T05:30:00.000Z' }), Object.assign({}, visit, { record_key: 'B4', start: '2027-03-01T05:30:00.000Z' })] } }])[0];
  const ids = pr.due_request.items.map(x => x.record_key);
  check('SUP-3 prepare: only visits in the next 25 hours', ids.join(',') === 'B1,B2', ids);
  check('SUP-3 prepare: a service not in same_day_for gets no 2-hour reminder', pr.due_request.items[0].reminder_2_sent_at === 'not needed' && !pr.due_request.items[1].reminder_2_sent_at, pr.due_request.items);
  check('SUP-3 prepare: CORE 57 in hours-before mode, cancelled visits stopped', pr.due_request.mode === 'hours_before' && pr.due_request.stop_if[0].value === 'booked', pr.due_request);

  const WRITE = code('SUP3_SUB_13', 'Collect the facts');
  const each = Object.assign({}, visit, { name: 'Asha Rao', service: 'Dental implant', _stage: 'r24', _sent_field: 'reminder_24_sent_at' });
  let wr = run(WRITE, [{ settings: S, now: '2027-03-02T06:00:00.000Z', token: 'newtok', _each: each }])[0];
  const f = wr.draft_request.fields;
  check('SUP-3 write: 24-hour reminder says tomorrow, the time, the place and the prep note', wr.draft_request.template_key === 'sup3_r24' && f.day_word === 'tomorrow' && f.when === 'Wed 3 Mar, 11:00 am' && f.prep === 'Bring your X-rays.' && /FC Road/.test(f.place), f);
  check('SUP-3 write: three answer links with one token', f.confirm_link === 'https://n8n.example.in/webhook/sup3-answer?t=newtok&a=confirm' && f.cancel_link.endsWith('t=newtok&a=cancel'), f);
  check('SUP-3 write: marked as asked before the approval', wr.store_request.data.reminder_24_sent_at === 'asked 2027-03-02T06:00:00.000Z' && wr.store_request.data.answer_token === 'newtok', wr.store_request);
  wr = run(WRITE, [{ settings: S, now: '2027-03-03T03:45:00.000Z', token: 'newtok', _each: Object.assign({}, each, { answer_token: 'oldtok', _stage: 'r2', _sent_field: 'reminder_2_sent_at', service: 'Teeth cleaning' }) }])[0];
  check('SUP-3 write: 2-hour reminder keeps the first token, says today, default prep note', wr.draft_request.template_key === 'sup3_r2' && wr.draft_request.fields.day_word === 'today' && wr.draft_request.fields.change_link.includes('t=oldtok') && wr.draft_request.fields.prep === 'Please come 10 minutes early.' && wr.draft_request.fields.time === '11:00 am', wr.draft_request.fields);

  const SAVE = code('SUP3_SUB_13', 'Note what happened');
  const sv = (st, test, ap) => run(SAVE, [{ settings: S, now: 'NOW', test_mode: test, visit: each, sent: { status: st }, outbound: ap === 'rejected' ? { cancel_reason: 'not approved: rejected' } : {}, approval: { decision: ap || 'approved' }, draft: { text: 'x' }, ask_person: true }])[0];
  check('SUP-3 save: sent -> the time', sv('sent', false).store_request.data.reminder_24_sent_at === 'NOW', 0);
  check('SUP-3 save: test-mode dry run -> the time', sv('dry_run', true).store_request.data.reminder_24_sent_at === 'NOW', 0);
  check('SUP-3 save: a live dry run is marked, so the approver is not asked every 15 minutes', sv('dry_run', false).store_request.data.reminder_24_sent_at === 'dry run NOW', 0);
  check('SUP-3 save: rejected -> not sent, with the reason', sv('cancelled', false, 'rejected').store_request.data.reminder_24_sent_at === 'not sent: not approved: rejected', sv('cancelled', false, 'rejected').store_request.data);

  // Two steps: read the form and look for the visit, then write (only a visit that is in the list).
  const outcome = (raw, rows) => run(code('SUP3_SUB_12', 'Write the outcome'), [Object.assign(run(code('SUP3_SUB_12', 'Read the form'), [{ now: 'NOW', raw }])[0], { store_result: { rows } })])[0];
  let oc = outcome({ Booking: 'O-1-0', Outcome: 'No-show' }, [{ record_key: 'O-1-0' }]);
  check('SUP-3 outcome: the form saves no_show', oc.store_request.action === 'update' && oc.store_request.data.outcome === 'no_show', oc.store_request);
  oc = outcome({ Booking: 'O-1-0', Outcome: 'maybe' }, [{ record_key: 'O-1-0' }]);
  check('SUP-3 outcome: an unknown outcome writes nothing', oc.store_request.action === 'find', oc.store_request);
  oc = outcome({ Booking: 'O-9-9', Outcome: 'Attended' }, []);
  check('SUP-3 outcome: a visit that is not in the list writes nothing', oc.store_request.action === 'find' && oc.page.title === 'Nothing was saved', oc);
}

// ---------------- FIN-1
{
  const BZ = Object.assign({}, BIZ, { holidays: ['2027-10-02'] });
  const C = { days: [-5, 0, 3, 7, 15, 30], labels: ['-5', '0', '+3', '+7', '+15', '+30'], call_from_stage: 6, max_per_run: 60, currency: 'INR',
    msme_note: true, msme_from_stage: 4, udyam_no: 'UDYAM-MH-26-0001234', msme_text: '\n\nMSME note ({udyam_no}).' };
  const S = { business: BZ, chase: C, payments: { provider: 'upi', upi_id: '' }, dry_run: true };
  const PREP = code('FIN1_SUB_10', 'Leave out paid ones');
  const inv = (o) => Object.assign({ record_key: 'I1', invoice_no: 'INV-1', customer_name: 'Ravi Kumar', customer_email: 'ravi@example.com', amount: '11800', paid_amount: '', status: 'open', due_date: '2027-09-20', last_stage: '' }, o);
  const rows = [inv(), inv({ record_key: 'I2', paid_amount: '11800' }), inv({ record_key: 'I3', dispute: 'Yes' }), inv({ record_key: 'I4', promise_date: '2027-09-30' }),
    inv({ record_key: 'I5', promise_date: '2027-09-20' }), inv({ record_key: 'I6', customer_email: '' }), inv({ record_key: 'I7', paid_amount: '5000' })];
  const pr = run(PREP, [{}], { 'Check the day': [{ settings: S, now: '2027-09-27T05:20:00.000Z', today_local: '2027-09-27' }], 'List invoices': [{ store_result: { rows } }] })[0];
  const ids = pr.due_request.items.map(x => x.record_key).join(',');
  check('FIN-1 prepare: paid, disputed, promised (date not passed) and no-email invoices get no note', ids === 'I1,I5,I7', ids);
  check('FIN-1 prepare: their new status is planned (paid, disputed, with_owner)', JSON.stringify(pr.stops.map(x => [x.record_key, x.status])) === JSON.stringify([['I2', 'paid'], ['I3', 'disputed'], ['I6', 'with_owner']]), pr.stops);
  check('FIN-1 prepare: a promise pauses (not a stop)', pr.promised.join(',') === 'I4', pr.promised);
  check('FIN-1 prepare: CORE 57 from the due date, catching up to today', pr.due_request.anchor_field === 'due_date' && pr.due_request.catch_up === 'latest' && pr.due_request.days[0] === -5, pr.due_request);

  const PLAN = code('FIN1_SUB_11', 'Work out the balance');
  let pn = run(PLAN, [{ settings: S, _each: Object.assign(inv({ paid_amount: '1800', pay_link: '' }), { _attempt: 4 }) }])[0];
  check('FIN-1 plan: the balance is amount minus paid', pn.balance === 10000 && pn.payment_request.amount === 10000 && pn.stage_label === '+7' && pn.is_call === false, pn);
  pn = run(PLAN, [{ settings: S, _each: Object.assign(inv(), { _attempt: 6 }) }])[0];
  check('FIN-1 plan: stage 6 (+30) is a call', pn.is_call === true, pn.is_call);
  const WRITE = code('FIN1_SUB_11', 'Collect the facts');
  const wn = (stage, extra, pay) => run(WRITE, [Object.assign({ settings: S, now: '2027-09-27T05:20:00.000Z', stage, balance: 10000, payment: pay || { ok: false },
    invoice: inv(Object.assign({ customer_type: 'business', pdf_ref: '' }, extra || {})) })])[0].draft_request;
  let dr = wn(4);
  check('FIN-1 write: amount and date from the row, days overdue counted', dr.template_key === 'fin1_s4' && dr.fields.amount_due === '₹10,000.00' && dr.fields.due_date === '20 Sep 2027' && dr.fields.days_overdue === '7', dr.fields);
  check('FIN-1 write: no pay link -> the bank details line', /bank details/.test(dr.fields.pay_line) && dr.fields.invoice_line === '', dr.fields);
  check('FIN-1 write: the MSME line only for a business, from stage 4, when switched on', /UDYAM-MH-26-0001234/.test(dr.fields.msme_line) && wn(3).fields.msme_line === '' && wn(4, { customer_type: 'person' }).fields.msme_line === '', dr.fields.msme_line);
  dr = wn(2, { pdf_ref: 'https://files.example.com/INV-1.pdf' }, { ok: true, link: 'upi://pay?pa=x' });
  check('FIN-1 write: pay link and invoice link when there are', dr.fields.pay_line.includes('upi://pay?pa=x') && dr.fields.invoice_line.includes('INV-1.pdf'), dr.fields);
  const SAVE = code('FIN1_SUB_11', 'Note what happened');
  const sv = (st, dec, test) => run(SAVE, [{ now: 'NOW', test_mode: test, stage: 3, stage_label: '+3', balance: 10, invoice: inv(), sent: { status: st }, approval: { decision: dec }, payment: {}, draft: { text: 'x' }, draft_request: { fields: { amount_due: '₹10.00' } } }])[0];
  check('FIN-1 save: sent -> stage saved', sv('dry_run', 'approved', true).store_request.data.last_stage === '3', 0);
  check('FIN-1 save: no answer -> nothing changes', sv('cancelled', 'timed_out', true).store_request.action === 'find', 0);
  check('FIN-1 save: a person said no -> with the owner', sv('cancelled', 'rejected', true).store_request.data.status === 'with_owner', 0);

  const MEAN = code('FIN1_SUB_12', 'Read the meaning');
  const rr = (text, today) => run(MEAN, [{ now: 'NOW', today_local: today || '2027-09-27', reply: { from: 'ravi@example.com', text, invoice_no: '' },
    store_result: { rows: [inv(), inv({ record_key: 'I9', invoice_no: 'INV-9', due_date: '2027-08-01' })] } }])[0];
  const R1 = [['We have already paid this via NEFT, UTR 12345', 'paid', ''], ['The amount on the invoice is wrong', 'dispute', ''],
    ['We will pay on 5th October', 'promise', '2027-10-05'], ['Will transfer by Friday', 'promise', '2027-10-01'], ['payment kal kar denge', 'promise', '2027-09-28'],
    ['We will pay next week', 'promise', '2027-10-04'], ['Will pay soon', 'unclear', ''], ['Who is this?', 'unclear', ''], ['Will release the payment by 15/10', 'promise', '2027-10-15'],
    ['We never received the goods, so we will not pay', 'dispute', '']];
  for (const [t, m, d] of R1) { const x = rr(t); check(`FIN-1 reply: "${t}" -> ${m}${d ? ' ' + d : ''}`, x.meaning === m && x.promise_date === d, [x.meaning, x.promise_date]); }
  let x = rr('Paid INV-1 yesterday');
  check('FIN-1 reply: the invoice named in the reply is the one', x.invoice.record_key === 'I1', x.invoice.record_key);
  x = rr('We have paid');
  check('FIN-1 reply: no number -> the oldest open invoice', x.invoice.record_key === 'I9', x.invoice.record_key);
  x = run(MEAN, [{ now: 'NOW', today_local: '2027-09-27', reply: { from: 'x@example.com', text: 'paid', invoice_no: '' }, store_result: { rows: [] } }])[0];
  check('FIN-1 reply: nobody found -> a person', x.next === 'person', x.next);
}

// ---------------- FIN-3
{
  const S = JSON.parse(find('FIN3_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const D = S.doc_chase;
  const CHECK = code('FIN3_SUB_12', 'Check each file');
  const chk = (files, type, period) => run(CHECK, files.map(f => Object.assign({ path: 'test://x/' + f.name }, f)),
    { 'Save the files': [{ settings: S, request: { record_key: 'R1', client_type: type || 'gst', period: period || '2027-09' } }],
      'Take each file': files.map(f => Object.assign({ path: 'test://x/' + f.name }, f)) })[0].file_checks;
  const STMT = 'HDFC Bank Statement of Account. Period 01/09/2027 to 30/09/2027. 03/09/2027 NEFT salary 45,000. 15/09/2027 rent 12,000.';
  let fc = chk([{ name: 'Sep bank statement.pdf', text: STMT }]);
  check('FIN-3 check: a right bank statement is received', fc[0].status === 'received' && fc[0].item_key === 'bank_statement', fc);
  fc = chk([{ name: 'bank statement.pdf', text: STMT.replace(/\/09\/2027/g, '/08/2027') }]);
  check('FIN-3 check: wrong month -> flagged with the months found', fc[0].status === 'flagged' && /wrong period/.test(fc[0].reason) && /Aug 2027/.test(fc[0].reason), fc);
  fc = chk([{ name: 'IMG_2031.jpg', text: '' }]);
  check('FIN-3 check: no text (a photo) -> flagged unreadable', fc[0].status === 'flagged' && /unreadable/.test(fc[0].reason), fc);
  fc = chk([{ name: 'purchase invoices.pdf', text: '', locked: true }]);
  check('FIN-3 check: a locked PDF -> flagged locked', fc[0].status === 'flagged' && /locked/.test(fc[0].reason) && fc[0].item_key === 'purchase_invoices', fc);
  fc = chk([{ name: 'scan001.pdf', text: 'GSTR-2B Auto-drafted ITC Statement for the tax period September 2027, generated on 14/10/2027' }]);
  check('FIN-3 check: the item found from the text when the name says nothing; a 2B made in October for September counts', fc[0].item_key === 'gstr_2b' && fc[0].status === 'received', fc);
  fc = chk([{ name: 'documents.pdf', text: 'Some notes without any useful words and no date at all, just a long line of text here.' }]);
  check('FIN-3 check: no item fits -> a person reviews it', fc[0].status === 'review' && fc[0].item_key === '' && /no item fits/.test(fc[0].reason), fc);
  fc = chk([{ name: 'sales invoices.pdf', text: 'Tax invoice no 41 to Kumar Traders, total 11,800. Thank you for your business.' }]);
  check('FIN-3 check: a known item without a date -> a person reviews it', fc[0].status === 'review' && /no date/.test(fc[0].reason), fc);
  fc = chk([{ name: 'Form16 FY26-27.pdf', text: 'FORM NO. 16 Certificate under section 203. Period with the employer 01-Apr-2026 to 31-Mar-2027.' }], 'salaried', 'FY 2026-27');
  fc = chk([{ name: 'scan_77.pdf', text: 'FORM NO. 16. Certificate under section 203. Period 01-Apr-2026 to 31-Mar-2027.' }], 'salaried', 'FY 2026-27');
  check('FIN-3 check: keywords and text are cleaned the same way (Form No. 16)', fc[0].item_key === 'form_16' && fc[0].status === 'received', fc);
  fc = chk([{ name: 'Form16 FY26-27.pdf', text: 'FORM NO. 16 Certificate under section 203. Period with the employer 01-Apr-2026 to 31-Mar-2027.' }], 'salaried', 'FY 2026-27');
  check('FIN-3 check: a yearly period (April to March) for a salaried client', fc[0].status === 'received' && fc[0].item_key === 'form_16', fc);

  const PLAN = code('FIN3_SUB_11', 'Plan the request');
  const pl = run(PLAN, [{ settings: S, now: 'NOW', token: 'tok1', _each: { record_key: 'C-1', name: 'Kumar Traders', email: 'k@example.com', client_type: 'gst', period_type: 'monthly', _period: '2027-09' } }])[0];
  check('FIN-3 request: GST checklist of 4, deadline the 7th of next month, upload link asked', pl.request_items.length === 4 && pl.request.due_date === '2027-10-07' && pl.intake_request.form_path === 'fin3-upload' && pl.period_label === 'September 2027', [pl.request, pl.period_label]);
  const ply = run(PLAN, [{ settings: S, now: 'NOW', token: 'tok2', _each: { record_key: 'C-2', name: 'Asha', email: 'a@example.com', client_type: 'salaried', period_type: 'yearly', _period: 'FY 2026-27' } }])[0];
  check('FIN-3 request: a yearly salaried request is due on 10 Jul after the year', ply.request.due_date === '2027-07-10' && ply.request_items.length === 3, ply.request);

  const UPD = code('FIN3_SUB_12', 'Tick what came');
  const rows = ['bank_statement', 'sales_invoices', 'purchase_invoices', 'gstr_2b'].map(k => ({ record_key: 'R1-' + k, item: k, label: k, status: k === 'sales_invoices' ? 'received' : 'missing' }));
  const up = run(UPD, [{ now: 'NOW', request: { record_key: 'R1' }, store_result: { rows }, file_checks: [
    { name: 'a.pdf', item_key: 'bank_statement', status: 'received', reason: '' }, { name: 'b.pdf', item_key: 'purchase_invoices', status: 'flagged', reason: 'wrong period' },
    { name: 'c.pdf', item_key: 'sales_invoices', status: 'flagged', reason: 'unreadable' }] }]);
  const after = Object.fromEntries(up[0].items_after.map(x => [x.item, x.status]));
  check('FIN-3 checklist: received, flagged, an earlier receipt kept, missing', after.bank_statement === 'received' && after.purchase_invoices === 'flagged' && after.sales_invoices === 'received' && after.gstr_2b === 'missing' && up[0].complete === false, after);
  check('FIN-3 checklist: the request row is updated last', up[up.length - 1].store_request.table === 'requests' && up[up.length - 1].store_request.data.status === 'open', up.map(x => x.store_request));

  const PREP = code('FIN3_SUB_13', 'Find what is missing');
  const reqs = [{ record_key: 'R1', sent_at: '2027-10-01T05:30:00.000Z', due_date: '2027-10-07', client_name: 'K', period: '2027-09' }, { record_key: 'R2', sent_at: '', due_date: '2027-10-07' },
    { record_key: 'R3', sent_at: '2027-10-01T05:30:00.000Z', due_date: '2027-10-20' }];
  const its = [{ request_key: 'R1', item: 'a', label: 'A', status: 'missing' }, { request_key: 'R1', item: 'b', label: 'B', status: 'received' }, { request_key: 'R1', item: 'c', label: 'C', status: 'flagged', check_result: 'wrong period' },
    { request_key: 'R3', item: 'a', label: 'A', status: 'review' }];
  const pp = run(PREP, [{ settings: S, now: '2027-10-05T05:35:00.000Z', store_result: { rows: its } }], { 'List open requests': [{ store_result: { rows: reqs } }] })[0];
  check('FIN-3 chase: only sent requests that still miss something; missing = missing or flagged', pp.due_request.items.length === 1 && pp.due_request.items[0]._missing.map(x => x.item).join(',') === 'a,c' && pp.done_keys.join(',') === 'R3', pp.due_request.items);
  check('FIN-3 chase: 2 days before the deadline -> the accountant', pp.escalate.length === 1 && pp.escalate[0].record_key === 'R1', pp.escalate);
}

// ---------------- OPS-2
{
  const S = JSON.parse(find('OPS2_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const ob = (o) => Object.assign({ record_key: 'OB-CU-1', customer_key: 'CU-1', name: 'Kavya Shah', email: 'kavya@example.com', service: 'Website build', status: 'waiting_intake',
    received: '{}', owner_checks: '', project_key: '' }, o);
  const MATCH = code('OPS2_SUB_11', 'Match the answers');
  const m = (B, raw, binary) => run(MATCH, [{ settings: S, raw, store_result: { rows: B ? [B] : [] } }], { 'Read the form': [{}] })[0];
  let mm = m(ob(), { fields: { business_description: 'We sell handmade soaps', domain_name: 'soaps.example.com' }, files: [{ item: 'logo', name: 'logo.png' }] });
  const got = JSON.parse(mm.onboarding.received);
  check('OPS-2 intake: answers and files go to their items', got.business_description === 'We sell handmade soaps' && got.logo === 'file: logo.png' && mm.saved_items.length === 3, got);
  mm = m(ob({ received: JSON.stringify({ domain_name: 'old.example.com', pages_wanted: 'Home' }) }), { fields: { domain_name: 'new.example.com' } });
  check('OPS-2 intake: a later form adds to the earlier answers', JSON.parse(mm.onboarding.received).pages_wanted === 'Home' && JSON.parse(mm.onboarding.received).domain_name === 'new.example.com', mm.onboarding.received);
  check('OPS-2 intake: an unknown token stops', m(null, {}).stop === 'invalid link', 0);

  const READY = code('OPS2_SUB_11', 'Check what is missing');
  const full = JSON.stringify({ business_description: 'x', domain_name: 'y', pages_wanted: 'z', logo: 'file: l.png' });
  const st = (B) => run(READY, [{ settings: S, now: 'NOW', onboarding: B }])[0];
  let r = st(ob({ received: JSON.stringify({ business_description: 'x', logo: 'file: l.png' }) }));
  check('OPS-2 status: missing required items -> waiting, no project', r.state.status === 'waiting_intake' && r.state.missing.map(x => x.key).join(',') === 'domain_name,pages_wanted' && r.open_project === false, r.state);
  r = st(ob({ received: full }));
  check('OPS-2 status: customer part done, owner checks not -> project opens, not ready', r.state.status === 'project_open' && r.open_project === true && r.state.ready === false, r.state);
  r = st(ob({ received: full, project_key: 'PR-CU-1', owner_checks: 'contract_signed,advance_paid' }));
  check('OPS-2 status: everything in -> ready, the project does not open twice', r.state.status === 'ready' && r.open_project === false && r.became_ready === true, r.state);
  r = st(ob({ received: JSON.stringify({ business_description: 'x', domain_name: 'y', pages_wanted: 'z' }), owner_checks: 'contract_signed,advance_paid' }));
  check('OPS-2 status: owner checks without the customer part is not ready', r.state.status === 'waiting_intake' && !r.state.ready, r.state);
  r = st(ob({ received: JSON.stringify({ business_description: 'x', domain_name: 'y', pages_wanted: 'z', logo: 'file: l.png', photos: '' }) }));
  check('OPS-2 status: an optional item (photos) does not block', r.state.missing.length === 0, r.state.missing);

  const PLAN = code('OPS2_SUB_15', 'Plan the project');
  const pp = run(PLAN, [{ settings: S, now: '2027-09-13T06:00:00.000Z', onboarding: ob({ received: full, owner: '' }) }]);
  const tasks = pp[0].tasks;
  check('OPS-2 project: every template task, each with an owner and a due date', tasks.length === 6 && tasks.every(t => t.owner && /^\d{4}-\d{2}-\d{2}$/.test(t.due_date)) && tasks[5].due_date === '2027-10-13', tasks);
  check('OPS-2 project: one project row then one row per task', pp.length === 7 && pp[0].store_request.table === 'projects' && pp[6].store_request.table === 'tasks', pp.map(x => x.store_request.table));

  const TICK = code('OPS2_SUB_12', 'Read the tick');
  check('OPS-2 check: the form label maps to the check key', run(TICK, [{ settings: S, raw: { Customer: 'CU-1', Check: 'Advance paid' } }])[0].tick === 'advance_paid', 0);
  check('OPS-2 check: an unknown check is refused', run(TICK, [{ settings: S, raw: { Customer: 'CU-1', Check: 'Coffee' } }])[0].tick === '', 0);

  const PREP = code('OPS2_SUB_13', 'Find what is missing');
  const pr = run(PREP, [{ settings: S, now: 'NOW', store_result: { rows: [ob({ welcome_sent_at: 'T', received: JSON.stringify({ domain_name: 'y' }) }), ob({ record_key: 'OB-2', welcome_sent_at: '', received: '{}' }), ob({ record_key: 'OB-3', welcome_sent_at: 'T', received: full })] } }])[0];
  check('OPS-2 remind: only sent welcomes with something missing; only the missing items', pr.due_request.items.length === 1 && pr.due_request.items[0]._missing.map(x => x.key).join(',') === 'business_description,pages_wanted,logo', pr.due_request.items.map(x => x._missing));
}

// ---------------- SUP-2
{
  const S = JSON.parse(find('SUP2_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  S.triage.key_customers = ['@bigclient.example.com'];
  const LAB = code('SUP2_SUB_10', 'Look for clear words');
  const lab = (text, email, person) => run(LAB, [{ settings: S, message: { subject: '', text, sender: { email: email || 'a@example.com' } }, person: person || {} }])[0];
  const T1 = [['Where is my order #4471? It has not been delivered yet.', 'status'], ['I want a refund, the product arrived damaged.', 'refund_or_return'],
    ['Can I reschedule my appointment to Friday?', 'booking_change'], ['I was charged twice for the same invoice.', 'billing'],
    ['The receptionist was very rude to my mother.', 'complaint'], ['How do I download my GST invoice from the portal?', 'how_to'],
    ['Hello, I have a question about my account', '']];
  for (const [t, want] of T1) { const r = lab(t).triage; check(`SUP-2 rules: "${t.slice(0, 40)}" -> ${want || '(model)'}`, r.topic === want, [r.topic, r.rule_hits]); }
  let r = lab('My child got a burn from the heater you installed, please help').triage;
  check('SUP-2 rules: a safety word makes it urgent', r.urgency === 'high' && /urgent/.test(r.urgent_why), r);
  r = lab('Your website is down and I cannot log in to pay').triage;
  check('SUP-2 rules: an outage is urgent', r.urgency === 'high', r);
  r = lab('This is unacceptable!! Worst service ever.', 'ceo@bigclient.example.com').triage;
  check('SUP-2 rules: an angry key customer is urgent', r.urgency === 'high' && r.key_customer === true && r.urgent_why === 'angry key customer', r);
  r = lab('This is unacceptable!! Worst service ever.', 'someone@example.com').triage;
  check('SUP-2 rules: an angry ordinary customer is not urgent by rule', r.urgency === 'normal' && r.angry === true, r);
  r = lab('I will send a legal notice if this is not fixed').triage;
  check('SUP-2 rules: a legal threat is urgent', r.urgency === 'high', r);
  const lr = lab('Hello, I have a question about my account');
  check('SUP-2 rules: no clear topic -> a model request with all topics', lr.llm_request && /status, complaint, refund_or_return/.test(lr.llm_request.user), lr.llm_request);
  const both = lab('I was charged twice, please refund the extra amount');
  check('SUP-2 rules: two topics -> the model picks between those two only', both.triage.topic === '' && both.triage.rule_hits.length === 2 && /Pick the topic, one of: refund_or_return, billing|billing, refund_or_return/.test(both.llm_request.user), both.triage.rule_hits);

  const CHK = code('SUP2_SUB_10', 'Check the topic');
  const chk = (tr, data) => run(CHK, [{ settings: S, person: { record_key: 'P1' }, triage: Object.assign({ topic: '', rule_hits: [], urgency: 'normal', urgent_why: '', decided_by: '' }, tr), llm: { ok: true, data, model_used: 'm' } }])[0].triage;
  check('SUP-2 model: an allowed topic is taken', chk({}, { topic: 'how_to', urgency: 'normal' }).topic === 'how_to', 0);
  check('SUP-2 model: a made-up topic -> other, by fallback', chk({}, { topic: 'shipping' }).topic === 'other' && chk({}, { topic: 'shipping' }).decided_by === 'fallback', 0);
  check('SUP-2 model: high urgency raises, never lowers', chk({ urgency: 'high', urgent_why: 'urgent words' }, { topic: 'other', urgency: 'normal' }).urgency === 'high' && chk({}, { topic: 'other', urgency: 'high' }).urgency === 'high', 0);
  check('SUP-2 model: with two rule topics, a third topic is refused', chk({ rule_hits: ['billing', 'refund_or_return'] }, { topic: 'complaint' }).topic === 'billing', 0);

  const ROUTE = code('SUP2_SUB_10', 'Choose the owner');
  const rt = (tr, open, theirs, extra) => run(ROUTE, [Object.assign({ settings: S, now: '2027-03-01T05:00:00.000Z', record_id: 'M9', message: { sender: { name: 'Asha', email: 'a@example.com' } },
    triage: Object.assign({ topic: 'status', urgency: 'normal', key_customer: false, decided_by: 'rules' }, tr), store_result: { rows: open || [] }, their_tickets: theirs || [] }, extra || {})]);
  let ro = rt({}, [{ record_key: 'T1', ticket_key: 'T1', owner: 'Asha', status: 'open' }, { record_key: 'T2', ticket_key: 'T2', owner: 'Asha', status: 'open' }, { record_key: 'T3', ticket_key: 'T3', owner: 'Ravi', status: 'open' }]);
  check('SUP-2 route: the least loaded person for the topic', ro[0].ticket.owner === 'Ravi' && ro[0].ticket.reply_by === '2027-03-02T05:00:00.000Z' && !ro[0].ticket.joined, ro[0].ticket);
  ro = rt({}, []);
  check('SUP-2 route: a tie keeps the routing order', ro[0].ticket.owner === 'Asha', ro[0].ticket);
  ro = rt({ key_customer: true, topic: 'billing' }, []);
  check('SUP-2 route: a key customer goes to the key-customer owner', ro[0].ticket.owner === 'Meera', ro[0].ticket);
  ro = rt({ urgency: 'high' }, []);
  check('SUP-2 route: urgent -> reply by in 2 hours', ro[0].ticket.reply_by === '2027-03-01T07:00:00.000Z', ro[0].ticket);
  const head = { record_key: 'T5', ticket_key: 'T5', owner: 'Ravi', status: 'open', topic: 'status', received_at: '2027-02-27T05:00:00.000Z', reply_by: '2027-02-28T05:00:00.000Z', thread_count: '1', urgency: 'normal' };
  ro = rt({}, [head], [head]);
  check('SUP-2 route: a follow-up on the same topic joins the open ticket, same owner', ro[0].ticket.joined && ro[0].ticket.ticket_key === 'T5' && ro[0].ticket.owner === 'Ravi' && ro.length === 2 && ro[1].store_request.data.thread_count === '2', ro.map(x => x.store_request.data));
  ro = rt({ topic: 'billing' }, [head], [head]);
  check('SUP-2 route: a new topic opens a new ticket', !ro[0].ticket.joined && ro[0].ticket.ticket_key === 'M9', ro[0].ticket);
  ro = rt({ urgency: 'high' }, [head], [head]);
  check('SUP-2 route: an urgent follow-up pulls the reply-by time in', ro[1].store_request.data.reply_by === '2027-02-28T05:00:00.000Z' && ro[1].store_request.data.urgency === 'high', ro[1].store_request.data);

  const LATE = code('SUP2_SUB_11', 'Check who is late');
  const tk = (k, due, o) => Object.assign({ record_key: k, ticket_key: k, owner: 'Asha', status: 'open', reply_by: due, first_reply_at: '', alerted_at: '' }, o || {});
  const lt = run(LATE, [{ settings: S, now: '2027-03-01T05:00:00.000Z', test_mode: true, store_result: { rows: [tk('A', '2027-03-01T04:00:00.000Z'), tk('B', '2027-03-01T05:20:00.000Z'), tk('C', '2027-03-01T09:00:00.000Z'),
    tk('D', '2027-03-01T04:00:00.000Z', { first_reply_at: 'x' }), tk('E', '2027-03-01T04:00:00.000Z', { alerted_at: 'missed 2027' }), tk('F', '2027-03-01T05:10:00.000Z', { alerted_at: 'warned 2027' })] } }]);
  check('SUP-2 clock: missed and soon, each once; answered ones skipped', lt[0].late.missed.map(x => x.ticket_key).join(',') === 'A' && lt[0].late.warn.map(x => x.ticket_key).join(',') === 'B' && lt.length === 2, lt[0].late);
}

// ---------------- SUP-1
{
  const S = JSON.parse(find('SUP1_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const FIND = code('SUP1_SUB_10', 'Find the item'); const DEC = code('SUP1_SUB_10', 'Choose what to do');
  const now = '2027-03-10T06:00:00.000Z';
  const ord = (k, o) => Object.assign({ record_key: k, customer_email: 'asha@example.com', status: 'shipped', placed_at: '2027-03-05T06:00:00.000Z', expected_at: '2027-03-12', updated_at: '2027-03-09T06:00:00.000Z', courier: 'Delhivery', tracking_link: 'https://track.example.com/' + k }, o || {});
  const fi = (text, orders, bookings, projects, tasks, email) => run(FIND, [{ store_result: { rows: tasks || [] } }], {
    'Read the question': [{ settings: S, now, q: { name: 'Asha', email: email || 'asha@example.com', text, ticket_key: 'T1' } }],
    'List orders': [{ store_result: { rows: orders || [] } }], 'List bookings': [{ store_result: { rows: bookings || [] } }], 'List projects': [{ store_result: { rows: projects || [] } }] })[0];
  let f = fi('Where is my order #A1093?', [ord('A1093'), ord('A1102')]);
  check('SUP-1 find: the number picks that order', f.pick && f.pick.key === 'A1093' && f.find_reason === 'number given', f.find_reason);
  f = fi('Where is order A2000?', [ord('A2000', { customer_email: 'someone.else@example.com' })]);
  check('SUP-1 find: a number that is not theirs is not found (no other customer\'s status)', !f.pick && f.find_reason === 'number not found for this customer', f.find_reason);
  f = fi('Where is my order?', [ord('A1093'), ord('A1102')]);
  check('SUP-1 find: two open orders and no number -> ask', !f.pick && f.find_reason === 'more than one open item', f.find_reason);
  f = fi('Where is my order?', [ord('A1093'), ord('A0999', { status: 'delivered' })]);
  check('SUP-1 find: one open order -> that one', f.pick && f.pick.key === 'A1093', f.find_reason);
  f = fi('Where is my order?', []);
  check('SUP-1 find: no record -> owner', !f.pick && f.find_reason === 'no record', f.find_reason);
  f = fi('When is my appointment?', [], [{ record_key: 'B1', email: 'Asha@example.com', status: 'booked', start: '2027-03-12T05:30:00.000Z', service: 'Teeth cleaning' }]);
  check('SUP-1 find: a future booking (email in any case)', f.pick && f.pick.kind === 'booking', f.pick);
  f = fi('How is my website going?', [], [], [{ record_key: 'PR-CU-asha@example.com', customer_key: 'CU-asha@example.com', name: 'Asha: Website build', status: 'open' }],
    [{ project_key: 'PR-CU-asha@example.com', title: 'Design draft', due_date: '2027-03-20', status: 'todo' }, { project_key: 'PR-CU-asha@example.com', title: 'Site map', due_date: '2027-03-15', status: 'todo' }]);
  check('SUP-1 find: a project with its next open task', f.pick && f.pick.kind === 'project' && f.pick.next.title === 'Site map', f.pick);

  const dec = (pick, items) => run(DEC, [{ settings: S, now, q: { name: 'Asha', email: 'asha@example.com' }, pick, items: items || [], find_reason: pick ? 'x' : 'more than one open item' }])[0];
  let d = dec({ kind: 'order', key: 'A1093', row: ord('A1093') });
  check('SUP-1 answer: shipped order with courier, expected date and link, all from the row', d.next === 'answer' && /on its way with Delhivery/.test(d.draft_request.fields.status_words) && /12 Mar 2027/.test(d.draft_request.fields.date_line) && d.draft_request.fields.tracking_line.includes('track.example.com/A1093'), d.draft_request.fields);
  d = dec({ kind: 'order', key: 'A1', row: ord('A1', { updated_at: '2027-03-05T06:00:00.000Z' }) });
  check('SUP-1 answer: a record not updated for 72 hours goes to the owner', d.next === 'owner' && /not updated/.test(d.owner_note), d.owner_note);
  d = dec({ kind: 'order', key: 'A1', row: ord('A1', { expected_at: '2027-03-08' }) });
  check('SUP-1 answer: late with no new date -> the owner, never a made-up date', d.next === 'owner' && /no new date/.test(d.owner_note), d.owner_note);
  d = dec({ kind: 'order', key: 'A1', row: ord('A1', { expected_at: '2027-03-08', new_expected_at: '2027-03-13', delay_reason: 'heavy rain in Mumbai' }) });
  check('SUP-1 answer: late with a new date says so, with the reason', d.next === 'answer' && /later than we first said \(heavy rain in Mumbai\)/.test(d.draft_request.fields.late_line) && /13 Mar 2027/.test(d.draft_request.fields.date_line), d.draft_request.fields);
  d = dec({ kind: 'order', key: 'A1', row: ord('A1', { status: 'delivered', delivered_at: '2027-03-09T08:00:00.000Z' }) });
  check('SUP-1 answer: delivered with its date, no tracking link', d.next === 'answer' && d.draft_request.fields.date_line === ' on 9 Mar 2027' && d.draft_request.fields.tracking_line === '', d.draft_request.fields);
  d = dec(null, [{ key: 'A1093', label: 'order A1093 (placed 5 Mar 2027)', open: true }, { key: 'A1102', label: 'order A1102 (placed 6 Mar 2027)', open: true }]);
  check('SUP-1 ask: the fixed question lists their open items', d.next === 'ask' && d.draft_request.template_key === 'sup1_which' && /A1093/.test(d.draft_request.fields.item_lines) && /A1102/.test(d.draft_request.fields.item_lines), d.draft_request);
  d = dec({ kind: 'order', key: 'A1', row: ord('A1', { status: 'lost_in_space' }) });
  check('SUP-1 answer: an unknown status goes to the owner', d.next === 'owner', d.owner_note);
}

// ---------------- SUP-5
{
  const S = JSON.parse(find('SUP5_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  S.feedback.review_link = 'https://g.page/r/demo/review';
  const WHO = code('SUP5_SUB_10', 'Choose who to ask');
  const now = '2027-03-10T05:00:00.000Z';
  const bk = (k, email, at, o) => Object.assign({ record_key: k, email, name: 'Asha', person_key: 'P-' + k, outcome: 'attended', outcome_at: at }, o || {});
  const od = (k, email, at) => ({ record_key: k, customer_email: email, status: 'delivered', delivered_at: at });
  const who = (bookings, orders, fb) => run(WHO, [{ settings: S, now, store_result: { rows: fb || [] } }], { 'List bookings': [{ store_result: { rows: bookings || [] } }],
    'List orders': [{ store_result: { rows: orders || [] } }], 'List projects': [{ store_result: { rows: [] } }] })[0];
  let w5 = who([bk('B1', 'a@example.com', '2027-03-08T10:00:00.000Z'), bk('B2', 'b@example.com', '2027-03-09T20:00:00.000Z'), bk('B3', 'c@example.com', '2027-03-08T10:00:00.000Z', { outcome: 'no_show' })]);
  check('SUP-5 who: attended a day ago -> asked; too soon or a no-show -> not', w5.to_ask.map(x => x.item_key).join(',') === 'B1' && w5.summary.skipped.too_soon === 1, w5.summary);
  w5 = who([bk('B1', 'a@example.com', '2027-03-08T10:00:00.000Z')], [od('K1', 'A@example.com', '2027-03-07T10:00:00.000Z')]);
  check('SUP-5 who: one ask per customer (the newest item)', w5.to_ask.length === 1 && w5.to_ask[0].item_key === 'B1', w5.to_ask);
  w5 = who([bk('B1', 'a@example.com', '2027-03-08T10:00:00.000Z')], [], [{ email: 'a@example.com', work_item: 'K0', asked_at: '2027-02-01T05:00:00.000Z' }]);
  check('SUP-5 who: asked inside the 60-day gap -> not asked again', w5.to_ask.length === 0 && w5.summary.skipped.asked_recently === 1, w5.summary);
  w5 = who([bk('B1', 'a@example.com', '2027-03-08T10:00:00.000Z')], [], [{ email: 'x@example.com', work_item: 'B1', asked_at: '' }]);
  check('SUP-5 who: an item already asked about is never asked again', w5.to_ask.length === 0 && w5.summary.skipped.already_asked === 1, w5.summary);

  const ASK = code('SUP5_SUB_11', 'Collect the facts');
  const a5 = run(ASK, [{ settings: Object.assign({}, S, { intake: { base_url: 'https://n8n.example.in' } }), now, token: 'tk1', _each: { feedback_key: 'FB-B1', kind: 'booking', name: 'Asha', email: 'a@example.com' } }])[0];
  check('SUP-5 ask: rating link with its token and the same review link', a5.draft_request.fields.rating_link === 'https://n8n.example.in/form/sup5-rating?token=tk1' && a5.draft_request.fields.review_link === 'https://g.page/r/demo/review' && a5.draft_request.fields.what === 'visiting us', a5.draft_request.fields);

  const TH = code('SUP5_SUB_12', 'Look at the score');
  const fbrow = { record_key: 'FB-B1', customer_key: 'P-1', email: 'a@example.com', name: 'Asha', kind: 'booking', work_item: 'B1', score: '' };
  const th = (score, comment, row) => run(TH, [{ settings: S, now, rating: { token: 't', score, comment }, store_result: { rows: row === null ? [] : [row || fbrow] } }])[0];
  let t5 = th(2, 'Waited 40 minutes and the receptionist was rude');
  check('SUP-5 rating: a low score opens a complaint ticket for the complaint owner', t5.low && t5.ticket.topic === 'complaint' && t5.ticket.owner === 'Meera' && t5._ups.length === 2 && t5._ups[1].table === 'tickets', t5.ticket);
  check('SUP-5 rating: the theme comes from the comment', t5.theme === 'waiting time', t5.theme);
  t5 = th(5, 'Lovely clean clinic');
  check('SUP-5 rating: a good score opens no ticket', !t5.low && t5._ups.length === 1 && t5.theme === 'cleanliness', t5._ups);
  check('SUP-5 rating: a second rating on the same link is refused', th(4, '', Object.assign({}, fbrow, { score: '5' })).stop === 'already rated', 0);
  check('SUP-5 rating: no score is refused', th(NaN, 'hi').stop === 'no score', 0);
  check('SUP-5 rating: a 3 is low (the line is 3)', th(3, '').low === true, 0);

  const RW = code('SUP5_SUB_13', 'Read the review');
  const rw = (rating) => run(RW, [{ settings: S, now, raw: { review_id: 'R1', rating, reviewer: 'Kiran Shah', text: 'x' } }])[0].draft_request.template_key;
  check('SUP-5 review: 4-5 stars thanks, 1-3 an apology', rw(5) === 'sup5_review_thanks' && rw(3) === 'sup5_review_sorry', [rw(5), rw(3)]);
  let threw = false; try { run(RW, [{ settings: S, now, raw: {} }]); } catch (e) { threw = true; }
  check('SUP-5 review: no review id -> stops, nothing drafted', threw, threw);
}

// ---------------- FIN-5
{
  const S = JSON.parse(find('FIN5_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const RULES = code('FIN5_SUB_10', 'Run the rules');
  const co = { key: 'E1', name: 'Sharma Textiles', owner: 'Riya', kind: 'company', state: 'Maharashtra', gst: 'monthly', tds: true, pf: true, esi: true, itr: 'audit', advance_tax: true, agm_date: '2027-09-25' };
  const qr = { key: 'E2', name: 'Gupta Electricals', owner: 'Kiran', kind: 'proprietor', state: 'Delhi', gst: 'qrmp', tds: true, itr: 'non_audit', advance_tax: true };
  const cal = (ents, from, to, have) => run(RULES, [{ settings: S, test_mode: true, now: '2027-04-01T03:00:00.000Z', raw: { entities: ents }, window: { from, to }, store_result: { rows: have || [] } }]);
  const due = (rows, ent, obl, period) => (rows.find(r => r.entity === ent && r.obligation === obl && (!period || r.period === period)) || {}).due_date;
  let out = cal([co, qr], '2027-04-01', '2028-03-31'); const c = out[0].calendar;
  check('FIN-5 rules: monthly GSTR-1 for April is due 11 May', due(c, 'E1', 'GSTR-1', 'Apr 2027') === '2027-05-11', c.filter(r => r.entity === 'E1' && r.obligation === 'GSTR-1').slice(0, 2));
  check('FIN-5 rules: monthly GSTR-3B for April is due 20 May', due(c, 'E1', 'GSTR-3B', 'Apr 2027') === '2027-05-20', 0);
  check('FIN-5 rules: TDS deposit for March is due 30 April, other months the 7th',
    c.filter(r => r.entity === 'E1' && /TDS deposit/.test(r.obligation)).every(r => /^Mar /.test(r.period) ? r.due_date.endsWith('-04-30') : r.due_date.endsWith('-07')), 0);
  check('FIN-5 rules: an audit case gets the audit report by 30 Sep and the ITR by 31 Oct',
    c.some(r => r.entity === 'E1' && r.due_date === '2027-09-30') && c.some(r => r.entity === 'E1' && /Income-tax return/.test(r.obligation) && r.due_date === '2027-10-31'), 0);
  check('FIN-5 rules: a company files AOC-4 30 days and MGT-7 60 days after its AGM',
    c.some(r => r.entity === 'E1' && /AOC-4/.test(r.obligation) && r.due_date === '2027-10-25') && c.some(r => r.entity === 'E1' && /MGT-7/.test(r.obligation) && r.due_date === '2027-11-24'), 0);
  check('FIN-5 rules: QRMP in Delhi files GSTR-3B for Apr-Jun on 24 Jul', c.some(r => r.entity === 'E2' && /GSTR-3B/.test(r.obligation) && r.due_date === '2027-07-24'), c.filter(r => r.entity === 'E2' && /3B/.test(r.obligation)).slice(0, 3));
  check('FIN-5 rules: a proprietor without an audit files the ITR by 31 Aug and no company forms',
    c.some(r => r.entity === 'E2' && /Income-tax return/.test(r.obligation) && r.due_date === '2027-08-31') && !c.some(r => r.entity === 'E2' && /AOC-4|MGT-7/.test(r.obligation)), 0);
  check('FIN-5 rules: every row is open, with a prep date before its due date', c.every(r => r.status === 'open' && r.prep_start < r.due_date), 0);
  const have = [{ record_key: c[0].record_key, status: 'done' }];
  out = cal([co, qr], '2027-04-01', '2028-03-31', have);
  check('FIN-5 rules: a row already in the table (done or moved) is never inserted again', out.length === c.length - 1 && !out.some(x => x.json ? false : x.store_request.data.record_key === c[0].record_key), out.length);

  const PREP = code('FIN5_SUB_11', 'Prepare the list');
  const rows = [{ record_key: 'A', due_date: '2027-05-11', status: 'open' }, { record_key: 'B', due_date: '2027-05-01', status: 'open', last_alert_day: '' },
    { record_key: 'C', due_date: '2027-05-02', status: 'open', last_alert_day: '2027-05-05' }];
  const p = run(PREP, [{ settings: S, now: '2027-05-05T04:00:00.000Z', store_result: { rows } }])[0];
  check('FIN-5 reminders: overdue rows not yet alerted today are listed, today\'s alerted ones are not', p.overdue.map(r => r.record_key).join(',') === 'B', p.overdue);
  check('FIN-5 reminders: only rows due today or later go to the countdown, every day of the week', p.due_request.items.map(r => r.record_key).join(',') === 'A' && p.due_request.business.hours.days.length === 7, p.due_request.items);

  // Two steps: read the form and look for the deadline, then write (only a deadline that is in the list).
  const f = (raw, rows) => run(code('FIN5_SUB_12', 'Write the change'), [Object.assign(run(code('FIN5_SUB_12', 'Read the form'), [{ settings: S, now: '2027-05-05T04:00:00.000Z', raw }])[0],
    { store_result: { rows: rows || [{ record_key: 'E1|GSTR-1|2027-04' }] } })])[0];
  check('FIN-5 done: an acknowledgement number marks it done', f({ deadline: 'E1|GSTR-1|2027-04', ack_no: 'AA123' }).store_request.data.status === 'done', 0);
  const mv = f({ deadline: 'E1|GSTR-1|2027-04', new_date: '2027-05-31', notice: 'CBIC notice 12/2027' }).store_request.data;
  check('FIN-5 moved: a new date from a notice replaces the rule date and restarts the reminders', mv.due_date === '2027-05-31' && mv.overridden === 'CBIC notice 12/2027' && mv.reminders_sent === '0', mv);
  check('FIN-5 form: a deadline that is not in the list -> nothing is changed', f({ deadline: 'E1|GSTR-1|2027-99', ack_no: 'AA123' }, []).store_request.action === 'find', 0);
  check('FIN-5 form: neither a number nor a date -> nothing is changed', f({ deadline: 'E1|GSTR-1|2027-04' }).store_request.action === 'find', 0);
}

// ---------------- FIN-2
{
  const S = JSON.parse(find('FIN2_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const READ = code('FIN2_SUB_11', 'Read by fixed rules');
  const rd = (text) => run(READ, [{ settings: S, now: '2027-03-10T05:00:00.000Z', bill_file: { name: 'b.pdf', path: 'test://b.pdf', text } }])[0];
  const bill = ['TAX INVOICE', 'Shree Ganesh Textiles', 'GSTIN/UIN: 27AAGFS4410K1Z5', 'Invoice No.: SH/27-28/045    Dated: 05-Mar-27',
    'Buyer: Kaveri Home Store', 'GSTIN: 27AAKCK4821M1Z4', '1 Bath towel 20 pcs 450.00 9,000.00', 'Taxable Value 9,000.00', 'CGST @ 2.5% 225.00',
    'SGST @ 2.5% 225.00', 'Round Off 0.00', 'Total 9,450.00'].join('\n');
  let r = rd(bill);
  check('FIN-2 read: number, day-first date, total, taxable and the GST split by rules', r.bill.bill_no === 'SH/27-28/045' && r.bill.bill_date === '2027-03-05'
    && r.bill.total === 9450 && r.bill.taxable === 9000 && r.bill.cgst === 225 && r.bill.sgst === 225 && !r.need_model, r.bill);
  check('FIN-2 read: the buyer GSTIN (our own) is never taken for the supplier', r.bill.gstin !== '27AAKCK4821M1Z4', r.bill.gstin);
  r = rd('Patil and Associates\nBill No: 97694\nBill Date: March 3, 2027\nAmount before tax 4,000.00\nCGST 9% 360.00\nSGST 9% 360.00\nTotal Amount Payable Rs. 4,720.00');
  check('FIN-2 read: "Rs." before an amount is not a decimal point; a month-name date', r.bill.total === 4720 && r.bill.bill_date === '2027-03-03', r.bill);
  r = rd('lnvoice N0. 4471\nDate : 5.3.2027\nT0tal 1,2O0.00');
  check('FIN-2 read: scan mistakes (lnvoice, N0, T0tal, O for 0) are read', r.bill.bill_no === '4471' && r.bill.bill_date === '2027-03-05' && r.bill.total === 1200, r.bill);
  r = rd('Some Supplier\nInvoice Date: 06/03/2027\nDue Date: 05/04/2027\nGrand Total 5,000.00 and some more words to pass the length');
  check('FIN-2 read: the due date is not the bill date; no number -> the model is asked', r.bill.bill_date === '2027-03-06' && r.need_model === true, r.bill);
  check('FIN-2 read: a quotation is not a bill', rd('QUOTATION\nAbc Traders\nQuote No: Q-12\nDate: 05/03/2027\nTotal 500.00').bill.kind === 'quote', 0);

  const CHK = code('FIN2_SUB_11', 'Check the bill');
  const sup = { record_key: '27AAGFS4410K1Z5', name: 'Shree Ganesh Textiles', gstin: '27AAGFS4410K1Z5', account: '5010 Purchases - stock', msme: 'yes', agreement: 'yes', terms_days: '60' };
  const base = { kind: 'bill', text_chars: 300, supplier_name: 'Shree Ganesh Textiles', gstin: '27AAGFS4410K1Z5', bill_no: 'SH/045', bill_date: '2027-03-05',
    taxable: 9000, cgst: 225, sgst: 225, igst: 0, cess: 0, round_off: 0, total: 9450, lines: [{ description: 'Bath towel', amount: 9000 }], supplier_key: '27AAGFS4410K1Z5' };
  const ck = (b, s, rows) => run(CHK, [{ settings: S, now: '2027-03-10T05:00:00.000Z', bill: Object.assign({}, base, b), supplier: s === undefined ? sup : s,
    bill_file: { index: 0 }, store_result: { rows: rows || [] } }])[0];
  let c = ck({});
  check('FIN-2 check: a clean bill from a known supplier is a draft on its usual account', c.check.status === 'draft' && c.check.account === '5010 Purchases - stock', c.check);
  check('FIN-2 check: a micro or small supplier with an agreement is paid within 45 days, not its 60', c.check.pay_by === '2027-04-19', c.check.pay_by);
  check('FIN-2 check: without a written agreement, 15 days', ck({}, Object.assign({}, sup, { agreement: '' })).check.pay_by === '2027-03-20', 0);
  check('FIN-2 check: the same bill number written differently is a duplicate', ck({ bill_no: 'SH-045' }, sup, [{ record_key: 'BILL-1', supplier_key: sup.record_key, bill_no: 'SH/045', bill_date: '2027-03-05', status: 'draft' }]).check.status === 'duplicate', 0);
  check('FIN-2 check: a total Rs 100 off the sums goes to a person', ck({ total: 9550 }).check.flags.some(f => /sums do not match/.test(f)), 0);
  check('FIN-2 check: item rows that do not add up go to a person', ck({ lines: [{ amount: 9500 }] }).check.status === 'needs_review', 0);
  check('FIN-2 check: a wrong GSTIN check digit goes to a person', ck({ gstin: '27AAGFS4410K1ZA' }).check.flags.some(f => /check digit/.test(f)), 0);
  c = ck({ taxable: 90000, cgst: 2250, sgst: 2250, total: 94500, lines: [] });
  check('FIN-2 check: above the limit and clean -> waits for the approver, never a draft', c.check.status === 'awaiting_approval' && c.bill_row.status === 'awaiting_approval', c.check);
  check('FIN-2 check: a new supplier gets a suggested account and goes to a person', (() => { const x = ck({ supplier_name: 'Royal Curtains House', lines: [{ description: 'Curtain fabric', amount: 9000 }] }, null); return x.check.status === 'needs_review' && /5010/.test(x.check.account); })(), 0);
  check('FIN-2 check: a future date goes to a person', ck({ bill_date: '2027-05-20' }).check.status === 'needs_review', 0);
  check('FIN-2 check: every value saved is text (Data Table columns)', Object.values(ck({}).bill_row).every(v => typeof v === 'string'), 0);

  const DEC = code('FIN2_SUB_11', 'Apply the answer');
  const dec = (status, decision) => run(DEC, [{ settings: S, bill_row: { status, approved_by: '' }, approval: decision ? { decision, by: 'Kiran' } : undefined }])[0].store_request.data;
  check('FIN-2 approve: approved only by the approver answer, and it names them', dec('awaiting_approval', 'approved').status === 'approved' && dec('awaiting_approval', 'approved').approved_by === 'Kiran', 0);
  check('FIN-2 approve: no answer keeps it waiting; a reject is rejected; a draft is not touched',
    dec('awaiting_approval', 'timed_out').status === 'awaiting_approval' && dec('awaiting_approval', 'rejected').status === 'rejected' && dec('draft', 'approved').status === 'draft', 0);
}

// ---------------- SUP-4
{
  const S = JSON.parse(find('SUP4_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const POL = code('SUP4_SUB_10', 'Apply the policy');
  const now = '2027-03-20T06:30:00.000Z';
  const day = (n) => new Date(Date.parse(now) - n * 864e5 - 3 * 3600e3).toISOString();
  const order = (no, items, n, o) => Object.assign({ record_key: no, customer_email: 'a@example.com', status: 'delivered', delivered_at: day(n), items: JSON.stringify(items) }, o || {});
  const sheet = { name: 'Cotton bedsheet double', category: 'bedding', price: 1450, qty: 1 }; const nw = { name: 'Cotton nightwear set', category: 'innerwear', price: 1199, qty: 1 };
  const pol = (text, orders, o, rets) => run(POL, [{ settings: S, now, req: Object.assign({ name: 'Asha', email: 'a@example.com', text, order: '', return_key: '', has_photo: false }, o || {}),
    _orders: orders, store_result: { rows: rets || [] } }])[0];
  let p = pol('Changed my mind about KH1001, please return', [order('KH1001', [sheet], 3)]);
  check('SUP-4 policy: changed mind on day 3 -> return and refund, with the reason', p.policy.next === 'recommend' && p.policy.rec === 'return_refund' && p.draft_request.template_key === 'sup4_return_refund', p.policy);
  check('SUP-4 policy: changed mind on day 13 -> refuse (10-day window)', pol('Changed my mind about KH1001', [order('KH1001', [sheet], 13)]).policy.rec === 'refuse', 0);
  check('SUP-4 policy: too small on day 12 with an exchange asked -> exchange (15 days)', pol('KH1001 is too small, exchange for a bigger size', [order('KH1001', [sheet], 12)]).policy.rec === 'exchange', 0);
  check('SUP-4 policy: innerwear for size -> refuse; innerwear damaged with a photo -> return', pol('KH1001 too tight, return', [order('KH1001', [nw], 2)]).policy.rec === 'refuse'
    && pol('KH1001 arrived torn', [order('KH1001', [nw], 2)], { has_photo: true }).policy.rec === 'return_refund', 0);
  p = pol('KH1001 arrived broken', [order('KH1001', [sheet], 2)]);
  check('SUP-4 policy: damage without a photo -> ask for the photo, the case waits', p.policy.next === 'ask_proof' && p.return_row.status === 'waiting_proof', p.policy);
  check('SUP-4 policy: something missing -> partial refund, no photo needed', pol('One piece is missing from KH1001', [order('KH1001', [sheet], 2)]).policy.rec === 'partial_refund', 0);
  p = pol('Please return my order, changed my mind', [order('KH1001', [sheet], 3), order('KH1002', [sheet], 5)]);
  check('SUP-4 policy: two recent orders and no number -> a person, asked which order', p.policy.next === 'person' && p.policy.reason_code === 'which_order' && /which order/i.test(p.policy.question), p.policy);
  check('SUP-4 policy: an order number that is not theirs -> a person (never another customer\'s order)',
    pol('Return KH1009 please, changed my mind', [order('KH1009', [sheet], 2, { customer_email: 'b@example.com' })]).policy.reason_code === 'which_order', 0);
  check('SUP-4 policy: no reason -> a person, asked what is wrong', pol('I want to return KH1001', [order('KH1001', [sheet], 2)]).policy.reason_code === 'reason', 0);
  check('SUP-4 policy: damage on day 25 -> the manager decides', pol('KH1001 is torn', [order('KH1001', [sheet], 25)], { has_photo: true }).policy.reason_code === 'late_claim', 0);
  check('SUP-4 policy: an open return for the same order -> a person', pol('KH1001 broken, refund', [order('KH1001', [sheet], 2)], {}, [{ record_key: 'RET-1', order_key: 'KH1001', status: 'waiting_proof' }]).policy.reason_code === 'already_open', 0);
  check('SUP-4 policy: above Rs 5,000 the manager decides', !!pol('KH1001 not needed', [order('KH1001', [{ name: 'Winter quilt king', category: 'bedding', price: 6499, qty: 1 }], 2)]).policy.exception, 0);

  const DEC = code('SUP4_SUB_10', 'Read the decision');
  const dec = (decision, rec, dryRun) => run(DEC, [{ settings: S, now, test_mode: !dryRun, policy: { next: 'recommend', rec, amount: 1450 }, approval: { decision, by: 'Asha' }, outbound: {},
    return_row: { record_key: 'RET-1', order_key: 'KH1001', customer_email: 'a@example.com' } }])[0];
  let x = dec('approved', 'return_refund');
  check('SUP-4 decide: an approved refund is a request row for Finance (status requested), never a payment', x.store_request.action === 'insert' && x.store_request.table === 'refunds' && x.store_request.data.status === 'requested' && x.store_request.data.approved_by === 'Asha', x.store_request);
  x = dec('approved', 'return_refund', true);
  check('SUP-4 decide: a dry run reaches no customer, so Finance gets no request and the case stays open', S.dry_run === true && x.store_request.action === 'find' && x.return_row.status === 'with_person' && !x.return_row.decision, x);
  check('SUP-4 decide: a rejected case asks Finance for nothing and sends nothing', dec('rejected', 'return_refund').store_request.action === 'find' && dec('rejected', 'return_refund').outbound.cancelled === true, 0);
  check('SUP-4 decide: an approved exchange asks Finance for nothing', dec('approved', 'exchange').store_request.action === 'find', 0);
}

// ---------------- SUP-2 hand-over
{
  const S = JSON.parse(find('SUP2_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const HO = code('SUP2_SUB_10', 'Check who takes it');
  const ho = (topic, handoff, joined, test) => run(HO, [{ settings: S, test_mode: !!test, raw: test ? { handoff } : {}, triage: { topic }, ticket: { joined: !!joined }, record_id: 'M1', draft: { text: 'ack' } }])[0];
  check('SUP-2 hand-over: off by default in Config (no other system is assumed)', S.triage.handoff.status === false && S.triage.handoff.refund_or_return === false && ho('status').handoff_to === '', 0);
  check('SUP-2 hand-over: status -> SUP-1, refund or return -> SUP-4 when switched on', ho('status', { status: true }, false, true).handoff_to === 'SUP-1' && ho('refund_or_return', { refund_or_return: true }, false, true).handoff_to === 'SUP-4', 0);
  check('SUP-2 hand-over: a ticket joined to an open one is not handed over again; other topics never', ho('status', { status: true }, true, true).handoff_to === '' && ho('billing', { status: true, billing: true }, false, true).handoff_to === '', 0);
  check('SUP-2 hand-over: the Config carries SUP-1 and SUP-4 sections and templates', !!S.status && !!S.returns && !!S.templates.sup1_order && !!S.templates.sup4_refuse, 0);
}

// ---------------- OPS-1
{
  const S = JSON.parse(find('OPS1_MAIN_02').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const PL = code('OPS1_SUB_10', 'List what to change');
  const map = S.sync.maps[0];
  const pl = (src, tgt, matches, dry) => run(PL, [{ settings: Object.assign({}, S, { dry_run: !!dry }), test_mode: !dry, now: '2027-03-10T00:00:00.000Z', map, _left_keys: src.map(r => r.record_key), _src: src, _tgt: tgt, matches }]);
  const a = { record_key: 'A1', name: 'Asha Rao', email: 'asha@x.com', phone: '9820011111', gstin: '', address: 'Pune', credit_days: '', updated_at: '2027-03-05T00:00:00Z' };
  const b = { record_key: 'B1', name: 'Asha Rao', email: 'ASHA@x.com', phone: '9820099999', gstin: '27AAKCK4821M1Z4', address: 'Mumbai', credit_days: '30', updated_at: '2027-03-01T00:00:00Z' };
  let out = pl([a], [b], [{ left_key: 'A1', status: 'sure', right_keys: ['B1'] }]); let p = out[0].plan;
  check('OPS-1 plan: phone goes source to target, GSTIN and credit days target to source, newest address wins; email case is not a change',
    p.changes.some(c => c.side === 'target' && c.field === 'phone' && c.new === '9820011111') && p.changes.some(c => c.side === 'source' && c.field === 'gstin')
    && p.changes.some(c => c.side === 'target' && c.field === 'address' && c.new === 'Pune') && !p.changes.some(c => c.field === 'email'), p.changes);
  p = pl([Object.assign({}, a, { name: 'Asha R' })], [b], [{ left_key: 'A1', status: 'sure', right_keys: ['B1'] }])[0].plan;
  check('OPS-1 plan: a name the map leaves to a person is reported, not written', p.conflicts.length === 1 && !p.changes.some(c => c.field === 'name'), p.conflicts);
  p = pl([a], [b], [{ left_key: 'A1', status: 'unmatched', right_keys: [] }])[0].plan;
  check('OPS-1 plan: no match -> created in the target with the source key, never the target-owned fields', p.creates.length === 1 && p.creates[0].record_key === 'BK-A1' && p.creates[0].credit_days === undefined, p.creates);
  p = pl([a], [b], [{ left_key: 'A1', status: 'maybe', right_keys: ['B1', 'B2'] }])[0].plan;
  check('OPS-1 plan: a duplicate is reported and nothing is written or created', p.duplicates.length === 1 && !p.changes.length && !p.creates.length, p);
  p = pl([a], [b, { record_key: 'B9', email: 'z@x.com' }], [{ left_key: 'A1', status: 'sure', right_keys: ['B1'] }])[0].plan;
  check('OPS-1 plan: a target record with no source is reported missing, never deleted', p.missing_in_source.join() === 'B9', p.missing_in_source);
  out = pl([a], [b], [{ left_key: 'A1', status: 'sure', right_keys: ['B1'] }], true);
  check('OPS-1 plan: dry run writes nothing', out.length === 1 && out[0].store_request.action === 'find', out[0].store_request);
  out = pl([a], [Object.assign({}, b, { phone: a.phone, address: a.address })], [{ left_key: 'A1', status: 'sure', right_keys: ['B1'] }]);
  check('OPS-1 plan: never a delete in the writes', out.every(x => x.store_request.action !== 'delete'), 0);
}

// ---------------- SAL-4
{
  const S = JSON.parse(find('SAL4_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const PR = code('SAL4_SUB_10', 'Work out the price');
  const list = [{ record_key: 'logo', name: 'Logo design', unit: 'design', price: '15000', tax_rate: '18', min_qty: '', min_charge: '', bundle_qty: '', bundle_price: '', cost: '6000' },
    { record_key: 'post', name: 'Social media post', unit: 'post', price: '1499.50', tax_rate: '18', min_qty: '4', min_charge: '', bundle_qty: '12', bundle_price: '15000', cost: '500' },
    { record_key: 'brochure', name: 'Printed brochures (100)', unit: 'pack', price: '2333.33', tax_rate: '12', min_qty: '', min_charge: '5000', bundle_qty: '', bundle_price: '', cost: '' }];
  const pr = (req) => run(PR, [{ settings: S, now: '2027-03-10T05:00:00.000Z', req: Object.assign({ name: 'Asha', email: 'a@x.com', service: 'Website build', items: [] }, req), _list: list, _quotes: [], store_result: { rows: [] } }])[0];
  let r = pr({ items: [{ item: 'Logo design', qty: 1 }] });
  check('SAL-4 price: one item, 18% split CGST/SGST, total rounded to the rupee', r.quote.ok && r.quote.totals.taxable === 1500000 && r.quote.totals.cgst === 135000 && r.quote.totals.total === 1770000 && r.quote.quote_no && r.quote.version === 1, r.quote.totals);
  r = pr({ items: [{ item: 'post', qty: 14 }] });
  check('SAL-4 price: a bundle of 12 plus 2 single posts', r.quote.lines[0].amount === 1500000 + 2 * 149950, r.quote.lines[0]);
  r = pr({ items: [{ item: 'post', qty: 2 }] });
  check('SAL-4 price: below the minimum quantity -> the minimum, noted', r.quote.lines[0].qty === 4 && /minimum 4/.test(r.quote.lines[0].note), r.quote.lines[0]);
  r = pr({ items: [{ item: 'Printed brochures (100)', qty: 1 }] });
  check('SAL-4 price: below the minimum charge -> the minimum charge, GST at the item rate (12%)', r.quote.lines[0].amount === 500000 && r.quote.lines[0].tax === 60000, r.quote.lines[0]);
  r = pr({ items: [{ item: 'Logo design', qty: 1 }, { item: 'Website hosting', qty: 1 }] });
  check('SAL-4 price: an item not on the list stops the quote and is named', r.quote.ok === false && r.quote.missing.join() === 'Website hosting', r.quote);
  r = pr({ items: [{ item: 'Logo design', qty: 1 }], discount_pct: 15, rush: true, travel_km: 25 });
  check('SAL-4 price: discount, rush on the work after discount, travel beyond 10 km; a discount over 10% names the owner',
    r.quote.totals.discount === 225000 && r.quote.lines.find(l => l.key === 'rush').amount === 255000 && r.quote.lines.find(l => l.key === 'travel').amount === 18000 && r.quote.flags.some(f => /owner/.test(f)), r.quote);
  r = pr({ items: [{ item: 'Logo design', qty: 1 }], customer_state: 'Karnataka' });
  check('SAL-4 price: another state -> IGST, no CGST or SGST', r.quote.totals.igst === 270000 && r.quote.totals.cgst === 0, r.quote.totals);
  const r2 = run(PR, [{ settings: S, now: '2027-03-12T05:00:00.000Z', req: { name: 'Asha', email: 'a@x.com', service: 'Website build', items: [{ item: 'logo', qty: 1 }] }, _list: list,
    _quotes: [{ record_key: 'Q-2703-0001-v1', quote_no: 'Q-2703-0001', version: '1', lead_email: 'a@x.com', service: 'Website build', status: 'sent' }], store_result: { rows: [] } }])[0];
  check('SAL-4 price: an open quote for the same lead and service -> version 2 of the same number', r2.quote.quote_no === 'Q-2703-0001' && r2.quote.version === 2 && r2.quote.previous === 'Q-2703-0001-v1', r2.quote);
  const CA = code('SAL4_SUB_11', 'Check the quote');
  const ca = (q) => run(CA, [{ settings: S, now: '2027-03-20T05:00:00.000Z', store_result: { rows: q ? [q] : [] } }])[0].stop;
  check('SAL-4 accept: only a sent, latest, unexpired quote', ca({ status: 'sent', valid_until: '2027-03-25' }) === '' && /newer version/.test(ca({ status: 'superseded', superseded_by: 'v2' }))
    && /expired/.test(ca({ status: 'sent', valid_until: '2027-03-19' })) && /not valid/.test(ca(null)), 0);
}

// ---------------- OPS-3
{
  const S = JSON.parse(find('OPS3_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const CK = code('OPS3_SUB_10', 'Check the order');
  const stock = [{ record_key: 'A', name: 'Sheet', on_hand: '5', reserved: '2', daily_sales: '1', lead_days: '1', safety_days: '0', cover_days: '5', min_order: '2', unit_cost: '100', supplier: 'S' },
    { record_key: 'B', name: 'Towel', on_hand: '50', reserved: '0', daily_sales: '1', lead_days: '2', safety_days: '1', cover_days: '5', min_order: '2', unit_cost: '50', supplier: 'S' }];
  const ck = (o, orders, pos) => run(CK, [{ settings: S, now: '2027-03-10T05:00:00.000Z', order: Object.assign({ order_no: 'KH1', name: 'A', email: 'a@x.com', phone: '9820011111',
    address: 'Flat 2, Lane 3, Kothrud, Pune 411038', pin: '', payment: 'prepaid', payment_status: 'paid', items: [{ sku: 'B', qty: 1 }], total: 899 }, o), _orders: orders || [], _stock: stock, store_result: { rows: pos || [] } }])[0];
  check('OPS-3 check: paid prepaid order with stock -> placed, stock reserved, packing task', ck({}).check.ok && ck({})._writes.some(w => w.table === 'tasks') && ck({})._writes.some(w => w.table === 'stock' && w.data.reserved === '1'), 0);
  check('OPS-3 check: payment not confirmed -> held', ck({ payment_status: 'pending' }).check.hold.includes('payment not confirmed'), 0);
  check('OPS-3 check: cash order with an address without PIN or number -> held', ck({ payment: 'cod', address: 'Near temple, Pune' }).check.hold.some(h => /address/.test(h)), 0);
  check('OPS-3 check: +91 and leading 0 are fine; 5 as the first digit is not', ck({ payment: 'cod', phone: '+91 98200 11111' }).check.ok && ck({ payment: 'cod', phone: '09820011111' }).check.ok && !ck({ payment: 'cod', phone: '5820011111' }).check.ok, 0);
  check('OPS-3 check: an earlier return to origin holds a cash order', !ck({ payment: 'cod' }, [{ customer_email: 'a@x.com', status: 'returned_to_origin' }]).check.ok, 0);
  const x = ck({ items: [{ sku: 'A', qty: 4 }, { sku: 'B', qty: 1 }] });
  check('OPS-3 check: one short line holds the whole order and reserves nothing', !x.check.ok && !x._writes.some(w => w.table === 'stock'), x.check);
  const y = ck({ items: [{ sku: 'A', qty: 2 }] });
  check('OPS-3 check: stock left at the reorder point -> one draft purchase order; none when one is open', y.reorder.length === 1 && y.reorder[0].sku === 'A' && ck({ items: [{ sku: 'A', qty: 2 }] }, [], [{ sku: 'A', status: 'draft', po_no: 'PO-1' }]).reorder.length === 0, y.reorder);
  check('OPS-3 check: a repeated order number writes nothing', ck({}, [{ record_key: 'KH1' }])._writes.length === 0, 0);
}

// ---------------- OPS-4
{
  const S = JSON.parse(find('OPS4_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const MP = code('OPS4_SUB_10', 'Make the plan');
  const staff = [{ record_key: 'S1', name: 'Amit', skills: 'ac_service,electrical', shift_start: '09:00', shift_end: '18:00', leave: '', home_pin: '411038', max_jobs: '3' },
    { record_key: 'S2', name: 'Bilal', skills: 'plumbing', shift_start: '09:00', shift_end: '18:00', leave: '2027-03-11', home_pin: '411001', max_jobs: '6' }];
  const job = (k, skill, ws, we, min, pin, pr) => ({ record_key: k, skill, window_start: ws, window_end: we, minutes: String(min), pin: pin || '411038', priority: String(pr || 2), status: 'open' });
  const mp = (jobs) => run(MP, [{ settings: S, plan_date: '2027-03-11', _jobs: jobs, store_result: { rows: staff } }])[0].plan;
  let p = mp([job('J1', 'ac_service', '10:00', '13:00', 60), job('J2', 'ac_service', '10:00', '13:00', 60)]);
  check('OPS-4 plan: two jobs in one window for one person do not overlap (travel and buffer between)', p.assigned.length === 2 && p.assigned[1].start >= '11:20', p.assigned);
  p = mp([job('J1', 'plumbing', '10:00', '12:00', 60)]);
  check('OPS-4 plan: the only plumber is on leave -> not placed, with the reason', p.unassigned[0].reason.includes('leave'), p);
  p = mp([job('J1', 'carpentry', '10:00', '12:00', 60)]);
  check('OPS-4 plan: nobody has the skill -> not placed, with the reason', /skill/.test(p.unassigned[0].reason), p);
  p = mp([job('J1', 'electrical', '07:00', '08:30', 60)]);
  check('OPS-4 plan: a window before the shift -> not placed (never outside the window)', p.unassigned.length === 1 && /window/.test(p.unassigned[0].reason), p);
  p = mp([1, 2, 3, 4].map(i => job('J' + i, 'electrical', '09:00', '18:00', 30)));
  check('OPS-4 plan: at most max_jobs per person', p.assigned.length === 3 && /most jobs/.test(p.unassigned[0].reason), p);
  p = mp([job('L', 'ac_service', '09:00', '18:00', 60, '411038', 3), job('H', 'ac_service', '09:00', '10:30', 60, '411038', 1)]);
  check('OPS-4 plan: a high-priority job is placed first', p.assigned[0].job === 'H', p.assigned);
}

// ---------------- OPS-5
{
  const S = JSON.parse(find('OPS5_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const RA = code('OPS5_SUB_10', 'Check the must-haves');
  const cv = ['Asha Rao', 'asha@x.com | +91 98200 11111', 'Gender: Female', 'Date of Birth: 01/02/1995', 'Location: Kothrud, Pune', 'Accountant with 4 years of experience.',
    '- Filed monthly GSTR-1 and GSTR-3B for 40 clients.', 'B.Com, Pune University', 'Tally Prime certified (2021).', 'Notice period: one month'].join('\n');
  const ra = (o) => run(RA, [{ settings: S, now: '2027-03-15T05:00:00.000Z', raw: Object.assign({ name: 'Asha Rao', email: 'asha@x.com', role: 'Accountant', consent: 'yes', cv_text: cv }, o || {}) }])[0];
  let r = ra();
  check('OPS-5 read: gender, birth date and college lines removed; name, email and phone masked', !/Female|1995|University|Asha|asha@x|98200/.test(r.scr.text) && r.scr.removed.length === 3, r.scr.text);
  check('OPS-5 read: must-haves by rules (Pune, one month = 30 days, 4 years, Tally)', r.scr.must.every(m => m.status === 'pass'), r.scr.must);
  check('OPS-5 read: a nice-to-have found by words carries the CV line', r.scr.nice.find(n => n.key === 'gst').quote.includes('GSTR-1'), r.scr.nice);
  check('OPS-5 read: no notice period in the CV -> unknown (a person checks), not a knock-out', ra({ cv_text: cv.replace('Notice period: one month', '') }).scr.must.find(m => m.key === 'notice').status === 'unknown', 0);
  check('OPS-5 read: 3 months notice -> fail', ra({ cv_text: cv.replace('one month', '3 months') }).scr.must.find(m => m.key === 'notice').status === 'fail', 0);
  check('OPS-5 read: no consent -> stop, nothing scored', ra({ consent: '' }).stop === 'no consent', 0);
  const SC = code('OPS5_SUB_10', 'Score the points');
  const base = ra(); base.llm = { data: { points: [{ key: 'tds', quote: 'Handled TDS for all vendors every quarter.' }, { key: 'recon', quote: 'Filed monthly GSTR-1 and GSTR-3B for 40 clients.' }] } };
  const sc = run(SC, [base])[0];
  check('OPS-5 score: a quote not in the CV is dropped; a CV line already proving another point is not used twice', !JSON.parse(sc.cand.evidence).some(e => e.key === 'tds' || e.key === 'recon') && sc.cand.model_dropped === '2', sc.cand);
}

// ---------------- MKT-3
{
  const S = JSON.parse(find('MKT3_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const CR = code('MKT3_SUB_10', 'Check the draft');
  const rules = [{ kind: 'banned', channel: 'all', value: 'cheap', fix: 'good value' }, { kind: 'required', channel: 'instagram', value: '#KaveriHome' },
    { kind: 'claim', channel: 'all', value: 'guaranteed', fix: 'say what it covers' }, { kind: 'name', channel: 'all', value: 'Kavery=>Kaveri' },
    { kind: 'max_links', channel: 'instagram', value: '0' }, { kind: 'alt_text', channel: 'instagram', value: '' }];
  const cr = (d) => run(CR, [{ settings: Object.assign({}, S, { brand: Object.assign({}, S.brand, { use_model: false }) }), brand_request: d, store_result: { rows: rules } }])[0].brand_issues;
  let x = cr({ channel: 'instagram', text: 'Cheap sheets at Kavery, comfort guaranteed. https://x.example.com', has_image: true, alt_text: '' });
  const k = x.map(i => i.kind).sort().join(',');
  check('MKT-3 rules: banned, claim, name, required line, link, alt text: each with a quote or what to add', k === 'alt text,banned word,claim,links,name spelling,required line', x);
  check('MKT-3 rules: a quote is the draft\'s own words; the fix says exactly what to change', x.find(i => i.kind === 'banned word').quote === 'Cheap' && /Kaveri/.test(x.find(i => i.kind === 'name spelling').fix), x);
  check('MKT-3 rules: shouting and !!! are tone issues; an acronym like GST is not shouting', cr({ channel: 'linkedin', text: 'HUGE SALE TODAY. Come now!!!' }).filter(i => i.kind === 'tone').length === 2 && cr({ channel: 'linkedin', text: 'GST invoices for all FAQS' }).length === 0, 0);
  check('MKT-3 rules: a clean draft passes', cr({ channel: 'linkedin', text: 'New cotton sheets are in at Kaveri Home Store.' }).length === 0, 0);
  check('MKT-3 rules: "cheapest" is not the banned word "cheap"', !cr({ channel: 'linkedin', text: 'Not the cheapest, but they last.' }).some(i => i.kind === 'banned word'), 0);
}

// ---------------- MKT-2
{
  const S = JSON.parse(find('MKT2_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const W = code('MKT2_SUB_10', 'Pick what goes now');
  const at = (ist) => new Date(Date.parse(ist + ':00+05:30')).toISOString();
  const P = (k, o) => Object.assign({ record_key: k, channel: 'instagram', status: 'approved', approved_by: 'Sanika', plan_date: '2027-03-01', text: 'Fresh cotton sheets for summer nights ' + k, media_url: 'https://img.example.com/' + k + '.jpg' }, o);
  const go = (rows, now) => { const o = run(W, [{ settings: S, now, store_result: { rows } }]); return { keys: o.filter(x => x.publish_request).map(x => x.publish_request.post_key), plan: o[0].run_plan }; };
  check('MKT-2 plan: an approved post goes inside its window, after today\'s minute', go([P('A')], at('2027-03-01T12:55')).keys.join() === 'A', go([P('A')], at('2027-03-01T12:55')));
  check('MKT-2 plan: outside every window nothing goes', go([P('A')], at('2027-03-01T15:00')).keys.length === 0, 0);
  check('MKT-2 plan: a draft, or approved with no name, never goes', go([P('A', { status: 'draft' }), P('B', { approved_by: '' })], at('2027-03-01T12:55')).keys.length === 0, 0);
  check('MKT-2 plan: a post planned for a later day waits', go([P('A', { plan_date: '2027-03-02' })], at('2027-03-01T12:55')).keys.length === 0, 0);
  check('MKT-2 plan: one post per channel per day', go([P('A'), P('B', { status: 'posted', posted_at: at('2027-03-01T11:00'), text: 'Quilts' })], at('2027-03-01T20:50')).keys.length === 0, 0);
  check('MKT-2 plan: the gap holds (posted 10 hours ago)', go([P('A'), P('B', { status: 'posted', posted_at: at('2027-02-28T20:55'), text: 'Quilts' })], at('2027-03-01T12:55')).keys.length === 0, 0);
  const near = go([P('A', { text: 'Fresh cotton sheets for summer nights, now in five colours' }), P('B', { status: 'posted', posted_at: at('2027-02-26T12:00'), text: 'Fresh cotton sheets for summer nights, now in five colours!' })], at('2027-03-01T12:55'));
  check('MKT-2 plan: a near copy of a post from the last 14 days is held, with the reason', near.keys.length === 0 && near.plan.held[0].key === 'A' && /B/.test(near.plan.held[0].why), near);
  check('MKT-2 plan: the oldest planned post goes first, one per channel per run', go([P('B', { plan_date: '2027-02-27' }), P('A', { plan_date: '2027-02-28' })], at('2027-03-01T12:55')).keys.join() === 'B', 0);
}

// ---------------- MKT-5
{
  const C = code('MKT5_SUB_10', 'Add up the numbers');
  const m = (d, ch, k, v, post) => ({ date: d, channel: ch, metric: k, value: String(v), post_key: post || '' });
  const rows = [m('2027-02-10', 'instagram', 'reach', 1000), m('2027-02-10', 'instagram', 'engagements', 50), m('2027-02-28', 'instagram', 'followers', 900),
    m('2027-03-05', 'instagram', 'reach', 2000), m('2027-03-05', 'instagram', 'engagements', 300), m('2027-03-06', 'instagram', 'engagements', 90, 'POST-A'), m('2027-03-07', 'instagram', 'engagements', 20, 'POST-B'),
    m('2027-03-01', 'instagram', 'followers', 950), m('2027-03-31', 'instagram', 'followers', 980), m('2027-03-31', 'facebook', 'followers', 400), m('2027-03-09', 'facebook', 'clicks', 7)];
  const leads = [{ source_channel: 'instagram', first_contact_at: '2027-03-03T06:00:00.000Z' }, { source_channel: 'website', first_contact_at: '2027-03-30T06:00:00.000Z' }, { source_channel: 'website', first_contact_at: '2027-02-03T06:00:00.000Z' }];
  const o = run(C, [{ settings: {}, period: { from: '2027-03-01', to: '2027-03-31' }, _metrics: rows, store_result: { rows: leads } }])[0];
  const g = Object.fromEntries(o.report_request.metrics.map(x => [x.key, x]));
  check('MKT-5 numbers: the period before is the calendar month before', o.numbers.previous.from === '2027-02-01' && o.numbers.previous.to === '2027-02-28', o.numbers.previous);
  check('MKT-5 numbers: reach and engagements are sums; post-level engagements count once', g.reach.value === 2000 && g.engagements.value === 410 && g.reach.previous === 1000, g);
  check('MKT-5 numbers: engagement rate = engagements / reach, one decimal', g.rate.value === 20.5 && g.rate.previous === 5, g.rate);
  check('MKT-5 numbers: followers = the last value per channel, added up', g.followers.value === 1380 && g.followers.previous === 900, g.followers);
  check('MKT-5 numbers: leads by first contact date and by source', g.leads.value === 2 && g.leads.previous === 1 && o.report_request.sections[0].lines.join() === 'website: 1,instagram: 1' || o.report_request.sections[0].lines.join() === 'instagram: 1,website: 1', o.report_request.sections);
  check('MKT-5 numbers: posts ranked by their own engagements', o.report_request.rows.length === 2 && o.report_request.rank_by === 'engagements', o.report_request.rows);
  const K = code('MKT5_SUB_10', 'Check each line');
  const rep = { text: 'Kaveri marketing report - 2027-03-01 to 2027-03-31\n\nReach: 2,000 (+1,000, +100% vs 2027-02-01 to 2027-02-28)\nEngagement rate: 20.5% (+15.5%, +310% vs x)\n\nBest: POST-A (90 engagements)', metrics: [{ label: 'Reach', value: 2000, previous: 1000, change: 1000, change_pct: 100 }, { label: 'Engagement rate', value: 20.5, previous: 5, change: 15.5, change_pct: 310 }], best: 'POST-A' };
  const k = run(K, [{ settings: { reporting: { owner_email: 'o@example.com' } }, period: { from: '2027-03-01', to: '2027-03-31' }, report: Object.assign({}, rep), llm: { data: { observations: ['Reach doubled to 2,000.', 'March 2027 was a good month.', 'Engagement rate jumped to 20.5%.', 'Everyone loved it.'] } } }])[0];
  check('MKT-5 observations: kept only when they name a number in the report; a year is not such a number', k.observations[0] === 'Reach doubled to 2,000.' && k.observations[1] === 'Engagement rate jumped to 20.5%.' && k.obs_dropped === 2, k.observations);
  check('MKT-5 observations: the missing one is a fixed observation with the report\'s own numbers', k.observations.length === 3 && /310%|100%|POST-A/.test(k.observations[2]), k.observations);
  const k2 = run(K, [{ settings: { reporting: {} }, period: { from: '2027-03-01', to: '2027-03-31' }, report: Object.assign({}, rep), llm: { data: { observations: ['Reach fell to 2,000.', 'Reach rose 100% on the previous week.', 'Engagement rate improved to 20.5%.'] } } }])[0];
  check('MKT-5 observations: a wrong direction (fell when the table says rose) or a wrong comparison (week for a month) is dropped', k2.observations[0] === 'Engagement rate improved to 20.5%.' && k2.obs_dropped === 2, k2.observations);
  check('MKT-5 send: the report goes to the owner by email', k.outbound.to === 'o@example.com' && /Observations:/.test(k.outbound.text), k.outbound);
}

// ---------------- MKT-4
{
  const S = JSON.parse(find('MKT4_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const D = code('MKT4_SUB_10', 'Write the draft');
  const ups = [{ record_key: 'U1', date: '2027-03-10', kind: 'launch', title: 'New linen range', text: 'Pure linen sheets in six colours.', link: 'https://kaveri.example.com/linen' },
    { record_key: 'U2', date: '2027-03-20', kind: 'event', title: 'Holi sale weekend', text: '15 to 17 March, 10% off cushions.', link: '' },
    { record_key: 'U0', date: '2027-02-20', kind: 'win', title: 'Old February win', text: 'Not this month.', link: '' }];
  const posts = [{ record_key: 'P1', status: 'posted', posted_at: '2027-03-05T07:00:00.000Z', idea: 'how to wash cotton', text: 'Wash cotton cold, dry in shade.', url: 'https://instagram.example.com/p/1' },
    { record_key: 'P2', status: 'approved', posted_at: '', idea: 'not posted', text: 'x' }];
  const tickets = [{ topic: 'how_to', person_key: 'P-1', subject: 'Do you deliver to Nashik?', received_at: '2027-03-02T05:00:00.000Z' }, { topic: 'how_to', person_key: 'P-2', subject: 'Re: do you deliver to Nashik?', received_at: '2027-03-12T05:00:00.000Z' }, { topic: 'billing', subject: 'Refund', received_at: '2027-03-12T05:00:00.000Z' }];
  const ctx = { settings: S, test_mode: true, raw: {}, period: { from: '2027-03-01', to: '2027-03-31' }, _posts: posts, _updates: ups, store_result: { rows: tickets } };
  const out = run(D, [ctx]); const nl = out[0].nl;
  check('MKT-4 draft: the main story is the month\'s launch; only this month\'s material; unposted posts left out', nl.ok && nl.main === 'U1' && nl.material.sort().join() === 'P1,U1,U2', nl);
  check('MKT-4 draft: the most asked question, a call to action and three subject lines', nl.faq === 'Do you deliver to Nashik?' && nl.subjects.length === 3 && nl.text.includes(S.newsletter.cta), nl);
  check('MKT-4 draft: one item per link to check', out.length === 2 && out.map(o => o._link).sort().join() === 'https://instagram.example.com/p/1,https://kaveri.example.com/linen', out.map(o => o._link));
  const none = run(D, [Object.assign({}, ctx, { _posts: [], _updates: [], store_result: { rows: [] } })]);
  check('MKT-4 draft: no material -> no newsletter (nothing is made up)', none.length === 1 && none[0].nl.ok === false, none[0].nl);
  const F = code('MKT4_SUB_10', 'Fix the links');
  const fx = run(F, out.map(o => ({})), { 'Write the draft': out.map(o => Object.assign({}, o, { raw: { link_status: { 'https://kaveri.example.com/linen': 404 } } })) })[0];
  check('MKT-4 links: a broken link is taken out of the draft and listed; a good one stays', fx.nl.broken.join() === 'https://kaveri.example.com/linen' && !fx.nl.text.includes('kaveri.example.com/linen') && fx.nl.text.includes('instagram.example.com/p/1'), fx.nl);
  check('MKT-4 links: the brand check gets the fixed draft on the email channel', fx.brand_request.channel === 'email' && fx.brand_request.text === fx.nl.text, fx.brand_request);
  const T = code('MKT4_SUB_10', 'Prepare the email');
  const t = run(T, [Object.assign({}, fx, { brand_check: { result: 'pass', issues: [] } })])[0];
  check('MKT-4 send: the draft goes only to the owner, never to a list', t.outbound.to === S.newsletter.owner_email && /Subject options/.test(t.outbound.text), t.outbound);
}

// ---------------- MKT-1
{
  const S = JSON.parse(find('MKT1_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const seg = (i, text) => ({ start: i * 30, end: i * 30 + 30, text });
  const segs = [seg(0, 'Hi everyone, welcome to the Kaveri podcast, please subscribe.'), seg(1, 'So yeah, it was a busy week at the store and the weather was nice.'),
    seg(2, 'The biggest mistake I made in my first year was buying 400 bedsheets in one colour, and you should never do that.'),
    seg(3, 'Our cheap towels sell fast and they are guaranteed to last ten years if you wash them right.'),
    seg(4, 'Here is the rule we follow now: order small, watch what sells in the first two weeks, then reorder.'),
    seg(5, 'Anyway, let me tell you about lunch.'), seg(6, 'Most people wash linen too hot; you should use cold water and dry it in the shade for twice the life.'),
    seg(7, 'Thanks for listening, see you next week.')];
  const rules = [{ kind: 'banned', channel: 'all', value: 'cheap' }, { kind: 'claim', channel: 'all', value: 'guaranteed' }];
  const A = code('MKT1_SUB_10', 'Score each line');
  const a = run(A, [{ settings: S, rec: { key: 'R1', title: 'Shop talk', speaker: 'Meera' }, transcript: { ok: true, segments: segs, minutes: 4 }, store_result: { rows: rules } }])[0];
  const sc = Object.fromEntries(a._scored.map(x => [x.n, x]));
  check('MKT-1 score: welcome and goodbye are filler; a line with a banned or claim word is marked risky', sc[1].filler && sc[8].filler && sc[4].risk.length === 2, a._scored);
  check('MKT-1 score: a lesson with a number scores above small talk', sc[3].score >= 4 && sc[2].score < 2 && sc[6].score < 2, a._scored.map(x => [x.n, x.score]));
  check('MKT-1 ask: 3 moments per 10 minutes, at least 1 (4 minutes -> 2); the model sees numbered, timed segments', a._want === 2 && /\[3\] \(1:00\)/.test(a.llm_request.user), a._want);
  const P = code('MKT1_SUB_10', 'Pick the moments');
  const pick = (model) => run(P, [Object.assign({}, a, { now: '2027-03-01T05:00:00.000Z', _want: 3, llm: { data: { moments: model } } })]);
  let o = pick([{ n: 4, title: 'Towels that last' }, { n: 1, title: 'Welcome' }, { n: 99, title: 'Made up' }, { n: 3, title: 'Do not buy 400 sheets in one colour' }]);
  check('MKT-1 pick: risky, filler and made-up segments are refused; a good pick stays with its title', o[0].moment.n === 3 && o[0].moment.title === 'Do not buy 400 sheets in one colour' && o[0].moments_dropped === 3, o.map(x => x.moment));
  check('MKT-1 pick: the rules fill up to the wanted number, never next to another pick', o.length === 3 && o.map(x => x.moment.n).join() === '3,5,7', o.map(x => x.moment.n));
  check('MKT-1 pick: the quote is the whole transcript segment, with its time', o[0].moment.quote === segs[2].text && o[0].moment.time === '1:00', o[0].moment);
  check('MKT-1 pick: one post a day from tomorrow', o.map(x => x.moment.plan_date).join() === '2027-03-02,2027-03-03,2027-03-04', o.map(x => x.moment.plan_date));
  o = pick([]);
  check('MKT-1 pick: with no model answer the rules alone pick, and a weak line is never added', o.map(x => x.moment.n).join() === '3,5,7' && o.every(x => x.moment.by === 'rules'), o.map(x => x.moment));
  const W = code('MKT1_SUB_11', 'Write the draft');
  const d = run(W, [{ settings: S, rec: { key: 'R1', title: 'Shop talk', speaker: 'Meera' }, moment: o[0].moment }])[0];
  check('MKT-1 draft: title, the exact quote, speaker, recording and time; sent to the brand check', d.post_draft.text.includes('"' + segs[2].text + '"') && /Meera, Shop talk \(1:00\)/.test(d.post_draft.text) && d.brand_request.text === d.post_draft.text, d.post_draft);
  const V = code('MKT1_SUB_11', 'List what to save');
  const v = run(V, [Object.assign({}, d, { now: '2027-03-01T05:00:00.000Z', brand_check: { result: 'pass', issues: [] }, approval: { decision: 'rejected', final_text: '' } })])[0];
  check('MKT-1 save: a rejected draft is saved as rejected with no approver; it can never be posted', v.store_request.data.status === 'rejected' && v.store_request.data.approved_by === '', v.store_request.data);
}

// ---------------- SAL-5
{
  const S = JSON.parse(find('SAL5_MAIN_01').nodes.find(n => n.name === 'Config').parameters.jsonOutput).settings;
  const C = code('SAL5_SUB_10', 'Tidy the rows');
  const rows = [{ Company: 'Smile Dental', Website: 'https://www.smiledental.example.com/home', Email: 'Dr.Rao@smiledental.example.com', 'First name': 'Anil Rao', City: 'Pune', Industry: 'Dental clinic', Staff: '12' },
    { company: 'Big Dental', website: 'bigdental.example.com', email: 'hi@bigdental.example.com', city: 'Pune', industry: 'dental clinic', employees: '400' },
    { company: 'Mumbai Eye', website: 'mumbaieye.example.com', email: 'a@mumbaieye.example.com', city: 'Mumbai', industry: 'eye clinic', employees: '8' },
    { company: 'Smile Dental again', website: 'smiledental.example.com', email: 'other@smiledental.example.com', city: 'pune', industry: 'dental clinic', employees: '12' },
    { company: 'Known Physio', website: 'knownphysio.example.com', email: 'desk@knownphysio.example.com', city: 'pune', industry: 'physiotherapy clinic', employees: '6' },
    { company: 'Gmail Skin', website: '', email: 'skinclinic@gmail.com', city: 'pune', industry: 'skin clinic', employees: '5' },
    { company: 'Stopped Eye', website: 'stoppedeye.example.com', email: 'x@stoppedeye.example.com', city: 'pune', industry: 'eye clinic', employees: '9' },
    { company: 'No Mail Dental', website: 'nomail.example.com', email: '', city: 'pune', industry: 'dental clinic', employees: '9' },
    { company: 'Old Prospect', website: 'oldprospect.example.com', email: 'o@oldprospect.example.com', city: 'pune', industry: 'eye clinic', employees: '9' }];
  const c = run(C, [{ settings: S, file_kind: 'none', raw: { rows } }], { 'Look for a file': [{ settings: S, file_kind: 'none', raw: { rows } }] })[0];
  check('SAL-5 rows: any column names; the key is the website domain; a gmail address gives no company domain', c.rows[0].key === 'smiledental.example.com' && c.rows[0].email === 'dr.rao@smiledental.example.com' && c.rows[0].first_name === 'Anil' && c.rows[0].employees === 12 && c.rows[5].key === 'skinclinic@gmail.com', c.rows.slice(0, 1).concat(c.rows[5]));
  const SR = code('SAL5_SUB_10', 'Check each company');
  const leads = [{ email: 'owner@knownphysio.example.com' }, { email: 'someone@gmail.com' }];
  const o = run(SR, [Object.assign({}, c, { now: '2027-03-01T05:00:00.000Z', _leads: leads, _prospects: [{ record_key: 'oldprospect.example.com' }], store_result: { rows: [{ record_key: 'stoppedeye.example.com', domain: 'stoppedeye.example.com' }] } })]);
  const why = Object.fromEntries(o[0].import.skipped.map(x => [x.row, x.why]));
  check('SAL-5 sort: outside the filters by staff and by city; no email', /400 staff/.test(why[2]) && /city/.test(why[3]) && why[8] === 'no valid email', why);
  check('SAL-5 sort: twice in the list; already a lead by company domain; a lead on gmail does not block another gmail company', why[4] === 'twice in this list' && why[5] === 'already a lead' && !why[6], why);
  check('SAL-5 sort: opted out before; already on the prospect list', why[7] === 'opted out before' && why[9] === 'already in the prospect list', why);
  check('SAL-5 sort: new rows saved as new, skipped saved with the reason, copies not saved twice', o.length === 7 && o.filter(x => x.store_request.data.status === 'new').length === 2, o.map(x => x.store_request.data.record_key + ':' + x.store_request.data.status));
  const PK = code('SAL5_SUB_11', "Pick today's list");
  const P = (k, o2) => Object.assign({ record_key: k, email: k + '@x.example.com', status: 'new', created_at: '2027-03-01T00:00:00.000Z', touches: '0' }, o2);
  // Two steps: mark who wrote back (from the leads list), then pick.
  const day = (ps, opts, cap, wrote) => { const seen = run(code('SAL5_SUB_11', 'Find who answered'), [{ settings: Object.assign({}, S, { outbound: Object.assign({}, S.outbound, { daily_cap: cap || 3 }) }), now: '2027-03-08T04:40:00.000Z', _prospects: ps, _optouts: opts || [], store_result: { rows: wrote || [] } }]);
    return run(PK, seen, { 'Find who answered': seen }); };
  let d = day([P('a'), P('b'), P('c'), P('d'), P('f', { status: 'sent', touches: '1', next_touch_at: '2027-03-07T00:00:00.000Z', last_sent_at: '2027-03-03T05:00:00.000Z' })]);
  check('SAL-5 day: the due follow-up goes first, then new ones, up to the cap', d.map(x => x.prospect.record_key).join() === 'f,a,b', d.map(x => x.prospect && x.prospect.record_key));
  d = day([P('a'), P('b', { status: 'sent', touches: '1', last_sent_at: '2027-03-08T04:00:00.000Z' }), P('c', { status: 'sent', touches: '1', last_sent_at: '2027-03-08T04:10:00.000Z' }), P('e')]);
  check('SAL-5 day: messages already sent today count against the cap', d.map(x => x.prospect.record_key).join() === 'a', d.map(x => x.prospect && x.prospect.record_key));
  d = day([P('a'), P('b', { status: 'opted_out' }), P('c', { status: 'sent', touches: '2', next_touch_at: '' }), P('g', { status: 'sent', touches: '1', next_touch_at: '2027-03-07T00:00:00.000Z' })], [{ email: 'a@x.example.com' }, { record_key: 'g' }]);
  check('SAL-5 day: opted out (by email, by key or status) and after the last touch: never picked', d.length === 1 && d[0]._none === true, d.map(x => x.prospect && x.prospect.record_key));
  const due = { status: 'sent', touches: '1', last_sent_at: '2027-03-03T05:00:00.000Z', next_touch_at: '2027-03-07T00:00:00.000Z' };
  d = day([P('a.example', due), P('b.example', due), P('c.example', due)], [], 9, [{ email: 'boss@a.example', last_inbound_at: '2027-03-04T05:00:00.000Z' }, { email: 'boss@b.example', last_inbound_at: '2027-02-04T05:00:00.000Z' }, { email: 'someone@gmail.com', last_inbound_at: '2027-03-04T05:00:00.000Z' }]);
  check('SAL-5 day: a company that wrote back after our note is left out; one that wrote before it is not', d.map(x => x.prospect.record_key).join() === 'b.example,c.example', d.map(x => x.prospect && x.prospect.record_key));
  const F = code('SAL5_SUB_12', 'Write the note');
  const page = '<html><head><title>Smile Dental</title><script>var x = "We have 99 branches since 1900 in every city";</script></head><body><nav>Home About Login</nav>' +
    '<h1>Gentle care for the whole family!</h1><p>We use cookies to improve your visit, see our privacy policy for 2024.</p>' +
    '<p>We opened our second clinic in Baner in 2025 and now see 60 patients a week.</p><p>Book now on WhatsApp!</p></body></html>';
  const pr = { record_key: 'smiledental.example.com', company: 'Smile Dental', first_name: 'Anil', email: 'dr.rao@smiledental.example.com', industry: 'dental clinic', city: 'pune', status: 'new', touches: '0' };
  const f = run(F, [{}], { 'Choose the page': [{ settings: S, test_mode: true, is_follow_up: false, _fetch: false, page_html: page, prospect: pr }] })[0];
  check('SAL-5 fact: the most specific sentence from the page text; scripts, cookie lines and slogans never count', f.fact === 'We opened our second clinic in Baner in 2025 and now see 60 patients a week', f.fact);
  check('SAL-5 message: quotes the fact, one reason for the trade, the offer, a stop line; goes to a person first', f.message.includes('"' + f.fact + '."') && f.message.includes(S.outbound.reasons['dental clinic']) && f.message.includes(S.outbound.stop_line) && f.draft.needs_approval && f.outbound.to === pr.email, f.message);
  const nf = run(F, [{}], { 'Choose the page': [{ settings: S, test_mode: true, is_follow_up: false, _fetch: false, page_html: '<h1>Welcome!</h1><p>Call now.</p>', prospect: pr }] })[0];
  check('SAL-5 fact: no specific sentence -> no message at all', nf.has_message === false && nf.message === '', nf.message);
  const fu = run(F, [{}], { 'Choose the page': [{ settings: S, test_mode: true, is_follow_up: true, _fetch: false, page_html: '', prospect: Object.assign({}, pr, { status: 'sent', touches: '1', fact: 'We opened our second clinic in Baner in 2025' }) }] })[0];
  check('SAL-5 follow-up: reuses the fact and keeps the stop line', fu.message.includes('"We opened our second clinic in Baner in 2025."') && fu.message.includes('stop') && /follow-up/.test(fu.outbound.subject), fu.message);
  const SV = code('SAL5_SUB_12', 'Note what happened');
  const sv = run(SV, [Object.assign({}, f, { now: '2027-03-08T04:40:00.000Z', approval: { decision: 'rejected' }, outbound: Object.assign({}, f.outbound, { cancelled: true }) })])[0];
  check('SAL-5 save: a rejected message is never sent and the prospect is not picked again', sv.store_request.data.status === 'rejected' && sv.store_request.data.touches === '0' && sv.touch.to === '', sv.store_request.data);
  const sv2 = run(SV, [Object.assign({}, f, { now: '2027-03-08T04:40:00.000Z', approval: { decision: 'approved', by: 'Sanika' }, sent: { status: 'dry_run' } })])[0];
  const sv3 = run(SV, [Object.assign({}, f, { now: '2027-03-08T04:40:00.000Z', approval: { decision: 'approved', by: 'Sanika' }, sent: { status: 'blocked' } })])[0];
  check('SAL-5 save: approved but blocked by the send switches is not counted as sent', sv3.store_request.data.status !== 'sent' && sv3.store_request.data.touches === '0', sv3.store_request.data);
  check('SAL-5 save: sent -> touches 1, follow-up in 4 days, approver kept', sv2.store_request.data.status === 'sent' && sv2.store_request.data.touches === '1' && sv2.store_request.data.next_touch_at === '2027-03-12T04:40:00.000Z' && sv2.store_request.data.approved_by === 'Sanika', sv2.store_request.data);
  const OP = code('SAL5_SUB_13', 'List what to save');
  const op = run(OP, [{ settings: S, now: '2027-03-09T05:00:00.000Z', raw: { email: 'Dr.Rao@smiledental.example.com' }, store_result: { rows: [pr, { record_key: 'other.example.com', email: 'z@other.example.com' }] } }]);
  check('SAL-5 opt-out: saved for the email and its company domain; the prospect is marked opted out', op[0].store_request.data.domain === 'smiledental.example.com' && op[1].store_request.data.status === 'opted_out' && op.length === 2, op.map(x => x.store_request));
}

// ---------------- MODEL SIZE (Satvik, 13 Dec 2026: a 7B model does not run properly on the Oracle box; 4B is the
// biggest local model ever used, 1B to 2B is the normal size. A bigger model goes through an API with a key.)
{
  // 14 Dec 2026: the model must also be on the Oracle box and its license must allow client work (oracle_models.json).
  const KEYLESS = ['ollama', 'lmstudio', 'vllm', 'local'];
  const BOX = JSON.parse(fs.readFileSync(path.join(__dirname, 'guards', 'oracle_models.json'), 'utf8')).models;
  const onBox = (tag) => BOX.find((m) => m.name === tag || m.name === tag + ':latest');
  const sizeB = (tag) => { const b = onBox(tag); if (b) return b.params_b; const m = String(tag).match(/(\d+(?:\.\d+)?)b(?![a-z])/i); return m ? Number(m[1]) : null; };
  const allowed = (tag, oracle) => { const b = onBox(tag); return b ? b.client_work : !oracle; };
  const scan = (root, label, oracle) => {
    if (!fs.existsSync(root)) return 0;
    let files = 0;
    const walk = (d) => { for (const f of fs.readdirSync(d)) { const p = path.join(d, f);
      if (fs.statSync(p).isDirectory()) walk(p); else if (f.endsWith('.json')) {
        files++;
        const wf = JSON.parse(fs.readFileSync(p, 'utf8'));
        for (const n of wf.nodes) {
          const js = (n.parameters || {}).jsonOutput;
          if (typeof js === 'string' && js.includes('"ai"')) {
            let ai = null; try { ai = (JSON.parse(js.replace(/^=/, '')).settings || {}).ai; } catch (e) { /* not plain JSON */ }
            if (ai && KEYLESS.includes(ai.provider)) {
              const s = sizeB(ai.model);
              check(`${label} ${f} ${n.name}: local model ${ai.model} is 4B or smaller`, s !== null && s <= 4, ai.model);
              check(`${label} ${f} ${n.name}: ${ai.model} is on the box list and allowed for client work`, allowed(ai.model, oracle), ai.model);
              if (oracle) check(`${label} ${f} ${n.name}: model address is on the box itself`, /\/\/(127\.0\.0\.1|localhost):11434\//.test(ai.base_url), ai.base_url);
            }
            // 17 Dec 2026 (Satvik): client workflows use an API key; the box model is only a demo backup (settings.ai.local),
            // and the backup keeps every rule above.
            if (ai) {
              check(`${label} ${f} ${n.name}: the active AI route is an API with a key`, !KEYLESS.includes(ai.provider) && !ai.use_local, ai.provider);
              const lo = ai.local;
              check(`${label} ${f} ${n.name}: a box backup is named`, !!lo && KEYLESS.includes(lo.provider), lo || "none");
              if (lo && KEYLESS.includes(lo.provider)) {
                const s = sizeB(lo.model);
                check(`${label} ${f} ${n.name}: backup model ${lo.model} is 4B or smaller`, s !== null && s <= 4, lo.model);
                check(`${label} ${f} ${n.name}: backup ${lo.model} is on the box list and allowed for client work`, allowed(lo.model, oracle), lo.model);
                if (oracle) check(`${label} ${f} ${n.name}: backup address is on the box itself`, /\/\/(127\.0\.0\.1|localhost):11434\//.test(lo.base_url), lo.base_url);
              }
            }
          }
          // 19 Dec 2026: the mix. The decision model's box route keeps the same rules as any box model, and the
          // decision settings exist in every Config that carries settings.ai.
          if (typeof js === 'string' && js.includes('"ai"')) {
            let dsn = null; try { dsn = (JSON.parse(js.replace(/^=/, '')).settings || {}).decision; } catch (e) { /* not plain JSON */ }
            check(`${label} ${f} ${n.name}: settings.decision is there`, !!dsn && ['off', 'box', 'api'].includes(dsn.route) && dsn.threshold > 0 && dsn.threshold < 1, dsn ? dsn.route : 'none');
            if (dsn && dsn.box) {
              const s = sizeB(dsn.box.model);
              check(`${label} ${f} ${n.name}: decision box model ${dsn.box.model} is 4B or smaller`, s !== null && s <= 4, dsn.box.model);
              check(`${label} ${f} ${n.name}: decision box model ${dsn.box.model} is on the box list and allowed for client work`, allowed(dsn.box.model, oracle), dsn.box.model);
              if (oracle) check(`${label} ${f} ${n.name}: decision box address is on the box itself`, /\/\/(127\.0\.0\.1|localhost):11434$/.test(dsn.box.base_url), dsn.box.base_url);
            }
            if (dsn && dsn.api) check(`${label} ${f} ${n.name}: the decision API keeps no data by default`, dsn.api.data_collection === 'deny', dsn.api.data_collection);
          }
          if (n.name === 'Build request' && /CORE_SUB_50/.test(f)) {
            const m = (n.parameters.jsCode || '').match(/model: '([^']+)'/);
            const s = m ? sizeB(m[1]) : null;
            check(`${label} CORE SUB 50 default model is 4B or smaller`, s !== null && s <= 4, m && m[1]);
            check(`${label} CORE SUB 50 default model is on the box and allowed for client work`, m && allowed(m[1], true), m && m[1]);
          }
        }
      } } };
    walk(root);
    return files;
  };
  const nLaptop = scan(WF, 'model size (laptop build)', false);
  check('model size: the laptop build was scanned', nLaptop > 100, nLaptop);
  scan(path.join(__dirname, '..', 'dist', 'oracle', 'workflows'), 'model size (oracle build)', true);
}

// ---------------- THE MIX (19 Dec 2026): both AI steps that decide ask CORE SUB 71 first, and the text model stays wired
{
  const wfOf = (key) => { for (const d of fs.readdirSync(WF)) for (const sub of ['', 'main']) { const p = path.join(WF, d, sub, key + '.json'); if (fs.existsSync(p)) return JSON.parse(fs.readFileSync(p, 'utf8')); } return null; };
  const c71 = wfOf('CORE_SUB_71');
  check('mix: CORE SUB 71 Decision Call is built', !!c71, null);
  // CORE SUB 53 has the plain step names of the reader round (blueprint/reader/renamed.json); SUP2 SUB 10 still has the old ones.
  const NAMES = { CORE_SUB_53: { ask: 'Ask the small AI', text: ['Write the AI question', 'Ask the AI'], use: 'Use the small AI?', skip: 'Skip: no small AI' },
    SUP2_SUB_10: { ask: 'Ask the small AI', text: ['Build prompt', 'Ask the AI'], use: 'Use the small AI?', skip: 'Skip: no small AI' } };
  for (const key of ['CORE_SUB_53', 'SUP2_SUB_10']) {
    const w = wfOf(key); const N = NAMES[key];
    const names = w ? w.nodes.map((n) => n.name) : [];
    const ask = w && w.nodes.find((n) => n.name === N.ask);
    check(`mix: ${key} asks the decision model through CORE SUB 71`, !!ask && JSON.stringify(ask.parameters).includes('@@WF:CORE_SUB_71@@'), names);
    const to = (from, out) => ((((w || {}).connections || {})[from] || {}).main || [])[out] || [];
    check(`mix: ${key} sends an unsure answer to the text model`, to('Sure enough?', 1).some((c) => N.text.includes(c.node)), to('Sure enough?', 1));
    check(`mix: ${key} with the route off goes straight to the text model`, to(N.use, 1).some((c) => c.node === N.skip), to(N.use, 1));
  }
}

console.log(`${total - failed} of ${total} system checks passed` + (failed ? ' - FAILED' : ''));
process.exit(failed ? 1 : 0);
