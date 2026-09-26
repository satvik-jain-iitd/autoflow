# Unit Test — TUC-1.3b — Classify Reply Intent — v1

---

**TUC ID:** `TUC-1.3b`
**TUC Name:** `Classify Reply Intent`
**Test Version:** `v1`

## Mock Trigger Payload — DB Event Trigger (MongoDB)

```json
{
  "trigger": "db_event",
  "operationType": "insert",
  "collection": "raw_incoming_replies",
  "fullDocument": {
    "_id": "507f1f77bcf86cd799439044",
    "from_email": "jane@brandx.com",
    "subject": "Re: Quick question about your creator platform",
    "body_text": "Hi, happy to chat! When are you free next week?",
    "thread_id": "<original@mail.gmail.com>",
    "received_at": "2026-05-19T14:35:00Z"
  }
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | MongoDB Trigger | Detects insert in `raw_incoming_replies` | Success |
| 2 | AI Agent | Returns `{intent, confidence, reasoning, suggested_action}` | Success |
| 3 | Postgres Insert | Inserts into `classified_replies` | Success |

## Success Assertions

- [ ] AI classifies intent as one of: Positive, Needs more info, Not interested, OOO, Spam
- [ ] Confidence is a float 0.0-1.0
- [ ] `reasoning` is non-empty
- [ ] `suggested_action` maps to intent (e.g., Positive → "schedule_meeting")
- [ ] Postgres record has all required columns

## Failure Assertions

- [ ] When OpenAI returns 429 → retries 3x exponential backoff
- [ ] When body_text is empty → classifies based on subject line only
- [ ] When classification fails → logs error, keeps reply unclassified for manual review

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| Spam classification | Promotional email | Classify as "Spam", skip downstream alert |
| Empty subject + body | `subject: "", body_text: ""` | Classify as "Needs more info" with low confidence |
| Non-English reply | Hindi reply text | Still classify, note language in reasoning |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.3b/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.3b --client MIR
```
