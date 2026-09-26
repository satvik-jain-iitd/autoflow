# Post-Go-Live Support Tracker — v1.0

> Bug-report format + triage workflow.
> Companion doc for the `.xlsx` tracker. Form auto-creates bd issues.
> Master file: `autoflow_core/templates/40_empower_phase/post_golive_support_tracker_v1.xlsx`

---

## Tab 1: Bug Intake

| Column | Description | Example |
|---|---|---|
| Bug ID | Auto-increment | `BUG-001` |
| Reported On | Date | `2026-05-20` |
| Reporter | Who reported it | `Client: Sanika` / `Internal: Satvik` |
| Workflow ID | n8n workflow ID | `12345` |
| TUC ID | Related TUC | `TUC-1.1a` |
| Symptom | What went wrong | "Email not sent to lead" |
| Repro Steps | Step-by-step | 1. Add lead to Sheet 2. Wait 5 min 3. Check email |
| Severity | P0/P1/P2/P3 | `P1` |
| Status | New/Triaged/In-progress/Fixed/Won't-fix/Verified | `New` |
| Assignee | Who's working on it | `Satvik` |
| Fix Description | What was changed | "Re-configured email node auth" |
| Closed On | Date closed | `2026-05-21` |
| Root Cause Category | Category | `Credential` / `Config` / `Bug` / `Data issue` / `External` |
| Prevention Added | What prevents recurrence | "Added credential expiry monitoring" |

### Severity Definitions

- **P0 — Critical**: Production down, data loss, revenue impact. Fix within 4 hours.
- **P1 — High**: Major feature broken, no workaround. Fix within 24 hours.
- **P2 — Medium**: Feature partially broken, workaround exists. Fix within 1 week.
- **P3 — Low**: Cosmetic, minor inconvenience. Fix within 1 month.

## Tab 2: SLA Matrix

| Severity | Response Time | Update Frequency | Escalation |
|---|---|---|---|
| P0 | < 1 hour | Every 2 hours | Consultant → Founder |
| P1 | < 4 hours | Daily | Consultant |
| P2 | < 24 hours | Weekly | Auto-assigned |
| P3 | < 1 week | Per sprint | Backlog |

## Tab 3: Triage Protocol

1. **Triage** (support receives bug): Set Status = `Triaged`, Assignee = appropriate person
2. **Diagnose** (assignee investigates): Root Cause Category filled
3. **Fix**: Status = `In-progress`, Fix Description drafted
4. **Verify**: Status = `Fixed`, reporter confirms
5. **Close**: Status = `Verified`, Closed On = today

### Auto-Creation of bd Issues

When a bug is entered with Severity P0 or P1:
- Aurora bot auto-creates a bd issue
- Links bug ID to bd issue
- Sends Slack alert to #alerts-{{client}}

---

_Master template companion: `autoflow_core/templates/40_empower_phase/post_golive_support_tracker_v1.xlsx`_
_Last validated against engine v9 — 2026-05-19_
