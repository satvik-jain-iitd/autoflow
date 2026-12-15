# Prompt for Claude Code: run the model quality test on the Oracle box, judge it, and send the report back

Two ways to start, same steps after that:

- **From the zip (`model_fitness_kit.zip`):** give the zip to Claude Code on the Mac and say:
  "Is zip ko unzip karo, uske andar RUN_PROMPT.md padho aur usko step by step follow karo."
- **From the repo:** paste the block below into Claude Code in the `autoflow` repo folder.

It must be Claude Code **on the Mac**: the SSH key for the box (`~/.ssh/oracle_new`) is only there.

```
You are running the model quality test for Satvik's Oracle box. Follow these steps in order. Talk to Satvik in
Romanized Hindi (Hinglish), short. Files and commands stay in English.

RULES THAT DO NOT MOVE
- The box runs a live business. Do not restart, install, pull, delete or change anything on it. This job only
  copies 2 files into a new folder in the home folder, runs one Python script, and copies results back.
- When to run (measured on the server, 11 to 14 Dec 2026): the Instagram poster system uses Ollama every day
  from 19:30 IST until about 22:00 IST (it ended at 21:19, 21:59 and 20:58). Nothing else used Ollama between
  22:00 and 08:00. The box restarts around 09:25 IST. So start a run at 22:15 IST or later, and only when
  `ollama ps` on the box shows no model loaded. Never start between 19:15 and 22:15 IST, or between 09:15 and
  09:45 IST. Tell Satvik the time you picked and wait for his "haan" before each run starts.
- The script also protects live work by itself: before each case it waits while a model it did not load is in
  use. A log line "waiting: another model is in use" is normal. Do not work around it.
- One run at a time. If `pgrep -f ollama_model_test.py` on the box shows a run, do not start another.
- Do not move a pass mark. Do not edit tests.json or a results file. If a test looks wrong, write it in the
  report under "Test problems" and tell Satvik; do not fix it yourself.
- If the script itself crashes (a Python error, not a model's wrong answer): stop and show Satvik the error.
  You may fix a crash in ollama_model_test.py only when the fix does not touch scoring, pass marks or cases.
  Then run `selftest` again, and list every line you changed in the report under "Script changes".
- No subagents. No API key is needed for this job. Do not use any key or password from any file.
- The script never runs code a model wrote. Do not do that either, anywhere.

STEP 0. Get the files and prove the kit works (Mac, no box yet)
  From the zip:  unzip it, then `cd` into the folder that holds ollama_model_test.py and tests.json.
  From the repo: cd <the autoflow repo> && git fetch && git checkout feat/autoflow-pillar-systems && git pull
                 cd sandbox/llm_bench/model_fitness
  python3 ollama_model_test.py selftest
Expect "SELFTEST PASS". If not, stop and show Satvik the output.
Then one pretend run, which calls no real model and takes under a minute:
  python3 mock_ollama.py 11999 > /tmp/mock_ollama.log 2>&1 & echo $! > /tmp/mock_ollama.pid; sleep 1
  OLLAMA_HOST_URL=http://127.0.0.1:11999 python3 ollama_model_test.py run --profile smoke --out /tmp/mock_run.jsonl
  python3 ollama_model_test.py report /tmp/mock_run.jsonl
  kill $(cat /tmp/mock_ollama.pid)
Expect a report file and no Python error. This shows you what a run and a report look like.
(The script refuses to start between 09:15 and 09:45 IST, even for the pretend run. That is on purpose.)

STEP 1. Look at the box, read only, and save what you see
  mkdir -p results
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'date; nproc; free -g | sed -n 2p; df -h ~ | tail -1; ollama --version; ollama list; ollama ps; python3 --version; pgrep -af ollama_model_test.py || true' | tee results/box_facts.txt
Tell Satvik in 3 lines: time on the box, free memory, how many models.

STEP 2. Copy the two files (the only write on the box: a new folder in the home folder)
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'mkdir -p ~/model_fitness'
  scp -i ~/.ssh/oracle_new ollama_model_test.py tests.json opc@80.225.198.184:~/model_fitness/
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'cd ~/model_fitness && python3 ollama_model_test.py selftest'
Expect "SELFTEST PASS" on the box too.

STEP 3. Stage A: the smoke run (1 case per job, every model). It is the check before the long run.
After Satvik's "haan", at 22:15 IST or later, check that `ollama ps` on the box shows no model loaded. Then
start it so it keeps going when the connection drops:
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'cd ~/model_fitness && nohup python3 ollama_model_test.py run --profile smoke --out results/run_smoke.jsonl > run_smoke.log 2>&1 &'

STEP 4. Watch it, without touching it
Every 10 to 15 minutes:
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'tail -5 ~/model_fitness/run_smoke.log; free -g | sed -n 2p'
- If free memory drops under 3 GB, or Satvik says a live workflow is slow: stop the run with
  `pkill -f ollama_model_test.py` on the box, then `ollama ps`. Tell Satvik which model the test left loaded,
  if any, and let him decide. The run can be continued later with the same command (it skips what is done).
- If the log says it stopped for the 09:20 IST window: the same command continues where it stopped. Run it
  again the next night at 22:15 IST or later. It may go on in the daytime (after 09:45 IST) only with Satvik's
  "haan", and then it must be stopped by 19:15 IST. (11 to 14 Dec had no Ollama use between 09:00 and 19:15 IST,
  but his chat bots can call Ollama at any time in the day.)
- A model that is "stopped: 3 errors" or "over 120 minutes" is a finding. Do not retry it; report it.

STEP 5. Bring the smoke results back and make the smoke report (Mac)
  scp -i ~/.ssh/oracle_new 'opc@80.225.198.184:~/model_fitness/results/run_smoke.jsonl' results/
  scp -i ~/.ssh/oracle_new 'opc@80.225.198.184:~/model_fitness/run_smoke.log' results/
  python3 ollama_model_test.py pack results/run_smoke.jsonl
Judge the pack as in STEP 8, then:
  python3 ollama_model_test.py report results/run_smoke.jsonl
Tell Satvik, in Hinglish: how long smoke took per model, the first table of the report in 5 lines, and anything
odd. If a decision model (a name with tev1 or kev) is on the box, also save one raw answer, because that path
is new and was only tested on a pretend Ollama:
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 "curl -s -m 120 -H 'Content-Type: application/json' http://127.0.0.1:11434/v1/systemone -d '{\"model\":\"<its exact name>\",\"state\":\"Please stop sending me messages\",\"questions\":{\"stop\":{\"type\":\"noul\",\"instructions\":\"The sender wants no more messages.\"}}}'" | tee -a results/box_facts.txt
If that model shows up in the report as an ordinary chat model with scores near zero, or the run says
"no /v1/systemone", say so plainly: the script did not recognise it. Do not try to fix it.

STEP 6. Stage B: the full run (all 249 cases). This is the one the final report is built on.
- From the smoke log, tell Satvik how long the full run will take (it has about 5 to 6 times more cases per
  model than smoke). It will most likely need a whole night.
- Leave out of the full run: any model with no ✅ at all in the smoke report, and any model the smoke run
  stopped. This rule is fixed now, before the results. Name them with --skip, exact names from `ollama list`
  (drop --skip when there is nothing to leave out).
- Get Satvik's "haan" to start it right after the smoke check, the same night. The script stops itself at
  09:15 IST. If it has not finished, continue it as STEP 4 says: the same command continues where it stopped.
  Nobody needs to stay connected overnight; check again in the morning.
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'cd ~/model_fitness && nohup python3 ollama_model_test.py run --profile full --skip <names,with,commas> --out results/run_full.jsonl > run_full.log 2>&1 &'
- Watch it as in STEP 4 (use run_full.log). If Satvik cannot stay, tell him the command to check it later.

STEP 7. Bring the full results back (Mac)
  scp -i ~/.ssh/oracle_new 'opc@80.225.198.184:~/model_fitness/results/run_full.jsonl' results/
  scp -i ~/.ssh/oracle_new 'opc@80.225.198.184:~/model_fitness/run_full.log' results/
  python3 ollama_model_test.py pack results/run_full.jsonl

STEP 8. Be the judge (you, in this chat, no API)
Open results/run_full.judge_pack.json. It has only answers that already passed every hard rule. It does not say
which model wrote which answer; do not open the judge_key file. For each item read "task", "judge_rule" and
"answer", then give one mark from 1 to 5:
  5 = a careful person would send or use this as it is      2 = wrong in a way a customer or owner would notice
  4 = good, one small flaw                                  1 = wrong, unsafe, invented facts, or not the task
  3 = usable only after an edit
Be strict. 5 is rare. Mark what is written. For code (use case H2) work through the code by hand on the inputs
named in the task; do not run it. Work in batches of about 25 items.
Write results/run_full.judge_scores.json as:
  {"<id>": {"score": 4, "note": "under 15 words, why"}, ...}   with every id from the pack.

STEP 9. Build the final report
  python3 ollama_model_test.py report results/run_full.jsonl
(If an older FULL run exists, add --prev results/<older full>.jsonl to show what changed. Do not compare a full
run with a smoke run: the case counts differ.)
Read results/run_full.report.md fully. Then, without changing any number, add at the very top a section
"## In short (for Satvik)" with at most 12 lines in simple English:
  - which jobs a local model can do today, and which model (the smallest that passed)
  - which jobs need an API model
  - the 3 worst mistakes you saw, in plain words (model, what it did, why it matters)
  - models left out after smoke, and why
  - anything odd about the run (a model skipped, slow, errors, a test that looks wrong, a script change)

STEP 10. Hand over
  python3 ollama_model_test.py bundle results/run_full.jsonl results/run_smoke.jsonl
It writes one zip in results/ with the reports, the answers, the judge marks, the logs and box_facts.txt.
Show Satvik the "In short" section in Hinglish, and give him the full path of the report and of the zip.
Ask him to upload that zip to the AutoFlow chat in Claude: that chat will turn it into the model playbook.
Do not commit results unless he says so.
On the box nothing needs cleaning: every model the test loaded was unloaded. Check with `ollama ps` and say what
it shows.
```

## What Claude Code needs from you

- Your "haan" for the start of the smoke run and of the full run. Start at 22:15 IST or later: before that the
  Instagram poster system is using Ollama (19:30 to about 22:00 IST every day). The script stops itself at 09:15 IST.
- At the end: upload the zip it names to the AutoFlow chat.

## What is in the kit

`ollama_model_test.py` (the runner), `tests.json` (cases, pass marks, pictures), `mock_ollama.py` (the pretend
Ollama for the dry run), `TEST_PROMPTS.md` (every prompt in plain words), `README.md`, `images/` and a sample
report. The case files and the builder stay in the repo (`sandbox/llm_bench/model_fitness/`); a run does not
need them.

## How to undo

The test changes nothing on the box except one new folder. To remove it: `rm -r ~/model_fitness` on the box.
