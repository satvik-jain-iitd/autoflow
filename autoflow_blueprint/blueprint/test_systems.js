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

console.log(`${total - failed} of ${total} system checks passed` + (failed ? ' - FAILED' : ''));
process.exit(failed ? 1 : 0);
