/**
 * lab.js - a small lab for tests that run whole workflows: tables that stay between runs, answers of people, a clock.
 * Used by test_bugs.js and test_audit.js. No n8n, no model, no network (see sim.js).
 *
 *   const { Lab, cards, team, mails } = require('./reader/lab')(ROOT);
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { World, runWorkflow, clone, merge } = require('./sim');

module.exports = (ROOT) => {
const COLUMNS = JSON.parse(fs.readFileSync(path.join(ROOT, 'install', 'datatables.json'), 'utf8'));

const APPROVE = { Decision: 'Approve' }, REJECT = { Decision: 'Reject' }, NOBODY = {};
const SAFE = { intake: { base_url: 'https://n8n.example.com' }, alert: { telegram_chat_id: 'team-chat' }, approval: { telegram_chat_id: 'owner-chat' }, dry_run: false, send: { blocked_domains: ['none.example'] } };
class Lab {
  /** off: true = a switched-off step hands its items straight on, as in n8n (elsewhere a stand-in answers for it). */
  /** answers: [{ when: 'text in the message', gives: APPROVE }], the last one without "when" is for everyone else. */
  constructor({ now, settings, answers, standins, off } = {}) { this.off = off || false; this.now = now || '2027-03-01T11:00:00+05:30'; this.settings = merge(clone(SAFE), settings || {}); this.answers = answers || [{ gives: APPROVE }]; this.standins = standins || {}; this.tables = {}; this.nextRowId = 1; this.seed_ = 7; }
  seed(name, rows) { const w = this.world(); w.seed(name, rows); this.keep(w); return this; }
  world() { const w = new World(ROOT, { id: 'lab', now: this.now, seed: this.seed_++, settings: this.settings, pages: true, off: this.off,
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

// The code of one step, on its own: codeStep('CORE_SUB_61', 'Pick channel')([items], { 'Other step': [items] }) gives the items it hands on.
const codeStep = (key, node) => { const w = new World(ROOT, { id: 'x', now: '2027-03-01T11:00:00+05:30' }, COLUMNS); const n = ((w.wfs[key] || {}).nodes || []).find((x) => x.name === node);
  if (!n) throw new Error(`${key} has no step "${node}"`);
  const f = new Function('$input', '$', '$json', 'require', n.parameters.jsCode); const wrap = (l) => l.map((j) => (j && j.json && Object.keys(j).every((k) => ['json', 'binary'].includes(k)) ? j : { json: j }));
  return (items, others = {}) => { const list = wrap(items); const $ = (name) => { const l = others[name] && wrap(others[name]); if (!l) throw new Error(`node "${name}" has not run`); return { isExecuted: true, first: () => l[0], last: () => l[l.length - 1], all: () => l }; };
    return f({ all: () => list, first: () => list[0], last: () => list[list.length - 1] }, $, (list[0] || {}).json, () => ({})); }; };
const step = (key, node) => { const w = new World(ROOT, { id: 'x', now: '2027-03-01T11:00:00+05:30' }, COLUMNS); return ((w.wfs[key] || {}).nodes || []).find((x) => x.name === node); };
const pages = (r) => r.world.events.filter((e) => e.kind === 'page' || e.kind === 'web_page');   // what a person saw after a form or a link
return { Lab, APPROVE, REJECT, NOBODY, cards, team, mails, pages, wfText, codeStep, step };
};
