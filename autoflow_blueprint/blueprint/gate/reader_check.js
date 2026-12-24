#!/usr/bin/env node
/**
 * reader_check.js - the reader gate for an n8n workflow JSON.
 *
 * The layout check asks: is the canvas tidy? This check asks: can a person who has never seen
 * the workflow read it, and is each box one step that a person would take? It fails the build when a note breaks a rule.
 *
 * It checks words, not truth. A false note can pass. After PASS, read every line against the steps in its box
 * (canvas_gate.js --claims prints them side by side).
 *
 * Usage:
 *   node reader_check.js <workflow.json> [--main|--sub] [--draft] [--words=extra_words.json] [--json]
 *
 *   --draft   before the first test run: a data card may say "Not run yet." (a warning). Without it that is a fail
 *
 * Exit code 0 = pass, 1 = fail, 2 = could not read the file. No dependencies. Node 18+.
 *
 * What a canvas must carry (rule B12.1, 24 Dec 2026):
 *   one overview box   "## START HERE" on a MAIN, "## YOU ARE HERE" on a SUB
 *   step boxes         "## STEP 2 OF 5 · NAME", with "**Like a person:**", "**What happens:**" and bullets,
 *                      and one last line "**For the builder:**"
 *   data cards         "## DATA AFTER STEP 2" under each step box: the same example after that step
 *
 * The rules (each fail names its rule):
 *   HUMAN    one box = one step a person would take: 7 boxes or fewer, no more boxes than lines in "If a person did this job",
 *            a box is named with a verb, "Like a person" starts with "You", and no box holds only machine steps
 *            (settings, stop switch, merge, loop). Warns when one box hides more than 12 steps
 *   PARTS    the overview box, every step box and every data card has all its parts, steps are numbered in order
 *   GRADE    the overview box and every step box read at Flesch-Kincaid grade 5 or below (reader's part only). The aim is
 *            3 to 5. Text below 3 is fine when nothing is missing; do not pad it with longer words
 *   SENT     every sentence in a reader's part has 5 to 16 words
 *   WORDS    no builder's word in a reader's part (the list is plain_words.json)
 *   EXAMPLE  every data card shows at least one fact from the run (in bold), or says the box did not run
 *   NAMES    a step name is a verb and a thing in 4 words or fewer; a question ends in "?"; a branch label is a phrase
 *   BUILDER  the builder's facts sit in one line, last in the box, marked "For the builder"
 *   NEED     the table "## BEFORE YOU START" (a MAIN only): one table, no empty cell, https links, a page of docs.n8n.io for each
 *            tool, and a sentence on what the tool does. Whether the rows are TRUE is checked by tools_table.js (the gate runs it)
 *   LOGO     a picture in a note has a name and an https address. n8n shows no other picture
 *   LIST     an empty line follows every list. Without it n8n pulls the next line into the last bullet
 *   LINK     no file or settings name that n8n turns into a link to a strange site (install.py, settings.ai): put it in `code marks`
 */
'use strict';
const fs = require('fs');
const path = require('path');

