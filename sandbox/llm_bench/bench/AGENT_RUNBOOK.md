# Model Benchmark v2 - Agent Runbook

This folder benchmarks every local Ollama model on 118 configurable tests across 12 capability categories and 7 work domains, fully offline, and produces a report that says which model is QUALIFIED for which task. It runs either from the command line (`bench.py all`) or as an n8n workflow (`n8n_workflow.json`) that calls the same script stage by stage.

Written for an agent with shell access on the Ollama box. Every step is a command; every decision rule is stated. Nothing here needs a cloud API.

## 0. Files in this package

| File | Purpose | Edit it? |
| --- | --- | --- |
| `bench.py` | Runner: validate, preflight, run, score, report. Python 3.8+, standard library only. | Only to change thresholds (`QUALIFY`) or `JSON_FORCED_CATEGORIES`. |
| `tests.json` | The 118 tests. One object per test. | Yes. This is the config surface. |
| `make_tests.py` | Generates `tests.json` from Python literals. Easier to edit than raw JSON. | Yes, then run it. |
| `models.txt` | One model per line. Second word = `embed` or `vision` when not a plain chat model. | Yes, when models change. |
| `n8n_workflow.json` | Import into n8n. Orchestrates preflight -> run -> cool-down per model, then report. | Only `bench_dir` in the Config node. |
| `results/baseline_20250807.json` | The Aug 7-8 numbers, for trend comparison only. | No. |
| `results/<run_id>.jsonl` | One line per call. Created by runs. | No. |
| `results/<run_id>.header.json` | Hardware, versions, model digests for that run. | No. |
| `report/<run_id>.md`, `.json` | The deliverable. Tables 1-6. | No. |
| `mock_ollama.py` | Fake Ollama for testing the runner without models. Not needed on the server. | No. |

## 1. Get the package onto the server

The package is a single zip (`bench_v2.zip`). Pick whichever path is available; none of them needs anything installed beyond `unzip`.

Option A - laptop has SSH to the server:

```bash
# on the laptop, from the folder where bench_v2.zip was downloaded
scp bench_v2.zip USER@SERVER:~/
# then on the server
cd ~ && unzip -o bench_v2.zip && cd bench
```

Option B - via Google Drive (upload the zip, right-click -> Share -> Anyone with the link, copy the link; the long id between `/d/` and `/view` is FILE_ID):

```bash
cd ~ && curl -L -o bench_v2.zip "https://drive.google.com/uc?export=download&id=FILE_ID"
unzip -o bench_v2.zip && cd bench
```

Option C - the server agent recreates the files: paste each file's contents from this package into the same path under `~/bench/`. Order does not matter. Run `python3 make_tests.py` afterwards to regenerate `tests.json` from `make_tests.py` if only one of the two was pasted.

Then, whichever option:

```bash
cd ~/bench
python3 --version            # need 3.8+
ls                           # bench.py  tests.json  make_tests.py  models.txt  n8n_workflow.json  results/  report/
python3 bench.py validate    # must end with OK
```

`validate` refuses to run on a malformed test and prints which one. Fix it before anything else.

## 2. Make models.txt match what is installed

```bash
ollama list
```

Every line in `models.txt` must be a name from that list (tags included, e.g. `qwen2.5:3b`). Embedding models carry the word `embed` after the name, the vision model `vision`. Models marked `embed` only get the `embedding_similarity` tests; everything else gets the other 11 categories.

## 3. Isolation settings (do once)

The bench must be the only thing talking to Ollama while it runs. Set these for the Ollama service and restart it:

```bash
# systemd install: sudo systemctl edit ollama   and add under [Service]
Environment="OLLAMA_NUM_PARALLEL=1"
Environment="OLLAMA_MAX_LOADED_MODELS=1"
Environment="OLLAMA_KEEP_ALIVE=30m"
# then
sudo systemctl daemon-reload && sudo systemctl restart ollama
```

