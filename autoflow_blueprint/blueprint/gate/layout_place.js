#!/usr/bin/env node
/**
 * layout_place.js — set every node position and write every sticky note from a step plan.
 * The build script calls this. Nobody places nodes by hand (B12.2).
 *
 * Input: a plan object (reader notes, rule B12.1 of 24 Dec 2026)
 * {
 *   main: true,                       // a MAIN gets a START HERE box first
 *   start: { job, person: [...], example, people,             // the reader's part
 *            does, target, config, test, stop, owner },       // the builder's part
 *   here:  { from, job, person: [...], back, example },       // a SUB (main: false) gets a YOU ARE HERE box instead
 *   steps: [                          // one entry = one step a PERSON would take. As many as the lines in person.
 *     { title: 'FIND WHAT IS DUE',    // a verb and a thing
 *       like: 'You look down the list and mark the orders that are late.',      // one sentence, starts with "You"
 *       what: ['...', '...'],         // full sentences, one per bullet
 *       cases: [ { label: 'If nothing is late', lines: ['...'] } ],             // optional
 *       needs: 'Data Table orders. Config: late_after_days',                    // the builder's one line
 *       card: { comes_in: ['...'], after: ['...'] },          // the data card; {facts} are filled by fill_cards.js
 *       colour: 'logic',              // input | logic | model | write | error
 *       rows: [ ['Start each morning', 'Config'], ['Stop switch on?'] ],        // step (node) names, one array per row
 *       grid: true                    // optional: rows are a grid, every row starts in column 0, null = empty place
 *     }, ...
 *   ],
 *   tools: { does: { Telegram: 'It tells the team what is late.' } },   // a MAIN: see tools_table.js, which reads this and writes:
 *   need:  { rows, know, builder },   // the table BEFORE YOU START, left of START HERE. Never typed by hand
 *   loops: ['ASK EACH ONE>ASK EACH ONE'],                     // declared loop-backs, by title (only these may point left)
 *   skips: ['FIND WHAT IS DUE>TELL THE TEAM']                 // declared links that pass a box through its empty row
 * }
 * and the workflow JSON whose nodes carry those names.
 *
 * Old notes (`what` as one text, **What:** and **Needs:**) are refused, so a new or edited workflow cannot slip back.
 * Only for an untouched older workflow: put "old_notes": true in the plan.
 *
 * Output: the same workflow JSON with positions set and one sticky per step (plus START HERE).
 * Existing stickies are replaced.
 *
 * Usage as CLI:  node layout_place.js plan.json workflow.json > placed.json
 * Usage as lib:  const { place } = require('./layout_place'); place(plan, wf)
 */
'use strict';
const fs = require('fs');
const { C, stickyTextHeight } = require('./layout_check');
const { outsideLinks } = require('./reader_check');

const STICKY_TYPE = 'n8n-nodes-base.stickyNote';
const COLOUR = { input: 4, logic: 1, model: 6, write: 3, error: 2, start: 5, card: 7, need: 7 }; // n8n sticky colour ids
const STEP_X = 60, STEP_Y = 60;     // x,y of the first box
const COL_GAP = 200;                // gap between boxes (B12.3 says >= 160)
const NODE_DX = C.NODE_W + 80;      // node pitch across (leaves room for labels)
const NODE_DY = C.NODE_H + C.LABEL_H + 60; // node pitch down
const PAD = 40;                     // box inner padding around nodes
const READER_MIN_W = 480;           // a box with reader text is at least this wide, so a sentence wraps little
const OVERVIEW_W = 560;             // width of START HERE / YOU ARE HERE when it tells the job
const NEED_W = 1400;                // width of BEFORE YOU START, the table of tools
const CARD_GAP = 160;               // gap between the step row and the data card row (B12.3: >= 160)

