# Pre-Demo Runbook — v1.0

> Influencer marketing demo pre-flight checklist.
> The demo always breaks because Postiz creds expire or Telegram bot token resets or test data drifts.
> Run this 60 minutes before the demo. No exceptions.

---

## T-60 Checks (One Hour Before)

### Credentials
- [ ] All OAuth tokens valid (test: open n8n → workflow → test step)
- [ ] Sandbox credentials active (not expired)
- [ ] **Telegram Bot:** send `/start` to `@{{client}}_demo_bot` → confirm response
- [ ] **Postiz sandbox:** login at `{{postiz_sandbox_url}}` → confirm accessible
- [ ] **Google OAuth (Sheets/Gmail):** test step in any workflow using Sheets node
- [ ] **Slack:** post test message to `#alerts-{{client}}` channel
- [ ] **Stripe test mode** (if payouts demo): confirm test API key active
- [ ] **Shopify test store** (if attribution demo): confirm webhook endpoint healthy
- [ ] **HeyGen/Dubverse API** (if localization demo): quick curl test
- [ ] **OpenAI/LLM key:** test `gpt-4o-mini` responds within 5s

### Sandbox Data
- [ ] **MongoDB:** `db.sit.{{client}}.{{run_date}}.count()` — verify {{N}} lead data rows
- [ ] **Postgres:** `SELECT count(*) FROM scored_leads` — expected {{N}} scored records
- [ ] **Creator roster:** `db.creator_rosters.count()` — expected 5 creator profiles
- [ ] **Campaign briefs:** `db.campaign_briefs.count()` — expected 3 entries
- [ ] No stale data from previous demo runs (run: `use sit` → `db.dropDatabase()` if needed)
- [ ] Trigger payload files open on desktop: lead_webhook.json, brief_webhook.json, content_submission.json

### Infrastructure
- [ ] n8n instance reachable (`https://n8n.linkright.in`)
- [ ] All {{N}} demo workflows in "Active" state (filter by `{{client}}` tag)
- [ ] Execution history shows recent success (not errors) for each TUC
- [ ] **Telegram bot:** in demo Telegram group/channel with correct permissions
- [ ] **Postiz** content queue is empty (no stale schedules)
- [ ] **MongoDB** connection pool has capacity
- [ ] Screen recording software ready (Loom, QuickTime, etc.)
- [ ] Screen sharing tested (Zoom/Meet/Teams)
- [ ] Backup internet connection available (phone hotspot)

## T-15 Checks

- [ ] **Manual trigger** of lead gen workflow (TUC-1.1a) → confirm successful execution
- [ ] **AI scoring** (TUC-1.1c) → verify score output in MongoDB
- [ ] **Telegram approval callback** (TUC-3.1b) — send test content, tap Approve, verify status update
- [ ] **Proposal deck** (TUC-2.3a) — trigger brief webhook, confirm deck generated within 10 min
- [ ] **Postiz schedule** (TUC-5.1b) — schedule one test item, verify in dashboard
- [ ] Screen sharing started (share the right monitor/window)
- [ ] All browser tabs open and ready:
  - n8n workflow list (filtered by `{{client}}` tag)
  - SIT evidence / execution logs
  - Demo deck (presenter view)
  - Telegram demo chat
  - Postiz dashboard
  - Grafana (if monitoring demo)
- [ ] Notifications silenced (Slack, email, calendar)
- [ ] Water bottle + phone on silent

## In-Demo Escape Hatches

| If this happens... | ...do this | Slide to skip to |
|---|---|---|
| Lead gen workflow fails on live trigger | "Let me show you a successful execution from earlier today" | SIT results slide (Slide 9) |
| Telegram bot not responding | "Bot token may have rotated — let me use this recorded demo" | Screen recording of approval flow |
| Postiz API error | Postiz is having a moment — "Let me show you the scheduled item in n8n logs" | Execution logs screenshot |
| AI scoring too slow | "The LLM is warming up — it's usually under 30s" | Performance metrics table |
| Proposal deck takes too long | "Deck generation is a 10-min job — here's one we prepared earlier" | Share Google Drive link |
| Credential error | "Sandbox creds rotate frequently — production won't have this issue" | Infrastructure slide |
| Client asks unrelated question | "Great question — let me note that for our next session" | Park in parking lot |
| Client seems lost | "Let me walk through this more simply..." | Training deck slide 3 |
| Shopify webhook not firing (attribution demo) | Test webhook manually via Shopify Admin UI | SIT results slide |

## Post-Demo Cleanup
- [ ] Send thank-you email within 2 hours
- [ ] Log any questions that came up (→ BRW parking lot or new TUC)
- [ ] Reset sandbox data for next demo:
  - `use sit.*` collections dropped
  - Postiz queue cleared
  - Telegram bot test messages deleted
  - Google Drive demo decks moved to archive folder

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
