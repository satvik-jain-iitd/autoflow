# Unit Test — TUC-3.1b — Process Approval Decision — v1

---

**TUC ID:** `TUC-3.1b`
**TUC Name:** `Process Approval Decision`
**Test Version:** `v1`

## Mock Trigger Payload — Telegram Callback Trigger

```json
{
  "trigger": "telegram_callback",
  "callbackData": "approve:CAM-001:CR-042",
  "chatId": "{{sanika_telegram_id}}",
  "messageId": 99,
  "callbackPayload": {}
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Telegram Trigger | Detects callback_query | Success |
| 2 | IF | Routes to correct branch: approve / revise / reject | Success |
| 3 | Postgres Update | Updates `content_approvals` with decision + approver + timestamp | Success |
| 4 | Google Sheets Append | Appends decision to Approvals sheet | Success |

## Success Assertions

- [ ] IF correctly routes "approve:", "revise:", "reject:" prefixed data to respective branches
- [ ] Postgres update sets approvalStatus = 'approved' / 'revise' / 'rejected'
- [ ] `approvedBy` = Sanika
- [ ] Google Sheets gets all 6 columns: campaignId, creatorId, decision, managerName, timestamp, notes

## Failure Assertions

- [ ] When callback_data format is invalid → logs error, replies with error message
- [ ] When Postgres update fails → logs error, notifies sender
- [ ] When Sheets append fails → Postgres still updated (critical path preserved)

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Unknown callback prefix | `callbackData: "unknown:CAM-001"` | IF routes to default log + no-op |
| Duplicate callback | Same callbackData received twice | Postgres update is idempotent (same values) |
| Revise with no notes | `callbackData: "revise:CAM-001:CR-042"`, no notes payload | Log "no revision notes provided" |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-3.1b/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-3.1b --client MIR
```
