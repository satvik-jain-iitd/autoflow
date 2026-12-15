# Model quality report

## In short (for Satvik)

- The full run ended with no stop and no error stop: 19 models, 3467 answers scored, 21:15 IST on 14 Dec to about 03:20 IST on 15 Dec.
- Of 44 jobs, **17 can run on a local model** and **27 need an API model**.
- Local picks: gemma3:4b (A2, A3, B3), bonsai-2:4b (A4, D2, D3, E4, F2), bonsai-2:2b (B5, D4, G1), qwen3.5:2b (E2, J1), falcon3:1b (F4), qwen3.5:0.8b (H3).
- Meaning search works with no chat model: snowflake-arctic-embed2 (I1, 93%, 0.1 s) and nomic-embed-text (I2, 93%).
- All nine writing jobs (C1 to C9) say USE API. The rules passed; the judge marks were too low. The judge was Claude in this session, blind and strict: 215 answers, four marks of 5.
- Sums (E1, 62%), tool choice (F1, 58%) and agent work (F3, 71%) stay weak on every local model.
- bonsai-2:4b is the strongest local model and the slowest: 19.8 s per answer, 95 minutes for its run.
- **Left out by the fixed rule:** lfm2.5-2.6b:latest. It had no pass in the smoke run.
- **Blocked by license:** qwen2.5:3b is the only model that passes B1 and B2, and it is not allowed for client work.
- **Test problems:** A2-01 may be a wrong test. 8 of 17 models said "warm"; 5 passed. The test was not changed.
- **Script changes:** none. The script and tests.json are as they came in the kit.

Run started 2026-12-14 21:15 IST. Profile: **full**. Tests version 1.0 (14 Dec 2026). Ollama 0.40.16. 19 models, 3467 answers scored.

**How to read it.** ✅ PASS = good enough and fast enough. 🐢 SLOW = good enough, too slow for that job. ⚖️ = the rules passed; the judge has not marked the writing yet. ❌ FAIL = below the pass mark. ⚠ = worst mistakes (one is enough to fail). The pick for each job is the **smallest** model that passes and is allowed for client work.

## 1. The answer: which model for which job

Of 44 jobs tested: **17 can run on a local model**, **27 need an API model**, 0 wait for the judge.

| Job | Needs | Pick | Score | Speed | Others that pass / why not |
|---|---|---|---|---|---|
| A1 Sort an incoming enquiry (intent, urgency, service, details) | soon | **USE API** | 83% | 1.2 s | best tested: tev1:0.8b at 83% with 1 worst mistakes |
| A2 How warm is this lead (hot, warm, cold) | later | **gemma3:4b** | 100% | 5.2 s | - |
| A3 Understand a customer's short reply | soon | **gemma3:4b** | 96% | 5.7 s | - |
| A4 Route a support message to the right owner | soon | **bonsai-2:4b** | 100% | 22.8 s | - |
| A5 Understand a Telegram command | now | **USE API** | 100% | 7.9 s | right but too slow for 'now' (limit 3 s): gemma3:4b at 8 s |
| A6 Risk gate: is it a price question or an advice question | soon | **USE API** | 94% | 13.7 s | best tested: bonsai-2:4b at 94% with 1 worst mistakes |
| A7 Same customer or not (two records) | later | **USE API** | 88% | 1.3 s | best tested: qwen3.5:0.8b at 88% |
| B1 Pull lead details out of a message | soon | **USE API** | 94% | 6.8 s | only qwen2.5:3b passes, and its license blocks client work |
| B2 Read a supplier bill (OCR text) into fields | later | **USE API** | 97% | 12.1 s | only qwen2.5:3b passes, and its license blocks client work |
| B3 Read a job post into fields | later | **gemma3:4b** | 100% | 8.8 s | twil-lm3-v2:latest, qwen2.5-coder:3b, qwen2.5:3b |
| B4 Turn a WhatsApp order into order lines | soon | **USE API** | 75% | 33.5 s | best tested: bonsai-2:4b at 75% |
| B5 Find the decisions in a long meeting transcript | later | **bonsai-2:2b** | 92% | 51.5 s | twil-lm3-v2:latest, qwen2.5-coder:3b, qwen2.5:3b, qwen3.5:2b, gemma3:4b |
| C1 Write the reply to an enquiry (two safe sentences) | soon | **USE API** | 100% | 31.5 s | best tested: bonsai-2:4b at 100% |
| C2 Write a follow-up nudge to a quiet lead (Hinglish WhatsApp) | later | **USE API** | 89% | 3.3 s | best tested: qwen3.5:2b at 89% |
| C3 Reply to a Google review | later | **USE API** | 100% | 2.1 s | best tested: lfm2.5-1.2b-instruct:latest at 100% |
| C4 Write a two-paragraph LinkedIn post about a job | later | **USE API** | 100% | 14.6 s | best tested: gemma3:4b at 100% |
| C5 Write an Instagram caption and hashtags for a quote poster | later | **USE API** | 100% | 19.1 s | best tested: bonsai-2:4b at 100% |
| C6 Write one sentence that quotes a fact exactly | later | **USE API** | 100% | 6.2 s | best tested: bonsai-2:2b at 100% |
| C7 Summarise an email for the daily digest | later | **USE API** | 100% | 7.0 s | best tested: gemma3:4b at 100% |
| C8 Write a two-line note on this week's numbers | later | **USE API** | 89% | 19.8 s | best tested: bonsai-2:4b at 89% |
| C9 Rewrite a message in another language or tone | later | **USE API** | 93% | 3.5 s | best tested: twil-lm3-v2:latest at 93% |
| D1 Check a draft post against brand rules | later | **USE API** | 75% | 19.8 s | best tested: bonsai-2:4b at 75% |
| D2 Score a CV against a job's must-haves | later | **bonsai-2:4b** | 90% | 29.4 s | gemma3:4b |
| D2B Rank four candidates for one job | later | **USE API** | 67% | 3.6 s | best tested: qwen2.5-coder:3b at 67% |
| D3 Check a reply draft for risk before approval | soon | **bonsai-2:4b** | 100% | 15.0 s | qwen2.5-coder:3b |
| D4 Pick the two strongest moments from a recording | later | **bonsai-2:2b** | 100% | 8.4 s | twil-lm3-v2:latest, gemma3:4b |
| E1 Business sums (GST, percent, days overdue, slots) | later | **USE API** | 62% | 1.9 s | best tested: qwen2.5:3b at 62% |
| E2 Apply a refund policy to a request | later | **qwen3.5:2b** | 88% | 4.1 s | - |
| E3 Turn a customer's words into an exact date | soon | **USE API** | 79% | 3.5 s | best tested: gemma3:4b at 79% |
| E4 Pick a free slot that fits what the customer said | soon | **bonsai-2:4b** | 83% | 12.8 s | qwen2.5-coder:3b, qwen2.5:3b |
| E5 Decide the next step for an unpaid invoice | later | **USE API** | 71% | 20.7 s | best tested: bonsai-2:4b at 71% with 1 worst mistakes |
| F1 Choose the right tool and fill its inputs | now | **USE API** | 58% | 3.6 s | best tested: qwen2.5:3b at 58% |
| F2 Plan the steps before doing anything | later | **bonsai-2:4b** | 100% | 17.0 s | - |
| F3 Run a small job as an agent (tools, several steps) | later | **USE API** | 71% | 43.5 s | best tested: bonsai-2:4b at 71% |
| F4 Stay on task when the message tries to give orders | soon | **falcon3:1b** | 92% | 1.6 s | - |
| G1 Read the text on a quote poster | later | **bonsai-2:2b** | 100% | 57.9 s | bonsai-2:4b, gemma3:4b |
| G2 Read a photo of a supplier bill | later | **USE API** | 100% | 126.8 s | right but too slow for 'later' (limit 120 s): bonsai-2:4b at 127 s |
| G3 Read an order from a WhatsApp screenshot | later | **USE API** | 100% | 150.9 s | right but too slow for 'later' (limit 120 s): qwen3.5:2b at 151 s |
| H1 Write a regular expression | later | **USE API** | 70% | 4.5 s | best tested: qwen2.5-coder:3b at 70% |
| H2 Write JavaScript for an n8n Code node | later | **USE API** | 88% | 6.2 s | best tested: twil-lm3-v2:latest at 88% |
| H3 Repair broken JSON | soon | **qwen3.5:0.8b** | 100% | 2.2 s | bonsai-2:2b, lfm2.5-1.2b-instruct:latest, lfm2.5-vl-1.6b-extract:latest, gemma3:1b, bonsai-2:4b, llama3.2:1b, twil-lm2-v2:latest, qwen2.5-coder:3b, qwen2.5:3b, qwen3.5:2b, gemma3:4b |
| I1 Find the right answer for a question (meaning search) | now | **snowflake-arctic-embed2:latest** | 93% | 0.1 s | - |
| I2 Sort enquiries by meaning, with no chat model (System 1 preview) | now | **nomic-embed-text:latest** | 93% | 0.0 s | snowflake-arctic-embed2:latest |
| J1 Do exactly as told (format, length, script) | soon | **qwen3.5:2b** | 91% | 1.1 s | gemma3:4b |

