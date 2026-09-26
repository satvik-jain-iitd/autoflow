# SIT — System Integration Test Template — v1.0

> End-to-end test across multiple TUCs for influencer marketing automation.
> Feeds `production_sit.py`. Output is the demo's evidence pack.

---

**Client:** `{{Client_Name}}`
**SIT Run Date:** `{{YYYY-MM-DD}}`
**SIT Version:** `v{{X}}`

## Scenario Chain A: Lead Acquisition Pipeline

`Lead lands via RSS/PH → enriched → scored → synced to tracker`

### TUC Chain

| Step | TUC ID | TUC Name | Trigger | Mock Data Volume |
|------|--------|----------|---------|-----------------|
| 1 | TUC-1.1a | Ingest RSS Lead Data | Schedule (08:00 UTC) | 5 RSS items across 2 feeds |
| 2 | TUC-1.1b | Ingest Product Hunt Data | Schedule (09:00 UTC) | 5 PH products |
| 3 | TUC-1.1c | Execute AI Lead Scoring | DB Event (MongoDB insert) | 10 scored records |
| 4 | TUC-1.1d | Deduplicate & Sync to Tracker | DB Event (Postgres insert) | 10 tracker rows |

## Scenario Chain B: Creator Matching Pipeline

`Creator matched to brand brief → proposal generated`

### TUC Chain

| Step | TUC ID | TUC Name | Trigger | Mock Data Volume |
|------|--------|----------|---------|-----------------|
| 1 | TUC-2.2a | Generate Creator Embeddings | DB Event (New creator) | 5 creator profiles |
| 2 | TUC-2.2b | Execute Semantic Brand Search | Webhook (Brief submitted) | 3 campaign briefs |
| 3 | TUC-2.3a | Generate Client Proposal Deck | Webhook (Brief submitted) | 3 proposal decks |

## Scenario Chain C: Content Approval Pipeline

`Content drafted → approval requested → approved → published`

### TUC Chain

| Step | TUC ID | TUC Name | Trigger | Mock Data Volume |
|------|--------|----------|---------|-----------------|
| 1 | TUC-3.1a | Request Content Approval | Webhook (Content submitted) | 3 approval requests via Telegram |
| 2 | TUC-3.1b | Process Approval Decision | Telegram Callback | 3 callback responses |
| 3 | TUC-5.1b | Schedule Repurposed UGC to Social | DB Event (Metadata ready) | 3 Postiz schedules |

## Environment

- n8n instance: `{{sandbox_url}}`
- Credentials: Sandbox set (suffixed `-SANDBOX`)
- MongoDB collection: `sit.{{client}}.{{run_date}}`
- Postgres database: `sit_{{client}}`
- Telegram bot: `@{{client}}_sit_bot`
- Postiz sandbox: `{{postiz_sandbox_url}}`

## Step-by-Step Expected Behaviour

### Chain A — Lead Acquisition

#### Step 1: TUC-1.1a — RSS Lead Ingestion
- [ ] Schedule trigger fires at configured cron time
- [ ] RSS feeds fetched successfully (define {{N}} RSS feed URLs)
- [ ] All 5 items parsed and inserted into `rss_lead_data`
- [ ] Checkpoint: verify 5 documents in `rss_lead_data` collection

#### Step 2: TUC-1.1b — Product Hunt Ingestion
- [ ] Schedule trigger fires after RSS ingest
- [ ] Product Hunt API returns 5 products
- [ ] Items inserted into `producthunt_lead_data`
- [ ] Checkpoint: verify 5 documents in `producthunt_lead_data`

#### Step 3: TUC-1.1c — AI Lead Scoring
- [ ] MongoDB trigger picks up new RSS + PH documents
- [ ] AI Agent scores each lead (0-100) with reasoning
- [ ] Leads below {{threshold_score}} skipped
- [ ] Scored leads inserted into `scored_leads` table
- [ ] Checkpoint: verify 6-10 records in `scored_leads` (some may be below threshold)

#### Step 4: TUC-1.1d — Deduplicate & Sync to Tracker
- [ ] Postgres trigger picks up new scored leads
- [ ] Duplicates checked against existing tracker rows
- [ ] New rows upserted into tracker sheet
- [ ] Checkpoint: verify tracker sheet has 6-10 rows

### Chain B — Creator Matching

#### Step 1: TUC-2.2a — Creator Embeddings
- [ ] New creator profile inserted → DB event triggered
- [ ] Embedding vector generated via LLM
- [ ] Vector stored in `creator_embeddings` collection
- [ ] Checkpoint: verify 5 embedding vectors

#### Step 2: TUC-2.2b — Semantic Brand Search
- [ ] Brand brief webhook triggered with campaign parameters
- [ ] Semantic search returns top-3 matching creators per brief
- [ ] Match score and reasoning returned
- [ ] Checkpoint: verify 3 briefs each return 3 creator matches

#### Step 3: TUC-2.3a — Proposal Generation
- [ ] Proposal generation webhook fires after match
- [ ] Google Slides deck created with brand + creator data
- [ ] Deck shared with configured email
- [ ] Checkpoint: verify 3 slide decks created in Google Drive

### Chain C — Content Approval

#### Step 1: TUC-3.1a — Approval Request
- [ ] Content submitted via webhook
- [ ] Telegram card sent to brand manager with Approve/Reject/Revise buttons
- [ ] Card includes content preview and creator name
- [ ] Checkpoint: verify Telegram messages delivered to brand manager chat

#### Step 2: TUC-3.1b — Approval Decision
- [ ] Brand manager clicks "Approve" button
- [ ] Telegram callback received and processed
- [ ] Status updated in Postgres `content_approvals` table
- [ ] Checkpoint: verify status updated for all 3 test decisions

#### Step 3: TUC-5.1b — Schedule to Social
- [ ] Approved content triggers Postiz scheduling
- [ ] Content queued in Postiz with correct platform mapping
- [ ] Execution completes within 120s
- [ ] Checkpoint: verify 3 items scheduled in Postiz dashboard

## Performance Bar

| Metric | Target | Actual |
|--------|--------|--------|
| Chain A total execution time | < 10 min | |
| Chain B total execution time | < 10 min | |
| Chain C total execution time | < 5 min | |
| Per-TUC latency (p95) | < 60s | |
| Error rate (all chains) | 0% | |
| Telegram callback response time | < 5s | |
| AI scoring latency per lead | < 30s | |
| Proposal deck generation time | < 10 min | |

## Rollback Plan (if SIT fails)

1. Identify failing TUC(s) and chain
2. Check n8n execution logs for error details
3. Revert to last known-good workflow JSON from `deployed_workflows/influencer/`
4. Fix workflow → re-import JSON → re-test affected chain
5. If critical path fails (Chain A or credential-dependent): postpone demo, notify consultant
6. If sandbox data is corrupted: `db.sit.{{client}}.{{run_date}}.drop()` → re-seed
7. If Telegram bot is unresponsive: regenerate bot token via BotFather, update n8n credential

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
