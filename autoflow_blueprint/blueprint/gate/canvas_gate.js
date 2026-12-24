#!/usr/bin/env node
/**
 * canvas_gate.js - THE gate. Runs the shape check (layout_check.js), the reader check (reader_check.js) and, on a MAIN, the check
 * that the table of tools matches the steps (tools_table.js) on one workflow file.
 *
 *   node canvas_gate.js wf.json [--plan=plan.json] [--main|--sub] [--draft] [--words=extra_words.json] [--claims] [--glance]
 *                        [--helpers=a.json,b.json|folder] [--tools=project_tools.json]
 *
 *   --plan     the plan file, so declared loops and skips are known
 *   --helpers  the helper workflows that this one runs, so their tools count too
 *   --tools    the project's own tools, in the form of tools.json
 *   --draft    before the first test run: the data cards may say "Not run yet."
 *   --glance   prints only what a person sees from far away: the job and the box names. Read this first, out loud
 *   --claims   prints each box's lines next to the steps in that box, for the truth check that no script can do
 *
 * Exit code 0 = both pass, 1 = a fail, 2 = could not read the file. No dependencies. Node 18+.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const layout = require('./layout_check');
const reader = require('./reader_check');
const { links } = require('./layout_place');
const tools = require('./tools_table');
const STICKY = 'n8n-nodes-base.stickyNote';

function notesOf(wf) {
  const real = (wf.nodes || []).filter((n) => n.type !== STICKY);
  return (wf.nodes || []).filter((n) => n.type === STICKY).map((n) => { const p = n.parameters || {}; const [x, y] = n.position; const note = reader.parseNote(p.content);
    return { note, x, kind: reader.kindOf(note.title), inside: real.filter((m) => m.position[0] >= x && m.position[0] <= x + (p.width || 240) && m.position[1] >= y && m.position[1] <= y + (p.height || 160)).sort((m, k) => m.position[0] - k.position[0]) }; }).sort((a, b) => a.x - b.x);
}
const label = (note, l) => { const x = note.lines.find((i) => i.kind === 'label' && i.label === l); return x ? x.text : ''; };
function glance(wf) {
  const L = [wf.name || '(no name)']; for (const b of notesOf(wf)) {
    if (b.kind === 'need') L.push('  You need: ' + b.note.lines.filter((l) => l.kind === 'row').slice(1).map((l) => l.tool).join(', '));
    if (b.kind === 'start' || b.kind === 'here') L.push('  ' + (label(b.note, 'The job') || label(b.note, 'The job here') || '(no job line)'));
    if (b.kind === 'step') L.push(`  ${b.note.title}\n      ${label(b.note, 'Like a person') || '(no "Like a person" line)'}`); }
  return L.join('\n');
}
function claims(wf) {
  const L = []; const hint = (n) => { const p = JSON.stringify(n.parameters || {}).replace(/[A-Za-z0-9_\-+/=]{40,}/g, '<long value>'); return `${n.name}  [${String(n.type).split('.').pop()}${n.disabled ? ', switched off' : ''}${n.onError ? ', on error: ' + n.onError : ''}]  ${p.slice(0, 200)}`; };
  for (const b of notesOf(wf)) { if (b.kind !== 'step') continue; L.push('', b.note.title, '  SAYS'); for (const l of b.note.lines) if (l.text) L.push('    ' + (l.kind === 'label' ? l.label + ': ' : '- ') + l.text); L.push('  DOES'); for (const n of b.inside) L.push('    ' + hint(n)); }
  return L.join('\n');
}
function gate(wf, o = {}) {
  const read = reader.check(wf, { draft: o.draft, kind: o.kind || '' });
  const shape = layout.check(wf, { main: read.stats.kind === 'MAIN', loops: (o.links || {}).loops || [], skips: (o.links || {}).skips || [] });
  const table = tools.checkTable(wf, { plan: o.plan || {}, helpers: o.helpers || [], cat: tools.catalogue(o.tools || {}), kind: read.stats.kind });
  return { pass: shape.pass && read.pass && table.pass, shape, read, tools: table };
}
module.exports = { gate, glance, claims };

if (require.main === module) {
  const a = process.argv.slice(2); const file = a.find((x) => !x.startsWith('--')); const val = (n) => { const x = a.find((y) => y.startsWith(n + '=')); return x ? x.slice(n.length + 1) : ''; };
  if (!file) { console.error('usage: node canvas_gate.js wf.json [--plan=plan.json] [--helpers=a.json,b.json|folder] [--tools=project_tools.json] [--main|--sub] [--draft] [--words=extra_words.json] [--claims] [--glance]'); process.exit(2); }
  let wf; let plan = null; let helpers = []; let own = {}; try { helpers = tools.readHelpers(val('--helpers')); if (val('--tools')) own = JSON.parse(fs.readFileSync(val('--tools'), 'utf8')); wf = JSON.parse(fs.readFileSync(file, 'utf8')); if (val('--plan')) plan = JSON.parse(fs.readFileSync(val('--plan'), 'utf8')); if (val('--words')) reader.addWords(JSON.parse(fs.readFileSync(val('--words'), 'utf8'))); } catch (e) { console.error('cannot read: ' + e.message); process.exit(2); }
  if (a.includes('--glance')) { console.log(glance(wf)); process.exit(0); }
  if (a.includes('--claims')) { console.log(claims(wf)); process.exit(0); }
  const r = gate(wf, { draft: a.includes('--draft'), kind: a.includes('--main') ? 'MAIN' : a.includes('--sub') ? 'SUB' : '', links: plan ? links(plan) : null, plan, helpers, tools: own });
  const s = r.read.stats;
  console.log(`${r.pass ? 'PASS' : 'FAIL'}  ${path.basename(file)}  ${s.kind}  shape: ${r.shape.fails.length} fails  reader: ${r.read.fails.length} fails  tools: ${r.tools.fails.length} fails  boxes=${s.steps} steps=${s.real}${s.grade_min !== null ? `  grade ${s.grade_min.toFixed(1)} to ${s.grade_max.toFixed(1)}` : ''}`);
  for (const f of r.shape.fails) console.log(`  FAIL [${f.rule}] ${f.msg}`);
  for (const f of r.read.fails) console.log(`  FAIL [${f.rule}] ${f.where}: ${f.msg}`);
  for (const f of r.tools.fails) console.log(`  FAIL [${f.rule}] ${f.msg}`);
  for (const w of r.shape.warns.concat(r.tools.warns)) console.log(`  warn [${w.rule}] ${w.msg}`);
  for (const w of r.read.warns) console.log(`  warn [${w.rule}] ${w.where}: ${w.msg}`);
  if (r.pass) console.log('  Shape and words pass. Truth is NOT checked: run --claims and read every line against the steps in its box.');
  process.exit(r.pass ? 0 : 1);
}