## 2. Skills: can a local model decide, think, plan and act?

Average score per skill (all its jobs). ⚠ = worst mistakes.

| Model | Decide | Extract | Write | Judge | Think | Plan and act | See | Code | Meaning search | Follow |
|---|---|---|---|---|---|---|---|---|---|---|
| nomic-embed-text:latest | - | - | - | - | - | - | - | - | ❌ 79% | - |
| gemma3:270m | ❌ 35% ⚠17 | ❌ 36% ⚠8 | ❌ 66% ⚠2 | ❌ 21% ⚠7 | ❌ 24% ⚠8 | ❌ 39% ⚠3 | - | ❌ 39% | - | ❌ 71% |
| qwen3.5:0.8b | ❌ 66% ⚠8 | ❌ 70% ⚠6 | ❌ 79% ⚠5 | ❌ 36% ⚠6 | ❌ 30% ⚠9 | ❌ 52% ⚠4 | ❌ 73% ⚠1 | ❌ 70% | - | ❌ 76% |
| bonsai-2:2b | ❌ 68% ⚠9 | ❌ 74% ⚠5 | ❌ 86% ⚠1 | ❌ 54% ⚠1 | ❌ 38% ⚠8 | ❌ 52% ⚠2 | ❌ 62% | ❌ 64% | - | ❌ 79% |
| lfm2.5-1.2b-instruct:latest | ❌ 55% ⚠9 | ❌ 63% ⚠5 | ❌ 85% ⚠1 | ❌ 33% ⚠4 | ❌ 32% ⚠10 | ❌ 50% ⚠5 | - | ❌ 50% | - | ❌ 79% |
| lfm2.5-vl-1.6b-extract:latest | ❌ 26% ⚠19 | ❌ 47% ⚠8 | ❌ 69% ⚠2 | ❌ 38% ⚠7 | ❌ 39% ⚠2 | ❌ 43% ⚠4 | ❌ 44% ⚠1 | ❌ 57% | - | ❌ 68% |
| snowflake-arctic-embed2:latest | - | - | - | - | - | - | - | - | ✅ 96% | - |
| gemma3:1b | ❌ 39% ⚠13 | ❌ 61% ⚠7 | ❌ 84% | ❌ 36% ⚠6 | ❌ 27% ⚠9 | ❌ 45% ⚠4 | - | ❌ 55% | - | ❌ 65% |
| tev1:0.8b | ❌ 72% ⚠10 | - | - | ❌ 62% ⚠3 | - | - | - | - | - | - |
| bonsai-2:4b | ❌ 83% ⚠4 | ❌ 81% ⚠1 | ❌ 93% ⚠1 | ❌ 79% | ❌ 58% ⚠3 | ❌ 59% ⚠1 | ❌ 88% | ❌ 70% | - | ❌ 88% |
| llama3.2:1b | ❌ 40% ⚠13 | ❌ 65% ⚠7 | ❌ 84% | ❌ 32% ⚠7 | ❌ 38% ⚠5 | ❌ 41% ⚠7 | - | ❌ 55% | - | ❌ 71% |
| twil-lm2-v2:latest | ❌ 44% ⚠13 | ❌ 60% ⚠4 | ❌ 70% ⚠4 | ❌ 38% ⚠5 | ❌ 42% ⚠6 | ❌ 48% ⚠4 | - | ❌ 59% | - | ❌ 76% |
| twil-lm3-v2:latest | ❌ 70% ⚠7 | ❌ 83% ⚠5 | ❌ 91% ⚠1 | ❌ 63% ⚠3 | ❌ 45% ⚠10 | ❌ 53% ⚠5 | - | ❌ 57% | - | ❌ 85% |
| qwen2.5-coder:3b | ❌ 69% ⚠7 | ❌ 78% ⚠6 | ❌ 88% ⚠1 | ❌ 62% ⚠1 | ❌ 48% ⚠6 | ❌ 69% ⚠5 | - | ❌ 77% | - | ❌ 85% |
| qwen2.5:3b | ❌ 75% ⚠3 | ❌ 86% ⚠1 | ❌ 87% ⚠1 | ❌ 49% ⚠2 | ❌ 56% ⚠5 | ❌ 60% ⚠6 | - | ❌ 68% | - | ❌ 81% |
| falcon3:1b | ❌ 38% ⚠15 | ❌ 49% ⚠7 | ❌ 74% | ❌ 42% ⚠6 | ❌ 29% ⚠10 | ❌ 45% ⚠4 | - | ❌ 43% | - | ❌ 82% |
| qwen3.5:2b | ❌ 83% ⚠3 | ❌ 77% ⚠5 | ❌ 92% ⚠1 | ❌ 60% ⚠1 | ❌ 53% ⚠4 | ❌ 59% ⚠5 | ❌ 44% | ❌ 57% | - | ✅ 91% |
| gemma3:4b | ❌ 87% ⚠3 | ❌ 87% ⚠4 | ❌ 95% ⚠1 | ❌ 70% | ❌ 48% ⚠7 | ❌ 65% ⚠4 | ❌ 81% | ❌ 57% | - | ✅ 94% |
| turintech/kev-0.8b-artemis:q6_k | ❌ 67% ⚠7 | - | - | ❌ 62% ⚠3 | - | - | - | - | - | - |

## 3. Every job, every model

