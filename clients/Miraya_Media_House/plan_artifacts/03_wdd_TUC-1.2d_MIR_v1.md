# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-1.2d`
**TUC Name:** `Execute Approved Send`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 1 — Accelerate Client Acquisition (Revenue)`
**PBUC Traced To:** `PBUC 1.2 — Personalized Outreach at Scale`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | Telegram Callback |
| Trigger Node | n8n Telegram Trigger (callback_query) |
| Trigger Configuration | Listen for `callback_query` data matching pattern `approve:{{draft_id}}` |
| Sample Payload (JSON) | `{"update_id": 12345, "callback_query": { "id": "cq_abc123", "from": { "id": {{sanika_telegram_id}} }, "data": "approve:507f1f77bcf86cd799439033", "message": { "message_id": 42, "chat": { "id": {{telegram_chat_id}} } } }}` |

## 2. Node Sequence

```
Step 1: Telegram Callback Trigger — Blue (Ingestion)
  Type: n8n Telegram Trigger (Polling)
  Parameters:
    - triggerOn: callback_query
    - dataFilter: starts with "approve:"
  Credentials: Telegram-Aurora
  Colour zone: Blue

Step 2: Gmail / Agent Mail — Green (Output)
  Type: n8n Gmail Node (or HTTP + SendGrid API)
  Parameters:
    - operation: send
    - to: {{contact_email}} (from draft context)
    - subject: {{subject}} (from draft)
    - body: {{body}} (from draft)
    - contentType: html (rendered from Markdown)
  Credentials: Gmail-MIR (Sanika's email: {{sanika_email}})
  Colour zone: Green

Step 3: Postgres Log — Green (Output)
  Type: n8n Postgres Node
  Parameters:
    - operation: insert
    - table: sent_emails
    - columns: draft_id, lead_id, sent_to, subject, sent_at, status, telegram_approver_id
  Credentials: Postgres-MIR
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Telegram Callback | Blue | Ingestion |
| 2 | Gmail | Green | Output |
| 3 | Postgres Log | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| callback_query.id | string | Yes | `cq_abc123` | Telegram callback ID |
| callback_query.data | string | Yes | `approve:507f1f77bcf86cd799439033` | Action + draft_id |
| callback_query.from.id | number | Yes | {{sanika_telegram_id}} | Sanika's Telegram ID (approver) |
| callback_query.message.message_id | number | Yes | 42 | Original review message |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Draft lookup (MongoDB) | contact_email | string | Resolved from draft data |
| Draft lookup | subject | string | Email subject |
| Draft lookup | body | string | Full email body |
| Gmail | messageId | string | Gmail message ID from {{sanika_email}} |
| Gmail | threadId | string | Gmail thread ID |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| draft_id | string | Yes | Original draft ID |
| lead_id | string | Yes | Original lead ref |
| sent_to | string | Yes | Recipient email |
| subject | string | Yes | Sent subject line |
| gmail_message_id | string | Yes | Gmail tracking ID |
| sent_at | timestamp | Yes | ISO8601 |
| status | string | Yes | "sent" or "failed" |
| telegram_approver_id | number | Yes | Sanika's Telegram ID |
| retry_count | number | Yes | 0 on first attempt |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Gmail API 5xx error | Retry 3x exp backoff (1s, 5s, 15s) | Gmail |
| Gmail API 4xx error (invalid recipient) | Log error, skip retry, alert Slack #alerts-mir | Gmail |
| Gmail quota exceeded | Retry 1x after 60s, then skip | Gmail |
| Draft not found in MongoDB | Respond "Draft expired" in Telegram, do NOT send | Gmail |
| Postgres insert fails | Email already sent — log error separately | Postgres |

**Robustness Level:** L3

## 5. Success Criteria (Assertions)

- [ ] Email sent within 2 min of approval callback from Sanika
- [ ] Gmail API returns success with valid messageId
- [ ] Sent email logged to `sent_emails` table in Postgres
- [ ] On Gmail API failure: retried up to 3x with exponential backoff
- [ ] After 3 retries fail: draft marked `send_failed` and Slack #alerts-mir notified
- [ ] Telegram review message updated with "Sent ✅" or "Failed ❌"

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.2d/`
Format: JSON array of 6 test cases covering:
- Happy path (valid draft, Gmail sends OK)
- Gmail 5xx (retry scenario)
- Gmail 4xx (invalid recipient, no retry)
- Draft not found in MongoDB
- Approver ID not authorized (not Sanika)
- Quota exceeded (delayed retry)

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| Telegram-Aurora | Credential | Telegram bot token for @Aurora_MIR_bot |
| Gmail-MIR | Credential | Gmail API OAuth2 — Sanika's email ({{sanika_email}}) for outreach sends |
| Postgres-MIR | Credential | Postgres write access at `postgresql://postiz:{{password}}@localhost:5432/postiz` |
| MongoDB-MIR | Credential | MongoDB read access for draft lookup at `mongodb://localhost:27017/miraya` |
| TUC-1.2b / TUC-1.2c | Workflow | Must be deployed — provides drafts + review |
| Sub-workflow ErrorLogger_v1 | Workflow | Must be deployed first |

## 8. Sign-Off

**Client:** I have reviewed the TUC description, data schema, synthetic data set, and success criteria above. I approve proceeding to the Build phase.

- [ ] Approved
- [ ] Changes requested (see comments)

Client name: `Miraya Media House`
Date: `{{YYYY-MM-DD}}`
Signature / Reply email: `________________________`

---

_Vertical template for Influencer Marketing — v1.0 — 2026-05-19 — Instantiated for MIR_
