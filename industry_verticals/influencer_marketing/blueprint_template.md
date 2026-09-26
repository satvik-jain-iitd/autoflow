# Blueprint: Influencer Marketing Agency — v2.0 (2026 Best-In-Class)

**Category:** Businesses connecting brands with content creators for sponsored campaigns — outreach, roster matching, negotiation, and performance tracking.

**Market Context:**
- **Primary geography:** India-first, US signals for India expansion
- **Market maturity:** Growing (India creator economy $0.6B → $2.8B by 2028)
- **Key trends 2026:** Performance-linked creator payouts, regional vernacular influencers, UGC repurposing, AI-generated brief-to-video pipelines
- **India regulatory notes:** ASCI guidelines on disclosure (#ad), DPDP Act for personal data, no LinkedIn scraping (ban risk)
- **India-vs-US differences:**

| Dimension | India | US |
|---|---|---|
| Approval loop | Telegram (WhatsApp fallback) | Email / Slack |
| Creator discovery | Manual + CSV upload + vector search | Fully automated (API-based platforms) |
| Budget signals | Funding round + job postings | CAC/ROAS tracking |
| Lead sources | Inc42, Entrackr, YourStory | TechCrunch, Product Hunt |
| Pricing | Cost-arbitrage micro-influencers (1k–100k) | Niche "comfort creators" (10k–1M) |
| Attribution | Promo codes + UTM | Closed-loop Shopify/Stripe integration |

---

## §1 PBO / PBUC Table

| PBO ID | PBO Name | PBUC ID | PBUC Name | Priority | India? | US? |
|---|---|---|---|---|---|---|
| PBO-1 | Accelerate Client Acquisition | PBUC-1.1 | Automated Lead Generation & Scoring | High | ✅ | ✅ |
| PBO-1 | | PBUC-1.2 | Personalized Outreach at Scale | High | ✅ | ✅ |
| PBO-1 | | PBUC-1.3 | Engagement Tracking & Follow-ups | Medium | ✅ | ✅ |
| PBO-2 | Streamline Creator Matching | PBUC-2.1 | Creator Roster DB Management | High | ✅ | — |
| PBO-2 | | PBUC-2.2 | Semantic Creator-to-Brand Matching | High | ✅ | — |
| PBO-2 | | PBUC-2.3 | Automated Pitch Deck Generation | Medium | ✅ | — |
| PBO-3 | Optimize Campaign Execution | PBUC-3.1 | Content Approval Workflows | High | ✅ | — |
| PBO-3 | | PBUC-3.2 | Automated KPI Reporting | Medium | ✅ | — |
| PBO-4 | Advanced Predictive Intelligence | PBUC-4.1 | Predictive ROI Modeling | Low | — | ✅ |
| PBO-4 | | PBUC-4.2 | Competitor Campaign Hijacking | Low | — | ✅ |
| PBO-5 | Content Scaling & Hyper-Localization | PBUC-5.1 | AI-Powered UGC Repurposing Pipeline | Low | ✅ | ✅ |
| PBO-5 | | PBUC-5.2 | Multi-Language Deep-Fake Localization | Low | ✅ | ✅ |
| PBO-6 | Financial Automation | PBUC-6.1 | Closed-Loop Attribution & Smart Payouts | Low | — | ✅ |

---

## §2 TUC Table

| TUC ID | TUC Name | PBUC | Trigger | Input Schema | Output Schema | Success Metric | Sub-Workflows | Owner | Robustness |
|---|---|---|---|---|---|---|---|---|---|
| TUC-1.1a | RSS Lead Ingest (India) | 1.1 | Schedule 4h | RSS XML | `scout_leads {url,title,company_name,fit_score,scouted_at}` | ≥1 new lead/day | llm_pool, mongo_insert | Aurora R1 | L2 |
| TUC-1.1b | RSS Lead Ingest (US) | 1.1 | Schedule 6h | RSS XML (TechCrunch, PH) | `scout_leads {url,title,company_name,fit_score,scout_type:'US'}` | ≥1 new lead/day | llm_pool, mongo_insert | Aurora R1b | L2 |
| TUC-1.1c | AI Lead Scoring | 1.1 | Schedule (downstream of 1.1a/b) | Raw article text | Postgres lead row + score 0-10 | Score computed <30s | llm_pool | MIRAYA-PBO1-TUC1.1c | L2 |
| TUC-1.1d | Dedup & Sync to Tracker | 1.1 | Webhook | Postgres lead | Google Sheet row | Sheet row appended <2 min | sheet_upsert | MIRAYA-PBO1-TUC1.1d | L1 |
| TUC-1.2a | Scrape Deep Lead Context | 1.2 | Webhook (Hot lead) | Lead URL | MongoDB unstructured profile | Context stored <5 min | — | MIRAYA-PBO1-TUC1.2a | L1 |
| TUC-1.2b | Generate Personalized Draft | 1.2 | Schedule 30min | `scout_leads` undrafted, score≥7 | `scout_leads {drafted:true, draft_text}` | Draft ready <45s per lead | llm_pool, mongo_insert | Aurora R2 | L2 |
| TUC-1.2c | Dispatch to Review Queue | 1.2 | DB event (draft ready) | Draft text | Telegram inline keyboard sent | Message delivered <10s | tg_approval | MIRAYA-PBO1-TUC1.2c | L2 |
| TUC-1.2d | Execute Approved Send | 1.2 | Telegram callback | Approval flag | Gmail send + Postgres log | Email sent <60s of approval | — | MIRAYA-PBO1-TUC1.2d | L2 |
| TUC-1.3a | Ingest Incoming Replies | 1.3 | IMAP poll 15min | Raw email | MongoDB thread | Raw stored <1 min | mongo_insert | MIRAYA-PBO1-TUC1.3a | L1 |
| TUC-1.3b | Classify Reply Intent | 1.3 | DB event (new email) | Email text | Postgres intent tag | Tag computed <30s | llm_pool | MIRAYA-PBO1-TUC1.3b | L2 |
| TUC-2.1 | Creator Roster DB | 2.1 | Webhook (CSV upload) | Creator CSV | Postgres + MongoDB | Row inserted <5s | mongo_insert | MIRAYA-PBO2-TUC2.1 | L1 |
| TUC-2.2a | Creator Embeddings | 2.2 | DB event (new creator) | Creator bio text | MongoDB 768-dim vector | Embedding stored <10s | — | MIRAYA-PBO2-TUC2.2a | L2 |
| TUC-2.2b | Brand-Creator Semantic Match | 2.2 | Webhook (brand brief) | Brand description | Top 5 creator IDs + scores | Results <3s | — | MIRAYA-PBO2-TUC2.2b | L2 |
| TUC-3.1 | Content Approval Routing | 3.1 | Webhook (content submitted) | Draft URL + creator ID | Telegram approval card | Card sent <10s | tg_approval | MIRAYA-PBO3-TUC3.1 | L2 |
| TUC-3.2 | Weekly KPI Report | 3.2 | Schedule weekly (Mon 9am) | Postgres metrics | PDF/Telegram summary | Report sent by 9:30am Mon | — | MIRAYA-PBO3-TUC3.2 | L1 |

---

## §3 Gap Analysis — Opportunity Tags

| Tag | Meaning |
|---|---|
| `[REVENUE]` | Directly generates or accelerates revenue |
| `[COST]` | Reduces manual effort / tool cost |
| `[COMPLIANCE]` | Regulatory or audit requirement |
| `[EXPERIENCE]` | Improves client / creator experience |
| `[SCALE]` | Enables volume that manual process cannot |

TUC gap assessment for a new client: compare their current state vs this table. Any TUC marked `Designed` or `Live` in Miraya's own stack = proven, fast-deploy. Any `Draft` = needs full build.

---

## §4 Sub-Workflow Catalogue

| Sub-Workflow | Webhook Slug | Purpose | Used By |
|---|---|---|---|
| `llm_pool` | `miraya-sub-llm-call-pool` | Route LLM call to cheapest available model (Cerebras/OpenRouter) with retry | All AI TUCs |
| `mongo_insert` | `miraya-sub-mongo-raw-insert` | Validated upsert to MongoDB, returns `{inserted_id}` | All DB-write TUCs |
| `tg_approval` | `miraya-sub-tg-approval` | Send Telegram card with inline Approve/Reject, wait for callback | TUC-1.2c, TUC-3.1 |
| `sheet_upsert` | `miraya-sub-sheet-upsert` | Append/update Google Sheets row with dedup key | TUC-1.1d |
| `ai_classify` | `miraya-sub-ai-classify` | Run text through LLM, return structured label + confidence | TUC-1.1c, TUC-1.3b |

---

## §5 India-Specific Implementation Notes

1. **No direct LinkedIn login** — account ban risk. Use DevTools snippet for manual capture (`clients/Miraya_Media_House/linkedin_snippet/`).
2. **Telegram as primary comms** — all approvals, alerts, and founder updates via Aurora bot.
3. **Ollama for bulk tasks** — `gemma3:1b`, `llama3.2:1b`, `qwen2.5:1.5b` on Oracle VM for high-volume, zero-cost classification.
4. **Rate-limit safety** — all HTTP nodes must have retry on 429 with exponential backoff.
5. **Human-in-loop forever** — Sanika reviews every outreach draft. Auto-send = forbidden (CLAUDE.md Hard Rule §3).

---

_v2.0 — Updated 2026-05-19 by AutoFlow Agent. Next review: when PBO-4/5/6 TUCs enter Designed phase._
