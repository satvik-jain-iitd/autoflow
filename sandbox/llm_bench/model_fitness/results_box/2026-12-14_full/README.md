# Box run of 14 to 15 Dec 2026 (full)

The first run of the model quality test on the Oracle box. Started 21:15 IST on 14 Dec by Claude Code on Satvik's Mac
(kit of commit `ef21d59`), finished about 03:20 IST. 19 models, 249 cases, 3,467 answers, 365 minutes of model time.
Ollama 0.40.16. `lfm2.5-2.6b` was left out (no pass in the smoke run). No answer was made while another model was loaded.

| File | What it is |
|---|---|
| `run_full.jsonl` | Every answer, as it came from the box. Never edited |
| `run_full.judge_pack.json`, `run_full.judge_key.json`, `run_full.judge_scores.json` | The blind pack, its key, and Claude Code's marks (215 answers) |
| `run_full.report_v1_0_from_claude_code.md` | The report Claude Code built, with its "In short" section (test version 1.0) |
| `run_full.report_v1_1.md` | The same answers scored with test version 1.1 (two checks fixed on 15 Dec). **Use this one** |
| `run_smoke.*` | The smoke run before it (1 case per job) |
| `box_facts.txt`, `*.log` | What the box looked like, and the run logs |

To rebuild the v1.1 report: `python3 ollama_model_test.py rescore run_full.jsonl`, copy the two judge files to the
`run_full.rescored.*` names, then `python3 ollama_model_test.py report run_full.rescored.jsonl`.
The AutoFlow chat rebuilt the v1.0 report from `run_full.jsonl` and got the same tables as Claude Code, line for line.
