#!/usr/bin/env node
/**
 * gate_all.js - runs the gate of the n8n-operator plugin on every built workflow: shape, words, and the table of tools against the
 * steps of the workflow and all its helpers. build.py calls it, and stops when one workflow fails.
 *
 *   node blueprint/gate/gate_all.js                        all built workflows
 *   node blueprint/gate/gate_all.js --only SAL1_MAIN_01    one of them, with its warnings
 *   node blueprint/gate/gate_all.js --dir <folder>         another build (dist/oracle/workflows)
 *
 * The other files here (canvas_gate.js, layout_check.js, layout_place.js, reader_check.js, tools_table.js, tools.json,
 * plain_words.json) are the plugin's own files, version 0.18.0, byte for byte. autoflow.json says what is special here (gate.py).
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { gate } = require('./canvas_gate');
const table = require('./tools_table');
const args = process.argv.slice(2); const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const DIR = path.resolve(opt('--dir', path.join(__dirname, '..', '..', 'workflows'))); const ONLY = opt('--only', '');
const own = JSON.parse(fs.readFileSync(path.join(__dirname, 'autoflow.json'), 'utf8'));
const files = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? files(path.join(d, e.name)) : e.name.endsWith('.json') ? [path.join(d, e.name)] : [])).sort();
// A helper is called by the token @@WF:KEY@@, so that is its id here. install.py puts the real id in.
const wfs = files(DIR).map((f) => { const key = path.basename(f, '.json'); return { ...JSON.parse(fs.readFileSync(f, 'utf8')), id: `@@WF:${key}@@`, _file: key }; });
// CORE SUB 50 calls itself for each item, by "this workflow". For the plugin that would be a helper nobody gave.
const SELF = { name: 'itself', id: '={{ $workflow.id }}', _file: 'itself', nodes: [] };
const cat = table.catalogue(own); let bad = 0; let ran = 0;
for (const w of wfs) { if (ONLY && w._file !== ONLY) continue; ran++;
  const helpers = wfs.filter((x) => x !== w).concat(SELF);
  const say = own.mains[w._file] || {}; const plan = { main: !!own.mains[w._file], tools: { does: say.does || {}, or: { ...say.or }, as: say.as || {}, leave_out: {} } };
  if (own.mains[w._file]) { const got = table.find(w, helpers, cat, plan.tools); const rows = Object.keys(plan.tools.does);
    for (const t of Object.keys(plan.tools.or)) plan.tools.or[t] = plan.tools.or[t].filter((x) => got.built.includes(x));
    const told = new Set(rows.concat(Object.values(plan.tools.or).flat(), ['n8n']));
    for (const t of got.tools) if (!told.has(t) && own.sometimes[t]) plan.tools.leave_out[t] = own.sometimes[t]; }
  const r = gate(w, { helpers, tools: own, plan }); const list = [...r.shape.fails, ...r.read.fails, ...r.tools.fails]; if (!r.pass) bad++;
  if (!r.pass || ONLY) { console.log(`${r.pass ? 'PASS' : 'FAIL'}  ${w._file}`); for (const f of list) console.log(`  FAIL [${f.rule}] ${f.where ? f.where + ': ' : ''}${f.msg}`); }
  if (ONLY) for (const x of [...r.shape.warns, ...r.read.warns, ...r.tools.warns]) console.log(`  warn [${x.rule}] ${x.where ? x.where + ': ' : ''}${x.msg}`); }
console.log(`plugin gate 0.18.0 PASS ${ran - bad}, FAIL ${bad} (of ${ran} workflows)`);
process.exit(bad ? 1 : 0);
