# CS Handoff Document — Miraya Media House (MIR) — v1.0

> Consultant → CS team handoff. Includes anonymous consultant feedback section (visible to CS only).

---

**Client:** Miraya Media House
**Handoff Date:** June 2026
**Consultant:** Satvik
**CS Manager:** {{CS_Manager_name}}
**Version:** v1.0

---

## 1. Client Snapshot

| Field | Value |
|---|---|
| Company | Miraya Media House |
| Industry | Influencer Marketing / Creator Economy |
| Team size | 3 (Satvik — founder/consultant, Sanika — brand voice/approver, Abhijeet — intern/creator outreach) |
| Decision-maker | Satvik (founder) — satvik@mirayamediahouse.com, Telegram |
| Daily users | Sanika (brand voice, draft approval, ops), Abhijeet (creator roster, LinkedIn snippet) |
| IT contact | Satvik (all infrastructure managed by consultant) |
| Deployment model | ☒ Managed (Oracle VM + n8n linkright.in) |
| Go-live date | June 2026 |
| Creator roster size | Growing — seeded via LinkedIn DevTools snippet + Google Sheet |
| Active social platforms | Instagram / LinkedIn / YouTube (scheduled via Postiz) |
| Geos | India (high-volume, cost-arbitrage, Telegram-heavy) + US (tech founder focus, HN/PH, witty outreach) |
| Automation running since | June 2026 |

## 2. Deployed TUC Inventory

| TUC ID | Name | PBO | Workflow Name (n8n) | Status | WDD Link |
|---|---|---|---|---|---|
| TUC-1.1a | Ingest RSS Lead Data | PBO 1 | MIR-REV-LEADGEN-RSS (MIRAYA-PBO1-TUC1.1a-LeadIngest) | Live | docs/wdd_TUC-1.1a_v1.md |
| TUC-1.1b | Execute AI Lead Scoring | PBO 1 | MIR-REV-LEADGEN-Score (MIRAYA-PBO1-TUC1.1b-LeadScoring) | Live | docs/wdd_TUC-1.1b_v1.md |
| TUC-1.1c | Deduplicate & Sync to Tracker | PBO 1 | MIRAYA-PBO1-TUC1.1d-LeadSheetSync | Live | docs/wdd_TUC-1.1c_v1.md |
| TUC-1.2a | Scrape Deep Lead Context (LinkedIn) | PBO 1 | MIR-REV-OUTREACH-Scrape (MIRAYA-PBO1-TUC1.2a-LinkedInCsvIngest) | Live | docs/wdd_TUC-1.2a_v1.md |
| TUC-1.2b | Generate Personalized Draft | PBO 1 | MIR-REV-OUTREACH-Draft (MIRAYA-PBO1-TUC1.2b-DraftGeneration) | Live | docs/wdd_TUC-1.2b_v1.md |
| TUC-1.2c | Dispatch to Review Queue | PBO 1 | MIR-REV-OUTREACH-Review (MIRAYA-PBO1-TUC1.2c-SanikaApproval) | Live | docs/wdd_TUC-1.2c_v1.md |
| TUC-1.2d | Execute Approved Send | PBO 1 | MIR-REV-OUTREACH-Send (MIRAYA-PBO1-TUC1.2d-GmailSend) | Live | docs/wdd_TUC-1.2d_v1.md |
| TUC-1.3a | Poll IMAP for Replies | PBO 1 | MIRAYA-PBO1-TUC1.3a-ImapPoll | Live | docs/wdd_TUC-1.3a_v1.md |
| TUC-1.3b | Classify Reply Intent | PBO 1 | MIRAYA-PBO1-TUC1.3b-IntentClassify | Live | docs/wdd_TUC-1.3b_v1.md |
| TUC-1.3c | Alert Hot Reply | PBO 1 | MIRAYA-PBO1-TUC1.3c-HotReplyAlert | Live | docs/wdd_TUC-1.3c_v1.md |
| TUC-2.1a | Ingest Creator from LinkedIn/Sheet | PBO 2 | MIRAYA-PBO2-TUC2.1a-CreatorRosterPaste | Live | docs/wdd_TUC-2.1a_v1.md |
| TUC-2.2a | Generate Creator Embeddings | PBO 2 | MIR-CONV-MATCH-Embed (MIRAYA-PBO2-TUC2.2a-CreatorEmbeddings) | Live | docs/wdd_TUC-2.2a_v1.md |
| TUC-2.2b | Execute Semantic Brand-Creator Match | PBO 2 | MIR-CONV-MATCH-Search (MIRAYA-PBO2-TUC2.2b-BrandCreatorMatch) | Live | docs/wdd_TUC-2.2b_v1.md |
| TUC-3.1a | Request Content Approval | PBO 3 | MIR-OPS-APPROVAL-Request (MIRAYA-PBO3-TUC3.1a-ContentApproval) | Live | docs/wdd_TUC-3.1a_v1.md |
| TUC-3.1b | Process Approval Decision | PBO 3 | MIR-OPS-APPROVAL-Process (MIRAYA-PBO3-TUC3.1b-ContentDecisionSync) | Live | docs/wdd_TUC-3.1b_v1.md |
| TUC-3.2 | Weekly KPI Report | PBO 3 | MIRAYA-PBO3-TUC3.2-WeeklyKPIReport | Live | docs/wdd_TUC-3.2_v1.md |

