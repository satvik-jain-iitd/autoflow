# Operationalisation Guide — Miraya Media House (MIR) — v1.0

> Daily ops playbook for Miraya's operations team.
> How to use + maintain the automation day-to-day.

---

**Client:** Miraya Media House
**Agency:** Miraya Media House (internal team)
**Version:** v1.0
**Last Updated:** 2026-05-19

---

## Daily Checklist (Every Morning)

- [ ] **Check Aurora `/status`** — all workflows green? If red → investigate immediately
- [ ] **Open n8n** → `MIR` tag → any red executions in last 24h?
- [ ] **Check Telegram** @Aurora_MIR_bot for overnight notifications (also check `#alerts-mir` Slack)
- [ ] **Verify lead intake:** `db.obs.mir.tuc-1.1a.count()` (expect **5-15** daily leads from RSS + PH)
- [ ] **Verify PH intake:** `db.obs.mir.tuc-1.1b.count()` (expect **3-5** daily PH items)
- [ ] **Spot-check creator matches:** Open n8n → MIR-CONV-MATCH-Search → last execution → review match output
- [ ] **Telegram bot check:** Send `/status` to `@Aurora_MIR_bot` — confirm responding
- [ ] **Spot-check 1 outreach draft** — review Sanika's brand voice consistency (witty, casual, confident)

## Weekly Checklist (Every Monday)

- [ ] **Review campaign metrics in 18-column tracker:** Open Google Sheet → review last week's scheduled content → check failed posts in Postiz
- [ ] **Spot-check Telegram approvals:** Scroll approval history — any requests older than 24h?
- [ ] **Check credential expiry dates:** Google OAuth (due Nov 2026), OpenAI (due Sep 2026), Slack (due Jun 2027)
- [ ] **Clean test data:**
  - `db.miraya_sandbox.*` collections — archive or delete
  - 18-column tracker test rows — archive or delete
  - Postiz test schedules — cancel
- [ ] **Review execution trends:** n8n → Statistics → success rate, avg latency, error count for past 7 days
- [ ] **Update ops guide** if any workflow parameters changed during the week

## Monthly Checklist (Every 1st)

- [ ] **Full hardening audit** — run `workflow_linter.py --hardness-score` on all active MIR workflows
- [ ] **Backup workflow JSONs** — export from n8n → save to `clients/Miraya_Media_House/deployed_workflows/`
- [ ] **Eval review:** `db.evals.mir.*.find().sort({ts:-1}).limit(20)` — review scoring accuracy
- [ ] **Credential rotation check** — rotate any creds with < 60 days expiry (Google OAuth, OpenAI)
- [ ] **Creator roster health:** Check `db.creator_rosters` — any dead profiles? (no posts in 90 days)
- [ ] **Client health scorecard update** — send to Satvik (consultant)

## "How Do I…" Recipes

### Add a new creator to the roster

1. Open the 18-column Google Sheet tracker
2. Add a new row with: Creator Name, Profile URL, Niche, Follower Count, Engagement Rate, Contact Info, Geo (India/US)
3. MongoDB picks it up on the next scheduled run (TUC-2.1a syncs within 5 min of next cron)
4. **To trigger immediately:** n8n → MIRAYA-PBO2-TUC2.1a-CreatorRosterPaste → "Execute Workflow" button
5. **Verify:** Check `db.miraya.creator_rosters.find({name: "{{new_creator_name}}"})` in MongoDB

### Modify an outreach email template

