# Prompt for Claude Code: run the examples pilot on the Oracle box and send the result back

How to start: give `examples_pilot_kit.zip` to Claude Code **on the Mac** (the SSH key for the box is only there) and say:

"Is zip ko unzip karo, uske andar RUN_PROMPT.md padho aur usko step by step follow karo."

Everything below is for Claude Code.

```
You are running a small test for Satvik on his Oracle box. Follow these steps in order. Talk to Satvik in
Romanized Hindi (Hinglish), short. Files and commands stay in English.

WHAT THIS TEST IS
Each label (new enquiry, price question, advice question, ...) has 5 example messages. A new message gets the label
of the closest group of examples. The test measures how often that is right on 205 unseen messages, how fast it is,
and how it compares with the chat model the workflow uses today. Two models that are already on the box are used:
snowflake-arctic-embed2 (about 1 minute of work) and qwen3.5:2b (about 30 to 40 minutes).

RULES THAT DO NOT MOVE
- The box runs a live business. Do not restart, install, pull, delete or change anything on it. This job only
  copies one script and one small data folder into a new folder in the home folder, runs that script, and copies
  the results back.
- When to run: the Instagram poster system uses Ollama every day from 19:30 IST until about 22:00 IST, and the box
  restarts around 09:25 IST. So start the run at 22:15 IST or later, and only when `ollama ps` on the box shows no
  model loaded. Never start between 19:15 and 22:15 IST, or between 09:15 and 09:45 IST. Tell Satvik the time you
  picked and wait for his "haan" before the run starts.
- The script protects live work by itself: it waits while a model it did not load is in use, never unloads such
  a model, and never pulls a model. A log line "waiting: another model is in use" is normal. Do not work around it.
- One run at a time. If `pgrep -f examples_check.py` or `pgrep -f ollama_model_test.py` on the box shows a run,
  do not start another.
- Do not edit anything in data/. Do not move the pass mark. If something in the test looks wrong, write it for
  Satvik under "Test problems"; do not fix it yourself.
- If the script itself crashes (a Python error): stop and show Satvik the error. You may fix a crash only when the
  fix does not touch the scoring, the pass mark or the data. Then run `selftest` again and list every line you
  changed.
- No subagents. No API key is needed. Do not use any key or password from any file.

STEP 0. Prove the kit works on the Mac (no box yet, about 1 minute)
  cd into the unzipped folder (it holds examples_check.py and data/).
  python3 examples_check.py selftest
Expect "SELFTEST PASS". If not, stop and show Satvik the output.
Then one pretend run. It calls no real model:
  python3 examples_check.py mock 11998 > /tmp/examples_mock.log 2>&1 & echo $! > /tmp/examples_mock.pid; sleep 1
  OLLAMA_HOST_URL=http://127.0.0.1:11998 python3 examples_check.py run --out /tmp/examples_dry/dry1
  python3 examples_check.py report /tmp/examples_dry/dry1
  kill $(cat /tmp/examples_mock.pid)
Expect "RUN DONE" and a report. The report will say NOT PASSED: the pretend numbers carry no meaning. This step
only shows you what a run and a report look like.
(The script refuses to start a run between 09:15 and 09:45 IST. That is on purpose.)

STEP 1. Look at the box, read only, and save what you see
  mkdir -p results
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'date; nproc; free -g | sed -n 2p; ollama --version; ollama list | grep -E "NAME|snowflake-arctic-embed2|qwen3.5:2b"; ollama ps; python3 --version; pgrep -af "examples_check.py|ollama_model_test.py" || true' | tee results/box_facts.txt
Both models must be in the list. If one is missing, stop and tell Satvik. Never pull a model.
Tell Satvik in 3 lines: the time on the box, free memory, and that both models are there.

STEP 2. Copy the files (the only write on the box: one new folder in the home folder)
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'mkdir -p ~/examples_pilot/data'
  scp -i ~/.ssh/oracle_new examples_check.py opc@80.225.198.184:~/examples_pilot/
  scp -i ~/.ssh/oracle_new data/*.json opc@80.225.198.184:~/examples_pilot/data/
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'cd ~/examples_pilot && python3 examples_check.py selftest'
Expect "SELFTEST PASS" on the box too.

STEP 3. Start the run
After Satvik's "haan", at 22:15 IST or later, check that `ollama ps` on the box shows no model loaded. Then start
it so that it keeps going when the connection drops:
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'cd ~/examples_pilot && nohup python3 examples_check.py run --out results/pilot1 > run_pilot1.log 2>&1 &'

STEP 4. Watch it, without touching it
Every 10 minutes:
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'tail -4 ~/examples_pilot/run_pilot1.log; free -g | sed -n 2p'
- Part 1 takes about a minute. Part 2 prints its progress every 20 messages and takes about 30 to 40 minutes.
- If free memory drops under 3 GB, or Satvik says a live workflow is slow: stop the run with
  `pkill -f examples_check.py` on the box, then `ollama ps`. Tell Satvik which model the test left loaded, if any,
  and let him decide. Nothing is lost: the same command from STEP 3 goes on where it stopped.
- If the log says "STOPPED": read the reason to Satvik. The same command continues later, inside the allowed hours.

STEP 5. Make the report and bring everything back
When the log ends with "RUN DONE":
  ssh -i ~/.ssh/oracle_new opc@80.225.198.184 'cd ~/examples_pilot && python3 examples_check.py report results/pilot1 && ollama ps'
  scp -i ~/.ssh/oracle_new 'opc@80.225.198.184:~/examples_pilot/results/pilot1.*' results/
  scp -i ~/.ssh/oracle_new opc@80.225.198.184:~/examples_pilot/run_pilot1.log results/
`ollama ps` should show no model that this test loaded (snowflake-arctic-embed2, qwen3.5:2b). If one is still
there, tell Satvik; do not unload it yourself unless he says so.

STEP 6. One zip for the AutoFlow chat
  python3 examples_check.py bundle results/pilot1
It prints the path of one zip. Give Satvik that path and say: "Ye ek zip AutoFlow chat me upload kar do."

STEP 7. Tell Satvik the result, in Hinglish, in 5 lines or fewer
Read results/pilot1.report.md, the part "In short (for Satvik)". Say: PASS or NOT PASSED, how many messages the
examples step answered, how often it was right, the worst mistakes, and the time per message against the chat
model. Do not suggest workflow changes; the AutoFlow chat reads the full results and decides the next step.
Also say: the folder ~/examples_pilot on the box is small (a few MB) and was left there; nothing else changed.
If you saw anything odd (a crash, a wait that never ended, a test that looks wrong), list it under "Test problems".
```
