# Account Health Scorecard — Influencer Marketing Vertical — v1.0

> Quantified account health for CS portfolio management — influencer-specific sub-scores.

---

## Columns

| Column | Description | Possible Values |
|---|---|---|
| ClientCode | 3-letter code | `{{ClientCode}}` |
| Health Score (0–100) | Weighted composite | 0–100 |
| Usage (sub-score, 0–20) | Workflow execution volume vs expected (28 TUCs) | 0–20 |
| Success Rate (sub-score, 0–20) | % of successful executions across all TUCs | 0–20 |
| Open P0-P1 Bugs (sub-score, 0–15) | Penalty for critical bugs in payout/creator workflows | 0–15 |
| Payment (sub-score, 0–15) | Payment timeliness | 0–15 |
| Engagement (sub-score, 0–15) | Biweekly attendance, responsiveness | 0–15 |
| NPS (sub-score, 0–10) | Implied from feedback + sentiment | 0–10 |
| Expansion Signals (sub-score, 0–5) | Upsell opportunity indicators | 0–5 |
| Trend Arrow | Direction since last month | ↑ → ↓ |
| Risk Flags | Comma-separated | `Payout bug`, `Creator data stale`, `Low engagement` |
| Next Action | What CS should do next | `Propose expansion`, `Schedule check-in` |
| Last Updated | Date measured | `YYYY-MM-DD` |

## Scoring Rubric

### Usage (0–20)
Execution volume across all 28 TUCs vs expected baseline.
- 18–20: Executions >= 90% of expected (all PBOs active)
- 12–17: Executions 70–89% of expected (most PBOs active)
- 6–11: Executions 50–69% of expected (some TUCs idle)
- 0–5: Executions < 50% of expected (several TUCs not being used)

### Success Rate (0–20)
Across all workflow executions.
- 18–20: >= 98% success | _Payout workflows excluded from this calculation (must be 100%)_
- 12–17: 95–97% success
- 6–11: 85–94% success
- 0–5: < 85% success

### Open P0-P1 Bugs (0–15)
Special weight on payout and creator matching bugs.
- 15: 0 open P0-P1 bugs
- 10: 1 open P1 (non-payout)
- 5: 1+ open P1 payout bug OR 1 P0 non-payout
- 0: 1+ P0 payout bug (automatic red flag)

### Payment (0–15)
- 15: Net 15 or better, always on time
- 10: Net 30, occasional 1–3 day late
- 5: Net 30+, frequently late
- 0: Overdue > 30 days

### Engagement (0–15)
Based on biweekly cadence attendance and Slack responsiveness.
- 12–15: Attends all cadences, responds within 24h, proactive with feedback
- 6–11: Attends most cadences, responds within 48h
- 0–5: Misses cadences, slow response, unresponsive to alerts

### NPS (0–10)
- 8–10: Promoter (explicit positive feedback, case study willing)
- 4–7: Passive (no feedback, "it works" — neutral)
- 0–3: Detractor (complaints about API limits, payout issues, churn risk)

### Expansion Signals (0–5)
- 5: Multiple active signals (usage spike + new creator type + request beyond scope)
- 3: One active signal (e.g., asked about new platform integration)
- 0: No signals, or negative signals (contract reduction talk)

## Portfolio View (Tab 2)

| ClientCode | Health Score | Trend | Risk Flags | Next Action | Last Updated |
|---|---|---|---|---|---|
| {{Code}} | {{N}} | ↑/→/↓ | {{Flags}} | {{Action}} | {{Date}} |

## Auto-Population

Engine script runs monthly:
1. Queries evals data for usage + success rate (all 28 TUCs)
2. Reads support tracker for open bugs (P0/P1 prioritized)
3. Checks Stripe for payment status
4. Reads biweekly notes for engagement + expansion signals
5. Updates trend arrow + risk flags
6. Feeds QBR deck

---

## Health Score Tiers

| Score | Status | Action Required |
|---|---|---|
| 80–100 | Green | Maintain — standard cadence |
| 50–79 | Yellow | Investigate — schedule focused check-in |
| 0–49 | Red | Escalate — consultant re-engagement needed |

### Red Flags (Automatic -20 to health score)
- P0 payout bug open for > 4 hours
- Payment overdue > 45 days
- Missed 2+ consecutive biweekly cadences
- Client explicitly mentions churn

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19_
