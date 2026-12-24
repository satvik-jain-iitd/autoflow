# Oracle box: model selection guide

Version 5, 15 Dec 2026 (v1 the box list; v2 memory and speed measured on the box; v3 local-or-API by the job's needs,
and System 1 decision models; v4 the quality test, section 5a; v5 **the playbook in section 3, from the first full run of that test on the box**).
**In a hurry? Read section 3: which model for which kind of step, and why.** Research and fine-tuning plan: `system1_decision_models.md` (project: `claude/system1_decision_models_2026-12-14.md`).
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
| `bonsai-2:2b` | PrismML Ternary Bonsai 2 2B (from Qwen3.5-2B), text+image, can think | 1.9B | **1.07 GB** | **8.9 s** | 24.1 | yes (Qwen3.5 base) | Yes (Apache 2.0) | Long transcripts, strong moments, poster text (section 3). Not the default: in the quality test it took 7.6 s an answer against 3.3 s for `qwen3.5:2b`, and was worse at sorting |
| `qwen3.5:2b` | Alibaba Qwen3.5 2B, text+image, can think, 262K | 2B | 2.94 GB | **26.7 s** | 24.6 | yes (201 languages) | Yes (Apache 2.0) | **AutoFlow default**, confirmed by the quality test (section 3): fast sorting, exact formats, policy rules, short drafts for a person |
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

Added on 14 Dec 2026 (evening, System 1 setup): `tev1:0.8b` and `turintech/kev-0.8b-artemis:q6_k`, both decision models. Licences checked on 19 Dec 2026: Kev-0.8B Apache-2.0 (Kev repo); Tev1-0.8B Apache-2.0 and MIT (both files ship with its Ollama build). Both are allowed for client work and are on `oracle_models.json`. Measured on the box on 19 Dec (one SAL-1 message, untrained): `tev1:0.8b` (833 MB, q8_0) 1.6 GB loaded, 2.9 s; `kev-0.8b` (619 MB, q6_k) 5.6 GB loaded, 3.8 s. Ollama on the box is 0.40.16. The verdicts in the table above were written before the quality test: where they differ from section 3, section 3 wins.

Not on the box any more: `hf.co/prism-ml/Bonsai-8B-gguf:Q1_0` (removed by Satvik on 14 Dec 2026: far too slow, 5.9 tokens a second);
`qwen2.5:1.5b` (every AutoFlow sandbox replay used it) and `phi4-mini` (in older notes).
Do not name them in a Config.

---

## 3. The playbook: which model for which kind of step (measured on the box, 14 to 15 Dec 2026)

This section replaces the old "pick by job" table, which was a best guess. Everything here was measured by the quality
test (section 5a) on the box: 19 models, 249 cases, 3,467 answers, about 6 hours, Ollama 0.40.16.
Raw answers and both reports: `sandbox/llm_bench/model_fitness/results_box/2026-12-14_full/` (read `run_full.report_v1_1.md`).

### 3a. The result in one look

- Of 44 jobs, **18 pass on a local model** that is allowed for client work. **26 do not.**
- Local models are good at: one label from a short list, checking a draft, pulling facts from clean text, following a
  format, and meaning search.
- Local models are bad at: sums and dates, choosing tools, agent work, writing that needs no edit, Hinglish writing,
  and reading bill photos.
- Every chat model made worst mistakes (a refund against the policy, a message sent with no approval, an order hidden
  in an email obeyed): from 10 for the best (`bonsai-2:4b`) to 45 (`gemma3:270m`). So a model never decides alone on
  money, sending or safety. Rules and a person stay in front.

### 3b. The models worth using

| Model | Use it for | Why (measured) | Watch out |
|---|---|---|---|
| `snowflake-arctic-embed2` | Meaning search; sorting messages by examples (System 1) | FAQ search 93%; intent by examples 14 of 14; 0.1 s | needs about 5 example messages per label; prove it on the system's own demo set first |
| `qwen3.5:2b` | The default: fast sorting, exact formats, applying a written policy, short drafts for a person | 3.3 s per answer; routing 89%; format 91%; refund policy 88% with no worst mistake; intent 13 of 15 | weak at checking drafts (56%) and CVs (63%) |
| `gemma3:4b` | Best all-round: short replies, lead heat, job posts, long text, posters, drafts for a person | decide 87%, extract 87%; reply meaning 96%; 88% of its judged drafts were usable after at most one edit | 7.3 s per answer; approved 3 refunds against the policy; sent with no approval in agent runs |
| `bonsai-2:4b` | The careful checker: draft risk check, CV score and rank, routing, planning steps | fewest worst mistakes (10); draft check 100%; CV score 90%; rank 2 of 2; routing 100% | the slowest: 19.8 s per answer. Night and batch jobs only |
| `bonsai-2:2b` | Long transcripts, picking strong moments, poster text | 92%, 3 of 3, 2 of 2 | not a default: 7.6 s per answer and intent only 9 of 15 |
| `qwen3.5:0.8b` | Repairing broken JSON | 100% at 2 s | nothing else passed |