const isReader = (step) => Array.isArray(step.what);
function stickyContent(step, i, n) {
  if (!isReader(step)) return `## ${step.title}\n**What:** ${step.what}\n**Needs:** ${step.needs}`;
  const L = [`## STEP ${i + 1} OF ${n} · ${step.title}`, `**Like a person:** ${step.like}`, '**What happens:**'];
  for (const x of step.what) L.push(`- ${x}`);
  for (const c of step.cases || []) {
    if (c.lines.length === 1) L.push(`**${c.label}:** ${c.lines[0]}`);
    else { L.push(`**${c.label}:**`); for (const x of c.lines) L.push(`- ${x}`); }
  }
  L.push(`**For the builder:** ${step.needs}`);
  return L.join('\n');
}
function jobLines(s) {
  // The reader's part of an overview box: the job, the steps a person would take, the example, who stays in charge.
  const L = [];
  if (s.from) L.push(`**Who hands over the work:** ${s.from}`);
  L.push(s.from ? `**The job here:** ${s.job}` : `**The job:** ${s.job}`);
  if ((s.person || []).length) { L.push('**If a person did this job, they would:**'); s.person.forEach((x, i) => L.push(`${i + 1}. ${x}`)); }
  if (s.back) L.push(`**What goes back:** ${s.back}`);
  if (s.example) L.push(`**Our example:** ${s.example}`);
  if (s.people) L.push(`**People stay in charge:** ${s.people}`);
  return L;
}
function hereContent(h) { return ['## YOU ARE HERE'].concat(jobLines(h)).join('\n'); }
function cardContent(i, card) {
  const L = [`## DATA AFTER STEP ${i + 1}`];
  if ((card.comes_in || []).length) { L.push('**What comes in:**'); for (const x of card.comes_in) L.push(`- ${x}`); }
  L.push('**After this step:**'); for (const x of card.after || []) L.push(`- ${x}`);
  return L.join('\n');
}
function startContent(s) {
  return ['## START HERE'].concat(s.job ? jobLines(s).concat(['**For the builder:** The lines below are for the person who sets this up.']) : []).concat([
    `**Does:** ${s.does}`,
    `**Target:** ${s.target}`,
    `**Config:** ${s.config || 'Config node, first after the trigger. All tunables live there.'}`,
    `**Test:** ${s.test}`,
    `**Stop:** ${s.stop || 'Set kill_switch = true in Config, or deactivate the workflow.'}`,
    `**Owner:** ${s.owner || 'Satvik'}`,
  ]).join('\n');
}

// The table of tools. n8n draws a Markdown table with no lines and no space of its own, so empty columns and rows keep the words apart.
const NEED_HEAD = ['Tool', 'Must have?', 'What it does here', 'Make the account here', 'n8n guide', 'Or use this'];
function needContent(need) {
  const one = (t) => t.replace(/ /g, '&nbsp;'); // a short cell stays on one line
  const list = (ls) => ls.map(([w, u]) => (u ? `[${w}](${u})` : w)).join(', '); const pics = need.rows.some((r) => r.logo);
  const line = (cells, pic) => `| ${pics ? (pic || '&nbsp;') + ' | ' : ''}${cells.join(' | &emsp;&emsp; | ')} |`; const wide = 2 * NEED_HEAD.length - (pics ? 0 : 1); const air = '|' + ' &nbsp; |'.repeat(wide);
  // A name with a dot in it (Cal.com) would become a link by itself, so it gets the right one.
  const name = (r) => (/\w\.\w/.test(r.tool) && r.page ? `**[${r.tool}](${r.page})**` : `**${one(r.tool)}**`);
  const L = ['## BEFORE YOU START', '**What you need:** Get these tools ready first, and then this workflow can run.', '', line(NEED_HEAD.map(one), '&nbsp;'.repeat(11)), '|' + ' :--- |'.repeat(wide)];
  for (const r of need.rows) L.push(air, line([name(r), one(r.must), r.does, list(r.account) || r.none || 'Nothing to make', list(r.n8n), list(r.other || []) || 'No other way yet'], r.logo ? `![${r.tool}](${r.logo})` : ''));
  L.push(air, ''); for (const x of need.know || []) L.push(`- ${x}`); if ((need.know || []).length) L.push('');
  return L.concat(`**For the builder:** ${need.builder}`).join('\n');
}
// Two things n8n does to a note, kept away here: a line right after a list slides into the last bullet, and a name such as
// install.py becomes a link to a strange site.
function tidyNote(text) {
  let out = text.replace(/^((?:- |\d+\. ).*)\n(?!- |\d+\. |\s*\n|$)/gm, '$1\n\n');
  for (const w of new Set(outsideLinks(out))) out = out.replace(new RegExp('(?<![\\w@./`-])' + w.replace(/[.]/g, '\\.') + '(?![\\w`-]|\\.\\w)', 'g'), '`' + w + '`');
  return out;
}

