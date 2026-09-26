# BRW — Business Requirements Workbook — Influencer Marketing — v1.0

> Companion document for the `.xlsx` Business Requirements Workbook.
> Formal client-signed artefact for Plan-phase exit. Structured, not prose.
> Pre-populated with influencer marketing blueprint data; replaced `{{placeholders}}` per engagement.

---

## Template Info

- **Vertical:** Influencer Marketing
- **Client Code:** `MIR`
- **Client Name:** Miraya Media House
- **Date:** {{YYYY-MM-DD}}
- **Consultant:** Satvik Jain
- **Version:** 1.0

---

## Tabs

### Tab 1: Cover

| Field | Value |
|---|---|
| Client Name | Miraya Media House |
| Client Code | MIR |
| Date | {{YYYY-MM-DD}} |
| Consultant Name | Satvik Jain |
| Version | 1.0 |
| Sign-off | *Client types name + date to approve* |

---

### Tab 2: PBO List

| PBO ID | PBO Name | Priority |
|---|---|---|
| PBO-1 | Accelerate Client Acquisition (Revenue) | High |
| PBO-2 | Streamline Creator Matching (Conversion) | High |
| PBO-3 | Optimize Campaign Execution (Ops) | High |
| PBO-4 | Advanced Predictive Intelligence (Upsell) | Low |
| PBO-5 | Content Scaling & Hyper-Localization (Upsell) | Medium |
| PBO-6 | Financial Automation (Ops/Upsell) | Medium |

---

### Tab 3: PBUC List (per PBO)

| PBO ID | PBUC ID | PBUC Name | Priority |
|---|---|---|---|
| PBO-1 | PBO-1.1 | Automated Lead Generation & Scoring | High |
| PBO-1 | PBO-1.2 | Personalized Outreach at Scale | High |
| PBO-1 | PBO-1.3 | Engagement Tracking & Follow-ups | Medium |
| PBO-2 | PBO-2.1 | Creator Roster Database Management | High |
| PBO-2 | PBO-2.2 | Semantic Creator-to-Brand Matching | High |
| PBO-2 | PBO-2.3 | Automated Pitch Deck Generation | Medium |
| PBO-3 | PBO-3.1 | Content Approval Workflows | High |
| PBO-3 | PBO-3.2 | Automated KPI Reporting | Medium |
| PBO-4 | PBO-4.1 | Predictive ROI Modeling & Campaign Simulation | Low |
| PBO-4 | PBO-4.2 | Competitor Campaign Hijacking | **Out of scope** |
| PBO-5 | PBO-5.1 | AI-Powered UGC Repurposing Pipeline | Medium |
| PBO-5 | PBO-5.2 | Multi-Language Video Localization | **Out of scope** |
| PBO-6 | PBO-6.1 | Closed-Loop Attribution & Smart Payouts | Medium |

---

### Tab 4: Proposed TUC List (mapped to vertical blueprint)