1. n8n → Workflows → `MIR-REV-OUTREACH-Draft` (PBO1-TUC1.2b-DraftGeneration)
2. Find the AI Agent node → edit the `promptTemplate` parameter
3. Update the email body template (maintain Sanika's brand voice: witty, casual, confident)
4. Click "Save"
5. **Test:** Trigger a manual execution with a test lead → confirm new template used
6. **Note:** Sanika must review every draft — auto-send is NEVER enabled per MIR policy

### Pause a campaign approval workflow

1. n8n → Workflows → `MIR-OPS-APPROVAL-Request` (PBO3-TUC3.1a-ContentApproval)
2. Toggle the "Active" switch to off (grey)
3. This stops new approval requests from being sent to Telegram
4. **To resume:** Toggle back to green
5. Note: `MIR-OPS-APPROVAL-Process` (TUC-3.1b) can stay active — it won't break anything

### Change payout thresholds (PBO 6 — not yet live)

1. Planned for future deployment — see `new_sow_pbo5_ugc_repurposing_MIR_v1.md`
2. Credential: Stripe test mode keys + Shopify store URL will be configured at go-live

### Add a new RSS feed source

1. n8n → Workflows → `MIR-REV-LEADGEN-RSS` (PBO1-TUC1.1a-LeadIngest)
2. Find the RSS Feed Read node → edit the URL parameter
3. Add the new RSS feed URL to the list (e.g., new blog or news source for lead gen)
4. Click "Save"
5. **Test:** Trigger manual execution → verify new feed items in MongoDB `obs.mir.tuc-1.1a`

### Check lead status in MongoDB

```bash
# Connect to MongoDB on Oracle VM
mongosh mongodb://80.225.198.184:27017

# Check latest leads
db.obs.mir.tuc-1.1a.find().sort({ts:-1}).limit(10)

# Check lead scores
db.obs.mir.tuc-1.1b.find().sort({ts:-1}).limit(10)

# Check creator matches
db.obs.mir.tuc-2.2b.find().sort({ts:-1}).limit(10)
```

## Troubleshooting Tree

| Symptom | Diagnosis | Fix | Escalate To |
|---|---|---|---|
| No executions firing for lead gen | Workflow is paused (inactive) | Toggle Active switch to green | — |
| RSS feed returning 0 items | Feed URL changed or expired | Update feed URL in RSS node | Satvik if URL unknown |
| Lead scoring producing empty results | OpenAI API key expired | Rotate in n8n credential store | Satvik |
| Telegram bot not responding | Bot token revoked by BotFather | Regenerate token with BotFather → update n8n `Telegram-MIR` credential | Satvik |
| Telegram approval callback not working | Webhook URL changed | Update BotFather webhook: `/setwebhook https://n8n.linkright.in/webhook/telegram-callback` | Satvik |
| Postiz schedule failing | Postiz API token expired | Regenerate in Postiz → update n8n `Postiz-MIR` credential | Satvik |
| Email not sending | Gmail OAuth expired (6mo cycle) | Re-authenticate Google OAuth in n8n | Satvik |
| Slack message not posting | Slack token revoked | Re-authenticate Slack OAuth | Satvik |
| MongoDB insert failing | Disk space full on Oracle VM | SSH → `ssh ubuntu@80.225.198.184` → `df -h` → clean old logs from `obs.*` collections | Satvik |
| Creator match quality poor | Embeddings stale or roster outdated | Re-run MIR-CONV-MATCH-Embed (TUC-2.2a) for all creators | Satvik |
| Rate limit errors (429) — any API | API quota exceeded | Wait 1 hour, check retry mechanism worked | Satvik |
| All workflows failing | n8n instance down | SSH → `docker ps` → restart n8n container | Satvik |
| Proposal deck not generating | Google Slides API quota exceeded | Check GCP console → wait for quota reset | Satvik |
| Shopify webhook not received | Webhook address changed in Shopify | Update Shopify Admin → Notifications → Webhook URL | Abhijeet (creator outreach) |
| LinkedIn scraping not working | Auto-scraping is banned | Use LinkedIn DevTools snippet only (manual capture) | Satvik |
| Ollama models returning gibberish | Local LLM model crashed | SSH → `ollama pull gemma3:1b` to restart model | Satvik |

## Credential Rotation Cadence

| Credential | Rotation Frequency | Last Rotated | Next Due |
|---|---|---|---|
| Google OAuth (Sheets/Gmail) | 6 months | May 2026 | November 2026 |
| SMTP Password (if separate) | 3 months | May 2026 | August 2026 |
| Slack Token | 12 months | June 2026 | June 2027 |
| OpenAI/LLM API Key | 3 months | June 2026 | September 2026 |
| Postiz API Token | 12 months | June 2026 | June 2027 |
| Stripe Test Key | As needed | — | — |
| Stripe Live Key | 12 months | TBD | TBD |
| Shopify API Key | 12 months | TBD | TBD |
| HeyGen API Key | 12 months | TBD | TBD |
| Telegram Bot Token (@Aurora_MIR_bot) | On breach suspicion | June 2026 | Never-rotate but re-verify |
| MongoDB Connection String | 12 months | June 2026 | June 2027 |

## Contact Tree

| Role | Name | Contact | When |
|---|---|---|---|
| Day-to-day support | Sanika (brand voice/approver) | sanika@mirayamediahouse.com, Telegram | Workflow broken, cred expired, draft review |
| Consultant (engagement lead) | Satvik | Telegram (direct) | Feature request, scope change, critical escalation |
| Escalation (critical outage) | Satvik | Telegram + Phone | All workflows down, data loss, security incident |
| Postiz support | Satvik | n8n → Docker on VM | Postiz-specific issues (scheduling, API) |
| Creator outreach | Abhijeet (intern) | abhijeet@mirayamediahouse.com | LinkedIn manual paste, creator onboarding |
| CS Manager (post-handoff) | {{CS_Manager_name}} | TBD | Account management, biweekly cadence |

## Data Hygiene Rules

- Delete test records weekly from MongoDB `miraya_sandbox.*` collections
- Keep synthetic data payloads in `clients/MIR/build_artifacts/unit_tests/`
- Logs in MongoDB `obs.*` collections auto-expire after 90 days
- Never share production data in screenshots for training materials
- Creator profiles with zero activity > 6 months → flag for review, do not auto-delete
- Campaign briefs > 12 months old → archive to `archived_briefs` collection
- 18-column Google Sheet tracker is source of truth for operational tracking
- India ops: Telegram approvals + WhatsApp logging; US ops: HN/PH tracking

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
