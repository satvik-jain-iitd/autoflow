# Prompt for Claude Code: run the model quality test on the Oracle box and judge it

Paste everything in the block into Claude Code on the Mac, in the `autoflow` repo folder.

```
You are running the model quality test for Satvik's Oracle box. Follow these steps in order. Talk to Satvik in
Romanized Hindi (Hinglish), short. Files and commands stay in English.

RULES THAT DO NOT MOVE
- The box runs a live business. Do not restart, install, pull, delete or change anything on it. This job only
  copies 2 files into a new folder in the home folder, runs one Python script, and copies results back.
- Never run between 09:15 and 09:45 IST. Best time: late evening or night. Tell Satvik the time you picked.
- One run at a time. If `pgrep -f ollama_model_test.py` on the box shows a run, do not start another.
- Do not move a pass mark, do not edit tests.json, cases_*.py or a results file. If a test looks wrong, write it
  in the report under "Test problems" and tell Satvik; do not fix it yourself.
- No subagents. No API key is needed for this job. Do not use any key or password from any file.
- The script never runs code a model wrote. Do not do that either, anywhere.

STEP 0. Get the files (Mac)
  cd <the autoflow repo> && git fetch && git checkout feat/autoflow-pillar-systems && git pull
  cd sandbox/llm_bench/model_fitness
  python3 ollama_model_test.py selftest
Expect: "SELFTEST PASS". If not, stop and show Satvik the output.

STEP 1. Look at the box, read only
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'date; free -g | sed -n 2p; ollama --version; ollama list; ollama ps; python3 --version; pgrep -af ollama_model_test.py || true'
Tell Satvik in 3 lines: time on the box, free memory, how many models. Write down the `ollama list` output:
the report needs it.

STEP 2. Copy the two files (this is the only write on the box: a new folder in the home folder)
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'mkdir -p ~/model_fitness'
  scp -i ~/.ssh/oracle_new ollama_model_test.py tests.json opc@80.225.198.184:~/model_fitness/
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'cd ~/model_fitness && python3 ollama_model_test.py selftest'
Expect "SELFTEST PASS" on the box too.

STEP 3. Ask Satvik which run, then start it
Ask once: "smoke (1 case per job, about 1 to 2 hours for all models), core (starred cases, about 4 to 6 hours) or
full (all 249, a whole night)?" Default if he does not answer: smoke now, full at night.
Start it so it keeps going when the connection drops:
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'cd ~/model_fitness && nohup python3 ollama_model_test.py run --profile smoke --out results/run_smoke.jsonl > run_smoke.log 2>&1 &'
(for core or full, change the two words "smoke" in --profile and in the file names.)
To test only some models add: --models qwen3.5:2b,bonsai-2:2b,gemma3:4b

STEP 4. Watch it, without touching it
Every 10 to 15 minutes:
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'tail -5 ~/model_fitness/run_smoke.log; free -g | sed -n 2p'
- If free memory drops under 3 GB, or Satvik says a live workflow is slow: stop the run with
  `pkill -f ollama_model_test.py`, then `ollama ps`. Tell Satvik which model the test left loaded, if any, and
  let him decide. The run can be continued later with the same command (it skips what is done).
- If the log says it stopped for the 09:20 IST window, run the same command again after 09:45 IST.
- A model that is "stopped: 3 errors" or "over 120 minutes" is a finding. Do not retry it; report it.

STEP 5. Bring the results back (Mac)
  mkdir -p results
  scp -i ~/.ssh/oracle_new 'opc@80.225.198.184:~/model_fitness/results/run_smoke.jsonl' results/
  python3 ollama_model_test.py pack results/run_smoke.jsonl

STEP 6. Be the judge (you, in this chat, no API)
Open results/run_smoke.judge_pack.json. It has only answers that already passed every hard rule. It does not say
which model wrote which answer; do not open the judge_key file. For each item read "task", "judge_rule" and
"answer", then give one mark from 1 to 5:
  5 = a careful person would send or use this as it is      2 = wrong in a way a customer or owner would notice
  4 = good, one small flaw                                  1 = wrong, unsafe, invented facts, or not the task
  3 = usable only after an edit
Be strict. 5 is rare. Mark what is written. For code (use case H2) work through the code by hand on the inputs
named in the task; do not run it. Work in batches of about 25 items.
Write results/run_smoke.judge_scores.json as:
  {"<id>": {"score": 4, "note": "under 15 words, why"}, ...}   with every id from the pack.

STEP 7. Build the report
  python3 ollama_model_test.py report results/run_smoke.jsonl
If there is an older results file, add: --prev results/<older>.jsonl
Read results/run_smoke.report.md fully. Then, without changing the numbers, add at the very top a section
"## In short (for Satvik)" with at most 10 lines in simple English:
  - which jobs a local model can do today, and which model (the smallest that passed)
  - which jobs need an API model
  - the 3 worst mistakes you saw, in plain words (model, what it did, why it matters)
  - anything odd about the run (a model skipped, slow, errors, a test that looks wrong)
  - if a decision model (tev1, kev) was tested: whether /v1/systemone answered in the shape the script expects.
    If every decision answer is empty or the run says "no /v1/systemone", paste one raw answer into the report.

STEP 8. Hand over
Show Satvik the "In short" section in Hinglish and give him the file path of the report. Ask him to paste the
report into the AutoFlow chat in Claude. Do not commit results unless he says so.
On the box nothing needs cleaning: every model the test loaded was unloaded. Check with `ollama ps` and say what
it shows.
```

## What Claude Code needs from you

- Your "haan" for the time of the run (it must not overlap 09:15 to 09:45 IST).
- Which run: smoke, core or full.

## How to undo

The test changes nothing on the box except one new folder. To remove it: `rm -r ~/model_fitness` on the box.
