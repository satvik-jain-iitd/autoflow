# Prompt: Kev speed and memory test on the Oracle box (before any training)

Version 1, 19 Dec 2026. Written by the AutoFlow chat (project "n8n_automations").
How to use: on your Mac, open Terminal, type `claude`, press Enter, and paste everything below the line.
When it finishes, upload the zip it makes into the AutoFlow chat.

---

You are helping Satvik Jain. He is a product manager, not a developer. Talk to him in Romanized Hindi (Hinglish),
short and plain. Write files and commands in English.

## Goal

Measure two Kev decision models on the Oracle box, untrained, with the same SAL-1 messages as the AutoFlow test:
`turintech/kev-0.8b-artemis:q6_k` (Kev-0.8B, already pulled on 14 Dec) and Kev-4B (not on the box). Speed and memory
first. Then the untrained accuracy of the model or models that pass the speed rule.

## The box

- Oracle Ampere, ARM64, 4 cores, 24 GB memory, no graphics card. It runs a live business (n8n, GoServe, Instagram).
- Login from this Mac: `ssh -i ~/.ssh/oracle_new opc@80.225.198.184`
- Known from 14 Dec: kev-0.8b used 5.26 GB of memory, loaded in 6.4 s and answered in 1.1 s (median).

## Rules (they do not move)

1. Change nothing on the box without Satvik's "haan" for that exact step. "continue" approves only the step just described.
   Never restart or update Ollama, n8n or pm2. Never edit env files.
2. Stop and ask before each model download (`ollama pull`) and each removal (`ollama rm`). Say the size and why.
3. Not between 09:25 and 09:40 IST. One call at a time. The scripts refuse the restart window themselves.
4. Files go only into `~/kev_test/` on the box. Never print or copy any key or password.
5. Rule for Kev-4B, fixed before the run: Kev-4B stays on the box only if ALL are true: median answer time at most
   3 s per SAL-1 message, size in `ollama ps` at most 8 GB, and at least 8 GB memory still free after it loads.
   Otherwise only Kev-0.8B is used on the box from now on.

## Steps

1. Get the test files (public repo, nothing secret):
   `git clone -b feat/autoflow-pillar-systems --depth 1 https://github.com/satvik-jain-iitd/autoflow.git ~/tmp/autoflow_kev`
   Then copy to the box: `sandbox/decision_api/dm_check.py`, `sandbox/decision_api/kev_box/kev_speed.py`,
   `sandbox/decision_api/results/sal1/requests.jsonl` (as `sal1_requests.jsonl`) and
   `sandbox/decision_api/results/sup2/requests.jsonl` (as `sup2_requests.jsonl`), all into `~/kev_test/`.
2. Look, read-only: `ollama --version`, `ollama list`, `ollama ps`, `free -g`. If `kev-0.8b` is not in the list (Satvik
   may have removed it), stop and ask before pulling it again (about 620 MB).
3. Speed test of Kev-0.8B on the box:
   `cd ~/kev_test && python3 kev_speed.py --models turintech/kev-0.8b-artemis:q6_k --requests sal1_requests.jsonl --n 20 --out kev_speed`
4. Kev-4B: find its Ollama or GGUF build (start with `ggml-org/Kev-4B-GGUF` on Hugging Face; pick the Q4_K_M file),
   tell Satvik the exact name and size, and ask for "haan" before `ollama pull`. Ollama 0.40.4 and newer refuse some
   GGUF decision models without a decision head (ollama issue 19292): if `/v1/systemone` refuses it, say so plainly and
   go on with 0.8B only. If he says yes, run step 3 again with `--models <its exact name>`.
5. Apply the rule above to Kev-4B and say the verdict with the numbers. If Kev-4B fails, ask Satvik whether to remove it.
6. Untrained accuracy, only for the models that may stay (Kev-0.8B always):
   `DM_SPACING=1 python3 dm_check.py run --step sal1 --model <name> --base http://127.0.0.1:11434 --requests sal1_requests.jsonl --out results_sal1`
   `DM_SPACING=1 python3 dm_check.py run --step sup2 --model <name> --base http://127.0.0.1:11434 --requests sup2_requests.jsonl --out results_sup2`
   (205 and 37 messages, one at a time.) If the first answers come back without a label, save one raw answer and stop:
   the answer shape is not what the script expects.
7. Copy `~/kev_test/kev_speed/`, `~/kev_test/results_sal1/` and `~/kev_test/results_sup2/` back to the Mac, zip them
   as `kev_box_results_<date>.zip`, and tell Satvik to upload the zip into the AutoFlow chat. Do not push to GitHub.
8. Report in Hinglish: the speed table (first call with load, median, p90, size, memory free), the Kev-4B verdict by
   the rule, and how many answers came back. Scoring is done in the AutoFlow chat.
