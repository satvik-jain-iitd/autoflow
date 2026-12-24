# The plugin's gate, inside this repo

The same check that the n8n-operator plugin runs before a workflow goes to a client. `build.py` runs it on every built workflow and stops when one fails.

- **From the plugin, version 0.18.0, byte for byte:** `canvas_gate.js`, `layout_check.js`, `layout_place.js`, `reader_check.js`, `tools_table.js`, `tools.json`, `plain_words.json`. Never change them here. A new plugin version means: copy all seven, then run the build.
- **Ours:** `gate_all.js` runs the gate on all workflows. `autoflow.json` tells it what is special here. `../gate.py` writes that file on every build, so change `gate.py`, not the JSON.

```
node blueprint/gate/gate_all.js                        # all workflows
node blueprint/gate/gate_all.js --only SAL1_MAIN_01    # one, with its warnings
```

## What it checks
- **Shape:** boxes, gaps, lines from left to right, names that do not collide.
- **Words:** very simple English, plain step names, a data card under each box.
- **Tools:** the table BEFORE YOU START against the steps of the workflow and of all its helpers.

## When it fails on the table of tools
| It says | Do this |
|---|---|
| a step uses a tool that the table does not name | add the tool in `tools_here.py`, or say in `BY_STEP` (gate.py) which tool the step is |
| the table names a tool that no step uses | take the line out, or name the step behind it in `BY_STEP` |
| a helper can use the tool, but this workflow never gets there | give the reason in `SOMETIMES` |

It checks words, not truth. Read a changed note against its steps too: `node blueprint/gate/canvas_gate.js <file> --claims`.
