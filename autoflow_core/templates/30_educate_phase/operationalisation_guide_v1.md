# Operationalisation Guide — v1.0

> Daily playbook for the client's ops team. How to use + maintain the automation.
> Auto-generatable: Claude reads SIT + WDDs + production_hardening_checklist.

---

**Client:** `{{Client_Name}}`
**Version:** `v{{X}}`
**Last Updated:** `{{YYYY-MM-DD}}`

---

## Daily Checklist (Every Morning)

- [ ] Check Aurora `/status` — all workflows green?
- [ ] Open n8n → MIRAYA tag → any red executions in last 24h?
- [ ] Check Slack `#alerts-{{client}}` for overnight notifications
- [ ] Verify lead intake: `db.obs.{{client}}.{{tuc_id}}.count()` (expect {{N}} daily)
- [ ] Spot-check one workflow execution (n8n → execution → inspect)

## Weekly Checklist (Every Monday)

- [ ] Review execution trends: success rate, latency, error count
- [ ] Check credential expiry dates — any within 30 days?
- [ ] Review open support tickets from `post_golive_support_tracker`
- [ ] Clean up test data in sandbox
- [ ] Update ops guide if any workflow parameters changed

## Monthly Checklist (Every 1st)

- [ ] Full production hardening audit (run `workflow_linter.py --hardness-score`)
- [ ] Back up all workflow JSONs to `deployed_workflows/`
- [ ] Review eval metrics: `db.evals.{{client}}.{{tuc}}.find().sort({ts:-1}).limit(20)`
- [ ] Credential rotation check — rotate any creds with < 60 days expiry
- [ ] Client health scorecard update

## "How Do I…" Recipes

### Change a recipient email address

1. Open n8n → Workflows → find `{{Workflow_Name}}`
2. Click the email node
3. Update the "To" field
4. Click "Save"
5. Test: trigger a manual execution with sample data
6. Confirm email arrives at new address

### Pause a workflow

1. Open n8n → Workflows → find `{{Workflow_Name}}`
2. Toggle the "Active" switch to off (grey)
3. Slack/Telegram will not be affected — error workflow still runs
4. To resume: toggle back to green

### Add a new creator/influencer to the roster

1. Open the Google Sheet `{{Sheet_Name}}`
2. Add a new row with creator details
3. The automation will pick it up on the next scheduled run (or trigger manually)
4. Verify: check n8n execution log for "Creator added" entry

## Troubleshooting Tree

| Symptom | Diagnosis | Fix | Escalate To |
|---|---|---|---|
| No executions firing | Workflow is paused | Toggle Active switch | — |
| Email not sending | SMTP credentials expired | Rotate in n8n credential store | Support |
| Slack message not posting | Slack token revoked | Re-authenticate Slack OAuth | Support |
| MongoDB insert failing | Disk space full | SSH → `df -h` → clean old logs | Consultant |
| Rate limit errors (429) | API quota exceeded | Wait 1 hour, check retry worked | Consultant |
| All workflows failing | n8n instance down | SSH → `docker ps` → restart n8n | Consultant |

## Data Hygiene Rules

- Delete test records weekly from all CRMs/sheets
- Keep synthetic data payloads in `clients/{{ClientCode}}/build_artifacts/unit_tests/`
- Logs in MongoDB `obs.*` auto-expire after 90 days
- Never share production data in screenshots for training materials

## Credential Rotation Cadence

| Credential | Rotation Frequency | Last Rotated | Next Due |
|---|---|---|---|
| Google OAuth | 6 months | {{date}} | {{date}} |
| SMTP Password | 3 months | {{date}} | {{date}} |
| Slack Token | 12 months | {{date}} | {{date}} |
| OpenAI API Key | 3 months | {{date}} | {{date}} |

## Contact Tree

| Role | Name | Contact | When |
|---|---|---|---|
| Day-to-day support | {{Name}} | {{email/phone}} | Workflow broken, cred expired |
| Consultant | {{Name}} | {{email/phone}} | Feature request, scope change |
| Escalation | {{Name}} | {{email/phone}} | Critical outage, contract issue |

---

_Master template: `autoflow_core/templates/30_educate_phase/operationalisation_guide_v1.md`_
_Last validated against engine v9 — 2026-05-19_
