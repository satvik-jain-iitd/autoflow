/**
 * sim.js - runs the built workflow files outside n8n, on one demo case, and keeps what every step did to the data.
 *
 * Why: a data card must show what really happens to the example, so it is made by running the step code, never typed.
 * The Code steps run their exact JavaScript from the built files. IF and Switch steps follow their own rules.
 * A call to another workflow runs that workflow's built file. Only the outside world is a stand-in:
 *   - n8n Data Tables       -> tables kept in memory (same four actions, same columns as install/datatables.json)
 *   - the AI, a web call    -> the answer written in the case file (cases.json), marked as a stand-in in the record
 *   - Telegram, email, etc. -> nothing is sent; the message is kept in the record
 *   - the approval form     -> the answer written in the case file
 * The clock and the random numbers are fixed per case, so two runs give the same record.
 *
 * No n8n, no model, no network, no dependencies. Node 18+.
 */
'use strict';
const fs = require('fs');
const path = require('path');

const STICKY = 'n8n-nodes-base.stickyNote';
const clone = (o) => (o === undefined ? undefined : JSON.parse(JSON.stringify(o)));
const typeOf = (n) => String(n.type).split('.').pop();

// ---- the built files ---------------------------------------------------------------------------
function loadWorkflows(root) {
  const byKey = {};
  const walk = (d) => { for (const f of fs.readdirSync(d, { withFileTypes: true })) {
    const p = path.join(d, f.name);
    if (f.isDirectory()) walk(p);
    else if (f.name.endsWith('.json')) {
      // The installer swaps @@TABLE:name@@ for a real table id. Here the table's own name stands in for the id.
      const wf = JSON.parse(fs.readFileSync(p, 'utf8').replace(/@@TABLE:([A-Za-z0-9_]+)@@/g, 'table:$1'));
      const key = ((wf.meta || {}).autoflow || {}).key; if (key) byKey[key] = wf;
    } } };
  walk(path.join(root, 'workflows'));
  return byKey;
}

