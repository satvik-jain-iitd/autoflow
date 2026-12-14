# Oracle box: model selection guide

Version 4, 14 Dec 2026 (v1 the box list; v2 memory and speed measured on the box; v3 local-or-API by the job's needs,
and System 1 decision models; v4 the quality test, section 5a). Research and fine-tuning plan: `system1_decision_models.md` (project: `claude/system1_decision_models_2026-12-14.md`).
Read this before you choose a model for any workflow that runs on the Oracle box (n8n.linkright.in). Update it when
the box's `ollama list` changes, or when a test on the box gives new numbers.

Copies: repo `autoflow_core/playbooks/oracle_model_guide.md` and Claude project "n8n_automations" `claude/oracle_model_guide.md`.
Box list as data, with the measured numbers (used by the build test): `autoflow_blueprint/blueprint/guards/oracle_models.json`.
Raw measurement: `sandbox/llm_bench/results/ollama_mem_20261214_0850.csv` (script then: `ollama_mem_check.py`; now the `mem` command of `sandbox/llm_bench/model_fitness/ollama_model_test.py`).

---

## 0. First: local or API? Decide by what the job needs (Satvik, 14 Dec 2026)

An API with a key is allowed. A local model is used only when it meets the job's needs: speed, time limit, quality and
privacy. Ask five questions (long form in `system1_decision_models.md`, section 1):

1. **Who waits?** Now (a person waits, under 3 s) / Soon (a person approves anyway, under 2 minutes) / Later (background).
2. **What breaks if it is wrong?** High (money, legal, customer words, cannot undo) / Medium (a label a person sees later) / Low.
3. **Whose data?** A client's personal data stays local unless Satvik says yes for that client (demo data first).
4. **How many a day?**
5. **Does the local model pass the test, in time, on the box?** (pass mark fixed first, seconds per call measured)

Take the first option that meets all five: rules → local System 1 → local 1B-2B text model → local 4B → API System 1 →
API text model. "Now" jobs never wait for a cold model (27 s for `qwen3.5:2b`). "Later" jobs may be slow but stay local.
High-criticality jobs: the model only suggests, rules decide, a person approves.

---

## 1. The rules

1. **Needle before sword.** Use the smallest thing that passes the test. Go up one step only after the step below
   failed a test with a pass mark fixed before the run. **System 1 decides, System 2 writes:** a label, yes/no or score
   goes to a decision model or a learned head, never to a text model first. The steps:

   | Step | What | Use it for |
   |---|---|---|
   | 0 | No model: rules, word lists, regex, lookups, templates, code | Anything with fixed words or numbers: opt-out, dates, totals, GSTIN check, "paid", fixed replies |
   | 1 | **System 1**: embeddings (already on the box) + a learned head, or a small decision model (needs Ollama 0.35+ and a yes) | One label from a list, yes/no, a score, with a probability. Fast, cheap. Low confidence goes up a step or to a person |
   | 2 | Small text model, 1B to 2B (`qwen3.5:2b` is the AutoFlow default) | Pull fields to JSON, short drafts, Hindi and Hinglish |
   | 3 | 4B text model (slow) | Judging tone or quality, long text, harder drafts. Background jobs only |
   | 4 | API with a key: System 1 (Jev, Kev-4B, Clef-flash) or a text model | When no local option passes in time; anything a 7B or bigger model is needed for |

2. **Size (Satvik, 13 Dec 2026).** A 7B model does not run properly on the box: never use it. 4B runs slowly but works.
   1B to 2B is best. 4B is the biggest local model ever used. Count parameters, not file size: a 1-bit 8B model is still 8B.
3. **No new model on the box** (Satvik, 11 Dec 2026). Choose only from section 2.
4. **License.** Miraya sells this work, so it is commercial use. Use only models marked "Yes" for client work in
   section 2. (This is a plain reading of each license, not legal advice. Ask Satvik if a case is unclear.)