| TUC ID | TUC Name | PBUC ID | Trigger | Est. Hours | Robustness |
|---|---|---|---|---|---|
| TUC-1.1a | Ingest RSS Lead Data | PBO-1.1 | Schedule | 4 | L2 |
| TUC-1.1b | Ingest Product Hunt Data | PBO-1.1 | Schedule | 3 | L2 |
| TUC-1.1c | Execute AI Lead Scoring | PBO-1.1 | DB Event (MongoDB insert) | 6 | L2 |
| TUC-1.1d | Deduplicate & Sync to Tracker | PBO-1.1 | DB Event (Postgres insert) | 3 | L1 |
| TUC-1.2a | Scrape Deep Lead Context | PBO-1.2 | Webhook (Lead hot) | 8 | L2 |
| TUC-1.2b | Generate Personalized Draft | PBO-1.2 | DB Event (Context ready) | 6 | L2 |
| TUC-1.2c | Dispatch to Review Queue | PBO-1.2 | DB Event (Draft ready) | 2 | L2 |
| TUC-1.2d | Execute Approved Send | PBO-1.2 | Telegram Callback | 4 | L2 |
| TUC-1.3a | Ingest Incoming Replies | PBO-1.3 | IMAP Read | 4 | L2 |
| TUC-1.3b | Classify Reply Intent | PBO-1.3 | DB Event (New email) | 5 | L2 |
| TUC-1.3c | Alert Founder on Hot Reply | PBO-1.3 | DB Event (Positive intent) | 2 | L2 |
| TUC-2.1a | Ingest Creator from LinkedIn Outreach | PBO-2.1 | Webhook | 5 | L1 |
| TUC-2.1b | Sync Roster Stats from Social Platforms | PBO-2.1 | Schedule (weekly) | 4 | L2 |
| TUC-2.2a | Generate Creator Embeddings | PBO-2.2 | DB Event (New creator) | 6 | L2 |
| TUC-2.2b | Execute Semantic Brand Search | PBO-2.2 | Webhook | 4 | L2 |
| TUC-2.3a | Generate Client Proposal Deck | PBO-2.3 | Webhook (Brief submitted) | 8 | L2 |
| TUC-3.1a | Request Content Approval | PBO-3.1 | Webhook (Content submitted) | 3 | L2 |
| TUC-3.1b | Process Approval Decision | PBO-3.1 | Telegram Callback | 3 | L2 |
| TUC-3.2a | Aggregate Campaign Metrics | PBO-3.2 | Schedule (weekly) | 5 | L2 |
| TUC-4.1a | Aggregate Historical Campaign Data | PBO-4.1 | Schedule | 3 | L2 |
| TUC-4.1b | Run Predictive ROI Simulation | PBO-4.1 | Webhook | 8 | L3 |
| TUC-5.1a | Generate Auto-Captions & Transcriptions | PBO-5.1 | Webhook (Video) | 6 | L2 |
| TUC-5.1b | Schedule Repurposed UGC to Social | PBO-5.1 | DB Event (Metadata ready) | 4 | L2 |
| TUC-6.1a | Track Influencer Conversion via UTM | PBO-6.1 | Shopify Webhook | 6 | L3 |
| TUC-6.1b | Calculate & Execute Creator Payouts | PBO-6.1 | Schedule (monthly) | 8 | L3 |

---

### Tab 5: Data Sources & Schemas

