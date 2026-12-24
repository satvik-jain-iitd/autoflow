#!/usr/bin/env node
/**
 * snapshot.js - runs every demo case in cases.json through the built workflow files (sim.js) and saves one record per case.
 *
 * A record says: this input went in, this is what each workflow and each step box did to the data, this came out.
 * The data cards on the canvas are filled from these records (build.py), so a card can never show a typed example.
 *
 *   node blueprint/reader/snapshot.js                 makes demo_data/snapshots/<case>.json   (from autoflow_blueprint)
 *   node blueprint/reader/snapshot.js --check         fails (exit 1) if a saved record is not what the built files give today
 *   node blueprint/reader/snapshot.js --workflows <dir> --out <dir> --full <dir>      other folders (build.py uses this)
 *
 * Two kinds of record. The saved record (demo_data/snapshots) is short: for each step box it lists what the step changed.
 * The full record (--full) also holds the whole data after each step; it is made fresh by every build and not saved in the repo.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { World, runWorkflow, clone, merge, STICKY } = require('./sim');

const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : dflt; };
const ROOT = path.join(__dirname, '..', '..');
const WF_ROOT = opt('--workflows', ROOT);                 // the folder that holds workflows/
const OUT = opt('--out', path.join(ROOT, 'demo_data', 'snapshots'));
const FULL = opt('--full', '');                           // also save the full records here (build.py fills the data cards from them)
const CHECK = args.includes('--check');
// build.py passes the step boxes of every workflow (title and node names) while the files are not laid out yet.
const STEPS = opt('--steps', '') ? JSON.parse(fs.readFileSync(opt('--steps', ''), 'utf8')) : null;
const CASES = JSON.parse(fs.readFileSync(path.join(__dirname, 'cases.json'), 'utf8'));
const COLUMNS = JSON.parse(fs.readFileSync(path.join(ROOT, 'install', 'datatables.json'), 'utf8'));

// ---- small helpers ------------------------------------------------------------------------------
const csv = (file) => { const [head, ...rows] = fs.readFileSync(file, 'utf8').trim().split(/\r?\n/).map((l) => l.split(',')); return rows.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i] || '']))); };
// A record leaves the big settings object out (it is the same in every step) and cuts very long texts.
function slim(v, depth = 0) {
  if (typeof v === 'string') return v.length > 1500 ? v.slice(0, 1500) + ' ...(cut)' : v;
  if (Array.isArray(v)) return v.map((x) => slim(x, depth + 1));
  if (v && typeof v === 'object') { const o = {}; for (const k of Object.keys(v)) {
    if (k === '_keep') continue;
    // Of the settings only the few switches a reader asks about are kept.
    if (k === 'settings' && depth === 0 && v[k] && typeof v[k] === 'object') { const t = v[k];
      o.settings = { system: t.system || '', stop_switch_on: !!t.kill_switch, test_run_on: !!t.dry_run, test_mode_on: !!t.test_mode, business: (t.business || {}).name || '', alert_by: (t.alert || {}).channel || '' }; continue; }
    if (k === 'settings') continue;
    o[k] = slim(v[k], depth + 1); } return o; }
  return v;
}
function diff(a, b, pre = '') {
  const out = [];
  for (const k of new Set([...Object.keys(a || {}), ...Object.keys(b || {})])) {
    const x = (a || {})[k], y = (b || {})[k];
    if (JSON.stringify(x) === JSON.stringify(y)) continue;
    const isObj = (v) => v && typeof v === 'object' && !Array.isArray(v);
    if (isObj(y) && (isObj(x) || x === undefined) && Object.keys(y).length) out.push(...diff(x || {}, y, pre + k + '.'));
    else out.push({ field: pre + k, how: x === undefined ? 'new' : y === undefined ? 'gone' : 'changed', value: y });
  }
  return out;
}

// ---- what the first step receives, in the shape its trigger gives -----------------------------------
function startItems(c, row, world) {
  const s = c.start; const at = row && row.received_at ? row.received_at + (c.zone || '+05:30') : c.now;
  switch (s.shape) {
    case 'email':      // what n8n's email inbox step hands over for one new email
      return [{ from: { value: [{ address: row.email, name: row.name }], text: `${row.name} <${row.email}>` }, subject: row.subject || '', text: row.message, date: at,
        messageId: `<${row.enquiry_id}@mail.example.com>`, headers: {} }];
    case 'form':       // what n8n's form step hands over: one field per form label
      return [{ Name: row.name, Email: row.email, Phone: row.phone || '', Service: row.service_selected || 'Not sure yet', Message: row.message, submittedAt: at, formMode: 'production' }];
    case 'whatsapp':   // what Meta's WhatsApp Cloud API posts to the web link
      return [{ headers: { 'content-type': 'application/json' }, params: {}, query: {}, body: { object: 'whatsapp_business_account', entry: [{ id: 'demo-account', changes: [{ field: 'messages', value: {
        messaging_product: 'whatsapp', contacts: [{ profile: { name: row.name }, wa_id: String(row.phone || '').replace(/\D/g, '') }],
        messages: [{ from: String(row.phone || '').replace(/\D/g, ''), id: `wamid.${row.enquiry_id}`, timestamp: String(Math.floor(Date.parse(at) / 1000)), type: 'text', text: { body: row.message } }] } }] }] } }];
    case 'webhook':    // any system that posts the enquiry as JSON
      return [{ headers: { 'content-type': 'application/json' }, params: {}, query: {}, body: Object.assign({}, row) }];
    case 'raw': {      // the case file gives the item itself (a helper workflow called directly, or a pretend event)
      // "@file:<json file>#a.b.0" takes a value from a demo data file. "@settings.a.b" takes one from the settings below.
      const get = (o, p) => p.split('.').reduce((a, k) => (a === undefined || a === null ? undefined : a[k]), o);
      let settings = null;
      if (s.settings_from) { const cfg = world.wfs[s.settings_from].nodes.find((n) => n.name === 'Config'); settings = merge(JSON.parse(cfg.parameters.jsonOutput).settings, c.settings || {}); }
      const fill = (v) => {
        // "@table:sal_bookings#0.token" takes a value from a row that an earlier case left in a table.
        if (typeof v === 'string' && v.startsWith('@table:')) { const [name, pth] = v.slice(7).split('#'); return get(world.table('table:' + name).rows, pth); }
        if (typeof v === 'string' && v.startsWith('@file:')) { const [f, p] = v.slice(6).split('#'); const got = get(JSON.parse(fs.readFileSync(path.join(ROOT, f), 'utf8')), p); if (got === undefined) throw new Error(`case ${c.id}: nothing at ${v}`); return got; }
        if (typeof v === 'string' && v.startsWith('@settings.')) return clone(get(settings, v.slice(10)));
        if (Array.isArray(v)) return v.map(fill);
        if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, fill(x)]));
        return v; };
      return fill(clone(s.items)).map((it) => (settings ? Object.assign({ settings }, it) : it));
    }
    default: throw new Error(`case ${c.id}: unknown start shape ${s.shape}`);
  }
}

// ---- the step boxes of a built file, and the nodes inside each -----------------------------------------
function stepBoxes(wf) {
  const key = ((wf.meta || {}).autoflow || {}).key;
  if (STEPS && STEPS[key]) return STEPS[key].map((b, i) => ({ n: i + 1, title: b.title, nodes: b.nodes }));
  const notes = wf.nodes.filter((n) => n.type === STICKY).map((n) => ({ title: (/^##\s+(.+)$/m.exec(n.parameters.content) || [])[1] || '',
    x1: n.position[0], y1: n.position[1], x2: n.position[0] + n.parameters.width, y2: n.position[1] + n.parameters.height }));
  const boxes = notes.filter((b) => !['START HERE', 'YOU ARE HERE'].includes(b.title) && !/^DATA AFTER STEP/.test(b.title)).sort((a, b) => a.x1 - b.x1);
  const real = wf.nodes.filter((n) => n.type !== STICKY);
  return boxes.map((b, i) => ({ n: i + 1, title: b.title.replace(/^STEP \d+ OF \d+ · /, ''),
    nodes: real.filter((n) => n.position[0] >= b.x1 && n.position[0] <= b.x2 && n.position[1] >= b.y1 && n.position[1] <= b.y2).map((n) => n.name) }));
}

function record(world, c, row, input, top) {
  const runs = world.runs.map((run) => {
    const wf = world.wfs[run.key];
    const steps = stepBoxes(wf).map((box) => {
      const ran = run.nodes.filter((n) => box.nodes.includes(n.node));
      const inside = (e) => ran.some((n) => e.seq >= n.seq_start && e.seq <= n.seq_end);
      const ev = world.events.filter(inside);
      const first = ran[0], last = ran[ran.length - 1];
      const lastOut = last ? (last.out.find((o) => o && o.length) || []) : [];
      return { step: box.n, title: box.title, ran: ran.length > 0, steps_that_ran: ran.map((n) => n.node), steps_skipped: box.nodes.filter((x) => !ran.some((n) => n.node === x)).sort(),
        in: first ? slim(first.in[0] || {}) : null, out: last ? slim(lastOut[0] || {}) : null, out_items: lastOut.length,
        rows_added: ev.filter((e) => e.kind === 'row_added').map((e) => ({ table: e.table, row: slim(e.row) })),
        rows_updated: ev.filter((e) => e.kind === 'row_updated').map((e) => ({ table: e.table, record_key: e.record_key, changed: slim(e.changed) })),
        would_send: ev.filter((e) => e.kind === 'post').map((e) => ({ by: e.by, to: e.to, subject: e.subject, text: e.text })),
        stand_ins: ev.filter((e) => e.kind === 'standin').map((e) => ({ at: e.at, what: e.what, card: e.card || '' })) };
    });
    return { run: run.id, workflow: run.key, name: run.name, call: run.call, called_by: run.caller ? `${run.caller.key} > ${run.caller.node}` : null,
      output_items: run.output.length, ended_at: run.last_node, steps };
  });
  return { case: c.id, about: c.about, made_by: 'blueprint/reader/snapshot.js: the built step code, run outside n8n. No model and no network.',
    source: c.dataset ? { dataset: c.dataset, row: c.row || null } : (c.source || null), clock: c.now,
    stand_ins: (c.stand_in_notes || []).concat([...new Map(world.usedStandins.map((s) => [s.at + s.what, s])).values()].map((s) => `${s.at}: ${s.what}`)),
    input: slim(input[0]), output: slim(top.run.output[0] || {}), runs,
    tables_after: Object.fromEntries(Object.entries(world.tables).map(([k, v]) => [k, slim(v)])),
    would_send: world.events.filter((e) => e.kind === 'post').map((e) => ({ by: e.by, to: e.to, subject: e.subject, text: e.text })) };
}

// The short record: what went in, and for every step box only what that step changed.
const cut = (v) => { const t = JSON.stringify(v); return t !== undefined && t.length > 300 ? t.slice(0, 300) + ' ...(cut)' : v; };
function short(full) {
  const r = Object.assign({}, full);
  r.runs = full.runs.map((run) => ({ run: run.run, workflow: run.workflow, name: run.name, call: run.call, called_by: run.called_by, ended_at: run.ended_at,
    steps: run.steps.map((s) => ({ step: s.step, title: s.title, ran: s.ran, steps_that_ran: s.steps_that_ran, steps_skipped: s.steps_skipped,
      changed: s.ran ? diff(s.in || {}, s.out || {}).slice(0, 60).map((d) => ({ field: d.field, how: d.how, value: cut(d.value) })) : [],
      rows_added: s.rows_added.map((a) => ({ table: a.table, record_key: a.row.record_key })), rows_updated: s.rows_updated.map((u) => ({ table: u.table, record_key: u.record_key, changed: Object.keys(u.changed) })),
      would_send: s.would_send.map((w) => ({ by: w.by, to: w.to })), stand_ins: s.stand_ins.map((x) => x.what) })) }));
  return r;
}

function runCase(c, shared) {
  if (typeof c.settings === 'string' && c.settings.startsWith('@')) c = Object.assign({}, c, { settings: CASES[c.settings.slice(1)] });
  const dir = c.dataset ? path.join(ROOT, c.dataset) : null;
  const world = new World(WF_ROOT, c, COLUMNS);
  if (shared && c.tables_from) { const prev = shared[c.tables_from]; if (!prev) throw new Error(`case ${c.id}: tables_from ${c.tables_from} has not run`); world.tables = clone(prev.tables); world.nextRowId = prev.nextRowId; }
  else if (dir && c.seed_leads !== false && fs.existsSync(path.join(dir, 'seed_leads.csv'))) {
    // Same rows as install/demo_run.py puts in the lead table before a replay.
    world.seed('sal_leads', csv(path.join(dir, 'seed_leads.csv')).map((r) => ({ record_key: r.lead_id, name: r.name, email: r.email.toLowerCase(), phone: r.phone,
      phone_digits: r.phone.replace(/\D/g, ''), status: r.status, service_interest: r.service_interest, first_contact_at: r.created_at, last_contact_at: r.created_at, message_count: '1', source_channel: 'seed' })));
  }
  // A long list stays in its demo file: { file, list, by, before } takes the rows of that list whose "by" date is before a day.
  const seedRows = (r) => Array.isArray(r) ? r : JSON.parse(fs.readFileSync(path.join(ROOT, r.file), 'utf8'))[r.list].filter((x) => !r.before || String(x[r.by] || '').slice(0, 10) < r.before);
  for (const [name, rows] of Object.entries(c.seed || {})) world.seed(name, seedRows(rows));
  // "table_patch": changes a row by hand between two cases (say so in stand_in_notes), for example a quote that was really sent.
  for (const t of c.table_patch || []) { const hit = world.table('table:' + t.table).rows.filter((x) => Object.keys(t.where || {}).every((k) => String(x[k]) === String(t.where[k])));
    if (!hit.length) throw new Error(`case ${c.id}: table_patch found no row in ${t.table}`); for (const x of hit) Object.assign(x, t.set); }
  const row = dir && c.row ? JSON.parse(fs.readFileSync(path.join(dir, 'enquiries.json'), 'utf8')).find((r) => r.enquiry_id === c.row) : null;
  if (c.row && !row) throw new Error(`case ${c.id}: no row ${c.row} in ${c.dataset}`);
  const input = startItems(c, row, world);
  const top = runWorkflow(world, c.start.workflow, c.start.node || null, input.map((json) => (c.start.binary ? { json, binary: c.start.binary } : { json })), null);
  if (shared) shared[c.id] = { tables: clone(world.tables), nextRowId: world.nextRowId };
  return record(world, c, row, input, top);
}

function main() {
  if (!CHECK) fs.mkdirSync(OUT, { recursive: true });
  const shared = {}; let stale = 0;
  for (const c of CASES.cases) {
    const full = runCase(c, shared);
    if (FULL) { fs.mkdirSync(FULL, { recursive: true }); fs.writeFileSync(path.join(FULL, c.id + '.json'), JSON.stringify(full) + '\n'); }
    const text = JSON.stringify(short(full), null, 1) + '\n';
    const file = path.join(OUT, c.id + '.json');
    if (CHECK) { const have = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : ''; if (have !== text) { stale++; console.log(`STALE  ${c.id}: the saved record is not what the built files give today`); } }
    else fs.writeFileSync(file, text);
  }
  console.log(CHECK ? `snapshot check: ${CASES.cases.length - stale} of ${CASES.cases.length} records are fresh` : `snapshots: ${CASES.cases.length} cases saved to ${path.relative(process.cwd(), OUT) || '.'}`);
  process.exit(stale ? 1 : 0);
}
if (require.main === module) main();
module.exports = { runCase, stepBoxes, slim, diff };