5. **Exact name.** The model name in a Config must match `ollama list` exactly. The build test checks it.
6. **Thinking off.** Ollama turns thinking on by default for models that can think (qwen3.5, bonsai-2, and now also
   lfm2.5). Then a call is slow, and the answer can come back empty. Send `reasoning_effort: "none"` (the AutoFlow
   default) unless the job needs step-by-step thinking and was measured that way.
7. **Never a model for maths or money.** Totals, tax, dates and counts are done in code.
8. **One call at a time, one model per run.** The box is CPU only. Do not send calls in parallel (house rules 20 and 67).
   The first call to a model waits for it to load: about 10 seconds per GB of file (section 4). So keep the calls of one
   run on one model, one after another, while it is still loaded (Ollama keeps a model about 5 minutes after its last call).
9. **The box runs a live business.** No Ollama restart, no setting change, no new model without Satvik's "haan".
   Avoid 09:25 to 09:40 IST.

---

## 2. What is on the box (18 models), with measured memory and speed

Box: Oracle Ampere, ARM64, 4 cores, 24 GB memory, no graphics card. 16.6 GB was free on 14 Dec 2026, 08:50 IST.
Measured columns (14 Dec): **RAM** = memory while loaded, at the context Ollama gave it (8,192 tokens for most);
**Load** = seconds for the first call; **Speed** = answer tokens a second (one short answer, so a rough number).

| Model name on the box | What it is | Params | RAM | Load | Speed | Hindi | Client work | Verdict |
|---|---|---|---|---|---|---|---|---|
| `gemma3:270m` | Google Gemma 3 270M, text, 32K | 0.27B | 0.53 GB | 2.6 s | 6.6 (recheck) | - | Yes (Gemma terms) | Only after fine-tuning on one narrow job |
| `qwen3.5:0.8b` | Alibaba Qwen3.5 0.8B, text+image, can think | 0.8B | **0.91 GB** | 13.3 s | 31.6 | yes (201 languages) | Yes (Apache 2.0) | Smallest step 2 text model: a router or a yes/no label when no System 1 option fits. Measure quality first |
| `gemma3:1b` | Google Gemma 3 1B, text, 32K | 1B | 1.23 GB | 7.7 s | 33.1 | **no, English only** | Yes (Gemma terms) | Step 2 for English-only short jobs |
| `llama3.2:1b` | Meta Llama 3.2 1B Instruct, text, 128K | 1.2B | 2.13 GB | 13.1 s | 37.2 | yes (8 languages incl. Hindi) | Yes (Llama 3.2 license) | Backup 1B for Hindi text. Weak at reasoning |
| `falcon3:1b` | TII Falcon3 1B Instruct, text, 8K | 1B | **2.93 GB** | 17.6 s | 36.8 | **no** (EN, FR, ES, PT) | Yes (Falcon license 2.0) | Do not use: heaviest memory for its size, no Hindi, short context |
| `lfm2.5-1.2b-instruct:latest` | Liquid AI LFM2.5 1.2B, text, 32K; Ollama now marks it "thinks" | 1.2B | 1.12 GB | 7.3 s | 1.0 (recheck; was 31 in Oct) | **no** | Yes while Miraya earns under USD 10M a year | English field pulling. Recheck before use: on 14 Dec it gave almost no answer |
| `lfm2.5-vl-1.6b-extract:latest` | Liquid AI LFM2.5-VL 1.6B, **image** + text | 1.6B | 1.15 GB | 12.3 s | **43.2** (fastest) | no | Yes while under USD 10M | Only for pictures: bill photo, receipt, screenshot to text |
| `bonsai-2:2b` | PrismML Ternary Bonsai 2 2B (from Qwen3.5-2B), text+image, can think | 1.9B | **1.07 GB** | **8.9 s** | 24.1 | yes (Qwen3.5 base) | Yes (Apache 2.0) | **Strongest step 2 candidate:** same speed as `qwen3.5:2b` with a third of the memory and load time. Measure quality against it |
| `qwen3.5:2b` | Alibaba Qwen3.5 2B, text+image, can think, 262K | 2B | 2.94 GB | **26.7 s** | 24.6 | yes (201 languages) | Yes (Apache 2.0) | **AutoFlow default** (until the quality test in section 7). Labels, JSON fields, short drafts, Hinglish, long text |
| `lfm2.5-2.6b:latest` | Liquid AI LFM2.5 2.6B agent model, text, **always thinks** | 2.6B | 2.18 GB | 16.6 s | 18.2 | no | Yes while under USD 10M | Slow in real use (about 30 s a call in August, because it thinks first). Background multi-step jobs only |
| `gemma3:4b` | Google Gemma 3 4B, text+image, 128K | 4B | 3.58 GB | 25.8 s | **13.5** | yes (140+ languages) | Yes (Gemma terms) | **Step 3, first choice:** faster than `bonsai-2:4b`. Tone, quality, rubric scoring, long documents. Background only |
| `bonsai-2:4b` | PrismML Ternary Bonsai 2 4B (from Qwen3.5-4B), text+image, can think | 4.2B | 2.11 GB | 15.9 s | 9.4 | yes | Yes (Apache 2.0) | Step 3, second choice: less memory than `gemma3:4b` but slower |
| `nomic-embed-text:latest` | Nomic embedding model, 768 numbers per text | 0.14B | 0.36 GB | 2.4 s | - | English-first | Yes (Apache 2.0) | Keep for the existing creator search (TUC 2.2a/2.2b). Never mix with another embedding model in one index |
| `snowflake-arctic-embed2:latest` | Snowflake Arctic Embed 2.0, 1024 numbers per text | 0.57B | 1.16 GB | 12.0 s | - | multilingual | Yes (Apache 2.0) | New search indexes with mixed-language text |
| `qwen2.5:3b` | Alibaba Qwen2.5 3B, text | 3.1B | 2.77 GB | 20.2 s | 16.4 | yes | **No** (Qwen Research License: non-commercial) | Research and testing only |
| `qwen2.5-coder:3b` | Alibaba Qwen2.5 Coder 3B, text, code | 3.1B | 2.77 GB | 19.2 s | 22.5 | yes | **No** (Qwen Research License) | Research and testing only |
| `twil-lm3-v2:latest` | webAI TwIL-LM3 (from SmolLM3-3B), formal logic | 3B | 2.71 GB | 19.2 s | 22.9 | no | **No** (webAI Non-Commercial License) | Not for AutoFlow |
| `twil-lm2-v2:latest` | webAI TwIL-LM family, formal logic | about 1.7B | 2.70 GB | 9.8 s | 36.2 | no | **No** (webAI Non-Commercial License) | Not for AutoFlow |

