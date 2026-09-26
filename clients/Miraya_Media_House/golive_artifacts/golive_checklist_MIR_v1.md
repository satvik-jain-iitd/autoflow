# Go-Live Checklist — Miraya Media House (MIR) — v1.0

> Internal final pre-flight checklist. Consultant-facing.
> Every item must be checked before declaring "go-live."

---

**Client:** Miraya Media House
**Go-Live Date:** June 2026
**Consultant:** Satvik
**Version:** v1.0

---

## Pre-Flight Checks

### Workflow Status
- [ ] All **28 TUCs** tagged `active` + correct client code (`MIR`)
- [ ] All workflows in "Active" state (green toggle)
- [ ] Workflow JSON snapshots exported to `clients/MIR/deployed_workflows/`
- [ ] Naming convention verified: `MIR-{PBO}-{PBUC}-{ShortDesc}`

### Credentials
- [ ] All credentials rotated to production (remove -SANDBOX suffixes)
- [ ] Sandbox credentials disabled or removed
- [ ] Credential expiry dates logged: Google OAuth (Nov 2026), OpenAI (Sep 2026), Slack (Jun 2027)
- [ ] No creator test accounts remain in production credential sets
- [ ] Social API tokens (Postiz, Telegram) refreshed and validated
- [ ] Local Ollama models (gemma3:1b, llama3.2:1b, qwen2.5:1.5b) running on Oracle VM

### Error Handling
- [ ] Error workflow attached to every active workflow
- [ ] "Continue on Fail" set on all non-critical nodes
- [ ] Retry policies applied (3 attempts, exponential backoff)
- [ ] Rate-limit handling active for RSS feeds, OpenAI API, Telegram API

### Observability
- [ ] Aurora bot live (`/status` returns green) at `@Aurora_MIR_bot`
- [ ] MongoDB obs collections created: `obs.mir.*` for all 28 TUCs
- [ ] "Save Manual Executions" enabled on all workflows
- [ ] Workflow JSONs exported to `clients/Miraya_Media_House/deployed_workflows/`
- [ ] Grafana dashboard configured on Oracle VM

### Infrastructure
- [ ] n8n instance stable at https://n8n.linkright.in (check recent executions — no errors)
- [ ] MongoDB v8.0.20 disk space adequate (`df -h` on Oracle VM — expected 24GB RAM, 4 OCPUs)
- [ ] PostgreSQL (Postiz Docker container) running: `postiz_postiz-db_1`
- [ ] SSL certificate valid (https://n8n.linkright.in)
- [ ] Ollama models loaded: `ollama list` → gemma3:1b, llama3.2:1b, qwen2.5:1.5b present
- [ ] Postiz Docker container healthy: `docker ps | grep postiz`

### Support
- [ ] Post-go-live support tracker initialised: `clients/Miraya_Media_House/golive_artifacts/support_tracker_MIR_v1.md`
- [ ] On-call rotation set: Satvik gets Telegram/Telegram alerts for workflow failures
- [ ] Biweekly cadence first meeting scheduled: **Friday 11:00 AM IST** (video call, Satvik + MIR team)
- [ ] Rollback plan documented (below)
- [ ] 18-column Google Sheet tracker initialized

### Sign-Off
- [ ] Client sign-off received (email from Sanika with "APPROVED")
- [ ] UAT completed and signed (all 28 TUCs tested with production data)
- [ ] Training completed (at least one session covering lead mgmt, creator matching, approval workflow)
- [ ] Ops guide delivered to client

## Rollback Plan

| Scenario | Action | Responsible |
|---|---|---|
| Lead scoring pipeline fails within 1h of go-live | Revert to manual lead scoring in 18-column tracker | Satvik |
| Telegram approval bot stops responding | Re-verify @Aurora_MIR_bot token with BotFather | Satvik |
| Data corruption in lead database | Restore from last `mongodump` on Oracle VM (80.225.198.184) | Satvik |
| n8n instance down | `docker restart n8n` on Oracle VM | Satvik |
| Incorrect creator match (PBO 2) | Disable matching workflow, revert to manual selection | Satvik |
| Auto-send fires without Sanika's approval (PBO 1) | Audit trigger: Sanika reviews every draft → auto-send FORBIDDEN by design | Sanika / Satvik |

## Post-Go-Live

- [ ] Monitor first 24 hours of executions closely — especially PBO 1 (lead gen) and PBO 2 (creator matching)
- [ ] Send "Go-Live Complete" confirmation to client (Satvik + Sanika) with TUC count
- [ ] Log any issues in support tracker
- [ ] Schedule week-1 check-in (Friday 11:00 AM IST cadence)
- [ ] Validate Telegram bot responsiveness after first 24h
- [ ] Check MongoDB obs collections have data for all active TUCs

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
