# Unit Test — TUC-6.1b — Calculate & Execute Creator Payouts — v1

---

**TUC ID:** `TUC-6.1b`
**TUC Name:** `Calculate & Execute Creator Payouts`
**Test Version:** `v1`

## Mock Trigger Payload — Schedule Trigger

```json
{
  "trigger": "schedule",
  "triggerTimestamp": "{{$now}}",
  "payoutMonth": "2026-05",
  "clientCode": "MIR"
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Schedule | Fires monthly on 1st day at 10:00 UTC | Success |
| 2 | Postgres Query | Returns per-creator commission totals for the month | Success |
| 3 | IF (Threshold Check) | Routes to Pay branch if total_commission >= min_payout_threshold | Success |
| 4 | Stripe Transfer | Sends payout to creator's Stripe connected account | Success |
| 5 | MongoDB Insert | Logs payout record in `payout_log` | Success |

## Success Assertions

- [ ] Postgres query correctly aggregates attribution_log for month
- [ ] IF node routes to Pay when total_commission >= threshold
- [ ] IF node routes to Skip when total_commission < threshold
- [ ] Stripe transfer uses correct amount, currency, destination, transfer_group
- [ ] MongoDB payout_log has all fields: payoutRunId, influencerId, creatorName, totalCommission, stripeTransferId, payoutStatus

## Failure Assertions

- [ ] When Stripe API returns insufficient funds → pauses payout run, alerts ops
- [ ] When creator has no Stripe account linked → skips payout, alerts ops via Slack
- [ ] When Postgres query returns no data → completes with "no payouts due" log
- [ ] When individual creator transfer fails → logs error, continues with remaining creators

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Stripe payout to unlinked creator | No Stripe account linked to creator_id | Skip payout, alert ops team via Slack |
| Creator below minimum threshold | `total_commission: 499, threshold: 500` | Skip, flag for manual review |
| Currency mismatch | Creator account is in USD, order in INR | Convert at current rate before transfer |
| Zero attributed orders | No commission for the month | Skip with log "no attributed orders" |
| Duplicate payout run | Same payout_run_id processed twice | Skip duplicate (idempotency check on payoutRunId) |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-6.1b/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-6.1b --client MIR
```
