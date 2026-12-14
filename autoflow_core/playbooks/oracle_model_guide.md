# Oracle box: model selection guide

Version 1, 14 Dec 2026. Read this before you choose a model for any workflow that runs on the Oracle box
(n8n.linkright.in). Update it when the box's `ollama list` changes, or when a test on the box gives new numbers.

Copies: repo `autoflow_core/playbooks/oracle_model_guide.md` and Claude project "n8n_automations" `claude/oracle_model_guide.md`.
Box list as data (used by the build test): `autoflow_blueprint/blueprint/guards/oracle_models.json`.

---

## 1. The rules

1. **Needle before sword.** Use the smallest thing that passes the test. Go up one step only after the step below
   failed a test with a pass mark fixed before the run. The steps:

   | Step | What | Use it for |
   |---|---|---|
   | 0 | No model: rules, word lists, regex, lookups, templates, code | Anything with fixed words or numbers: opt-out, dates, totals, GSTIN check, "paid", fixed replies |
   | 1 | Tiny or 1B model | One label from a short list, pull a few fields, English only |
   | 2 | 2B model (the AutoFlow default) | Labels, fields to JSON, short drafts, Hindi and Hinglish |
   | 3 | 4B model (slow) | Judging tone or quality, long text, harder drafts. Background jobs only |
   | 4 | API model with a key | Anything a 7B or bigger model is needed for |

2. **Size (Satvik, 13 Dec 2026).** A 7B model does not run properly on the box: never use it. 4B runs slowly but works.
   1B to 2B is best. 4B is the biggest local model ever used. Count parameters, not file size: a 1-bit 8B model is still 8B.
3. **No new model on the box** (Satvik, 11 Dec 2026). Choose only from section 2.
4. **License.** Miraya sells this work, so it is commercial use. Use only models marked "Yes" for client work in
   section 2. (This is a plain reading of each license, not legal advice. Ask Satvik if a case is unclear.)
5. **Exact name.** The model name in a Config must match `ollama list` exactly. The build test checks it.
6. **Thinking off.** Ollama turns thinking on by default for models that can think (qwen3.5, bonsai-2). Then a call
   is slow, and the answer can come back empty. Send `reasoning_effort: "none"` (the AutoFlow default) unless the job
   needs step-by-step thinking and was measured that way.
7. **Never a model for maths or money.** Totals, tax, dates and counts are done in code.
8. **One call at a time.** The box is CPU only. Do not send calls in parallel (house rules 20 and 67). Prefer one
   model per workflow run: switching models makes Ollama load the new one first.
9. **The box runs a live business.** No Ollama restart, no setting change, no new model without Satvik's "haan".
   Avoid 09:25 to 09:40 IST.

---

## 2. What is on the box (`ollama list`, 14 Dec 2026)

Box: Oracle Ampere, ARM64, 4 cores, 24 GB memory, no graphics card. About 16.5 GB was free when the October test began.

