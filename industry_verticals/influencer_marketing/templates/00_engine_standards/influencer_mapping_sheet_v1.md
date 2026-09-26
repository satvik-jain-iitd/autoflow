# PBO / PBUC / TUC Master Mapping Sheet — Influencer Marketing — v1.0

> Vertical-specific PBO/PBUC/TUC mapping for influencer marketing agencies.
> Companion document for the `.xlsx` master mapping sheet.
> Format: xlsx with the columns below. Engine reads via pandas.

## Columns

| # | Column | Description | Example |
|---|---|---|---|
| 1 | PBO ID | `PBO-{N}` | `PBO-1` |
| 2 | PBO Name | Business outcome | `Accelerate Client Acquisition (Revenue)` |
| 3 | PBUC ID | `{PBO ID}.{N}` | `PBO-1.1` |
| 4 | PBUC Name | Strategic capability | `Automated Lead Generation & Scoring` |
| 5 | TUC ID | `TUC-{PBUC ID}{letter}` | `TUC-1.1a` |
| 6 | TUC Name | Short descriptive name | `Ingest RSS Lead Data` |
| 7 | Trigger | How the workflow starts | `Schedule` |
| 8 | Action Stack | Comma-separated node types | `HTTP Request, MongoDB` |
| 9 | Success Metric | Measurable pass criterion | `Lead data ingested <60s` |
| 10 | Dev Hours Est | Estimated build time | `4` |
| 11 | Dev Hours Actual | Actual build time | `{{actual_hours}}` |
| 12 | Robustness Level | L1/L2/L3 | `L2` |
| 13 | Priority | Client priority for this PBUC | `High` |
| 14 | Owner | Who is responsible | `{{OwnerName}}` |
| 15 | Status | Current phase | `Draft` |
| 16 | Data Schema Link | Link to WDD with field definitions | `docs/wdd_TUC-1.1a_v1.md` |
| 17 | Signed-off Date | When client approved | `{{YYYY-MM-DD}}` |

## Allowed Status Values

`Draft` → `Designed` → `Built` → `Deployed` → `Live` → `Deprecated`

## Master Table

### PBO 1: Accelerate Client Acquisition (Revenue)

| PBUC ID | PBUC Name | Priority | TUC ID | TUC Name | Trigger | Action Stack | Success Metric | Est. Hours | Robustness |
|---|---|---|---|---|---|---|---|---|---|
| PBO-1.1 | Automated Lead Generation & Scoring | High | TUC-1.1a | Ingest RSS Lead Data | Schedule | HTTP Request, MongoDB | Lead data ingested <60s | 4 | L2 |
| PBO-1.1 | Automated Lead Generation & Scoring | High | TUC-1.1b | Ingest Product Hunt Data | Schedule | HTTP Request, MongoDB | Daily PH items ingested | 3 | L2 |
| PBO-1.1 | Automated Lead Generation & Scoring | High | TUC-1.1c | Execute AI Lead Scoring | DB Event (MongoDB insert) | AI Agent, Postgres | Lead scored <30s | 6 | L2 |
| PBO-1.1 | Automated Lead Generation & Scoring | High | TUC-1.1d | Deduplicate & Sync to Tracker | DB Event (Postgres insert) | Filter, Google Sheets | Sheet updated <60s | 3 | L1 |
| PBO-1.2 | Personalized Outreach at Scale | High | TUC-1.2a | Scrape Deep Lead Context | Webhook (Lead hot) | Agent Browser, MongoDB | Context scraped <5min | 8 | L2 |
| PBO-1.2 | Personalized Outreach at Scale | High | TUC-1.2b | Generate Personalized Draft | DB Event (Context ready) | AI Agent, MongoDB, Postgres | Draft generated <2min | 6 | L2 |
| PBO-1.2 | Personalized Outreach at Scale | High | TUC-1.2c | Dispatch to Review Queue | DB Event (Draft ready) | Telegram | Card sent <30s | 2 | L2 |
| PBO-1.2 | Personalized Outreach at Scale | High | TUC-1.2d | Execute Approved Send | Telegram Callback | Gmail/Agent Mail, Postgres | Email sent <2min | 4 | L2 |
| PBO-1.3 | Engagement Tracking & Follow-ups | Medium | TUC-1.3a | Ingest Incoming Replies | IMAP Read | MongoDB | Email ingested <5min | 4 | L2 |
| PBO-1.3 | Engagement Tracking & Follow-ups | Medium | TUC-1.3b | Classify Reply Intent | DB Event (New email) | AI Agent, Postgres | Intent tagged <30s | 5 | L2 |
| PBO-1.3 | Engagement Tracking & Follow-ups | Medium | TUC-1.3c | Alert Founder on Hot Reply | DB Event (Positive intent) | Telegram | Alert sent <10s | 2 | L2 |

### PBO 2: Streamline Creator Matching (Conversion)

