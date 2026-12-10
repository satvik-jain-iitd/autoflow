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

  const WON = code('SAL2_SUB_11', 'Who won?');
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

console.log(`${total - failed} of ${total} system checks passed` + (failed ? ' - FAILED' : ''));
process.exit(failed ? 1 : 0);
