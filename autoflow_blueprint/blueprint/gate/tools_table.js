#!/usr/bin/env node
/**
 * tools_table.js - fills the table BEFORE YOU START (rule B12.15): the tools a person must have before a MAIN can run, each with
 * what it does here, where the account is made, the pages in n8n's docs, and what else can be used.
 *
 *   node tools_table.js plan.json wf.json [--helpers=a.json,b.json | --helpers=folder] [--tools=project_tools.json] > plan.tools.json
 *   node tools_table.js plan.json wf.json --show        only lists the tools that were found, and where
 *
 * Nobody types the rows. They come from the steps of the workflow and of every helper workflow that it runs, so the table cannot
 * promise a tool that is not there or forget one that is. tools.json holds the known tools and their links.
 *
 * The plan of a MAIN says only what a script cannot know:
 *   "tools": {
 *     "does":   { "Telegram": "It tells the owner what came in." },      one sentence per tool, 5 to 16 words. Rows follow this order
 *     "or":     { "Telegram": ["Slack"] },                               another way. Only one that has a built step (it may be switched off)
 *     "as":     { "graph.facebook.com": "Instagram", "emailSend": "Gmail" },   which tool stands behind a site or a mail step
 *                 also by step name, for a web request whose address is made at run time: { "Ask the AI": ["OpenAI", "Groq"] }
 *     "ignore": { "cdn.myshop.com": "our own pictures" },                a site or a step that is no tool, with the reason
 *     "leave_out": { "Gmail": "from this door we answer on WhatsApp" },  a tool that a helper has but this MAIN never reaches
 *     "logos":  { "Telegram": "https://mysite.com/telegram.svg" },       optional. Small files: 40 px high (n8n cannot set a size)
 *     "logo_ok":{ "Slack": "licence of 3 May" }                          only when the brand said yes
 *   }
 *
 * Exit code 0 = filled, 1 = something is missing or not true, 2 = could not read a file. No dependencies. Node 18+. Reads files only.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { parseNote, kindOf, wordsOf } = require('./reader_check');
const BASE = JSON.parse(fs.readFileSync(path.join(__dirname, 'tools.json'), 'utf8'));

// The known tools, plus the ones a project adds in its own file (same form as tools.json). That file may also hold "as" and
// "ignore", so a project with many workflows says those once and not in every plan.
function catalogue(extra = {}) {
  return { ...BASE, tools: { ...BASE.tools, ...(extra.tools || {}) }, shared: { ...BASE.shared, ...(extra.shared || {}) },
    as: extra.as || {}, ignore: extra.ignore || {}, not_tools: BASE.not_tools.concat(extra.not_tools || []), plain_steps: BASE.plain_steps.concat(extra.plain_steps || []) };
}
const short = (type) => String(type || '').split('.').pop();
const hostFits = (host, rule) => (rule.startsWith('*.') ? host.endsWith(rule.slice(1)) : host === rule);
function sitesIn(text) { return [...new Set([...String(text).matchAll(/https?:\/\/([a-z0-9-]+(?:\.[a-z0-9-]+)+)/gi)].map((m) => m[1].toLowerCase()))]; }

// The workflow and every helper it runs, whatever the depth. A helper is found by its id, its name or its file name.
function family(wf, helpers) {
  const all = [wf]; const missing = [];
  for (let i = 0; i < all.length; i++) for (const n of all[i].nodes || []) {
    if (!['executeWorkflow', 'toolWorkflow'].includes(short(n.type)) || n.disabled) continue;
    const w = (n.parameters || {}).workflowId; const id = w && typeof w === 'object' ? w.value : w; const name = (w && w.cachedResultName) || '';
    const h = (helpers || []).find((x) => (id && (x.id === id || x.name === id || x._file === id)) || (name && (x.name === name || x._file === name)));
    if (!h) missing.push(`${name || id || 'without a name'}" (step "${n.name}")`); else if (!all.includes(h)) all.push(h);
  }
  return { all, missing: [...new Set(missing)] };
}

// Which tools do the steps talk to? tools = in use, built = has a step, even a switched-off one.
function find(wf, helpers, cat = catalogue(), say = {}) {
  const { all, missing } = family(wf, helpers); const seen = new Map(); const problems = []; const notes = []; const asked = new Set(); const as = { ...cat.as, ...say.as }; const ignore = { ...cat.ignore, ...say.ignore };
  const add = (tool, n, off) => { const s = seen.get(tool) || { on: false, at: [], types: new Set() }; s.on = s.on || !off; s.types.add(short(n.type).replace(/Tool$/, '')); if (!s.at.includes(n.name)) s.at.push(n.name); seen.set(tool, s); };
  for (const m of missing) problems.push(`the helper "${m} was not given: its tools would be missing from the table (--helpers=)`);
  for (const [k, why] of Object.entries(ignore)) if (!String(why || '').trim()) problems.push(`"${k}" is set aside without a reason (plan: tools.ignore)`);
  const asked_for = (key) => [].concat(as[key] || []); const used = new Set();
  for (const k of Object.keys(as)) for (const t of asked_for(k)) if (!cat.tools[t]) problems.push(`the plan says "${k}" is ${t}, but tools.json has no tool with that name`);
  const which = (key, n, off) => { // a site or a step type that can stand for several tools
    if (as[key]) { used.add(key); for (const t of asked_for(key)) if (cat.tools[t]) add(t, n, off); return true; }
    if (cat.shared[key]) { if (!asked.has(key)) problems.push(`"${key}" (step "${n.name}") can be ${cat.shared[key].join(', ')}: say which one in the plan (tools.as)`); asked.add(key); return true; }
    return false;
  };
  for (const w of all) for (const n of w.nodes || []) {
    const raw = short(n.type); const bare = raw.replace(/Tool$/, ''); const off = !!n.disabled;
    if (raw === 'stickyNote') continue;
    if (/^simulate/i.test(raw)) { problems.push(`step "${n.name}" is n8n's Simulate step: it shows a logo and does nothing, so a reader is misled. Take it out`); continue; }
    if (n.name in ignore) { used.add(n.name); continue; }
    if (as[n.name]) { which(n.name, n, off); continue; }
    if (which(raw, n, off) || which(bare, n, off)) continue;
    const app = Object.entries(cat.tools).find(([, d]) => d.nodes.includes(raw) || d.nodes.includes(bare));
    if (app) { add(app[0], n, off); continue; }
    if (!cat.plain_steps.includes(raw)) { problems.push(`step "${n.name}" is of the type "${raw}", which tools.json does not know: open the tool's own page and its page on docs.n8n.io, then add it to your project's tools file (--tools=)`); continue; }
    if (off) continue;
    if (/^(httpRequest|toolHttpRequest|graphql)$/.test(raw)) { const url = String((n.parameters || {}).url || (n.parameters || {}).endpoint || ''); if (!sitesIn(url).length) problems.push(`step "${n.name}" calls an address that is made at run time, so no script can see its tool: say it in the plan by the step's name (tools.as), or why it is none (tools.ignore)`); }
    if (/^(httpRequest|toolHttpRequest|graphql|code|function|functionItem|toolCode)$/.test(raw)) for (const site of sitesIn(JSON.stringify(n.parameters || {}))) {
      if (site in ignore) { used.add(site); continue; } if (cat.not_tools.includes(site) || which(site, n, off)) continue;
      const t = Object.entries(cat.tools).find(([, d]) => d.hosts.some((h) => hostFits(site, h)));
      if (!t) { problems.push(`step "${n.name}" names the site ${site}, which tools.json does not know: is it a tool (tools.as, or your project's tools file) or not (tools.ignore, with the reason)?`); continue; }
      add(t[0], n, off);
      if (raw === 'httpRequest' && t[1].own_step !== false) notes.push(`step "${n.name}" calls ${t[0]} by a plain web request. n8n has its own ${t[0]} step, which carries the logo: use it if it can do the same`);
    }
  }
  for (const k of [...Object.keys(say.as || {}), ...Object.keys(say.ignore || {})]) if (!used.has(k)) notes.push(`the plan speaks of "${k}" (tools.as or tools.ignore), but no step has that name, type or site`);
  const names = [...seen.keys()];
  return { tools: names.filter((t) => seen.get(t).on), built: names, at: Object.fromEntries([...seen].map(([t, s]) => [t, s.at])), types: Object.fromEntries([...seen].map(([t, s]) => [t, s.types])), problems: [...new Set(problems)], notes: [...new Set(notes)] };
}

const ORDER = ['chat', 'mail', 'leads', 'social', 'calendar', 'ai', 'money', 'list', 'files']; // the tools a client knows best come first
function fillTable(plan, wf, helpers = [], cat = catalogue()) {
  const say = plan.tools || {}; const got = find(wf, helpers, cat, say); const problems = got.problems.slice(); const does = say.does || {}; const or = say.or || {}; const logos = say.logos || {};
  const out = say.leave_out || {}; const other = new Set(Object.values(or).flat().concat(Object.keys(out))); const told = Object.keys(does); const rank = (t) => (told.includes(t) ? told.indexOf(t) : t === 'n8n tables' ? 199 : 100 + (ORDER.indexOf(cat.tools[t].kind) + 1 || 50));
  const use = got.tools.filter((t) => !other.has(t)).map((t, i) => [t, i]).sort((a, b) => rank(a[0]) - rank(b[0]) || a[1] - b[1]).map(([t]) => t);
  for (const t of Object.keys(does)) if (t !== 'n8n' && !use.includes(t)) problems.push(`the plan says what ${t} does, but no step in use talks to it`);
  for (const [t, why] of Object.entries(out)) { if (!got.tools.includes(t)) problems.push(`the plan leaves out ${t}, but no step in use talks to it`); if (!String(why || '').trim()) problems.push(`${t} is left out without a reason (plan: tools.leave_out)`); }
  for (const [t, ways] of Object.entries(or)) { if (!use.includes(t)) problems.push(`the plan names another way for ${t}, but no step in use talks to ${t}`);
    for (const x of ways) if (!got.built.includes(x)) problems.push(`the plan offers ${x} in place of ${t}, but no step for ${x} is built (a switched-off step is enough)`); }
  const pick = (t, list) => list.filter((l) => !l[2] || l[2].some((x) => (got.types[t] || new Set()).has(x))).map((l) => [l[0], l[1]]);
  const page = (t) => { const d = cat.tools[t]; const l = pick(t, d.account)[0] || pick(t, d.n8n)[0]; return [t, l ? l[1] : '']; };
  const rows = ['n8n'].concat(use).map((t) => { const d = cat.tools[t]; const ways = or[t] || [];
    if (!does[t] && !d.does) problems.push(`nobody says what ${t} does here (steps: ${(got.at[t] || []).join(', ')}): write one sentence in the plan (tools.does)`);
    if (logos[t]) { if (!/^https:\/\//.test(logos[t])) problems.push(`the logo of ${t} needs an https address: n8n shows no other picture in a note`);
      if (!['ok', 'official'].includes(d.logo) && !(say.logo_ok || {})[t]) problems.push(`the logo of ${t}: ${cat.logo_rules[d.logo]}. Leave the logo out (the name alone is fine), or write who said yes in the plan (tools.logo_ok)`); }
    return { tool: t, logo: logos[t] || '', page: page(t)[1], must: ways.length ? 'Pick one' : d.must, does: does[t] || d.does || '', account: pick(t, d.account), none: d.no_account || 'Nothing to make', n8n: pick(t, d.n8n), other: (d.other || []).concat(ways.filter((x) => cat.tools[x]).map(page)) }; });
  for (const t of Object.keys(logos)) if (!rows.some((r) => r.tool === t)) problems.push(`the plan has a logo for ${t}, but ${t} has no row`);
  const need = { rows, know: rows.flatMap((r) => (cat.tools[r.tool].know || []).map((x) => `**${r.tool}:** ${x}`)).concat(say.know || []),
    builder: [Object.keys(or).length ? 'Pick another way in Config or switch its step on.' : '', ...rows.map((r) => cat.tools[r.tool].builder || ''), say.builder || ''].filter(Boolean).join(' ') || 'Connect each account in n8n under Credentials.' };
  return { need, problems: [...new Set(problems)], notes: got.notes, found: got };
}

// The gate's half: does the table on the canvas still match the steps? Every link must be one that somebody opened.
function checkTable(wf, { plan = {}, helpers = [], cat = catalogue(), kind = 'MAIN' } = {}) {
  const fails = []; const warns = []; const F = (msg) => fails.push({ rule: 'TOOLS', msg }); if (kind !== 'MAIN') return { pass: true, fails, warns };
  const note = (wf.nodes || []).filter((n) => short(n.type) === 'stickyNote').map((n) => parseNote((n.parameters || {}).content)).find((n) => kindOf(n.title) === 'need');
  if (!note) { F('no table "## BEFORE YOU START" left of START HERE: a person cannot see which tools they need. Add "tools" to the plan, then run tools_table.js plan.json wf.json > plan.tools.json'); return { pass: false, fails, warns }; }
  const made = fillTable(plan, wf, helpers, cat); for (const p of made.problems) if (!p.startsWith('nobody says')) F(p); // what the note says is read by reader_check.js for (const x of made.notes) warns.push({ rule: 'TOOLS', msg: x });
  const shown = note.lines.filter((l) => l.kind === 'row').slice(1).map((l) => l.tool).filter(Boolean); const want = made.need.rows.map((r) => r.tool);
  for (const t of want) if (!shown.includes(t)) F(`the steps use ${t}, but the table has no row for it: run tools_table.js again`);
  for (const t of shown) if (!want.includes(t)) F(`the table has a row for ${t}, but no step in use talks to it: run tools_table.js again`);
  const known = new Set(Object.values(cat.tools).flatMap((d) => [...d.account, ...d.n8n, ...(d.other || [])].map((l) => l[1]))); const unread = new Set(Object.values(cat.tools).flatMap((d) => d.title_only || []));
  for (const l of note.lines) for (const [, words, url] of (l.raw || '').matchAll(/(?<!!)\[([^\]]*)\]\(([^)\s]*)\)/g)) { if (!known.has(url)) F(`the link "${words}" (${url}) is not in tools.json: open the page first, then add it there or in your project's tools file`); else if (unread.has(url)) warns.push({ rule: 'TOOLS', msg: `the page behind "${words}" could not be read by a program: open it once yourself` }); }
  return { pass: !fails.length, fails, warns };
}

function readHelpers(value) { // files with commas between them, or one folder
  if (!value) return []; const files = fs.existsSync(value) && fs.statSync(value).isDirectory() ? fs.readdirSync(value).filter((f) => f.endsWith('.json')).map((f) => path.join(value, f)) : value.split(',');
  return files.map((f) => ({ ...JSON.parse(fs.readFileSync(f, 'utf8')), _file: path.basename(f, '.json') })).filter((w) => Array.isArray(w.nodes));
}
module.exports = { find, fillTable, checkTable, catalogue, readHelpers };

if (require.main === module) {
  const a = process.argv.slice(2); const files = a.filter((x) => !x.startsWith('--')); const val = (n) => { const x = a.find((y) => y.startsWith(n + '=')); return x ? x.slice(n.length + 1) : ''; };
  if (files.length < 2) { console.error('usage: node tools_table.js plan.json wf.json [--helpers=a.json,b.json|folder] [--tools=project_tools.json] [--show] > plan.tools.json'); process.exit(2); }
  let plan; let wf; let helpers; let cat;
  try { [plan, wf] = files.map((f) => JSON.parse(fs.readFileSync(f, 'utf8'))); helpers = readHelpers(val('--helpers')); cat = catalogue(val('--tools') ? JSON.parse(fs.readFileSync(val('--tools'), 'utf8')) : {}); } catch (e) { console.error('cannot read: ' + e.message); process.exit(2); }
  if (!plan.main) { console.error('only a MAIN has the table (a SUB is not what a client sets up). Nothing to do.'); process.exit(1); }
  const r = fillTable(plan, wf, helpers, cat);
  if (a.includes('--show')) { for (const t of r.found.built) console.log(`${t}${r.found.tools.includes(t) ? '' : ' (switched off)'}: ${r.found.at[t].join(', ')}`); }
  for (const n of r.notes) console.error('look  ' + n); for (const p of r.problems) console.error('FAIL  ' + p);
  if (r.problems.length) process.exit(1);
  if (!a.includes('--show')) process.stdout.write(JSON.stringify({ ...plan, need: r.need }, null, 2) + '\n');
}
