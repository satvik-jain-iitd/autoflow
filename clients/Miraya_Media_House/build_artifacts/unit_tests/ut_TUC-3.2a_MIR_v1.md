# Unit Test — TUC-3.2a — Aggregate Campaign KPIs — v1

---

**TUC ID:** `TUC-3.2a`
**TUC Name:** `Aggregate Campaign KPIs`
**Test Version:** `v1`

## Mock Trigger Payload — Schedule Trigger

```json
{
  "trigger": "schedule",
  "triggerTimestamp": "{{$now}}",
  "weekNumber": 21,
  "clientCode": "MIR"
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Schedule | Fires weekly on Friday at 09:00 UTC | Success |
| 2 | MongoDB Query | Aggregates execution_logs by campaignId for the week | Success |
| 3 | Postgres Query | Joins campaigns + content_approvals for approved metrics | Success |
| 4 | AI Agent | Generates 3-paragraph KPI narrative with recommendations | Success |
| 5 | Slack Send | Sends formatted KPI report to #campaigns-mir | Success |

## Success Assertions

- [ ] MongoDB aggregation returns per-campaign stats (contentPieces, engagements, impressions)
- [ ] Postgres query returns campaign names, approved pieces, avg engagement rate
- [ ] AI narrative covers: overall performance, top campaign, next week recommendations
- [ ] Slack message includes metrics summary + AI narrative

## Failure Assertions

- [ ] When MongoDB query fails → workflow tries Postgres-only report
- [ ] When AI agent returns 429 → retries once with simpler prompt
- [ ] When Slack send fails → report saved to DB for manual retrieval

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| No campaigns this week | Empty query results | Generate "no activity" report with 0 metrics |
| AI narrative too long | > 2000 chars | Truncate to fit Slack message limit |
| Postgres has data but MongoDB empty | Partial data | Generate report from available data only |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-3.2a/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-3.2a --client MIR
```
