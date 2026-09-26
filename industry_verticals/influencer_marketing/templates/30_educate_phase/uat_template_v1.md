# UAT Template — v1.0

> Client-run User Acceptance Testing for influencer marketing automation.
> Biggest cause of UAT delay = credential setup (especially Telegram Bot + Postiz API).
> This template has two parts: Part A (Credential Setup) + Part B (UAT Scenario reference).
> **Part A below covers influencer-specific integrations.** Part B references TUC-specific scenarios created per engagement.

---

**Client:** `{{Client_Name}}`
**Agency:** `{{Agency_Name}}`
**UAT Version:** `v{{X}}`
**Date:** `{{YYYY-MM-DD}}`

---

## Part A: Credential Setup

For each integration, follow the steps below. Mark "Done" when the validation step passes.

### A1: Google OAuth (Sheets / Gmail)

1. Go to n8n → Credentials → "Google OAuth2"
2. Click "Connect account" → sign in with the agency's Google Workspace account
3. Grant permissions: Sheets API, Gmail API, Drive API
4. **Validation:** Click "Test" → expected: green checkmark ✅
5. [ ] Done

### A2: Slack

1. Go to n8n → Credentials → "Slack API"
2. Click "Connect Slack" → sign in with agency workspace
3. Grant permissions: `channels:read`, `channels:manage`, `chat:write`, `chat:write.public`, `users:read`
4. **Validation:** Click "Test" → expected: `{ "ok": true }`
5. [ ] Done

### A3: Telegram Bot (via BotFather)

1. Open Telegram → search for `@BotFather`
2. Send `/newbot`
3. Choose name: `{{Client_Name}} Bot`
4. Choose username: `{{client}}_auto_bot`
5. BotFather replies with token — copy it
6. n8n → Credentials → "Telegram API" → paste token
7. **Validation:** Send `/start` to your bot → confirm it responds
8. Add bot to the agency's approval group chat
9. [ ] Done

### A4: MongoDB

1. Get connection URI from infrastructure team
   - Format: `mongodb://username:password@host:port/database`
2. n8n → Credentials → "MongoDB" → paste URI
3. **Validation:** Click "Test" → expected: `{ "ok": true, "serverVersion": "8.0.x" }`
4. [ ] Done

### A5: Postiz API

1. Log in to Postiz → Settings → API Tokens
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
2. Add webhook: Event = "Order creation", URL = `{{n8n_webhook_url}}/shopify-order`
3. Copy the Shopify shared secret
4. n8n → Credentials → "Shopify API" → paste store URL + API key + shared secret
5. **Validation:** Place a test order in Shopify → confirm n8n receives webhook
6. [ ] Done

### A8: HeyGen / Dubverse API (for localization)

1. Log in to HeyGen/Dubverse → Developer → API Keys
2. Generate a new API key
3. n8n → Credentials → "HeyGen API" → paste key
4. **Validation:** n8n → HeyGen node → "Test" → expected: account info returned
5. [ ] Done

### A9: OpenAI / LLM API

1. Copy API key from OpenAI dashboard (or Anthropic/Groq)
2. n8n → Credentials → "OpenAI" → paste key
3. **Name the credential:** `OpenAI-{{ClientCode}}`
4. **Validation:** Click "Test" → expected: green checkmark ✅
5. [ ] Done

---

## Part B: UAT Scenarios

**Important:** This is a **master reference template**. Per-TUC UAT scenarios are created separately during the Build phase and follow the structure below.

### UAT Scenario Structure (per TUC)

Each TUC gets its own UAT scenario page with:

**TUC-{{TUC_ID}}: {{TUC_Name}}**

**Trigger:** {{Describe what the user should do to trigger the workflow}}

| Step | User Action | Expected Outcome | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 1 | {{Action — e.g., "Add a new row to the Creator Roster Google Sheet"}} | {{Expected — e.g., "Creator synced to MongoDB within 5 min"}} | ☐ | ☐ | |
| 2 | {{Next action}} | {{Expected outcome}} | ☐ | ☐ | |
| 3 | {{Next action}} | {{Expected outcome}} | ☐ | ☐ | |

**Edge Cases:**

| Scenario | User Action | Expected Outcome | Pass | Fail |
|---|---|---|---|---|
| Empty/missing field | {{e.g., "Add a creator without a niche field"}} | Workflow skips the row, doesn't crash | ☐ | ☐ |
| Duplicate entry | {{e.g., "Submit the same brief twice"}} | Second brief handled without duplicate proposal | ☐ | ☐ |
| Invalid data | {{e.g., "Enter an invalid Telegram callback"}} | Workflow logs warning, continues | ☐ | ☐ |
| Rate-limited API | {{e.g., "Trigger 50 lead scores at once"}} | Queued and processed without data loss | ☐ | ☐ |

### TUCs Available for UAT Scenario Generation

| TUC ID | TUC Name | Trigger | Reference WDD |
|---|---|---|---|
| TUC-1.1a | Ingest RSS Lead Data | Schedule | `docs/wdd_TUC-1.1a_v1.md` |
| TUC-1.1b | Ingest Product Hunt Data | Schedule | `docs/wdd_TUC-1.1b_v1.md` |
| TUC-1.1c | Execute AI Lead Scoring | DB Event | `docs/wdd_TUC-1.1c_v1.md` |
| TUC-1.1d | Deduplicate & Sync to Tracker | DB Event | `docs/wdd_TUC-1.1d_v1.md` |
| TUC-1.2a | Scrape Deep Lead Context | Webhook | `docs/wdd_TUC-1.2a_v1.md` |
| TUC-1.2b | Generate Personalized Draft | DB Event | `docs/wdd_TUC-1.2b_v1.md` |
| TUC-1.2c | Dispatch to Review Queue | DB Event | `docs/wdd_TUC-1.2c_v1.md` |
| TUC-1.2d | Execute Approved Send | Telegram Callback | `docs/wdd_TUC-1.2d_v1.md` |
| TUC-2.1a | Ingest Creator from LinkedIn | Webhook | `docs/wdd_TUC-2.1a_v1.md` |
| TUC-2.1b | Sync Roster Stats from Social | Schedule | `docs/wdd_TUC-2.1b_v1.md` |
| TUC-2.2a | Generate Creator Embeddings | DB Event | `docs/wdd_TUC-2.2a_v1.md` |
| TUC-2.2b | Execute Semantic Brand Search | Webhook | `docs/wdd_TUC-2.2b_v1.md` |
| TUC-2.3a | Generate Client Proposal Deck | Webhook | `docs/wdd_TUC-2.3a_v1.md` |
| TUC-3.1a | Request Content Approval | Webhook | `docs/wdd_TUC-3.1a_v1.md` |
| TUC-3.1b | Process Approval Decision | Telegram Callback | `docs/wdd_TUC-3.1b_v1.md` |

---

## Overall UAT Sign-Off

- [ ] All credential setup complete (Part A, A1-A9)
- [ ] All TUC scenarios pass (Part B)
- [ ] Training attended
- [ ] Ops guide reviewed and understood

**Client signature:** ________________________

**Date:** ________________________

---

## Auto-Generation Recipe

UAT scenarios = mirror of unit test (#11 / `unit_test_template_v1.md`) reformatted for non-tech user.
Cred setup screenshots: saved once in `00_engine_standards/screenshots/` — reused across clients.

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