// ---- a fixed clock and fixed random numbers ----------------------------------------------------------
function mulberry32(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function makeSandbox(world) {
  const tick = () => { const t = world.clock; world.clock += 250; return t; };
  class FakeDate extends Date {
    constructor(...a) { if (a.length === 0) super(tick()); else super(...a); }
    static now() { return tick(); }
  }
  const FakeMath = Object.create(Math); FakeMath.random = world.random;
  return { FakeDate, FakeMath };
}

// ---- the world: tables, stand-ins, things that would have been sent ------------------------------------
class World {
  constructor(root, caseDef, columns) {
    this.root = root; this.case = caseDef; this.wfs = loadWorkflows(root); this.columns = columns || {};
    this.clock = Date.parse(caseDef.now); this.random = mulberry32(caseDef.seed || 7);
    this.tables = {}; this.nextRowId = 1; this.seq = 0; this.events = []; this.runs = []; this.usedStandins = [];
    this.box = makeSandbox(this);
  }
  event(e) { e.seq = ++this.seq; this.events.push(e); return e; }
  table(id) { const name = String(id || '').replace(/^table:/, ''); if (!this.tables[name]) this.tables[name] = []; return { name, rows: this.tables[name] }; }
  keepColumns(name, json) { const cols = this.columns[name]; if (!cols) return Object.assign({}, json); const o = {}; for (const c of cols) if (json[c] !== undefined) o[c] = json[c]; return o; }
  seed(name, rows) { const t = this.table(name); for (const r of rows) t.rows.push(Object.assign({ id: this.nextRowId++ }, r)); }
  standin(wfKey, node, request) {
    const list = (this.case.standins || {})[`${wfKey}/${node}`];
    if (!list) throw new Error(`case ${this.case.id}: no stand-in for the outside call "${wfKey}/${node}". Add one to cases.json.`);
    const text = JSON.stringify(request || {});
    const hit = list.find((s) => !s.when || text.includes(s.when));
    if (!hit) throw new Error(`case ${this.case.id}: no stand-in of "${wfKey}/${node}" fits this call`);
    this.usedStandins.push({ at: `${wfKey}/${node}`, what: hit.what || '' });
    this.event({ kind: 'standin', at: `${wfKey}/${node}`, what: hit.what || '', card: hit.card || '', gives: clone(hit.gives) });
    return clone(hit.gives);
  }
}

// ---- expressions: "={{ $json.x }}" -----------------------------------------------------------------
function makeDollar(run) {
  return (name) => {
    const outs = run.outputs[name];
    const items = outs ? (outs.find((o) => o && o.length) || []) : [];
    const need = () => { if (!outs) throw new Error(`node "${name}" has not run`); };
    return { isExecuted: !!outs, all: () => { need(); return items; }, first: () => { need(); return items[0]; }, last: () => { need(); return items[items.length - 1]; },
      get item() { need(); return items[0]; } };
  };
}
function evalJs(world, run, js, item, node) {
  const { FakeDate, FakeMath } = world.box;
  const f = new Function('$json', '$', '$binary', '$execution', '$workflow', 'Date', 'Math', `return (${js});`);
  return f(item.json, makeDollar(run), item.binary || {}, run.execution, run.workflowInfo, FakeDate, FakeMath);
}
function expr(world, run, value, item, node) {
  if (typeof value !== 'string' || !value.startsWith('=')) return value;
  const body = value.slice(1); const whole = /^\s*\{\{([\s\S]*)\}\}\s*$/.exec(body);
  if (whole && !/\}\}[\s\S]*\{\{/.test(body)) return evalJs(world, run, whole[1], item, node);
  return body.replace(/\{\{([\s\S]*?)\}\}/g, (m, js) => { const v = evalJs(world, run, js, item, node); return v === undefined || v === null ? '' : (typeof v === 'object' ? JSON.stringify(v) : String(v)); });
}
const truthy = (v) => !(v === false || v === undefined || v === null || v === '' || v === 0 || v === 'false' || v === '0');
function condition(world, run, c, item, node) {
  const left = expr(world, run, c.leftValue, item, node); const right = expr(world, run, c.rightValue, item, node); const op = (c.operator || {}).operation;
  if (op === 'true') return truthy(left); if (op === 'false') return !truthy(left);
  if (op === 'equals') return String(left ?? '') === String(right ?? '');
  if (op === 'notEquals') return String(left ?? '') !== String(right ?? '');
  if (op === 'empty') return left === undefined || left === null || left === ''; if (op === 'notEmpty') return !(left === undefined || left === null || left === '');
  throw new Error(`sim: IF/Switch operation "${op}" is not built yet (node "${node.name}")`);
}
function conditionsHold(world, run, conds, item, node) {
  const list = (conds || {}).conditions || []; const all = ((conds || {}).combinator || 'and') === 'and';
  return all ? list.every((c) => condition(world, run, c, item, node)) : list.some((c) => condition(world, run, c, item, node));
}

// ---- one node -----------------------------------------------------------------------------------
function execNode(world, run, node, items) {
  // n8n hands the items of a switched-off step straight on. Only a test that asks for it (off: true) sees that here; elsewhere a stand-in answers.
  if (node.disabled && world.case.off) return [items];
  const t = typeOf(node); const p = node.parameters || {};
  const wrap = (arr) => (arr || []).map((x) => (x && typeof x === 'object' && 'json' in x ? x : { json: x }));
  switch (t) {
    case 'executeWorkflowTrigger': case 'manualTrigger': case 'errorTrigger': case 'webhook': case 'formTrigger': case 'emailReadImap': case 'gmailTrigger': case 'whatsAppTrigger': case 'scheduleTrigger':
    case 'noOp':
      return [items];
    case 'respondToWebhook':
      if (world.case.pages && p.respondWith === 'text') for (const it of items) world.event({ kind: 'web_page', at: `${run.key}/${node.name}`, text: expr(world, run, p.responseBody, it, node) });
      return [items];
    case 'crypto': // a random token per item, from the fixed random numbers of the case
      return [items.map((it) => ({ json: Object.assign({}, it.json, { [p.dataPropertyName]: Array.from({ length: p.stringLength || 32 }, () => Math.floor(world.random() * 16).toString(16)).join('') }) }))];
    case 'code': {
      const { FakeDate, FakeMath } = world.box;
      const $input = { all: () => items, first: () => items[0], last: () => items[items.length - 1], item: items[0] };
      const f = new Function('$input', '$', '$json', '$execution', '$workflow', '$binary', 'Date', 'Math', p.jsCode);
      const out = f($input, makeDollar(run), (items[0] || {}).json, run.execution, run.workflowInfo, (items[0] || {}).binary || {}, FakeDate, FakeMath);
      return [wrap(out)];
    }
    case 'set': {
      if (p.mode !== 'raw') throw new Error(`sim: Set node "${node.name}" is not in raw mode`);
      return [items.map((it) => { const add = JSON.parse(expr(world, run, p.jsonOutput, it, node));
        const json = Object.assign({}, p.includeOtherFields ? it.json : {}, add);
        // The Config values of the demo business: the case file's settings go on top of the built ones (a client edits Config the same way).
        if (node.name === 'Config' && json.settings && world.case.settings) json.settings = merge(json.settings, world.case.settings);
        return it.binary && !(p.options || {}).stripBinary ? { json, binary: it.binary } : { json }; })];
    }
    case 'if': { const yes = [], no = []; for (const it of items) (conditionsHold(world, run, p.conditions, it, node) ? yes : no).push(it); return [yes, no]; }
    case 'switch': {
      const rules = ((p.rules || {}).values) || []; const extra = (p.options || {}).fallbackOutput === 'extra';
      const outs = rules.map(() => []); if (extra) outs.push([]);
      for (const it of items) { const i = rules.findIndex((r) => conditionsHold(world, run, r.conditions, it, node)); if (i >= 0) outs[i].push(it); else if (extra) outs[rules.length].push(it); }
      return outs;
    }
    case 'executeWorkflow': {
      const id = String((p.workflowId || {}).value || ''); const key = id === '={{ $workflow.id }}' ? run.key : id.replace(/^@@WF:|@@$/g, '');
      if (!world.wfs[key]) throw new Error(`sim: "${node.name}" calls ${key}, which has no built file`);
      // "waitForSubWorkflow" off: n8n starts the other workflow and goes on at once with the items it had.
      const goOn = String(expr(world, run, (p.options || {}).waitForSubWorkflow ?? true, items[0] || { json: {} }, node)) === 'false';
      if (goOn) { for (const list of p.mode === 'each' ? items.map((it) => [it]) : [items]) runWorkflow(world, key, null, clone(list), { key: run.key, node: node.name }); return [items]; }
      if (p.mode === 'each') return [items.flatMap((it) => runWorkflow(world, key, null, [it], { key: run.key, node: node.name }).items)];
      return [runWorkflow(world, key, null, items, { key: run.key, node: node.name }).items];
    }
    case 'dataTable': return [dataTable(world, run, node, items)];
    case 'telegram': case 'slack': case 'emailSend':
      return [items.map((it) => { const to = expr(world, run, t === 'telegram' ? p.chatId : t === 'slack' ? (p.channelId || {}).value : p.toEmail, it, node);
        const text = expr(world, run, p.text, it, node); const subject = t === 'emailSend' ? expr(world, run, p.subject, it, node) : '';
        world.event({ kind: 'post', by: t === 'emailSend' ? 'email' : t, at: `${run.key}/${node.name}`, to, subject, text });
        return { json: { ok: true, stand_in: 'nothing was really sent' } }; })];
    case 'whatsApp':
      return [items.map((it) => { world.event({ kind: 'post', by: 'whatsapp', at: `${run.key}/${node.name}`, to: expr(world, run, p.recipientPhoneNumber, it, node), subject: '', text: expr(world, run, p.textBody, it, node) });
        return { json: { messaging_product: 'whatsapp', messages: [{ id: 'stand-in' }], stand_in: 'nothing was really sent' } }; })];
    case 'httpRequest':
      return [items.map((it) => { const url = expr(world, run, p.url, it, node); const body = p.sendBody ? expr(world, run, p.jsonBody !== undefined ? p.jsonBody : p.body, it, node) : '';
        return { json: world.standin(run.key, node.name, { url, body }) }; })];
    case 'form': { // the last page of a form: what the person sees after pressing submit
      if (p.operation !== 'completion') throw new Error(`sim: form page "${node.name}" is not built yet`);
      for (const it of items) world.event({ kind: 'page', at: `${run.key}/${node.name}`, title: expr(world, run, p.completionTitle, it, node), text: expr(world, run, p.completionMessage, it, node) });
      return [items]; }
    case 'wait': return [items.map((it) => ({ json: world.standin(run.key, node.name, { form: p.formTitle, text: expr(world, run, p.formDescription, it, node) }) }))];
    case 'extractFromFile': // one file can give many rows: a list in the case file becomes one item per row
      return [items.flatMap((it) => { const b = (it.binary || {})[p.binaryPropertyName || 'data']; const g = world.standin(run.key, node.name, b && b.fileName ? { file: b.fileName } : {}); return (Array.isArray(g) ? g : [g]).map((json) => ({ json })); })];
    case 'readWriteFile':
      if (p.operation === 'read') return [items.map((it) => { const path = String(expr(world, run, p.fileSelector, it, node)); const name = path.split('/').pop();
        return { json: { fileName: name, directory: path.slice(0, -name.length - 1) }, binary: { [(p.options || {}).dataPropertyName || 'data']: { fileName: name, data: '' } } }; })];
      if (p.operation !== 'write') throw new Error(`sim: file operation "${p.operation}" is not built yet (node "${node.name}")`);
      return [items.map((it) => { world.event({ kind: 'file', at: `${run.key}/${node.name}`, path: expr(world, run, p.fileName, it, node) }); return it; })];
    default: throw new Error(`sim: node type "${t}" is not built yet (node "${node.name}" in ${run.key})`);
  }
}
function merge(a, b) {
  if (Array.isArray(b) || b === null || typeof b !== 'object') return clone(b);
  // "$replace": true in the case file means: this object takes the place of the built one (it is not merged into it).
  if (b.$replace) { const o = clone(b); delete o.$replace; return o; }
  const out = Object.assign({}, a && typeof a === 'object' && !Array.isArray(a) ? a : {});
  for (const k of Object.keys(b)) out[k] = merge(out[k], b[k]);
  return out;
}
function dataTable(world, run, node, items) {
  const p = node.parameters; const out = [];
  for (const it of items) {
    const t = world.table(expr(world, run, (p.dataTableId || {}).value, it, node));
    const filters = (((p.filters || {}).conditions) || []).map((c) => ({ key: expr(world, run, c.keyName, it, node), value: expr(world, run, c.keyValue, it, node) }));
    const match = (row) => filters.every((f) => String(row[f.key] ?? '') === String(f.value ?? ''));
    if (p.operation === 'get') { for (const r of t.rows.filter(match)) out.push({ json: clone(r) }); }
    else if (p.operation === 'insert') { const stamp = new world.box.FakeDate().toISOString();
      const row = Object.assign({ id: world.nextRowId++ }, world.keepColumns(t.name, it.json), { createdAt: stamp, updatedAt: stamp });
      t.rows.push(row); world.event({ kind: 'row_added', table: t.name, row: clone(row) }); out.push({ json: clone(row) }); }
    else if (p.operation === 'update') { for (const r of t.rows.filter(match)) { const before = clone(r);
      Object.assign(r, world.keepColumns(t.name, it.json), { updatedAt: new world.box.FakeDate().toISOString() });
      const changed = {}; for (const k of Object.keys(r)) if (JSON.stringify(r[k]) !== JSON.stringify(before[k]) && k !== 'updatedAt') changed[k] = r[k];
      world.event({ kind: 'row_updated', table: t.name, record_key: r.record_key, changed }); out.push({ json: clone(r) }); } }
    else throw new Error(`sim: Data Table operation "${p.operation}" is not built yet`);
  }
  if (!out.length && node.alwaysOutputData) out.push({ json: {} });
  return out;
}

// ---- one workflow run ---------------------------------------------------------------------------
function runWorkflow(world, key, startName, items, caller) {
  const wf = world.wfs[key]; if (!wf) throw new Error(`sim: no built file for ${key}`);
  const nodes = wf.nodes.filter((n) => n.type !== STICKY); const byName = Object.fromEntries(nodes.map((n) => [n.name, n]));
  const start = startName ? byName[startName] : nodes.find((n) => typeOf(n) === 'executeWorkflowTrigger');
  if (!start) throw new Error(`sim: ${key} has no start node ${startName || '(Execute Workflow Trigger)'}`);
  const call = world.runs.filter((r) => r.key === key).length;
  const run = { id: world.runs.length, key, name: wf.name, call, caller: caller || null, outputs: {}, nodes: [], seq_start: world.seq + 1,
    execution: { id: `demo-${world.runs.length + 1}`, resumeFormUrl: 'https://n8n.example.com/form-waiting/demo', mode: 'manual' },
    workflowInfo: { id: `wf-${key}`, name: wf.name, active: false } };
  world.runs.push(run);
  run.input = clone(items.map((i) => i.json));
  const stack = [{ node: start, items }]; let last = items;
  while (stack.length) {
    const { node, items: shared } = stack.pop();
    const input = shared.map((i) => Object.assign({}, i, { json: clone(i.json) }));  // like n8n: each step gets its own copy
    const rec = { node: node.name, type: typeOf(node), seq_start: world.seq + 1, in: clone(input.map((i) => i.json)) };
    world.event({ kind: 'node', run: run.id, node: node.name });
    let outs;
    try { outs = execNode(world, run, node, input); }
    catch (e) { e.message = `${key} > ${node.name}: ${e.message}`; throw e; }
    run.outputs[node.name] = outs; rec.seq_end = world.seq; rec.out = outs.map((o) => clone(o.map((i) => i.json))); run.nodes.push(rec);
    const flat = outs.find((o) => o && o.length); if (flat) last = flat; else last = [];
    const conns = ((wf.connections[node.name] || {}).main) || [];
    // n8n runs the first branch first: push the targets in reverse, so the first one is taken next.
    const next = [];
    conns.forEach((list, oi) => { for (const c of list || []) if ((outs[oi] || []).length) next.push({ node: byName[c.node], items: outs[oi] }); });
    for (const n of next.reverse()) stack.push(n);
  }
  run.seq_end = world.seq; run.output = clone(last.map((i) => i.json)); run.last_node = run.nodes.length ? run.nodes[run.nodes.length - 1].node : '';
  return { items: last, run };
}

module.exports = { World, runWorkflow, loadWorkflows, clone, typeOf, merge, STICKY };
