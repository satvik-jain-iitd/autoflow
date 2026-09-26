# CS Handoff Document — v1.0

> Consultant → CS team handoff. Includes anonymous consultant feedback section (visible to CS only).

---

**Client:** `{{Client_Name}}`
**Handoff Date:** `{{YYYY-MM-DD}}`
**Consultant:** `{{Name}}`
**CS Manager:** `{{Name}}`
**Version:** `v{{X}}`

---

## 1. Client Snapshot

| Field | Value |
|---|---|
| Company | |
| Industry | |
| Team size | |
| Decision-maker | Name, title, contact |
| Daily users | Names |
| IT contact | Name, contact |
| Deployment model | ☐ Managed ☐ On-Prem |
| Go-live date | |

## 2. Deployed TUC Inventory

| TUC ID | Name | Workflow ID (n8n) | Status | WDD Link |
|---|---|---|---|---|
| TUC-1.1a | LinkedIn Scrape → CRM | `12345` | Live | `link to WDD` |

## 3. Deployment Model + Infrastructure

- n8n instance: `{{url}}`
- MongoDB connection: shared via secrets vault
- PostgreSQL accessed: Yes/No
- Credentials locations: n8n native store (IDs documented)
- Monitoring: Aurora bot at `@{{aurora_bot_username}}`

## 4. Credential Locations

| Service | Credential Name (n8n) | Cred ID | Expiry |
|---|---|---|---|
| Google OAuth2 | `GoogleSheets-{{ClientCode}}` | `abc123` | 2026-11-20 |
| Slack | `Slack-{{ClientCode}}` | `def456` | 2027-05-19 |

## 5. Known Issues + Workarounds

| Issue | TUC Affected | Severity | Workaround | Fix Timeline |
|---|---|---|---|---|
| {{Issue}} | {{TUC}} | P2 | {{Workaround}} | Next sprint |

## 6. Ops Team Contacts

| Role | Name | Email/Phone | Notes |
|---|---|---|---|
| Decision-maker | | | Final approval authority |
| Daily user | | | Ops guide holder |
| IT contact | | | Credential rotation |

## 7. Upsell Signals (Observed During Build/Educate)

| Signal | Description | Potential TUC |
|---|---|---|
| {{Signal}} | {{e.g., "Client asked if we can also automate Instagram"}} | New outreach TUC |

## 8. Expansion Opportunities (Link to Gap Analysis)

- {{Opportunity 1}}
- {{Opportunity 2}}

## 9. Biweekly Cadence Preferences

- Preferred day/time: `{{Day}}, {{Time}} {{Timezone}}`
- Preferred format: Video call / Phone / Email
- Attendees: `{{List of attendees}}`

## 10. Anonymous Consultant Feedback (CS Only — NOT Shared with Client)

| Dimension | Rating (1-5) | Notes |
|---|---|---|
| Client relationship temperature | | |
| Payment behaviour | | |
| Scope-creep tendency | | |
| Technical sophistication | | |
| Advocacy potential | | |
| Overall account health | | |

---

_Master template: `autoflow_core/templates/60_customer_success/cs_handoff_doc_v1.md`_
_Last validated against engine v9 — 2026-05-19_