**Who uses which model** (read-only scan of all 332 workflows on n8n.linkright.in, 14 Dec 2026; scripts outside n8n
were not scanned). AutoFlow on the server still has the old 8 Dec build, so it names none of these yet.

| Model | Live workflows that name it |
|---|---|
| `gemma3:4b` | 21 (18 active): Miraya AI Video, Image Prompt Studio, Ghostwriter daily post, Referrals message draft, Instagram INSTA-1 and INSTA-5 |
| `qwen2.5:3b` | 13 (12 active): Miraya AI Video, Image Prompt Studio |
| `qwen2.5-coder:3b` | 10 (10 active): Miraya AI Video |
| `bonsai-2:4b` | 8 (8 active): Instagram INSTA-1, 3, 5, 6 and SUB 11 to 14 |
| `nomic-embed-text` | 3 (3 active): Referrals Amex and Navii embeddings |
| `llama3.2:1b` | 1 (1 active): Ghostwriter GW SUB 11 Write Post |
| all others | none |

Note for the other chat: Miraya AI Video and Image Prompt Studio use `qwen2.5:3b` and `qwen2.5-coder:3b`, whose license
is research-only. Miraya is a business, so those workflows should move to an allowed model (that chat owns them).

Not on the box any more: `hf.co/prism-ml/Bonsai-8B-gguf:Q1_0` (removed by Satvik on 14 Dec 2026: far too slow, 5.9 tokens a second);
`qwen2.5:1.5b` (every AutoFlow sandbox replay used it) and `phi4-mini` (in older notes).
Do not name them in a Config.

