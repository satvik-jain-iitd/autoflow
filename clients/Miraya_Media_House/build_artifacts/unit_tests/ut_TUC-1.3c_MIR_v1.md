# Unit Test — TUC-1.3c — Alert Founder on Hot Reply — v1

---

**TUC ID:** `TUC-1.3c`
**TUC Name:** `Alert Founder on Hot Reply`
**Test Version:** `v1`

## Mock Trigger Payload — DB Event Trigger (Postgres)

```json
{
  "trigger": "db_event",
  "operationType": "insert",
  "table": "classified_replies",
  "fullDocument": {
    "id": 7,
    "reply_id": "507f1f77bcf86cd799439044",
    "from_email": "jane@brandx.com",
    "subject": "Re: Quick question about your creator platform",
    "intent": "Positive",
    "confidence": 0.92,
    "reasoning": "Jane expressed interest in meeting and asked about availability",
    "suggested_action": "schedule_meeting",
    "classified_at": "2026-05-19T14:35:30Z"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | Postgres Trigger | Detects insert in `classified_replies` where intent = 'Positive' | Success |
| 2 | Telegram | Sends hot reply alert to Satvik's Telegram | Success |

## Success Assertions

- [ ] Only inserts with intent = 'Positive' trigger the alert
- [ ] Telegram message includes from_email, subject, intent, confidence, reasoning
- [ ] Message has clickable lead link
- [ ] Non-Positive intents are silently ignored

## Failure Assertions

- [ ] When Telegram API is unreachable → queues alert + retries
- [ ] When trigger condition (intent ≠ 'Positive') → workflow exits early
- [ ] When confidence is below 0.5 but intent is 'Positive' → still alerts (safety-first)

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Multiple Positive replies in batch | 3 inserts with intent='Positive' in 5s | Each triggers a separate alert |
| Confidence exactly 0.0 | `intent: "Positive", confidence: 0.0` | Still alert (intent takes priority) |
| Missing reasoning field | `reasoning: null` | Send alert without reasoning section |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.3c/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.3c --client MIR
```