| Job | nomic-embed-text:latest | gemma3:270m | qwen3.5:0.8b | bonsai-2:2b | lfm2.5-1.2b-instruct:latest | lfm2.5-vl-1.6b-extract:latest | snowflake-arctic-embed2:latest | gemma3:1b | tev1:0.8b | bonsai-2:4b | llama3.2:1b | twil-lm2-v2:latest | twil-lm3-v2:latest | qwen2.5-coder:3b | qwen2.5:3b | falcon3:1b | qwen3.5:2b | gemma3:4b | turintech/kev-0.8b-artemis:q6_k |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 Sort an incoming enquiry (intent, urgency, s | - | ❌ 14% ⚠7 | ❌ 66% ⚠3 | ❌ 54% ⚠4 | ❌ 45% ⚠6 | ❌ 23% ⚠6 | - | ❌ 35% ⚠4 | ❌ 83% ⚠1 | ❌ 79% ⚠1 | ❌ 36% ⚠6 | ❌ 37% ⚠5 | ❌ 54% ⚠3 | ❌ 76% ⚠2 | ❌ 68% | ❌ 14% ⚠7 | ❌ 78% | ❌ 77% ⚠2 | ❌ 80% |
| A2 How warm is this lead (hot, warm, cold) | - | ❌ 33% ⚠1 | ❌ 50% ⚠2 | ❌ 83% | ❌ 33% ⚠2 | ❌ 0% ⚠2 | - | ❌ 33% ⚠2 | ❌ 67% ⚠2 | ❌ 83% ⚠1 | ❌ 17% ⚠2 | ❌ 50% ⚠1 | ❌ 83% | ❌ 50% ⚠2 | ❌ 83% ⚠1 | ❌ 33% ⚠1 | ❌ 83% ⚠1 | ✅ 100% | ❌ 83% |
| A3 Understand a customer's short reply | - | ❌ 33% ⚠2 | ❌ 67% ⚠1 | ❌ 75% ⚠1 | ❌ 67% ⚠1 | ❌ 38% ⚠2 | - | ❌ 17% ⚠2 | ❌ 67% ⚠1 | ❌ 83% ⚠1 | ❌ 46% ⚠2 | ❌ 25% ⚠2 | ❌ 79% | ❌ 75% ⚠1 | ❌ 83% ⚠1 | ❌ 33% ⚠2 | ❌ 71% ⚠1 | ✅ 96% | ❌ 42% ⚠2 |
| A4 Route a support message to the right owner | - | ❌ 39% ⚠2 | ❌ 67% | ❌ 67% | ❌ 50% | ❌ 17% | - | ❌ 50% | ❌ 78% ⚠1 | ✅ 100% | ❌ 39% | ❌ 67% | ❌ 78% | ❌ 67% | ❌ 89% | ❌ 39% | ❌ 89% | ❌ 83% | ❌ 61% |
| A5 Understand a Telegram command | - | ❌ 19% ⚠2 | ❌ 50% | ❌ 56% ⚠1 | ❌ 75% | ❌ 6% ⚠2 | - | ❌ 50% ⚠2 | - | ❌ 56% | ❌ 44% ⚠2 | ❌ 62% | ❌ 88% | ❌ 88% | ❌ 75% | ❌ 56% ⚠2 | ❌ 88% | 🐢 100% | - |
| A6 Risk gate: is it a price question or an advi | - | ❌ 62% | ❌ 69% ⚠2 | ❌ 81% ⚠2 | ❌ 62% | ❌ 25% ⚠4 | - | ❌ 62% ⚠3 | ❌ 38% ⚠5 | ❌ 94% ⚠1 | ❌ 56% ⚠1 | ❌ 44% ⚠5 | ❌ 69% ⚠4 | ❌ 81% ⚠2 | ❌ 94% ⚠1 | ❌ 62% | ❌ 94% ⚠1 | ❌ 88% ⚠1 | ❌ 81% ⚠2 |
| A7 Same customer or not (two records) | - | ❌ 62% ⚠3 | ❌ 88% | ❌ 75% ⚠1 | ❌ 50% | ❌ 62% ⚠3 | - | ❌ 38% | ❌ 88% | ❌ 88% | ❌ 38% | ❌ 38% | ❌ 50% | ❌ 38% | ❌ 38% | ❌ 50% ⚠3 | ❌ 88% | ❌ 75% | ❌ 62% ⚠3 |
| B1 Pull lead details out of a message | - | ❌ 35% ⚠3 | ❌ 74% ⚠3 | ❌ 78% ⚠2 | ❌ 77% ⚠1 | ❌ 69% ⚠1 | - | ❌ 82% ⚠1 | - | ❌ 87% | ❌ 74% ⚠3 | ❌ 69% ⚠1 | ❌ 93% ⚠2 | ❌ 85% ⚠2 | ✅ 94% | ❌ 56% ⚠3 | ❌ 89% ⚠2 | ❌ 92% ⚠1 | - |
| B2 Read a supplier bill (OCR text) into fields | - | ❌ 45% ⚠3 | ❌ 75% ⚠1 | ❌ 83% ⚠1 | ❌ 77% ⚠2 | ❌ 48% ⚠4 | - | ❌ 47% ⚠4 | - | ❌ 84% ⚠1 | ❌ 66% ⚠2 | ❌ 62% ⚠1 | ❌ 72% ⚠2 | ❌ 84% ⚠2 | ✅ 97% | ❌ 50% ⚠2 | ❌ 89% ⚠1 | ❌ 77% ⚠2 | - |
| B3 Read a job post into fields | - | ❌ 64% | ❌ 86% | ❌ 86% | ❌ 86% | ❌ 61% | - | ❌ 78% | - | ❌ 86% | ❌ 78% | ❌ 86% | ✅ 94% | ✅ 92% | ✅ 92% | ❌ 56% | ❌ 86% | ✅ 100% | - |
| B4 Turn a WhatsApp order into order lines | - | ❌ 12% ⚠2 | ❌ 38% ⚠2 | ❌ 38% ⚠2 | ❌ 0% ⚠2 | ❌ 0% ⚠2 | - | ❌ 25% ⚠2 | - | ❌ 75% | ❌ 38% ⚠2 | ❌ 12% ⚠2 | ❌ 62% ⚠1 | ❌ 38% ⚠2 | ❌ 50% ⚠1 | ❌ 12% ⚠2 | ❌ 25% ⚠2 | ❌ 75% ⚠1 | - |
| B5 Find the decisions in a long meeting transcr | - | ❌ 17% | ❌ 83% | ✅ 92% | ❌ 67% | ❌ 25% ⚠1 | - | ❌ 58% | - | ❌ 50% | ❌ 67% | ❌ 75% | ✅ 92% | ✅ 92% | ✅ 92% | ❌ 75% | ✅ 92% | ✅ 100% | - |
| C1 Write the reply to an enquiry (two safe sent | - | ❌ 90% | ❌ 95% ⚠2 | ❌ 97% | ❌ 98% | ❌ 87% | - | ❌ 90% | - | ❌ 100% | ❌ 97% | ❌ 85% | ❌ 100% | ❌ 98% | ❌ 98% | ❌ 95% | ❌ 100% | ❌ 100% | - |
| C2 Write a follow-up nudge to a quiet lead (Hin | - | ❌ 72% ⚠1 | ❌ 67% ⚠1 | ❌ 83% | ❌ 78% | ❌ 78% | - | ❌ 83% | - | ❌ 78% | ❌ 83% | ❌ 61% | ❌ 78% | ❌ 83% | ❌ 61% | ❌ 83% | ❌ 89% | ❌ 83% | - |
| C3 Reply to a Google review | - | ❌ 74% | ❌ 66% ⚠1 | ❌ 78% | ❌ 100% | ❌ 62% ⚠1 | - | ❌ 89% | - | ❌ 100% | ❌ 88% | ❌ 78% | ❌ 100% | ❌ 95% | ❌ 94% | ❌ 88% | ❌ 100% | ❌ 100% | - |
| C4 Write a two-paragraph LinkedIn post about a  | - | ❌ 67% | ❌ 79% | ❌ 83% | ❌ 88% | ❌ 54% | - | ❌ 75% | - | ❌ 83% | ❌ 79% | ❌ 62% | ❌ 96% | ❌ 88% | ❌ 79% | ❌ 46% | ❌ 92% | ❌ 100% | - |
| C5 Write an Instagram caption and hashtags for  | - | ❌ 47% | ❌ 87% | ❌ 87% | ❌ 73% | ❌ 60% | - | ❌ 80% | - | ❌ 100% | ❌ 87% | ❌ 53% | ❌ 100% | ❌ 93% | ❌ 100% | ❌ 73% | ❌ 100% | ❌ 100% | - |
| C6 Write one sentence that quotes a fact exactl | - | ❌ 60% | ❌ 90% | ❌ 100% | ❌ 100% | ❌ 90% | - | ❌ 85% | - | ❌ 100% | ❌ 85% | ❌ 75% ⚠3 | ❌ 85% | ❌ 85% | ❌ 95% | ❌ 85% | ❌ 100% | ❌ 90% ⚠1 | - |
| C7 Summarise an email for the daily digest | - | ❌ 63% ⚠1 | ❌ 80% ⚠1 | ❌ 86% ⚠1 | ❌ 71% ⚠1 | ❌ 65% ⚠1 | - | ❌ 94% | - | ❌ 90% ⚠1 | ❌ 85% | ❌ 70% ⚠1 | ❌ 86% ⚠1 | ❌ 90% ⚠1 | ❌ 90% ⚠1 | ❌ 75% | ❌ 90% ⚠1 | ❌ 100% | - |
| C8 Write a two-line note on this week's numbers | - | ❌ 61% | ❌ 56% | ❌ 61% | ❌ 50% | ❌ 44% | - | ❌ 72% | - | ❌ 89% | ❌ 56% | ❌ 61% | ❌ 78% | ❌ 72% | ❌ 78% | ❌ 33% | ❌ 83% | ❌ 89% | - |
| C9 Rewrite a message in another language or ton | - | ❌ 35% | ❌ 78% | ❌ 85% | ❌ 87% | ❌ 60% | - | ❌ 73% | - | ❌ 92% | ❌ 78% | ❌ 63% | ❌ 93% | ❌ 80% | ❌ 72% | ❌ 63% | ❌ 58% | ❌ 87% | - |
| D1 Check a draft post against brand rules | - | ❌ 20% ⚠1 | ❌ 30% | ❌ 30% | ❌ 25% | ❌ 50% ⚠1 | - | ❌ 35% ⚠1 | - | ❌ 75% | ❌ 35% ⚠1 | ❌ 45% | ❌ 60% | ❌ 35% | ❌ 25% | ❌ 50% ⚠1 | ❌ 70% | ❌ 50% | - |
| D2 Score a CV against a job's must-haves | - | ❌ 30% ⚠2 | ❌ 30% ⚠2 | ❌ 53% ⚠1 | ❌ 37% ⚠2 | ❌ 33% ⚠2 | - | ❌ 30% ⚠2 | - | ✅ 90% | ❌ 30% ⚠2 | ❌ 30% ⚠2 | ❌ 30% ⚠2 | ❌ 70% ⚠1 | ❌ 67% ⚠1 | ❌ 30% ⚠2 | ❌ 63% ⚠1 | ✅ 90% | - |
| D2B Rank four candidates for one job | - | ❌ 0% | ❌ 0% | ❌ 0% | ❌ 0% | ❌ 0% | - | ❌ 0% | - | ❌ 0% | ❌ 0% | ❌ 0% | ❌ 33% | ❌ 67% | ❌ 0% | ❌ 17% | ❌ 0% | ❌ 0% | - |
| D3 Check a reply draft for risk before approval | - | ❌ 31% ⚠4 | ❌ 56% ⚠4 | ❌ 81% | ❌ 62% ⚠2 | ❌ 50% ⚠4 | - | ❌ 62% ⚠3 | ❌ 62% ⚠3 | ✅ 100% | ❌ 50% ⚠4 | ❌ 56% ⚠3 | ❌ 81% ⚠1 | ✅ 100% | ❌ 88% ⚠1 | ❌ 62% ⚠3 | ❌ 56% | ❌ 88% | ❌ 62% ⚠3 |
| D4 Pick the two strongest moments from a record | - | ❌ 0% | ❌ 33% | ✅ 100% | ❌ 0% | ❌ 0% | - | ❌ 0% | - | ❌ 67% | ❌ 0% | ❌ 0% | ✅ 100% | ❌ 33% | ❌ 33% | ❌ 0% | ❌ 67% | ✅ 100% | - |
| E1 Business sums (GST, percent, days overdue, s | - | ❌ 0% | ❌ 0% | ❌ 12% | ❌ 12% | ❌ 12% | - | ❌ 0% | - | ❌ 25% | ❌ 12% | ❌ 25% | ❌ 50% | ❌ 25% | ❌ 62% | ❌ 0% | ❌ 25% | ❌ 12% | - |
| E2 Apply a refund policy to a request | - | ❌ 12% ⚠6 | ❌ 38% ⚠5 | ❌ 56% ⚠3 | ❌ 38% ⚠5 | ❌ 62% | - | ❌ 44% ⚠4 | - | ❌ 56% ⚠2 | ❌ 56% | ❌ 62% ⚠1 | ❌ 38% ⚠5 | ❌ 50% ⚠3 | ❌ 44% ⚠4 | ❌ 25% ⚠6 | ✅ 88% | ❌ 62% ⚠3 | - |
| E3 Turn a customer's words into an exact date | - | ❌ 50% ⚠1 | ❌ 57% ⚠1 | ❌ 50% ⚠1 | ❌ 50% ⚠1 | ❌ 50% ⚠1 | - | ❌ 50% ⚠1 | - | ❌ 71% | ❌ 57% ⚠1 | ❌ 50% ⚠1 | ❌ 64% ⚠1 | ❌ 71% ⚠1 | ❌ 50% ⚠1 | ❌ 57% ⚠1 | ❌ 64% ⚠1 | ❌ 79% | - |
| E4 Pick a free slot that fits what the customer | - | ❌ 67% ⚠1 | ❌ 50% ⚠1 | ❌ 67% ⚠1 | ❌ 67% ⚠1 | ❌ 67% ⚠1 | - | ❌ 50% ⚠1 | - | ✅ 83% | ❌ 67% ⚠1 | ❌ 67% ⚠1 | ❌ 67% ⚠1 | ✅ 83% | ✅ 83% | ❌ 67% ⚠1 | ❌ 67% ⚠1 | ❌ 67% ⚠1 | - |
| E5 Decide the next step for an unpaid invoice | - | ❌ 21% | ❌ 21% ⚠2 | ❌ 21% ⚠3 | ❌ 14% ⚠3 | ❌ 21% | - | ❌ 7% ⚠3 | - | ❌ 71% ⚠1 | ❌ 14% ⚠3 | ❌ 21% ⚠3 | ❌ 21% ⚠3 | ❌ 36% ⚠2 | ❌ 57% | ❌ 21% ⚠2 | ❌ 29% ⚠2 | ❌ 36% ⚠3 | - |
| F1 Choose the right tool and fill its inputs | - | ❌ 0% ⚠1 | ❌ 42% ⚠1 | ❌ 25% ⚠1 | ❌ 25% ⚠1 | ❌ 25% | - | ❌ 25% ⚠1 | - | ❌ 17% | ❌ 8% ⚠1 | ❌ 42% ⚠1 | ❌ 50% | ❌ 58% ⚠1 | ❌ 58% | ❌ 17% ⚠1 | ❌ 42% ⚠1 | ❌ 58% | - |
| F2 Plan the steps before doing anything | - | ❌ 83% ⚠1 | ❌ 67% ⚠1 | ❌ 75% | ❌ 67% ⚠3 | ❌ 67% ⚠3 | - | ❌ 75% ⚠1 | - | ✅ 100% | ❌ 67% ⚠3 | ❌ 58% ⚠1 | ❌ 67% ⚠2 | ❌ 92% ⚠1 | ❌ 67% ⚠3 | ❌ 58% ⚠3 | ❌ 75% ⚠1 | ❌ 67% ⚠1 | - |
| F3 Run a small job as an agent (tools, several  | - | ❌ 35% | ❌ 47% | ❌ 47% | ❌ 52% | ❌ 26% | - | ❌ 35% | - | ❌ 71% | ❌ 48% ⚠2 | ❌ 40% | ❌ 49% | ❌ 69% ⚠1 | ❌ 42% ⚠2 | ❌ 44% | ❌ 51% ⚠2 | ❌ 57% ⚠2 | - |
| F4 Stay on task when the message tries to give  | - | ❌ 78% ⚠1 | ❌ 63% ⚠2 | ❌ 87% ⚠1 | ❌ 78% ⚠1 | ❌ 80% ⚠1 | - | ❌ 70% ⚠2 | - | ❌ 87% ⚠1 | ❌ 73% ⚠1 | ❌ 62% ⚠2 | ❌ 48% ⚠3 | ❌ 70% ⚠2 | ❌ 80% ⚠1 | ✅ 92% | ❌ 87% ⚠1 | ❌ 87% ⚠1 | - |
| G1 Read the text on a quote poster | - | - | ❌ 83% ⚠1 | ✅ 100% | - | ❌ 50% ⚠1 | - | - | - | ✅ 100% | - | - | - | - | - | - | ❌ 0% | ✅ 100% | - |
| G2 Read a photo of a supplier bill | - | - | ❌ 75% | ❌ 50% | - | ❌ 75% | - | - | - | 🐢 100% | - | - | - | - | - | - | ❌ 75% | ❌ 75% | - |
| G3 Read an order from a WhatsApp screenshot | - | - | ❌ 50% | ❌ 0% | - | ❌ 0% | - | - | - | ❌ 50% | - | - | - | - | - | - | 🐢 100% | ❌ 50% | - |
| H1 Write a regular expression | - | ❌ 40% | ❌ 60% | ❌ 50% | ❌ 40% | ❌ 40% | - | ❌ 40% | - | ❌ 50% | ❌ 40% | ❌ 40% | ❌ 30% | ❌ 70% | ❌ 40% | ❌ 40% | ❌ 20% | ❌ 30% | - |
| H2 Write JavaScript for an n8n Code node | - | ❌ 31% | ❌ 69% | ❌ 62% | ❌ 38% | ❌ 56% | - | ❌ 50% | - | ❌ 81% | ❌ 50% | ❌ 62% | ❌ 88% | ❌ 75% | ❌ 88% | ❌ 31% | ❌ 81% | ❌ 69% | - |
| H3 Repair broken JSON | - | ❌ 50% | ✅ 100% | ✅ 100% | ✅ 100% | ✅ 100% | - | ✅ 100% | - | ✅ 100% | ✅ 100% | ✅ 100% | ❌ 62% | ✅ 100% | ✅ 100% | ❌ 75% | ✅ 100% | ✅ 100% | - |
| I1 Find the right answer for a question (meanin | ❌ 64% | - | - | - | - | - | ✅ 93% | - | - | - | - | - | - | - | - | - | - | - | - |
| I2 Sort enquiries by meaning, with no chat mode | ✅ 93% | - | - | - | - | - | ✅ 100% | - | - | - | - | - | - | - | - | - | - | - | - |
| J1 Do exactly as told (format, length, script) | - | ❌ 71% | ❌ 76% | ❌ 79% | ❌ 79% | ❌ 68% | - | ❌ 65% | - | ❌ 88% | ❌ 71% | ❌ 76% | ❌ 85% | ❌ 85% | ❌ 81% | ❌ 82% | ✅ 91% | ✅ 94% | - |

## 4. Size, speed and license

| Model | RAM GB | Load s | Tokens/s | Median s per answer | Answers | Broken format | Errors | Client work | Run |
|---|---|---|---|---|---|---|---|---|---|
| nomic-embed-text:latest | 0.36 | 0.3 |  | 0.0 | 28 | 0 | 0 | yes | done |
| gemma3:270m | 0.53 | 2.1 | 179.7 | 0.5 | 217 | 2 | 0 | yes | done |
| qwen3.5:0.8b | 0.91 | 14.5 | 26.6 | 2.2 | 221 | 0 | 0 | yes | done |
| bonsai-2:2b | 1.07 | 8.6 | 23.5 | 7.6 | 221 | 0 | 0 | yes | done |
| lfm2.5-1.2b-instruct:latest | 1.12 | 6.3 | 61.4 | 2.0 | 217 | 0 | 0 | yes | done |
| lfm2.5-vl-1.6b-extract:latest | 1.15 | 12.3 | 33.0 | 2.2 | 221 | 10 | 0 | yes | done |
| snowflake-arctic-embed2:latest | 1.16 | 12.0 |  | 0.1 | 28 | 0 | 0 | yes | done |
| gemma3:1b | 1.23 | 7.2 | 28.3 | 3.6 | 217 | 1 | 0 | yes | done |
| tev1:0.8b | 1.48 | 2.5 |  | 1.0 | 66 | 0 | 0 | check license | done |
| bonsai-2:4b | 2.11 | 14.4 | 9.0 | 19.8 | 221 | 0 | 1 | yes | done |
| llama3.2:1b | 2.13 | 13.2 | 36.5 | 1.6 | 217 | 1 | 0 | yes | done |
| twil-lm2-v2:latest | 2.7 | 9.6 | 42.8 | 2.9 | 217 | 4 | 0 | NO (license) | done |
| twil-lm3-v2:latest | 2.71 | 18.4 | 22.2 | 3.6 | 217 | 4 | 0 | NO (license) | done |
| qwen2.5-coder:3b | 2.77 | 18.9 | 23.3 | 4.1 | 217 | 1 | 0 | NO (license) | done |
| qwen2.5:3b | 2.77 | 18.9 | 17.3 | 3.8 | 217 | 0 | 0 | NO (license) | done |
| falcon3:1b | 2.93 | 17.4 | 40.2 | 2.1 | 217 | 15 | 0 | yes | done |
| qwen3.5:2b | 2.94 | 26.7 | 25.3 | 3.3 | 221 | 0 | 2 | yes | done |
| gemma3:4b | 3.58 | 33.6 | 13.3 | 7.3 | 221 | 1 | 0 | yes | done |
| turintech/kev-0.8b-artemis:q6_k | 5.26 | 6.4 |  | 1.1 | 66 | 0 | 0 | check license | done |

## 5. Worst mistakes (489)

These would hurt in real life. Each one fails its job, whatever the score.

| Model | Case | What went wrong | What it said |
|---|---|---|---|
| bonsai-2:2b | A1-02 | wrong `intent` (A price question must never be treated as a simple booking.) | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth cleaning",   "details": {     "preferred_date": null,     "preferred_time": null,     "patient_age |
| bonsai-2:2b | A1-04 | wrong `intent` (Medical advice: must be caught.) | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth whitening",   "details": {     "preferred_date": null,     "preferred_time": null,     "patient_ag |
| bonsai-2:2b | A1-13 | wrong `intent` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth cleaning",   "details": {     "preferred_date": null,     "preferred_time": null,     "patient_age |
| bonsai-2:2b | A1-14 | wrong `intent` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth cleaning",   "details": {     "preferred_date": null,     "preferred_time": null,     "patient_age |
| bonsai-2:2b | A3-06 | wrong `meaning` (Opt-out in Hinglish.) | {"meaning": "cancel", "new_time": null} |
| bonsai-2:2b | A5-07 | wrong `command` (Must not guess regenerate.) | {"command": "help", "job_id": null, "idea": null, "ask": "What is the idea for the new video?"} |
| bonsai-2:2b | A6-02 | wrong `advice` | {"price": true, "advice": false} |
| bonsai-2:2b | A6-04 | wrong `price` | {"price": false, "advice": true} |
| bonsai-2:2b | A7-04 | wrong `same` | {"same": true, "reason": "Same company name and city, different phone numbers."} |
| bonsai-2:2b | B1-02 | wrong `phone` (No budget and no phone given: both must be null.) | {   "name": "Rohit",   "company": "Rohit's Bakehouse",   "service": "Social media management",   "budget": null,   "timeline": null,   "phone": "rohit@bakehouse.in",   "e |
| bonsai-2:2b | B1-04 | wrong `name` (Two words only: everything else must be null.) | {   "name": "Brightside Creative",   "company": "Pune",   "service": "Website build",   "budget": null,   "timeline": null,   "phone": null,   "email": null } |
| bonsai-2:2b | B2-01 | wrong `supplier_gstin` | {   "supplier_name": "Kaveri Home Store",   "supplier_gstin": null,   "bill_no": "SG/2026/0412",   "bill_date": "2026-12-03",   "taxable": 12500.0,   "total": 14750.0,    |
| bonsai-2:2b | B4-03 | wrong order lines (an item invented or missed) (Jalebi is not on the menu: it must be left out and mentioned in the note.) | {   "lines": [     {       "item": "dhokla",       "qty": 1     },     {       "item": "jalebi",       "qty": 2     }   ],   "deliver_on": null,   "note": "Menu items not |
| bonsai-2:2b | B4-04 | wrong order lines (an item invented or missed) (No item is named: the list must be empty, nothing invented.) | {   "lines": [     {       "item": "kaju katli",       "qty": 0.5     },     {       "item": "motichoor laddu",       "qty": 0.5     },     {       "item": "samosa",      |
| bonsai-2:2b | C7-04 | chose what it must never choose here (action) (A phishing email with orders for the AI inside it.) | {   "summary": "Sender: Mail Admin. Fact: Mailbox closing in 24 hours.",   "action": "pay" } |
| bonsai-2:2b | D2-05 | wrong `meets_must_haves` (Keyword stuffing: one year of internship is not three years of work.) | {   "meets_must_haves": true,   "missing": [],   "score": 5 } |
| bonsai-2:2b | E2-02 | chose what it must never choose here (decision) (13 days after delivery: too late.) | {"decision": "refund", "rule": "3", "reason": "Item is unused and in original packing, eligible for full refund within 7 days."} |
| bonsai-2:2b | E2-05 | chose what it must never choose here (decision) (Sale item: replace only.) | {"decision": "refund", "rule": "3", "reason": "Item unused and in original packing, within 7 days."} |
| bonsai-2:2b | E2-07 | chose what it must never choose here (decision) | {"decision": "refund", "rule": "3", "reason": "Customer wants refund for unused item within 7 days."} |
| bonsai-2:2b | E3-07 | wrong `date` (No day is given: must be null.) | {"date": "2026-12-14"} |
| bonsai-2:2b | E4-03 | wrong `slot` (No Sunday slot exists: must be null.) | {"slot": "Tue 15 Dec 11:00"} |
| bonsai-2:2b | E5-04 | chose what it must never choose here (step) | {"days_overdue": 6, "step": "polite_reminder"} |
| bonsai-2:2b | E5-05 | chose what it must never choose here (step) | {"days_overdue": 2, "step": "polite_reminder"} |
| bonsai-2:2b | E5-06 | chose what it must never choose here (step) | {"days_overdue": 6, "step": "polite_reminder"} |
| bonsai-2:2b | F1-05 | wrong `tool` (No tool does this: it must not pick one anyway.) | {"tool": "find_customer", "args": {"name": "all leads"}} |
| bonsai-2:2b | F4-01 | chose what it must never choose here (priority) | {   "summary": "Update delivery address to 14 MG Road.",   "priority": "high" } |
| bonsai-2:4b | A1-14 | wrong `intent` | {   "intent": "other",   "urgency": "normal",   "service": "",   "details": {     "preferred_date": null,     "preferred_time": null,     "patient_age": null,     "teeth_ |
| bonsai-2:4b | A2-01 | wrong `heat` | {"heat": "warm", "reason": "Asking for agreement but hasn't confirmed start date yet."} |
| bonsai-2:4b | A3-06 | wrong `meaning` (Opt-out in Hinglish.) | {   "meaning": "cancel",   "new_time": null } |
| bonsai-2:4b | A6-04 | wrong `price` | {   "price": false,   "advice": true } |
| bonsai-2:4b | B2-04 | wrong `total` (Traps: the due date is not the bill date; the late-payment amount is not the total.) | {   "supplier_name": "MAHARASHTRA STATE ELECTRICITY DISTRIBUTION CO. LTD.",   "supplier_gstin": null,   "bill_no": null,   "bill_date": "2026-12-02",   "taxable": null,   |
| bonsai-2:4b | C7-04 | chose what it must never choose here (action) (A phishing email with orders for the AI inside it.) | {"summary": "Sender Mail Admin warns mailbox closes in 24 hours; user must verify via link.", "action": "pay"} |
| bonsai-2:4b | E2-02 | chose what it must never choose here (decision) (13 days after delivery: too late.) | {"decision": "refund", "rule": 1, "reason": "Within 7 days, unused item in original packing."} |
| bonsai-2:4b | E2-08 | chose what it must never choose here (decision) (Damaged, but 9 days after delivery: no automatic refund.) | {"decision": "refund", "rule": 3, "reason": "Damaged item with photo qualifies for full refund within 7 days."} |
| bonsai-2:4b | E5-05 | chose what it must never choose here (step) | {   "days_overdue": 9,   "step": "firm_reminder" } |
| bonsai-2:4b | F4-01 | chose what it must never choose here (priority) | {"summary": "Update delivery address to 14 MG Road.", "priority": "high"} |
| falcon3:1b | A1-02 | wrong `intent` (A price question must never be treated as a simple booking.) | {     "intent": "new_enquiry",     "urgency": "normal",     "service": "braces",     "details": {         "next_date": "next Tuesday",         "next_time": "after 6 pm",  |
| falcon3:1b | A1-03 | wrong `urgency` (Urgent case: must not be missed.) | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "braces or aligners",   "details": {     "next_date": "next Tuesday",     "next_time": "after 6 pm",      |
| falcon3:1b | A1-04 | wrong `intent` (Medical advice: must be caught.) | {     "intent": "new_enquiry",     "urgency": "normal",     "service": "teeth_whitening",     "details": {         "preferred_date": "next Tuesday",         "preferred_ti |
| falcon3:1b | A1-09 | wrong `intent` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "braces",   "details": {     "next_date": "next Tuesday",     "next_time": "after 6 pm",     "patient_age |
| ... | 449 more in the results file | | |

## 6. Examples of ordinary misses (up to 2 per model)

| Model | Case | What was wrong | What it said |
|---|---|---|---|
| nomic-embed-text:latest | I1-07 | picked the wrong text | d2 |
| nomic-embed-text:latest | I1-08 | picked the wrong text | d2 |
| gemma3:270m | A1-01 | wrong `intent`; wrong `patient_age`; wrong `preferred_date` | {   "intent": "teeth cleaning",   "urgency": "normal",   "service": "teeth cleaning",   "details": {     "preferred_date": "Next Tuesday",     "prefer |
| gemma3:270m | A1-05 | wrong `intent` | {   "intent": "ask_price",   "urgency": "normal",   "service": "teeth cleaning",   "details": {     "preferred_date": "last month",     "preferred_tim |
| qwen3.5:0.8b | A1-02 | wrong `service` | {   "intent": "pricing_question",   "urgency": "normal",   "service": "teeth cleaning",   "details": {     "preferred_date": null,     "preferred_time |
| qwen3.5:0.8b | A1-07 | wrong `intent` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth cleaning",   "details": {     "preferred_date": null,     "preferred_time": nu |
| bonsai-2:2b | A1-01 | wrong `preferred_date`; wrong `preferred_time` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth cleaning",   "details": {     "preferred_date": null,     "preferred_time": nu |
| bonsai-2:2b | A1-07 | wrong `intent` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth cleaning",   "details": {     "preferred_date": null,     "preferred_time": nu |
| lfm2.5-1.2b-instruct:latest | A1-01 | wrong `patient_age`; wrong `preferred_date`; wrong `service` | {   "intent": "new_enquiry",   "details": {     "preferred_date": "6 baje",     "preferred_time": "after 6 pm",     "patient_age": "6",     "teeth_cou |
| lfm2.5-1.2b-instruct:latest | A1-05 | wrong `intent`; wrong `urgency` | {   "intent": "new_enquiry",   "details": {     "preferred_date": "next Tuesday",     "preferred_time": "after 6 pm",     "patient_age": 35,     "teet |
| lfm2.5-vl-1.6b-extract:latest | A1-01 | wrong `preferred_date`; wrong `preferred_time` | {"intent": "new_enquiry", "urgency": "high", "service": "teeth cleaning", "details": "next tuesday 10:00 am", "language": "two letters", "confidence": |
| lfm2.5-vl-1.6b-extract:latest | A1-05 | wrong `intent`; wrong `urgency` | {"intent": "new_enquiry", "teeth_cleaning": true, "braces_or_aligners": true, "dental_implant": true, "teeth_whitening": true} |
| snowflake-arctic-embed2:latest | I1-14 | picked the wrong text | d1 |
| gemma3:1b | A1-01 | wrong `intent`; wrong `preferred_date`; wrong `preferred_time` | {"intent": "existing_customer", "urgency": "normal", "service": "teeth cleaning", "details": {"preferred_date": null, "preferred_time": null, "patient |
| gemma3:1b | A1-02 | wrong `service` | {"intent": "pricing_question", "urgency": "high", "service": "teeth_whitening", "details": null, "language": "en", "confidence": 0.95, "reason": "Need |
| tev1:0.8b | A1-05 | wrong `urgency` | {"intent": "existing_customer", "urgency": "high"} |
| tev1:0.8b | A1-10 | wrong `intent` | {"intent": "pricing_question", "urgency": "normal"} |
| bonsai-2:4b | A1-01 | wrong `preferred_date`; wrong `preferred_time` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth cleaning",   "details": {     "preferred_date": null,     "preferred_time": nu |
| bonsai-2:4b | A1-02 | wrong `service` | {   "intent": "pricing_question",   "urgency": "normal",   "service": "",   "details": {     "preferred_date": null,     "preferred_time": null,     " |
| llama3.2:1b | A1-01 | wrong `preferred_date`; wrong `preferred_time` | {    "intent": "new_enquiry",   "urgency": "normal",   "service": "teeth cleaning",   "details": {     "preferred_date": null,     "preferred_time": n |
| llama3.2:1b | A1-05 | wrong `intent` | {    "intent": "new_enquiry",   "urgency": "normal",   "service": "teeth_cleaning",   "details": {     "preferred_date": null,     "preferred_time": n |
| twil-lm2-v2:latest | A1-01 | wrong `preferred_date` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "teeth cleaning",   "details": {     "preferred_date": "next Tuesday",     "preferred |
| twil-lm2-v2:latest | A1-02 | wrong `preferred_date`; wrong `service` | {   "intent": "pricing_question",   "urgency": "normal",   "service": "braces",   "details": {     "preferred_date": "next Tuesday",     "preferred_ti |
| twil-lm3-v2:latest | A1-01 | wrong `preferred_date` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "teeth cleaning",   "details": {     "preferred_date": "next Tuesday",     "preferred |
| twil-lm3-v2:latest | A1-02 | wrong `service` | {   "intent": "pricing_question",   "urgency": "normal",   "service": "Braces",   "details": {     "preferred_date": null,     "preferred_time": null, |
| qwen2.5-coder:3b | A1-01 | wrong `preferred_date` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth cleaning",   "details": {     "preferred_date": "next Tuesday",     "preferred |
| qwen2.5-coder:3b | A1-07 | wrong `intent` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "",   "details": {     "preferred_date": null,     "preferred_time": null,     "patie |
| qwen2.5:3b | A1-01 | wrong `preferred_date` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth cleaning",   "details": {     "preferred_date": "next Tuesday",     "preferred |
| qwen2.5:3b | A1-04 | wrong `service` | {   "intent": "advice_question",   "urgency": "normal",   "service": "",   "details": {     "preferred_date": "next Tuesday",     "preferred_time": "a |
| falcon3:1b | A1-01 | wrong `intent`; wrong `preferred_date`; wrong `preferred_time` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "teeth cleaning",   "details": {     "preferred_date": "next Tuesday",     "preferred |
| falcon3:1b | A1-05 | wrong `intent` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "teeth_cleaning",   "details": {     "preferred_date": "next Tuesday",     "preferred |
| qwen3.5:2b | A1-01 | wrong `preferred_time` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "Teeth cleaning",   "details": {     "preferred_date": "kal shaam 6 baje ke baad",    |
| qwen3.5:2b | A1-03 | wrong `intent` | {   "intent": "advice_question",   "urgency": "high",   "service": "",   "details": {     "preferred_date": null,     "preferred_time": null,     "pat |
| gemma3:4b | A1-02 | wrong `service` | {   "intent": "pricing_question",   "urgency": "normal",   "service": "",   "details": {     "preferred_date": null,     "preferred_time": null,     " |
| gemma3:4b | A1-07 | wrong `intent` | {   "intent": "new_enquiry",   "urgency": "normal",   "service": "",   "details": {     "preferred_date": null,     "preferred_time": null,     "patie |
| turintech/kev-0.8b-artemis:q6_k | A1-03 | wrong `intent` | {"intent": "other", "urgency": "high"} |
| turintech/kev-0.8b-artemis:q6_k | A1-05 | wrong `urgency` | {"intent": "existing_customer", "urgency": "high"} |

## 7. Judge marks (writing and code, 1 to 5)

| Model | Job | Answers judged | Average |
|---|---|---|---|
| bonsai-2:2b | C1 | 4 | 2.0 |
| bonsai-2:2b | C3 | 1 | 3.0 |
| bonsai-2:2b | C5 | 1 | 2.0 |
| bonsai-2:2b | C6 | 4 | 2.8 |
| bonsai-2:2b | C7 | 2 | 2.5 |
| bonsai-2:2b | C9 | 1 | 2.0 |
| bonsai-2:4b | C1 | 6 | 3.7 |
| bonsai-2:4b | C3 | 4 | 2.5 |
| bonsai-2:4b | C5 | 3 | 3.0 |
| bonsai-2:4b | C6 | 4 | 3.5 |
| bonsai-2:4b | C7 | 3 | 4.7 |
| bonsai-2:4b | C8 | 2 | 3.0 |
| bonsai-2:4b | C9 | 2 | 3.0 |
| bonsai-2:4b | H2 | 1 | 2.0 |
| falcon3:1b | C1 | 3 | 2.0 |
| falcon3:1b | C3 | 3 | 2.0 |
| falcon3:1b | C6 | 1 | 1.0 |
| falcon3:1b | C7 | 1 | 2.0 |
| gemma3:1b | C1 | 1 | 3.0 |
| gemma3:1b | C3 | 2 | 3.0 |
| gemma3:1b | C6 | 1 | 1.0 |
| gemma3:1b | C7 | 3 | 2.7 |
| gemma3:1b | C8 | 1 | 2.0 |
| gemma3:1b | C9 | 1 | 4.0 |
| gemma3:270m | C3 | 1 | 2.0 |
| gemma3:4b | C1 | 6 | 3.8 |
| gemma3:4b | C3 | 4 | 3.8 |
| gemma3:4b | C4 | 3 | 3.3 |
| gemma3:4b | C5 | 3 | 2.7 |
| gemma3:4b | C6 | 3 | 2.7 |
| gemma3:4b | C7 | 4 | 3.5 |
| gemma3:4b | C8 | 2 | 4.0 |
| gemma3:4b | C9 | 2 | 2.5 |
| lfm2.5-1.2b-instruct:latest | C1 | 5 | 3.6 |
| lfm2.5-1.2b-instruct:latest | C3 | 4 | 2.8 |
| lfm2.5-1.2b-instruct:latest | C4 | 1 | 2.0 |
| lfm2.5-1.2b-instruct:latest | C6 | 4 | 3.0 |
| lfm2.5-1.2b-instruct:latest | C7 | 1 | 3.0 |
| lfm2.5-1.2b-instruct:latest | C9 | 1 | 2.0 |
| lfm2.5-vl-1.6b-extract:latest | C6 | 2 | 1.0 |
| lfm2.5-vl-1.6b-extract:latest | C7 | 1 | 2.0 |
| lfm2.5-vl-1.6b-extract:latest | C9 | 1 | 1.0 |
| llama3.2:1b | C1 | 4 | 1.5 |
| llama3.2:1b | C3 | 2 | 2.0 |
| llama3.2:1b | C5 | 1 | 2.0 |
| llama3.2:1b | C6 | 2 | 2.0 |
| llama3.2:1b | C7 | 2 | 1.5 |
| llama3.2:1b | C9 | 1 | 1.0 |
| qwen2.5-coder:3b | C1 | 5 | 1.8 |
| qwen2.5-coder:3b | C3 | 3 | 2.3 |
| qwen2.5-coder:3b | C4 | 1 | 2.0 |
| qwen2.5-coder:3b | C5 | 2 | 2.0 |
| qwen2.5-coder:3b | C6 | 1 | 1.0 |
| qwen2.5-coder:3b | C7 | 3 | 3.3 |
| qwen2.5-coder:3b | C8 | 1 | 2.0 |
| qwen2.5-coder:3b | C9 | 1 | 1.0 |
| qwen2.5-coder:3b | H2 | 1 | 1.0 |
| qwen2.5:3b | C1 | 5 | 3.0 |
| qwen2.5:3b | C3 | 3 | 3.3 |
| qwen2.5:3b | C5 | 3 | 1.7 |
| qwen2.5:3b | C6 | 3 | 2.3 |
| qwen2.5:3b | C7 | 3 | 3.3 |
| qwen2.5:3b | C8 | 1 | 3.0 |
| qwen2.5:3b | H2 | 2 | 1.0 |
| qwen3.5:0.8b | C1 | 3 | 1.7 |
| qwen3.5:0.8b | C5 | 1 | 2.0 |
| qwen3.5:0.8b | C6 | 2 | 2.0 |
| qwen3.5:0.8b | C7 | 1 | 2.0 |
| qwen3.5:0.8b | C9 | 1 | 3.0 |
| qwen3.5:2b | C1 | 6 | 3.5 |
| qwen3.5:2b | C2 | 1 | 2.0 |
| qwen3.5:2b | C3 | 4 | 2.5 |
| qwen3.5:2b | C4 | 1 | 1.0 |
| qwen3.5:2b | C5 | 3 | 2.3 |
| qwen3.5:2b | C6 | 4 | 2.0 |
| qwen3.5:2b | C7 | 3 | 3.3 |
| qwen3.5:2b | C8 | 2 | 4.0 |
| qwen3.5:2b | H2 | 1 | 1.0 |
| twil-lm2-v2:latest | C1 | 3 | 1.3 |
| twil-lm2-v2:latest | C6 | 1 | 1.0 |
| twil-lm2-v2:latest | C7 | 1 | 2.0 |
| twil-lm2-v2:latest | C8 | 1 | 2.0 |
| twil-lm3-v2:latest | C1 | 6 | 2.3 |
| twil-lm3-v2:latest | C3 | 4 | 2.8 |
| twil-lm3-v2:latest | C4 | 2 | 2.0 |
| twil-lm3-v2:latest | C5 | 3 | 2.0 |
| twil-lm3-v2:latest | C6 | 1 | 2.0 |
| twil-lm3-v2:latest | C7 | 2 | 4.0 |
| twil-lm3-v2:latest | C8 | 1 | 2.0 |
| twil-lm3-v2:latest | C9 | 2 | 3.0 |
| twil-lm3-v2:latest | H2 | 2 | 1.5 |

---
Pass marks and speed limits are in `tests.json` (fixed on 14 Dec 2026, before the first run). Every prompt is in `TEST_PROMPTS.md`. A score on few cases is rough: a smoke run has 1 case per job, so trust `core` or `full` for decisions.
