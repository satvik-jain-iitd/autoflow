#!/usr/bin/env node
/**
 * layout_check.js — enforce canvas layout rules (rulebook B12) on an n8n workflow JSON.
 *
 * Usage:
 *   node layout_check.js <workflow.json> [--main] [--json] [--loops=A>B,C>D] [--skips=A>D]
 *
 *   --main          the file is a MAIN workflow: it must also have a START HERE box
 *   --json          print the result as JSON (for build scripts)
 *   --loops=...     declared loop-backs (source box title > target box title). Only these may point left.
 *   --plan=...      the plan file; its loops and skips are used (use this when a box title holds a comma)
 *   --skips=...     declared skip links (source box title > target box title). Only these may cross a box that is not
 *                   theirs, and only through an empty row of it: never over a node, never over the note text
 *   --strict        warnings count as failures
 *
 * This file checks the SHAPE of the canvas. reader_check.js checks the WORDS and the human steps. canvas_gate.js runs both.
 *
 * Exit code 0 = pass, 1 = fail, 2 = could not read file.
 *
 * No dependencies. Node 18+.
 *
 * What it checks (every rule names the B12 line it enforces):
 *   B12.1  every sticky has "## TITLE", "**What:**", "**Needs:**"; every non-sticky node is inside exactly one box
 *          Reader notes (B12.1, 24 Dec 2026): a step box may say "**What happens:**" and "**For the builder:**" instead.
 *          Two more note kinds hold no nodes: "## YOU ARE HERE" (the overview box of a SUB) and "## DATA AFTER STEP n"
 *          (a data card). A data card sits under its step box: same left edge, same width.
 *   B12.3  boxes do not overlap; gap between boxes >= MIN_GAP; node text does not touch a box edge;
 *          the note text band fits the box (estimated from the text itself), nodes start below it
 *   B12.4  links between boxes go left to right unless declared as a loop; no link crosses a foreign box;
 *          no link passes through a node; boxes in one row share a top
 *   TEXT   node labels do not overlap each other or another node's icon (the "text on icon" bug)
 *   SCALE  boxes are not absurdly large or tiny for their content (wasted canvas or cramped)
 *   START  (--main) one box titled "## START HERE" sits leftmost, and holds the onboarding lines
 */

'use strict';
const fs = require('fs');
const path = require('path');

// ---- n8n canvas constants (measured on n8n 1.x / 2.x new canvas, zoom 1) ----
// Change here, nowhere else. Keep in sync with references/canvas-constants.md.
const C = {
  NODE_W: 100,            // square node body
  NODE_H: 100,
  LABEL_H: 24,            // name label rendered below the node body
  LABEL_CHAR_W: 7.2,      // average px per character of a node label (13px font)
  LABEL_MAX_W: 180,       // n8n wraps/ellipses beyond this; we treat it as the label box width cap
  LABEL_MIN_W: 60,        // a short label still has an icon under it; width of the hit box floor
  STICKY_PAD: 16,         // inner padding of a sticky note
  STICKY_CHAR_W: 7.0,     // body text 14px
  STICKY_LINE_H: 21,      // body line height
  STICKY_H2_H: 34,        // "## Title" line height incl. margin
  STICKY_H2_CHAR_W: 10.5, // h2 is ~1.5em
  STICKY_LIST_INDENT: 24,  // a list line starts this far in (reader format)
  STICKY_LIST_ITEM_GAP: 4, // space above each list line
  STICKY_BLOCK_GAP: 8,     // space between a text line and a list
  TABLE_CHAR_W: 8.2, TABLE_LINE_H: 16, // a table in a note: 16px text, lines close together, no space between rows
  LOGO_W: 60, LOGO_H: 60,  // one logo in a note: a 40 px picture with n8n's own space around it
  MIN_GAP: 160,           // rule B12.3 (we use 200 in builds)
  NODE_EDGE_PAD: 20,      // node (incl. label) must sit this far inside the box
  NODE_MIN_GAP_X: 40,     // horizontal clear space between two node hit boxes
  NODE_MIN_GAP_Y: 20,     // vertical clear space
  SCALE_MAX_EMPTY: 0.85,  // >85% of box area empty = oversized (warn)
  SCALE_MIN_W: 240,       // smaller than default sticky = cramped (fail)
  SCALE_MIN_H: 160,
};