**Sub-Workflows:**

| Name | Purpose |
|---|---|
| MIRAYA-SUB-ai-classify | AI classification helper (used by TUC-1.3b, TUC-1.1b) |
| MIRAYA-SUB-llm-call-pool | LLM routing pool — OpenRouter/OpenAI/Ollama |
| MIRAYA-SUB-mongo-raw-insert | MongoDB write helper (used by most TUCs) |
| MIRAYA-SUB-sheet-upsert | Google Sheet upsert helper (used by TUC-1.1d, TUC-3.2) |
| MIRAYA-SUB-telegram-approval | Telegram approval callback helper (used by TUC-3.1b) |

**Config Workflows:**

| Name | Purpose |
|---|---|
| Indian Lead Firehose | Separate IN lead gen: Inc42 RSS → Ollama relevance → Sheet log |
| MIRAYA-CONFIG-LLM-Pool | Shared LLM config — routes to OpenRouter/OpenAI/Ollama based on task |

**Total TUCs deployed: 16 main + 5 sub + 2 config + 5 additional workflow nodes = 28 active workflows**

## 3. Deployment Model + Infrastructure

- n8n instance: `https://n8n.linkright.in`
- MongoDB connection: `mongodb://80.225.198.184:27017` (native v8.0.20 on Oracle VM)
- PostgreSQL accessed: Yes — `postiz_postiz-db_1` Docker container on same VM
- Credentials locations: n8n native store (IDs documented below)
- Monitoring: Aurora bot at `@Aurora_MIR_bot`
- Oracle VM: `80.225.198.184` — ARM64, 24GB RAM, 4 OCPUs — access via Satvik on request
- Local LLMs: Ollama (gemma3:1b, llama3.2:1b, qwen2.5:1.5b) on same VM

## 4. Credential Locations

| Service | Credential Name (n8n) | Cred ID | Expiry | Notes |
|---|---|---|---|---|
| Google OAuth (Sheets/Gmail) | `GoogleSheets-MIR` | nooATe2brHQ30q1R | Nov 2026 | Connected as sanika@mirayamediahouse.com |
| Telegram Bot | `Telegram-MIR` (Aurora) | n8n-native | Never | @Aurora_MIR_bot — manual token rotation |
| MongoDB | `MongoDB-MIR` | n8n-native | Jun 2027 | 80.225.198.184:27017 |
| PostgreSQL | `Postgres-MIR` | n8n-native | Jun 2027 | postiz_postiz-db_1 container |
| Postiz API | `Postiz-MIR` | n8n-native | Jun 2027 | Docker on Oracle VM |
| Slack | `Slack-MIR` | n8n-native | Jun 2027 | Miraya workspace |
| Stripe (Test) | `Stripe-Test-MIR` | n8n-native | As needed | Test mode — for future PBO 6 |
| Shopify | `Shopify-MIR` | n8n-native | TBD | For attribution — future deployment |
| OpenAI | `OpenAI-MIR` | n8n-native | Sep 2026 | Via OpenRouter |
| HeyGen | `HeyGen-MIR` | n8n-native | TBD | For localization — future deployment |
| Ollama (Local) | `Oracle-Local-Ollama` | bIQjXtIHUsmSKERi | Never | Local on Oracle VM |

## 5. Known Issues + Workarounds