const STICKY = 'n8n-nodes-base.stickyNote';
const R = { GRADE_MAX: 5, WORDS_MIN: 5, WORDS_MAX: 16, NAME_MAX_WORDS: 4, MAX_BOXES: 7, BOX_BUSY: 12 };
const PLAIN = JSON.parse(fs.readFileSync(path.join(__dirname, 'plain_words.json'), 'utf8'));
const BUILDER_WORDS = []; const VERBS = new Set(); const NAME_OK = new Set(); const ALLOWED = [];
function addWords(d) { // a project may add its own words, verbs and allowed names
  for (const w of d.words || []) BUILDER_WORDS.push({ rx: new RegExp(w.pattern, w.flags === undefined ? 'i' : w.flags), say: w.say, name: w.builder });
  for (const v of d.verbs || []) VERBS.add(v);
  for (const n of d.names_allowed || []) NAME_OK.add(n);
  for (const a of d.allowed || []) ALLOWED.push(new RegExp('\\b' + a.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\b', 'g'));
}
addWords(PLAIN);
// The first builder's word in a text, or null.
function builderWord(text) {
  let t = String(text || ''); for (const a of ALLOWED) t = t.replace(a, ' ');
  for (const w of BUILDER_WORDS) { const m = w.rx.exec(t); if (m) return { hit: m[0], say: w.say }; }
  return null;
}
// Steps that only the machine needs. A box that holds nothing else is not a step that a person would take.
function housekeeping(n) {
  const t = String(n.type).split('.').pop(); const name = n.name || '';
  if (['noOp', 'merge', 'splitInBatches', 'limit', 'stopAndError'].includes(t)) return true;
  if (t === 'set') return /config|setting/i.test(name);
  if (t === 'if') return /switch|enabled|stop|guard|laptop only|dry.?run|test run/i.test(name);
  return false;
}

// ---------- text helpers ----------
const TOOL_NAMES = new Set(Object.keys(JSON.parse(fs.readFileSync(path.join(__dirname, 'tools.json'), 'utf8')).tools).map((t) => t.toLowerCase()));
// n8n makes a link of every word that ends like a web address, and many file and settings names do. These are the endings it knows.
const ENDINGS = 'a[cdefgilmnoqrstuwxz]|b[abdefghijmnorstvwyz]|c[acdfghiklmnoruvwxyz]|d[ejkmoz]|e[cegrstu]|f[ijkmor]|g[abdefghilmnpqrstuwy]|h[kmnrtu]|i[delmnoqrst]|j[emop]|k[eghimnprwyz]|l[abcikrstuvy]|m[acdeghklmnopqrstuvwxyz]|n[acefgilopruz]|om|p[aefghklmnrstwy]|qa|r[eosuw]|s[abcdeghijklmnortuvxyz]|t[cdfghjklmnortvwz]|u[agksyz]|v[aceginu]|w[fs]|y[et]|z[amw]|biz|com|edu|gov|net|org|pro|web|xxx|aero|asia|coop|info|museum|name|shop';
const SKIP_LINKS = /`[^`]*`|!?\[[^\]]*\]\([^)]*\)|https?:\/\/\S+|[\w.+-]+@[\w.-]+/g; // code, links, addresses and mail that were written on purpose
const LINKY = new RegExp('(?<![\\w@./-])((?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\\.)+(?:' + ENDINGS + '))(?![\\w-]|\\.\\w)', 'gi');
function outsideLinks(text) { return [...String(text || '').replace(SKIP_LINKS, (m) => ' '.repeat(m.length)).matchAll(LINKY)].map((m) => m[1]).filter((w) => !TOOL_NAMES.has(w.toLowerCase())); }
const PICTURES = /^(!\[[^\]]*\]\([^)]*\)\s*)+$/;
const cellText = (s) => plain(String(s || '').replace(/!\[[^\]]*\]\([^)]*\)/g, '').replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/&emsp;|&nbsp;/g, ' ')).replace(/\s+/g, ' ').trim();
const plain = (s) => String(s || '').replace(/\*\*/g, '').replace(/`/g, '').trim();
const wordsOf = (s) => plain(s).match(/[A-Za-z0-9][A-Za-z0-9'’-]*/g) || [];
// Same syllable counter as the plan's grade script, so the numbers match.
function syllables(word) {
  let w = String(word).toLowerCase().replace(/[^a-z]/g, '');
  if (!w) return 0;
  if (w.length <= 3) return 1;
  w = w.replace(/(?:[^laeiouy]es|ed|[^laeiouy]e)$/, '').replace(/^y/, '');
  return Math.max(1, (w.match(/[aeiouy]{1,2}/g) || []).length);
}
function sentencesOf(text) {
  return plain(text).replace(/·/g, ',').split(/(?<=[.!?])["'”’]?\s+/).map((s) => s.trim()).filter((s) => /[A-Za-z]/.test(s));
}
function grade(sentences) {
  const words = sentences.join(' ').match(/[A-Za-z][A-Za-z']*/g) || [];
  if (!words.length || !sentences.length) return null;
  const syl = words.reduce((a, w) => a + syllables(w), 0);
  return 0.39 * words.length / sentences.length + 11.8 * syl / words.length - 15.59;
}

// ---------- note model ----------
// A note is a title line and then lines. A line is a label ("**Like a person:** text"), a bullet, a numbered line or text.
function parseNote(content) {
  const out = { title: '', lines: [] };
  for (const raw of String(content || '').split('\n')) {
    const line = raw.trim();
    if (!line) continue;
    let m;
    if (PICTURES.test(line)) { out.lines.push({ kind: 'pictures', raw: line }); continue; }
    if (line.startsWith('|')) { // a table row. Columns with nothing in the head row are only there for space
      if (/^\|[\s:|-]+\|$/.test(line)) continue;
      const all = line.slice(1, -1).split('|').map((c) => c.trim()); if (!out.head) out.head = all;
      const cells = all.filter((_, i) => cellText(out.head[i])); if (!all.some((c) => cellText(c) || /!\[/.test(c))) continue;
      out.lines.push({ kind: 'row', raw: line, cells, tool: cellText(cells[0]) }); continue;
    }
    if ((m = /^##\s+(.+)$/.exec(line))) { if (!out.title) out.title = m[1].trim(); else out.lines.push({ kind: 'text', text: line }); continue; }
    if ((m = /^\*\*([^*]+?):\*\*\s*(.*)$/.exec(line))) { out.lines.push({ kind: 'label', label: m[1].trim(), text: m[2].trim() }); continue; }
    if ((m = /^-\s+(.*)$/.exec(line))) { out.lines.push({ kind: 'bullet', text: m[1].trim() }); continue; }
    if ((m = /^(\d+)\.\s+(.*)$/.exec(line))) { out.lines.push({ kind: 'num', n: Number(m[1]), text: m[2].trim() }); continue; }
    out.lines.push({ kind: 'text', text: line });
  }
  return out;
}
function kindOf(title) {
  if (title === 'BEFORE YOU START') return 'need';
  if (title === 'START HERE') return 'start';
  if (title === 'YOU ARE HERE') return 'here';
  if (/^DATA AFTER STEP \d+$/.test(title)) return 'card';
  return 'step';
}
// The reader's part of a note: every line before the builder's line. Returns the sentences and the labels.
function readerPart(note) {
  const sentences = []; const labels = []; let builderAt = -1;
  note.lines.forEach((l, i) => { if (builderAt < 0 && l.kind === 'label' && l.label === 'For the builder') builderAt = i; });
  const upto = builderAt < 0 ? note.lines.length : builderAt;
  for (const l of note.lines.slice(0, upto)) {
    if (l.kind === 'label') labels.push(l.label);
    if (l.text) sentences.push(...sentencesOf(l.text));
  }
  return { sentences, labels, builderAt };
}
const hasLabel = (note, label) => note.lines.some((l) => l.kind === 'label' && l.label === label);
const sectionBullets = (note, label) => {
  const i = note.lines.findIndex((l) => l.kind === 'label' && l.label === label); if (i < 0) return [];
  const out = []; for (const l of note.lines.slice(i + 1)) { if (l.kind === 'label') break; if (l.kind === 'bullet' || l.kind === 'num') out.push(l); } return out;
};

// ---------- the check ----------
function check(wf, opts = {}) {
  const fails = []; const warns = [];
  const F = (rule, where, msg) => fails.push({ rule, where, msg });
  const nodes = wf.nodes || [];
  const notes = nodes.filter((n) => n.type === STICKY).map((n) => parseNote((n.parameters || {}).content));
  const real = nodes.filter((n) => n.type !== STICKY);
  const W = (rule, where, msg) => warns.push({ rule, where, msg });
  // MAIN or SUB: from the option, then the name, then from what starts it.
  const kind = opts.kind || (/\bMAIN\b/.test(wf.name || '') ? 'MAIN' : /\bSUB\b/.test(wf.name || '') ? 'SUB'
    : real.some((n) => /executeWorkflowTrigger$/i.test(n.type)) ? 'SUB' : 'MAIN');

  const overview = notes.filter((n) => ['start', 'here'].includes(kindOf(n.title)));
  const steps = notes.filter((n) => kindOf(n.title) === 'step');
  const cards = notes.filter((n) => kindOf(n.title) === 'card');

  // words, sentences and grade of one reader's part
  const readText = (where, note) => {
    const part = readerPart(note);
    for (const s of part.sentences) {
      const n = wordsOf(s).length;
      if (n < R.WORDS_MIN || n > R.WORDS_MAX) F('SENT', where, `a sentence has ${n} words, need ${R.WORDS_MIN} to ${R.WORDS_MAX}: "${s}"`);
    }
    for (const t of part.sentences.concat(part.labels)) {
      const w = builderWord(t); if (w) F('WORDS', where, `builder's word "${w.hit}" in the reader's part (say "${w.say}"): "${t}"`);
    }
    const g = grade(part.sentences);
    if (g === null) F('GRADE', where, 'no sentence to read');
    else if (g > R.GRADE_MAX) F('GRADE', where, `reads at grade ${g.toFixed(1)}, need ${R.GRADE_MAX} or below (aim for 3 to 5)`);
    return { part, grade: g };
  };

  // PARTS: the overview box
  const grades = [];
  if (overview.length !== 1) F('PARTS', 'canvas', `need one overview box (${kind === 'MAIN' ? '"## START HERE"' : '"## YOU ARE HERE"'}), found ${overview.length}`);
  for (const o of overview) {
    const k = kindOf(o.title); const where = o.title;
    if (kind === 'MAIN' && k !== 'start') F('PARTS', where, 'a MAIN opens with "## START HERE"');
    if (kind !== 'MAIN' && k !== 'here') F('PARTS', where, 'a SUB opens with "## YOU ARE HERE"');
    const need = k === 'start' ? ['The job', 'If a person did this job, they would', 'Our example', 'People stay in charge', 'For the builder']
      : ['Who hands over the work', 'The job here', 'What goes back', 'Our example'];
    for (const lab of need) if (!hasLabel(o, lab)) F('PARTS', where, `no "**${lab}:**" line`);
    if (k === 'start' && hasLabel(o, 'If a person did this job, they would') && sectionBullets(o, 'If a person did this job, they would').length < 2) F('PARTS', where, 'the person\'s steps need at least 2 numbered lines');
    grades.push({ where, grade: readText(where, o).grade });
  }

  // NEED: the table of tools
  const needs = notes.filter((n) => kindOf(n.title) === 'need');
  if (needs.length > 1) F('NEED', 'canvas', `${needs.length} tables of tools, need one`);
  if (needs.length && kind !== 'MAIN') F('NEED', 'canvas', 'a SUB has no table of tools: it stands on the MAIN that a person sets up');
  for (const n of needs) {
    const [head, ...rows] = n.lines.filter((l) => l.kind === 'row'); if (!head || !rows.length) { F('NEED', n.title, 'holds no table of tools'); continue; }
    const col = (l, word) => l.cells[head.cells.findIndex((c) => new RegExp(word, 'i').test(cellText(c)))];
    for (const r of rows) {
      r.cells.forEach((c, i) => { if (!cellText(c)) F('NEED', n.title, `the row of ${r.tool || '?'} has nothing under "${cellText(head.cells[i])}"`); });
      for (const m of r.raw.matchAll(/(?<!!)\[([^\]]*)\]\(([^)]*)\)/g)) if (!m[1].trim() || !/^https:\/\/[a-z0-9.-]+\/\S*$/.test(m[2])) F('NEED', n.title, `the link "${m[1]}" in the row of ${r.tool} has no https address`);
      if (!/\]\(https:\/\/docs\.n8n\.io\//.test(col(r, 'n8n guide') || '')) F('NEED', n.title, `${r.tool} has no page of docs.n8n.io`);
    }
    if (!hasLabel(n, 'For the builder')) F('NEED', n.title, 'no "**For the builder:**" line');
    const words = { lines: rows.map((r) => ({ kind: 'text', text: cellText(col(r, 'does')) })).concat(n.lines.filter((l) => !['row', 'pictures'].includes(l.kind))) };
    grades.push({ where: n.title, grade: readText(n.title, words).grade });
  }

  // LOGO, LIST, LINK: what n8n does to the text of any note
  for (const s of nodes.filter((n) => n.type === STICKY)) {
    const text = String((s.parameters || {}).content || ''); const where = parseNote(text).title || 'a note';
    for (const m of text.matchAll(/!\[([^\]]*)\]\(([^)]*)\)/g)) { if (!m[1].trim()) F('LOGO', where, 'a picture has no name, so nothing shows when it cannot load'); if (!/^https:\/\//.test(m[2])) F('LOGO', where, `the picture "${m[1]}" has no https address: n8n does not show it`); }
    const slides = /^(?:- |\d+\. ).*\n(?!- |\d+\. |\s*\n|#|\|)(.+)/m.exec(text); if (slides) F('LIST', where, `no empty line after a list, so n8n pulls "${slides[1].slice(0, 40)}" into the last bullet`);
    const odd = [...new Set(outsideLinks(text))]; if (odd.length) F('LINK', where, `n8n turns ${odd.map((w) => `"${w}"`).join(', ')} into a link to a strange site: write it in \`code marks\``);
  }

  // PARTS: step boxes
  if (!steps.length) F('PARTS', 'canvas', 'no step box');
  const stepNo = new Map();
  steps.forEach((s, i) => {
    const where = s.title || `box ${i + 1}`;
    const m = /^STEP (\d+) OF (\d+) · (.+)$/.exec(s.title);
    if (!m) F('PARTS', where, 'the title must read "STEP n OF m · NAME"');
    else {
      if (Number(m[2]) !== steps.length) F('PARTS', where, `says OF ${m[2]} but the canvas has ${steps.length} step boxes`);
      if (stepNo.has(Number(m[1]))) F('PARTS', where, `two boxes are step ${m[1]}`); else stepNo.set(Number(m[1]), s);
      if (wordsOf(m[3]).length > 6) F('NAMES', where, 'the box name is longer than 6 words');
      const w = builderWord(m[3].toLowerCase()); if (w) F('WORDS', where, `builder's word "${w.hit}" in the box name (say "${w.say}")`);
      const first = (wordsOf(m[3])[0] || '').toLowerCase();
      if (!VERBS.has(first)) F('HUMAN', where, `the box name starts with "${first}", need what the person does (a verb and a thing, for example "FIND WHAT IS LATE")`);
    }
    const like = s.lines.find((l) => l.kind === 'label' && l.label === 'Like a person');
    if (!like || !like.text) F('PARTS', where, 'no "**Like a person:**" line');
    else {
      if (sentencesOf(like.text).length !== 1) F('PARTS', where, '"Like a person" is one sentence');
      if (!/^You\b/.test(plain(like.text))) F('HUMAN', where, '"Like a person" starts with "You" and says what a person would do here');
    }
    if (!hasLabel(s, 'What happens')) F('PARTS', where, 'no "**What happens:**" line');
    else if (!sectionBullets(s, 'What happens').length) F('PARTS', where, '"What happens" needs at least one bullet');
    const b = s.lines.map((l, j) => (l.kind === 'label' && l.label === 'For the builder' ? j : -1)).filter((j) => j >= 0);
    if (b.length !== 1) F('BUILDER', where, `need one "**For the builder:**" line, found ${b.length}`);
    else if (b[0] !== s.lines.length - 1) F('BUILDER', where, '"For the builder" must be the last line of the box');
    else if (!s.lines[b[0]].text) F('BUILDER', where, '"For the builder" is empty (write "Nothing to set." when there is nothing)');
    grades.push({ where, grade: readText(where, s).grade });
  });
  for (let n = 1; n <= steps.length; n++) if (steps.length && stepNo.size === steps.length && !stepNo.has(n)) F('PARTS', 'canvas', `no box is step ${n}`);

  // HUMAN: one box = one step a person would take
  if (steps.length > R.MAX_BOXES) F('HUMAN', 'canvas', `${steps.length} step boxes, need ${R.MAX_BOXES} or fewer: join boxes until each one is a step a person would name, or move a part into a helper workflow`);
  for (const o of overview) {
    const n = sectionBullets(o, 'If a person did this job, they would').length;
    if (n && n < steps.length) F('HUMAN', o.title, `the person takes ${n} steps but the canvas has ${steps.length} step boxes: a box that is no line of the list is not a human step`);
    if (n > steps.length && steps.length) W('HUMAN', o.title, `the person takes ${n} steps and the canvas has ${steps.length} step boxes: fine if one box really holds two of them, else one box per line`);
  }
  for (const s of nodes.filter((n) => n.type === STICKY && Array.isArray(n.position))) {
    const title = parseNote((s.parameters || {}).content).title;
    if (kindOf(title) !== 'step') continue;
    const x = s.position[0]; const y = s.position[1]; const wide = (s.parameters || {}).width || 240; const high = (s.parameters || {}).height || 160;
    const inside = real.filter((n) => Array.isArray(n.position) && n.position[0] >= x && n.position[0] <= x + wide && n.position[1] >= y && n.position[1] <= y + high);
    if (inside.length && inside.every(housekeeping)) F('HUMAN', title, `holds only machine steps (${inside.map((n) => n.name).join(', ')}): no person would call this a step, so put them in the box before or after`);
    if (inside.length > R.BOX_BUSY) W('HUMAN', title, `hides ${inside.length} steps in one box: say in the bullets what each row does, or move a part into a helper workflow`);
  }

  // PARTS and EXAMPLE: data cards
  const cardNo = new Map();
  for (const c of cards) { const n = Number(/(\d+)$/.exec(c.title)[1]); if (cardNo.has(n)) F('PARTS', c.title, 'two data cards for one step'); cardNo.set(n, c); }
  for (const [n, s] of stepNo) if (!cardNo.has(n)) F('PARTS', s.title, `no data card "## DATA AFTER STEP ${n}"`);
  for (const [n, c] of cardNo) {
    const where = c.title;
    if (!stepNo.has(n)) F('PARTS', where, 'no step box has this number');
    if (!hasLabel(c, 'After this step')) F('PARTS', where, 'no "**After this step:**" line');
    const after = sectionBullets(c, 'After this step');
    if (hasLabel(c, 'After this step') && !after.length) F('PARTS', where, '"After this step" needs at least one bullet');
    if (n === 1 && !sectionBullets(c, 'What comes in').length) F('PARTS', where, 'the first card also shows "**What comes in:**" with at least one bullet');
    const didNotRun = after.length && /^This box did not run\b/.test(plain(after[0].text));
    const notYet = after.length && /^Not run yet\b/.test(plain(after[0].text));
    if (notYet) { (opts.draft ? W : F)('EXAMPLE', where, 'has no run behind it yet: run the workflow on example data, then fill the cards (fill_cards.js)'); continue; }
    const facts = c.lines.filter((l) => /\*\*[^*]+\*\*/.test(l.text || '')).length;
    if (!didNotRun && !facts) F('EXAMPLE', where, 'no fact from the run (facts are in bold), and the card does not say the box did not run');
    // Facts (bold) and quoted words are data from the run, so only the words around them are checked.
    for (const l of c.lines) { const around = String(l.text || '').replace(/\*\*[^*]+\*\*/g, ' ').replace(/"[^"]*"/g, ' ');
      const w = builderWord(around); if (w) F('WORDS', where, `builder's word "${w.hit}" on a data card (say "${w.say}")`);
      if (/\d/.test(ALLOWED.reduce((t, a) => t.replace(a, ' '), around))) W('EXAMPLE', where, `a number that did not come from the run: "${plain(l.text)}" (numbers on a card are facts, in bold)`); }
  }

  // NAMES: step names and branch labels
  // A sub-node (the AI model, a memory, a tool) hangs under the step it serves. It is a thing, so it needs no verb.
  const isHelper = (n) => { const o = Object.keys((wf.connections || {})[n.name] || {}); return o.length > 0 && o.every((k) => k.startsWith('ai_')); };
  for (const n of real) {
    const type = String(n.type).split('.').pop(); const name = n.name || '';
    if (NAME_OK.has(name)) continue;
    const bare = name.replace(/^(MAIN|ALT|LIVE): /, '');
    const where = `step "${name}"`;
    const ws = wordsOf(bare.replace(/\(.*?\)/g, ''));
    const w = builderWord(bare); if (w) F('NAMES', where, `builder's word "${w.hit}" in the name (say "${w.say}")`);
    if (isHelper(n)) { if (ws.length > R.NAME_MAX_WORDS + 1) F('NAMES', where, `the name has ${ws.length} words, need ${R.NAME_MAX_WORDS + 1} or fewer`); continue; }
    const isQuestion = type === 'if' || type === 'switch';
    const isTrigger = /Trigger$/i.test(type) || ['webhook', 'emailReadImap'].includes(type);
    if (isQuestion) { if (!/\?$/.test(bare)) F('NAMES', where, 'a step that decides is named as a question and ends in "?"'); if (ws.length > R.NAME_MAX_WORDS + 1) F('NAMES', where, `the question has ${ws.length} words, need ${R.NAME_MAX_WORDS + 1} or fewer`); }
    else if (!isTrigger) {
      if (ws.length > R.NAME_MAX_WORDS) F('NAMES', where, `the name has ${ws.length} words, need ${R.NAME_MAX_WORDS} or fewer`);
      if (ws.length && !VERBS.has(ws[0].toLowerCase())) F('NAMES', where, `the name starts with "${ws[0]}", need a verb and a thing (for example "Tidy the message")`);
    }
    if (type === 'switch') {
      for (const v of (((n.parameters || {}).rules || {}).values || [])) {
        const key = String(v.outputKey || '');
        if (!key) { F('NAMES', where, 'a branch has no label, so the line on the canvas says only a number: name it (rename_steps.js, "Step::#0": "A new order")'); continue; }
        if (/_/.test(key) || wordsOf(key).length < 2 || !/^[A-Z0-9]/.test(key)) F('NAMES', where, `branch label "${key}" is a key, need a phrase (for example "A new order")`);
      }
    }
  }

  const ok = grades.filter((g) => g.grade !== null).map((g) => g.grade);
  return { pass: fails.length === 0, fails, warns,
    stats: { kind, overview: overview.length, steps: steps.length, cards: cards.length, real: real.length,
      grade_min: ok.length ? Math.min(...ok) : null, grade_max: ok.length ? Math.max(...ok) : null, grades } };
}

// ---------- CLI ----------
if (require.main === module) {
  const args = process.argv.slice(2);
  const file = args.find((a) => !a.startsWith('--'));
  if (!file) { console.error('usage: node reader_check.js <workflow.json> [--main|--sub] [--draft] [--words=extra_words.json] [--json]'); process.exit(2); }
  let wf;
  try { wf = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { console.error('cannot read ' + file + ': ' + e.message); process.exit(2); }
  const extra = args.find((a) => a.startsWith('--words=')); if (extra) addWords(JSON.parse(fs.readFileSync(extra.slice(8), 'utf8')));
  const res = check(wf, { draft: args.includes('--draft'), kind: args.includes('--main') ? 'MAIN' : args.includes('--sub') ? 'SUB' : '' });
  if (args.includes('--json')) console.log(JSON.stringify(res, null, 2));
  else {
    const s = res.stats;
    console.log(`${res.pass ? 'PASS' : 'FAIL'}  ${path.basename(file)}  step boxes=${s.steps} data cards=${s.cards}  fails=${res.fails.length}` +
      (s.grade_min !== null ? `  grade ${s.grade_min.toFixed(1)} to ${s.grade_max.toFixed(1)}` : ''));
    for (const f of res.fails) console.log(`  FAIL [${f.rule}] ${f.where}: ${f.msg}`);
    for (const w of res.warns) console.log(`  warn [${w.rule}] ${w.where}: ${w.msg}`);
  }
  process.exit(res.pass ? 0 : 1);
}

module.exports = { outsideLinks, PICTURES, cellText, check, addWords, housekeeping, kindOf, parseNote, readerPart, grade, sentencesOf, wordsOf, syllables, R };
