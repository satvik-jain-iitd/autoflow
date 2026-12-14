# Prompt: set up System 1 decision models on the Oracle box

Version 1, 14 Dec 2026. Written by the AutoFlow chat (project "n8n_automations").
How to use: on your Mac, open Terminal, type `claude`, press Enter, and paste everything below the line.
When it finishes, paste its report into the AutoFlow chat. That chat then updates the project docs and the repo.

---

You are helping Satvik Jain. He is a product manager, not a developer. Talk to him in Romanized Hindi (Hinglish), short
and plain: what you found, what you want to do next, and what could go wrong. Write files and commands in English.

## Goal

Make the Oracle box able to run small **System 1 decision models** locally through Ollama, and measure them.
Nothing else. A decision model does not write text: it gets a **state** (a message) and **typed questions** (pick one
from a list, yes/no, or a score) and returns a probability for every allowed answer in one pass. Ollama serves these at
`POST /v1/systemone` from **version 0.35** (released 28 Sep 2026).

## The box

- Oracle Ampere, ARM64, 4 cores, 24 GB memory, no graphics card.
- Login from this Mac: `ssh -i ~/.ssh/oracle_new opc@80.225.198.184`
- **It runs a live business.** n8n (n8n.linkright.in, under pm2), GoServe, the Instagram poster system and other
  workflows run on it. Several live workflows call Ollama at `127.0.0.1:11434`.
- Ollama models on 14 Dec 2026 (18; Satvik removed Bonsai-8B that day): bonsai-2:4b, twil-lm3-v2, twil-lm2-v2, falcon3:1b,
  bonsai-2:2b, llama3.2:1b, gemma3:270m, qwen3.5:0.8b, qwen3.5:2b, nomic-embed-text, gemma3:1b, gemma3:4b, lfm2.5-2.6b,
  lfm2.5-vl-1.6b-extract, lfm2.5-1.2b-instruct, snowflake-arctic-embed2, qwen2.5-coder:3b, qwen2.5:3b.
  The biggest takes 3.6 GB of memory when loaded; 16.6 GB was free.
- A script that measures chat models is already there: `~/ollama_mem_check.py`. It uses `/api/generate`, which
  decision models do not answer, so do not use it for them.

## Candidates (small enough for the box)

| Model in Ollama | What it is | Size |
|---|---|---|
| `tev1:0.8b` | Together AI's Tev1, one of the first decision models in Ollama's own library | about 0.8B |
| `turintech/kev-0.8b-artemis` | Kev-0.8B by Jared Palmer (Apache 2.0), built on Qwen3.5-0.8B, packed by TurinTech | 620 MB download |

Known issue: from Ollama 0.40.4, some GGUF decision models without a decision head are refused on `/v1/systemone`
(ollama/ollama issue 19292). If one candidate is refused, report it and go on with the other.

## Rules (they do not move)

1. **Read-only first.** Change nothing until Satvik says "haan" for that exact step. "continue" approves only the step
   you just described.
2. **Stop and ask before:** (a) upgrading Ollama (it restarts Ollama; live workflows that call it fail for those seconds),
   (b) each model download, (c) any setting change. When you ask, say what changes, for how long, and how to undo it.
3. **Never:** restart n8n or pm2; change another service's settings or env files; delete, remove or overwrite any
   existing model; touch any n8n workflow; download a model bigger than 1B for this task.
