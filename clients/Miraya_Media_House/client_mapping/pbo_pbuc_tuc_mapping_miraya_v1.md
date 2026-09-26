# Miraya Media House — PBO / PBUC / TUC Master Mapping v1.0

> **Client:** Miraya Media House (dog-food client — Miraya is its own first client)
> **Vertical:** Influencer Marketing
> **Ref. blueprint:** `industry_verticals/influencer_marketing/blueprint_template.md` v2.0
> **Last updated:** 2026-05-19

---

## Status Key

`Draft` → `Designed` → `Built` → `Deployed` → `Live` → `Deprecated`

---

## PBO-1: Accelerate Client Acquisition

### PBUC-1.1: Automated Lead Generation & Scoring

| TUC ID | TUC Name | n8n Workflow ID | Status | Owner | Success Metric | Notes |
|---|---|---|---|---|---|---|
| TUC-1.1a | RSS Lead Ingest — India (Scout-IN) | `XOFPMkibQe89piKo` | **Live** | Aurora R1 | ≥1 new lead/day from Inc42/Entrackr/YourStory | Active, 4h schedule |
| TUC-1.1b | RSS Lead Ingest — US (Scout-US) | `gyNptHuJpIc3M3UN` | **Live** | Aurora R1b | ≥1 new lead/day from TechCrunch/ProductHunt | Active, 6h schedule |
| TUC-1.1c | AI Lead Scoring | `MIRAYA-PBO1-TUC1.1c` | **Live** | Satvik | Score <30s per article | Cerebras llama3.1-8b via llm_pool |
| TUC-1.1d | Dedup & Sync to Google Sheet | (PBO1 suite) | **Live** | Satvik | Sheet row appended <2 min | Dedup on URL key |

### PBUC-1.2: Personalized Outreach at Scale

| TUC ID | TUC Name | n8n Workflow ID | Status | Owner | Success Metric | Notes |
|---|---|---|---|---|---|---|
| TUC-1.2a | Scrape Deep Lead Context | (PBO1 suite) | **Live** | Satvik | Context stored <5 min | Agent Browser (non-LinkedIn) |
| TUC-1.2b | Generate Personalized Draft | `qdu12hT5mYFGJSIz` | **Live** | Aurora R2 | Draft ready <45s per lead | Polls every 30min for undrafted hot leads |
| TUC-1.2c | Dispatch to Review Queue | (PBO1 suite) | **Live** | Satvik | Telegram card sent <10s | Sanika reviews in founders group |
| TUC-1.2d | Execute Approved Send | (PBO1 suite) | **Live** | Satvik | Email sent <60s of approval | Approval callback wired in Aurora R0 — approve/skip updates scout_leads status |

### PBUC-1.3: Engagement Tracking & Follow-ups

| TUC ID | TUC Name | n8n Workflow ID | Status | Owner | Success Metric | Notes |
|---|---|---|---|---|---|---|
| TUC-1.3a | Ingest Incoming Replies | `7d950YmQBE6vs9b4` | **Live** | Aurora R3 | Raw email stored <1 min | Gmail Trigger polls every 15min; stores to aurora_email_threads |
| TUC-1.3b | Classify Reply Intent | `7d950YmQBE6vs9b4` | **Live** | Aurora R3 | Intent tag <30s | Cerebras llama3.1-8b via ai_classify sub; labels: interested/not_interested/auto_reply/question/neutral |
| TUC-1.3c | Alert Founder on Hot Reply | `7d950YmQBE6vs9b4` | **Live** | Aurora R3 | TG alert <30s of positive intent | Fires on: interested, question |

---

## PBO-2: Streamline Creator Matching

### PBUC-2.1: Creator Roster Database Management

| TUC ID | TUC Name | n8n Workflow ID | Status | Owner | Success Metric | Notes |
|---|---|---|---|---|---|---|
| TUC-2.1 | Creator Roster DB | (PBO2 suite) | **Live** | Satvik | Creator row stored <5s | MongoDB `creators` collection |

### PBUC-2.2: Semantic Creator-to-Brand Matching

