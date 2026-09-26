# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-1.3c`
**TUC Name:** `Alert Founder on Hot Reply`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 1 — Accelerate Client Acquisition (Revenue)`
**PBUC Traced To:** `PBUC 1.3 — Engagement Tracking & Follow-ups`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | DB Event (Postgres insert where `intent = 'Positive'`) |
| Trigger Node | n8n Postgres Trigger |
| Trigger Configuration | Watch table: `classified_replies` on INSERT; filter: `WHERE intent = 'Positive'`; poll interval: 5s |
| Sample Payload (JSON) | `{"operationType": "insert", "row": { "id": 7, "reply_id": "507f1f77bcf86cd799439044", "from_email": "jane@brandx.com", "subject": "Re: Quick question...", "intent": "Positive", "confidence": 0.92, "suggested_action": "schedule_meeting" }}` |

## 2. Node Sequence

```
Step 1: Postgres Trigger — Blue (Ingestion)
  Type: n8n Postgres Trigger
  Parameters:
    - table: classified_replies
    - event: insert
    - condition: intent = 'Positive'
    - pollInterval: 5s
  Credentials: Postgres-MIR
  Colour zone: Blue

Step 2: Telegram — Green (Output)
  Type: n8n Telegram Node
  Parameters:
    - chatId: {{satvik_telegram_chat_id}}
    - messageType: message
    - text: |
        "🔥 *Hot Reply Alert!*

        *From:* {from_email}
        *Subject:* {subject}
        *Intent:* {intent} ({confidence}% confidence)
        *Action:* {suggested_action}

        *Reasoning:* {reasoning}

        [View Lead →](/leads/{{lead_id}})"
    - parseMode: Markdown
  Credentials: Telegram-Aurora
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | Postgres Trigger | Blue | Ingestion |
| 2 | Telegram | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| id | integer | Yes | 7 | Postgres row ID |
| reply_id | string | Yes | `507f1f77bcf86cd799439044` | MongoDB ref |
| from_email | string | Yes | "jane@brandx.com" | Sender |
| subject | string | Yes | "Re: Quick question..." | Email subject |
| intent | string | Yes | "Positive" | Must equal 'Positive' |
| confidence | numeric | Yes | 0.92 | 0.0 - 1.0 |
| reasoning | text | Yes | "Jane expressed interest..." | LLM reasoning |
| suggested_action | varchar | Yes | "schedule_meeting" | Next step |
| classified_at | timestamp | Yes | "2026-05-19T14:35:30Z" | Classification time |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Postgres Trigger | lead_id | string | Resolved from reply thread |
| Postgres Trigger | company_name | string | Resolved from lead context |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| telegram_message_id | number | Yes | Telegram message ID |
| alert_sent_at | string | Yes | ISO8601 |
| reply_id | string | Yes | Which reply triggered |
| alert_type | string | Yes | "hot_reply_alert" |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Telegram API error | Retry 3x exp backoff, then Slack #alerts-mir fallback | Telegram |
| Telegram chat ID invalid | Alert via email fallback to {{sanika_email}}, log error | Telegram |
| Trigger misses event due to poll timing | Tolerate — next poll catches (max 5s delay) | Postgres Trigger |
| Lead context not found | Send alert with just email data, note "context unavailable" | Telegram |

**Robustness Level:** L1

## 5. Success Criteria (Assertions)

- [ ] Alert sent within 10s of Postgres insert with intent = 'Positive'
- [ ] Telegram message via @Aurora_MIR_bot includes: sender email, subject, confidence, reasoning, suggested action
- [ ] Non-Positive intents do NOT trigger alert
- [ ] Confidence score displayed as percentage
- [ ] Lead link included for quick context access

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.3c/`
Format: JSON array of 4 test cases covering:
- Happy path — Positive intent alert sent to Satvik
- Non-Positive intent (Needs more info — no alert)
- Non-Positive intent (OOO — no alert)
- Positive intent with very low confidence (still alerts)

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| Postgres-MIR | Credential | Postgres watch access at `postgresql://postiz:{{password}}@localhost:5432/postiz` |
| Telegram-Aurora | Credential | Telegram bot token for @Aurora_MIR_bot |
| {{satvik_telegram_chat_id}} | Config | Satvik's personal/group chat ID (founder alert) |
| TUC-1.3b | Workflow | Must be deployed — classifies replies |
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
