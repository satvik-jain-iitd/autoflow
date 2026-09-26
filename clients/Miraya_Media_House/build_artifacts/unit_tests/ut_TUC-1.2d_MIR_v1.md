# Unit Test — TUC-1.2d — Execute Approved Send — v1

---

**TUC ID:** `TUC-1.2d`
**TUC Name:** `Execute Approved Send`
**Test Version:** `v1`

## Mock Trigger Payload — Telegram Callback Trigger

```json
{
  "trigger": "telegram_callback",
  "callbackData": "approve:507f1f77bcf86cd799439033",
  "chatId": "{{sanika_telegram_id}}",
  "messageId": 42,
  "callbackPayload": {}
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Telegram Callback Trigger | Detects callback_query starting with "approve:" | Success |
| 2 | Gmail / Agent Mail | Sends personalized outreach email | Success |
| 3 | Postgres Log | Inserts record into `sent_emails` | Success |

## Success Assertions

- [ ] Email is sent to the correct contact_email from draft context
- [ ] Subject and body match the approved draft
- [ ] Postgres `sent_emails` record has `status: 'sent'`
- [ ] `telegram_approver_id` is logged
- [ ] Telegram callback message is updated with "✅ Sent" confirmation

## Failure Assertions

- [ ] When Gmail API returns 429 → retries with exponential backoff
- [ ] When email send fails permanently → logs failure + notifies Sanika via Telegram
- [ ] When callback_data format is invalid → logs error, skips
- [ ] When draft is already sent → skips (idempotent check)

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Expired social token | Inject 401 from Gmail/IMAP | Stop, notify error workflow, log credential_id for rotation |
| Draft not found in DB | approve:invalid_id | Log "Draft not found", notify approver |
| Email send partially succeeds | Recipient server greylisted | Retry 3x with 5min interval |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.2d/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.2d --client MIR
```
