# Examples pilot: can example messages sort enquiries? (15 Dec 2026)

Step 1 of `claude/autoflow_accuracy_plan_and_client_setups_2026-12-15.md`. It measures the idea before anything is
built into a workflow. Nothing in `autoflow_blueprint/` was changed for it.

## The idea

Every label has 5 example messages (the "example register"). An embedding model turns a message into numbers.
A new message gets the label of the closest group of examples. When two groups are almost equally close, the step
says "not sure" and the message goes on to the chat model, as today.

## What is measured

On 205 unseen enquiry messages, on the Oracle box:

| Way | What it is |
|---|---|
| Examples, sure ones only | the verdict: how often right, what share answered, worst mistakes |
| Chat model alone | `qwen3.5:2b` with the exact question CORE SUB 53 builds |
| The workflow today | the chat model plus what CORE SUB 53 "Check answer" does to the label (its price and advice word rules) |
| Wiring 1 | examples when sure, else the workflow today |
| Wiring 2 | the workflow today; a person looks when the examples are sure and disagree |

**Pass mark, fixed on 15 Dec 2026 before the first run:** at least 97% right on what the examples step answered,
at least 80% answered, 0 worst mistakes. A worst mistake is a price or advice question that would skip the approval
step, or a real customer message thrown away as spam or "other". Do not move the mark.

The "not sure" line is set on the tuning set only (30 tuning messages, and each example tested with itself left
out): the smallest margin that gives at least 98.5% right there with no worst mistake. It is then used once on the exam.

## The exam, and why it can be trusted

- **155 demo messages**: the SAL-1 demo sets of 5 industries (never `interior_design`), minus the 45 messages that
  the workflow's own rules decide before any model (spam, known customer, follow-up). The rules agreed with the
  answer key on all 45. These messages were written earlier by the demo generator, not for this test.
- **50 hard messages**: hand-written for this test. Hinglish, short forms, typos.
- `build_data.py` ran the workflow's own code ("Rule checks", "Build prompt") on every row and printed counts only.
- **Order, on record in git:** the exam was locked first (commit `cb3b2f2`, `data/LOCK.json`). The examples were
  written after that, without reading the demo messages (commit `450b6ee`). After the examples were final, one demo
  message was seen in a dry-run report. The examples were not changed after that.
- The self-test fails if the exam file differs from the lock, or if an example is the same or almost the same as an
  exam or tuning message.

Limits to keep in mind:

- The hard messages and the examples have the same author. The report shows demo and hard apart.
- 5 examples per label is the smallest register. A real client gets 20 to 50 per label from their own messages.
- This measures the **intent label only**. In CORE SUB 53 the chat model also gives urgency, the service and the
  details in the same call, so the examples step cannot simply replace it. That is why two wirings are compared.

## Files

| File | What it is |
|---|---|
| `examples_check.py` | `selftest`, `mock`, `run`, `report`, `bundle`. Python 3.9+, no packages |
| `data/exam.json`, `data/dev.json`, `data/LOCK.json` | the locked exam, the tuning set, their hashes |
| `data/packs.json` | the example registers: 5 per label, 5 industries; spam and "other" are shared |
| `data/cues.json` | what the workflow's own answer check does to the label, per message |
| `RUN_PROMPT.md` | the prompt for Claude Code on the Mac |
| `build_data.py`, `build_cues.py`, `src/` | how the data was built (needs the repo and node; not needed on the box) |
| `make_kit.sh` | builds `examples_pilot_kit.zip` |

## Run it

Give `examples_pilot_kit.zip` to Claude Code on the Mac and say: "Is zip ko unzip karo, uske andar RUN_PROMPT.md padho
aur usko step by step follow karo." The run starts at 22:15 IST or later. It takes about 40 minutes.
Upload the one results zip to the AutoFlow chat.

## Safety on the box

One call at a time. The script waits while a model it did not load is in use, never unloads such a model, never
pulls a model, checks free memory before it loads one, unloads its own models at the end, and does not start
between 09:15 and 09:45 IST. A stopped run goes on where it stopped.

## Found while building (before any run)

- The workflow's price and advice word rules are English. On the 235 exam and tuning messages they catch 52 of 65
  price questions and 20 of 30 advice questions. The 23 they miss depend on the chat model alone.
- The same rules raise 3 plain enquiries to "price question" and 1 "other" message to "advice question".

## Change log

- 15 Dec 2026: version 1.0. Exam locked, examples written, script built, dry run on a pretend Ollama.
- 15 Dec 2026, 22:15 to 22:54 IST: first run on the box (`results_box/2026-12-15_pilot1/`). NOT PASSED: when sure, the examples step was right 44 of 44 (0 worst mistakes) in 0.08 s, but it was sure on only 21.5% (mark 80%). The workflow today: 87.3% right, 1 worst mistake, 9.3 s. Report rebuilt from the raw numbers in the workspace: same.
