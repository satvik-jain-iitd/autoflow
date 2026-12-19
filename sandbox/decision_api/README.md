# Decision models in place of gpt-oss-20b

Question (Satvik, 19 Dec 2026): replace the text model (gpt-oss-20b) with a decision model wherever one can do the job,
find every decision model API and its price, and say which is the cheapest that works. Include our own kev on the box.

A **decision model** (also "System One") does not write. It gets the message and typed questions (pick one from a
list, yes or no, a score, copy the exact words) and answers each with probabilities. Output tokens are free; you pay
only for the words sent in.

## Where a decision model can take gpt-oss-20b's place

| AI step | Used by | What it returns today | Decision model? |
|---|---|---|---|
| CORE SUB 53 Classify Message | SAL-1 | intent, urgency, service, the exact words of each detail, language | **Yes, all of it**: choice, yes/no, choice, copy-words, choice |
| SUP2 SUB 10 Label | SUP-2 | topic, urgency | **Yes, all of it**: choice, yes/no |
| CORE SUB 59 Read Document | FIN-2 | bill number, bill date, total | **Yes**: copy-words, date, number |
| OPS-5 Read the application | OPS-5 | for each point the CV shows, the sentence that proves it | **Yes**: yes/no per point, copy-words with its place in the CV |
| MKT-3 Check by rules (model part) | MKT-3 | tone or claim problems, the exact words, a fix | **Partly**: the problem and the words yes; the fix is writing (a person writes it, or a text model) |
| MKT-1 pick moments | MKT-1 | the best segments and a 4 to 9 word title | **Partly**: picking yes; the title is writing |
| MKT-5 observations | MKT-5 | three written sentences | No: writing |
| CORE SUB 54 Write Message | SAL-1 to 4, SUP-1 to 5, FIN-1, FIN-3, OPS-2, OPS-4, OPS-5 | subject and two sentences | No: writing |
| CORE SUB 68 Transcribe | MKT-1 | text from audio (Whisper) | No: not a text model |

## Decision model APIs and prices (USD per million input tokens, read live on 19 Dec 2026)

| Model | Where | Price | Notes |
|---|---|---|---|
| Perplexity Decider Flash v1.3 | OpenRouter `:free` | 0 | free route: the provider may keep the text, so demo data only |
| Perplexity Decider v1.3 | OpenRouter `:free` | 0 | same |
| kev-0.8b (`turintech/kev-0.8b-artemis:q6_k`) | our Oracle box, Ollama | 0 | not reachable from the cloud workspace (needs SSH from the Mac); 14 Dec box test: 80% on intent, 2 worst |
| Perplexity Decider Flash v1.2 | OpenRouter | 0.01 | direct Perplexity API about the same |
| Perplexity Decider v1.2 | OpenRouter | 0.02 | |
| Cloudflare Clef-flash | OpenRouter (DeepInfra 0.0342, Cloudflare 0.038), Cloudflare Workers AI direct | 0.034 to 0.038 | open weights; Workers AI gives a small free daily allowance |
| TypeSafe Jev 1.14 | OpenRouter, TypeSafe direct | 0.042 | closed, hosted only; no free tier |
| Kev-4B | OpenRouter (SiliconFlow) | 0.042 | open weights (Apache 2.0), 8,192 token limit |
| Microsoft Decision 1.1 | OpenRouter (Azure) | 0.042 | |
| Liquid d1-ultra | OpenRouter | 0.042 | |
| Upstage Solar Decide Flash | OpenRouter | 0.05 | |
| OpenAI GPT-6 Luna Decisions | OpenRouter | 0.10 | |
| Cloudflare Clef | OpenRouter (DeepInfra 0.192), Cloudflare 0.24 | 0.19 to 0.24 | |

For comparison, gpt-oss-20b on Groq's paid plan is 0.17 in and 0.36 out.

## The test

- Same messages as the gpt-oss-20b test: the locked 205-message SAL-1 exam (`sandbox/examples_pilot`, checked by sha256)
  and the SUP-2 held-back sets B and C (70 messages).
- The decision model takes exactly the place of the text model. The workflow's own rule node runs first, and the
  workflow's own check node runs after (scored with `../api_ladder/steps.js score`), so the result is what the
  workflow would do.
- **Pass marks, the same ones gpt-oss-20b must meet, fixed before any run and not moved:**
  - SAL-1 sort: at least 179 of 205 right (87.3%) and no more than 1 worst mistake.
  - SUP-2 topic: at least 57 of 70 right (81.4%).
- Ladder, cheapest first; the next model only for a step the one before did not pass:
  free Flash v1.3, free v1.3, (kev-0.8b on the box, from the Mac), Flash v1.2, v1.2, Clef-flash, then the 0.042 group.

## Cost guards

`dm_check.py` refuses a model that is not on the price list, refuses a paid run when the live price is higher than the
list, stops when a free model is charged, has one money cap for all models together (default 0.30 USD), a daily call
cap per model, a STOP file, waits out HTTP 429, and never asks a message twice. `python3 test_dm_check.py` proves
each guard (it fails when a guard is switched off with `DM_DISABLE_GUARD`).

