# Unit Test — TUC-1.2c — Dispatch to Review Queue — v1

---

**TUC ID:** `TUC-1.2c`
**TUC Name:** `Dispatch to Review Queue`
**Test Version:** `v1`

## Mock Trigger Payload — DB Event Trigger (MongoDB)

```json
{
  "trigger": "db_event",
  "operationType": "insert",
  "collection": "outreach_drafts",
  "fullDocument": {
    "_id": "507f1f77bcf86cd799439033",
    "lead_id": "507f1f77bcf86cd799439011",
    "company_name": "Brand X",
    "contact_name": "Jane Doe",
    "contact_title": "Head of Marketing",
    "score": 85,
    "subject": "Helping Brand X scale your creator partnerships",
    "body": "Hey Jane, we've been following Brand X's journey...",
    "status": "pending_review"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | MongoDB Trigger | Detects insert in `outreach_drafts` where status = "pending_review" | Success |
| 2 | Telegram | Sends message with inline keyboard (Send/Edit/Skip) | Success |

## Success Assertions

- [ ] Telegram message includes subject, body preview, score, contact info
- [ ] Inline keyboard has 3 buttons: Send, Edit, Skip with correct callback_data
- [ ] Message uses Markdown formatting
- [ ] Chat ID routes to Sanika's Telegram

## Failure Assertions

- [ ] When Telegram API is unreachable → queues message + retries 3x
- [ ] When draft status is not "pending_review" → skips (idempotent)
- [ ] When Telegram bot token is invalid → logs error, alerts via Slack

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Telegram callback timeout | No response within 24h | Auto-expire approval request, notify sender via Slack |
| Very long body text | > 4096 chars | Truncate with "..." + "(full draft in DB)" suffix |
| Emoji rendering | Body contains emojis | Preserve in Telegram message (UTF-8) |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.2c/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.2c --client MIR
```