const STICKY_TYPE = 'n8n-nodes-base.stickyNote';

// ---------- helpers ----------
function rect(x, y, w, h) { return { x1: x, y1: y, x2: x + w, y2: y + h }; }
function overlaps(a, b, pad = 0) {
  return a.x1 < b.x2 + pad && a.x2 + pad > b.x1 && a.y1 < b.y2 + pad && a.y2 + pad > b.y1;
}
function contains(outer, inner, pad = 0) {
  return inner.x1 >= outer.x1 + pad && inner.y1 >= outer.y1 + pad &&
         inner.x2 <= outer.x2 - pad && inner.y2 <= outer.y2 - pad;
}
function gapBetween(a, b) {
  // smallest axis-aligned gap; negative if overlapping
  const dx = Math.max(a.x1 - b.x2, b.x1 - a.x2);
  const dy = Math.max(a.y1 - b.y2, b.y1 - a.y2);
  if (dx < 0 && dy < 0) return -1;
  return Math.max(dx, dy) < 0 ? Math.min(Math.abs(dx), Math.abs(dy)) : Math.max(dx, dy);
}
// segment vs rect intersection (Liang–Barsky style, simple)
function segmentHitsRect(p, q, r) {
  if (contains(r, rect(p.x, p.y, 0, 0)) || contains(r, rect(q.x, q.y, 0, 0))) return true;
  const edges = [
    [{ x: r.x1, y: r.y1 }, { x: r.x2, y: r.y1 }],
    [{ x: r.x2, y: r.y1 }, { x: r.x2, y: r.y2 }],
    [{ x: r.x2, y: r.y2 }, { x: r.x1, y: r.y2 }],
    [{ x: r.x1, y: r.y2 }, { x: r.x1, y: r.y1 }],
  ];
  return edges.some(([a, b]) => segIntersect(p, q, a, b));
}
function segIntersect(p1, p2, p3, p4) {
  const d = (p2.x - p1.x) * (p4.y - p3.y) - (p2.y - p1.y) * (p4.x - p3.x);
  if (d === 0) return false;
  const t = ((p3.x - p1.x) * (p4.y - p3.y) - (p3.y - p1.y) * (p4.x - p3.x)) / d;
  const u = ((p3.x - p1.x) * (p2.y - p1.y) - (p3.y - p1.y) * (p2.x - p1.x)) / d;
  return t >= 0 && t <= 1 && u >= 0 && u <= 1;
}

