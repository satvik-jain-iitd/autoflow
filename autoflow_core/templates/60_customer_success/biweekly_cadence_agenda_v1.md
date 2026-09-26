# Biweekly Cadence Agenda — v1.0

> Standing 30-min meeting agenda for post-implementation support cadence.
> Master template file: `autoflow_core/templates/60_customer_success/biweekly_cadence_agenda_v1.md`

---

**Client:** `{{Client_Name}}`
**Cadence Date:** `{{YYYY-MM-DD}}`
**Attendees:** `{{CS Manager, Client contacts}}`
**Version:** `v{{X}}`

---

## Agenda (30 min)

| Time | Segment | Facilitator |
|---|---|---|
| 0:00–0:05 | Wins since last check-in | CS |
| 0:05–0:15 | Open bugs + support tickets | CS |
| 0:15–0:20 | Enhancements requested | Client |
| 0:20–0:25 | Upsell / expansion signals | CS |
| 0:25–0:30 | Action items review | Both |

## 0:00–0:05 — Wins (5 min)

- {{Win 1 — e.g., "Lead gen workflow processed 200 leads this month"}}
- {{Win 2 — e.g., "Response time improved from 4 hours to 3 minutes"}}

## 0:05–0:15 — Open Bugs (10 min)

Review from support tracker (bug intake tab):

| Bug ID | TUC | Severity | Status | ETA |
|---|---|---|---|---|
| BUG-{{N}} | TUC-{{ID}} | P{{0/1/2/3}} | {{Status}} | {{Date}} |

_If no open bugs: confirm client has nothing to report._

## 0:15–0:20 — Enhancements (5 min)

- {{Enhancement 1}}
- {{Enhancement 2}}

→ Decision: ☐ Include in current scope ☐ CO needed ☐ Park for next SOW

## 0:20–0:25 — Expansion Signals (5 min)

- ☐ Usage spike (workflow executions up {{N}}% WoW)
- ☐ New persona requesting access
- ☐ Request beyond current TUCs
- ☐ Competitor mention
- ☐ Other: {{Signal}}

## 0:25–0:30 — Action Items (5 min)

| Action | Owner | Due Date |
|---|---|---|
| {{Action}} | {{Name}} | {{Date}} |

---

## Action Tracker (xlsx)

Master template: `autoflow_core/templates/60_customer_success/biweekly_action_tracker_v1.xlsx`

Columns: AI-ID, Date raised, Topic, Owner, Due date, Status, Outcome notes

Automatically imports:
- Open bugs from support tracker (#19)
- Open COs from change management (#22)

---

_Master template: `autoflow_core/templates/60_customer_success/biweekly_cadence_agenda_v1.md`_
_Last validated against engine v9 — 2026-05-19_
