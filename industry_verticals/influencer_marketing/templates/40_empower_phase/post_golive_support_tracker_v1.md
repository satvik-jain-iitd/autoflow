# Post-Go-Live Support Tracker — Influencer Marketing Vertical — v1.0

> Bug-report format + triage workflow for influencer marketing automations.
> Companion doc for the `.xlsx` tracker. Form auto-creates bd issues.

---

## Tab 1: Bug Intake

| Column | Description | Example |
|---|---|---|
| Bug ID | Auto-increment | `BUG-001` |
| Reported On | Date | `2026-05-20` |
| Reporter | Who reported it | `Client: Sanika` / `Internal: Satvik` |
| Workflow ID | n8n workflow ID | `12345` |
| TUC ID | Related TUC | `TUC-2.1a` (Creator Matching) |
| Symptom | What went wrong | "Creator not found in database despite correct handle" |
| Repro Steps | Step-by-step | 1. Enter creator Instagram handle 2. Run matchup 3. Returns empty |
| Severity | P0/P1/P2/P3 | `P2` |
| Status | New/Triaged/In-progress/Fixed/Won't-fix/Verified | `New` |
| Assignee | Who's working on it | `Satvik` |
| Fix Description | What was changed | "Added Instagram handle normalization in matching node" |
| Closed On | Date closed | `2026-05-21` |
| Root Cause Category | Category | `Credential` / `Config` / `Bug` / `Data issue` / `External` / `API limit` |
| Prevention Added | What prevents recurrence | "Added handle validation on input" |

### Severity Definitions

- **P0 — Critical**: Creator payouts failing, campaign deployment blocked, data loss. Fix within 4 hours.
- **P1 — High**: Major TUC broken (creator matching, content approval), no workaround. Fix within 24 hours.
- **P2 — Medium**: TUC partially broken, workaround exists (e.g., manual creator outreach). Fix within 1 week.
- **P3 — Low**: Cosmetic dashboard issue, reporting discrepancy < 5%. Fix within 1 month.

### Influencer-Specific Bug Categories

| Category | Examples |
|---|---|
| API Rate Limit | Instagram quota exhausted, TikTok daily cap hit |
| Creator Data | Missing creator profile, stale follower count |
| Payout Error | Wrong amount calculated, duplicate payment triggered |
| Content Matching | Wrong content type assigned, approval routing failed |
| Credential Expired | Social API token expired, OAuth refresh failed |

## Tab 2: SLA Matrix

| Severity | Response Time | Update Frequency | Escalation |
|---|---|---|---|
| P0 | < 1 hour | Every 2 hours | Consultant → Founder |
| P1 | < 4 hours | Daily | Consultant |
| P2 | < 24 hours | Weekly | Auto-assigned |
| P3 | < 1 week | Per sprint | Backlog |

## Tab 3: Triage Protocol

1. **Triage** (support receives bug): Set Status = `Triaged`, Assignee = appropriate person
2. **Diagnose** (assignee investigates): Root Cause Category filled, check if API quota issue
3. **Fix**: Status = `In-progress`, Fix Description drafted
4. **Verify**: Status = `Fixed`, reporter confirms with test execution
5. **Close**: Status = `Verified`, Closed On = today

### Auto-Creation of bd Issues

When a bug is entered with Severity P0 or P1:
- Aurora bot auto-creates a bd issue
- Links bug ID to bd issue
- Sends Slack alert to #alerts-{{client}}
- For P0 payout bugs: also alerts founder via Telegram

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
