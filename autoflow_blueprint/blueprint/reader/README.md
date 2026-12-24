# Reader notes

These files make a workflow easy to read for someone who has never seen it.

## What is on the canvas
1. **START HERE** (MAIN) or **YOU ARE HERE** (SUB): the job in one line, what a person would do, one example.
2. **STEP n OF m**: one box per step. It has one "Like a person" line, full bullets, and one last line for the builder.
3. **DATA AFTER STEP n**: a card under each step. It shows what the data looks like after that step.

The facts on a card (in bold) come from a run of the real step code. Nobody types them.

4. **BEFORE YOU START** (every MAIN, left of START HERE): the table of tools a client gets ready, with links and other
   choices. `tools.py` makes it from the steps. The one line per tool is in `tools_here.py`. The build stops when a workflow
   uses a tool that the table does not name, or names a tool that it does not use.

## Files
| File | Job |
|---|---|
| `rounds.json` | The workflows that must pass the reader check |
| `cases.json` | The demo cases, and every stand-in they use |
| `sim.js`, `snapshot.js` | Run the built workflows outside n8n and save what each step changed |
| `cards.py` | Fills the data cards from the saved run |
| `plain_words.json` | Builder's words that a reader must not meet, and the verbs a step name may start with |
| `reader_check.js` | The gate (from the n8n-operator plugin 0.17.0, with the rules NEED, LOGO and LINK added here): grade 5 or below, plain words, plain names, no box for machine steps |
| `test_reader.js` | Proves the gate catches each mistake |
| `renamed.json` | New step name to old step name, so ids and credentials stay |
| `same_work.py` | Proves a round changed only what a person reads |
| `results.py` | Writes `demo_data/snapshots/RESULTS.md`: which input gave which output |
| `draw_canvas.py` | Draws a workflow file as a picture |

## Add a workflow to a round
1. Add its key to `rounds.json`. Run `python3 blueprint/build.py`. It must fail first.
2. In the builder file, write `what` as a list, and add `like=`, `comes_in=`, `card=`, `w.here` (or `story=`) and `w.example`.
3. If you rename a step, add it to `renamed.json`. If the step has a credential, add the new name in `install/install.py`.
4. One box = one step a person would take. Settings and the stop switch sit in the first box. Never write the value of a setting in a note.
5. Build until the layout check and the reader check pass.
6. Run the tests: `test_nodes.js`, `test_ai_steps.js`, `test_systems.js`, `test_decision.js`, `reader/test_reader.js`, `reader/snapshot.js --check`.
7. Run `python3 blueprint/reader/same_work.py <commit before the round>`. It must say SAME WORK.
8. Read every note yourself. The gate checks the words. It cannot check that a note is true.

## Limits
- The runs happen outside n8n. The AI, the approver and the sending are stand-ins, and each card says so.
- The height of a note is estimated. After the first deploy, look at the real canvas (B12.6).
