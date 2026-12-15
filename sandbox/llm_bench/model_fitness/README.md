# Model fitness test

One question: **for each real job in our n8n workflows, which is the smallest local model that is good enough and
fast enough, and which jobs need an API model?**

It tests quality (249 cases from real workflow prompts), speed, memory and license in one go.
It replaces `ollama_mem_check.py` (memory and speed only), which is now the `mem` command of the same script.

| File | What it is |
|---|---|
| `TEST_PROMPTS.md` | Every prompt and test case, grouped by use case, in plain words. Read this first |
| `ollama_model_test.py` | The runner. Python 3, nothing to install. Commands: `selftest`, `mem`, `run`, `rescore`, `pack`, `judge`, `report`, `bundle` |
| `tests.json` | What the runner reads: cases, pass marks, speed limits, test pictures. Built, never edited by hand |
| `cases_a.py`, `cases_b.py`, `cases_c.py` | The test cases. Edit these to add or change a case |
| `build_tests.py` | Builds `tests.json`, `images/` and `TEST_PROMPTS.md`. The pass marks live here |
| `RUN_PROMPT.md` | The prompt for Claude Code: run on the box, judge blind, build the report |
| `mock_ollama.py` | A pretend Ollama, to test the runner itself with no real model |

## The loop

1. `python3 ollama_model_test.py selftest` : proves the scoring rules (every good answer passes, every planted wrong answer is caught).
2. `run` on the box : one model at a time, one call at a time. Results go to `results/run_*.jsonl`. Safe to stop and continue.
   After a test is fixed, `rescore` gives saved answers new scores without calling any model again.
3. `pack` : a blind pack of the written answers that passed the hard rules. A judge (Claude Code, or an API model with `judge`) gives each a mark from 1 to 5.
4. `report` : one page: which model for which job, the skills table, speed and memory, the worst mistakes, what changed since last time.
5. `bundle` : one zip of the reports, the answers, the judge marks and the logs. Satvik uploads it to the AutoFlow chat, which turns it into the model playbook (the model guide, section 3).

Run sizes: `--profile smoke` (1 case per job), `core` (starred cases), `full` (all). Narrow it with `--models`, `--groups A1,C1` or `--caps DECIDE,WRITE`.

## Rules

- Pass marks and speed limits were fixed on 14 Dec 2026, before the first run. They do not move after a run.
- A wrong test is fixed in `cases_*.py`, with a line in the change log below. Never edit a results file.
- To add a case: add it in `cases_*.py`, run `build_tests.py`, run `selftest`. A written case needs an `ideal` answer.
- API models can take the same test: `RUN_API_KEY=... python3 ollama_model_test.py run --api --models <name>`. The key stays in the environment of that one command. It costs credits, so it needs Satvik's yes.
- The decision-model path (`/v1/systemone`) was written from the docs and tested on the pretend Ollama only. The first run on a real decision model is its first real check.

## The kit

`model_fitness_kit.zip` is this folder without the case files and the builder: all a run needs. Give it to Claude Code on the Mac with `RUN_PROMPT.md` as the instruction. Build it again after any change here, so the kit and the repo never differ.

## Change log

- 14 Dec 2026, v1.0: first version. 44 use cases, 249 cases. Checked three ways: the self-test, a full run on the pretend Ollama, and a run on a real 1.5B model in the workspace (111 answers read one by one). The real run found four test problems, all fixed before release: the plan test read step names as the wrong letters; plain English passed the Hinglish follow-up test; the enquiry-reply test let through "we can arrange an appointment after 6 am tomorrow" (no date, time or offer words were banned); the review-reply test let through "call us to discuss a refund". Each real wrong answer is now a planted case in the self-test. Lesson: the hard rules catch what they name and nothing else, so the judge step is not optional for writing.
- 14 Dec 2026, v1.1: the run prompt now works from a zip kit as well as from the repo; it runs smoke first, then the full run for the final report (models with no pass in smoke are left out, a rule fixed before the results). New `bundle` command makes the zip that goes back to the chat. A decision-only model that refuses plain text is now loaded through `/v1/systemone` instead of being skipped.
- 14 Dec 2026, v1.2: a read-only look at 72 hours of runs on the server showed when Ollama is busy: the Instagram poster system uses it every day from 19:30 IST until about 22:00 IST (INSTA-5 at 19:30, INSTA-1 at 20:00, INSTA-3 at 20:45; the block ended at 21:19, 21:59 and 20:58), and nothing used it between 22:00 and 08:00. So the run prompt now says: start at 22:15 IST or later. The runner also yields by itself: before each case it waits (`--yield-min`, 20 minutes) while a model it did not load is in use.
- 15 Dec 2026, test v1.1: the first full run on the box is in `results_box/2026-12-14_full/` (19 models, 3,467 answers, 6 hours). Reading the answers showed two checks that marked right answers wrong for their shape: a ranking sent as a string ("B,D,A,C" or "BDAC") where a list was expected, and a rule id sent as 4 or "rule 4" where "R4" was expected. Both are fixed in the scorer, and four right-shaped answers plus two wrong ones are planted in the self-test (250 checks). The saved answers were rescored with no model called: 18 scores changed, one verdict (D2B ranking, `bonsai-2:4b`, now a pass). No pass mark moved. Known limit, left as it is: the judge almost never gives a 5, so the writing mark (4.0) sits at the top of its range; the model guide, section 3f, says how to read that. The model playbook built from this run is section 3 of `autoflow_core/playbooks/oracle_model_guide.md`.
