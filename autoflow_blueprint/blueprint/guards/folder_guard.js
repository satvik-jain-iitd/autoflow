#!/usr/bin/env node
/**
 * folder_guard.js — keep the n8n instance organised. Three commands:
 *
 *   plan     node folder_guard.js plan registry.json
 *            -> prints the folder tree the registry needs, and which folder ids are still missing.
 *               Exit 1 if any workflow has no folder id (deploy must not run).
 *
 *   audit    node folder_guard.js audit registry.json live.json [--md]
 *            -> compares live workflows (from the instance) with the registry and prints a MOVE TABLE:
 *               workflow | is now | should be | what to do.  Exit 1 if anything is in the root or misplaced.
 *               live.json = output of `n8n-target.sh <t> workflow list --format=json` or GET /api/v1/workflows.
 *               Each live item may carry parentFolder {id,name} or parentFolderId; if neither is present the
 *               script says "folder unknown: open the workflow in the UI and read the breadcrumb".
 *
 *   deploy   node folder_guard.js deploy registry.json "<workflow name>"
 *            -> exit 0 only if that workflow has a 16-char folder id and a description in the registry.
 *               The deploy script calls this before POST /workflows. A workflow NEVER lands in the root.
 *
 * Registry entry (registry.json, array or {workflows:[...]}):
 * { "name": "LI MAIN 60 Relationship Loop", "id": "", "kind": "MAIN", "target": "laptop",
 *   "folder": "Personal LinkedIn/Leads", "folder_id": "kbCv7GLfRhcu3MFD",
 *   "description": "Daily. Picks leads due for a touch, drafts it, sends it for approval.", ... }
 *
 * Folder rules it enforces:
 *   F1 every workflow names a folder path and a folder id (16 letters/digits). No id, no deploy.
 *   F2 a MAIN and its own SUBs share a folder. Shared SUBs (error alert, run log) sit in "<project>/Shared".
 *   F3 nothing lives in the project root. Root = misplaced, always.
 *   F4 every workflow has a description (one to three plain sentences: when it runs, what it does, what it writes).
 */
'use strict';
const fs = require('fs');

const ID_RE = /^[A-Za-z0-9]{16}$/;
const list = reg => reg.workflows || reg;

function plan(reg) {
  const problems = [];
  const tree = {};
  for (const e of list(reg)) {
    if (!e.folder) { problems.push(`"${e.name}": no folder path`); continue; }
    (tree[e.folder] ||= { id: e.folder_id || '', items: [] }).items.push(e);
    if (!ID_RE.test(e.folder_id || '')) problems.push(`"${e.name}": folder "${e.folder}" has no valid 16-char folder_id (ask the owner to create it in the UI and send the id from the URL)`);
    if (!e.description || e.description.trim().length < 20) problems.push(`"${e.name}": description missing or shorter than 20 chars (F4)`);
    if (!e.target) problems.push(`"${e.name}": no target`);
  }
  // F2: a SUB called by exactly one MAIN should share that MAIN's folder, unless it is in a Shared folder
  const byName = Object.fromEntries(list(reg).map(e => [e.name, e]));
  for (const e of list(reg)) {
    if (e.kind !== 'SUB' || !Array.isArray(e.called_by) || e.called_by.length !== 1) continue;
    const m = byName[e.called_by[0]];
    if (m && m.folder && e.folder !== m.folder && !/\/Shared$/.test(e.folder || '')) {
      problems.push(`"${e.name}" is called only by "${m.name}" but sits in "${e.folder}" not "${m.folder}" (F2)`);
    }
  }
  return { tree, problems };
}

function liveFolder(w) {
  // parentFolder: null  -> the workflow sits in the project ROOT (n8n returns null there)
  // key absent          -> this listing does not carry folder info: unknown
  if ('parentFolder' in w && w.parentFolder === null) return { id: '', name: '' };
  if (w.parentFolder && (w.parentFolder.id || w.parentFolder.name)) return { id: w.parentFolder.id || '', name: w.parentFolder.name || '' };
  if (w.parentFolderId) return { id: w.parentFolderId, name: '' };
  if (w.folder) return { id: w.folder.id || '', name: w.folder.name || '' };
  return null;
}