// ---------- model ----------
function stickyRect(n) {
  const w = (n.parameters && n.parameters.width) || 240;
  const h = (n.parameters && n.parameters.height) || 160;
  return rect(n.position[0], n.position[1], w, h);
}
function nodeBody(n) { return rect(n.position[0], n.position[1], C.NODE_W, C.NODE_H); }
function labelRect(n) {
  const name = n.name || '';
  const w = Math.min(C.LABEL_MAX_W, Math.max(C.LABEL_MIN_W, name.length * C.LABEL_CHAR_W));
  const cx = n.position[0] + C.NODE_W / 2;
  return rect(cx - w / 2, n.position[1] + C.NODE_H, w, C.LABEL_H);
}
function nodeHit(n) { // body + label, the thing that must not touch anything
  const b = nodeBody(n), l = labelRect(n);
  return { x1: Math.min(b.x1, l.x1), y1: b.y1, x2: Math.max(b.x2, l.x2), y2: l.y2 };
}
// A bare word that n8n's Markdown turns into a link, because it ends like a web address: install.py (Paraguay), settings.ai.
// The endings are the ones of linkify-it, the library n8n uses. An example.com address and a mail address are left alone.
const AUTO_LINK = /(^|[\s("'*])((?!(?:[\w-]+\.)*example\.com)(?:[\w-]+\.)+(?:biz|com|edu|gov|net|org|pro|web|xxx|aero|asia|coop|info|museum|name|shop|a[cdefgilmnoqrstuwxz]|b[abdefghijmnorstvwyz]|c[acdfghiklmnoruvwxyz]|d[ejkmoz]|e[cegrstu]|f[ijkmor]|g[abdefghilmnpqrstuwy]|h[kmnrtu]|i[delmnoqrst]|j[emop]|k[eghimnprwyz]|l[abcikrstuvy]|m[acdeghklmnopqrstuvwxyz]|n[acefgilopruz]|om|p[aefghklmnrstwy]|qa|r[eosuw]|s[abcdeghijklmnortuvxyz]|t[cdfghjklmnortvwz]|u[agksyz]|v[aceginu]|w[fs]|y[et]|z[amw]))(?=$|[\s),;:"'*?!]|\.(?:\s|$))/g;
// Notes that hold no nodes (reader format): the overview boxes and the data cards.
function isDataCard(t) { return /^DATA AFTER STEP \d+$/.test(t || ''); }
function noteOnly(t) { return t === 'BEFORE YOU START' || t === 'START HERE' || t === 'YOU ARE HERE' || isDataCard(t); }
function stickyTitle(n) {
  const m = /^##\s+(.+)$/m.exec((n.parameters && n.parameters.content) || '');
  return m ? m[1].trim() : null;
}
// How tall a Markdown table renders: n8n gives each column a share of the width by its longest cell.
function tableHeight(lines, w) {
  const rows = lines.filter((l) => !/^\|[\s:|-]+\|$/.test(l)).map((l) => l.slice(1, -1).split(' | ').map((c) => ({ logo: /!\[/.test(c),
    text: c.replace(/!\[[^\]]*\]\([^)]*\)/g, '').replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/&emsp;/g, '  ').replace(/&nbsp;/g, ' ').replace(/\*\*/g, '').trim() })));
  if (!rows.length) return 0;
  const longest = rows[0].map((_, i) => Math.max(...rows.map((r) => (((r[i] || {}).text || '').length * C.TABLE_CHAR_W))));
  const fixed = rows[0].length * C.TABLE_LINE_H; const share = Math.min(1, (w - fixed) / Math.max(1, longest.reduce((a, b) => a + b, 0)));
  return rows.reduce((h, r) => h + Math.max(...r.map((c, i) => Math.max(C.TABLE_LINE_H * Math.max(1, Math.ceil((c.text.length * C.TABLE_CHAR_W) / Math.max(40, longest[i] * share * 0.9))), c.logo ? C.LOGO_H : 0))), 0);
}
// Estimate how tall the note text renders inside the box width.
function stickyTextHeight(n) {
  const content = (n.parameters && n.parameters.content) || '';
  const w = ((n.parameters && n.parameters.width) || 240) - 2 * C.STICKY_PAD;
  let h = C.STICKY_PAD;
  let wasList = null; // null = no body line yet
  h += tableHeight(content.split('\n').filter((l) => l.startsWith('|')), w);
  for (const raw of content.split('\n').filter((l) => !l.startsWith('|'))) {
    const line = raw.replace(/\*\*/g, '');
    if (!line.trim()) { h += C.STICKY_LINE_H * 0.5; continue; }
    // A line of logos: ![WhatsApp](https://...) ![Gmail](https://...). n8n shows the pictures side by side.
    if (/^(!\[[^\]]*\]\([^)\s]+\)\s*)+$/.test(line)) { h += C.LOGO_H * Math.max(1, Math.ceil((line.match(/!\[/g).length * C.LOGO_W) / w)); continue; }
    if (/^##\s/.test(line)) {
      const chars = line.replace(/^##\s+/, '').length;
      h += C.STICKY_H2_H * Math.max(1, Math.ceil((chars * C.STICKY_H2_CHAR_W) / w));
    } else {
      // A list line ("- text" or "1. text") is indented, and a list is its own block with a gap before and after it.
      const isList = /^\s*(-|\d+\.)\s/.test(line);
      const lw = isList ? w - C.STICKY_LIST_INDENT : w;
      h += C.STICKY_LINE_H * Math.max(1, Math.ceil((line.length * C.STICKY_CHAR_W) / lw));
      if (isList) h += C.STICKY_LIST_ITEM_GAP;
      if (wasList !== null && wasList !== isList) h += C.STICKY_BLOCK_GAP;
      wasList = isList;
    }
  }
  return h + C.STICKY_PAD;
}
function anchorOut(n) { return { x: n.position[0] + C.NODE_W, y: n.position[1] + C.NODE_H / 2 }; }
function anchorIn(n) { return { x: n.position[0], y: n.position[1] + C.NODE_H / 2 }; }

// ---------- main check ----------
function check(wf, opts = {}) {
  const fails = [], warns = [];
  const F = (rule, msg) => fails.push({ rule, msg });
  const W = (rule, msg) => warns.push({ rule, msg });

  const nodes = (wf.nodes || []).filter(n => Array.isArray(n.position));
  const stickies = nodes.filter(n => n.type === STICKY_TYPE);
  const real = nodes.filter(n => n.type !== STICKY_TYPE);
  const byName = Object.fromEntries(real.map(n => [n.name, n]));

  if (!stickies.length) F('B12.1', 'no sticky-note boxes at all');

  // B12.1 sticky content shape
  const titles = new Map();
  for (const s of stickies) {
    const c = (s.parameters && s.parameters.content) || '';
    const t = stickyTitle(s);
    if (!t) F('B12.1', `sticky at ${s.position} has no "## TITLE" line`);
    else if (titles.has(t)) F('B12.1', `two stickies share the title "${t}"`);
    else titles.set(t, s);
    if (!noteOnly(t)) {
      if (!/\*\*(What|What happens):\*\*/.test(c)) F('B12.1', `box "${t}" has no **What:** line`);
      if (!/\*\*(Needs|For the builder):\*\*/.test(c)) F('B12.1', `box "${t}" has no **Needs:** line`);
    }
  }

  // B12.3 box vs box
  for (let i = 0; i < stickies.length; i++) for (let j = i + 1; j < stickies.length; j++) {
    const a = stickies[i], b = stickies[j];
    const ra = stickyRect(a), rb = stickyRect(b);
    const ta = stickyTitle(a) || '?', tb = stickyTitle(b) || '?';
    if (overlaps(ra, rb)) { F('B12.3', `boxes "${ta}" and "${tb}" overlap`); continue; }
    const g = gapBetween(ra, rb);
    if (g < C.MIN_GAP) F('B12.3', `gap between "${ta}" and "${tb}" is ${Math.round(g)} px, need >= ${C.MIN_GAP}`);
  }

  // Text band + scale per box
  const boxOf = new Map(); // real node -> sticky
  for (const s of stickies) {
    const r = stickyRect(s), t = stickyTitle(s) || '?';
    const band = stickyTextHeight(s);
    const boxH = r.y2 - r.y1;
    if (band > boxH) F('B12.3', `box "${t}": note text needs ~${Math.round(band)} px but box is ${boxH} px tall (text will spill or hide)`);
    const inside = real.filter(n => contains(r, nodeBody(n)));
    for (const n of inside) {
      if (boxOf.has(n)) F('B12.1', `node "${n.name}" sits inside two boxes ("${stickyTitle(boxOf.get(n))}" and "${t}")`);
      boxOf.set(n, s);
      const hit = nodeHit(n);
      if (!contains(r, hit, C.NODE_EDGE_PAD)) F('B12.3', `node "${n.name}" (with its label) touches the edge of box "${t}" (need ${C.NODE_EDGE_PAD} px clear)`);
      if (hit.y1 < r.y1 + band) F('B12.3', `node "${n.name}" starts at y=${hit.y1} but the text band of "${t}" ends at ~y=${Math.round(r.y1 + band)}: text sits on the icon`);
    }
    if ((r.x2 - r.x1) < C.SCALE_MIN_W || boxH < C.SCALE_MIN_H) F('SCALE', `box "${t}" is ${r.x2 - r.x1}x${boxH}, smaller than ${C.SCALE_MIN_W}x${C.SCALE_MIN_H}`);
    if (inside.length && !noteOnly(t)) {
      const used = inside.reduce((a, n) => a + C.NODE_W * (C.NODE_H + C.LABEL_H), 0) + band * (r.x2 - r.x1);
      const area = (r.x2 - r.x1) * boxH;
      if (1 - used / area > C.SCALE_MAX_EMPTY) W('SCALE', `box "${t}" is ${Math.round((1 - used / area) * 100)}% empty: shrink it or merge the step`);
    }
    if (!inside.length && !noteOnly(t)) W('B12.1', `box "${t}" holds no nodes`);
    // Reader format: "YOU ARE HERE" and a data card hold words only, and a data card sits under its step box.
    if (inside.length && (t === 'YOU ARE HERE' || isDataCard(t))) F('B12.1', `note "${t}" holds words only, but node "${inside[0].name}" sits inside it`);
    if (isDataCard(t)) {
      const no = Number(/(\d+)$/.exec(t)[1]);
      const box = stickies.find(o => new RegExp('^STEP ' + no + ' OF \\d+ ').test(stickyTitle(o) || ''));
      if (!box) F('B12.1', `data card "${t}" has no step box "STEP ${no} OF ..."`);
      else { const b = stickyRect(box);
        if (b.x1 !== r.x1 || b.x2 !== r.x2) F('B12.3', `data card "${t}" is not under its step box (same left edge and width)`);
        if (r.y1 < b.y2) F('B12.3', `data card "${t}" does not sit below its step box`); }
    }
  }
  for (const n of real) if (!boxOf.has(n)) F('B12.1', `node "${n.name}" is not inside any box`);

  // TEXT: node vs node (body+label hit boxes must keep clear space)
  for (let i = 0; i < real.length; i++) for (let j = i + 1; j < real.length; j++) {
    const a = real[i], b = real[j];
    const ha = nodeHit(a), hb = nodeHit(b);
    const sameRow = Math.abs(a.position[1] - b.position[1]) < C.NODE_H;
    const pad = sameRow ? 0 : 0;
    if (overlaps(ha, hb, pad)) {
      F('TEXT', `label/icon of "${a.name}" overlaps "${b.name}" (move apart: need ${C.NODE_MIN_GAP_X} px across or ${C.NODE_MIN_GAP_Y} px down)`);
      continue;
    }
    const dx = Math.max(ha.x1 - hb.x2, hb.x1 - ha.x2);
    const dy = Math.max(ha.y1 - hb.y2, hb.y1 - ha.y2);
    if (dx < C.NODE_MIN_GAP_X && dy < C.NODE_MIN_GAP_Y) F('TEXT', `"${a.name}" and "${b.name}" are too close (${Math.round(Math.max(dx, dy))} px); labels will collide at zoom-out`);
  }

  // B12.4 links
  const declaredLoops = new Set((opts.loops || []).map(s => s.trim()));
  const declaredSkips = new Set((opts.skips || []).map(s => s.trim()));
  const conns = wf.connections || {};
  for (const [src, outs] of Object.entries(conns)) {
    const sNode = byName[src]; if (!sNode) continue;
    for (const outputs of Object.values(outs)) for (const list of outputs) for (const c of list || []) {
      const tNode = byName[c.node]; if (!tNode) continue;
      const sBox = boxOf.get(sNode), tBox = boxOf.get(tNode);
      const p = anchorOut(sNode), q = anchorIn(tNode);
      // direction. The target's input must sit to the RIGHT of the source's output, always.
      // (A node "below" its feeder is placed one column to the right too — see layout_place.)
      const sameBox = sBox && sBox === tBox;
      if (q.x < p.x) {
        const key = `${sBox ? stickyTitle(sBox) : '?'}>${tBox ? stickyTitle(tBox) : '?'}`;
        if (!declaredLoops.has(key)) F('B12.4', `link "${src}" -> "${c.node}" points LEFT${sameBox ? ' inside box ' + stickyTitle(sBox) : ' (' + key + ')'} and is not a declared loop`);
      }
      // box order
      if (sBox && tBox && sBox !== tBox && stickyRect(tBox).x1 < stickyRect(sBox).x1) {
        const key = `${stickyTitle(sBox)}>${stickyTitle(tBox)}`;
        if (!declaredLoops.has(key)) F('B12.4', `box "${stickyTitle(tBox)}" sits left of box "${stickyTitle(sBox)}" that feeds it`);
      }
      // crossing a foreign box
      const skip = declaredSkips.has(`${sBox ? stickyTitle(sBox) : '?'}>${tBox ? stickyTitle(tBox) : '?'}`);
      for (const s of stickies) {
        if (s === sBox || s === tBox) continue;
        const r = stickyRect(s);
        if (!segmentHitsRect(p, q, r)) continue;
        if (!skip || noteOnly(stickyTitle(s))) F('B12.4', `link "${src}" -> "${c.node}" crosses box "${stickyTitle(s)}"`);
        else if (segmentHitsRect(p, q, rect(r.x1, r.y1, r.x2 - r.x1, stickyTextHeight(s)))) F('B12.4', `skip link "${src}" -> "${c.node}" runs over the note text of box "${stickyTitle(s)}"`);
      }
      // through a node
      for (const n of real) {
        if (n === sNode || n === tNode) continue;
        if (segmentHitsRect(p, q, nodeHit(n))) F('B12.4', `link "${src}" -> "${c.node}" runs through node "${n.name}"`);
      }
      // over the text band of the source/target box (line over a title)
      for (const s of new Set([sBox, tBox])) {
        if (!s) continue;
        const r = stickyRect(s);
        const bandRect = rect(r.x1, r.y1, r.x2 - r.x1, stickyTextHeight(s));
        if (segmentHitsRect(p, q, bandRect)) F('B12.4', `link "${src}" -> "${c.node}" runs over the title text of box "${stickyTitle(s)}"`);
      }
    }
  }

  // B12.4 row alignment: boxes whose vertical ranges overlap should share a top
  const rows = [];
  for (const s of stickies.slice().sort((a, b) => a.position[1] - b.position[1])) {
    const r = stickyRect(s);
    const row = rows.find(rw => r.y1 < rw.y2 && r.y2 > rw.y1);
    if (row) { row.items.push(s); row.y1 = Math.min(row.y1, r.y1); row.y2 = Math.max(row.y2, r.y2); }
    else rows.push({ y1: r.y1, y2: r.y2, items: [s] });
  }
  for (const rw of rows) {
    const tops = new Set(rw.items.map(s => s.position[1]));
    if (tops.size > 1) F('B12.4', `boxes in one row have different tops: ${rw.items.map(s => `"${stickyTitle(s)}"@${s.position[1]}`).join(', ')}`);
  }

  // START HERE (MAIN only)
  if (opts.main) {
    const start = titles.get('START HERE');
    if (!start) F('START', 'MAIN workflow has no "## START HERE" box');
    else {
      const minX = Math.min(...stickies.filter(s => stickyTitle(s) !== 'BEFORE YOU START').map(s => s.position[0])); // only the table of tools may sit left of it
      if (start.position[0] !== minX) F('START', '"START HERE" box is not the leftmost box');
      const c = start.parameters.content;
      for (const need of ['**Does:**', '**Target:**', '**Test:**', '**Stop:**', '**Config:**']) {
        if (!c.includes(need)) F('START', `"START HERE" box is missing the ${need} line`);
      }
    }
  }

  return { pass: fails.length === 0 && !(opts.strict && warns.length), fails, warns,
           stats: { boxes: stickies.length, nodes: real.length } };
}

// ---------- CLI ----------
if (require.main === module) {
  const args = process.argv.slice(2);
  const file = args.find(a => !a.startsWith('--'));
  if (!file) { console.error('usage: node layout_check.js <workflow.json> [--main] [--json] [--strict] [--plan=plan.json] [--loops=A>B,C>D] [--skips=A>D]'); process.exit(2); }
  let wf;
  try { wf = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { console.error('cannot read ' + file + ': ' + e.message); process.exit(2); }
  const listArg = (name) => { const a = args.find(x => x.startsWith(name + '=')); return a ? a.slice(name.length + 1).split(',') : []; };
  const planFile = (listArg('--plan')[0] || '');
  const declared = planFile ? require('./layout_place').links(JSON.parse(fs.readFileSync(planFile, 'utf8'))) : { loops: [], skips: [] };
  const opts = {
    main: args.includes('--main') || /MAIN/i.test(wf.name || '') || /MAIN/i.test(path.basename(file)),
    strict: args.includes('--strict'),
    loops: listArg('--loops').concat(declared.loops),
    skips: listArg('--skips').concat(declared.skips),
  };
  const res = check(wf, opts);
  if (args.includes('--json')) { console.log(JSON.stringify(res, null, 2)); }
  else {
    console.log(`${res.pass ? 'PASS' : 'FAIL'}  ${path.basename(file)}  boxes=${res.stats.boxes} nodes=${res.stats.nodes}  fails=${res.fails.length} warns=${res.warns.length}`);
    for (const f of res.fails) console.log(`  FAIL [${f.rule}] ${f.msg}`);
    for (const w of res.warns) console.log(`  warn [${w.rule}] ${w.msg}`);
  }
  process.exit(res.pass ? 0 : 1);
}

module.exports = { check, C, stickyTextHeight, labelRect, nodeHit, noteOnly, isDataCard, AUTO_LINK };
