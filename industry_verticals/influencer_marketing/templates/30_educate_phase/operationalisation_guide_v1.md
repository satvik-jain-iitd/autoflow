# Operationalisation Guide — v1.0

> Daily ops playbook for the influencer agency's operations team.
> How to use + maintain the automation day-to-day.
> Auto-generatable: Claude reads SIT + WDDs + production_hardening_checklist.

---

**Client:** `{{Client_Name}}`
**Agency:** `{{Agency_Name}}`
**Version:** `v{{X}}`
**Last Updated:** `{{YYYY-MM-DD}}`

---

## Daily Checklist (Every Morning)

- [ ] **Check Aurora `/status`** — all workflows green? If red → investigate immediately
- [ ] **Open n8n** → `{{client}}` tag → any red executions in last 24h?
- [ ] **Check Slack** `#alerts-{{client}}` for overnight notifications
- [ ] **Verify lead intake:** `db.obs.{{client}}.tuc-1.1a.count()` (expect `{{N}}` daily leads from RSS)
- [ ] **Verify PH intake:** `db.obs.{{client}}.tuc-1.1b.count()` (expect `{{N}}` daily PH items)
- [ ] **Spot-check creator matches:** Open n8n → TUC-2.2b → last execution → review match output
- [ ] **Telegram bot check:** Send `/status` to `@{{client}}_bot` — confirm responding

## Weekly Checklist (Every Monday)

- [ ] **Review campaign metrics:** Open Postiz dashboard → review last week's scheduled content → check failed posts
- [ ] **Spot-check Telegram approvals:** Scroll approval history — any requests older than 24h?
- [ ] **Check credential expiry dates:** Review cred rotation spreadsheet — any within 30 days?
- [ ] **Clean test data:**
  - `db.sit.*` collections — drop if present
  - Google Sheets test rows — archive or delete
  - Postiz test schedules — cancel
- [ ] **Review execution trends:** n8n → Statistics → success rate, avg latency, error count for past 7 days
- [ ] **Update ops guide** if any workflow parameters changed during the week

## Monthly Checklist (Every 1st)

- [ ] **Full hardening audit** — run `workflow_linter.py --hardness-score` on all active {{client}} workflows
- [ ] **Backup workflow JSONs** — export from n8n → save to `deployed_workflows/influencer/{{client}}/`
- [ ] **Eval review:** `db.evals.{{client}}.*.find().sort({ts:-1}).limit(20)` — review scoring accuracy
- [ ] **Credential rotation check** — rotate any creds with < 60 days expiry
- [ ] **Creator roster health:** Check `db.creator_rosters` — any dead profiles? (no posts in 90 days)
- [ ] **Client health scorecard update** — send to consultant

## "How Do I…" Recipes

### Add a new creator to the roster

1. Open the Google Sheet `{{Client_Name}} — Creator Roster`
2. Add a new row with: Creator Name, Profile URL, Niche, Follower Count, Engagement Rate, Contact Info
3. Automation picks it up on the next scheduled run (TUC-2.1a syncs within 5 min of next cron)
4. **To trigger immediately:** n8n → TUC-2.1a → "Execute Workflow" button
5. **Verify:** Check `db.creator_rosters.find({name: "{{new_creator_name}}"})` in MongoDB

### Modify an outreach email template

1. n8n → Workflows → `TUC-1.2b - Generate Personalized Draft`
2. Find the LLM Node → edit the `promptTemplate` parameter
3. Update the email body template (maintain `{{placeholder}}` variables)
4. Click "Save"
5. **Test:** Trigger a manual execution with a test lead → confirm new template used

### Pause a campaign approval workflow

1. n8n → Workflows → `TUC-3.1a - Request Content Approval`
2. Toggle the "Active" switch to off (grey)
3. This stops new approval requests from being sent to Telegram
4. **To resume:** Toggle back to green
5. Note: TUC-3.1b (Process Approval Decision) can stay active — it won't break anything

### Change payout thresholds (TUC-6.1b)

1. n8n → Workflows → `TUC-6.1b - Calculate & Execute Creator Payouts`
2. Find the Code/Switch node that checks commission thresholds
3. Update the threshold value (e.g., minimum ₹{{amount}} for payout)
4. Click "Save"
5. **Test:** Run a dry execution — check Stripe test mode for correct amounts

