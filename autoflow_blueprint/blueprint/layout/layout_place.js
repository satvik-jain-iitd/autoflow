#!/usr/bin/env node
/**
 * layout_place.js — set every node position and write every sticky note from a step plan.
 * The build script calls this. Nobody places nodes by hand (B12.2).
 *
 * Input: a plan object
 * {
 *   main: true|false,                 // MAIN gets a START HERE box first
 *   start: { does, target, test, stop, config, owner },   // text for START HERE (MAIN only)
 *   steps: [
 *     { title: 'LOAD CONFIG', what: 'Reads Config. Checks the kill switch.', needs: 'Config keys: dry_run',
 *       colour: 'logic',                // input | logic | model | write | error
 *       rows: [ ['Trigger', 'Config'], ['Kill switch?'] ]   // node names; one array per row, left to right
 *     }, ...
 *   ],
 *   loops: ['BOX A>BOX B']            // declared loop-backs (only these may point left)
 * }
 * and the workflow JSON whose nodes carry those names.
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

const STICKY_TYPE = 'n8n-nodes-base.stickyNote';
const COLOUR = { input: 4, logic: 1, model: 6, write: 3, error: 2, start: 5 }; // n8n sticky colour ids
const STEP_X = 60, STEP_Y = 60;     // x,y of the first box
const COL_GAP = 200;                // gap between boxes (B12.3 says >= 160)
const NODE_DX = C.NODE_W + 80;      // node pitch across (leaves room for labels)
const NODE_DY = C.NODE_H + C.LABEL_H + 60; // node pitch down
const PAD = 40;                     // box inner padding around nodes

function stickyContent(step) {
  return `## ${step.title}\n**What:** ${step.what}\n**Needs:** ${step.needs}`;
}
function startContent(s) {
  return [
    '## START HERE',
    `**Does:** ${s.does}`,
    `**Target:** ${s.target}`,
    `**Config:** ${s.config || 'Config node, first after the trigger. All tunables live there.'}`,
    `**Test:** ${s.test}`,
    `**Stop:** ${s.stop || 'Set kill_switch = true in Config, or deactivate the workflow.'}`,
    `**Owner:** ${s.owner || 'Satvik'}`,
  ].join('\n');
}

function place(plan, wf) {
  const nodes = (wf.nodes || []).filter(n => n.type !== STICKY_TYPE);
  const byName = Object.fromEntries(nodes.map(n => [n.name, n]));
  const stickies = [];
  let x = STEP_X;

  const boxes = [];
  if (plan.main) {
    const content = startContent(plan.start || {});
    const w = 360;
    const fake = { parameters: { content, width: w } };
    const h = Math.max(C.SCALE_MIN_H, Math.ceil(stickyTextHeight(fake) / 20) * 20 + 20);
    boxes.push({ x, y: STEP_Y, w, h, content, colour: COLOUR.start });
    x += w + COL_GAP;
  }

  for (const step of plan.steps) {
    const rows = step.rows || [[]];
    // Row r starts one column RIGHT of the last node of row r-1, so a link into the next row
    // runs down-and-right (n8n draws a clean curve). A link straight down or back-left makes n8n
    // draw a loop-around curve over the label (B12.4). Compute each row's starting column.
    // AutoFlow addition: step.grid = true means "rows are a grid". Every row starts in column 0,
    // a null cell is an empty place, and the pitch is wide enough for two full-width labels.
    const grid = !!step.grid;
    const DX = grid ? C.LABEL_MAX_W + C.NODE_MIN_GAP_X : NODE_DX;
    const startCol = [];
    let col = 0;
    rows.forEach((row, ri) => { startCol[ri] = grid ? 0 : col; col = col + Math.max(0, row.length - 1) + 1; });
    const cols = Math.max(1, ...rows.map((r, ri) => startCol[ri] + r.length));
    const content = stickyContent(step);
    const w = Math.max(C.SCALE_MIN_W, PAD * 2 + (cols - 1) * DX + Math.max(C.NODE_W, C.LABEL_MAX_W));
    const band = stickyTextHeight({ parameters: { content, width: w } });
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
    x += w + COL_GAP;
  }

  const unplaced = nodes.filter(n => !n._placed).map(n => n.name);
  if (unplaced.length) throw new Error(`these nodes are in no step: ${unplaced.join(', ')}`);
  nodes.forEach(n => delete n._placed);

  // all boxes share the top; stretch each to the tallest so the row reads as one band
  const maxH = Math.max(...boxes.map(b => b.h));
  boxes.forEach((b, i) => stickies.push({
    id: `sticky-${i}`,
    name: `Sticky Note ${i}`,
    type: STICKY_TYPE,
    typeVersion: 1,
    position: [b.x, b.y],
    parameters: { content: b.content, width: b.w, height: maxH, color: b.colour },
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

module.exports = { place, stickyContent, startContent, COLOUR };
