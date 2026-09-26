# Blueprint Template — v2.0

> Per-vertical blueprint structure. Improved from v1 with market context, data schema columns, success metrics, India-vs-US split, and sub-workflow recommendations.
> Generator reads this to seed `client_mapping/` gap analysis.

---

## Header

**Vertical:** `{{Vertical_Name}}` (e.g., Influencer Marketing)
**Market Context:**
- Primary geography: `{{India / US / Both}}`
- Market maturity: `{{Early / Growing / Mature}}`
- Key trends: `{{Trend_1}}, {{Trend_2}}`
- Regulatory notes: `{{GDPR / DPDP Act / None}}`
- India-vs-US differences: `{{Key differences}}`

---

## §1 PBO / PBUC Table

| PBO ID | PBO Name | PBO Definition | PBUC ID | PBUC Name | PBUC Priority |
|---|---|---|---|---|---|
| PBO-1 | Increase Revenue | Drive more top-line revenue through better lead gen + conversion | PBO-1.1 | Get qualified leads | High |
| PBO-1 | Increase Revenue | | PBO-1.2 | Convert leads faster | Medium |
| PBO-2 | Reduce Ops Cost | Lower manual effort in creator sourcing, tracking, and payouts | PBO-2.1 | Automate creator sourcing | High |

---

## §2 TUC Table

| TUC ID | TUC Name | PBUC ID | Trigger | Data Schema Link | Success Metric | Owner | Est. Hours | Status | Robustness Level |
|---|---|---|---|---|---|---|---|---|---|
| TUC-1.1a | LinkedIn Scrape → CRM | PBO-1.1 | Webhook (Sales Nav) | `wdd_TUC-1.1a.md` | Email sent <2 min | Satvik | 6 | Designed | L2 |
| TUC-1.1b | Enrich → Score Lead | PBO-1.1 | Webhook (CRM new) | `wdd_TUC-1.1b.md` | Score computed <30s | Satvik | 4 | Draft | L2 |

---

## §3 Gap Analysis — Opportunity Tags

Tag each TUC with zero or more opportunity tags:

| Tag | Meaning | Example |
|---|---|---|
| `[REVENUE]` | Directly generates or accelerates revenue | Lead gen, upsell, cart recovery |
| `[COST]` | Reduces manual effort or tool cost | Auto-sourcing, report generation |
| `[COMPLIANCE]` | Regulatory or audit requirement | GDPR data deletion, audit log |
| `[EXPERIENCE]` | Improves client/customer experience | Faster response, personalization |
| `[SCALE]` | Enables volume that manual process can't | Bulk outreach, mass creator matching |

---

## §4 Sub-Workflow Recommendations

| Pattern | Sub-Workflow | When to Use |
|---|---|---|
| Send email with retry | `EmailWithRetry_v1` | Any email node in main path |
| Format date | `DateFormat_v1` | Before any date-typed output |
| Error notification | `SlackErrorNotify_v1` | Every error trigger |
| Dedup by key | `DedupByKey_v1` | Before any CRM insert |
| Batch process | `BatchProcessor_v1` | When > 50 items expected |

---

_Last validated against engine v9 — 2026-05-19_
