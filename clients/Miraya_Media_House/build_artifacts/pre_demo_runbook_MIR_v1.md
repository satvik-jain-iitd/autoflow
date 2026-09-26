# Pre-Demo Runbook — v1.0

> Influencer marketing demo pre-flight checklist for Miraya Media House.
> The demo always breaks because Postiz creds expire or Telegram bot token resets or test data drifts.
> Run this 60 minutes before the demo. No exceptions.

---

## T-60 Checks (One Hour Before)

### Credentials
- [ ] All OAuth tokens valid (test: open n8n at `https://n8n.linkright.in` → workflow → test step)
- [ ] Sandbox credentials active (not expired): `GoogleSheets-MIR-SANDBOX`, `Slack-MIR-SANDBOX`, `Telegram-Aurora-MIR-SANDBOX`, `MongoDB-MIR-SANDBOX`, `Postgres-MIR-SANDBOX`, `Postiz-MIR-SANDBOX`, `OpenAI-MIR-SANDBOX`
- [ ] **Telegram Bot:** send `/start` to `@Aurora_MIR_bot` → confirm response
- [ ] **Postiz sandbox:** login at `http://80.225.198.184:{{postiz_port}}` → confirm accessible
- [ ] **Google OAuth (Sheets/Gmail):** test step in any workflow using Sheets node — credential `GoogleSheets-MIR`
- [ ] **Slack:** post test message to `#alerts-mir` channel
- [ ] **Stripe test mode** (if payouts demo): confirm test API key active — credential `Stripe-MIR`
- [ ] **Shopify test store** (if attribution demo): confirm webhook endpoint healthy
- [ ] **OpenAI/LLM key:** test `gpt-4o-mini` responds within 5s — credential `OpenAI-MIR`
- [ ] **MongoDB:** verify `mongodb://localhost:27017/miraya` is reachable — credential `MongoDB-MIR`
- [ ] **Postgres:** verify `postgresql://postiz:{{password}}@localhost:5432/postiz` is reachable — credential `Postgres-MIR`
- [ ] **Ollama:** test local model responds: `curl http://localhost:11434/api/generate -d '{"model":"gemma3:1b","prompt":"hi"}'`

### Sandbox Data
- [ ] **MongoDB:** `db.miraya_sandbox.rss_lead_data.count()` — verify 5 lead data rows
- [ ] **Postgres:** `SELECT count(*) FROM scored_leads` — expected 10 scored records
- [ ] **Creator roster:** `db.miraya_sandbox.creator_roster.count()` — expected 5 creator profiles
- [ ] **Campaign briefs:** `db.miraya_sandbox.campaign_briefs.count()` — expected 3 entries
- [ ] No stale data from previous demo runs (run: `use miraya_sandbox` → `db.dropDatabase()` if needed)
- [ ] Trigger payload files open on desktop: lead_webhook.json, brief_webhook.json, content_submission.json

### Infrastructure
- [ ] n8n instance reachable (`https://n8n.linkright.in`)
- [ ] All 25 demo workflows in "Active" state (filter by `MIR` tag)
- [ ] Execution history shows recent success (not errors) for each TUC
- [ ] **Telegram bot:** `@Aurora_MIR_bot` in demo Telegram group/channel with correct permissions
- [ ] **Postiz** content queue is empty (no stale schedules)
- [ ] **MongoDB** connection pool has capacity (Oracle VM: 24 GB RAM, 4 OCPUs ARM64)
- [ ] **Oracle VM** reachable: `ssh opc@80.225.198.184` (verify SSH works)
- [ ] Screen recording software ready (Loom, QuickTime, etc.)
- [ ] Screen sharing tested (Zoom/Meet/Teams)
- [ ] Backup internet connection available (phone hotspot)

## T-15 Checks

- [ ] **Manual trigger** of lead gen workflow (TUC-1.1a) → confirm successful execution
- [ ] **AI scoring** (TUC-1.1c) → verify score output in MongoDB
- [ ] **Telegram approval callback** (TUC-3.1b) — send test content, tap Approve via @Aurora_MIR_bot, verify status update
- [ ] **Proposal deck** (TUC-2.3a) — trigger brief webhook, confirm deck generated within 10 min
- [ ] **Postiz schedule** (TUC-5.1b) — schedule one test item, verify in dashboard
- [ ] Screen sharing started (share the right monitor/window)
- [ ] All browser tabs open and ready:
  - n8n workflow list (filtered by `MIR` tag)
  - SIT evidence / execution logs
  - Demo deck (presenter view)
  - Telegram demo chat with `@Aurora_MIR_bot`
  - Postiz dashboard (`http://80.225.198.184:{{postiz_port}}`)
  - 18-column Google Sheet tracker (`https://docs.google.com/spreadsheets/d/{{MIR_sheet_id}}`)
- [ ] Notifications silenced (Slack, email, calendar)
- [ ] Water bottle + phone on silent

## In-Demo Escape Hatches

| If this happens... | ...do this | Slide to skip to |
|---|---|---|
| Lead gen workflow fails on live trigger | "Let me show you a successful execution from earlier today" | SIT results slide (Slide 9) |
| Telegram bot `@Aurora_MIR_bot` not responding | "Bot token may have rotated — let me use this recorded demo" | Screen recording of approval flow |
| Postiz API error | Postiz is having a moment — "Let me show you the scheduled item in n8n logs" | Execution logs screenshot |
| AI scoring too slow | "The LLM is warming up — it's usually under 30s" | Performance metrics table |
| Proposal deck takes too long | "Deck generation is a 10-min job — here's one we prepared earlier" | Share Google Drive link |
| Credential error | "Sandbox creds rotate frequently — production won't have this issue" | Infrastructure slide |
| Client asks unrelated question | "Great question — let me note that for our next session" | Park in parking lot |
| Client seems lost | "Let me walk through this more simply..." | Training deck slide 3 |
| Shopify webhook not firing (attribution demo) | Test webhook manually via Shopify Admin UI | SIT results slide |
| MongoDB connection drops | "Let me restart the MongoDB service on the Oracle VM — 30 seconds" | Infrastructure slide |
| Ollama model unresponsive | "Let me switch to OpenAI for this demo — same results, faster" | AI scoring demo |

## Post-Demo Cleanup
- [ ] Send thank-you email within 2 hours
- [ ] Log any questions that came up (→ BRW parking lot or new TUC)
- [ ] Reset sandbox data for next demo:
  - `use miraya_sandbox` collections dropped
  - Postiz queue cleared
  - Telegram bot test messages deleted (via `@Aurora_MIR_bot`)
  - Google Drive demo decks moved to archive folder
  - Clear test data from MongoDB `miraya_sandbox`
- [ ] Schedule follow-up biweekly call (Friday 11:00 AM IST preferred)

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