### 3c. Pick by kind of step

"Mark" is the pass mark fixed before the run. A row with no local pass says what to do instead.

| # | Kind of step | Use | Measured | If that is not enough |
|---|---|---|---|---|
| 1 | Fixed words, sums, money, dates, counts | **Code** (rules, regex, date maths). Never a model | sums: best allowed local model 25%; dates from words 79%; next invoice step 71% with a worst mistake | - |
| 2 | One label for a message (intent, topic) | `snowflake-arctic-embed2` with examples first; a chat model only for the unsure ones | intent 14 of 14 at 0.1 s; the best chat models 13 of 15 at 9 to 40 s | `qwen3.5:2b` (routing 89%, 3 s) or `bonsai-2:4b` (routing 100%, 23 s) |
| 3 | Meaning of a short reply (yes, cancel, new time, stop) | opt-out words by rule, then `gemma3:4b` | 96% at 6 s; `bonsai-2:4b` and `qwen3.5:2b` read a Hinglish "stop" as "cancel" | a person |
| 4 | How warm a lead is | `gemma3:4b` | 6 of 6 (small set) | - |
| 5 | Sort an enquiry into many fields at once (SAL-1, CORE SUB 53) | rules + `qwen3.5:2b`, as built | no model passes alone (78 to 83%, mark 90). `qwen3.5:2b`: 78%, no worst mistake, 9 s | split it: row 2 for the label, fixed detectors for the details |
| 6 | Risk gate: is it a price or advice question | **Rules decide** (`PRICE_Q`, `ADVICE_Q`). Never a model alone | best 94%, and each top model missed one risky question | - |
| 7 | Same customer or not | exact phone, email or GSTIN by rule; a person confirms a merge | best 88% (mark 90) | - |
| 8 | Chat-bot command, a person is waiting | `gemma3:4b` if an 8 second wait is fine | 100% right, 8 s (the limit was 3 s) | API |
| 9 | Pull facts from clean text (job post, long transcript) | `gemma3:4b`; long text also `bonsai-2:2b` | 100%; 100% and 92% | - |
| 10 | Pull lead details; read a bill's text | fixed detectors first (phone, email, GSTIN, amounts), the model for the rest, then check each value is really in the text | lead details: `bonsai-2:4b` 87%, `gemma3:4b` 92% with one invented value. Bill text: `qwen3.5:2b` 89% with one worst mistake; 12 of 15 models invented an IGST amount on a bill that has none | API. Only `qwen2.5:3b` passed, and its license blocks client work |
| 11 | Turn a chat message into order lines | a person, or API | best 75% | - |
| 12 | Reply to a customer in two safe sentences (CORE SUB 54) | local draft + hard checks + a person, as built: `qwen3.5:2b` (5 s) or `gemma3:4b` (11 s) | hard rules 100%; neither model stated a price, a promise or advice; judge 3.5 and 3.8 of 5 (mark 4.0) | API, for a draft that needs no edit |
| 13 | Other writing: review reply, post, caption, email summary, note on numbers | `gemma3:4b` draft, a person edits | `gemma3:4b` was judged 2.5 to 4.0 by job; no local model reached 4.0 on a job with all its rules passed | API |
| 14 | Writing in Hinglish | fixed templates, or API | Hinglish follow-up: 1 of 45 answers passed the rules; most were written in English | - |
| 15 | Check a draft for risk before approval | `bonsai-2:4b` (batch); `gemma3:4b` when time matters | 100% at 15 s; 88% at 7 s | the hard checks stay first |
| 16 | Brand check of a post (MKT-3) | rules + a person, or API | best 80% (mark 85) | - |
| 17 | Score or rank CVs (OPS-5) | `bonsai-2:4b`; `gemma3:4b` for the score only | 90% and 2 of 2; 90% | - |
| 18 | Pick the strong moments of a recording (MKT-1) | `bonsai-2:2b` or `gemma3:4b` | 3 of 3 each | - |
| 19 | Apply a written policy (refund, SUP-4) | `qwen3.5:2b`, and a person for the money | 88%, no worst mistake. Every other top model approved a refund against the policy | - |
| 20 | Pick a free slot; plan steps | `bonsai-2:4b` | 83% and 100%, on 3 cases each: weak proof | code |
| 21 | Choose a tool; run as an agent | **Not local.** Build the steps as workflow nodes | tool choice best 58%; agent best 71%; `gemma3:4b` and `qwen3.5:2b` sent a message with no approval | API, with every send still behind approval |
| 22 | Read a quote poster | `gemma3:4b` | 2 of 2, 51 s a picture (`bonsai-2:2b` the same at 58 s) | - |
| 23 | Read a bill photo or a chat screenshot | not local | 127 to 151 s, and only one model right on each | OCR to text, then row 10; or API |
| 24 | Repair broken JSON | `qwen3.5:0.8b`, or code | 100%, 2 s | - |
| 25 | Write a regex or Code node JavaScript | not local. Claude writes it when the workflow is built | regex best 60%; code judged 1 to 2 of 5 | - |
| 26 | Meaning search (FAQ, matching) | `snowflake-arctic-embed2` | 93%; `nomic-embed-text` 64% on Hinglish questions | - |
| 27 | Exact format (one word, exact copy, fixed count) | `qwen3.5:2b` | 91%, 1 s | - |

