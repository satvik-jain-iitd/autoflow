# WORKFLOW_CATALOG.md — Miraya Media House

This document provides a comprehensive inventory of the 37 n8n workflows that power the AutoFlow system.

**Last Indexed**: 2026-06-06
**n8n Project**: Satvik Jain personal (`IW9uQ1V084WZWfb2`)

---

## 1. Summary by Folder

| Folder | Workflows | Purpose |
|:---|:---|:---|
| **Lead Generation** | 8 | Discovery and ingestion of brand and founder leads. |
| **Outreach** | 9 | Draft generation, approvals, and email monitoring. |
| **Creator Matching** | 4 | Creator roster management, embeddings, and matching. |
| **Content** | 3 | Content drafting, approval, and weekly reports. |
| **Observability** | 1 | Health monitoring and daily diagnostics. |
| **Config** | 1 | System-wide configuration (e.g., LLM Pool). |
| **Sub-workflows** | 9 | Reusable infra logic (Mongo, Sheets, LLM, etc.). |
| **Aurora (Control)** | 1 | The "Aurora" Telegram Command Router. |
| **Evaluations** | 2 | Inactive workflows for testing classifier accuracy. |

---

## 2. Catalog (37 Workflows)

| Workflow Name | ID | Folder | Active | Trigger | Webhook Path | Creds | Purpose |
|:---|:---|:---|:---:|:---|:---|:---|:---|
| 🎯 News Lead Ingest — HN + PH | `JY6buwwrDHlaTgXk` | Lead-Gen | ✅ | schedule: 1h | — | — | Ingests tech leads from HackerNews and ProductHunt RSS. |
| 🎯 News Lead Ingest — Inc42 | `S8mQanGs1z1y6RDN` | Lead-Gen | ✅ | schedule: 6h | — | — | Ingests Indian startup news leads from Inc42. |
| 🎯 Scout Leads — India (SerpAPI) | `XOFPMkibQe89piKo` | Lead-Gen | ✅ | schedule: 6h | — | SerpAPI, Mongo | Discovers Indian D2C founders via SerpAPI niche search. |
| 🎯 Scout Leads — US (SerpAPI) | `gyNptHuJpIc3M3UN` | Lead-Gen | ✅ | schedule: 6h | — | SerpAPI, Mongo | Discovers US-based D2C founders via SerpAPI niche search. |
| 🎯 Lead Scoring (fit grade) | `bYtadtyR7vSKbOJL` | Lead-Gen | ✅ | webhook POST | `miraya-tuc-1-1b-lead-scoring` | — | Uses AI to score lead fit based on headline/title. |
| 🎯 Lead → Google Sheet Sync | `sONVfyz4mm2UUQpo` | Lead-Gen | ✅ | webhook POST | `miraya-tuc-1-1d-sheet-sync` | — | Syncs new leads to the master Google Sheet. |
| 🎯 LinkedIn Discovery (v1) | `A997t2XiXwyhYREo` | Lead-Gen | ✅ | webhook POST | `miraya-serpapi-final` | SerpAPI, Mongo | Legacy search workflow (use v2 instead). |
| 🎯 LinkedIn Discovery (v2) | `pABbIf1rbRMKHfZp` | Lead-Gen | ✅ | webhook POST | `miraya-serpapi-live-v1` | SerpAPI, Mongo | High-fidelity people discovery engine. |
| ✉️ Outreach Draft Generation | `BJFlFg3r5GwvJZbe` | Outreach | ✅ | webhook POST | `miraya-tuc-1-2b-draft-gen` | — | Generates a single personalized email draft for a lead. |
| ✉️ Outreach Draft Generator | `qdu12hT5mYFGJSIz` | Outreach | ✅ | schedule: 30min | — | Mongo, Telegram | Batch generates drafts for new high-score leads from `scout_leads`. |
| ✅ Draft Approval (Sanika) | `2LpETu8YIei4ytrm` | Outreach | ✅ | telegram msg | `miraya-tuc-1-2c-send-approval` | Telegram | Sends an approval card to Telegram for human review. |
| 📧 Send Outreach Email (Gmail) | `XpbSrN8OvIh9a0DO` | Outreach | ✅ | webhook POST | `miraya-tuc-1-2d-gmail-send` | Gmail | Dispatches the final approved email via Gmail API. |
| 📥 Inbound Email Poll (Gmail) | `23Jvei9VybHv0fgV` | Outreach | ✅ | gmail poll | — | Gmail | Polls for new unread replies in the klickbae account. |
| 📨 Reply Tracker & Intent | `7d950YmQBE6vs9b4` | Outreach | ✅ | gmail poll | — | Gmail, Mongo, Telegram | Processes replies and alerts on positive intent. |
| 🧠 Reply Intent Classifier | `pN0Qg1BidavXOvGu` | Outreach | ✅ | webhook POST | `miraya-tuc-1-3b-intent-classify` | — | Classifies reply intent (POSITIVE / OOO / DEAD / QUESTION / UNSUB). |
| 🔥 Hot Reply Alert → Telegram | `5sOgVzVSb9NXriwa` | Outreach | ✅ | webhook POST | `miraya-tuc-1-3c-hot-reply-alert` | Telegram | Sends instant alert for positive intent replies. |
| 📥 LinkedIn CSV Ingest | `oYR5MbvxW0ecaUXY` | Outreach | ✅ | webhook POST | `miraya-tuc-1-2a-linkedin-csv` | — | Processes LinkedIn CSV exports for lead ingestion. |
| 🤝 Creator Roster Import | `ou5qhTkwe2Q37UKx` | Creator | ✅ | webhook POST | `miraya-tuc-2-1a-creator-paste` | — | Imports raw creator data from WhatsApp/Paste. |
| 🤝 Creator Embeddings (vectors) | `cfdWoArqtPYkXQfo` | Creator | ✅ | webhook POST | `miraya-tuc-2-2a-creator-embeddings` | Mongo | Generates vector embeddings for creator niches. |
| 🤝 Brand ↔ Creator Match | `WYiObRsoh2cgoUbc` | Creator | ✅ | webhook POST | `miraya-tuc-2-2b-brand-match` | Mongo | Matches a brand brief to the top 5 creators. |
| 📝 Pitch Outline Generator | `bG2Gv9nQgyYQ5gxj` | Creator | ✅ | webhook POST | `miraya-tuc-2-3-pitch-outline` | Telegram | Generates a campaign pitch outline for a brand. |
| ✅ Content Approval | `HzsZxV6TyefZbbtz` | Content | ✅ | webhook POST | `miraya-tuc-3-1a-content-approval` | — | Handles Telegram-based content approval flow. |
| 🔄 Content Decision Sync | `Sho97UE7oUNYGTCk` | Content | ✅ | webhook POST | `miraya-tuc-3-1b-content-decision` | — | Syncs approval status to Google Sheets/DB. |
| 📊 Weekly KPI Report | `C3Gr6WNwJPFcrlcG` | Content | ✅ | schedule | — | Mongo, Telegram | Generates weekly KPI analytics report (Fridays 09:00 IST). |
| 📊 Daily Health Dashboard | `AsCVIy615B33VEil` | Observability | ✅ | schedule: 9am | — | Mongo, Telegram | Daily diagnostic health report for the founder group. |
| ⚙️ Config — LLM Pool | `EPYTY25cRxlz2MmK` | Config | ✅ | webhook POST | `miraya-config-llm-pool` | — | Centralizes LLM vendor priority and routing. |
| ⚙️ [Sub] LLM Call Pool | `vNwoFT1HqXHKKyHL` | Sub-workflows | ✅ | webhook POST | `miraya-sub-llm-call-pool` | — | Executes an LLM call using the centralized pool. |
| ⚙️ [Sub] AI Classify | `2Fr743BnSmCfvKlm` | Sub-workflows | ✅ | webhook POST | `miraya-sub-ai-classify` | — | Generic intent classification utility. |
| ⚙️ [Sub] Telegram Approval | `GkAvz3eg5KF4ERS4` | Sub-workflows | ✅ | webhook POST | `miraya-sub-telegram-approval` | Telegram | Reusable Telegram interactive approval card. |
| ⚙️ [Sub] Mongo Raw Insert | `T7wTP3FMD7evEtQc` | Sub-workflows | ✅ | webhook POST | `miraya-sub-mongo-raw-insert` | Mongo | Standardized raw document insertion in MongoDB. |
| ⚙️ [Sub] Google Sheet Upsert | `sdBfMv9w41zeonXs` | Sub-workflows | ✅ | webhook POST | `miraya-sub-sheet-upsert` | GSheets | Standardized upsert logic for Google Sheets. |
| ⚙️ [Sub] Manual Lead Capture | `4h4C2XnLCWDXOYUx` | Sub-workflows | ✅ | webhook GET | `miraya-manual-capture` | Mongo | Webhook for manual lead entry. |
| ⚙️ [Sub] Observability Logger | `iGbklJEtRY5YCKw8` | Sub-workflows | ✅ | webhook POST | `miraya-sub-obs-log` | Mongo | Unified event logging for monitoring system health. |
| ⚙️ [Sub] Scout → Captures | `k7xVIJ4hKR6y9yn0` | Sub-workflows | ✅ | webhook POST | `miraya-sub-scout-to-captures` | Mongo | Links scouts to historical captures. |
| 🧠 Aurora — Telegram Router | `zx6oPBksmQnbQdTy` | Aurora | ✅ | telegram msg | — | Mongo, Telegram | The main brain handling Telegram commands and routing. |
| 🧪 [Eval] Intent Classify | `MiAGOMZwxIxoMurY` | Evaluations | ❌ | eval trigger | — | — | Inactive: For testing classifier accuracy. |
| 🧪 [Eval] Lead Scoring | `ycCK3M7XiYO91bHt` | Evaluations | ❌ | eval trigger | — | — | Inactive: For testing scoring accuracy. |

---

## 3. Cross-References
- [DATA_MODEL.md](DATA_MODEL.md) — Collections read and written by these workflows.
- [CREDENTIALS.md](CREDENTIALS.md) — Details on the credentials used by these workflows.
- [OPS_RUNBOOK.md](OPS_RUNBOOK.md) — Maintenance and troubleshooting guides.