function audit(reg, live) {
  const rows = [];
  const regByName = Object.fromEntries(list(reg).map(e => [e.name, e]));
  const regById = Object.fromEntries(list(reg).filter(e => e.id).map(e => [e.id, e]));
  const seen = new Set();
  for (const w of (live.data || live)) {
    const e = regById[w.id] || regByName[w.name];
    const f = liveFolder(w);
    const now = f === null ? 'folder unknown (read the breadcrumb in the UI)' : (f.id || f.name ? `${f.name || '?'} (${f.id || '?'})` : 'ROOT');
    if (!e) { rows.push({ name: w.name, id: w.id, now, should: 'not in registry', action: 'STOP: orphan or duplicate. Tell the owner. Do not delete.' , bad: true }); continue; }
    seen.add(e.name);
    const should = `${e.folder} (${e.folder_id || 'id missing'})`;
    let action, bad = false;
    if (f === null) { action = 'Open it in the UI, read the folder in the breadcrumb, then re-run the audit with that folder filled in.'; bad = true; }
    else if (!f.id && !f.name) { action = `MOVE: open the workflow, use the "..." menu > Move, pick "${e.folder}".`; bad = true; }
    else if (e.folder_id && f.id && f.id !== e.folder_id) { action = `MOVE: from "${f.name || f.id}" to "${e.folder}" ("..." menu > Move).`; bad = true; }
    else if (!e.folder_id) { action = 'Registry has no folder_id. Fill it from the URL of the folder, then re-run.'; bad = true; }
    else action = 'ok';
    rows.push({ name: w.name, id: w.id, now, should, action, bad });
  }
  for (const e of list(reg)) if (!seen.has(e.name)) rows.push({ name: e.name, id: e.id || '', now: 'not on the instance', should: `${e.folder} (${e.folder_id || ''})`, action: 'Not deployed yet, or the name changed. Check before deploying.', bad: false });
  return rows;
}

function md(rows) {
  const out = ['| Workflow | Is now | Should be | What to do |', '|---|---|---|---|'];
  for (const r of rows) out.push(`| ${r.name} | ${r.now} | ${r.should} | ${r.action} |`);
  return out.join('\n');
}

function deployOk(reg, name) {
  const e = list(reg).find(x => x.name === name);
  if (!e) return { ok: false, why: `"${name}" is not in the registry. Add it first (rule 3).` };
  if (!ID_RE.test(e.folder_id || '')) return { ok: false, why: `"${name}" has no valid folder_id. A workflow never lands in the root. Create the folder "${e.folder || '?'}" first and put its id in the registry.` };
  if (!e.description || e.description.trim().length < 20) return { ok: false, why: `"${name}" has no description (F4). Write one to three plain sentences: when it runs, what it does, what it writes.` };
  return { ok: true, why: `folder ${e.folder} (${e.folder_id}), description present`, parentFolderId: e.folder_id };
}

if (require.main === module) {
  const [cmd, regFile, arg3] = process.argv.slice(2);
  try {
    const reg = JSON.parse(fs.readFileSync(regFile, 'utf8'));
    if (cmd === 'plan') {
      const { tree, problems } = plan(reg);
      console.log('Folder tree the registry needs:');
      for (const [path, f] of Object.entries(tree)) console.log(`  ${path}  [${f.id || 'ID MISSING'}]  ${f.items.map(i => i.name).join(', ')}`);
      problems.forEach(p => console.log('FAIL ' + p));
      console.log(problems.length ? `${problems.length} problem(s). Fix before any deploy.` : 'plan ok');
      process.exit(problems.length ? 1 : 0);
    }
    if (cmd === 'audit') {
      const live = JSON.parse(fs.readFileSync(arg3, 'utf8'));
      const rows = audit(reg, live);
      console.log(md(rows));
      const bad = rows.filter(r => r.bad).length;
      console.log(bad ? `\n${bad} workflow(s) need a move or a fix. Moves are done by the owner in the UI; the agent never moves with the API until a test proved it.` : '\ninstance is organised');
      process.exit(bad ? 1 : 0);
    }
    if (cmd === 'deploy') {
      const r = deployOk(reg, arg3);
      console.log(`${r.ok ? 'ALLOWED' : 'REFUSED'}: ${arg3}. ${r.why}`);
      process.exit(r.ok ? 0 : 1);
    }
    console.error('usage: folder_guard.js plan registry.json | audit registry.json live.json | deploy registry.json "<name>"');
    process.exit(2);
  } catch (e) { console.error('ERROR: ' + e.message); process.exit(2); }
}

module.exports = { plan, audit, deployOk, md };