## Run

```
python3 -I test_dm_check.py
OPENROUTER_API_KEY=... python3 -I dm_check.py run --step sal1 --model perplexity/pplx-decider-flash-v1.3:free \
    --requests ../api_ladder/results/2026-12-18_sal1_sort_newbuild/requests.jsonl --out results/sal1
node ../api_ladder/steps.js score sal1 results/sal1 results/sal1/dm_<model>.jsonl
```

Our kev on the box (from the Mac only, at a quiet hour, one call at a time; nothing is installed or changed):

```
ssh -i ~/.ssh/oracle_new -N -L 11435:127.0.0.1:11434 opc@80.225.198.184 &
python3 -I dm_check.py run --step sal1 --model turintech/kev-0.8b-artemis:q6_k --base http://127.0.0.1:11435 \
    --requests ../api_ladder/results/2026-12-18_sal1_sort_newbuild/requests.jsonl --out results/sal1
```

## Results, 19 Dec 2026 (real money spent: 0.0011 USD, about Rs 0.09)

| Step | Pass mark | Free Flash v1.3 (0 USD) | Paid Flash v1.2 (0.01 USD per million) | gpt-oss-20b, same messages |
|---|---|---|---|---|
| SAL-1 sort, 205 exam messages | 179 right, at most 1 worst | 198 right (96.6%), **2 worst: NOT PASSED** | 184 right (89.8%), 1 worst: **PASSED** | 90 of the first 93 right, 0 worst (run not finished) |
| SUP-2 topic, 70 messages | 57 right | 67 right (95.7%): **PASSED** | 67 right (95.7%): **PASSED** | not run yet |
| FIN-2 bill number, date, total: all 65 demo bills, as if the rules found nothing (195 fields) | none: a capability check | 187 right, **0 wrong**, 8 left empty (an empty field goes to a person) | cannot copy words | not run |
| OPS-5 points the rubric's words missed, 52 CVs (210 points) | none: a capability check | 25 right points added, **0 wrong**, 34 missed | cannot copy words | not run |

- Both SAL-1 worst mistakes of free Flash v1.3 had low confidence (0.44 and 0.45). Every other answer was right or a known
  exam conflict (three "wholesale price list" messages that the key calls new_enquiry; gpt-oss missed the same three).
- Free Decider v1.3 (not Flash): 34 of 34 right, 0 worst, but its free route answered about one call a minute (HTTP 429),
  so it was stopped at 34 of 205. Too slow to judge or to use.
- Only Perplexity's v1.3 models answer copy-words questions (`extract_text`). Every other decision model on OpenRouter
  (Flash v1.2, v1.2, Clef-flash, Jev 1.14, Kev-4B, Microsoft Decision 1.1, Liquid d1-ultra) refuses them with HTTP 400. So
  with those models SAL-1 gets the label, urgency and service, but not the customer's details (date, time and so on).
- Speed: about 150 ms a call (p95 250 ms) on Flash v1.3. Size: SAL-1 about 750 input tokens a call, SUP-2 about 300.
- Cost of 1,000 SAL-1 sorts: free Flash v1.3 0; Flash v1.2 about 0.005 USD; the 0.042 group about 0.03 USD;
  gpt-oss-20b on Groq's paid plan about 0.14 USD.
- The ladder stopped at the first paid model that passed (Flash v1.2), as agreed, so Clef-flash, Jev, Kev-4B,
  Microsoft and Liquid were not scored.
- kev-0.8b on our box was not run: the box is reachable only by SSH from the Mac.

## Mix: the decision model when it is sure, gpt-oss-20b when it is not (19 Dec 2026)

Satvik: "haan theek h chalao ye mix wala test". Rule: if the decision model's confidence in the label is below 0.5, the
workflow uses gpt-oss-20b's answer instead. Same locked exam, same pass mark. Real money spent: 0 (the 10 gpt-oss answers
that were missing came from the free Groq plan; the other answers were already saved). `mix.py` builds the mix.

| Mix | Asked gpt-oss | Right | Worst | Verdict |
|---|---|---|---|---|
| free Flash v1.3 + gpt-oss-20b | 12 of 205 (6%) | 200 (97.6%) | 0 | PASSED |
| paid Flash v1.2 + gpt-oss-20b | 19 of 205 (9%) | 188 (91.7%) | 0 | PASSED |

- Flash v1.3 mix, the 5 left wrong: the 3 "wholesale price list" messages (the known key conflict), law E-0009
  (gpt-oss's answer) and H-DEN-10 (the workflow's own advice cue). gpt-oss alone was 90 of 93 on its unfinished run.
- Flash v1.2 mix: 15 of its 17 wrong are new enquiries it called price questions. That is the safe direction: they wait
  for approval; no worst mistake.
