# System Demo Deck — Outline — v1.0

> Build-signoff presentation for influencer marketing automation.
> Auto-generatable: Claude reads BRW + SIT result + ops guide → drafts deck.
> Master template file: `autoflow_core/templates/20_build_phase/system_demo_deck_v1.pptx`

---

## Slide Outline

### Slide 1: Cover
- Client logo
- Title: `{{ClientName}} — Automation Demo`
- Date: `{{Date}}`
- Consultant name

### Slide 2: Recap — Business Goals (PBOs 1-6)
- **PBO-1:** Accelerate Client Acquisition (Revenue) — lead gen, scoring, outreach
- **PBO-2:** Streamline Creator Matching (Conversion) — roster, matching, proposals
- **PBO-3:** Optimize Campaign Execution (Ops) — approvals, reporting
- **PBO-4:** Advanced Predictive Intelligence (Upsell) — ROI models, competitor intel
- **PBO-5:** Content Scaling & Hyper-Localization (Upsell) — UGC repurposing, translation
- **PBO-6:** Financial Automation (Ops/Upsell) — attribution, payouts
- Brief: "You said you wanted to automate {{N}} manual workflows across these 6 pillars"

### Slide 3: What We Built — TUC Overview
- Table: TUC ID, TUC Name, PBO Traced To, Status (✅/❌)
- Visual: colour-coded workflow inventory grouped by PBO
- Colour key: Blue (Ingestion), Yellow (Transform/Score), Orange (Approval), Green (Output)

### Slides 4-8: Live Demo Per PBO Cluster

**Slide 4 — PBO-1: Lead Acquisition & Outreach**
- TUC-1.1a: RSS Schedule ingestion → MongoDB
- TUC-1.1b: Product Hunt daily scraping
- TUC-1.1c: AI scoring with LLM
- TUC-1.1d: Dedup sync to tracker
- Plain-language walkthrough (3-5 bullet points)
- "What happens when..." section
- Screen recording placeholder or GIF

**Slide 5 — PBO-2: Creator Matching**
- TUC-2.2a: Embedding generation
- TUC-2.2b: Semantic brand-to-creator search
- TUC-2.3a: Automated proposal deck creation
- Screen recording: creator match results + generated slide deck

**Slide 6 — PBO-3: Campaign Execution**
- TUC-3.1a: Telegram approval request card
- TUC-3.1b: Approval callback → status update
- Screen recording: Telegram approval flow (Approve/Reject/Revise)

**Slide 7 — PBO-5: Content Scaling** (if in scope)
- TUC-5.1a: Auto-captions & transcriptions
- TUC-5.1b: Postiz scheduling
- TUC-5.2a/b: AI video translation
- Screen recording: scheduling UI + localized asset

**Slide 8 — PBO-4 & PBO-6: Intelligence & Finance** (if in scope)
- TUC-4.1a/b: Predictive ROI simulation
- TUC-4.2a: Competitor monitoring
- TUC-6.1a/b: Attribution tracking & payouts

### Slide 9: SIT Results Summary
- Scenario descriptions:
  - Chain A: Lead Acquisition Pipeline
  - Chain B: Creator Matching Pipeline
  - Chain C: Content Approval Pipeline
- Pass/fail table per TUC
- Performance metrics (latency, throughput)
- Screenshot of execution logs (success)

### Slide 10: Open Issues & Workarounds

| Issue | Impact | Mitigation | Timeline |
|-------|--------|------------|----------|
| {{Issue}} | {{Impact}} | {{Workaround}} | {{Date}} |

### Slide 11: Next Steps — Educate Phase Preview
- Training session date: `{{Date}}`
- Operationalisation Guide delivery
- UAT schedule & credential setup workshop
- Go-live target date: `{{Date}}`
- What client can expect:
  - Ops team training (2 sessions)
  - UAT sign-off
  - Production deployment

### Slide 12: Sign-Off
- "I approve the built workflows and authorize proceeding to Educate phase."
- Client name + date field
- Consultant name + date field

---

## Auto-Generation Recipe

**Inputs:** BRW (signed), SIT result, ops guide draft
**Claude prompt:** "Generate a system demo deck for influencer marketing client {{X}} using BRW PBO-1..6 TUC list and SIT results. Use PM language. Output as pptx with the outline above."

**Estimated save:** 4 hours per client vs building from scratch.

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