| PBUC ID | PBUC Name | Priority | TUC ID | TUC Name | Trigger | Action Stack | Success Metric | Est. Hours | Robustness |
|---|---|---|---|---|---|---|---|---|---|
| PBO-2.1 | Creator Roster Database Management | High | TUC-2.1a | Ingest Creator from LinkedIn Outreach | Webhook | LinkedIn Snippet, Google Sheets, MongoDB | Creator ingested <5min | 5 | L1 |
| PBO-2.1 | Creator Roster Database Management | High | TUC-2.1b | Sync Roster Stats from Social Platforms | Schedule (weekly) | HTTP (Instagram/TikTok API), MongoDB | Stats refreshed for all creators | 4 | L2 |
| PBO-2.2 | Semantic Creator-to-Brand Matching | High | TUC-2.2a | Generate Creator Embeddings | DB Event (New creator) | Embeddings, MongoDB Atlas Vector | Embeddings computed <30s | 6 | L2 |
| PBO-2.2 | Semantic Creator-to-Brand Matching | High | TUC-2.2b | Execute Semantic Brand Search | Webhook | Vector Store Query | Top-5 matches <5s | 4 | L2 |
| PBO-2.3 | Automated Pitch Deck Generation | Medium | TUC-2.3a | Generate Client Proposal Deck | Webhook (Brief submitted) | AI Agent, Google Slides API | Deck generated <10min | 8 | L2 |

### PBO 3: Optimize Campaign Execution (Ops)

| PBUC ID | PBUC Name | Priority | TUC ID | TUC Name | Trigger | Action Stack | Success Metric | Est. Hours | Robustness |
|---|---|---|---|---|---|---|---|---|---|
| PBO-3.1 | Content Approval Workflows | High | TUC-3.1a | Request Content Approval | Webhook (Content submitted) | Telegram | Approval request sent <10s | 3 | L2 |
| PBO-3.1 | Content Approval Workflows | High | TUC-3.1b | Process Approval Decision | Telegram Callback | Postgres, Google Sheets | Status updated <10s | 3 | L2 |
| PBO-3.2 | Automated KPI Reporting | Medium | TUC-3.2a | Aggregate Campaign Metrics | Schedule (weekly) | MongoDB, Postgres, AI Agent | Report generated <5min | 5 | L2 |

### PBO 4: Advanced Predictive Intelligence (Upsell)

| PBUC ID | PBUC Name | Priority | TUC ID | TUC Name | Trigger | Action Stack | Success Metric | Est. Hours | Robustness |
|---|---|---|---|---|---|---|---|---|---|
| PBO-4.1 | Predictive ROI Modeling & Campaign Simulation | Low | TUC-4.1a | Aggregate Historical Campaign Data | Schedule | Postgres Query | Data aggregated <60s | 3 | L2 |
| PBO-4.1 | Predictive ROI Modeling & Campaign Simulation | Low | TUC-4.1b | Run Predictive ROI Simulation | Webhook | AI Agent, MongoDB, Slack | Prediction posted <5min | 8 | L3 |
| PBO-4.2 | Competitor Campaign Hijacking | Low | TUC-4.2a | Monitor Competitor Influencer Posts | Schedule | Agent Browser, AI Agent, MongoDB | Alerts sent <1h of detection | 10 | L2 |

### PBO 5: Content Scaling & Hyper-Localization (Upsell)

| PBUC ID | PBUC Name | Priority | TUC ID | TUC Name | Trigger | Action Stack | Success Metric | Est. Hours | Robustness |
|---|---|---|---|---|---|---|---|---|---|
| PBO-5.1 | AI-Powered UGC Repurposing Pipeline | Medium | TUC-5.1a | Generate Auto-Captions & Transcriptions | Webhook (Video) | AI Agent, MongoDB | Captions generated <10min | 6 | L2 |
| PBO-5.1 | AI-Powered UGC Repurposing Pipeline | Medium | TUC-5.1b | Schedule Repurposed UGC to Social | DB Event (Metadata ready) | Postiz API | Content scheduled <2min | 4 | L2 |
| PBO-5.2 | Multi-Language Video Localization | Low | TUC-5.2a | Trigger AI Video Translation | Webhook | HeyGen API | Translation job submitted <10s | 4 | L2 |
| PBO-5.2 | Multi-Language Video Localization | Low | TUC-5.2b | Store Localized Asset & Update CRM | Webhook (HeyGen callback) | S3, Postgres | Asset stored <60s | 4 | L2 |

### PBO 6: Financial Automation (Ops/Upsell)

| PBUC ID | PBUC Name | Priority | TUC ID | TUC Name | Trigger | Action Stack | Success Metric | Est. Hours | Robustness |
|---|---|---|---|---|---|---|---|---|---|
| PBO-6.1 | Closed-Loop Attribution & Smart Payouts | Medium | TUC-6.1a | Track Influencer Conversion via UTM | Shopify Webhook | IF (UTM check), Postgres | Attribution logged <2min | 6 | L3 |
| PBO-6.1 | Closed-Loop Attribution & Smart Payouts | Medium | TUC-6.1b | Calculate & Execute Creator Payouts | Schedule (monthly) | Postgres, Stripe API | Payouts executed <1h | 8 | L3 |

## Usage

- **Engine reads**: `pandas.read_excel()` → validates column presence → feeds TUC generator
- **Status changes**: drive bd issue auto-creation via Aurora bot
- **Client view**: export as read-only PDF for client sign-off sessions
- **Vertical template**: pre-populated with influencer marketing blueprint data; replace `{{placeholders}}` per client engagement
- **Priority column**: reflects the blueprint's default priority; adjust during discovery for each client

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