For n8n, make sure only one execution runs at a time during the bench (`N8N_CONCURRENCY_PRODUCTION_LIMIT=1` in n8n's environment, or simply do not trigger other workflows while it runs). Pause any cron-style workflows that call Ollama for the duration.

The runner also enforces isolation at runtime: before each model it checks `ollama ps` (nothing else resident), 1-minute load average below 1.0, and free RAM above model size + 2 GB. It waits 60 s and rechecks up to 5 times, then skips that model rather than producing noisy numbers.

## 4. Smoke run from the command line (about 45 min)

```bash
cd ~/bench
python3 bench.py all --run-id smoke --profile quick --cooldown 30
```

`quick` = 3 tests per category, no consistency repeats. Watch the console: each model prints `warm-up`, then a progress line every 10 calls. When it ends, read:

```bash
cat report/smoke.md
```

Check in this order:

1. Table 1: every model has a row. `ERR` should be 0. If a model shows all-ERR, run one call by hand: `curl localhost:11434/api/chat -d '{"model":"NAME","messages":[{"role":"user","content":"hi"}],"stream":false}'` and read the error.
2. `lfm2.5-vl-1.6b-extract`: if its row is all `ERR` or all `FORMAT_FAIL`, it does not take text-only chat. Mark it `vision` in `models.txt` (already done) and leave it out of conclusions; image tests are a later addition.
3. Table 6: any test failed by 5+ models is probably a bad gold answer. Fix it in `make_tests.py`, regenerate, rerun quick.

The smoke run exists only to catch setup problems. Its scores are from 3 tests per category and should not be used to choose models.

## 5. Full run (5-6 hours)

Either from the CLI:

```bash
cd ~/bench
nohup python3 bench.py all --profile full > results/run.log 2>&1 &
tail -f results/run.log
```

Or from n8n (preferred once the smoke run is clean, because the execution is visible in the n8n UI and can be scheduled):

1. n8n UI -> Workflows -> Import from File -> `n8n_workflow.json`.
2. Open the **Config** node. Set `bench_dir` to the absolute path of this folder (e.g. `/home/ubuntu/bench`). Leave `profile` = `full`.
3. Save, then **Execute workflow** from the Manual Trigger. The Loop node runs one model at a time: Preflight -> Run Model -> Cool-down (90 s) -> next model. After the last model, Build Report runs and the Summary node holds the 10-line summary.
4. The Weekly trigger (Sunday 01:00) is included but disabled until you activate the workflow. Activate only if you want it weekly.

n8n notes: the workflow uses the **Execute Command** node, which exists on self-hosted n8n (not n8n Cloud). The workflow `executionTimeout` is set to 8 hours; if your instance has a lower global `EXECUTIONS_TIMEOUT_MAX`, raise it or the run is killed mid-way. If n8n runs in Docker, the container needs `python3`, access to this folder (bind mount) and network access to the host's Ollama (`ollama_url` = `http://host.docker.internal:11434` or the host IP).

If the n8n import is problematic, the CLI path is identical in every result: n8n only orchestrates `bench.py` stages.

## 6. Read the report

`report/<run_id>.md` has six tables. Use them in this order:

1. **Table 2 - Category matrix.** Bold cells are QUALIFIED: accuracy >= 85%, consistency >= 90%, format compliance >= 95%, median latency <= 8 s. For each category, the bold cells are the models you may route that task to.
2. **Table 4 - Recommended routing.** Per category and per domain, the smallest-then-fastest QUALIFIED model. `NONE - escalate to cloud` means no local model clears the bar for that task; the best available is shown so you know how far off it is.
3. **Table 3 - Domain matrix.** Before routing a trading or career job, confirm the model is also bold in that domain column, not just in the category.
4. **Table 1 - Leaderboard.** Overall numbers. A model with high accuracy but a 30 s median is for batch jobs only.
5. **Table 5 - Regressions.** Cells that moved more than 5 points vs the previous run, and any model whose digest changed (a silent `ollama pull`). The Aug baseline is shown separately and is not like-for-like.
6. **Table 6 - Fail list.** Every call under 0.5. Rule: a test failed by 5+ models is a suspect test; a model failing across one category is a model problem; FORMAT_FAIL means the content may be right but the shape broke, which still breaks a workflow.

Selection rule in words: qualified on the category, qualified on the domain you will use it in, then smallest size, then fastest median.

## 7. Add or change tests

Edit `make_tests.py` (or `tests.json` directly), then:

```bash
python3 make_tests.py && python3 bench.py validate
```

Field reference (one object per test):

| Field | Required | Values |
| --- | --- | --- |
| `id` | yes | unique string, `<domain>_<short>_<nn>` |
| `category` | yes | classification, extraction, summarisation, data_transform, mini_task, multi_step_reasoning, decision, instruction_following, tool_call_shaping, long_context, html_parsing, embedding_similarity |
| `domain` | yes | career, linkedin, influencer, trading, automation, product, coding, generic |
| `prompt` | yes (not for cosine) | user message; `{{input}}` is replaced by `input` |
| `input` | no | payload text; for cosine tests an object `{anchor, positive, negative}` |
| `system` | no | system prompt |
| `expected` | yes | string, or object for `json_fields`; `{margin}` for cosine; ignored for keywords/regex (`""`) |
| `scoring` | yes | exact, enum, json_fields, keywords, regex, cosine (rubric is accepted but disabled offline) |
| `scoring_args` | per method | enum: `allowed` (list) · regex: `pattern`, `multiline_strip` · keywords: `must_have`, `must_not_have`, `synonyms`, `min_hit` · json_fields: `list_order_free`, `fuzzy` (0-1), `fuzzy_keys`, `extra_required_keys`, `require_confidence`, `alt_expected` (list of objects), `alt_score`, `strict_json` · exact: `multiline_strip`, `fuzzy` |
| `format` | no | json, single_line, enum. Checked before scoring; a miss scores 0 with status FORMAT_FAIL |
| `prompt_variants` | no | list of 3 paraphrased prompts; marks the test as a consistency test |
| `timeout_s` | no | default 90 |
| `weight` | no | default 1.0; 1.5 for tests that matter more |
| `num_predict` | no | max output tokens, default 256 |
| `model_filter` | no | list of model names; restricts the test to them |
| `tags` | no | free labels (`consistency`, `long_input`) |

Scoring facts the agent should know: numbers match within 1% or 0.011; strings are compared after trim/lowercase/punctuation strip; `None` in expected matches null, empty, or "not specified"-type answers; lists score the fraction of matched elements; `format: json` is forced through Ollama's JSON mode only for extraction, data_transform, tool_call_shaping, html_parsing, decision and multi_step_reasoning, never for instruction_following, and identically for every model.

## 8. Status codes in results/<run_id>.jsonl

| Status | Meaning | Counts in accuracy? |
| --- | --- | --- |
| OK | call returned, scored 0..1 | yes |
| FORMAT_FAIL | returned but failed its declared format; score 0 | yes |
| TIMEOUT | exceeded `timeout_s`; score 0 | yes |
| ERR | HTTP or parse error; infrastructure, not model quality | no (counted separately) |
| CTX_LIMIT | prompt too long for num_ctx 8192 | no |
| NO_JUDGE | rubric test with no judge configured | no |

## 9. Known limits

- Consistency is measured across 3 paraphrased prompts at temperature 0, not across repeated identical prompts (which would be deterministic and prove nothing). A model that is consistently wrong scores 100% consistency and 0% accuracy; both numbers are needed.
- 8-12 tests per category: one ambiguous gold answer moves a cell by 8-12 points. Review Table 6 for suspect tests before trusting a borderline QUALIFIED/not.
- The 8 s latency bar assumes the Aug CPU-only box. On different hardware, re-derive it as roughly 5x the fastest model's median.
- The vision model gets text-only tests in this version. If it needs image input, it will show as ERR/FORMAT_FAIL and should be excluded from conclusions.
- Test inputs are synthetic, shaped on real LinkedIn/JD/trading data. After the first full run, replace ~20% of inputs with anonymised real samples and rerun `quick` to check the numbers hold.
