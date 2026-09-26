# UAT Template — v1.0

> Client-run User Acceptance Testing. Biggest cause of UAT delay = credential setup.
> This template has two parts: Credential Setup Addendum + UAT Scenarios.

---

**Client:** `{{Client_Name}}`
**UAT Version:** `v{{X}}`
**Date:** `{{YYYY-MM-DD}}`

---

## Part A: Credential Setup Addendum

For each integration, follow the steps below. Mark "Done" when the validation step passes.

### A1: Google OAuth (Sheets / Gmail)

1. Go to n8n → Credentials → "Google OAuth2"
2. Click "Connect account" → sign in with your Google account
3. Grant the requested permissions
4. **Validation:** Click "Test" → expected: green checkmark ✅
5. [ ] Done

### A2: Slack

1. Go to n8n → Credentials → "Slack API"
2. Click "Connect Slack" → sign in
3. **Validation:** Click "Test" → expected: green checkmark ✅
4. [ ] Done

### A3: Telegram Bot

1. Open Telegram → search for `@BotFather`
2. Send `/newbot` → follow prompts to create or link existing bot
3. Copy the bot token
4. Go to n8n → Credentials → "Telegram API" → paste token
5. **Validation:** Send a message to your bot → expected: n8n receives it
6. [ ] Done

### A4: MongoDB

1. Get connection string from your infrastructure team
2. Go to n8n → Credentials → "MongoDB" → paste connection string
3. **Validation:** Click "Test" → expected: green checkmark ✅
4. [ ] Done

---

### Part B: UAT Scenarios

For each TUC, the user performs the test and marks pass/fail.

### TUC-{{TUC_ID}}: {{TUC_Name}}

**Trigger:** {{Describe what the user should do to trigger the workflow}}

| Step | User Action | Expected Outcome | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 1 | {{Action — e.g., "Add a new row to the Leads Google Sheet"}} | {{Expected — e.g., "Email sent to lead@example.com within 2 min"}} | ☐ | ☐ | |
| 2 | {{Next action}} | {{Expected outcome}} | ☐ | ☐ | |
| 3 | {{Next action}} | {{Expected outcome}} | ☐ | ☐ | |

**Edge Cases:**

| Scenario | User Action | Expected Outcome | Pass | Fail |
|---|---|---|---|---|
| Empty/missing field | {{e.g., "Add a row without an email address"}} | Workflow skips the row, doesn't crash | ☐ | ☐ |
| Duplicate entry | {{e.g., "Add the same row twice"}} | Second row handled without duplicate | ☐ | ☐ |
| Invalid data | {{e.g., "Enter an invalid email format"}} | Workflow logs warning, continues | ☐ | ☐ |

### Overall UAT Sign-Off

- [ ] All scenarios pass
- [ ] Credential setup complete
- [ ] Training attended

**Client signature:** ________________________
**Date:** ________________________

---

## Auto-Generation Recipe

UAT scenarios = mirror of unit test (#11) reformatted for non-tech user.
Cred setup screenshots: saved once in `00_engine_standards/screenshots/` — reused across clients.

_Master template: `autoflow_core/templates/30_educate_phase/uat_template_v1.md`_
_Master addendum: `autoflow_core/templates/30_educate_phase/uat_credential_setup_addendum_v1.md`_
_Last validated against engine v9 — 2026-05-19_
