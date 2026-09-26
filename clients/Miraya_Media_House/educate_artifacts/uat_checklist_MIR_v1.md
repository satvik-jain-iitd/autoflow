# UAT Template — Miraya Media House (MIR) — v1.0

> Client-run User Acceptance Testing for Miraya Media House influencer marketing automation.
> Biggest cause of UAT delay = credential setup (especially Telegram Bot + Postiz API).
> This template has two parts: Part A (Credential Setup) + Part B (UAT Scenario reference).

---

**Client:** Miraya Media House
**Agency:** Miraya Media House (internal ops)
**UAT Version:** v1.0
**Date:** June 2026

---

## Part A: Credential Setup

For each integration, follow the steps below. Mark "Done" when the validation step passes.

### A1: Google OAuth (Sheets / Gmail)

1. Go to n8n → Credentials → "Google OAuth2"
2. Click "Connect account" → sign in with **sanika@mirayamediahouse.com**
3. Grant permissions: Sheets API, Gmail API, Drive API
4. **Validation:** Click "Test" → expected: green checkmark ✅
5. [ ] Done

### A2: Slack

1. Go to n8n → Credentials → "Slack API"
2. Click "Connect Slack" → sign in with **Miraya workspace**
3. Grant permissions: `channels:read`, `channels:manage`, `chat:write`, `chat:write.public`, `users:read`
4. **Validation:** Click "Test" → expected: `{ "ok": true }`
5. [ ] Done

### A3: Telegram Bot (via BotFather)

1. Open Telegram → search for `@BotFather`
2. Send `/newbot`
3. Choose name: `Aurora MIR Bot`
4. Choose username: `Aurora_MIR_bot` (already exists — use existing)
5. BotFather replies with token — copy it (re-generate if needed)
6. n8n → Credentials → "Telegram API" → paste token
7. **Validation:** Send `/status` to `@Aurora_MIR_bot` → confirm it responds with workflow health
8. Add bot to the MIR approval group chat
9. [ ] Done

### A4: MongoDB

1. Get connection URI from Oracle VM infrastructure
   - Format: `mongodb://username:password@80.225.198.184:27017`
2. n8n → Credentials → "MongoDB" → paste URI
3. **Validation:** Click "Test" → expected: `{ "ok": true, "serverVersion": "8.0.20" }`
4. [ ] Done

### A5: Postiz API

1. Log in to Postiz (Docker on Oracle VM) → Settings → API Tokens
2. Generate a new token with "Content: write" and "Schedules: write" scopes
3. n8n → Credentials → "Postiz API" → paste token + base URL
4. **Validation:** n8n → Postiz node → "Test" → expected: list of platforms returned
5. [ ] Done

### A6: Stripe (for payout testing)

1. Log in to Stripe Dashboard → Developers → API Keys
2. Copy the **test mode** publishable + secret key
3. n8n → Credentials → "Stripe API" → paste secret key (test)
4. **Validation:** Click "Test" → expected: green checkmark ✅
5. [ ] Done

### A7: Shopify (for attribution testing)

1. Log in to Shopify Admin → Settings → Notifications → Webhooks
2. Add webhook: Event = "Order creation", URL = `https://n8n.linkright.in/webhook/shopify-order`
3. Copy the Shopify shared secret
4. n8n → Credentials → "Shopify API" → paste store URL + API key + shared secret
5. **Validation:** Place a test order in Shopify → confirm n8n receives webhook
6. [ ] Done

### A8: HeyGen / Dubverse API (for localization)

1. Log in to HeyGen → Developer → API Keys
2. Generate a new API key
3. n8n → Credentials → "HeyGen API" → paste key
4. **Validation:** n8n → HeyGen node → "Test" → expected: account info returned
5. [ ] Done (if localization in scope)

### A9: OpenAI / LLM API

1. Copy API key from **OpenRouter** (OpenAI key proxied through OpenRouter)
2. n8n → Credentials → "OpenAI" → paste key
3. **Name the credential:** `OpenAI-MIR`
4. **Validation:** Click "Test" → expected: green checkmark ✅
5. [ ] Done

---

## Part B: UAT Scenarios

### UAT Scenario Structure (per TUC)

Each TUC gets its own UAT scenario page with:

**Trigger:** As specified per TUC below

