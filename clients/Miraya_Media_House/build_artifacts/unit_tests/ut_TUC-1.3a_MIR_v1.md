# Unit Test — TUC-1.3a — Ingest Incoming Replies — v1

---

**TUC ID:** `TUC-1.3a`
**TUC Name:** `Ingest Incoming Replies`
**Test Version:** `v1`

## Mock Trigger Payload — IMAP Read Trigger

```json
{
  "trigger": "imap_email",
  "emailId": "email_001",
  "from": "jane@brandx.com",
  "subject": "Re: Quick question about your creator platform",
  "bodyRaw": "{{base64_encoded_body}}",
  "receivedAt": "{{$now}}"
}
```

## Expected Node-by-Node Output

| Step | Node | Expected Output | Type |
|------|------|----------------|------|
| 1 | IMAP Read | Connects to Gmail inbox, fetches unread emails | Success |
| 2 | MongoDB Insert | Inserts into `raw_incoming_replies` | Success |

## Success Assertions

- [ ] Only unread emails are fetched
- [ ] Email fields preserved: subject, from, to, text, html, date, messageId, references
- [ ] Inserted document includes `ingested_at` timestamp
- [ ] Email is marked as read after ingestion

## Failure Assertions

- [ ] When IMAP connection fails → retries 3x with 5min interval, then alerts Slack
- [ ] When MongoDB insert fails → logs error, keeps email unread for retry
- [ ] When email has no subject or body → still ingests with empty fields

## Edge Cases

| Edge Case | Input | Expected Behaviour |
|-----------|-------|-------------------|
| IMAP connection failure | Mail server unreachable | Retry 3x with 5min interval, then alert Slack |
| HTML-only email (no text body) | `text: null, html: "<p>Hi</p>"` | Extract text from HTML, store both |
| Auto-reply / OOO message | Subject: "Out of Office: Re:..." | Still ingest — classification handled in TUC-1.3b |

## Test Data Location

Clause: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.3a/`

## Run Command

```bash
python3 autoflow_core/engine/run_unit_test.py TUC-1.3a --client MIR
```
