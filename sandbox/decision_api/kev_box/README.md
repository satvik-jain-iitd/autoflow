# Kev on our box: speed first, then training

Satvik, 19 Dec 2026: read the Kev repo; run Kev-0.8B and Kev-4B untrained on the box for speed; if 4B does not make
sense, use only 0.8B on the box; then make good datasets with Opus, fine-tune 0.8B on a free Kaggle or Colab GPU, and
test the trained model on the same exam.

## What the Kev repo says (github.com/jaredpalmer/kev, README read 19 Dec 2026)

- Kev is an open (Apache 2.0) copy of the Jev idea: a small adapter (LoRA rank 16) and a pointer head on a Qwen3.5 base.
  It answers yes/no, choice and score questions only. It cannot copy words, so it can do SAL-1's label, urgency and
  service and SUP-2's topic, not SAL-1's details, FIN-2 or OPS-5.
- Untrained accuracy on question types it never saw ("new sources", dev / test): Kev-0.8B 0.648 / 0.697, Kev-4B
  0.817 / 0.838, Jev 0.857. At a 5% error budget Kev-0.8B can decide only 14% of new-source questions on its own,
  Kev-4B 52%. So 0.8B needs our own training to be useful.
- Speed in the repo is on GPUs and Macs only (Apple M5, 5 questions: 0.8B 149 ms, 4B 721 ms). Nothing for a CPU
  server. Our box measured kev-0.8b in Ollama on 14 Dec: 5.26 GB memory, 6.4 s to load, 1.1 s a answer.
- Fine-tuning: a JSONL file in the API request shape with a `label` on every question; start from the released
  model (`--init_from jaredpalmer/kev-0.8b`, learning rate 2e-5); 10 to 20% kept aside for the test. Batch 1 with
  8 accumulation steps fits Kev-0.8B on a 4 GB GPU, so a free T4 is enough. Their example: 400 records gave a gain inside
  the noise; 1,050 records gave +6 points; 5,219 real labelled complaints gave +10 points.

## The speed test

`kev_speed.py` runs on the box (standard library only, changes nothing, unloads only what it loaded).
`test_kev_speed.py` checks it against a pretend Ollama (it fails if a copy-words question would be sent to Kev).
`RUN_PROMPT.md` is the prompt for Claude Code on the Mac, which can reach the box.

Rule, fixed before the run: Kev-4B stays on the box only if its median answer is at most 3 s per SAL-1 message, its
size in `ollama ps` is at most 8 GB and at least 8 GB memory is still free after it loads. Otherwise only Kev-0.8B.

## After the speed test (not started)

1. Datasets: about 1,000 to 1,500 labelled requests per job (SAL-1 intent, urgency and service; SUP-2 topic), written
   by Opus in the customers' own words (Hinglish too), checked, none close to an exam message, 15% kept aside.
2. Fine-tune Kev-0.8B from the released model on a free Kaggle (2 x T4) or Colab T4, from Satvik's laptop (his
   Kaggle key stays there). A T4 has no bf16, so the run must use fp32 or fp16; check on a 1-minute smoke run first.
3. Test the trained model on the locked SAL-1 exam and the SUP-2 set with the same pass marks, on the box, through
   `dm_check.py --base`.