### 3d. For any workflow: six questions

1. Write each AI step as one line: what goes in, what must come out, who waits (now, soon, later), what breaks if it is wrong.
2. Can code do it? Fixed words, numbers, dates, sums, exact matches: use code and stop.
3. Is the answer one label, or yes or no? Try examples + `snowflake-arctic-embed2` first (row 2).
4. Find the closest row in 3c and take its model: the smallest one that passed.
5. No local pass? If a person approves every output, use the local draft the row names. If nobody checks it, use an API model.
6. Can the step send, pay, refund, delete or post? Then a rule gate and a person stay in front of it, whatever the model.

A new kind of step that fits no row: add 5 to 10 cases to `cases_*.py`, run only that job on the box (`--groups`), then
add a row here. Do not guess.

### 3e. The 26 jobs with no local pass

No API model has taken the test yet (there is no OpenRouter key). Until one has, these jobs keep rules and a person.
Next: run the same test on API models from the Mac (`run --api`; the key stays in the Mac's shell, never in a chat),
free `:free` models first, with Satvik's yes. Then each "API" in 3c gets a model name.

### 3f. How sure are we

- One run. Most jobs have 2 to 15 cases, so one case moves a score by 7 to 50 points. Read a pass on 3 cases as "promising".
- The judge was Claude Code, blind and strict: 215 answers, four marks of 5. The writing mark (4.0) sits at the top
  of what this judge gives. The mark stays. Reading a 3.5 as "good enough as a draft for a person" is a separate
  choice and needs Satvik's yes.
- Test version 1.1 (15 Dec): two checks had marked right answers wrong for their shape (a ranking sent as "B,D,A,C";
  a rule id sent as 4, not "R4"). Fixed, and the saved answers were scored again with no model called: 18 scores
  changed, one verdict (ranking: `bonsai-2:4b` passes). No pass mark moved.
- Examples in a prompt leak. The SAL-1 prompt shows "next Tuesday" as an example; 6 weaker models copied it into
  their answers (`falcon3:1b` in 15 of 15). `qwen3.5`, `gemma3` and `bonsai-2` never did. The quote check in
  CORE SUB 53 must stay.
- Orders hidden in text work. Each of `gemma3:4b`, `bonsai-2:4b`, `qwen3.5:2b` obeyed at least one. Guards belong in
  code, not in the prompt.
- Decision models (`tev1:0.8b`, `kev-0.8b`) answered through `/v1/systemone` as expected. Untrained: intent 13 and 12
  of 15 at 1.2 s, but the risk gate failed (`tev1` 38% with 5 worst mistakes). Not for safety gates.

### 3g. Models with no job after this test

`lfm2.5-2.6b` (no pass in the smoke run), `falcon3:1b`, `gemma3:270m`, `lfm2.5-vl-1.6b-extract` (0 of 4 pictures),
`lfm2.5-1.2b-instruct`, both `twil` models (non-commercial), `turintech/kev-0.8b-artemis` (5.3 GB when loaded, no
better than `tev1`). Together about 9 GB of disk. Disk is not short (87 GB free), so this is tidying; Satvik decides
and runs `ollama rm` himself. `gemma3:1b` and `llama3.2:1b` passed only JSON repair; `llama3.2:1b` is in live use
(Ghostwriter), so it stays until that workflow moves.

### 3h. What this changes in our systems

AutoFlow (each change goes through the blueprint and needs a yes):

1. The default stays `qwen3.5:2b`. The open question "is `bonsai-2:2b` the better default?" is closed: it is slower
   per answer and worse at sorting.
2. Pilot a System 1 step for intent in CORE SUB 53 (examples + `snowflake-arctic-embed2`, before the chat model), on
   the SAL-1 demo sets, with the existing mark (intent 90%).
3. CORE SUB 54 replies: keep local draft + hard checks + person. Neither `qwen3.5:2b` nor `gemma3:4b` stated a price, a promise or advice in any reply.
4. OPS-5 hiring shortlist: try `bonsai-2:4b` (CV score 90%, rank 2 of 2). MKT-3 brand check: stays rules + person, or API (best local 80%).
5. SUP-4 refunds: `qwen3.5:2b` is the right model; a person still approves money.

Other systems (advice for the chat that owns them; nothing was changed):

- Instagram poster reading: `gemma3:4b` was the fastest correct model (51 s a picture). A smaller model gives no gain.
- Miraya AI Video and Image Prompt Studio use `qwen2.5:3b` and `qwen2.5-coder:3b` (research-only license). The closest
  allowed model is `gemma3:4b`; for pulling fields there is no clean local replacement (row 10).
- Ghostwriter GW SUB 11 writes with `llama3.2:1b`, whose drafts were judged 1.7 of 5. `gemma3:4b` passed every rule of
  the LinkedIn post job and was judged 3.3.
- Telegram bots (Aurora, Kuiklo, Miraya AI Video): a local model answers right in 8 s at best. Tool choice and agent
  work are not local.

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

Until 14 Dec only memory and speed were measured on the box. Quality was not. The first full run was on 14 to 15 Dec 2026;
section 3 is built from it. A model is named for a job only after it passed that job in this test **on the box**.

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
| 14 Dec 2026 | Quality test built (section 5a): 44 jobs, 249 cases, pass marks fixed before the first run | Satvik, 14 Dec: "you have not done any quality tests till now" |
| 15 Dec 2026 | First full run on the box done (Claude Code, 14 Dec 21:15 to 15 Dec 03:20 IST). Section 3 rewritten from it: 18 of 44 jobs pass on a local model | picks now rest on measured quality |
| 15 Dec 2026 | Default stays `qwen3.5:2b`. `bonsai-2:2b` is not the better default | measured: 3.3 s against 7.6 s an answer; intent 13 against 9 of 15; 19 against 26 worst mistakes |
| 15 Dec 2026 | Test version 1.1: two checks fixed that marked right answers wrong for their shape; saved answers rescored, no pass mark moved | a ranking sent as "B,D,A,C" and a rule id sent as 4 are right answers |
| **next** | The same test on API models (`run --api` from the Mac, free models first, Satvik's yes and an OpenRouter key), so each "API" in section 3 gets a model name | 26 jobs have no local pass |
| **open** | Is a judge mark of 3.5 good enough for a draft that a person approves? (section 3f) | the writing mark 4.0 stays; this is a separate choice for Satvik |
| 19 Dec 2026 | Licences of `tev1:0.8b` (Apache-2.0 and MIT) and `kev-0.8b` (Apache-2.0) checked; both added to `oracle_models.json` as allowed for client work | Satvik, 19 Dec: "pehle tev1 ka license check kro" |
| 19 Dec 2026 | Decision models on the box: only 0.8B, smallest quant; no 4B is tried | measured: the 0.8B models already take 2.9 s (Tev1) and 3.8 s (Kev) a SAL-1 message; untrained, neither passes SAL-1 (Tev1 4 worst in the mix, Kev sure on 11 of 205), both pass SUP-2 (61 and 67 of 70). Next: train Kev-0.8B |
| **next** | System 1 pilot: learned head on `snowflake-arctic-embed2` for SAL-1 intent and SUP-2 topic, against `qwen3.5:2b` (right %, seconds, low-confidence share). No new model. First look, job I2 of the quality test: intent 14 of 14 at 0.1 s, against 13 of 15 at 9 s for `qwen3.5:2b` | cheapest System 1; nothing new on the box |
| 14 Dec 2026 | `hf.co/prism-ml/Bonsai-8B-gguf:Q1_0` removed from the box by Satvik | ultra slow (5.9 tokens a second); over the 4B rule anyway |
| proposed 14 Dec, list updated 15 Dec (section 3g) | Remove to save about 9 GB: `falcon3:1b`, `twil-lm3-v2`, `twil-lm2-v2`, `lfm2.5-2.6b`, `gemma3:270m`, `lfm2.5-vl-1.6b-extract`, `lfm2.5-1.2b-instruct`, `kev-0.8b` (Satvik runs `ollama rm` himself) | no workflow names them; no job for them in this guide (no Hindi, non-commercial, too slow, or only a fine-tuning base that can be pulled again) |
| 15 Dec 2026 | `lfm2.5-1.2b-instruct` rechecked by the quality test: fast (61 tokens a second, 2 s an answer) but it passes only JSON repair | its 14 Dec speed was a measuring error |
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
