# QBR Deck — Outline — v1.0

> Quarterly Business Review — CS Manager presenting to the client executive sponsor.
> Auto-generatable: Claude reads evals data + bd issue history + scorecard.
> Master template file: `autoflow_core/templates/60_customer_success/qbr_deck_v1.pptx`

---

## Slide Outline

### Slide 1: Cover
- Client logo
- `{{Client_Name}} — Q{{Q}} {{Year}} Business Review`
- CS Manager name
- Date

### Slide 2: Quarter Recap
- TUCs added this quarter: {{N}}
- Total executions: {{N}} (up/down {{X}}% vs last quarter)
- Estimated time saved: {{X}} hours
- Bugs closed: {{N}} (P0: 0, P1: {{N}})
- Uptime: {{X}}%

### Slide 3: KPIs vs Targets

| KPI | Target | Q{{Q}} Actual | Status |
|---|---|---|---|
| Lead response time | < 2 min | {{X}} min | ✅ / ⚠️ / ❌ |
| Workflow success rate | > 95% | {{X}}% | ✅ / ⚠️ / ❌ |
| New leads generated | {{N}}/month | {{N}} | ✅ / ⚠️ / ❌ |
| Operational cost saved | ₹{{X}}/month | ₹{{X}} | ✅ / ⚠️ / ❌ |

### Slide 4: Account Health Dashboard
- Health Score: {{X}}/100 ({{Green/Yellow/Red}})
- Trend: ↑ / → / ↓ since last quarter
- Sub-scores: Usage, Success Rate, Bugs, Payment, Engagement, NPS

### Slide 5: Wins & Case Studies
- {{Win 1 — e.g., "Automated 80% of lead follow-up, reducing manual work by 12h/week"}}
- {{Win 2}}
- {{Win 3}}

### Slide 6: Roadmap — Next Quarter
| Proposed TUC | PBO | Est. Impact | Est. Hours |
|---|---|---|---|
| TUC-{{ID}}: {{Name}} | {{PBO}} | {{Impact}} | {{Hrs}} |

### Slide 7: Upsell / Expansion Opportunities
- {{Opportunity 1}}
- {{Opportunity 2}}

### Slide 8: Renewal / Recommendation
- ☐ Renew — Standard terms
- ☐ Renew — Expanded scope (recommended: add {{N}} TUCs)
- ☐ Discuss concerns

---

## Auto-Generation Recipe

**Inputs:** Evals data (#20), bd issue history, account health scorecard (#27)
**Claude prompt:** "Generate a QBR deck for {{client}} Q{{Q}} {{year}} using attached evals data, issue history, and scorecard. Output as pptx."

**Estimated save:** 3 hours per quarter.

_Master template outline: `autoflow_core/templates/60_customer_success/qbr_deck_v1.pptx`_
_Last validated against engine v9 — 2026-05-19_