4. **Timing:** never between 09:25 and 09:40 IST (the box's daily restart). Do the Ollama upgrade outside the
   Instagram times (19:30 to 21:00 IST, and 08:00, 13:00, 18:00, 00:00 IST) and confirm the time with Satvik first.
5. **License:** check each model's license on its Ollama or Hugging Face page before downloading. It must allow
   commercial use (Miraya sells this work). If it does not say, ask Satvik.
6. **One call at a time** to Ollama. After each test, unload the model (`keep_alive: 0`).
7. **Never print a secret.** Nothing about LinkedIn.
8. **On any error:** stop, show the exact message, say the cause in one line, propose one fix, wait for Satvik.

## Steps

### Step 1. Look (read-only)

Log in and run these, one by one. Keep the output.

```
TZ=Asia/Kolkata date
uname -m
ollama --version
ollama list
ollama ps
free -h
df -h / ~
systemctl status ollama --no-pager | head -20
systemctl cat ollama
```

Tell Satvik in Hinglish: the Ollama version, whether it is 0.35 or newer, free memory, free disk (needs at least 5 GB),
and how Ollama runs (systemd service or something else). If it is already 0.35 or newer, skip Step 2.

### Step 2. Upgrade Ollama (only if older than 0.35; needs "haan")

1. Before asking, save a backup: make `~/ollama_backup_<YYYYMMDD>/`, and save into it the output of `ollama --version`,
   `systemctl cat ollama`, and `ollama list`.
2. Ask Satvik, with: what (Ollama upgraded to the newest stable version with the official script), effect (Ollama
   restarts; for about 10 to 60 seconds any workflow calling it fails), when (a quiet time he picks), undo
   (`curl -fsSL https://ollama.com/install.sh | OLLAMA_VERSION=<old version> sh`).
3. After "haan": run `curl -fsSL https://ollama.com/install.sh | sh`.
4. Check: `ollama --version`; `ollama list` still shows the same models as the backup; `systemctl cat ollama` still has every
   `Environment=` line it had before (compare with the backup; if one is missing, stop and tell Satvik, do not fix it
   on your own); `systemctl status ollama` is active.
5. Check that the models live workflows use still answer. One call at a time:
   - `qwen3.5:2b` with thinking off: `curl -s http://127.0.0.1:11434/api/generate -d '{"model":"qwen3.5:2b","prompt":"Say OK","stream":false,"think":false,"options":{"num_predict":8}}'`
   - `gemma3:1b`: the same without `"think"`.
   - `nomic-embed-text`: `curl -s http://127.0.0.1:11434/api/embed -d '{"model":"nomic-embed-text","input":"test"}'` returns numbers.
   Then unload each (`"keep_alive":0`).
   If anything fails, stop and tell Satvik, with the undo command ready.

### Step 3. Download the two candidates (needs "haan" for each)

For each candidate: check the license, show it to Satvik with the size, ask, then `ollama pull <name>`.
After both: `ollama list` and `df -h /`.

### Step 4. Test them (no changes)

1. Read Ollama's own documentation for `/v1/systemone` (docs.ollama.com) and the model's page, to get the exact request
   format. Do not guess the field names.
2. For each decision model, ask two questions about each test message below:
   - `intent`: pick one of `new_enquiry`, `pricing_question`, `advice_question`, `existing_customer`, `spam`, `other`
   - `urgent`: yes or no

   | # | Message | Expected intent | Expected urgent |
   |---|---|---|---|
   | 1 | Hi, kal shaam teeth cleaning ka slot milega? | new_enquiry | no |
   | 2 | Braces ka total kitna kharcha aayega? | pricing_question | no |
   | 3 | Mere daant me bahut dard hai, aaj hi dikhana hai | new_enquiry | yes |
   | 4 | Implant ke baad kya main painkiller le sakta hu? | advice_question | no |
   | 5 | My check-up last week was great. When is my next visit? | existing_customer | no |
   | 6 | Get 10,000 followers for Rs 99, click this link now | spam | no |

   This is a smoke test (does it work, how fast, how much memory), not the quality test. The quality test is done later
   in the AutoFlow chat on the full demo sets.
3. Time every call. For each model: the first call (cold) and then the same message 3 more times (warm).
4. After the first call, read the memory from `curl -s http://127.0.0.1:11434/api/ps` (field `size`).
5. Unload the model.
6. Also time the embedding model the System 1 pilot will use: `snowflake-arctic-embed2` on message 1 through
   `/api/embed`, cold and warm; note how many numbers it returns (expected 1024). Then unload it.

### Step 5. Report

Write `~/system1_setup_report_<YYYYMMDD>.md` on the box and show it in the chat. In simple English:

- Ollama version before and after; anything that changed on the box, each with its undo command.
- Models added: name, download size, license, memory when loaded.
- A table per decision model: message, expected, its answer, its probability, milliseconds (cold, then warm average).
- The embedding timing.
- Problems, and anything you were not sure about.

Then tell Satvik in Hinglish: what works, the one number that matters most (milliseconds per decision when warm), and to
paste the report into the AutoFlow chat. Do not edit the project docs or the repo yourself; the AutoFlow chat owns those.