| Model name on the box | What it is | Params | Disk | Text / image / thinks | Context | Hindi | Client work | Verdict |
|---|---|---|---|---|---|---|---|---|
| `gemma3:270m` | Google Gemma 3 270M | 0.27B | 291 MB | text | 32K | - | Yes (Gemma terms) | Only after fine-tuning on one narrow job. Not useful as it is |
| `qwen3.5:0.8b` | Alibaba Qwen3.5 0.8B | 0.8B | 1.3 GB | text, image, can think | 262K | yes (201 languages) | Yes (Apache 2.0) | Step 1 candidate: a router or a yes/no label. Measure first |
| `gemma3:1b` | Google Gemma 3 1B | 1B | 815 MB | text | 32K | **no, English only** | Yes (Gemma terms) | English-only short tasks |
| `llama3.2:1b` | Meta Llama 3.2 1B Instruct | 1.2B | 1.3 GB | text | 128K | yes (8 languages incl. Hindi) | Yes (Llama 3.2 license) | Backup 1B for Hindi text. Weak at reasoning |
| `falcon3:1b` | TII Falcon3 1B Instruct | 1B | 1.8 GB | text | 8K | **no** (EN, FR, ES, PT) | Yes (Falcon license 2.0) | No job here: others do the same better |
| `lfm2.5-1.2b-instruct:latest` | Liquid AI LFM2.5 1.2B Instruct | 1.2B | 730 MB | text | 32K | **no** (EN, AR, ZH, FR, DE, JA, KO, ES) | Yes while Miraya earns under USD 10M a year | **Fastest on the box.** English field pulling and formatting. Not for decisions or maths |
| `lfm2.5-vl-1.6b-extract:latest` | Liquid AI LFM2.5-VL 1.6B (vision) | 1.6B | 1.3 GB | **image** + text | 32K | no | Yes while under USD 10M | Only for pictures: bill photo, receipt, screenshot to text. Never for text-only jobs |
| `bonsai-2:2b` | PrismML Ternary Bonsai 2 2B (from Qwen3.5-2B) | 1.9B | 911 MB | text, image, can think | long | yes (Qwen3.5 base) | Yes (Apache 2.0) | Step 2 option with a third of the memory of `qwen3.5:2b`. Not measured yet |
| `qwen3.5:2b` | Alibaba Qwen3.5 2B | 2B | 2.7 GB | text, image, can think | 262K | yes (201 languages) | Yes (Apache 2.0) | **AutoFlow default.** Labels, JSON fields, short drafts, Hinglish, long text |
| `lfm2.5-2.6b:latest` | Liquid AI LFM2.5 2.6B (agent model) | 2.6B | 1.7 GB | text, **always thinks** | 128K | no | Yes while under USD 10M | Slow (about 30 s a call on the box). Background multi-step jobs only, after a 2B failed |
| `gemma3:4b` | Google Gemma 3 4B | 4B | 3.3 GB | text, image | 128K | yes (140+ languages) | Yes (Gemma terms) | **Step 3.** Tone, quality, rubric scoring, long documents. Background only |
| `bonsai-2:4b` | PrismML Ternary Bonsai 2 4B (from Qwen3.5-4B) | 4.2B | 1.6 GB | text, image, can think | long | yes | Yes (Apache 2.0) | Step 3 option with half the memory of `gemma3:4b`. Not measured yet |
| `nomic-embed-text:latest` | Nomic embedding model | 0.14B | 274 MB | makes 768 numbers per text | 8K | English-first | Yes (Apache 2.0) | Keep for the existing creator search (TUC 2.2a/2.2b). Never mix with another embedding model in one index |
| `snowflake-arctic-embed2:latest` | Snowflake Arctic Embed 2.0 | 0.57B | 1.2 GB | makes 1024 numbers per text | 8K | multilingual | Yes (Apache 2.0) | New search indexes with mixed-language text |
| `qwen2.5:3b` | Alibaba Qwen2.5 3B | 3.1B | 1.9 GB | text | 32K | yes | **No** (Qwen Research License: non-commercial) | Research and testing only |
| `qwen2.5-coder:3b` | Alibaba Qwen2.5 Coder 3B | 3.1B | 1.9 GB | text, code | 32K | yes | **No** (Qwen Research License) | Research and testing only |
| `twil-lm3-v2:latest` | webAI TwIL-LM3 (from SmolLM3-3B), formal logic | 3B | 1.9 GB | text | long | no | **No** (webAI Non-Commercial License) | Logic puzzles only. Not for AutoFlow |
| `twil-lm2-v2:latest` | webAI TwIL-LM family, formal logic | about 1.7B | 1.1 GB | text | - | no | **No** (webAI Non-Commercial License) | Not for AutoFlow |
| `hf.co/prism-ml/Bonsai-8B-gguf:Q1_0` | PrismML 1-bit Bonsai 8B (from Qwen3-8B) | **8B** | 1.2 GB | text | - | yes | Licence yes, **size rule no** | Over the 4B rule, even though the file is small. Only if Satvik makes a written exception |

Not on the box any more (in older notes): `qwen2.5:1.5b` (every AutoFlow sandbox replay used it), `phi4-mini`.
Do not name them in a Config.

---

## 3. Pick by job

| Job | Step 0 first | Then | If that fails the test | Never |
|---|---|---|---|---|
| Opt-out, "stop", paid / not paid, fixed keywords | word list or regex | `qwen3.5:0.8b` | `qwen3.5:2b` | a 4B model |
| One label from a short list (intent, topic, urgency) | word lists decide when they can | `qwen3.5:2b` (`lfm2.5-1.2b-instruct` if the text is surely English) | `gemma3:4b` | `qwen2.5:3b` (license) |
| Pull fields from a message, form or email into JSON | fixed detectors for dates, phones, emails, amounts | `qwen3.5:2b`; English only and high volume: `lfm2.5-1.2b-instruct` | `gemma3:4b` | a model for sums or tax |
| Read a picture (bill, receipt, screenshot) | OCR text, then the text rules | `lfm2.5-vl-1.6b-extract` | `qwen3.5:2b` or `gemma3:4b` with the image | `gemma3:1b` (no images) |
| Short reply draft a person reviews (2 to 5 lines) | owner's template | `qwen3.5:2b` | `gemma3:4b` | sending without a person (house rule) |
| Summary of a long text or a call transcript | - | `qwen3.5:2b` (262K context) | `gemma3:4b` | `gemma3:1b`, `falcon3:1b` (short context) |
| Judge tone, brand fit or a rubric (MKT-3, OPS-5) | rules decide, the model only suggests | `gemma3:4b` or `bonsai-2:4b` (measure both on the same set) | API model, demo data first, with a yes | a 7B local model |
| Steps that depend on each other, planning, tools | write the steps as workflow nodes | - | API model | `lfm2.5-2.6b` with a person waiting (too slow) |
| Search by meaning, matching | exact match first | `snowflake-arctic-embed2` (new mixed-language index) or `nomic-embed-text` (existing creator index) | - | two embedding models in one index |

