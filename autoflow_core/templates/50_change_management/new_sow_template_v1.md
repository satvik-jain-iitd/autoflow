# New SOW Template — v1.0

> Big new requests or expansions need a full SOW.
> Includes CS handoff hooks at the end.

---

**SOW ID:** `SOW-{{ClientCode}}-{{NNN}}`
**Client:** `{{Client_Name}}`
**Date:** `{{YYYY-MM-DD}}`
**Version:** `v{{X}}`

---

## Cover

| Field | Value |
|---|---|
| Client name | |
| SOW title | |
| Consultant | |
| CS Manager (post-handoff) | |
| Dates | Start: {{Date}} — End: {{Date}} |
| Original BRW ref | `{{BRW_ID}}` (v{{X}}) |

## Executive Summary

{{2-3 sentence summary of what this SOW covers, why it matters to the client, and the expected outcome.}}

## Background

{{What's the context? Which PBOs/PBUCs does this address? What existing automations does this build on?}}

## Proposed PBOs / PBUCs / TUCs

| PBO ID | PBO Name | PBUC ID | PBUC Name | TUC ID | TUC Name | Est. Hours |
|---|---|---|---|---|---|---|
| PBO-{{N}} | | PBO-{{N}}.{{M}} | | TUC-{{ID}} | | {{Hrs}} |

## Deployment Model

☐ **Managed Platform** — Monthly subscription, hosted on our infrastructure
☐ **On-Prem / Self-Hosted** — Deployed on client's infrastructure

## Pricing

| Item | Amount | Notes |
|---|---|---|
| One-time setup fee | ₹ {{Amount}} | Covers discovery + build for {{N}} TUCs |
| Monthly subscription | ₹ {{Amount}}/mo | Ongoing support, monitoring, maintenance |
| Additional TUCs (post-launch) | ₹ {{Amount}}/TUC | Per change order |
| **Total year 1** | **₹ {{Amount}}** | Setup + 12 months subscription |

## Timeline

| Phase | Milestone | Target Date |
|---|---|---|
| Plan | BRW signed | Week 1 |
| Build | All TUCs built + SIT passed | Week 3 |
| Educate | Training + UAT completed | Week 4 |
| Go-Live | Production deployment | Week 5 |
| Empower | Handoff to CS | Week 6 |
| QBR 1 | First quarterly review | Month 3 |

## Success Criteria

| TUC ID | Success Metric | Target |
|---|---|---|
| TUC-{{ID}} | {{Metric}} | {{Target}} |

## Out-of-Scope (Explicitly Excluded)

- {{Item 1}}
- {{Item 2}}

## Assumptions

- {{Assumption 1 — e.g., "Client will provide API keys within 3 business days of request"}}
- {{Assumption 2}}
- {{Assumption 3}}

## Terms

- Payment: Net 15
- Cancellation: 30 days notice
- Data ownership: Client retains all data
- SLA: P0 < 4h, P1 < 24h (business hours)

## Sign-Off

**Client:** I have read and agree to the terms above.

Client name: ________________________
Title: ________________________
Date: ________________________

---

## CS Handoff Hook

After sign-off:
1. New project shell created: `clients/{{ClientCode}}/sow-{{NNN}}/`
2. CS Manager assigned in tracker
3. Kickoff scheduled per timeline above

_Master template: `autoflow_core/templates/50_change_management/new_sow_template_v1.md`_
_Last validated against engine v9 — 2026-05-19_