| TUC ID | TUC Name | Trigger | How to Test |
|---|---|---|---|
| **TUC-1.1a** | Ingest RSS Lead Data | Schedule (cron) | Wait for scheduled run or trigger manual execution. Check `db.obs.mir.tuc-1.1a` for RSS items from TechCrunch, Techmeme, YourStory, Inc42. |
| **TUC-1.1b** | Ingest Product Hunt + HN Data | Schedule (cron) | Trigger manual execution. Expect 3–5 PH/HN items in `db.obs.mir.tuc-1.1b`. |
| **TUC-1.1c** | Execute AI Lead Scoring | DB Event | Place a raw lead in `rss_lead_data`. Lead is scored 0–100 by AI and classified as India/US geo. |
| **TUC-1.1d** | Deduplicate & Sync to 18-Column Tracker | DB Event | High-score lead should appear in Google Sheet tracker (18 columns) with all fields populated. |
| **TUC-1.2a** | Scrape Deep Lead Context | Webhook | Manually paste LinkedIn URL via DevTools snippet. System enriches lead with LinkedIn profile data. |
| **TUC-1.2b** | Generate Personalized Draft | DB Event | Lead with score > 50 triggers AI draft generation in Sanika's brand voice (witty, casual, confident). |
| **TUC-1.2c** | Dispatch to Review Queue (Telegram) | DB Event | Draft appears as Telegram card via @Aurora_MIR_bot. Sanika reviews. |
| **TUC-1.2d** | Execute Approved Send | Telegram Callback | Sanika approves via Telegram → Gmail sends email via sanika@mirayamediahouse.com. Auto-send NEVER fires without approval. |
| **TUC-1.3a** | Poll IMAP for Replies | Schedule | Reply arrives in Sanika's Gmail → IMAP poll picks it up → `reply_data` collection updated. |
| **TUC-1.3b** | Classify Reply Intent | DB Event | Reply classified as Hot/Warm/Cold. Hot replies get P1 alert. |
| **TUC-1.3c** | Alert Hot Reply to Telegram | Trigger | Hot reply → Telegram notification to @Aurora_MIR_bot → Sanika responds. |
| **TUC-2.1a** | Ingest Creator from LinkedIn/Sheet | Webhook/Sheet | Add row to creator roster in 18-column tracker. System syncs to MongoDB within 5 min. |
| **TUC-2.2a** | Generate Creator Embeddings | DB Event | New creator → embedding vector generated via local Ollama (gemma3:1b) or OpenAI. |
| **TUC-2.2b** | Execute Semantic Brand-Creator Match | Webhook | Submit brand brief → system returns top-3 matching creators with similarity scores. |
| **TUC-3.1a** | Request Content Approval | Webhook | Creator submits content → Telegram card sent to Sanika via @Aurora_MIR_bot. |
| **TUC-3.1b** | Process Approval Decision | Telegram Callback | Sanika approves/rejects → Postiz scheduled or revision requested. Decision logged in 18-column tracker. |
| **TUC-3.2a** | Weekly KPI Report | Schedule (weekly) | Monday morning — system generates KPI summary and sends to Telegram group. |

**TUC-1.1a — Ingest RSS Lead Data**

| Step | User Action | Expected Outcome | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 1 | Wait for scheduled run OR click "Execute Workflow" in n8n for MIR-REV-LEADGEN-RSS | Workflow executes without errors | ☐ | ☐ | |
| 2 | Check MongoDB: `db.obs.mir.tuc-1.1a.find().sort({ts:-1}).limit(5)` | At least 5 lead documents present with source=TechCrunch/Techmeme/YourStory/Inc42 | ☐ | ☐ | |
| 3 | Wait for next scheduled run (15 min) | New leads ingested — no duplicates | ☐ | ☐ | |

**Edge Cases:**

| Scenario | User Action | Expected Outcome | Pass | Fail |
|---|---|---|---|---|
| Empty/missing field | RSS feed returns article without author | Workflow fills null and continues | ☐ | ☐ |
| Duplicate entry | Same TechCrunch article ingested twice | Deduplication logic catches it (TUC-1.1d) | ☐ | ☐ |
| Feed down | RSS URL returns 404 | Workflow logs warning, continues with other feeds | ☐ | ☐ |

**TUC-1.2a → TUC-1.2d — Full Outreach Pipeline**

| Step | User Action | Expected Outcome | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 1 | Manually run TUC-1.1a (Lead Ingest) | Multi geo leads (India + US) appear in raw_lead_data | ☐ | ☐ | |
| 2 | Auto-trigger TUC-1.1c (Scoring) | Lead scored 0–100 with geo metadata | ☐ | ☐ | |
| 3 | Auto-trigger TUC-1.2b (Draft Gen) | AI generates draft in Sanika's brand voice | ☐ | ☐ | Check: witty, casual, confident tone |
| 4 | Telegeram card appears via @Aurora_MIR_bot | Draft card with Approve/Reject buttons | ☐ | ☐ | |
| 5 | Sanika clicks Approve on Telegram | Gmail sends email via sanika@mirayamediahouse.com | ☐ | ☐ | |

**TUC-2.1a → TUC-2.2b — Creator Pipeline**

| Step | User Action | Expected Outcome | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 1 | Add creator to 18-column tracker Sheet | New row synced to MongoDB creator_rosters within 5 min | ☐ | ☐ | |
| 2 | Run TUC-2.2a (Embeddings) | Creator embedding vector generated | ☐ | ☐ | |
| 3 | Run TUC-2.2b (Semantic Match) | Top-3 creators returned for a brand brief | ☐ | ☐ | |

**TUC-3.1a → TUC-3.1b — Approval Workflow**

| Step | User Action | Expected Outcome | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 1 | Submit test content for approval | Telegram card sent to Sanika via @Aurora_MIR_bot | ☐ | ☐ | |
| 2 | Approve via Telegram | Content scheduled in Postiz, logged in tracker | ☐ | ☐ | |
| 3 | Reject next piece | Creator notified, reason logged | ☐ | ☐ | |

**TUC-3.2a — Weekly KPI Reporting**

| Step | User Action | Expected Outcome | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 1 | Wait for Monday 9 AM IST scheduled run | KPI report generated | ☐ | ☐ | |
| 2 | Check Telegram group | KPI summary posted to MIR ops Telegram group | ☐ | ☐ | |

---

## Overall UAT Sign-Off

- [ ] All credential setup complete (Part A, A1–A9)
- [ ] All TUC scenarios pass (Part B, TUC-1.1a through TUC-3.2a)
- [ ] Training attended (at least one session)
- [ ] Ops guide reviewed and understood

**Client signature:** ________________________ (Sanika / Satvik)

**Date:** ________________________

---

## Auto-Generation Recipe

UAT scenarios = mirror of unit tests reformatted for non-tech user.
Cred setup screenshots: saved once in `00_engine_standards/screenshots/` — reused across clients.

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
