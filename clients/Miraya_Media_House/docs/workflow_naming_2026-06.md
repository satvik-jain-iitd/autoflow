# Miraya n8n Workflows — Naming & Organisation (2026-06-06)

37 workflows renamed to self-explanatory emoji + plain English names, grouped by
functional **tags** (`Miraya` + category). Rename is display-name only — workflows
are called by **ID / webhook path**, so logic/connections/webhooks are unchanged.
Old TUC-code names live in backups: `deployed_workflows/_backups_2026-06-06_rename/`.

## Emoji legend
🧠 routing/AI · 🎯 lead-gen · ✉️📧📨📥 outreach/email · 🔥 alert · ✅ approval ·
🤝 creator · 📝 pitch · 📊 reporting · 🔄 sync · 📄 sheet · 🔧 config · ⚙️ shared sub · 🧪 eval

## Groups (tag) → workflows

**Control** — `🧠 Aurora — Telegram Command Router` (R0)

**Lead-Gen** — `🎯 Scout Leads — India (SerpAPI)` (R1) · `🎯 Scout Leads — US (SerpAPI)` (R1b) ·
`🎯 News Lead Ingest — Inc42` (1.1) · `🎯 News Lead Ingest — HN + ProductHunt` (1.1a) ·
`🎯 Lead Scoring (fit grade)` (1.1b) · `📄 Lead → Google Sheet Sync` (1.1d) ·
`🎯 LinkedIn People Discovery — SerpAPI (v1)` (1.1e) · `🎯 LinkedIn People Discovery — SerpAPI (v2)` (1.1f)

**Outreach** — `✉️ Outreach Draft Generator` (R2) · `📨 Reply Tracker & Intent` (R3) ·
`📥 LinkedIn CSV Ingest` (1.2a) · `✉️ Outreach Draft Generation` (1.2b) ·
`✅ Draft Approval (Sanika)` (1.2c) · `📧 Send Outreach Email (Gmail)` (1.2d) ·
`📥 Inbound Email Poll (Gmail)` (1.3a) · `🧠 Reply Intent Classifier` (1.3b) ·
`🔥 Hot Reply Alert → Telegram` (1.3c)

**Creator** — `🤝 Creator Roster Import` (2.1a) · `🤝 Creator Embeddings (vectors)` (2.2a) ·
`🤝 Brand ↔ Creator Match` (2.2b) · `📝 Pitch Outline Generator` (2.3)

**Content** — `✅ Content Approval` (3.1a) · `🔄 Content Decision Sync` (3.1b) · `📊 Weekly KPI Report` (3.2)

**Observability** — `📊 Daily Pipeline Health Dashboard`

**Config** — `🔧 Config — LLM Pool (keys/priority)`

**Infra (shared subs)** — `⚙️ [Sub] Manual Lead Capture` · `⚙️ [Sub] AI Classify` ·
`⚙️ [Sub] LLM Call Pool` · `⚙️ [Sub] Mongo Raw Insert` · `⚙️ [Sub] Observability Logger` ·
`⚙️ [Sub] Scout → Captures` · `⚙️ [Sub] Google Sheet Upsert` · `⚙️ [Sub] Telegram Approval`

**Eval (inactive by design)** — `🧪 [Eval] Intent Classify` · `🧪 [Eval] Lead Scoring`

## Note on EVAL workflows
The two EVAL workflows **cannot be "active"** — n8n rejects activation ("no trigger node").
They use a special `evaluationTrigger` and run **on-demand from n8n's Evaluations tab**
(Run Evaluation), not via schedule/webhook. Both are fully wired:
- Intent Classify → DataTable `mir_eval_intents`, metrics: intent_accuracy, high_confidence_rate
- Lead Scoring → DataTable `mir_eval_leads`, metrics: is_qualified_accuracy, score_range_check
They measure AI accuracy against labelled test sets — run them when validating classifier/scorer quality.

## v1 vs v2 LinkedIn Discovery
`(v1)` = old TUC1.1e (insert→upsert fixed), `(v2)` = TUC1.1f-REBORN. Both work (upsert by url,
idempotent). v2 is canonical; v1 kept as redundant backup. Consolidate later if desired.

## n8n Folder structure (project: Satvik Jain personal, IW9uQ1V084WZWfb2)

```
Miraya/
├── Aurora              (1)  — Telegram command router
├── Lead Generation     (8)  — scouts, news ingest, scoring, discovery, sheet sync
├── Outreach            (9)  — drafts, approval, email send/poll, reply track, alerts
├── Creator Matching    (4)  — roster, embeddings, brand↔creator match, pitch
├── Content             (3)  — content approval, decision sync, weekly KPI
├── Observability       (1)  — daily health dashboard
├── Config              (1)  — LLM pool config
├── Sub-workflows       (8)  — shared subs (ai-classify, llm-pool, mongo, sheet, telegram, obs-log...)
└── Evaluations         (2)  — intent + lead-scoring eval harnesses (run via Evaluations tab)
```
Folder = workflow's category tag. Legacy PBO1/2/3 folders removed. Reorg script:
`autoflow_core/scripts/reorg_folders.py` (uses /rest session API + tag→folder map).
