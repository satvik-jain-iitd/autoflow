# System Demo Deck — Outline — v1.0

> Build-signoff presentation for influencer marketing automation.
> Auto-generatable: Claude reads BRW + SIT result + ops guide → drafts deck.
> Master template file: `autoflow_core/templates/20_build_phase/system_demo_deck_v1.pptx`

---

## Slide Outline

### Slide 1: Cover
- Miraya Media House logo
- Title: `Miraya Media House — Automation Demo`
- Date: `{{Date}}`
- Satvik Jain — Founder

### Slide 2: Recap — Business Goals (PBOs 1-6)
- **PBO-1:** Accelerate Client Acquisition (Revenue) — lead gen (RSS/PH/HN), AI scoring, outreach via Sanika's voice
- **PBO-2:** Streamline Creator Matching (Conversion) — roster (LinkedIn capture via DevTools), semantic matching, proposals
- **PBO-3:** Optimize Campaign Execution (Ops) — Telegram approvals via Aurora bot, weekly KPI reporting
- **PBO-4:** Advanced Predictive Intelligence (Upsell) — ROI simulation
- **PBO-5:** Content Scaling & Hyper-Localization (Upsell) — UGC repurposing, Postiz scheduling
- **PBO-6:** Financial Automation (Ops/Upsell) — Shopify attribution, Stripe payouts
- Brief: "You said you wanted to automate 25 manual workflows across these 6 pillars"

### Slide 3: What We Built — TUC Overview
- Table: TUC ID, TUC Name, PBO Traced To, Status (✅/❌)
- Visual: colour-coded workflow inventory grouped by PBO
- Colour key: Blue (Ingestion), Yellow (Transform/Score), Orange (Approval), Green (Output)
- **28 TUCs across 6 PBOs** (25 in scope, 3 out of scope: TUC-4.2a, TUC-5.2a, TUC-5.2b)

### Slides 4-8: Live Demo Per PBO Cluster

**Slide 4 — PBO-1: Lead Acquisition & Outreach**
- TUC-1.1a: RSS Schedule (TechCrunch, Techmeme, YourStory, Inc42) ingestion → MongoDB
- TUC-1.1b: Product Hunt daily scraping at 09:00 UTC
- TUC-1.1c: AI scoring with LLM (score 0-100, threshold 70)
- TUC-1.1d: Dedup sync to 18-column Google Sheet tracker
- TUC-1.2a: Deep context via DevTools snippet (LinkedIn — manual capture only, NO auto-scraping)
- TUC-1.2b: Draft in Sanika's voice — witty, casual, confident. Human-in-loop enforced.
- TUC-1.2c: Dispatch to @Aurora_MIR_bot with Send/Edit/Skip buttons
- TUC-1.2d: Send only after Sanika approves via Telegram callback
- TUC-1.3a-c: Reply ingestion, intent classification, hot reply alerts to @Aurora_MIR_bot
- "What happens when..." section
- Screen recording placeholder or GIF

**Slide 5 — PBO-2: Creator Matching**
- TUC-2.1a: Creator ingestion via LinkedIn DevTools snippet (Abhijeet submits)
- TUC-2.1b: Weekly roster stat sync from Instagram/TikTok/YouTube
- TUC-2.2a: Embedding generation (text-embedding-3-small, 1536-dim)
- TUC-2.2b: Semantic brand-to-creator search
- TUC-2.3a: Automated proposal deck creation (Google Slides)
- Screen recording: creator match results + generated slide deck

**Slide 6 — PBO-3: Campaign Execution**
- TUC-3.1a: Telegram approval request card via @Aurora_MIR_bot
- TUC-3.1b: Approval callback (Sanika taps) → status update in Postgres + Google Sheets 18-column tracker
- TUC-3.2a: Weekly KPI report → Slack #campaigns-mir
- Screen recording: Telegram approval flow (Approve/Reject/Revise)

**Slide 7 — PBO-5: Content Scaling** (if in scope)
- TUC-5.1a: Auto-captions & transcriptions via Whisper/LLM
- TUC-5.1b: Postiz scheduling (Docker on Oracle VM)
- Screen recording: scheduling UI

**Slide 8 — PBO-4 & PBO-6: Intelligence & Finance** (if in scope)
- TUC-4.1a/b: Predictive ROI simulation → Slack #alerts-mir
- TUC-6.1a: Shopify UTM attribution
- TUC-6.1b: Monthly Stripe payouts → Telegram finance alert

### Slide 9: SIT Results Summary
- Scenario descriptions:
  - Chain A: Lead Acquisition Pipeline (RSS → PH → score → tracker)
  - Chain B: Creator Matching Pipeline (embeddings → search → proposal)
  - Chain C: Content Approval Pipeline (Aurora bot → Sanika approves → Postiz publish)
- Pass/fail table per TUC
- Performance metrics (latency, throughput)
- Screenshot of execution logs (success)

### Slide 10: Open Issues & Workarounds

| Issue | Impact | Mitigation | Timeline |
|---|---|---|---|
| {{Issue}} | {{Impact}} | {{Workaround}} | {{Date}} |

### Slide 11: Next Steps — Educate Phase Preview
- Training session date: `{{Date}}` — Biweekly Friday 11:00 AM IST (video call)
- Attendees: Satvik + MIR team (Sanika, Abhijeet)
- Operationalisation Guide delivery
- UAT schedule & credential setup workshop
- Go-live target date: `{{Date}}`
- What client can expect:
  - Ops team training (2 sessions)
  - UAT sign-off
  - Production deployment

### Slide 12: Sign-Off
- "I approve the built workflows and authorize proceeding to Educate phase."
- Satvik Jain — Client name + date field
- Consultant name + date field

---

## Auto-Generation Recipe

**Inputs:** BRW (signed), SIT result, ops guide draft
**Claude prompt:** "Generate a system demo deck for influencer marketing client Miraya Media House using BRW PBO-1..6 TUC list and SIT results. Use PM language. Output as pptx with the outline above."

**Estimated save:** 4 hours per client vs building from scratch.

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
