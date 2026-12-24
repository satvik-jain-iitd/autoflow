/*
 * test_reader.js - proves that the reader check catches each mistake it exists for, and passes a good note.
 *   node blueprint/reader/test_reader.js
 * It takes one built workflow (CORE SUB 52), breaks one thing at a time and expects one named fail.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { check } = require('./reader_check.js');
const ROOT = path.join(__dirname, '..', '..');
const good = JSON.parse(fs.readFileSync(path.join(ROOT, 'workflows', 'core', 'CORE_SUB_52.json'), 'utf8'));
const main = JSON.parse(fs.readFileSync(path.join(ROOT, 'workflows', 'sal1', 'main', 'SAL1_MAIN_01.json'), 'utf8'));
let total = 0; let failed = 0;
function test(name, ok, got) { total += 1; if (!ok) { failed += 1; console.log('FAIL ', name, ' got:', JSON.stringify(got).slice(0, 300)); } }
const copy = (x) => JSON.parse(JSON.stringify(x));
const note = (wf, title) => wf.nodes.find((n) => n.type.endsWith('stickyNote') && n.parameters.content.split('\n')[0].includes(title));
function breaks(name, rule, change, base = good) {
  const wf = copy(base); const before = JSON.stringify(wf); change(wf);
  if (JSON.stringify(wf) === before) { test(name + ' (the fixture changed nothing)', false, null); return; }
  const r = check(wf);
  test(name, !r.pass && r.fails.some((f) => f.rule === rule), r.fails.map((f) => f.rule + ': ' + f.msg));
}
const edit = (title, a, b) => (wf) => { const n = note(wf, title); n.parameters.content = n.parameters.content.replace(a, b); };

test('a good SUB passes', check(good).pass, check(good).fails);
test('a good MAIN passes', check(main).pass, check(main).fails);
breaks('no "Like a person" line', 'PARTS', edit('STEP 1', /\*\*Like a person:\*\*.*\n/, ''));
breaks('no "What happens" line', 'PARTS', edit('STEP 1', '**What happens:**\n', ''));
breaks('no "YOU ARE HERE" box on a SUB', 'PARTS', (wf) => { wf.nodes = wf.nodes.filter((n) => n !== note(wf, 'YOU ARE HERE')); });
breaks('a step box with no data card', 'PARTS', (wf) => { wf.nodes = wf.nodes.filter((n) => n !== note(wf, 'DATA AFTER STEP 2')); });
breaks('text that is too hard', 'GRADE', edit('STEP 1', /- We search by.*\n- .*\n/, '- Identification prioritises electronic correspondence identifiers, telephone identifiers and conversational identifiers sequentially.\n- Subsequent verification necessarily eliminates unnecessary duplication of individual participants.\n'));
breaks('a box that holds only the settings and the stop switch', 'HUMAN', (wf) => { const b = note(wf, 'STEP 1'); // rule B12.1: no box of its own for machine steps
  const n = wf.nodes.find((x) => /formTrigger|emailReadImap/i.test(x.type)); const t = wf.nodes.find((x) => x.name === 'Test link'); for (const x of [n, t]) x.position = [b.position[0] - 5000, 0]; }, main);
breaks('a bullet cut so short that it says little', 'SENT', edit('STEP 1', '- The first match wins, and one person is never listed twice.', '- First match wins.'));
breaks('a sentence that runs on', 'SENT', edit('STEP 1', 'never listed twice.', 'never listed twice in the same list even when they write to us from many places on the same day.'));
breaks("a builder's word in a bullet", 'WORDS', edit('STEP 1', 'one person is never listed twice', 'the payload is never listed twice'));
breaks('a settings key in a bullet', 'WORDS', edit('STEP 2', 'A new person gets a new row', 'A new person_key gets a new row'));
breaks('a card with no fact from the run', 'EXAMPLE', (wf) => { const n = note(wf, 'DATA AFTER STEP 2'); n.parameters.content = n.parameters.content.replace(/\*\*(?!After|What)([^*]+)\*\*(?!:)/g, (m, x) => (/:$/.test(x) ? m : x)); });
breaks('a name with a builder\'s word', 'NAMES', (wf) => { wf.nodes.find((n) => n.name === 'Find the person').name = 'Normalize the payload'; });
breaks('a name that is a thing, not an act', 'NAMES', (wf) => { wf.nodes.find((n) => n.name === 'Find the person').name = 'Person lookup'; });
breaks('a name that is too long', 'NAMES', (wf) => { wf.nodes.find((n) => n.name === 'Find the person').name = 'Find the person in the list'; });
breaks('two builder lines', 'BUILDER', edit('STEP 1', /$/, '\n**For the builder:** one more line.'));
breaks('no builder line', 'BUILDER', edit('STEP 1', /\n\*\*For the builder:\*\*.*/, ''));
const sub10 = JSON.parse(fs.readFileSync(path.join(ROOT, 'workflows', 'sal1', 'SAL1_SUB_10.json'), 'utf8'));
breaks('a branch label that is a key', 'NAMES', (wf) => { wf.nodes.find((n) => n.name === 'Which path?').parameters.rules.values[0].outputKey = 'log_only'; }, sub10);
breaks('a question with no question mark', 'NAMES', (wf) => { wf.nodes.find((n) => n.name === 'Which path?').name = 'Pick path'; }, sub10);