| TUC ID | Source System | Data Fields (comma-sep) | Schema Doc Link |
|---|---|---|---|
| TUC-1.1a | RSS Feeds | source_name, title, url, published_date, summary | `plan_artifacts/03_wdd_TUC-1.1a_MIR_v1.md` |
| TUC-1.1b | Product Hunt API | product_name, description, upvotes, maker, tags, url | `plan_artifacts/03_wdd_TUC-1.1b_MIR_v1.md` |
| TUC-1.1c | MongoDB (raw leads) | lead_id, source, raw_json, ingested_at, score, recommendation | `plan_artifacts/03_wdd_TUC-1.1c_MIR_v1.md` |
| TUC-1.1d | Postgres (scored leads) | lead_id, company_name, score, status, owner, contact_email, phone | `plan_artifacts/03_wdd_TUC-1.1d_MIR_v1.md` |
| TUC-1.2a | LinkedIn / Browser | lead_id, profile_url, recent_posts, bio, mutual_connections, company_info | `plan_artifacts/03_wdd_TUC-1.2a_MIR_v1.md` |
| TUC-1.2b | MongoDB (context) + Postgres (CRM) | lead_id, context_summary, draft_subject, draft_body, tone, version | `plan_artifacts/03_wdd_TUC-1.2b_MIR_v1.md` |
| TUC-1.2c | Telegram | lead_id, draft_text, buttons (Send/Edit), chat_id, sent_at | `plan_artifacts/03_wdd_TUC-1.2c_MIR_v1.md` |
| TUC-1.2d | Gmail / Agent Mail | lead_id, recipient, subject, body, sent_at, delivery_status | `plan_artifacts/03_wdd_TUC-1.2d_MIR_v1.md` |
| TUC-1.3a | IMAP / Email | email_id, from, subject, body_raw, received_at, thread_id | `plan_artifacts/03_wdd_TUC-1.3a_MIR_v1.md` |
| TUC-1.3b | MongoDB (raw email) | email_id, intent_label, confidence, reply_draft | `plan_artifacts/03_wdd_TUC-1.3b_MIR_v1.md` |
| TUC-1.3c | Telegram | lead_id, intent, alert_text, chat_id, sent_at | `plan_artifacts/03_wdd_TUC-1.3c_MIR_v1.md` |
| TUC-2.1a | LinkedIn Snippet + Google Sheets | creator_name, profile_url, niche, followers, engagement_rate, contact, added_at | `plan_artifacts/03_wdd_TUC-2.1a_MIR_v1.md` |
| TUC-2.1b | Instagram/TikTok API | creator_id, platform, followers, following, posts, avg_engagement, updated_at | `plan_artifacts/03_wdd_TUC-2.1b_MIR_v1.md` |
| TUC-2.2a | Postgres (creator data) | creator_id, name, bio, content_category, embedding_vector | `plan_artifacts/03_wdd_TUC-2.2a_MIR_v1.md` |
| TUC-2.2b | Brand brief (webhook) | brand_name, niche, target_audience, campaign_goals, budget_range | `plan_artifacts/03_wdd_TUC-2.2b_MIR_v1.md` |
| TUC-2.3a | Google Slides API | brand_name, matched_creators (list), campaign_metrics, proposal_text | `plan_artifacts/03_wdd_TUC-2.3a_MIR_v1.md` |
| TUC-3.1a | Telegram | campaign_id, creator_name, content_preview, brand_manager, due_date | `plan_artifacts/03_wdd_TUC-3.1a_MIR_v1.md` |
| TUC-3.1b | Postgres + Google Sheets | approval_id, status (approved/rejected/revised), reviewer_notes, updated_at | `plan_artifacts/03_wdd_TUC-3.1b_MIR_v1.md` |
| TUC-3.2a | MongoDB + Postgres | campaign_id, impressions, reach, engagement, conversions, spend, ROI | `plan_artifacts/03_wdd_TUC-3.2a_MIR_v1.md` |
| TUC-4.1a | Postgres (historical) | campaign_id, budget, spend, impressions, conversions, creator_ids, date_range | `plan_artifacts/03_wdd_TUC-4.1a_MIR_v1.md` |
| TUC-4.1b | Slack | campaign_id, predicted_roas, confidence_interval, hook_variants, simulation_log | `plan_artifacts/03_wdd_TUC-4.1b_MIR_v1.md` |
| TUC-5.1a | Webhook (Video) | video_url, duration, language, raw_audio, content_category | `plan_artifacts/03_wdd_TUC-5.1a_MIR_v1.md` |
| TUC-5.1b | Postiz API | content_id, platform, scheduled_time, caption, media_url, status | `plan_artifacts/03_wdd_TUC-5.1b_MIR_v1.md` |
| TUC-6.1a | Shopify Webhook | order_id, customer_email, utm_source, utm_medium, utm_campaign, sale_amount | `plan_artifacts/03_wdd_TUC-6.1a_MIR_v1.md` |
| TUC-6.1b | Stripe API | creator_id, campaign_id, commission_amount, payout_date, stripe_transfer_id | `plan_artifacts/03_wdd_TUC-6.1b_MIR_v1.md` |

---

### Tab 6: Success Metrics

| TUC ID | Metric | Target | Measurement Method |
|---|---|---|---|---|
| TUC-1.1a | Lead data ingestion time | <60s | n8n execution log |
| TUC-1.1b | Daily PH items ingested | All items for the day | n8n execution log |
| TUC-1.1c | Lead scoring latency | <30s per lead | n8n execution log |
| TUC-1.1d | Sheet update latency | <60s | n8n execution log |
| TUC-1.2a | Context scraping time | <5min | n8n execution log |
| TUC-1.2b | Draft generation time | <2min | n8n execution log + LLM trace |
| TUC-1.2c | Card delivery time | <30s | Telegram API log |
| TUC-1.2d | Email send latency | <2min | Gmail API log |
| TUC-1.3a | Email ingestion time | <5min | IMAP poll log |
| TUC-1.3b | Intent classification latency | <30s | n8n execution log |
| TUC-1.3c | Alert delivery time | <10s | Telegram API log |
| TUC-2.1a | Creator ingestion time | <5min | n8n execution log |
| TUC-2.1b | Roster refresh coverage | All creators refreshed | Schedule execution log |
| TUC-2.2a | Embedding computation time | <30s | Vector store log |
| TUC-2.2b | Search response time | <5s | n8n execution log |
| TUC-2.3a | Deck generation time | <10min | Google Slides API log |
| TUC-3.1a | Approval request delivery | <10s | Telegram API log |
| TUC-3.1b | Status update time | <10s | n8n execution log |
| TUC-3.2a | Report generation time | <5min | n8n execution log |
| TUC-4.1a | Data aggregation time | <60s | Postgres query log |
| TUC-4.1b | Prediction delivery time | <5min | Slack API log |
| TUC-5.1a | Caption generation time | <10min | n8n execution log |
| TUC-5.1b | Content scheduling time | <2min | Postiz API log |
| TUC-6.1a | Attribution logging time | <2min | n8n execution log |
| TUC-6.1b | Payout execution time | <1h | Stripe API log |

