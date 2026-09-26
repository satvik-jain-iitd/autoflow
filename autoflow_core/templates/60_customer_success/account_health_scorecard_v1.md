# Account Health Scorecard — v1.0

> Quantified account health for CS portfolio management.
> Master template file: `autoflow_core/templates/60_customer_success/account_health_scorecard_v1.xlsx`

---

## Columns

| Column | Description | Possible Values |
|---|---|---|
| ClientCode | 3-letter code | `MMH` |
| Health Score (0–100) | Weighted composite | 0–100 |
| Usage (sub-score, 0–20) | Workflow execution volume vs expected | 0–20 |
| Success Rate (sub-score, 0–20) | % of successful executions | 0–20 |
| Open P0-P1 Bugs (sub-score, 0–15) | Penalty for critical bugs | 0–15 |
| Payment (sub-score, 0–15) | Payment timeliness | 0–15 |
| Engagement (sub-score, 0–15) | Cadence attendance, responsiveness | 0–15 |
| NPS (sub-score, 0–10) | Implied from feedback + sentiment | 0–10 |
| Expansion Signals (sub-score, 0–5) | Upsell opportunity indicators | 0–5 |
| Trend Arrow | Direction since last month | ↑ → ↓ |
| Risk Flags | Comma-separated | `Payment overdue`, `Low engagement`, `Bugs spiking` |
| Next Action | What CS should do next | `Schedule check-in`, `Propose CO` |
| Last Updated | Date measured | `YYYY-MM-DD` |

## Scoring Rubric

### Usage (0–20)
- 18–20: Executions >= 90% of expected
- 12–17: Executions 70–89% of expected
- 6–11: Executions 50–69% of expected
- 0–5: Executions < 50% of expected

### Success Rate (0–20)
- 18–20: >= 98% success
- 12–17: 95–97% success
- 6–11: 85–94% success
- 0–5: < 85% success

### Open P0-P1 Bugs (0–15)
- 15: 0 open P0-P1 bugs
- 10: 1 open P1 (no P0)
- 5: 2+ open P1 OR 1 P0
- 0: 2+ P0s

### Payment (0–15)
- 15: Net 15 or better, always on time
- 10: Net 30, occasional 1–3 day late
- 5: Net 30+, frequently late
- 0: Overdue > 30 days

### Engagement (0–15)
- 12–15: Attends all cadences, responds within 24h
- 6–11: Attends most cadences, responds within 48h
- 0–5: Misses cadences, slow response

### NPS (0–10)
- 8–10: Promoter (explicit positive feedback)
- 4–7: Passive (no feedback, neutral)
- 0–3: Detractor (complaints, churn risk)

### Expansion Signals (0–5)
- 5: Multiple active signals (usage spike + new persona + request)
- 3: One active signal
- 0: No signals, or negative signals

## Portfolio View (Tab 2)

| ClientCode | Health Score | Trend | Risk Flags | Next Action | Last Updated |
|---|---|---|---|---|---|
| MMH | 85 | ↑ | — | Propose new TUC | 2026-05-19 |

## Auto-Population

Engine script runs monthly:
1. Queries evals data (#20) for usage + success rate
2. Reads support tracker (#19) for open bugs
3. Checks Stripe for payment status
4. Reads biweekly notes (#25) for engagement
5. Updates trend arrow + risk flags
6. Feeds QBR deck (#26)

---

_Master template companion: `autoflow_core/templates/60_customer_success/account_health_scorecard_v1.xlsx`_
_Last validated against engine v9 — 2026-05-19_