| TUC ID | TUC Name | n8n Workflow ID | Status | Owner | Success Metric | Notes |
|---|---|---|---|---|---|---|
| TUC-2.2a | Creator Embeddings | (PBO2 suite) | **Live** | Satvik | 768-dim embedding stored <10s | Ollama nomic-embed-text on Oracle VM. 10 seed creators embedded. |
| TUC-2.2b | Brand-Creator Semantic Match | (PBO2 suite) | **Live** | Satvik | Top 5 matches returned <3s | MongoDB vector search (cosine) |

### PBUC-2.3: Automated Pitch Deck Generation

| TUC ID | TUC Name | Status | Owner | Notes |
|---|---|---|---|---|
| TUC-2.3 | Auto-generate pitch outline | `bG2Gv9nQgyYQ5gxj` | **Live** | Satvik | Pitch markdown sent to Telegram + stored to MongoDB | Webhook: miraya-tuc-2-3-pitch-outline. Input: brand_name, brief, budget_inr, campaign_type |

---

## PBO-3: Optimize Campaign Execution

### PBUC-3.1: Content Approval Workflows

| TUC ID | TUC Name | n8n Workflow ID | Status | Owner | Success Metric | Notes |
|---|---|---|---|---|---|---|
| TUC-3.1 | Content Approval Routing | (PBO3 suite) | **Live** | Satvik | Approval card sent <10s | Telegram inline keyboard |

### PBUC-3.2: Automated KPI Reporting

| TUC ID | TUC Name | n8n Workflow ID | Status | Owner | Success Metric | Notes |
|---|---|---|---|---|---|---|
| TUC-3.2 | Weekly KPI Report | (PBO3 suite) | **Live** | Satvik | Report sent Mon 9am | Pulls from Postgres + MongoDB |

---

## PBO-4 / PBO-5 / PBO-6: Advanced / Upsell

| TUC ID | TUC Name | Status | Notes |
|---|---|---|---|
| TUC-4.1 | Predictive ROI Modeling | **Draft** | Phase 2. Requires 3+ months campaign data. |
| TUC-4.2 | Competitor Campaign Hijacking | **Draft** | Phase 2. Requires social monitoring API. |
| TUC-5.1 | UGC Repurposing Pipeline | **Draft** | Phase 2. Postiz + ffmpeg on Oracle VM. |
| TUC-5.2 | Multi-Language Localization | **Draft** | Phase 2. HeyGen API. |
| TUC-6.1 | Closed-Loop Attribution | **Draft** | Phase 2. Shopify + Stripe webhook. |

---

## Aurora Control Plane

| Component | Workflow ID | Status | Notes |
|---|---|---|---|
| Aurora R0 — Telegram Router | `zx6oPBksmQnbQdTy` | **Live** | Group: `-1003399716516`. Commands: /brief /queue /draft /status /help + NL routing to 12 employees |
| Aurora R1 — Scout-IN | `XOFPMkibQe89piKo` | **Live** | Same as TUC-1.1a |
| Aurora R1b — Scout-US | `gyNptHuJpIc3M3UN` | **Live** | Same as TUC-1.1b |
| Aurora R2 — Drafter | `qdu12hT5mYFGJSIz` | **Live** | Same as TUC-1.2b |
| Aurora R3 — ReplyTracker | `7d950YmQBE6vs9b4` | **Live** | TUC-1.3a/b/c — Gmail poll → classify → founder alert |

---

## Sub-Workflows

| Sub-Workflow | Webhook Slug | Status |
|---|---|---|
| LLM Pool | `miraya-sub-llm-call-pool` | Live |
| Mongo Insert | `miraya-sub-mongo-raw-insert` | Live |
| TG Approval | `miraya-sub-tg-approval` | Live |
| Sheet Upsert | `miraya-sub-sheet-upsert` | Live |
| AI Classify | `miraya-sub-ai-classify` | Live |

---

## Signed-Off Gates

| Gate | Status | Date |
|---|---|---|
| PBO-1 TUC discovery call sign-off | ✅ Done | 2026-05-19 (internal) |
| PBO-2 TUC discovery call sign-off | ✅ Done | 2026-05-19 (internal) |
| PBO-3 TUC discovery call sign-off | ✅ Done | 2026-05-19 (internal) |
| PBO-4/5/6 — Phase 2 scope | ⏳ Pending | Target: post Phase 1 revenue proof |

---

_Generated by AutoFlow Agent v9 — 2026-05-19_