---

### Tab 7: Out-of-Scope

- **AI video localization** (PBO-5.2 / TUC-5.2a / TUC-5.2b) — Not in scope for this engagement. HeyGen integration deferred.
- **Competitor campaign hijacking** (PBO-4.2 / TUC-4.2a) — Not in scope. Competitor monitoring requires additional infra.
- Custom CRM development
- Manual creator vetting services
- Brand strategy consulting
- Paid ad management

---

### Tab 8: Deployment Model Choice

☒ Managed Platform (monthly subscription)
☐ On-Prem / Self-Hosted (one-time setup + retainer)

---

### Tab 9: Pricing & Timeline

| Item | Amount | Timeline |
|---|---|---|
| Setup fee | {{amount}} | Week 1 |
| Monthly subscription | {{amount}} | Ongoing |
| Phase 1: Client Acquisition (PBO-1) | {{amount}} | Weeks {{N}}-{{N}} |
| Phase 2: Creator Matching (PBO-2) | {{amount}} | Weeks {{N}}-{{N}} |
| Phase 3: Campaign Execution (PBO-3) | {{amount}} | Weeks {{N}}-{{N}} |
| Phase 4 (Upsell): Predictive Intelligence | {{amount}} | Weeks {{N}}-{{N}} |
| Phase 5 (Upsell): Content Scaling | {{amount}} | Weeks {{N}}-{{N}} |
| Phase 6 (Upsell): Financial Automation | {{amount}} | Weeks {{N}}-{{N}} |

---

### Tab 10: Risks & Assumptions

- Creator roster data quality is sufficient for embedding generation
- Brand clients will use a shared Telegram channel (@Aurora_MIR_bot) for approvals
- Social platform APIs (Instagram, TikTok) remain accessible with current access levels
- **Risk: LinkedIn scraping ban** — Mitigation: DevTools snippet only, NO automated crawling. Hard rule in CLAUDE.md.
- **Risk: Telegram bot (Aurora) dependency** — Mitigation: Aurora is the control plane. Fallback to Slack + email alerts.
- **Risk: MongoDB scaling on Oracle VM (24 GB RAM)** — Mitigation: Monitor `db.stats()`, set up alerts at 75% capacity. Native v8.0.20.
- **Risk: Email deliverability changes (Gmail/Outlook spam filters)** — Mitigation: warm-up sequence, SPF/DKIM setup, Sanika reviews every send.
- **Risk: Client's brand clients may resist new approval workflow** — Mitigation: phased rollout, training session.
- **Risk: Shopify webhook availability depends on client's store setup** — Mitigation: validate store config pre-build.
- **Risk: Postiz API rate limits (Docker on VM)** — Mitigation: queue with backoff.
- **Risk: Local LLMs (Ollama gemma3:1b/llama3.2:1b/qwen2.5:1.5b) may be slower than cloud** — Mitigation: hybrid approach, route heavy scoring to OpenAI.

---

### Tab 11: Sign-Off

| Field | Value |
|---|---|
| Client Name | Miraya Media House |
| Client Code | MIR |
| Date | {{ date }} |
| Reply with "APPROVED" to the sign-off email |

*Pre-populated with 6 PBOs, 12 PBUCs, and 25 TUCs from the influencer marketing vertical blueprint. TUC-4.2a, TUC-5.2a, TUC-5.2b excluded as out of scope.*

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