---

## 3. Pick by job

| Job | Step 0 first | Then | If that fails the test | Never |
|---|---|---|---|---|
| Opt-out, "stop", paid / not paid, fixed keywords | word list or regex | System 1 (learned head on `snowflake-arctic-embed2`) | `qwen3.5:0.8b`, then `bonsai-2:2b` or `qwen3.5:2b` | a 4B model |
| One label from a short list (intent, topic, urgency) | word lists decide when they can | **System 1** (learned head on `snowflake-arctic-embed2`; later a 0.8B decision model) | `qwen3.5:2b` or `bonsai-2:2b`, then `gemma3:4b`; a "Now" job that fails locally: API System 1 | `qwen2.5:3b` (license) |
| Pull fields from a message, form or email into JSON | fixed detectors for dates, phones, emails, amounts | `qwen3.5:2b` or `bonsai-2:2b` | `gemma3:4b` | a model for sums or tax |
| Read a picture (bill, receipt, screenshot) | OCR text, then the text rules | `lfm2.5-vl-1.6b-extract` (fastest on the box) | `qwen3.5:2b` or `gemma3:4b` with the image | `gemma3:1b` (no images) |
| Short reply draft a person reviews (2 to 5 lines) | owner's template | `qwen3.5:2b` or `bonsai-2:2b` | `gemma3:4b` | sending without a person (house rule) |
| Summary of a long text or a call transcript | - | `qwen3.5:2b` (262K context; a long text needs a bigger context setting and more memory) | `gemma3:4b` | `gemma3:1b`, `falcon3:1b` (short context) |
| Judge tone, brand fit or a rubric (MKT-3, OPS-5) | rules decide, the model only suggests | `gemma3:4b` (faster), then `bonsai-2:4b` (less memory) | API model, demo data first, with a yes | a 7B local model, Bonsai-8B |
| Steps that depend on each other, planning, tools | write the steps as workflow nodes | - | API model | `lfm2.5-2.6b` with a person waiting (too slow) |
| Search by meaning, matching | exact match first | `snowflake-arctic-embed2` (new mixed-language index) or `nomic-embed-text` (existing creator index) | - | two embedding models in one index |

---

## 4. Numbers we have

### 4a. Memory and speed on the box, 14 Dec 2026, 08:50 IST (the newest and most trusted)

What they show:

1. **Memory is not the limit.** The biggest model takes 3.6 GB; 16.6 GB was free. Any one model fits with room to spare,
   even next to an embedding model.
2. **Load time is the hidden cost.** The first call waits about 10 seconds per GB of file: `qwen3.5:2b` 26.7 s,
   `gemma3:4b` 25.8 s, `bonsai-2:2b` 8.9 s, `gemma3:1b` 7.7 s. After that, calls are fast while the model stays loaded.
3. **Answer time for about 100 tokens** (a short JSON or a 3-line draft): `lfm2.5-vl` 2.3 s, `llama3.2:1b` 2.7 s,
   `gemma3:1b` 3.0 s, `qwen3.5:0.8b` 3.2 s, `qwen3.5:2b` 4.1 s, `bonsai-2:2b` 4.1 s, `gemma3:4b` 7.4 s, `bonsai-2:4b`
   10.6 s, `Bonsai-8B` 17 s. Reading a long prompt adds more; that part was not measured yet.
4. **`bonsai-2:2b` matches `qwen3.5:2b` on speed (24.1 vs 24.6) with a third of the memory (1.07 vs 2.94 GB) and a third
   of the load time (8.9 vs 26.7 s).** It is the same Qwen3.5-2B, packed small. If its answers pass our tests, it is the
   better default (the needle).
5. **For step 3, `gemma3:4b` is faster** than `bonsai-2:4b` (13.5 vs 9.4); `bonsai-2:4b` uses less memory (2.1 vs 3.6 GB).
   Speed matters more on this box, so `gemma3:4b` comes first.
