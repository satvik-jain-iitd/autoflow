# Unit Test — TUC-4.1a — Aggregate Historical Campaign Data — v1

---

**TUC ID:** `TUC-4.1a`
**TUC Name:** `Aggregate Historical Campaign Data`
**Test Version:** `v1`

## Mock Trigger Payload — Schedule Trigger

```json
{
  "trigger": "schedule",
  "triggerTimestamp": "{{$now}}",
  "aggregationMonth": "2026-05",
  "reportType": "historical_aggregation",
  "clientCode": "MIR"
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Schedule | Fires monthly on 1st day at 02:00 UTC | Success |
| 2 | Postgres Query | Returns last 6 months of campaign + result data | Success |
| 3 | MongoDB Insert | Inserts aggregated data into `historical_campaign_data` with summary | Success |

## Success Assertions

- [ ] Postgres query spans exactly 6 months (end_date >= 6 months ago, < current month start)
- [ ] MongoDB document includes aggregationMonth, recordCount, records array
- [ ] Summary computed: totalCampaigns, totalSpend, totalRevenue, avgEngagementRate, topCampaigns

## Failure Assertions

- [ ] When Postgres query times out (> 30s) → retries with smaller batch
- [ ] When MongoDB insert fails → logs error, retries 1x
- [ ] When no campaigns in date range → inserts zero-count record

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| No campaigns in period | Empty query result | Insert with recordCount: 0, zero summary |
| Very large dataset | 10,000+ campaign records | Process in batches, respect n8n memory limits |
| MongoDB insert exceeds disk | Collection at capacity | Stop workflow, alert with `db.stats()` output |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-4.1a/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-4.1a --client MIR
```