- Honest note: 0.5 was picked after seeing that both worst mistakes were at 0.44 and 0.45. It is the natural "not sure"
  line, but it should be checked once on messages that were not in this exam before it goes into a build.
- Cost of 1,000 sorts: v1.2 mix about 0.018 USD (Rs 1.7) at paid prices; v1.3 mix 0 on the free routes. gpt-oss-20b
  alone on the paid plan: about 0.14 USD (Rs 13).

## The mix in the build (19 Dec 2026, Satvik: "plan ko adjust kro ki saare options rhen ... execute kro")

Built: CORE SUB 71 Decision Call, and four new nodes in CORE SUB 53 and SUP2 SUB 10 (commit `b81ec39`). One setting,
`settings.decision.route`, picks the route for each setup: `off` (text model only), `box` (a local model in Ollama: the
Oracle box, the laptop or a client's own server) or `api` (OpenRouter decisions). Shipped `off`. Tests red then green:
decision 22 of 22, nodes 211 of 211, systems 1434 of 1434, canvas layout PASS 150 on both builds.

Replay of saved answers through the new build's own nodes (`mix_steps.js`; no model called):

| Route (decision model) | Copies words? | SAL-1 exam, 205 | Asked the text model | SUP-2, 70 | Asked the text model |
|---|---|---|---|---|---|
| Free Flash v1.3 | yes | 200 right, 0 worst: PASSED | 12 (6%) | 67 right: PASSED | 1 |
| Paid Flash v1.2 (same logic as Kev and Tev) | no | 198 right, 0 worst: PASSED | 158 (77%): 139 because a detail had to be copied | 67 right: PASSED | 0 |
| gpt-oss-20b alone (finished today) | - | 198 right, 0 worst: PASSED | 205 (100%) | - | - |

So for SAL-1 the speed gain needs a decision model that copies words; Kev and Tev cannot, and with them three in four
enquiries still go to the text model. For SUP-2 every route answers almost everything without the text model.

**Fresh check of the 0.5 line** (`fresh/`, 100 new enquiries written and locked by sha256 before the first run, commit
`b81ec39`): free Flash v1.3 route, **95 of 100 right, 0 worst: PASSED** (pass mark 87.3% and at most 1 worst). Every one of
the 96 messages the rules left was answered by the decision model (lowest confidence 0.53), and its own label was right on
all 96. The 5 misses are the workflow's own cue rules in Check answer raising a label to one that needs approval (a supplier
"at lower cost", "what should I do now", "can I interview your founder"): the safe direction, and those rules are on the
do-not-touch list.

Spend today on this part: the decision models 0.0011 USD; gpt-oss-20b for the answers the replays still needed
on the paid route, 27 calls 0.0039 USD (inside the 0.50 USD cap Satvik allowed for testing). Total for the day: about 0.005 USD (Rs 0.48).

## Kev and Tev on the Oracle box, untrained (19 Dec 2026, run by Claude Code from the Mac)

Box: Ollama 0.40.16, 13.7 GB free before the test. Nothing was installed or changed; both models were already there
(`tev1:0.8b` is the 833 MB q8_0 file). Results in `results/box_speed/`, `results/box_sal1/`, `results/box_sup2/`.

| | Tev1-0.8B (q8_0) | Kev-0.8B (q6_k) |
|---|---|---|
| Memory in `ollama ps` | 1.6 GB | 5.6 GB |
| First call with loading | 18.3 s | 10.2 s |
| One SAL-1 message, median / p90 (205 messages) | 2.9 s / 3.2 s | 3.8 s / 4.1 s |
| One SUP-2 message, median / p90 | 1.9 s / 7.6 s | 2.4 s / 2.6 s |
| SAL-1 exam alone (pass 179, at most 1 worst) | 179 right, 17 worst: NOT PASSED | 153 right, 24 worst: NOT PASSED |
| SAL-1 exam in the mix, new build | 194 right, **4 worst: NOT PASSED**; decided 46, text model 159 | 198 right, 0 worst: PASSED, but sure on only 11 of 205 (text model 194): no gain |
| SUP-2 alone (pass 57) | 61: PASSED | 63: PASSED |
| SUP-2 in the mix, new build | 61: PASSED; text model 2 | 67: PASSED; text model 19 |

For comparison on the same SUP-2 set: gpt-oss-20b alone 68 of 70 (finished today on the paid route), Flash v1.2 on the API
67 of 70 with no text-model call, at about 0.15 s a message.

Verdict by the rules fixed before the run: a 4B model is not tried. Both 0.8B models already take 3 to 4 s a SAL-1
message on the box's CPU, above the 3 s line set for a 4B, and a 4B does several times more work per answer. So only
0.8B models are used on the box. Untrained, neither is good enough for SAL-1 (Tev makes confident worst mistakes, Kev is
almost never sure); both are good enough for SUP-2. Tev1's licence is still unchecked, so it is not for client work yet.
Next: train Kev-0.8B (open trainer, Apache-2.0) on our own labelled data and test it again on the same exam.