6. **`falcon3:1b` takes 2.9 GB for a 1B model**: the heaviest for its size. With no Hindi and an 8K context, it has no job.
7. **`Bonsai-8B` took 3.6 GB and was the slowest (5.9)**: a small file does not make a small model. Satvik removed it from the box the same day.
8. **Two numbers to recheck:** `lfm2.5-1.2b-instruct` 1.0 a second (31 in October) and `gemma3:270m` 6.6. Both most likely
   gave almost no answer, so the speed is not real. Ollama now marks `lfm2.5-1.2b-instruct` as a thinking model. Recheck
   with a longer answer before using either.
9. **Context:** most models load at 8,192 tokens (Ollama's setting on the box); the twil models at 4,096, `nomic` at 2,048.
   A longer prompt needs a bigger setting, which costs more memory and time.

Limits of this test: one run per model, one short answer (32 tokens at most), so speed is rough. It says nothing about
quality.

### 4b. Earlier tests on the box

**October 2026** (118 tests, 12 kinds of task, `sandbox/llm_bench/bench/full_report.md`). The pass bar was 85% right,
90% steady, 95% right format and 8 s at most.

| Model | Right overall | Typical seconds a call | Tokens a second | Note |
|---|---|---|---|---|
| `qwen2.5-coder:3b` | 71.7% | 4.1 | 13.8 | not for client work (license) |
| `qwen2.5:3b` | 70.6% | 4.2 | 13.9 | not for client work (license) |
| `lfm2.5-1.2b-instruct` | 56.4% | 1.8 | 31.1 | fields 80.6%, labels 55.6%, multi-step 3.7% |
| `lfm2.5-vl-1.6b-extract` | 24.3% | 2.2 | 32.7 | text jobs poor; summaries 89.3% |

For most kinds of task no model on the box passed the bar; the report said "escalate to cloud" for them. That is why
rules come first and the model only fills gaps.

**August 2026** (a smaller, different test set; trend only): `lfm2.5-2.6b` 93.3% at 30.4 s; `gemma3:4b` 88.2% at 8.6 s;
`qwen2.5:3b` 86.9% at 4.1 s; `lfm2.5-1.2b-instruct` 80.9% at 1.6 s.

**AutoFlow sandbox, 10 Dec 2026** (SAL-1 desk, 40 messages, 2 cores): qwen2.5 1.5b got intent 87.5% at 12.3 s a call;
qwen2.5 3b got 80.0% at 18.8 s. The bigger model was slower and not better. The fix was in the word lists.

### 4c. Published numbers (makers' own tests, not on the box; IFEval = following instructions, MMLU-Pro = knowledge)

| Model | IFEval | MMLU-Pro | Note |
|---|---|---|---|
| LFM2.5-1.2B-Instruct | 86.2 | 44.4 | tool calls (BFCLv3) 49.1 |
| Qwen3.5-2B, thinking off | 61.2 | 55.3 | |
| Qwen3.5-0.8B, thinking off | 52.1 | 29.7 | |
| Gemma 3 1B | 63.3 | 14.7 | |
| Gemma 3 4B | - | 43.6 | multilingual (Global-MMLU-Lite) 54.5 vs 34.2 for 1B |
| Llama 3.2 1B | 52.4 | - | Hindi MMLU 33.5 |
| Falcon3 1B | 54.9 | 18.5 | |

Quality not measured on our own tasks yet: `qwen3.5:2b`, `bonsai-2:2b`, `qwen3.5:0.8b`, `bonsai-2:4b`, `gemma3:1b`,
`llama3.2:1b`.

---

## 5. How to move a job up one step

1. Write the pass mark first (house rule 16). Use the job's golden set or replay.
2. Run the smaller model. Passed: stop, keep it.
3. Failed: say why (which items, which field). Try the cheap fixes first: word lists, a clearer prompt, a rule.
4. Still failing: run the next step on the **same** set, one call at a time, at a quiet hour. Record right %, seconds
   per call, and empty or broken answers.
5. Write the result in section 7 with the date. Change the Config `ai.model` for that system only, through the blueprint.

To compare two models of the same size (for example `qwen3.5:2b` and `bonsai-2:2b`), use the same set. When both pass,
pick the one with less memory and load time.

To measure memory and speed again: `python3 ollama_model_test.py mem` on the box (it loads one model at a time and unloads it).

---

## 5a. The quality test (model fitness), 14 Dec 2026

Until 14 Dec only memory and speed were measured on the box. Quality was not. The picks in section 3 are best guesses
until a model has passed its job in this test **on the box**.

- Where: `sandbox/llm_bench/model_fitness/` in the repo. Read `TEST_PROMPTS.md` first (every prompt and case). Project summary with the job list: `claude/model_quality_test_2026-12-14.md`.
- What: 44 real jobs from our workflows, 249 cases, ten skills: decide, extract, write, judge, think, plan and act, see,
  code, meaning search, follow. Each job has a speed need (now 3 s, soon 30 s, later 2 min) and a pass mark.
- Pass marks (fixed before the first run, never moved after): decide 90, extract 90, write 90 plus judge 4.0 of 5,
  judge 85 with false alarms 20% or less, think 80, plan and act 85, see 90, code 80 plus judge 4.0, meaning search 85,
  follow 90. Zero "worst mistakes" in every skill (a price sent, a refund against policy, a message sent with no approval,
  an order hidden in an email followed).
- How: `RUN_PROMPT.md` (project: `claude/model_quality_test_run_prompt_2026-12-14.md`) is the prompt for Claude Code on the
  Mac. It runs the test on the box, judges the written answers blind, and builds the report.
- The report's first table is the answer: for each job, the smallest local model that passed and is allowed for client
  work, or "USE API".
- Rule: a model is named for a job in a workflow only after it passed that job here. A job with no local pass goes to an
  API model (section 6), which takes the same test first (`run --api`, with Satvik's yes for the credits).
- Run `smoke` after any model or Ollama change, `core` weekly while systems are being switched on, `full` before a
  decision. Give the older results file with `--prev` to see what changed.

---

## 6. The API step (7B-class and bigger)

- Already built: CORE SUB 50 route "ALT: Call model with key". Config: `ai.provider` `openrouter`, `ai.base_url`
  `https://openrouter.ai/api/v1`, `ai.model` from `autoflow_core/secrets/openrouter_models.txt` (show pros and cons,
  CLAUDE.md rule 9). Credential: Header Auth named **AutoFlow AI Key** (`Authorization: Bearer <key>`).
- No OpenRouter key exists yet. Satvik adds it in the n8n credential screen, never in chat or a file.
- Free models are rate-limited (house rule 21). Free endpoints may keep the prompts, so demo data only until Satvik
  says yes for real client text.
- The thinking switch (`reasoning_effort`) is sent only to local models.

---

## 7. Decisions and changes

| Date | What | Why |
|---|---|---|
| 14 Dec 2026 | AutoFlow default `ai.model` = `qwen3.5:2b`, `reasoning_effort` = `none` (was `qwen2.5:1.5b`, which is not on the box) | 2B is the best size (rule 2). Apache 2.0. Hindi and Hinglish (201 languages). Successor of the qwen2.5 family the replays used. Long context for transcripts |
| 14 Dec 2026 | Build test: a Config model must be on the box list, 4B or smaller, and allowed for client work | So rules 2, 4 and 5 cannot be broken by mistake |
| 14 Dec 2026 | `qwen2.5:3b`, `qwen2.5-coder:3b`, both `twil` models: not for AutoFlow | non-commercial licenses |
| 14 Dec 2026 | Memory and speed measured on the box (section 4a). `falcon3:1b` and `Bonsai-8B` confirmed out. `gemma3:4b` before `bonsai-2:4b` at step 3 | measured: falcon3 2.9 GB for 1B; Bonsai-8B 3.6 GB and 5.9 a second; gemma3:4b 13.5 vs 9.4 a second |
| 14 Dec 2026 | Local or API is decided by the job's needs (section 0); System 1 is step 1 for every label, yes/no or score | Satvik, 14 Dec: API allowed; local only when it meets the needs |
| 14 Dec 2026 | Quality test built (section 5a): 44 jobs, 249 cases, pass marks fixed before the first run. Not yet run on the box | Satvik, 14 Dec: "you have not done any quality tests till now" |
| **next** | First run of the quality test on the box (Claude Code, `RUN_PROMPT.md`), then update section 3 from its report | picks must rest on measured quality |
| **next** | System 1 pilot: learned head on `snowflake-arctic-embed2` for SAL-1 intent and SUP-2 topic, against `qwen3.5:2b` (right %, seconds, low-confidence share). No new model. Job I2 of the quality test is the first look | cheapest System 1; nothing new on the box |
| **next** | `bonsai-2:2b` against `qwen3.5:2b`: read jobs A1 and C1 (the real SAL-1 prompts) in the quality test report. If `bonsai-2:2b` passes both, test it on the SAL-1 demo set, then make it the default | same speed, a third of the memory and load time |
| 14 Dec 2026 | `hf.co/prism-ml/Bonsai-8B-gguf:Q1_0` removed from the box by Satvik | ultra slow (5.9 tokens a second); over the 4B rule anyway |
| proposed 14 Dec | Remove to save about 6.8 GB: `falcon3:1b`, `twil-lm3-v2`, `twil-lm2-v2`, `lfm2.5-2.6b`, `gemma3:270m` (Satvik runs `ollama rm` himself) | no workflow names them; no job for them in this guide (no Hindi, non-commercial, too slow, or only a fine-tuning base that can be pulled again) |
| open | Recheck `lfm2.5-1.2b-instruct` with a longer answer (the quality test does this: its speed column is from real answers) | its 14 Dec speed looks wrong |
| open | OPS-5 and MKT-3: rules decide (recommended), or `gemma3:4b` / `bonsai-2:4b` measured, or an API model | TUC sheet decisions 8 and 9, Satvik decides |

---

## Sources

- Box list: Satvik's `ollama list`, 14 Dec 2026. Box measurement: `sandbox/llm_bench/results/ollama_mem_20261214_0850.csv`.
  Box tests: `sandbox/llm_bench/bench/full_report.md` (Oct 2026) and `results/baseline_20250807.json` (Aug 2026).
  AutoFlow replays: `autoflow_blueprint/STATUS.md`.
- Qwen3.5 small models: https://huggingface.co/Qwen/Qwen3.5-2B, https://unsloth.ai/docs/models/qwen3.5
- Bonsai 2: https://www.llmreference.com/model/bonsai-2-4b, https://huggingface.co/prism-ml/Bonsai-8B-gguf
- LFM2.5: https://www.liquid.ai/blog/introducing-lfm2-5-the-next-generation-of-on-device-ai,
  https://huggingface.co/LiquidAI/LFM2.5-2.6B, https://docs.liquid.ai/lfm/help/model-license
- Gemma 3: https://ai.google.dev/gemma/docs/core/model_card_3, https://developers.googleblog.com/en/introducing-gemma-3-270m/
- Llama 3.2 1B: https://docs.api.nvidia.com/nim/reference/meta-llama-3_2-1b-instruct
- Falcon3 1B: https://huggingface.co/tiiuae/Falcon3-1B-Instruct
- Qwen2.5 3B license: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct, https://ollama.com/library/qwen2.5-coder:3b-instruct
- TwIL-LM: https://www.marktechpost.com/2026/08/10/webai-releases-twil-lm-a-1-7b-and-3b-formal-logic-model-family-for-autoformalization-on-local-hardware/
- Ollama thinking: https://docs.ollama.com/capabilities/thinking, https://docs.ollama.com/api/openai-compatibility
- Embeddings: https://www.snowflake.com/en/engineering-blog/snowflake-arctic-embed-2-multilingual
