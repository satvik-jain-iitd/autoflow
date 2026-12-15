# System 1 decision models, local or API, and fine-tuning our own (14 Dec 2026)

Research for Satvik's workflows. Read with `oracle_model_guide.md` (which model for which job) and
`claude/ai_task_catalog_2026-12-14.md` (every AI job in his systems). Project copy: `claude/system1_decision_models_2026-12-14.md`.

---

## 1. Local or API: decide by what the job needs, not by habit

Satvik's rule (14 Dec 2026): an API with a key is allowed. A local model is used only when it meets the job's
non-functional needs (speed, time limit, quality, privacy). The reason comes from how urgent and how critical the job is,
and whether it must run now or can run slowly in the background.

Ask these five questions for every AI job, in this order:

| # | Question | Answers and what they mean |
|---|---|---|
| 1 | **Who waits for the answer?** | **Now** (a person is in a chat, form or Telegram, wants an answer in under 3 s) / **Soon** (a reply goes out after a person approves it; under 2 minutes is fine) / **Later** (background, nightly, batch; minutes or hours are fine) |
| 2 | **What breaks if the answer is wrong?** | **High** (money, legal words, a message to a customer, anything that cannot be undone) / **Medium** (a label or a route that a person sees later) / **Low** (an internal summary or digest) |
| 3 | **Whose data is it?** | **Client's personal data** (names, phones, messages, CVs, bills) / **Miraya's own or public data** |
| 4 | **How many a day?** | a few / hundreds / thousands |
| 5 | **Does a local model pass the test?** | measured on our demo set with a pass mark fixed first, and its time per call measured on the box |

Then pick the **first** option that meets all of them:

| Order | Option | Use it when |
|---|---|---|
| 1 | Rules, word lists, code | the answer follows from fixed words or numbers. Always first; always for money, dates and sending |
| 2 | **Local System 1** (a decision model, or embeddings + a learned head; section 2) | a label, yes/no or score. Fast enough for "Now" if the model stays loaded |
| 3 | Local small text model (1B to 2B) | writing or pulling fields, "Soon" or "Later" |
| 4 | Local 4B text model | judging and harder writing, "Later" only |
| 5 | **API System 1** (Jev, Kev-4B, Clef-flash) | a label or score that must be fast and the local one failed the test or is too slow. Very cheap |
| 6 | API text model (OpenRouter and others) | writing or judging that no local model passes |

Fixed limits on top:

- **High** criticality: the model never acts alone. Rules decide, the model suggests, a person approves (house rule: Sanika approves every outreach).
- **Client's personal data to an API:** only with Satvik's yes for that client, demo data first (India's DPDP rules apply). Free API endpoints may keep the text.
- **"Now" jobs** cannot wait for a model to load (the 2B text model takes about 27 s the first time). Use rules or a System 1 model, or keep the model loaded.
- **"Later" jobs** run on the box even when slow, one at a time, outside the 09:25 to 09:40 IST window.

---

## 2. What "System 1" models are (as of December 2026)

A **System 1 model** (also "decision model" or "typed decision model") does not write text. You give it the **state**
(a message, an email, a JSON record) and **typed questions**: a choice from a list, a yes/no, or a score. In one pass it
returns a probability for every allowed answer plus a confidence. Your workflow acts on the answer, or sends low-confidence
cases to a person. A **System 2** model is a normal text model that writes or thinks step by step.

So: **System 1 decides, System 2 writes.** Most of Satvik's AI jobs are decisions (catalog A1, A2, A5, C2, C3).

The category started on 18 Sep 2026 with TypeSafe's Jev. Within weeks there were open models, a shared API shape
(`POST /v1/systemone`), and support in Ollama (from version 0.35, 28 Sep 2026) and llama.cpp (2 Oct 2026).

### 2a. Options that could run on the Oracle box (open weights, small enough)

| Model | Maker | Size | Base | License | Notes |
|---|---|---|---|---|---|
| **Kev-0.8B** | Jared Palmer | 0.8B (+ small adapter and head) | Qwen3.5-0.8B (the same family already on the box) | Apache 2.0 | Smallest Kev. An Ollama build exists (`turintech/kev-0.8b-artemis`, 620 MB, Q6_K). Kev's own tests: 0.829 on its development set |
| **Tev1 0.8B** | Together AI | 0.8B | Qwen3.5 | check before use | One of the first three decision models in Ollama's library (`tev1:0.8b`) |
| **Kev-4B** | Jared Palmer | 4B | Qwen3.5-4B | Apache 2.0 | Recommended start of the Kev family; at the 4B limit, so slower on the box. GGUF: `ggml-org/Kev-4B-GGUF` |
| **GLiNER2.5-Decide** | Fastino | 340M encoder (DeBERTa-v3-large) | - | Apache 2.0 | Runs on CPU (167 ms on a 48-core CPU). English only. Needs Python `gliner2`, not Ollama |
| **Laya** (English / multilingual) | Convai Innovations | 421M / 322M encoders (ModernBERT / mmBERT) | - | Apache 2.0 | Weak without training: its own card calls it a base to specialise, not a ready decision engine. **Satvik ran a Laya service on the box before** (127.0.0.1:8000, Inbox Triage credential "Laya - Local"; its key was retired on 6 Oct 2026) |
| **Embeddings + a learned head** | (method) | uses `snowflake-arctic-embed2` or `nomic-embed-text`, **already on the box** | - | Apache 2.0 | **No new model at all.** Turn each text into numbers, train a small classifier on our labelled examples, apply it in an n8n Code node |

Too big for the box: Clef (27B), Clef-flash (9B), Kev-9B, Nimble 9B.

### 2b. Options through an API (fast and very cheap; the data leaves the box)

| Model | Who | Price (Dec 2026) | Notes |
|---|---|---|---|
| **Jev** 1.14 | TypeSafe | USD 0.042 per million input tokens, output free | The first System 1 model. 70 to 500 ms per call (vendor figure). No free tier on the direct API |
| **Kev-4B** | OpenRouter | about USD 0.01 to 0.042 per million input tokens | Same request as Jev; open weights, so it can be moved local later |
| **Clef-flash** | Cloudflare Workers AI | USD 0.038 per million input tokens; 10,000 free "neurons" a day per account | Open weights (Qwen3.5-9B base); best open model family in the XDecideBench study |
| pplx-decider, GPT-6 Luna Decisions, Microsoft-Decision-1, Liquid d1 | various | various | Hosted only |

Cost example: a 300-token message with 3 questions is about 400 input tokens. 1,000 such decisions = 0.4 million tokens
= about USD 0.02 on Jev. Price is not the issue; privacy and the extra internet hop are.

### 2c. What the research says (cautions)

- **Zero-shot is not enough for hard labels.** Swapping a decision model (Jev, no training) into 46 published tasks: it
  matched the paper's own fine-tuned method on 12, mostly simple yes/no or plainly named labels. With **500 labelled
  examples**, a LoRA fine-tune closed 97% of the gap, a fine-tuned encoder 59%, and tuning the questions plus calibration 72%.
- **Languages:** confidence thresholds set on English data let through 8 to 12% errors in German and French, and more in
  less common languages. Hindi was the weakest language for the Qwen backbones. **Set our thresholds on our own Hinglish data.**
- Rankings change from test to test; a leaderboard is a weak guide. Test on our own data.
- Choice questions get worse with many options (Laya's maker: above about 20; Ollama allows 2 to 26 named options).
- Decision models can be fooled on purpose (JevBreak study); keep rules and a person on anything critical.

---

## 3. Fine-tuning our own model (free GPUs)

### 3a. Free GPU time (December 2026)

| Where | GPU | Allowance | Session limit | Notes |
|---|---|---|---|---|
| **Kaggle** | 2 x T4 (16 GB each). The P100 was retired on 15 Sep 2026 | about 30 hours a week, resets weekly | 12 hours | The most predictable. Idle sessions still use the quota: stop them |
| **Google Colab (free)** | 1 x T4 when free | not published | up to 12 hours | Stops when the tab closes; no scheduling |

That is enough: a 0.8B decision model on about 1,000 examples trains in well under an hour; an encoder classifier in minutes.

### 3b. Our labelled data (we already have a lot)

| Source | What it gives |
|---|---|
| AutoFlow demo sets with answer keys | SAL-1 (6 industries, intent, urgency, missing details, action), SUP-2 (80 + 40 + 30 messages), MKT-3 (84 drafts), OPS-5 (40 CVs), and more |
| Live runs, later | `core_decision_log` rows; every edit or rejection by the approver is a correct label |
| A teacher model | a big API model labels new, unlabelled messages; a person checks a sample. Demo or Miraya's own data only |

Rules: keep 20% back as an unseen test set; never train on `demo_data/sal1/interior_design`; fix the pass mark first.

### 3c. Three ways, cheapest first

1. **Embeddings + learned head (recommended first).** No GPU, no new model on the box. Use `snowflake-arctic-embed2`
   (already there, multilingual) to turn each labelled message into numbers; train a small logistic-regression classifier
   in Python (seconds, on a laptop or this workspace); store its weights as JSON; an n8n Code node scores new messages
   and returns a label with a probability. Low probability goes to the existing model or a person.
2. **Fine-tune a small decision model.** Unsloth's `FastDecisionModel` adds a decision head to Qwen3.5-0.8B (the Kev
   recipe; others reached 73 to 77% on the public typed-decisions set with about 1,000 examples, and it trains on a 4 GB GPU).
   Train on Kaggle, export a GGUF with the head, serve it on the box with Ollama's `/v1/systemone`.
   Needs: Ollama 0.35 or newer on the box, and **Satvik's yes for one new small model** (about 0.6 GB; rule 3 of the model guide).
3. **Fine-tune an encoder classifier** (mmBERT-small, 140M, multilingual including Hindi). Very fast, but it needs a
   separate Python service on the box, like the old Laya one. Use only if 1 and 2 fall short.

### 3d. How the Kaggle part works (keys stay on Satvik's laptop)

1. The training notebook and data are prepared in the repo (data without personal details).
2. Satvik runs `kaggle kernels push` from his laptop (his `~/.kaggle/kaggle.json` stays there; never pasted in chat),
   or opens the notebook on kaggle.com and presses Run, with GPU T4 x2 on.
3. When it finishes, `kaggle kernels output` downloads the model and the test scores.
4. The scores are checked against the pass mark here before anything goes near the box.

This cloud workspace cannot reach Kaggle directly (its network allows only package sites and GitHub), so the run is started from his side.

---

## 4. Decisions waiting for Satvik

1. Agree the five questions in section 1 as the rule for every new AI job.
2. Allow the first pilot: **embeddings + learned head** for SAL-1 intent and SUP-2 topic, on the demo sets, compared
   with `qwen3.5:2b` on right %, seconds per call and low-confidence share. No new model, nothing changes on the server.
3. Later, after the pilot: Ollama 0.35+ on the box (check `ollama --version` first; an update restarts Ollama, so it needs a haan
   and a quiet hour) and one new 0.8B decision model, if the pilot shows a gap that only a decision model closes.
4. An API System 1 option for "Now" jobs (Jev or Kev-4B through OpenRouter, or Clef-flash through Cloudflare): needs a key, demo data first.

---

## Sources

- Decision models: https://openrouter.ai/typesafe/jev-1.13, https://www.requesty.ai/blog/typesafe-jev-explained,
  https://developers.cloudflare.com/changelog/post/2026-10-01-clef-workers-ai/, https://developers.cloudflare.com/workers-ai/platform/pricing/,
  https://huggingface.co/jaredpalmer/kev-4b, https://raw.githubusercontent.com/jaredpalmer/kev/main/README.md,
  https://ollama.com/turintech/kev-0.8b-artemis, https://modelsystem.one/news/ollama-systemone-decision-models/,
  https://www.marktechpost.com/2026/09/24/fastino-releases-gliner2-5-decide-a-340m-open-weight-decision-model-that-runs-on-cpu/,
  https://laya.studio/learn/modernbert, https://dev.to/techaiwire/layas-typed-decisions-explained-2h7g
- Studies: XDecideBench https://arxiv.org/pdf/2611.01370; fine-tuned classifiers vs decision models https://arxiv.org/pdf/2611.20191
- Encoders and few-shot: https://github.com/jhu-clsp/mmBERT, https://huggingface.co/docs/setfit/conceptual_guides/setfit,
  https://fastino.ai/blog/gliner2
- Fine-tuning: https://unsloth.ai/docs/get-started/unsloth-notebooks, https://github.com/jayvir-git/training-own-decisions-model,
  https://developers.googleblog.com/en/own-your-ai-fine-tune-gemma-3-270m-for-on-device/
- Free GPUs: https://fastero.com/blog/kaggle-vs-colab, https://miniaitools.com/news/kaggle-guide-free-gpu-and-perks-2026/
