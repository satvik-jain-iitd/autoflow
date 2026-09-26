# WDD — Workflow Design Document — v1.0

> Per-TUC design document. Client signs each one.
> Build phase mandatory gate — NO work starts without signed WDD.

---

**TUC ID:** `TUC-1.2c`
**TUC Name:** `Dispatch to Review Queue`
**Client:** Miraya Media House
**PBO Traced To:** `PBO 1 — Accelerate Client Acquisition (Revenue)`
**PBUC Traced To:** `PBUC 1.2 — Personalized Outreach at Scale`
**Version:** `v1`
**Date:** {{YYYY-MM-DD}}

---

## 1. Trigger Specification

| Field | Value |
|---|---|
| Trigger Type | DB Event (MongoDB new insert in `outreach_drafts`) |
| Trigger Node | n8n MongoDB Trigger |
| Trigger Configuration | Watch collection: `outreach_drafts` on INSERT where `status = 'pending_review'`; poll interval: 10s |
| Sample Payload (JSON) | `{"operationType": "insert", "fullDocument": { "_id": "507f1f77bcf86cd799439033", "lead_id": "507f1f77bcf86cd799439011", "subject": "Quick question about your marketing stack", "status": "pending_review" }}` |

## 2. Node Sequence

```
Step 1: MongoDB Trigger — Blue (Ingestion)
  Type: n8n MongoDB Trigger
  Parameters:
    - collection: outreach_drafts
    - watchMode: insert only
    - queryFilter: { status: "pending_review" }
  Credentials: MongoDB-MIR
  Colour zone: Blue

Step 2: Telegram — Green (Output)
  Type: n8n Telegram Node
  Parameters:
    - chatId: {{telegram_chat_id}}
    - messageType: message
    - text: |
        "✉️ *New Outreach Draft — {company_name}*
        *Contact:* {contact_name} ({contact_title})
        *Score:* {score}/100
        *Subject:* {subject}
        *Body:* {body_preview}

        [Send] [Edit] [Skip]
        "
    - parseMode: Markdown
    - replyMarkup: inlineKeyboard [[{text: "Send", callback_data: "approve:{{draft_id}}"}, {text: "Edit", callback_data: "edit:{{draft_id}}"}, {text: "Skip", callback_data: "skip:{{draft_id}}"}]]
  Credentials: Telegram-Aurora
  Colour zone: Green
```

### Colour Zones

| Step | Node | Colour | Purpose |
|---|---|---|---|
| 1 | MongoDB Trigger | Blue | Ingestion |
| 2 | Telegram | Green | Output |

## 3. Data Schema

### Input (Trigger Payload)

| Field | Type | Required | Sample | Notes |
|---|---|---|---|---|
| _id | ObjectId | Yes | `507f1f77bcf86cd799439033` | Draft document ID |
| lead_id | string | Yes | `507f1f77bcf86cd799439011` | Original lead ref |
| company_name | string | Yes | "Brand X" | Extracted from lead |
| contact_name | string | No | "Jane Doe" | May be null |
| contact_title | string | No | "Head of Marketing" | May be null |
| subject | string | Yes | "Quick question..." | Draft subject |
| body | string | Yes | "Hi Jane,..." | Draft email body |
| score | number | Yes | 85 | Lead score |
| status | string | Yes | "pending_review" | Must be pending_review |

### Intermediate (Between Nodes)

| Node Output | Field | Type | Notes |
|---|---|---|---|
| Telegram | messageId | number | Telegram message ID |
| Telegram | chatId | string | Target chat ID |
| Telegram | sentAt | string | ISO8601 |

### Final Output

| Field | Type | Always Present | Notes |
|---|---|---|---|
| draft_id | string | Yes | MongoDB _id as string |
| telegram_message_id | number | Yes | For callback matching |
| sent_at | string | Yes | ISO8601 |
| status | string | Yes | Updated to "in_review" |
| callback_options | array[string] | Yes | ["approve", "edit", "skip"] |

## 4. Error Handling

| Scenario | Behaviour | Node |
|---|---|---|
| Telegram bot offline / API error | Retry 3x exp backoff, then log + Slack alert | Telegram |
| Draft body too long for Telegram | Truncate body_preview to 200 chars with "..." | Telegram |
| MongoDB trigger misses event | Tolerate — next poll catches | MongoDB Trigger |
| Draft already sent from another channel | Check status before sending — skip if not pending_review | MongoDB Trigger |
| Invalid chat ID | Alert Slack #alerts-mir, log error, do NOT retry | Telegram |

**Robustness Level:** L2

## 5. Success Criteria (Assertions)

- [ ] Review card sent to Telegram via @Aurora_MIR_bot within 30s of draft insert
- [ ] Telegram message includes Send / Edit / Skip inline buttons
- [ ] Body preview truncated to fit Telegram message limits
- [ ] Draft status updated to `in_review` in MongoDB
- [ ] Callback data encodes draft_id for action routing

## 6. Synthetic Data Set

Location: `clients/Miraya_Media_House/build_artifacts/unit_tests/test_data/TUC-1.2c/`
Format: JSON array of 4 test cases covering:
- Happy path (normal draft, all buttons present)
- Very long body (truncation required)
- Draft already reviewed (status not pending_review)
- Telegram API unavailable

## 7. Dependencies

| Dependency | Type | Notes |
|---|---|---|
| MongoDB-MIR | Credential | MongoDB watch access to `mongodb://localhost:27017/miraya` |
| Telegram-Aurora | Credential | Telegram bot token for @Aurora_MIR_bot |
| {{telegram_chat_id}} | Config | Sanika's Telegram chat ID for review queue |
| TUC-1.2b | Workflow | Must be deployed — populates `outreach_drafts` |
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