// The plan names loops and skips by the short titles. The checker knows the full box titles, so make those.
function links(plan) {
  const steps = plan.steps || [];
  const full = (t) => { const i = steps.findIndex((s) => s.title === t.trim()); return i < 0 || !isReader(steps[i]) ? t.trim() : `STEP ${i + 1} OF ${steps.length} · ${steps[i].title}`; };
  const both = (list) => (list || []).map((x) => x.split('>').map(full).join('>'));
  return { loops: both(plan.loops), skips: both(plan.skips) };
}

function place(plan, wf) {
  const nodes = (wf.nodes || []).filter(n => n.type !== STICKY_TYPE);
  const byName = Object.fromEntries(nodes.map(n => [n.name, n]));
  const stickies = [];
  let x = STEP_X;

  const boxes = [];
  const tidy = plan.steps.some(isReader) ? tidyNote : (t) => t; // an untouched older workflow keeps its text to the letter
  if (plan.main && plan.need) { // the table of tools, left of START HERE
    const content = tidy(needContent(plan.need));
    boxes.push({ x, y: STEP_Y, w: NEED_W, h: Math.ceil(stickyTextHeight({ parameters: { content, width: NEED_W } }) / 20) * 20 + 20, content, colour: COLOUR.need });
    x += NEED_W + COL_GAP;
  }
  if (plan.main || plan.here) {
    const told = plan.main ? !!(plan.start || {}).job : true;
    const content = tidy(plan.main ? startContent(plan.start || {}) : hereContent(plan.here));
    const w = told ? OVERVIEW_W : 360;
    const fake = { parameters: { content, width: w } };
    const h = Math.max(C.SCALE_MIN_H, Math.ceil(stickyTextHeight(fake) / 20) * 20 + 20);
    boxes.push({ x, y: STEP_Y, w, h, content, colour: COLOUR.start });
    x += w + COL_GAP;
  }

  const cards = [];
  const reader = plan.steps.filter(isReader).length;
  if (reader && reader !== plan.steps.length) throw new Error('every step of a workflow has reader notes, or none has');
  if (!reader && !plan.old_notes) throw new Error('old note form: write `what` as a list of full sentences and add `like` and `card` (references/reader-notes.md). For an untouched older workflow only, put "old_notes": true in the plan');
  // The shape of every step box first: columns, width, text, and the height of its text band.
  const geoms = plan.steps.map((step, si) => {
    const rows = step.rows || [[]];
    // Row r starts one column RIGHT of the last node of row r-1, so a link into the next row
    // runs down-and-right (n8n draws a clean curve). A link straight down or back-left makes n8n
    // draw a loop-around curve over the label (B12.4). Compute each row's starting column.
    // step.grid = true means "rows are a grid". Every row starts in column 0,
    // a null cell is an empty place, and the pitch is wide enough for two full-width labels.
    const grid = !!step.grid;
    const DX = grid ? C.LABEL_MAX_W + C.NODE_MIN_GAP_X : NODE_DX;
    const startCol = [];
    let col = 0;
    rows.forEach((row, ri) => { startCol[ri] = grid ? 0 : col; col = col + Math.max(0, row.length - 1) + 1; });
    const cols = Math.max(1, ...rows.map((r, ri) => startCol[ri] + r.length));
    const content = tidy(stickyContent(step, si, plan.steps.length));
    const w = Math.max(isReader(step) ? READER_MIN_W : C.SCALE_MIN_W, PAD * 2 + (cols - 1) * DX + Math.max(C.NODE_W, C.LABEL_MAX_W));
    return { rows, DX, startCol, content, w, band: stickyTextHeight({ parameters: { content, width: w } }) };
  });
  // Reader notes: every box gets the tallest text band, so the first nodes of all boxes line up (B12.4).
  const sharedBand = reader ? Math.max(...geoms.map(g => g.band)) : null;
  plan.steps.forEach((step, si) => {
    const { rows, DX, startCol, content, w } = geoms[si];
    const band = sharedBand === null ? geoms[si].band : sharedBand;
    const h = Math.ceil((band + PAD + rows.length * NODE_DY) / 20) * 20;
    const nodeTop = STEP_Y + band + PAD;
    rows.forEach((row, ri) => row.forEach((name, ci) => {
      if (name === null || name === undefined) return;
      const n = byName[name];
      if (!n) throw new Error(`plan names node "${name}" but the workflow has no such node`);
      n.position = [x + PAD + (C.LABEL_MAX_W - C.NODE_W) / 2 + (startCol[ri] + ci) * DX, nodeTop + ri * NODE_DY];
      n._placed = true;
    }));
    boxes.push({ x, y: STEP_Y, w, h, content, colour: COLOUR[step.colour] || COLOUR.logic });
    if (step.card) {
      const cc = tidy(cardContent(si, step.card));
      cards.push({ x, w, content: cc, colour: COLOUR.card,
        h: Math.max(C.SCALE_MIN_H, Math.ceil((stickyTextHeight({ parameters: { content: cc, width: w } }) + 20) / 20) * 20) });
    }
    x += w + COL_GAP;
  });

  const unplaced = nodes.filter(n => !n._placed).map(n => n.name);
  if (unplaced.length) throw new Error(`these nodes are in no step: ${unplaced.join(', ')}`);
  nodes.forEach(n => delete n._placed);

  // all boxes share the top; stretch each to the tallest so the row reads as one band
  const maxH = Math.max(...boxes.map(b => b.h));
  // Data cards: a second row under the step row. Every card sits under its own step box and the cards share one top and
  // one height (B12.4: boxes in one row share a top).
  const cardH = cards.length ? Math.max(...cards.map(c => c.h)) : 0;
  boxes.concat(cards.map(c => Object.assign(c, { y: STEP_Y + maxH + CARD_GAP, card: true }))).forEach((b, i) => stickies.push({
    id: `sticky-${i}`,
    name: `Sticky Note ${i}`,
    type: STICKY_TYPE,
    typeVersion: 1,
    position: [b.x, b.y],
    parameters: { content: b.content, width: b.w, height: b.card ? cardH : maxH, color: b.colour },
  }));

  return { ...wf, nodes: [...stickies, ...nodes] };
}

if (require.main === module) {
  const [planFile, wfFile] = process.argv.slice(2);
  if (!planFile || !wfFile) { console.error('usage: node layout_place.js plan.json workflow.json > placed.json'); process.exit(2); }
  const plan = JSON.parse(fs.readFileSync(planFile, 'utf8'));
  const wf = JSON.parse(fs.readFileSync(wfFile, 'utf8'));
  process.stdout.write(JSON.stringify(place(plan, wf), null, 2) + '\n');
}

module.exports = { place, links, stickyContent, startContent, hereContent, cardContent, needContent, tidyNote, COLOUR };
