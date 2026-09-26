# Discovery Call Script — Influencer Marketing — v1.0

> Standardise the 60-minute discovery call for influencer marketing agency engagements.
> Consultant doesn't go off-rails.

---

**Client:** `{{ClientName}}`
**Call Date:** `{{YYYY-MM-DD}}`
**Consultant:** `{{Name}}`
**Client Code:** `{{ClientCode}}` *(4-char uppercase, e.g., "GLOW")*
**PDQ Received?** ☐ Yes ☐ No

---

## Agenda (60 min total)

| Time | Segment | Purpose |
|---|---|---|
| 0:00–0:05 | Intro + context | Set the stage, confirm PDQ responses, understand agency model |
| 0:05–0:35 | Deep-dive: Pain & outcomes | Probe gaps across 6 PBO categories, qualify urgency |
| 0:35–0:50 | Scope shaping | Map PBOs → PBUCs, identify quick wins, estimate creator/brand volumes |
| 0:50–0:55 | Next steps | BRW timeline, sign-off expectations |
| 0:55–0:60 | Q&A + close | Open floor, confirm interest |

---

## 0:00–0:05 — Intro

**Consultant says:**
"Hi {{Name}}, thanks for your time today. The goal of this call is to understand your influencer marketing operations — how you source creators, manage campaigns, handle approvals, and report results. I've reviewed your PDQ responses. By the end of this call, we'll have a clear picture of your top 3-5 automation opportunities."

**Confirm:**
- [ ] PDQ answers reviewed
- [ ] Agency model confirmed (full-service / talent mgmt / niche)
- [ ] Participant roles confirmed
- [ ] Recording consent (if recording)

**Quick Context Questions:**
- "How many creators do you currently work with?"
- "How many active brand campaigns do you run per month?"
- "What's the typical deal size (monthly retainer or per-campaign)?"

---

## 0:05–0:35 — Deep Dive: Pain & Outcomes

### Question Bank by PBO Category

**PBO 1: Accelerate Client Acquisition (Revenue)**
- "How do you currently find new brand clients? What's your lead generation pipeline?"
- "What does your outreach process look like? How personalized are your pitches?"
- "How do you track replies and manage follow-ups?"
- "What percentage of outbound leads convert to signed contracts?"
- "If you could double your outbound without adding headcount, what would that mean for revenue?"

**PBO 2: Streamline Creator Matching (Conversion)**
- "What's your current process for finding creators that match a brand brief?"
- "How do you maintain your creator roster? Is it centralized?"
- "How long does it take to produce a proposal deck once a brief comes in?"
- "What data points do you track on your creators? (followers, engagement rate, audience demographics, past brand work)"
- "How do you handle creator outreach at scale?"

**PBO 3: Optimize Campaign Execution (Ops)**
- "Walk me through a typical content approval cycle — from creator draft to brand sign-off."
- "Who is involved in approvals? How long does a cycle take?"
- "What metrics do you report to brands post-campaign? Weekly or monthly?"
- "How do you handle revisions and re-submissions?"

**PBO 4: Advanced Predictive Intelligence (Upsell)**
- "Do you simulate campaign ROI before launch? How?"
- "How do you benchmark which content hooks will perform best?"
- "Do you monitor competitor influencer campaigns? How would you use that intel?"
- "What data would you need to feel confident predicting ROAS before a campaign starts?"

**PBO 5: Content Scaling & Hyper-Localization (Upsell)**
- "Do you repurpose creator content across platforms? How?"
- "Have you explored AI-powered video translation or localization for multi-market campaigns?"
- "How many content variations do you typically generate per campaign?"
- "What's your biggest bottleneck in content production right now?"

**PBO 6: Financial Automation (Ops/Upsell)**
- "How do you track creator conversions and attribute sales?"
- "What's your current payout model? (flat fee, commission, hybrid)"
- "How do you handle creator payouts — manual, automated, through a platform?"
- "Do you have a closed-loop attribution setup (UTM tags, Shopify integration)?"

### Gap-Probing Prompts

- "You mentioned {{pain point}} — walk me through the current process step by step."
- "What happens when {{person}} is out sick / on leave — does the approval chain break?"
- "Have you tried solving this before? What happened?"
- "How much does a single failed campaign cost you in terms of time, money, or brand relationship?"
- "What's the biggest frustration your team has with the current workflow?"
- "How do creators express feedback about your processes?"
- "What's the most manual, time-consuming task in your weekly operations?"

### Volume & Scale Probes

- "How many outbound leads do you send per week?"
- "How many creator briefs do you receive per month?"
- "How many content pieces go through approval per campaign?"
- "What's your average response time to brand inquiries or creator submissions?"
- "How many active creators do you manage simultaneously?"

---

## 0:35–0:50 — Scope Shaping

**Consultant says:**
"Based on what you've shared, here's what I'm hearing as your top priorities:"

1. **PBO {{N}}:** {{Name}} — specifically PBUC {{ID}} ({{Name}})
2. **PBO {{N}}:** {{Name}} — specifically PBUC {{ID}} ({{Name}})
3. **PBO {{N}}:** {{Name}} — specifically PBUC {{ID}} ({{Name}})

**Scope-Shaping Prompts:**
- "If we could only automate ONE of these this month, which one gives you the most ROI?"
- "Which of these would you want to see working before committing to the rest?"
- "Do you see these as independent projects or do they need to work together?"
- "Is your priority revenue growth (client acquisition) or operational efficiency (campaign execution)?"
- "What's the quickest win we could deliver in the first 2 weeks?"

**Quick-Win Identification:**
- ☐ TUC-1.2c Dispatch to Review Queue (Telegram approval loop — fast, high-visibility)
- ☐ TUC-1.1d Deduplicate & Sync to Tracker (Google Sheets sync — low effort, immediate value)
- ☐ TUC-3.2a Aggregate Campaign Metrics (weekly reporting — addresses pain point directly)
- ☐ TUC-2.1b Sync Roster Stats (automates a manual weekly task)
- ☐ Other: ________

**Exit Summary Script:**
"Here's what I'll do next:
1. I'll send you a BRW (Business Requirements Workbook) summarising what we discussed
2. You review and confirm the PBOs, PBUCs, and proposed TUCs
3. Once you reply with 'APPROVED', we begin the detailed design phase
4. You'll receive a WDD (Workflow Design Document) for each TUC for your sign-off before any building starts

Sound good?"

---

## 0:50–0:55 — Next Steps

| Action | Owner | Timeline |
|---|---|---|
| Send BRW | Consultant | Within 24h |
| Client review + sign-off | Client | Within 1 week |
| Design phase start | Both | After sign-off |
| Estimated build timeline | | `{{Estimate}}` |

---

## 0:55–0:60 — Q&A + Close

**Parking Lot:**
- `{{Client question not directly related}}`
- `{{Follow-up needed after call}}`

**Call Notes & Key Signals:**
| Signal | Value |
|---|---|
| Creator roster size | `{{N}}` |
| Monthly campaigns | `{{N}}` |
| Approval bottleneck severity | ☐ Low ☐ Medium ☐ High |
| Payout model | `{{flat/commission/hybrid}}` |
| Current tools | `{{list}}` |
| Quick-win candidate | `{{TUC ID}}` |
| Budget readiness | ☐ Not discussed ☐ Range given ☐ Ready |

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
