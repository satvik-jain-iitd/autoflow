# Go-Live Checklist — Influencer Marketing Vertical — v1.0

> Internal final pre-flight checklist. Consultant-facing.
> Every item must be checked before declaring "go-live."

---

**Client:** `{{Client_Name}}`
**Go-Live Date:** `{{YYYY-MM-DD}}`
**Consultant:** `{{Name}}`
**Version:** `v{{X}}`

---

## Pre-Flight Checks

### Workflow Status
- [ ] All {{28}} TUCs tagged `active` + correct client code (`{{ClientCode}}`)
- [ ] All workflows in "Active" state (green toggle)
- [ ] Workflow JSON snapshots exported to `clients/{{ClientCode}}/deployed_workflows/`

### Credentials
- [ ] All credentials rotated to production (not sandbox)
- [ ] Sandbox credentials disabled or removed
- [ ] Credential expiry dates logged in `obs.creds.{{client}}`
- [ ] No creator test accounts remain in production credential sets
- [ ] Social API tokens (Instagram, TikTok, YouTube, LinkedIn) refreshed and validated

### Error Handling
- [ ] Error workflow attached to every active workflow
- [ ] "Continue on Fail" set on all non-critical nodes
- [ ] Retry policies applied (3 attempts, exponential backoff)
- [ ] Rate-limit handling active for all social API nodes (Instagram 200/hr, TikTok 1000/day, YouTube 10,000/day)

### Observability
- [ ] Aurora bot live (`/status` returns green)
- [ ] MongoDB obs collections created: `obs.{{client}}.*` for all 28 TUCs
- [ ] "Save Manual Executions" enabled on all workflows
- [ ] Workflow JSONs exported to `deployed_workflows/`

### Infrastructure
- [ ] n8n instance stable (check recent executions — no errors)
- [ ] MongoDB disk space adequate (`df -h` on Oracle VM)
- [ ] PostgreSQL backups configured (if CRM data flows through)
- [ ] SSL certificate valid (https://n8n.linkright.in)

### Support
- [ ] Post-go-live support tracker initialised: `clients/{{client}}/golive_artifacts/support_tracker_{{client}}.xlsx`
- [ ] On-call rotation set (who gets Slack/Telegram alerts for creator payout failures, social API quota exhaustion)
- [ ] Biweekly cadence first meeting scheduled
- [ ] Rollback plan documented (below)

### Sign-Off
- [ ] Client sign-off received (email with "APPROVED")
- [ ] UAT completed and signed (all 28 TUCs tested with production data)
- [ ] Training completed (at least one session covering creator management, payout workflows, campaign setup)
- [ ] Ops guide delivered to client

## Rollback Plan

| Scenario | Action | Responsible |
|---|---|---|
| Creator payout workflow fails within 1h of go-live | Deactivate payout workflow, revert to manual payment | Consultant |
| Social API rate-limit exceeded | Switch to backup credential set, reduce execution frequency | Support |
| Data corruption in creator database | Restore from last MongoDB backup | Infrastructure |
| n8n instance down | `docker restart n8n` on Oracle VM | Infrastructure |
| Incorrect creator match (PBO 2) | Disable matching workflow, revert to manual selection | Consultant |

## Post-Go-Live

- [ ] Monitor first 24 hours of executions closely — especially PBO 4 (payout) and PBO 2 (creator matching)
- [ ] Send "Go-Live Complete" confirmation to client with TUC count
- [ ] Log any issues in support tracker
- [ ] Schedule week-1 check-in
- [ ] Validate social API quota consumption after first 24h

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
