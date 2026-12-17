# API ladder: cheapest free API model first

Question: can a free API model sort enquiries (CORE SUB 53 Classify Message) as well as the workflow does today?

Why: on 17 Dec 2026 Satvik decided that client workflows use API keys only, starting with the cheapest model
(free first, then the lowest-cost paid model, then a better one only if the pass mark is still not met).

## The test

- The locked 205-message exam from `sandbox/examples_pilot/` (same file, checked by its sha256).
- The same question the workflow asks, scored by the same functions as the box run of 15 Dec.
- The bar: the workflow today (qwen3.5:2b on the box) got 179 of 205 right (87.3%) with 1 worst mistake.
- **Pass mark, fixed 17 Dec 2026 before the first run:** at least 87.3% right (179 of 205) and no more than 1 worst mistake.
- Ladder, one model at a time, the next one only if the one before did not pass:
  1. Groq `openai/gpt-oss-20b` (free plan)
  2. Groq `openai/gpt-oss-120b` (free plan)
  3. Groq `qwen/qwen3.8-27b` (free plan)

## Cost guards

`ladder_check.py` refuses any model that is not on the free list, stops if the account looks paid, stops at 95 calls
and 180,000 tokens per model per day, sends one call every 7 seconds, stops on a `STOP` file, and handles HTTP 429.
`python3 ladder_check.py selftest` proves each guard (it fails when a guard is switched off).

## Run

```
python3 ladder_check.py selftest
GROQ_API_KEY=... python3 ladder_check.py run --model openai/gpt-oss-20b --out results/2026-12-17_sal1_sort --max-calls 70
python3 ladder_check.py report results/2026-12-17_sal1_sort
```

The free plan gives 100 calls a day per model, so 205 messages take three days for one model.

## Progress

| Date | Model | Done | Note |
|---|---|---|---|
| 17 Dec 2026 | gpt-oss-20b | 92 of 205 | All demo messages so far. On these 92: 85 right, 1 worst mistake (the workflow today: 77 right, 1 worst, on the same 92). No verdict until all 205 are done; the 50 hard messages are still to come. Real money spent: $0 |
