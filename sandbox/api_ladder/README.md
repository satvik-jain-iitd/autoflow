# API ladder: cheapest free API model first

Question: can a free API model sort enquiries (CORE SUB 53 Classify Message) as well as the workflow does today?

Why: on 17 Dec 2026 Satvik decided that client workflows use API keys only, starting with the cheapest model
(free first, then the lowest-cost paid model, then a better one only if the pass mark is still not met).

## The test

- The locked 205-message exam from `sandbox/examples_pilot/` (same file, checked by its sha256).
- The same question the workflow asks, scored by the same functions as the box run of 15 Dec.
- The bar: the workflow today (qwen3.5:2b on the box) got 179 of 205 right (87.3%) with 1 worst mistake.
- **Pass mark, fixed 17 Dec 2026 before the first run:** at least 87.3% right (179 of 205) and no more than 1 worst mistake.
- Ladder, one model at a time, the next one only if the one before did not pass:
  1. Groq `openai/gpt-oss-20b` (free plan)
  2. Groq `openai/gpt-oss-120b` (free plan)
  3. Groq `qwen/qwen3.8-27b` (free plan)

## Cost guards

`ladder_check.py` refuses any model that is not on the free list, stops if the account looks paid, stops at 95 calls
and 180,000 tokens per model per day, sends one call every 7 seconds, stops on a `STOP` file, and handles HTTP 429.
`python3 ladder_check.py selftest` proves each guard (it fails when a guard is switched off).

## Run

```
python3 ladder_check.py selftest
GROQ_API_KEY=... python3 ladder_check.py run --model openai/gpt-oss-20b --out results/2026-12-17_sal1_sort --max-calls 70
python3 ladder_check.py report results/2026-12-17_sal1_sort
```

The free plan gives 100 calls a day per model, so 205 messages take three days for one model.

## Other AI steps (same guards)

`steps.js prepare <step> <dir>` runs the step's own rule node from the built workflow on its held-back demo set and writes
`requests.jsonl` for the cases that need the model. `ladder_check.py run --requests <dir>/requests.jsonl` asks them with
every guard. `steps.js score <step> <dir> <answers>` reads each reply with CORE SUB 50 > Read answer and the step's own
check node, then scores it.

| Step | Held-back set | Rules decide | Need the model | Pass mark (fixed before the run) |
|---|---|---|---|---|
| SUP-2 topic (SUP2 SUB 10) | sets B and C, 70 messages | 33 (32 right) | 37 | at least the workflow's last unseen run: 57 of 70 (81.4%). The rules were widened on these sets after that run, so the model part (37) is also shown on its own |

Queue, one workflow at a time, gpt-oss-20b first: SAL-1 sort (113 left), SUP-2 (37), then FIN-2 bills (15),
OPS-5 CVs (12), MKT-3 drafts (24), MKT-1 (2), MKT-4 (2), MKT-5 (1), SAL-1 reply drafts. About 95 calls a day.

## Decision models (Satvik, 17 Dec: use one wherever it does the job)

`sandbox/decision_model/` trains a small word classifier (runs inside an n8n Code node, Rs 0) only on messages that are not
in the test, and scores it once. Pass mark for any step that skips the LLM (fixed 15 Dec): right on 97% of the messages
it is sure about, sure on 80%, 0 worst mistakes.

| Step | Trained on | Sure on | Right when sure | Right on all | Verdict |
|---|---|---|---|---|---|
| SAL-1 sort | 170 messages (example packs, tuning set, rule-decided rows) | 43 of 205 (21%) | 40 of 43 (93%), 0 worst | 152 of 205 (74.1%), 17 worst | NOT PASSED |
| SUP-2 topic | 80 scenario messages | 12 of 37 (32%) | 8 of 12 (67%) | 12 of 37 (32%) | NOT PASSED |

Upgrade tried 17 Dec (Satvik: "thoda upgraded option try kro jahan zaroorat hai"): the free Groq gpt-oss-120b wrote 905 new demo
messages (45 calls, Rs 0; none equal or close to a test message), and both classifiers were trained again. Same tests, same pass mark.

| Step | Trained on | Sure on | Right when sure | Right on all | Verdict |
|---|---|---|---|---|---|
| SAL-1 sort | 654 messages | 44 of 205 (21%) | 43 of 44 (97.7%), 0 worst | 156 of 205 (76.1%), 13 worst | NOT PASSED (sure on too few) |
| SUP-2 topic | 501 messages | 3 of 37 | 3 of 3 | 22 of 37 (59%) | NOT PASSED |

Used as a shortcut before the LLM (classifier when sure, LLM otherwise), SAL-1 keeps the LLM's accuracy and saves about
21% of the sorting calls. On a free key that saves quota, not money. The LLM stays on these steps.

## Progress

| Date | Model | Done | Note |
|---|---|---|---|
| 17 Dec 2026 | gpt-oss-20b | 92 of 205 | All demo messages so far. On these 92: 85 right, 1 worst mistake (the workflow today: 77 right, 1 worst, on the same 92). No verdict until all 205 are done; the 50 hard messages are still to come. Real money spent: $0 |
| 17 Dec 2026 | fixes 1-3 (commit a1ade35) | 0 of 205 (new build) | The build changed (all six labels explained, cue safety net wider, API route default), so the old-prompt run stops at 92 and the exam restarts on the new build: `results/2026-12-18_sal1_sort_newbuild/`. Without any new call, the new answer check on old answers: workflow today 180 of 205 and 0 worst (was 179 and 1); gpt-oss-20b 86 of 92 and 0 worst (was 85 and 1) |
| 18 Dec 2026 | gpt-oss-20b, new build (a1ade35) | 93 of 205 | 90 right, 0 worst. The 3 misses are the "wholesale price list" messages, keyed new_enquiry but a price question by Satvik's rule (17 Dec), so 93 of 93 by that rule. The old build on 92 of the same messages: 85 right, 1 worst. Real money spent: $0 |
| 19 Dec 2026 | gpt-oss-20b (new build) | 179 of 205 | 172 right, 0 worst (demo 149 of 155, hard 23 of 24). The 7 misses: the 3 "wholesale price list" messages, law E-0005, E-0009, E-0022 (urgent immigration help read as advice) and H-DEN-10 (the workflow's own advice cue). On the same 179: Flash v1.3 + gpt-oss mix 174 right, Flash v1.2 + gpt-oss mix 162 (see `../decision_api`). 26 left for the next free day. Real money spent: $0 |