### Add a new RSS feed source

1. n8n → Workflows → `TUC-1.1a - Ingest RSS Lead Data`
2. Find the HTTP Request node → edit the URL parameter
3. Add the new RSS feed URL to the list
4. Click "Save"
5. **Test:** Trigger manual execution → verify new feed items in `rss_lead_data` collection

## Troubleshooting Tree

| Symptom | Diagnosis | Fix | Escalate To |
|---|---|---|---|
| No executions firing for lead gen | Workflow is paused (inactive) | Toggle Active switch to green | — |
| RSS feed returning 0 items | Feed URL changed or expired | Update feed URL in TUC-1.1a HTTP Request node | Support if URL unknown |
| Lead scoring producing empty results | LLM API key expired | Rotate in n8n credential store | Support |
| Telegram bot not responding | Bot token revoked by BotFather | Regenerate token → update n8n credential | Support |
| Telegram approval callback not working | Webhook URL changed | Update BotFather webhook: `/setwebhook` | Support |
| Postiz schedule failing | Postiz API token expired | Regenerate in Postiz → update n8n credential | Support |
| Email not sending | SMTP credentials expired | Rotate SMTP password in n8n | Support |
| Slack message not posting | Slack token revoked | Re-authenticate Slack OAuth | Support |
| MongoDB insert failing | Disk space full on MongoDB host | SSH → `df -h` → clean old logs from `obs.*` collections | Consultant |
| Creator match quality poor | Embeddings stale or roster outdated | Re-run TUC-2.2a for all creators | Consultant |
| Rate limit errors (429) — any API | API quota exceeded | Wait 1 hour, check retry mechanism worked | Consultant |
| All workflows failing | n8n instance down | SSH → `docker ps` → restart n8n container | Consultant |
| Proposal deck not generating | Google Slides API quota exceeded | Check GCP console → wait for quota reset | Consultant |
| Shopify webhook not received | Webhook address changed in Shopify | Update Shopify Admin → Notifications → Webhook URL | Client's store admin |

## Credential Rotation Cadence

| Credential | Rotation Frequency | Last Rotated | Next Due |
|---|---|---|---|
| Google OAuth (Sheets/Gmail) | 6 months | {{date}} | {{date}} |
| SMTP Password | 3 months | {{date}} | {{date}} |
| Slack Token | 12 months | {{date}} | {{date}} |
| OpenAI/LLM API Key | 3 months | {{date}} | {{date}} |
| Social APIs (Instagram/TikTok) | 12 months | {{date}} | {{date}} |
| Postiz API Token | 12 months | {{date}} | {{date}} |
| Stripe Test Key | As needed (test mode) | {{date}} | {{date}} |
| Stripe Live Key | 12 months | {{date}} | {{date}} |
| Shopify API Key | 12 months | {{date}} | {{date}} |
| HeyGen/Dubverse API Key | 12 months | {{date}} | {{date}} |
| Telegram Bot Token | On breach suspicion | {{date}} | {{date}} |
| MongoDB Connection String | 12 months | {{date}} | {{date}} |

## Contact Tree

| Role | Name | Contact | When |
|---|---|---|---|
| Day-to-day support | {{Name}} | {{email/phone}} | Workflow broken, cred expired, Telegram down |
| Consultant (engagement lead) | {{Name}} | {{email/phone}} | Feature request, scope change, escalation |
| Escalation (critical outage) | {{Name}} | {{email/phone}} | All workflows down, data loss, security incident |
| Postiz support | {{Name}} | {{postiz_support_email}} | Postiz-specific issues (scheduling, API) |
| Client's IT / Shopify admin | {{Name}} | {{email/phone}} | Shopify webhook config, store permissions |

## Data Hygiene Rules

- Delete test records weekly from all CRMs/sheets/MongoDB
- Keep synthetic data payloads in `clients/{{ClientCode}}/build_artifacts/unit_tests/`
- Logs in MongoDB `obs.*` collections auto-expire after 90 days
- Never share production data in screenshots for training materials
- Creator profiles with zero activity > 6 months → flag for review, do not auto-delete
- Campaign briefs > 12 months old → archive to `archived_briefs` collection

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