| Issue | TUC Affected | Severity | Workaround | Fix Timeline |
|---|---|---|---|---|
| LinkedIn scraping banned by LinkedIn | TUC-2.1a | P2 | Manual DevTools snippet instead of auto-scrape. Abhijeet captures data via browser console. | Ongoing — no fix available |
| Telegram bot token manual rotation | All Telegram-dependent TUCs | P2 | Token rotation requires manual BotFather interaction. Documented in ops guide. | Backlog |
| Ollama model crash (gemma3:1b) | TUC-1.1c, TUC-2.2a | P3 | `ollama pull gemma3:1b` restart on Oracle VM. Fallback to llama3.2:1b. | Backlog |
| Dual-geo scoring complexity (IN vs US) | TUC-1.1b | P2 | AI model classifies geo based on lead content. Occasional misclassification — Sanika corrects in review. | Current sprint |
| 18-column tracker manual sync | TUC-1.1d | P3 | Sheet upsert works well but manual rows occasionally conflict with auto-sync. | Next sprint |

## 6. Ops Team Contacts

| Role | Name | Email/Phone | Notes |
|---|---|---|---|
| Decision-maker | Satvik | satvik@mirayamediahouse.com | Final approval authority on scope, technical decisions |
| Daily user (Brand Voice) | Sanika | sanika@mirayamediahouse.com | Ops guide holder, draft approval, campaign ops |
| Daily user (Creator Ops) | Abhijeet | abhijeet@mirayamediahouse.com | Creator outreach via LinkedIn DevTools snippet, roster mgmt |
| IT contact | Satvik | satvik@mirayamediahouse.com | Credential rotation, API access management, all infra |
| Social media manager | Sanika | sanika@mirayamediahouse.com | Content briefs, approval workflow, Telegram reviews |

## 7. Upsell Signals (Observed During Build/Educate)

| Signal | Description | Potential TUC |
|---|---|---|
| UGC repurposing | Miraya's creators produce long-form video that goes to waste after first post. Gap analysis flagged PBO 5.1. | New TUCs: 5.1a (transcript), 5.1b (repurpose + schedule) |
| Predictive ROI | Satvik wants to simulate campaign ROAS before launch using historical data. | New TUC: 4.1a (ROI simulation), 4.1b (budget optimization) |
| Auto-payouts | Creator commissions currently handled manually. Gap analysis flagged PBO 6.1. | New TUCs: 6.1a (payout calc), 6.1b (Stripe execution) |
| Instagram Reel source | Satvik asked about using Reel engagement as creator signal. | CO-MIR-001 drafted — add Instagram API to TUC-2.1b |

## 8. Expansion Opportunities (Link to Gap Analysis)

- **PBO 5 (UGC Repurposing)** — Not yet deployed. Miraya's creators produce 20+ videos/month. SOW-MIR-002 drafted covering TUC-5.1a + 5.1b. Estimated ₹75K setup + ₹15K/mo.
- **PBO 4 (Predictive ROI)** — No deployment yet. Would simulate campaign ROAS using MongoDB + Postgres historical data. Significant closing tool for Satvik's brand pitches.
- **PBO 6 (Auto-Payouts)** — No deployment yet. Stripe + Shopify integration for automated creator commissions. Estimated ₹50K setup.
- **India creators cost arbitrage** — Scale Abhijeet's outreach via automated LinkedIn connection requests (if policy allows). High-volume, low-cost creator discovery.
- **US tech founder micro-influencer discovery** — Expand HN/PH signals with automated tech blog scanning. Niche, high-value creator pool.

## 9. Biweekly Cadence Preferences

- Preferred day/time: **Friday, 11:00 AM IST**
- Preferred format: **Video call** (Google Meet / Zoom)
- Attendees: Satvik (consultant), Sanika (approver), Abhijeet (creator ops), CS Manager

## 10. Anonymous Consultant Feedback (CS Only — NOT Shared with Client)

| Dimension | Rating (1-5) | Notes |
|---|---|---|
| Client relationship temperature | 5/5 | Satvik is responsive, technically sophisticated, understands automation deeply. Sanika is engaged and proactive on voice quality. |
| Payment behaviour | 5/5 | No concerns — engagement is internal (Miraya is the client but also the operator). |
| Scope-creep tendency | 3/5 | Satvik has big vision and frequently suggests new features (Reels, Instagram API, UGC pipeline). Need clear CO boundaries. |
| Technical sophistication | 5/5 | Satvik runs the Oracle VM, understands n8n deeply, has opinions on Ollama vs OpenAI. Internal automation champion. |
| Advocacy potential | 5/5 | Highly likely to recommend. Miraya is building their entire agency workflow around this automation. |
| Overall account health | 5/5 | Green across the board. Prompt credential rotation, responsive on Telegram, good data hygiene. |
| Creator roster quality | 3/5 | Early stage — roster is growing via LinkedIn DevTools snippet. No large-scale onboarding yet. |
| Internal automation champion | 5/5 | Satvik IS the champion. Drives adoption, troubleshoots independently, pushes for expansion. |

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