---

## 4. Speed and quality numbers we have

**On the box, October 2026** (118 tests, 12 kinds of task, `sandbox/llm_bench/bench/full_report.md`). The pass bar was
85% right, 90% steady, 95% right format and 8 s at most.

| Model | Right overall | Typical seconds a call | Tokens a second | Note |
|---|---|---|---|---|
| `qwen2.5-coder:3b` | 71.7% | 4.1 | 13.8 | not for client work (license) |
| `qwen2.5:3b` | 70.6% | 4.2 | 13.9 | not for client work (license) |
| `lfm2.5-1.2b-instruct` | 56.4% | 1.8 | 31.1 | fields 80.6%, labels 55.6%, multi-step 3.7% |
| `lfm2.5-vl-1.6b-extract` | 24.3% | 2.2 | 32.7 | text jobs poor; summaries 89.3% |

For most kinds of task no model on the box passed the bar; the report said "escalate to cloud" for them. That is why
rules come first and the model only fills gaps.

**On the box, August 2026** (a smaller, different test set; use for trend only):
`lfm2.5-2.6b` 93.3% at 30.4 s; `gemma3:4b` 88.2% at 8.6 s (9.3 per second); `qwen2.5:3b` 86.9% at 4.1 s;
`lfm2.5-1.2b-instruct` 80.9% at 1.6 s.

**AutoFlow sandbox, 10 Dec 2026** (SAL-1 desk, 40 messages, 2 cores): qwen2.5 1.5b got intent 87.5% at 12.3 s a call;
qwen2.5 3b got 80.0% at 18.8 s. The bigger model was slower and not better. The fix was in the word lists.

**Published numbers** (makers' own tests, not on the box; IFEval = following instructions, MMLU-Pro = knowledge):

| Model | IFEval | MMLU-Pro | Note |
|---|---|---|---|
| LFM2.5-1.2B-Instruct | 86.2 | 44.4 | tool calls (BFCLv3) 49.1 |
| Qwen3.5-2B, thinking off | 61.2 | 55.3 | |
| Qwen3.5-0.8B, thinking off | 52.1 | 29.7 | |
| Gemma 3 1B | 63.3 | 14.7 | |
| Gemma 3 4B | - | 43.6 | multilingual (Global-MMLU-Lite) 54.5 vs 34.2 for 1B |
| Llama 3.2 1B | 52.4 | - | Hindi MMLU 33.5 |
| Falcon3 1B | 54.9 | 18.5 | |

Not measured on the box yet: `qwen3.5:2b`, `qwen3.5:0.8b`, `bonsai-2:2b`, `bonsai-2:4b`, `gemma3:1b`, `llama3.2:1b`,
`falcon3:1b`. The first AutoFlow dry run on the box is the first measure of `qwen3.5:2b` (record seconds per call and the
score against the agreed pass mark).

---

## 5. How to move a job up one step

1. Write the pass mark first (house rule 16). Use the job's golden set or replay.
2. Run the smaller model. Passed: stop, keep it.
3. Failed: say why (which items, which field). Try the cheap fixes first: word lists, a clearer prompt, a rule.
4. Still failing: run the next step on the **same** set, one call at a time, at a quiet hour. Record right %, seconds
   per call, and empty or broken answers.
5. Write the result in section 7 with the date. Change the Config `ai.model` for that system only, through the blueprint.

To compare two models of the same size (for example `gemma3:4b` and `bonsai-2:4b`), use the same set and pick the
faster one when both pass.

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
| open | OPS-5 and MKT-3: rules decide (recommended), or `gemma3:4b` / `bonsai-2:4b` measured, or an API model | TUC sheet decisions 8 and 9, Satvik decides |
| open | Measure `bonsai-2:2b` against `qwen3.5:2b` on the SAL-1 set | same base, a third of the memory |

---

## Sources

- Box list: Satvik's `ollama list`, 14 Dec 2026. Box tests: `sandbox/llm_bench/bench/full_report.md` (Oct 2026) and
  `results/baseline_20250807.json` (Aug 2026). AutoFlow replays: `autoflow_blueprint/STATUS.md`.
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