// The logos of known tools
const wa04 = JSON.parse(fs.readFileSync(path.join(ROOT, 'workflows', 'sal1', 'alt', 'SAL1_MAIN_04.json'), 'utf8'));
test('a canvas with logos passes', check(wa04).pass && /!\[WhatsApp\]\(https:/.test(note(wa04, 'START HERE').parameters.content), check(wa04).fails);
breaks('a logo with no name', 'LOGO', edit('START HERE', '![WhatsApp]', '![]'), wa04);
breaks('a logo from an address n8n does not show', 'LOGO', edit('START HERE', '](https://', '](/icons/'), wa04);
breaks('a logo of a tool that no line explains', 'LOGO', edit('BEFORE YOU START', /\| !\[Telegram\].*\n/, ''), wa04);

// The table of what a client gets ready
const need04 = note(wa04, 'BEFORE YOU START').parameters.content;
test('the table names every tool of the whole chain', ['n8n', 'WhatsApp', 'Groq&nbsp;AI', 'Telegram', 'n8n&nbsp;tables'].every((t) => need04.includes(`**${t}**`)) && !need04.includes('Gmail'), need04);
breaks('a table row with an empty cell', 'NEED', edit('BEFORE YOU START', '[Make a Groq key](https://console.groq.com/keys)', '&nbsp;'), wa04);
breaks('a table link that is not https', 'NEED', edit('BEFORE YOU START', '(https://telegram.org/apps)', '(telegram.org/apps)'), wa04);
breaks('a table row with the logo of another tool', 'NEED', edit('BEFORE YOU START', '| ![Telegram]', '| ![WhatsApp]'), wa04);
breaks('a tool with no n8n page', 'NEED', edit('BEFORE YOU START', /\[Add your bot\]\([^)]*\)/, 'Ask us'), wa04);

// What n8n's Markdown does by itself with a note
breaks('a file name that n8n turns into a link', 'LINK', edit('START HERE', '**Owner:** Satvik', '**Owner:** see install.py'), wa04);
breaks('a line right after a list', 'LINK', edit('START HERE', /(\n\d\. [^\n]*)\n\n\*\*/, '$1\n**'), wa04);
breaks('a plain line under the table', 'LINK', edit('BEFORE YOU START', /\n\n(- [^\n]*\n)+\n\*\*For the builder/, '\n\n**For the builder'), wa04);

// The simulator: like n8n, every step gets its own copy of the data, so a later step cannot change what an earlier step gave.
const { runWorkflow } = require('./sim');
const step = (name, jsCode) => ({ name, type: 'n8n-nodes-base.code', parameters: { jsCode } }); const link = (to) => ({ main: [[{ node: to }]] });
const small = { name: 'small', nodes: [{ name: 'Start', type: 'n8n-nodes-base.executeWorkflowTrigger', parameters: {} }, step('First', "return [{ json: { list: { rows: 3 } } }];"),
  step('Second', "$json.list.rows = 0; return [{ json: $json }];"), step('Third', "return [{ json: { first: $('First').first().json.list.rows, second: $('Second').first().json.list.rows } }];")],
  connections: { Start: link('First'), First: link('Second'), Second: link('Third') } };
const world = { wfs: { SMALL: small }, runs: [], seq: 0, event() { this.seq += 1; }, box: { FakeDate: Date, FakeMath: Math } };
const gave = runWorkflow(world, 'SMALL', null, [{ json: {} }], null).items[0].json;
test('sim: a later step does not change what an earlier step gave', gave.first === 3 && gave.second === 0, gave);

console.log(`${total - failed} of ${total} reader tests passed` + (failed ? ' - FAILED' : ''));
process.exit(failed ? 1 : 0);
