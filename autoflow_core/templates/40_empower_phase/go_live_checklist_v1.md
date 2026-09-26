# Go-Live Checklist — v1.0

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
- [ ] All workflows tagged `active` + correct client code (`{{ClientCode}}`)
- [ ] All workflows in "Active" state (green toggle)
- [ ] Workflow JSON snapshots exported to `clients/{{ClientCode}}/deployed_workflows/`

### Credentials
- [ ] All credentials rotated to production (not sandbox)
- [ ] Sandbox credentials disabled or removed
- [ ] Credential expiry dates logged in `obs.creds.{{client}}`
- [ ] No placeholder webhook URLs or Sheet IDs remain (CLAUDE.md hard rule #4)

### Error Handling
- [ ] Error workflow attached to every active workflow
- [ ] "Continue on Fail" set on all non-critical nodes
- [ ] Retry policies applied (3 attempts, exponential backoff)
- [ ] Rate-limit handling active (Safety Control Panel pattern)

### Observability
- [ ] Monitoring webhook live (Aurora `/status` returns green)
- [ ] Observability hooks logging to MongoDB `obs.{{client}}.*`
- [ ] "Save Manual Executions" enabled on all workflows
- [ ] Backup of all workflow JSONs exported to `deployed_workflows/`

### Infrastructure
- [ ] n8n instance stable (check recent executions — no errors)
- [ ] MongoDB disk space adequate (`df -h` on Oracle VM)
- [ ] PostgreSQL backups configured (if CRM data flows through)
- [ ] SSL certificate valid (https://n8n.linkright.in)

### Support
- [ ] Post-go-live support tracker initialised: `clients/{{client}}/golive_artifacts/support_tracker_{{client}}.xlsx`
- [ ] On-call rotation set (who gets Slack/Telegram alerts)
- [ ] Biweekly cadence first meeting scheduled
- [ ] Rollback plan documented (below)

### Sign-Off
- [ ] Client sign-off received (email with "APPROVED")
- [ ] UAT completed and signed
- [ ] Training completed (at least one session)
- [ ] Ops guide delivered to client

## Rollback Plan

| Scenario | Action | Responsible |
|---|---|---|
| Critical workflow fails within 1h of go-live | Deactivate workflow, revert to pre-go-live version | Consultant |
| Data corruption | Restore from last MongoDB backup | Infrastructure |
| Credential failure | Rotate credential, re-test | Support |
| n8n instance down | `docker restart n8n` on Oracle VM | Infrastructure |

## Post-Go-Live

- [ ] Monitor first 24 hours of executions closely
- [ ] Send "Go-Live Complete" confirmation to client
- [ ] Log any issues in support tracker
- [ ] Schedule week-1 check-in

---

_Master template: `autoflow_core/templates/40_empower_phase/go_live_checklist_v1.md`_
_Last validated against engine v9 — 2026-05-19_
